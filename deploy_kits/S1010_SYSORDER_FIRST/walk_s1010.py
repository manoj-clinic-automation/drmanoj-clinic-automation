#!/usr/bin/env python3
"""walk_s1010.py -- kit S1010_SYSORDER_FIRST: the walk on its OWN copy of finance.db (the spine read only).
    python3 -B walk_s1010.py <app dir: the finance folder's files> <finance.db copy> <spine.db> [--control]
The day: the next order day on or after 30-Nov-2026, the morning list made at 09:00 by prepare_day on the copy (as S1005's walk);
Darpan's list forced open. Pushes go to a stub file. Prints counts and medicine/dealer names only -- no person, no number.
Last line: S1010 walk N/N (or FAILED ...). --control: the same checks on the FROM files must go red.
Never imports from its own folder (F-1756); runs without node (F-1755: the drawn-page checks are skipped, said so, the walk decides)."""
import html as H, json, os, re, shutil, sqlite3, subprocess, sys, tempfile, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") not in (HERE, os.path.abspath("."))]
args = [a for a in sys.argv[1:] if not a.startswith("--")]
CONTROL = "--control" in sys.argv
FROMAPP = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--from=")), "")
APP, DBSRC, SPINE = args[0], args[1], args[2]
TMP = tempfile.mkdtemp(prefix="s1010walk_")
DB = os.path.join(TMP, "finance.db")
shutil.copy2(DBSRC, DB)
STUB = os.path.join(TMP, "push.jsonl")
os.environ.update(SPINE_DB=os.path.abspath(SPINE), ORDER_PUSH_STUB=STUB, FINANCE_DB=DB, PYTHONDONTWRITEBYTECODE="1")
sys.path.insert(0, os.path.abspath(APP))
RES = []


def ck(name, ok, info=""):
    RES.append((name, bool(ok)))
    print("%s %-4s %s" % ("PASS" if ok else "FAIL", name, info))


def guard(name, fn, info=""):
    try:
        ck(name, fn(), info)
    except Exception as e:                                     # noqa: BLE001
        ck(name, False, "%s -- %r" % (info, e))


import order_rules as o                                       # noqa: E402
import order_sheet as OS                                      # noqa: E402
con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
D = dt.date(2026, 11, 30)
for i in range(0, 15):
    d = D + dt.timedelta(days=i)
    if any(o.is_order_day(con, r, d) for r in o.rules(con)):
        D = d
        break
os.environ["ORDER_TODAY"] = D.isoformat()
o._today = lambda: D
OS.now = lambda: dt.datetime(D.year, D.month, D.day, 9, 0)
o.darpan_list_open = lambda c, now=None: True
DAY = D.isoformat()
con.execute("DELETE FROM order_proposal WHERE day=?", (DAY,))
for t in ("order_optional", "order_proposal_edit", "order_sysfinal"):
    if con.execute("SELECT 1 FROM sqlite_master WHERE name=?", (t,)).fetchone():
        con.execute("DELETE FROM %s WHERE day=?" % t, (DAY,))
con.execute("DELETE FROM order_notice WHERE day=?", (DAY,))
con.commit()
o.ensure(con)
con.execute("INSERT OR REPLACE INTO setting (key,value,note) VALUES ('order.s997','1','walk S1010')")
con.commit()
made = o.prepare_day(con, D)
con.commit()
print("the day: %s (%s); prepare_day: %s" % (DAY, D.strftime("%a"), str(made)[:80]))
import order_today as T                                       # noqa: E402
T.ensure(con)
con.commit()
ck("S0", getattr(T, "KIT", "") == "S1010_SYSORDER_FIRST" and hasattr(T, "sheet_html"), "order_today carries S1010 (kit %s)" % getattr(T, "KIT", "?"))


def P(viewer="owner"):
    return T.payload(con, viewer, "manoj" if viewer == "owner" else "")


p = P()
pd = P("darpan")
print("list: %d dealers, %d medicines, %d optional, %d ticked" % (p["n_suppliers"], p["n_lines"], p.get("optional_n", 0), p.get("ticked_n", 0)))
# ---- A  F-1825: an optional line nobody ticked says so
ob = next((b for b in p["suppliers"] if b["optional"]), None)
if ob is None:
    print("N/A  S1 S2: no optional line on this day")
