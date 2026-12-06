#!/usr/bin/env python3
"""S1136_OWNER_BOOK_CACHE walk (S1134's walk + W21): python walk_s1136.py FIN_DIR OLD_FIN_DIR FINANCE_DB_COPY [--control] -> each check, then 'S1134 walk n/m'
(with --control: 'CONTROL: r/m went red as they must'). Works on COPIES in a temp folder. His page /finance/porders/flow through a test
Flask app with porders' own mount (order_flow's S1005/S1014 wrappers included), the new files beside the live ones; the clock set to
Thu 03-12-2026 13:30 (ORDER_TODAY) so the day line reads reception's own model. Never on a live path; nothing outside the temp folder
is written."""
import datetime as dt, json, os, re, shutil, sqlite3, subprocess, sys, tempfile

fin, old, src = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv[4:]
tmp = tempfile.mkdtemp(prefix="s1136w_")
TODAY = "2026-12-03"

CHILD = r'''
import datetime as dt, json, os, re, sys
fin, db, ro = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, fin)
os.environ["ORDER_TODAY"] = "2026-12-03"
import sqlite3, flask
import order_sheet as OS
NOW = dt.datetime(2026, 12, 3, 13, 30)
OS.now = lambda: NOW
OS.today = lambda: NOW.date()
import porders
app = flask.Flask("w"); app.secret_key = "walk"
ROLE = {"r": "checker", "u": "manoj"}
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
cl = app.test_client()
def setv(k, v):
    c = sqlite3.connect(db); c.execute("INSERT OR REPLACE INTO setting (key, value) VALUES (?, ?)", (k, v)); c.commit(); c.close()
def get(u):
    r = cl.get(u); return [r.status_code, r.get_data(as_text=True)]
out = {}
setv("book.pages", "wa,darpan,reception"); out["off"] = get("/finance/porders/flow")
setv("book.pages", "wa,darpan,reception,owner")
out["on"] = get("/finance/porders/flow")
for d in ("2026-11-29", "2026-11-30", "2026-12-02", "2026-12-05", "2026-12-07", "junk", "2026-08-01"):
    out["d_" + d] = get("/finance/porders/flow?bday=" + d)
    try:
        import darpan_book as _DB
        out["ck_" + d] = (_DB._CACHE.get("key") or [None])[0]
    except Exception as _e:
        out["ck_" + d] = "ERR %r" % (_e,)
out["rec"] = get("/finance/porders/flow?rec=1")
out["recep"] = get("/finance/porders/s454/order")
out["oldpage"] = get("/finance/porders?old=1")
ROLE.update(r="maker", u="shavez"); out["shavez"] = get("/finance/porders/flow"); ROLE.update(r="checker", u="manoj")
try:
    import owner_book as O
    _m = O.model
    def boom(*a, **k): raise RuntimeError("walk fault")
    O.model = boom; out["fault"] = get("/finance/porders/flow"); O.model = _m
    c = sqlite3.connect("file:%s?mode=ro" % ro, uri=True); c.row_factory = sqlite3.Row
    out["models"] = {}
    w = sqlite3.connect(db); w.row_factory = sqlite3.Row
    for d in ("2026-11-30", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-05"):
        cc = w if d == "2026-12-03" else c          # today reads reception's own model (its readers keep their settings rows): a writable copy
        t0 = cc.total_changes
        m = O.model(cc, dt.date.fromisoformat(d))
        out.setdefault("changes", {})[d] = cc.total_changes - t0
        out["models"][d] = dict(line=m["line"], info=[[i["kind"], i["item"]] for i in m["info"]],
                                closed=[[l["item"], l["sn"], l["state"], l["reason"]] for l in m["closed"]], other=len(m["other"]))
    import reception_book as RB
    rm = RB.model(w)
    out["rb"] = [[r["sn"] or r["vendor"], r["n"], sum(int(k) for _d, k in (r.get("pend") or [])), r["kind"]] for r in rm["rows"]]
    c.close(); w.close()
except Exception as e:
    out["fault"] = out.get("fault") or [0, ""]
    out["models_err"] = repr(e)
print("JSON" + json.dumps(out))

'''

def run(d, db, ro):
    p = os.path.join(tmp, "child.py")
    open(p, "w").write(CHILD)
    r = subprocess.run([sys.executable, "-W", "ignore", "-B", p, d, db, ro], capture_output=True, text=True, timeout=600,
                       env=dict(os.environ, PYTHONHASHSEED="0", TZ="Asia/Kolkata"))
    line = [l for l in r.stdout.splitlines() if l.startswith("JSON")]
    if not line:
        print((r.stderr or "")[-1500:])
        return None
    return json.loads(line[-1][4:])

db_new, db_old, ro = os.path.join(tmp, "n.db"), os.path.join(tmp, "o.db"), os.path.join(tmp, "ro.db")
for t in (db_new, db_old, ro, ro + ".o"):
    shutil.copyfile(src, t)
