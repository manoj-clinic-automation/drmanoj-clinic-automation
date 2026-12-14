#!/usr/bin/env python3
"""walk_s1326.py -- S1326_BHAWNA_NO_CKBAR's walk on a made-up app (no data).
    python3 walk_s1326.py <dir holding bhawna_home.py>
'RESULT S1326 n/5'. CONTROL: today's bhawna_home.py (S1321's) -> red."""
import os, sys, tempfile
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [x for x in sys.path if os.path.abspath(x or ".") != _HERE]
D = sys.argv[1]
TMP = tempfile.mkdtemp(prefix="w1326_")
OFF = os.path.join(TMP, "off")
os.environ["S1321_OFF"] = OFF
sys.path.insert(0, D)
RES = []
def ok(n, c, why=""):
    RES.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:160]))
try:
    import flask
    import bhawna_home as bh
    assert os.path.dirname(os.path.abspath(bh.__file__)) == os.path.abspath(D)
    app = flask.Flask("w1326")
    def cu():
        return {"user": flask.request.headers.get("X-U", ""), "role": ""}
    def req(*a, **k):
        return cu(), None
    @app.route("/finance/checks/api/bar")
    def bar():
        return flask.jsonify(ok=True, open=118, bar=True)
    @app.route("/finance/checks")
    def ck():
        return "<html><body>CK</body></html>"
    bh.init(app, lambda: None, req, cu)
    c = app.test_client()
    g = lambda p, u: c.get(p, headers={"X-U": u})
    j = g("/finance/checks/api/bar", "bhawna").get_json()
    ok("W1 her bar door: no bar", j == {"ok": True, "open": 0, "bar": False}, j)
    j = g("/finance/checks/api/bar", "shavez").get_json()
    ok("W2 another login: the real door's answer", j.get("open") == 118 and j.get("bar") is True, j)
    j = g("/finance/checks/api/bar", "manoj").get_json()
    ok("W3 the owner: the real door (it already says no bar for him itself)", j.get("open") == 118, j)
    ok("W4 Check karein itself opens for her", g("/finance/checks", "bhawna").get_data(as_text=True).startswith("<html>"))
    open(OFF, "w").close()
    j = g("/finance/checks/api/bar", "bhawna").get_json()
    os.remove(OFF)
    ok("W5 off file: her bar as before", j.get("open") == 118, j)
except Exception as ex:                                  # noqa: BLE001
    ok("SETUP", False, "%s: %s" % (type(ex).__name__, ex))
print("RESULT S1326 %d/%d" % (sum(RES), len(RES)))