else:
    ol = ob["optional"][0]
    dl_ = next(b for b in pd["suppliers"] if b["supplier_norm"] == ob["supplier_norm"])["optional"][0]
    ck("S1", [t["text"] for t in ol["tags"] if t["t"] == "opt"] == ["optional · not ticked"]
       and [t["text"] for t in dl_["tags"] if t["t"] == "opt"] == ["ज़रूरी नहीं"], "%s (%s): not ticked on both screens" % (ol["item"], ob["display"]))

    def _tick():
        r, c = T.act(con, "owner", "manoj", dict(do="tick", on=True, supplier_norm=ob["supplier_norm"], item=ol["item"]))
        q = P()
        b = next(b for b in q["suppliers"] if b["supplier_norm"] == ob["supplier_norm"])
        l = next(l for l in b["lines"] if l["item"] == ol["item"])
        qd = next(b for b in P("darpan")["suppliers"] if b["supplier_norm"] == ob["supplier_norm"])
        ld = next(l for l in qd["lines"] if l["item"] == ol["item"])
        okk = (c == 200 and any(t["text"].startswith("optional · ticked") for t in l["tags"]) and q["ticked_n"] == p["ticked_n"] + 1
               and any("टिक किया" in t["text"] for t in ld["tags"]))
        r2, c2 = T.act(con, "owner", "manoj", dict(do="tick", on=False, supplier_norm=ob["supplier_norm"], item=ol["item"]))
        if not ob["lines"]:                                       # the dealer had no other line: the tick made its ONLY line, and S644
            return okk and c2 == 409 and (r2 or {}).get("error") == "last_line"   # never empties a row -- the refusal is right (as S1005 W16)
        return okk and c2 == 200 and P()["ticked_n"] == p["ticked_n"]
    guard("S2", _tick, "ticked: 'optional · ticked by …' and the count +1; ticked out again (or, a dealer with no other line, refused as its last line)")
# ---- B  the order sheet
p = P()
pd = P("darpan")


def lines_of(q):
    return [(b, l) for b in q["suppliers"] if not b["held"] for l in b["lines"] if not l["held"]]


def opt_of(q):
    return [(b, l) for b in q["suppliers"] if not b["held"] for l in b["optional"]]


try:
    hs = T.sheet_html(con, "darpan", "")
    ho = T.sheet_html(con, "owner", "manoj")
except Exception as e:                                        # noqa: BLE001
    hs = ho = ""
    print("sheet_html: %r" % (e,))
ck("S3", hs.count("class='bx'") == len(lines_of(pd)) + len(opt_of(pd)) and all(H.escape(l["item"]) in hs for _b, l in lines_of(pd) + opt_of(pd))
   and all(H.escape(b["vendor"]) in hs for b in pd["suppliers"] if b["n"] or b["optional"]),
   "Darpan's sheet: every line and every optional line a box (%d + %d), every dealer named" % (len(lines_of(pd)), len(opt_of(pd))))
ck("S4", "ऑर्डर शीट" in hs and "बदलें" in hs and "window.print()" in hs and "Why" not in hs and "जाँचा:" in hs, "Darpan's sheet in Hindi: Change-to column, print button, checked-by line")
ck("S5", "Order sheet" in ho and "Change to" in ho and ho.count("class='bx'") == hs.count("class='bx'"), "his sheet in English, the same boxes")
ck("S6", all(re.search(r"\(%s\)" % re.escape(H.escape(t["text"])), hs) for _b, l in lines_of(pd) for t in l["tags"] if t["t"] == "old"),
   "an old line says so on the sheet")
