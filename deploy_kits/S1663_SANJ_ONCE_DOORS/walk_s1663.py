"""S1663_SANJ_ONCE_DOORS walk -- LIVE SHAPE: the real six modules mounted on a Flask app with the real once_save (S1659), on a COPY of
finance.db. env FIN = folder of the finance modules to test (once_save.py beside them), DB = the copy (written to). Exit 0 only all green.
Reads no patient data; prints counts and paths only."""
import os, sys, json, re, sqlite3, subprocess, shutil, tempfile, datetime as dt
FIN, DBP = os.environ["FIN"], os.environ["DB"]
sys.path.insert(0, FIN); os.chdir(FIN)
os.environ["ONCE_DB"] = os.path.join(tempfile.mkdtemp(), "save_once.db")
os.environ["ONCE_OFF"] = os.path.join(tempfile.mkdtemp(), "off")
# GUARD: on the server this walk must never open a live database -- only the copy, its own key store, and files under the walk's folders
_real_connect = sqlite3.connect
_OKDIRS = [os.path.realpath(FIN), os.path.realpath(tempfile.gettempdir()), os.path.realpath(os.path.dirname(DBP))]
def _guard(db, *a, **k):
    s = str(db)
    path = s[5:].split("?")[0] if s.startswith("file:") else s
    rp = os.path.realpath(path) if path not in ("", ":memory:") else ""
    if rp and not any(rp == d or rp.startswith(d + os.sep) for d in _OKDIRS):
        raise sqlite3.OperationalError("walk guard: %s is not the walk's copy" % path)
    return _real_connect(db, *a, **k)
sqlite3.connect = _guard
from flask import Flask, g
import once_save
R = []
def ok(name, cond, note=""):
    R.append((name, bool(cond))); print("%-4s %s %s" % ("OK" if cond else "RED", name, note))
app = Flask("walk")
app.secret_key = "walk"
def db():
    if "db" not in g:
        g.db = sqlite3.connect(DBP, timeout=30); g.db.row_factory = sqlite3.Row
    return g.db
@app.teardown_appcontext
def _close(e):
    c = g.pop("db", None)
    if c is not None: c.close()
USER = dict(user="manoj", role="owner", roles=["checker", "maker", "viewer", "owner", "admin"])
def require(*roles, unit="medical"): return dict(USER), None
once_save.init(app, lambda: "walk")
MODS = ["hub_cash", "darpan_kal", "darpan_app", "stock_app", "purchase_app", "returns_desk"]
import importlib
for m in MODS:
    try:
        importlib.import_module(m).init(app, db, require, unit="medical")
        print("     mounted", m)
    except Exception as ex:
        print("     NOT mounted", m, type(ex).__name__, str(ex)[:120])
# S1 static: each file carries its one block inside init
for m in MODS:
    t = open(os.path.join(FIN, m + ".py"), encoding="utf-8").read()
    i = t.find("\ndef init("); j = t.find("\ndef ", i + 1)
    ok("S1 %s cover block in init" % m, t.count("S1663_SANJ_ONCE_DOORS") == 1 and i < t.find("S1663_SANJ_ONCE_DOORS") < j)
sanj = [rx.pattern for o, rx in once_save.EXTRA if o == "sanj"]
ok("W1 six sanj patterns added", len(sanj) == 6, str(len(sanj)))
DOORS = ["/finance/sanjeevni/api/day-entry", "/finance/sanjeevni/api/day-entry/remove",
         "/finance/darpan/kal/api/handover", "/finance/darpan/api/handover", "/finance/darpan/kal/api/claim-answer",
         "/finance/stock/api/voucher", "/finance/stock/api/pad/vouchers/7/make", "/finance/stock/api/pad/vouchers/7/entered",
         "/finance/stock/api/pad/commit", "/finance/stock/api/pad/decide",
         "/finance/purchase/api/order", "/finance/purchase/api/pay-verify",
         "/finance/returns/desk/api/slip", "/finance/returns/desk/api/slip/settle", "/finance/returns/desk/api/slip/void"]
NOT = ["/finance/darpan/kal/api/order", "/finance/stock/api/pad/vouchers/7/2.xlsx", "/finance/returns/desk/api/slips",
       "/finance/sanjeevni/api/day-entry/x", "/finance/purchase/api/orders", "/finance/stock/api/voucherx", "/finance/darpan/kal/api/handoverx",
       "/x/finance/sanjeevni/api/day-entry", "/finance/stock/api/pad/vouchers/a/make"]
adapter = app.url_map.bind("localhost")
for p in DOORS:
    try:
        ep, _ = adapter.match(p, method="POST"); real = True
    except Exception:
        real = False
    ok("W2 door real + covered %s" % p, real and once_save.covered(p))
for p in NOT:
    ok("W3 not covered %s" % p, not once_save.covered(p))
# W4 the browser reads the same pattern the same way
js = once_save.js_pattern().replace("/", "\\/")
src = "var R=/%s/;var P=%s;console.log(JSON.stringify(P.map(function(p){return R.test(p);})));" % (js, json.dumps(DOORS + NOT))
try:
    out = json.loads(subprocess.run(["node", "-e", src], capture_output=True, text=True, timeout=30).stdout)
    ok("W4 node reads every door and neighbour alike", out == [True] * len(DOORS) + [False] * len(NOT), str(out.count(True)))
