#!/usr/bin/env python3
"""S1132_RECEPTION_CARD_BOOK walk: python walk_s1132.py FIN_DIR OLD_FIN_DIR FINANCE_DB_COPY [--control] -> each check, then 'S1132 walk n/m'
(with --control: 'CONTROL: r/m went red as they must'). Works on COPIES made in a temp folder: the copy is set back to Thu 03-12-2026 13:30,
Darpan's Marg sheet 17 not yet ordered (that day's orders and their book lines taken out OF THE COPY), a few made-up book lines laid (S1127's
scene). Reception's screen through a test Flask app with porders' own mount (S1014's fold included). Never on a live path; nothing outside
the temp folder is written."""
import datetime as dt, hashlib, html, json, os, re, shutil, sqlite3, subprocess, sys, tempfile

fin, old, src = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv[4:]
tmp = tempfile.mkdtemp(prefix="s1132w_")
NOW = dt.datetime(2026, 12, 3, 13, 30)
DAY = "2026-12-03"
PSN = "SHIVAAZ FORMULATIONS"
CALLV = "DAANSHI PHARMA"   # made a call dealer in the child (its Order-WhatsApp number hidden from the phone book reader)


def scene(db):
    """The copy as Darpan's tab stood at 13:30 on 03-12 (sheet 17 in, nothing ordered) + made-up book lines."""
    con = sqlite3.connect(db)
    ids = [r[0] for r in con.execute("SELECT id FROM purchase_order WHERE created_at>=?", (DAY + "T13:20",))]   # that day's orders and every later one
    con.execute("DELETE FROM order_sheet_line WHERE first_sheet>17")                                         # a later Marg sheet: out of the copy
    con.execute("UPDATE order_sheet_line SET last_sheet=17 WHERE last_sheet>17")
    con.execute("DELETE FROM order_sheet WHERE id>17")
    q = ",".join("?" * len(ids))
    if ids:
        con.execute("UPDATE order_sheet_line SET state='to_order', order_id=NULL WHERE order_id IN (%s)" % q, ids)
        con.execute("DELETE FROM purchase_order_line WHERE order_id IN (%s)" % q, ids)
        con.execute("DELETE FROM purchase_order WHERE id IN (%s)" % q, ids)
        con.execute("DELETE FROM order_book_line WHERE order_id IN (%s)" % q, ids)
    con.execute("DELETE FROM order_d1053_final WHERE sheet_key='sheet:17' OR day=?", (DAY,))
    con.execute("DELETE FROM order_day_road WHERE day=?", (DAY,))   # a Marg-sheet day only (that day's system road taken out of the copy)
    sn = (PSN, PSN)
    V = "WALK OTHER DEALER S1127"
    con.execute("DELETE FROM order_book_line WHERE line_id=353")
    for lid, s, v, item, day, packs, came, st in (
            (353, sn[0], sn[1], "CROCAL", "2026-11-30", 5, 2, "still_to_come"),
            (990102, sn[0], sn[1], "WALKMED PEND B", DAY, 3, 0, "on_the_way"),
            (990103, sn[0], sn[1], "WALKMED PEND C", "2026-11-30", 2, 0, "came"),
            (990104, V, V, "WALKMED PEND D", "2026-12-01", 4, 0, "on_the_way")):
        con.execute("INSERT INTO order_book_line (line_id, order_id, sn, vendor, item, item_key, day, at, packs, pack_size, came_packs, state, reason) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", (lid, 142 if lid == 353 else 99000 + lid % 100, s, v, item, item, day, day + "T12:00:00", packs, 10, came, st, "walk"))
    con.commit()
    con.close()
    return sn