# ---- C  the two doors
try:
    from flask import Flask
    app = Flask("w1")
    st = {"k": "owner"}
    T.init(app, lambda: (dict(user="manoj"), sqlite3.connect(DB), st["k"], None))
    c1 = app.test_client()
    r = c1.get("/finance/porders/today/sheet")
    ck("S7", r.status_code == 200 and r.mimetype == "text/html" and "Order sheet" in r.get_data(as_text=True), "his door: the sheet (200, html)")
    st["k"] = "staff"
    ck("S8", c1.get("/finance/porders/today/sheet").status_code == 403, "his door refuses staff")
    import darpan_kal as DK
    dw = {"w": ("staff", None)}
    DK._auth = lambda: (dict(user="darpan"), sqlite3.connect(DB), dw["w"], None)
    app2 = Flask("w2")
    app2.register_blueprint(DK.bp)
    c2 = app2.test_client()
    r = c2.get("/finance/darpan/kal/order/sheet")
    ck("S9", r.status_code == 200 and "ऑर्डर शीट" in r.get_data(as_text=True), "Darpan's door: the sheet in Hindi")
    dw["w"] = ("cash", "x")
    ck("S10", c2.get("/finance/darpan/kal/order/sheet").status_code == 403, "a cash recipient's login: refused")
    dw["w"] = ("staff", None)
    con.execute("UPDATE setting SET value='0' WHERE key='sysorder.on'"); con.commit()
    r = c2.get("/finance/darpan/kal/order/sheet")
    ck("S11", r.status_code == 200 and "बंद" in r.get_data(as_text=True), "switched off: a one-line page")
    con.execute("UPDATE setting SET value='1' WHERE key='sysorder.on'"); con.commit()
    c3 = sqlite3.connect(DB)
    c3.row_factory = sqlite3.Row
    pay = DK._s485_payload(c3, ("staff", None))
    ck("S12", "d1053" in pay and "sysorder" in pay and pay["sysorder"]["n_lines"] == pd["n_lines"], "Darpan's tab payload unchanged in shape")
except Exception as e:                                        # noqa: BLE001
    for n in ("S7", "S8", "S9", "S10", "S11", "S12"):
        ck(n, False, "doors: %r" % (e,))
    pay = None
# ---- D  the files' own words (static -- no node needed)
html = open(os.path.join(APP, "darpan_kal.html"), encoding="utf-8").read()
ck("S13", html.count('let S10="";') == 1 and html.count("let h=S10+(S10&&live10?") == 1 and html.count('id=\\"s1010marg\\"') + html.count('id="s1010marg"') == 1
   and html.count("h+=s1005Html(j.sysorder);") == 0, "Darpan's tab: the system's order drawn first, the Marg part folded")
ck("S14", html.count('href="/finance/darpan/kal/order/sheet"') == 1 and html.count("S5OPEN[sn]=true") == 1 and html.count("function s10table(") == 1
   and html.count("s10wide()?s10table(s,can)") == 1, "Darpan's tab: print link, dealers open, the PC table")
oh = getattr(T, "OWNER_HTML", "")
ck("S15", oh.count("var left=allTable(j,can);") == 1 and oh.count('href="/finance/porders/today/sheet"') == 2 and oh.count('id="s1005tb"') == 1
   and oh.count("return block(b,can);}).join") == 0, "his section: one table, the print link twice (open and final)")
