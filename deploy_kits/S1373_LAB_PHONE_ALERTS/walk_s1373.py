#!/usr/bin/env python3
"""walk_s1373.py <dir with portal_push.py ring_common.py staff_home.py> -- made-up app, made-up setting db. 'RESULT S1373 n/9'. CONTROL: before -> red.
--out DIR writes lab.js, home.html for the jsdom walk."""
import os, sqlite3, sys, tempfile, shutil
_H = os.path.dirname(os.path.abspath(__file__)); sys.path = [x for x in sys.path if os.path.abspath(x or ".") != _H]; sys.dont_write_bytecode = True
D = os.path.abspath(sys.argv[1]); OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
T = tempfile.mkdtemp(prefix="w1373_"); DB = os.path.join(T, "f.db")
os.environ.update(S1373_FIN_DB=DB, S1373_OFF=os.path.join(T, "off"), PUSH_DIAG_FILE=os.path.join(T, "d.json"), PORTAL_DIR=T, RING_NO_SWEEPER="1")
c = sqlite3.connect(DB); c.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT)")
c.executemany("INSERT INTO setting VALUES (?,?)", [("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer,sandeep,surendra,vikky")]); c.commit()
sys.path.insert(0, D); RES = []
def ok(n, k, w=""):
    RES.append(bool(k)); print(("PASS " if k else "FAIL ") + n + ("" if k else " -- " + str(w)[:200]))
try:
    import flask, ring_common as rc
    SUBS = {}
    rc.load_env = lambda *a, **k: {"VAPID_PUBLIC": "K"}; rc.load_agents = lambda *a, **k: {"x": {"user": "shivani"}}
    rc.subs_for = lambda u, *a: SUBS.get(u, []); rc.add_sub = lambda u, s, **k: (SUBS.setdefault(u, []).append(s) or True)
    import portal_push as pp
    pp._ro = None
    app = flask.Flask("w"); who = {"u": ""}
    H = "<html><body><div class=wrap>T</div></body></html>"
    app.add_url_rule("/portal", "home", lambda: H); app.add_url_rule("/portal/forms", "forms", lambda: H)
    pp.install(app, lambda f: f, lambda r: {"user": who["u"], "role": "staff"})
    cl = app.test_client()
    def st(u):
        who["u"] = u; return cl.get("/portal/push/status").get_json()
    def home(u, p="/portal"):
        who["u"] = u; return cl.get(p).get_data(as_text=True)
    L = ("sukhveer", "ranjit", "sandeep", "surendra", "vikky"); O = ("shivani", "darpan", "shavez", "manoj", "")
    ok("P1 the five lab logins are asked; nobody else is", all(st(u).get("lab") is True for u in L) and all(st(u).get("lab") is False for u in O), [st(u) for u in L + O])
    ok("P2 the old answer is as before (agent, subs, ready)", st("shivani")["agent"] is True and st("sukhveer")["agent"] is False and st("sukhveer")["ready"] is True)
    ok("P3 the tile home of a lab login carries the bar's script; others' homes and other pages do not", all("push/lab.js" in home(u) for u in L) and all(home(u) == H for u in O) and home("sandeep", "/portal/forms") == H)
    r = cl.get("/portal/push/lab.js"); js = r.get_data(as_text=True)
    ok("P4 the script is served", r.status_code == 200 and "javascript" in r.headers["Content-Type"] and "requestPermission" in js, r.status_code)
    c.execute("UPDATE setting SET value='0' WHERE key='lab.staff.on'"); c.commit(); a = st("sukhveer").get("lab"); c.execute("UPDATE setting SET value='1' WHERE key='lab.staff.on'"); c.commit()
    open(os.environ["S1373_OFF"], "w").close(); b = st("sukhveer").get("lab"); os.remove(os.environ["S1373_OFF"])
    ok("P5 NK's switch off, or the off file: no bar", a is False and b is False and st("sukhveer").get("lab") is True, (a, b))
    os.rename(DB, DB + "x"); a = st("sukhveer"); os.rename(DB + "x", DB)
    ok("P6 the setting cannot be read: no bar, the answer still comes", a.get("ok") is True and a.get("lab") is False, a)
    who["u"] = "sukhveer"; r = cl.post("/portal/push/subscribe", json={"subscription": {"endpoint": "e", "keys": {}}}).get_json()
    ok("P7 a lab login's phone is stored under that login", r["ok"] and len(SUBS.get("sukhveer", [])) == 1 and st("sukhveer")["subs"] == 1, r)
    import staff_home as sh
    with flask.Flask("h").test_request_context("/"):
        g = [sh.page(u).get_data(as_text=True) for u in ("sukhveer", "ranjit")]
    ok("P8 Sukhveer's and Ranjit's own homes carry it once, after their own script", all(x.count('src="/portal/push/lab.js"') == 1 and x.index("})();</script>") < x.index("push/lab.js") for x in g))
        ap = sh.VERSION
    ok("P9 a home left open renews itself when the version moves (the page and its answer name the same one)", "function fresh(v)" in g[0] and "v==='%s'" % ap in g[0] and "fresh(d&&d.version)" in g[0] and 'version=VERSION' in open(os.path.join(D, "staff_home.py"), encoding="utf-8").read())
    if OUT:
        open(os.path.join(OUT, "lab.js"), "w").write(js); open(os.path.join(OUT, "home.html"), "w").write(g[0])
except Exception as ex:                                  # noqa: BLE001
    ok("SETUP", False, "%s: %s" % (type(ex).__name__, ex))
c.close(); shutil.rmtree(T, ignore_errors=True)
print("RESULT S1373 %d/%d" % (sum(RES), len(RES)))
