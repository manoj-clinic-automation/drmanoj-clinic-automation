#!/usr/bin/env python3
"""walk_s1379.py <dir with portal_push.py ring_common.py bhawna_home.py> [--out DIR] -- made-up app, made-up setting db. 'RESULT S1379 n/9'.
CONTROL: today's files -> 2/9."""
import os, shutil, sqlite3, sys, tempfile
_H = os.path.dirname(os.path.abspath(__file__)); sys.path = [x for x in sys.path if os.path.abspath(x or ".") != _H]; sys.dont_write_bytecode = True
D = os.path.abspath(sys.argv[1]); OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
T = tempfile.mkdtemp(prefix="w1379_"); DB = os.path.join(T, "f.db"); OFF = os.path.join(T, "off79")
os.environ.update(S1373_FIN_DB=DB, S1373_OFF=os.path.join(T, "off"), S1379_OFF=OFF, S1321_OFF=os.path.join(T, "o1"), PUSH_DIAG_FILE=os.path.join(T, "d.json"), PORTAL_DIR=T, RING_NO_SWEEPER="1")
c = sqlite3.connect(DB); c.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT)")
c.executemany("INSERT INTO setting VALUES (?,?)", [("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer,sandeep,surendra,vikky")]); c.commit()
def setv(v):
    c.execute("DELETE FROM setting WHERE key='lab.desk.logins'")
    if v is not None: c.execute("INSERT INTO setting VALUES ('lab.desk.logins',?)", (v,))
    c.commit()
sys.path.insert(0, D); RES = []
def ok(n, k, w=""):
    RES.append(bool(k)); print(("PASS " if k else "FAIL ") + n + ("" if k else " -- " + str(w)[:200]))
try:
    import flask, ring_common as rc
    SUBS = {}
    rc.load_env = lambda *a, **k: {"VAPID_PUBLIC": "K"}; rc.load_agents = lambda *a, **k: {"x": {"user": "shivani"}}
    rc.subs_for = lambda u, *a: SUBS.get(u, []); rc.add_sub = lambda u, s, **k: (SUBS.setdefault(u, []).append(s) or True)
    import portal_push as pp
    app = flask.Flask("w"); who = {"u": ""}; H = "<html><body><div class=wrap>T</div></body></html>"
    app.add_url_rule("/portal", "home", lambda: H); app.add_url_rule("/portal/forms", "forms", lambda: H)
    pp.install(app, lambda f: f, lambda r: {"user": who["u"], "role": "staff"}); cl = app.test_client()
    def st(u):
        who["u"] = u; return cl.get("/portal/push/status").get_json()
    def pg(u, p="/portal"):
        who["u"] = u; return cl.get(p).get_data(as_text=True)
    L = ("sukhveer", "ranjit", "sandeep", "surendra", "vikky"); O = ("shivani", "darpan", "shavez", "manoj", "")
    b = st("bhawna")
    ok("B1 Dr Bhawna's login is asked, as the desk; NK's own default name when the setting is absent", b.get("lab") is True and b.get("desk") is True, b)
    ok("B2 the five lab staff as before, never as the desk; nobody else is asked", all(st(u)["lab"] is True and not st(u).get("desk") for u in L) and all(st(u)["lab"] is False and not st(u).get("desk") for u in O))
    setv("someone"); x = st("bhawna").get("lab"), st("someone").get("desk"); setv("bhawna, other"); y = st("bhawna").get("desk"), st("other").get("desk"); setv(None)
    ok("B3 NK's setting decides who the desk is", x == (False, True) and y == (True, True), (x, y))
    open(OFF, "w").close(); x = st("bhawna"), st("sukhveer"); os.remove(OFF)
    ok("B4 the off file takes only her bar away", x[0]["lab"] is False and x[1]["lab"] is True and st("bhawna")["lab"] is True, x)
    ok("B5 'All my tiles' carries the bar too; her other portal pages do not", "push/lab.js" in pg("bhawna") and pg("bhawna", "/portal/forms") == H and all(pg(u) == H for u in O))
    who["u"] = "bhawna"; r = cl.post("/portal/push/subscribe", json={"subscription": {"endpoint": "e", "keys": {}}}).get_json()
    ok("B6 her phone is stored under her login", r["ok"] and len(SUBS.get("bhawna", [])) == 1)
    js = cl.get("/portal/push/lab.js").get_data(as_text=True)
    ok("B7 the script carries both languages", "Switch on phone alerts" in js and "चालू करें" in js and "BLOCKED" not in js)
    import bhawna_home as bh
    h = flask.Flask("h"); cur = {"user": "bhawna"}
    import types; sys.modules["staff_home"] = types.SimpleNamespace(init=lambda *a: None, is_staff=lambda u: False)
    bh.init(h, lambda: None, None, lambda: cur); g = h.test_client().get("/finance/mine").get_data(as_text=True)
    ok("B8 her home carries it once, after its own script; no placeholder left", g.count('src="/portal/push/lab.js"') == 1 and g.index("})();</script>") < g.index("push/lab.js") and "__VERSION__" not in g and g.endswith("</html>"))
    ok("B9 a home left open renews itself when the version moves", "fresh(j.version)" in g and "v==='%s'" % bh.VERSION in g)
    if OUT:
        open(os.path.join(OUT, "lab.js"), "w").write(js); open(os.path.join(OUT, "bhome.html"), "w").write(g)
except Exception as ex:                                  # noqa: BLE001
    ok("SETUP", False, "%s: %s" % (type(ex).__name__, ex))
c.close(); shutil.rmtree(T, ignore_errors=True)
print("RESULT S1379 %d/9" % sum(RES))