# ---- E  the scripts run (node, when present)
NODE = shutil.which("node")
if NODE:
    js_owner = oh.split("<script>", 1)[1].split("</script>", 1)[0] if "<script>" in oh else ""
    payj = json.dumps(dict(P(), final=None, can_edit=True))
    stub = ("var EL={};var document={getElementById:function(i){if(!EL[i])EL[i]={innerHTML:'',focus:function(){},scrollIntoView:function(){}};return EL[i];}};"
            "var location={hash:''};var window={};function setTimeout(f){};"
            "var PAY=%s;function fetch(u){return Promise.resolve({ok:true,status:200,json:function(){return Promise.resolve(PAY);}});}\n" % payj)
    tail = ("\nfunction E2(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\"/g,'&quot;').replace(/'/g,'&#39;');}"
            "setImmediate(function(){var h=EL['s1005'].innerHTML;var all=[];PAY.suppliers.forEach(function(b){b.lines.forEach(function(l){all.push(l);});b.optional.forEach(function(l){all.push(l);});});"
            "var ok1=all.every(function(l){return h.indexOf(E2(l.item))>=0;})&&(h.match(/<tr class=\"gr\">/g)||[]).length===PAY.suppliers.length&&h.indexOf('<details class=\"dl\" data-sn')<0&&h.indexOf('Print order sheet')>0;"
            "window.s1005f('low');var h2=EL['s1005'].innerHTML;var hi=all.filter(function(l){return !l.optional&&!(l.days_left!=null&&l.days_left<=3)&&!l.ro;});"
            "var ok2=hi.length===0||hi.every(function(l){var n=all.filter(function(x){return x.item===l.item;}).length;return n>1||h2.indexOf('<b>'+E2(l.item)+'</b>')<0;});"
            "console.log((ok1?'RENDER_OK':'RENDER_BAD')+' '+(ok2?'FILTER_OK':'FILTER_BAD'));});")
    f1 = os.path.join(TMP, "o.js")
    open(f1, "w", encoding="utf-8").write(stub + js_owner + tail)
    out = subprocess.run([NODE, f1], capture_output=True, text=True, timeout=60)
    ck("S16", "RENDER_OK" in out.stdout, "his section draws every line in one table, one dealer row each, no fold (node) %s" % out.stderr[:120])
    ck("S17", "FILTER_OK" in out.stdout, "the Low-shelf filter leaves out a line with more than 3 days (node)")
    def render(htm, payo, wdt, tag, post=""):
        a_ = htm.index("function sellFirst(j){")
        b_ = htm.index("/* ---- S1005 end ---- */")
        stub2 = ("function esc(s){return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\"/g,'&quot;');}const oesc=s=>esc(s).replace(/'/g,'&#39;');"
                 "function oqty(q,u){return q+' '+(u==='strip'?'पत्ता':'नग');}function sec(h){return '<div class=\"sec\">'+h+'</div>';}"
                 "var EL={};function el(i){if(!EL[i])EL[i]={innerHTML:'',style:{}};return EL[i];}var window={innerWidth:%d,addEventListener:function(){}};"
                 "var OWNER_RO=false,OJ=null,OU='',OWD=['र','सो','मं','बु','गु','शु','श'];function oaddOpen(){}function oaddClose(){}async function oaddPick(){}function post(){}"
                 "function loadOrder(){}function toast(){}var OFLOW=null;function loadFlow(){}\n" % wdt)
        fj = os.path.join(TMP, "%s.js" % tag)
        open(fj, "w", encoding="utf-8").write(stub2 + htm[a_:b_] + "\nOJ=%s;OJ.me='staff';d1053Render();" % json.dumps(payo) + (post or "process.stdout.write(EL['order'].innerHTML);"))
        r_ = subprocess.run([NODE, fj], capture_output=True, text=True, timeout=60)
        if r_.returncode:
            print("  node %s: %s" % (tag, r_.stderr.strip()[:200]))
        return r_.stdout if not r_.returncode else None
    try:
        S = (pay or {}).get("sysorder") or {}
        live = json.loads(json.dumps(pay or {}))
        if live.get("d1053"):
            live["d1053"]["final"] = None
            live["d1053"]["sheet"]["present"] = True
        oks = []
        for wdt in (390, 1280):
            h = render(html, live, wdt, "d%d" % wdt) or ""
            i1, i2 = h.find('id="s1005"'), h.find('id="s1010marg"')
            ok = (i1 >= 0 and i2 > i1 and h.find("d53fin") > i2 and re.search(r'id="s1010marg"[^>]* open', h) is not None
                  and h.find('href="#s1010marg"') >= 0 and h.find("/finance/darpan/kal/order/sheet") > 0
                  and all(H.escape(b["display"]) in h for b in S.get("suppliers") or []))
            ok = ok and (('class="s10t"' in h) if wdt > 900 else len(re.findall(r'<details class="osup" data-sn="[^"]*" open', h)) == len(S.get("suppliers") or []))
            oks.append(ok)
        ck("S18", oks[0], "Darpan's phone: the system's order first, print link, every dealer open; the Marg part below, open, its पक्की inside (node)")
        ck("S19", oks[1], "Darpan's PC: the same in one table (node)")
        # the fold remembered: closed by hand stays closed on a re-render; new work opens it again
        mem = render(html, live, 390, "mem", "var a=/id=\"s1010marg\"[^>]* open/.test(EL['order'].innerHTML);S10MOPEN=false;d1053Render();"
                     "var b=/id=\"s1010marg\"[^>]* open/.test(EL['order'].innerHTML);OJ.d1053.wrong=(OJ.d1053.wrong||[]).concat([{url:'#',item:'X',vendor:'Y',stamp:'1',what:'z'}]);d1053Render();"
                     "var c=/id=\"s1010marg\"[^>]* open/.test(EL['order'].innerHTML);process.stdout.write(String(a)+String(b)+String(c));")
        ck("S23", mem == "truefalsetrue", "the Marg fold: open with work, stays closed once he closes it, opens again on new work (node) %s" % mem)
        if FROMAPP:
            fh = open(os.path.join(FROMAPP, "darpan_kal.html"), encoding="utf-8").read()
            bare = json.loads(json.dumps(pay or {}))
            bare.pop("sysorder", None)
            fr = json.loads(json.dumps(pay or {}))
            fr["frozen"] = True
            eq = []
            for pv in (bare, fr):
                x, y = render(fh, pv, 390, "fe"), render(html, pv, 390, "te")
                eq.append(x is not None and x == y)
            ck("S22", all(eq), "with no system order, and while frozen: the tab exactly as before (node, against the FROM page)")
        else:
            print("NOTE S22 not run: no --from=")
    except Exception as e:                                    # noqa: BLE001
        ck("S18", False, "node: %r" % (e,))
        ck("S19", False, "node: %r" % (e,))
    full = html.split("<script>", 1)[1].rsplit("</script>", 1)[0]
    f3 = os.path.join(TMP, "full.js")
    open(f3, "w", encoding="utf-8").write(full)
    ck("S20", subprocess.run([NODE, "--check", f3], capture_output=True, text=True).returncode == 0, "Darpan's whole page script parses (node)")