except Exception as ex:
    if shutil.which("node") is None:
        print("SKIP W4 (no node on this machine; the offline walk read it)")
    else:
        ok("W4 node reads every door and neighbour alike", False, repr(ex)[:80])
cl = app.test_client()
# W5 pages that save to the doors go out dressed (the two pages that were send_file, and the readable ones)
PAGES = {"/finance/darpan/kal": "/finance/darpan/kal/api/handover", "/finance/darpan": "/finance/darpan/api/handover",
         "/finance/stock/page/finding": "/finance/stock/api/voucher", "/finance/stock/page/hub": "/finance/stock/api/pad/vouchers/7/make",
         "/finance/stock/page/amir": "/finance/stock/api/pad/vouchers/7/entered",
         "/finance/stock/page/desk": "/finance/stock/api/pad/decide", "/finance/stock/page/report": "/finance/stock/api/pad/decide",
         "/finance/returns/desk/": "/finance/returns/desk/api/slip/void"}
for p, door in PAGES.items():
    r = cl.get(p); h = r.get_data(as_text=True)
    ok("W5 page dressed %s" % p, r.status_code == 200 and 'id="s1652once"' in h, "%s %s" % (r.status_code, r.mimetype))
# purchase pages: every page with a door's mark goes out dressed, and there is at least one for each door
seen = {"'/api/order'": 0, "'/api/pay-verify'": 0}; bad = []
for rule in app.url_map.iter_rules():
    s = str(rule)
    if s.startswith("/finance/purchase/page/") and "<" not in s and "GET" in rule.methods:
        r = cl.get(s, follow_redirects=(s == "/finance/purchase/page/pay"))
        if r.status_code != 200 or r.mimetype != "text/html": continue
        h = r.get_data(as_text=True)
        for mk in seen:
            if mk in h:
                seen[mk] += 1
                if 'id="s1652once"' not in h: bad.append(s)
ok("W5 purchase pages with the order / pay-verify door dressed", all(seen.values()) and not bad, "%s bad=%s" % (seen, bad))
# W5c stock_pad.html (the only page that posted /api/pad/commit) sits behind a redirect since S226: the door is covered for any sender's key
ok("W5 /api/pad/commit has no live page (the old pad page redirects)", cl.get("/finance/stock/page/pad").status_code == 302)
# W5b darpan home (his live page) is dressed by the same marks
import darpan_home
ok("W5 darpan home's page text dressed", 'id="s1652once"' in once_save.dress(darpan_home.HOME_HTML, "/finance/mine"))
# W6 a money save sent twice is written once (hub_cash day-entry on the copy)
c = sqlite3.connect(DBP)
d = c.execute("SELECT max(business_date) FROM day_entry WHERE unit='medical'").fetchone()[0]
n0 = c.execute("SELECT count(*) FROM owner_day_entry").fetchone()[0]; c.close()
body = dict(date=d, kind="other_account", amount_p=12345, party="walk account", note="S1663 walk")
K = "walkKey1663abcdefghij"
r1 = cl.post("/finance/sanjeevni/api/day-entry", json=body, headers={"X-Once": K})
r2 = cl.post("/finance/sanjeevni/api/day-entry", json=body, headers={"X-Once": K})
r3 = cl.post("/finance/sanjeevni/api/day-entry", json=dict(body, amount_p=999), headers={"X-Once": K})
c = sqlite3.connect(DBP); n1 = c.execute("SELECT count(*) FROM owner_day_entry").fetchone()[0]; c.close()
ok("W6 first save written", r1.status_code == 200 and (r1.get_json() or {}).get("ok"), str(r1.status_code))
ok("W6 second send answered from the first, nothing written", r2.headers.get("X-Once") == "replayed" and r2.get_data() == r1.get_data() and n1 == n0 + 1, "rows +%d" % (n1 - n0))
ok("W6 same key, other details refused 409", r3.status_code == 409 and n1 == n0 + 1, str(r3.status_code))
r4 = cl.post("/finance/sanjeevni/api/day-entry", json=body)
c = sqlite3.connect(DBP); n2 = c.execute("SELECT count(*) FROM owner_day_entry").fetchone()[0]; c.close()
ok("W6 a save with no key works as before", r4.status_code == 200 and n2 == n1 + 1, str(r4.status_code))
# W7 the two pages that were send_file keep their bytes (only the script added)
for p, f in (("/finance/darpan/kal", "darpan_kal.html"), ("/finance/darpan", "darpan_card.html")):
    h = cl.get(p).get_data(as_text=True)
    h2 = re.sub(r'<script id="s1652once">.*?</script>', "", h, count=1, flags=re.S)
    ok("W7 %s same page text" % p, h2 == open(os.path.join(FIN, f), encoding="utf-8").read())
try:
    sqlite3.connect("/root/finance/finance.db"); ok("G1 the guard refuses a live database", False)
except sqlite3.OperationalError as ex:
    ok("G1 the guard refuses a live database", "walk guard" in str(ex))
red = [n for n, v in R if not v]
print("\n%d of %d green; red: %s" % (len(R) - len(red), len(R), red[:12]))
sys.exit(1 if red else 0)