CHILD = r'''
import datetime as dt, json, os, re, sys
fin, db, mode = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, fin)
os.environ["ORDER_TODAY"] = "2026-12-03"
import sqlite3, flask
import order_sheet as OS
NOW = dt.datetime(2026, 12, 3, 13, 30)
OS.now = lambda: NOW
OS.today = lambda: NOW.date()
_bc = OS.book_card
def _book_card(con, vendor):
    c, w, s, o = _bc(con, vendor)
    return (c, "", s, o) if str(vendor).upper().startswith("DAANSHI") else (c, w, s, o)
OS.book_card = _book_card
import porders, darpan_kal as K
import order_d1053 as D
app = flask.Flask("w"); app.secret_key = "walk"
ROLE = {"r": "maker", "u": "reception"}
def dbg():
    try:
        g = flask.g._get_current_object()
        if getattr(g, "_c", None) is None:
            g._c = sqlite3.connect(db, timeout=10); g._c.row_factory = sqlite3.Row
        return g._c
    except RuntimeError:
        c = sqlite3.connect(db, timeout=10); c.row_factory = sqlite3.Row; return c
def req(*roles, **kw):
    return dict(user=ROLE["u"], roles=[ROLE["r"]]), None
porders.init(app, dbg, req, unit="medical")
K.init(app, dbg, req)
cl = app.test_client()
def setv(k, v):
    c = dbg(); c.execute("INSERT OR REPLACE INTO setting (key, value) VALUES (?, ?)", (k, v)); c.commit(); c.close()
def page():
    r = cl.get("/finance/porders/s454/order"); return [r.status_code, r.get_data(as_text=True)]
out = {}
setv("book.pages", "wa,darpan"); out["off"] = page()
setv("book.pages", "wa,darpan,reception"); out["pre"] = page()
c = dbg()
es = OS.entries(c)
out["cards"] = [[e["sn"], e["vendor"], len(e["lines"]), [l["item"] for l in e["lines"]]] for e in es]
sh = next((e for e in es if e["sn"] == "SHIVAAZ FORMULATIONS"), None)
out["sh_pend"] = OS.s1125_pending(c, sh["vendor"], sh["lines"]) if sh else None
out["alive"] = list(OS.phone_state(c))
try:
    import porders_s454 as PS
    out["returns"] = PS._d541().returns_html(c, False) or ""
except Exception as e:
    out["returns"] = "ERR %r" % (e,)
out["older"] = [s["vendor"] for s in D.sent_record(c) if str(s.get("day") or "") < "2026-12-03"]
c.close()
ROLE.update(u="darpan")
r = cl.post("/finance/darpan/kal/api/order/d1053", json=dict(do="final")); out["final"] = [r.status_code, (r.get_json() or {}).get("ok")]
ROLE.update(u="reception")
out["ok"] = page()
r = cl.get("/finance/porders/s454/order/whatsapp"); out["confirm"] = r.status_code
dn = next((e for e in es if e["vendor"].upper().startswith("DAANSHI")), None)
try:                       # the shared reception login says who is working (S441's cookie), as the picker sets it on the phone
    cl.set_cookie("clinic_who", "shivani")
except TypeError:
    cl.set_cookie("localhost", "clinic_who", "shivani")
r = cl.post("/finance/porders/api/s454/ordered", json=dict(sn=dn["sn"] if dn else "")); out["called"] = [r.status_code, (r.get_json() or {})]
out["after"] = page()
ROLE.update(r="checker", u="manoj"); out["owner"] = page(); ROLE.update(r="maker", u="reception")
r = cl.get("/finance/darpan/kal/api/order"); out["darpan"] = [r.status_code, bool((r.get_json() or {}).get("book"))]
try:
    import reception_book as RB
    real = RB.model
    RB.model = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("walk fault"))
    out["fault"] = page()
    RB.model = real
except ImportError:
    out["fault"] = [0, ""]
setv("order.d1053", "0"); out["notlive"] = page(); setv("order.d1053", "1")
setv("book.pages", "wa,darpan"); out["off2"] = page()
print("JSON:" + json.dumps(out, default=str))
'''


def child(findir, db):
    p = os.path.join(tmp, "child.py")
    with open(p, "w") as f:
        f.write(CHILD)
    env = dict(os.environ, PYTHONHASHSEED="0", PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, "-B", p, findir, db, "run"], capture_output=True, text=True, env=env, timeout=170)
    line = next((x for x in r.stdout.splitlines() if x.startswith("JSON:")), None)
    if line is None:
        print(r.stdout[-1500:], r.stderr[-2500:])
        return {}
    return json.loads(line[5:])


res = []


def ok(name, cond, why=""):
    res.append(bool(cond))
    print("%s %s %s" % ("PASS" if cond else "FAIL", name, str(why)[:300]))


def h(pg):
    return pg[1] if isinstance(pg, list) and len(pg) > 1 else ""


def md5(s):
    return hashlib.md5(s.encode("utf-8")).hexdigest()


def rows(t):
    return re.findall(r'<div class="ln rbd" data-sn="([^"]*)" data-kind="([a-z]+)">(.*?)</div></div>(?=<div class="ln rbd"|<div class="rbbtn"|<div class="mut"|<details|<div class="rblnk"|<div class="ok"|</div></body>|$)', t, re.S)


def row_of(t, sn):
    return next(((k, b) for s, k, b in rows(t) if s == sn), (None, ""))