else:
    print("NOTE node absent -- S16-S20, S22, S23 (the drawn pages) not run here; the static checks S13-S15 decide")
# ---- F  final: the sheet says so
def _fin():
    r, c = T.act(con, "owner", "manoj", dict(do="final"))
    f = T._final(con, DAY)
    sb = next(b for b in f["snapshot"] if b["lines"])
    sl = sb["lines"][0]
    row = con.execute("SELECT rowid, lines FROM order_proposal WHERE day=? AND supplier_norm=? AND status='open' AND kind=?", (DAY, sb["supplier_norm"], sl["kind"])).fetchone()
    ls = json.loads(row[1])
    for l in ls:
        if l.get("item") == sl["item"]:
            l["qty"] = int(sl["qty"]) + 7                     # the store moves after the final (as a re-make before 13:00 may)
    con.execute("UPDATE order_proposal SET lines=? WHERE rowid=?", (json.dumps(ls), row[0])); con.commit()
    h1, h2 = T.sheet_html(con, "darpan", ""), T.sheet_html(con, "owner", "manoj")
    want = "<b>%s</b></td><td></td><td></td><td></td><td><b>%s " % (H.escape(sl["item"]), sl["qty"])
    moved = "<b>%s " % (int(sl["qty"]) + 7)
    return (c == 200 and "यह पक्की सूची है" in h1 and "this is the final list" in h2 and want in h1 and want in h2
            and h1.count("class='bx'") == f["n_lines"] and moved not in h1.split(H.escape(sl["item"]), 1)[1][:200])
guard("S21", _fin, "made final, then the store moved: both sheets print the final snapshot, not the moved line")
shutil.rmtree(TMP, ignore_errors=True)
n_ok = sum(1 for _n, ok in RES if ok)
print("S1010 walk %d/%d%s" % (n_ok, len(RES), "" if n_ok == len(RES) else " FAILED: " + " ".join(n for n, ok in RES if not ok)))
sys.exit(0 if n_ok == len(RES) else 1)