code = fin if not CONTROL else old
N = run(code, db_new, ro)
O = run(old, db_old, ro + ".o")
res = []
def ok(name, cond, why=""):
    res.append(bool(cond)); print(("ok   " if cond else "FAIL ") + name + ("" if cond else "  -- " + str(why)[:300]))

END = r'(?=<div id="s1070"|<div style="max-width:1080px;margin:0 auto;padding:8px 12px">)'
def strip(h):
    return re.sub(r"<style>#s1134.*?" + END, "", h, flags=re.S)
def secof(h):
    return re.search(r'<div id="s1134".*?' + END, h or "", re.S)
def body(x):
    return x[1] if x else ""
def norm(h):            # the old grouped view prints ages from the wall clock: compare without digits that move
    return re.sub(r"\d+ (?:days?|min)", "#", h)

if N is None:
    print("S1134 walk 0/1"); sys.exit(1)
sec = secof(body(N["on"]))
con = sqlite3.connect(src); con.row_factory = sqlite3.Row
ok("W01 off ('owner' not in book.pages): his page exactly as the live version draws it", N["off"][0] == 200 and norm(N["off"][1]) == norm(O["off"][1]), "differs")
B2 = body(N["on"])
ok("W02 on, his login: the section once, first under the purchase navigation -- above the page's own blocks (S1070's dressing kept)",
   N["on"][0] == 200 and B2.count('id="s1134"') == 1 and 'id="s1070"' in B2 and B2.index('id="s1134"') < B2.index('id="s1070"')
   and B2.index('id="s1134"') < B2.index('id="s937sheet"') and ('id="s1060nav"' not in B2 or B2.index('id="s1060nav"') < B2.index('id="s1134"')), "placement")
def first_diff(a, b):
    i = next((k for k in range(min(len(a), len(b))) if a[k] != b[k]), min(len(a), len(b)))
    return "at %d: new %r | old %r" % (i, a[max(0, i - 60):i + 120], b[max(0, i - 60):i + 120])
ok("W03 with the section taken out, the rest of his page is the live version's page", norm(strip(body(N["on"]))) == norm(strip(O["on"][1])),
   first_diff(norm(strip(body(N["on"]))), norm(strip(O["on"][1]))))
ok("W04 the section has no button, no form, no tap -- nothing asks him anything",
   sec is not None and not re.search(r"<button|<form|onclick|<input|fetch\(", sec.group(0)), "a control in the section")
M = N.get("models") or {}
def sql_day(d):
    rows = con.execute("SELECT id, supplier_norm, vendor, order_via FROM purchase_order WHERE order_src='s454' AND status IN ('sent','received') "
                       "AND COALESCE(order_via,'')<>'paper' AND substr(created_at,1,10)=?", (d,)).fetchall()
    n = sum(con.execute("SELECT COUNT(*) FROM purchase_order_line WHERE order_id=?", (r[0],)).fetchone()[0] for r in rows)
    return len({r[1] or r[2] for r in rows}), n, sum(1 for r in rows if not str(r[3] or "").startswith("whatsapp"))
for d in ("2026-11-30", "2026-12-02"):
    m = M.get(d) or {}
    dl, n, calls = sql_day(d)
    ok("W05 %s: dealers / medicines / calls on the day line = that day's orders counted apart (%d . %d . %d)" % (d, dl, n, calls),
       m and m["line"]["dealers"] == dl and m["line"]["meds"] == n and (("%d by call" % calls) in m["line"]["text"] if calls else "by call" not in m["line"]["text"]), m and m["line"])
ok("W06 30-11: Darpan's OK and the WhatsApps' last send time on the line, as the tables hold them",
   "Order OK given 14:39 (Darpan)" in (M.get("2026-11-30") or {}).get("line", {}).get("text", "") and "WhatsApps sent 15:01" in (M.get("2026-11-30") or {}).get("line", {}).get("text", ""),
   (M.get("2026-11-30") or {}).get("line"))
T = M.get("2026-12-03") or {}
rb = N.get("rb") or []
ok("W07 today (03-12 13:30): dealers / medicines / pending on his line = reception's own screen's rows (%d rows)" % len(rb),
   T and T["line"]["from_reception"] and T["line"]["dealers"] == len({r[0] for r in rb}) and T["line"]["meds"] == sum(r[1] for r in rb)
   and T["line"]["pending"] == sum(r[2] for r in rb), (T.get("line"), rb[:4]))