try:
    db1 = os.path.join(tmp, "new.db"); shutil.copy(src, db1); scene(db1)
    db0 = os.path.join(tmp, "old.db"); shutil.copy(src, db0); scene(db0)
    N = child(fin, db1)
    O = child(old, db0) if not CONTROL else N
    pre, okp, aft, own = h(N.get("pre")), h(N.get("ok")), h(N.get("after")), h(N.get("owner"))
    cards = N.get("cards") or []
    ok("W01 the screen answers on every step", all((N.get(k) or [0])[0] == 200 for k in ("off", "pre", "ok", "after", "owner", "fault", "notlive", "off2")),
       [(k, (N.get(k) or [0])[0]) for k in ("off", "pre", "ok", "after", "owner", "fault", "notlive", "off2")])
    ok("W02 'reception' off: the screen byte for byte as the live code draws it", h(N.get("off")) and md5(h(N.get("off"))) == md5(h(O.get("off"))) and "s1132" not in h(N.get("off")))
    ok("W03 on: the new screen (title, no Kholiye, no old card, no message text)", 'आज के ऑर्डर' in pre and "Kholiye" not in pre and 'class="card"' not in pre
       and "Kripya maal" not in pre and 'class="sb nums"' not in pre)
    ok("W04 before Darpan's OK: the wait line and WhatsApp locked", 'id="s1132wait"' in pre and re.search(r'<button class="big" id="waall" disabled>WhatsApp सब को भेजो \(band\)</button>', pre))
    rs = rows(pre)
    ok("W05 one line per dealer card, every card there", len(cards) >= 3 and sorted(s for s, k, b in rs if k in ("wa", "call", "line")) == sorted(c[0] for c in cards),
       (len(rs), len(cards)))
    ok("W06 each line counts that card's medicines", cards and all(("— %d दवा" % c[2]) in row_of(pre, c[0])[1] for c in cards))
    sp = N.get("sh_pend") or []
    ok("W07 SHIVAAZ: + pending from the message's own reader (30-11-2026)", sp and len(sp) == 1 and "<b>%d pending (30-11-2026)</b>" % len(sp[0][1]) in row_of(pre, PSN)[1], sp)
    ok("W08 a dealer without pending shows none", any(c[0] != PSN and row_of(pre, c[0])[0] and "pending" not in row_of(pre, c[0])[1] for c in cards))
    dn = next((c for c in cards if c[1].upper().startswith("DAANSHI")), None)
    k, b = row_of(pre, dn[0]) if dn else (None, "")
    ok("W09 the call dealer: tag, List dekho fold with its medicines, Call ho gaya", k == "call" and '<span class="rbtag">call</span>' in b and "List dekho ▾" in b
       and "Call ho gaya" in b and all(it in b for it in dn[3]) and "<details" in b, k)
    ok("W10 a WhatsApp dealer not sent yet: 'अभी नहीं गया'", any(row_of(pre, c[0])[0] == "wa" and "अभी नहीं गया" in row_of(pre, c[0])[1] for c in cards))
    ok("W11 Darpan's OK made", N.get("final") == [200, True], N.get("final"))
    ok("W12 after the OK: 'Darpan ka OK · Thu 03-12-2026 13:30 ✓'", 'id="s1132ok">Darpan ka OK · Thu 03-12-2026 13:30 ✓<' in okp and 's1132wait' not in okp)
    al = (N.get("alive") or [False])[0]
    ok("W13 after the OK: WhatsApp all opens the confirm screen (or says why the phone is off)",
       ('<a class="big" id="waall" href="/finance/porders/s454/order/whatsapp">WhatsApp सब को भेजो</a>' in okp) if al else ('id="waall" disabled' in okp and 'id="waoff"' in okp), al)
    ok("W14 the confirm screen still answers", N.get("confirm") == 200, N.get("confirm"))
    ok("W15 Call ho gaya orders by call (the existing door)", (N.get("called") or [0])[0] == 200 and (N.get("called") or [0, {}])[1].get("ok"), N.get("called"))
    k2, b2 = row_of(aft, dn[0]) if dn else (None, "")
    ok("W16 after the call: that dealer's line says 'Call se order 13:30' with its count", k2 == "sent" and "Call se order" in b2 and ("— %d दवा" % dn[2]) in b2
       and not any(s == dn[0] and kk == "call" for s, kk, _b in rows(aft)), k2)
    ol = N.get("older") or []
    ok("W17 earlier days' orders not arrived: a closed fold with their count", (not ol and "s1132old" not in pre) or
       ('<details class="rbold" id="s1132old"><summary>पहले भेजा — माल नहीं आया · %d ▾</summary>' % len(ol)) in pre, ol)
    ok("W18 माल आया — bill साथ नहीं आया opens the Maal aaya? screen", '<a class="big out" id="s1132maal" href="/finance/porders/s454/maal">माल आया — bill साथ नहीं आया</a>' in aft)
    ok("W19 the owner reads it in English", 'lang="en"' in own[:200] and "Darpan's OK · Thu 03-12-2026 13:30 ✓" in html.unescape(own) and "Today's orders" in html.unescape(own))
    rt = N.get("returns") or ""
    ok("W20 reception's returns (S941) kept on the new screen", not rt.startswith("ERR") and (rt == "" or rt in pre), rt[:80])
    ok("W21 S1014's wapsi fold kept as before", ("s1014rec" in h(O.get("off"))) == ("s1014rec" in pre))
    ok("W22 any fault: the screen as before", "s1132" not in h(N.get("fault")) and ("Kholiye" in h(N.get("fault")) or 'class="card"' in h(N.get("fault"))))
    ok("W23 Darpan's flow not live: the screen as before", "s1132" not in h(N.get("notlive")))
    ok("W24 Darpan's tab still answers with its book", N.get("darpan") == [200, True], N.get("darpan"))
    ok("W25 off again after use: the old screen", "s1132" not in h(N.get("off2")) and "आज के ऑर्डर" not in h(N.get("off2")))
finally:
    shutil.rmtree(tmp, ignore_errors=True)

if CONTROL:
    red = sum(1 for x in res if not x)
    print("CONTROL: %d/%d went red as they must" % (red, len(res)))
else:
    print("S1132 walk %d/%d" % (sum(res), len(res)))