for d in ("2026-12-02", "2026-12-05"):
    m = M.get(d) or {}
    lo = (dt.date.fromisoformat(d) - dt.timedelta(days=6)).isoformat()
    fl = {(r[0], r[1]) for r in con.execute("SELECT sn, item FROM order_book_event WHERE kind='flag' AND substr(at,1,10) BETWEEN ? AND ?", (lo, d))}
    got = {i[1] for i in m.get("info", []) if i[0] == "flag"}
    ok("W08 %s: every rule-5 flag of the last 7 days is on the page, none older (%d)" % (d, len(fl)), got == {f[1] for f in fl}, (got, fl))
    oo = set()
    for r in con.execute("SELECT item, reason, day FROM order_book_line WHERE state='out_of_stock'"):
        mm = re.search(r"said (\d\d)-(\d\d)", r[1] or "")
        if mm:
            sd = dt.date(int(d[:4]) if int(mm.group(2)) <= int(d[5:7]) else int(d[:4]) - 1, int(mm.group(2)), int(mm.group(1)))
            if lo <= sd.isoformat() <= d:
                oo.add(r[0])
    got = {i[1] for i in m.get("info", []) if i[0] == "oos"}
    ok("W09 %s: every dealer's out-of-stock said in the last 7 days is on the page, none older (%d)" % (d, len(oo)), got == oo, (got, oo))
for d in ("2026-12-03", "2026-12-05"):
    m = M.get(d) or {}
    want = {r[0] for r in con.execute("SELECT item FROM order_book_line WHERE state='came' AND arrived_day=?", (d,))}
    prev = (dt.date.fromisoformat(d) - dt.timedelta(days=1)).isoformat()
    want |= {r[0] for r in con.execute("SELECT item FROM order_book_line WHERE state='dropped' AND reason LIKE '%not supplied -- dropped%' AND drop_day=?", (prev,))}
    for r in con.execute("SELECT l.item, l.reason FROM order_book_line l WHERE state='dropped' AND reason LIKE '%ordered again%'"):
        mm = re.search(r"\(order (\d+)\)", r[1])
        if mm and (con.execute("SELECT substr(created_at,1,10) FROM purchase_order WHERE id=?", (int(mm.group(1)),)).fetchone() or [""])[0] == d:
            want.add(r[0])
    got = {l[0] for l in m.get("closed", [])}
    ok("W10 %s: closed on the day = the book's lines that came that day, dropped past their window the day before, or were ordered again that day (%d)" % (d, len(want)),
       got == want, (sorted(got ^ want))[:6])
    ok("W11 %s: every closed line carries the book's own reason, word for word" % d,
       all(l[3] and con.execute("SELECT 1 FROM order_book_line WHERE item=? AND reason=?", (l[0], l[3])).fetchone() for l in m.get("closed", [])), "a reason missing")
ok("W12 his section read for five days without a fault: four on a READ-ONLY copy, today on a copy -- not one row changed",
   not N.get("models_err") and len(M) == 5 and set((N.get("changes") or {}).values()) == {0}, (N.get("models_err"), N.get("changes")))
s6 = secof(body(N.get("d_2026-11-29")))
ok("W13 Sun 29-11 (?bday): 'Sunday — no ordering' on the day line, nothing else claimed", s6 is not None and "Sunday — no ordering" in s6.group(0) and "Order OK" not in s6.group(0), s6 and s6.group(0)[:300])
for k in ("d_2026-12-07", "d_junk", "d_2026-08-01"):
    ok("W14 %s: a day after today, garbage or older than 60 days opens today" % k[2:], body(N.get(k)).count('data-day="2026-12-03"') == 1, "not today")
ok("W15 ?rec=1 (reception's strip preview) exactly as before", norm(body(N["rec"])) == norm(body(O["rec"])), "differs")
ok("W16 reception's order screen and the old page (?old=1) exactly as before", norm(body(N["recep"])) == norm(body(O["recep"])) and norm(body(N["oldpage"])) == norm(body(O["oldpage"])), "differs")
ok("W17 Shavez (allowed on the page) sees no section -- his login only", N["shavez"][0] == 200 and 'id="s1134"' not in body(N["shavez"]), N["shavez"][0])
ok("W18 a fault inside the section: the page exactly as the live version draws it", N.get("fault") and N["fault"][0] == 200 and 'id="s1134"' not in body(N["fault"]) and norm(body(N["fault"])) == norm(strip(O["on"][1])), "fault leaks")
ok("W19 the day before / after links walk the days; today has no 'after' link", sec is not None and "bday=2026-12-02" in sec.group(0) and "bday=2026-12-04" not in sec.group(0)
   and "bday=2026-12-01" in body(N.get("d_2026-12-02")) and "bday=2026-12-03" in body(N.get("d_2026-12-02")), "links")
ok("W20 English only on his section (no Devanagari)", sec is not None and not re.search(r"[ऀ-ॿ]", sec.group(0)), "Hindi found")
ok("W21 viewing a past day leaves darpan_book's shared stock cache keyed to TODAY (Darpan's tab keeps its cache)",
   N.get("ck_2026-12-05") == TODAY and N.get("ck_2026-11-30") == TODAY, (N.get("ck_2026-11-30"), N.get("ck_2026-12-05")))
con.close()
n, t = sum(res), len(res)
shutil.rmtree(tmp, ignore_errors=True)
if CONTROL:
    print("CONTROL: %d/%d went red as they must" % (t - n, t))
else:
    print("S1136 walk %d/%d" % (n, t))
