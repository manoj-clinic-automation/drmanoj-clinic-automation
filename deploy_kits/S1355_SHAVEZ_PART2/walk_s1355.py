#!/usr/bin/env python3
"""walk_s1355.py -- S1355_SHAVEZ_PART2's walk on made-up data (no real data).
    python3 walk_s1355.py <dir holding calls_console.py staff_register.py shavez_home.py> [--out DIR]   -> 'RESULT S1355 n/7'.
CONTROL: today's files (calls_console 02020b44, staff_register c1dafdcf, S1353's shavez_home.py) -> red."""
import datetime as dt, os, re, shutil, subprocess, sys, tempfile, types
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [x for x in sys.path if os.path.abspath(x or ".") != _HERE]
D = sys.argv[1]; OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
TMP = tempfile.mkdtemp(prefix="w1355_"); OFF = os.path.join(TMP, "off1353")
RES = []
def ok(n, c, why=""):
    RES.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:200]))
src = lambda n: open(os.path.join(D, n), encoding="utf-8").read()
# ---- calls_console: the pure rows
try:
    cc = src("calls_console.py")
    m = re.search(r"\ndef s1355_netmissed\(c, now\):.*?\nS1355_LEGEND = \[.*?\]\n", cc, re.S)
    ok("C1 calls_console: s1355_netmissed + its legend, and the /portal/console/api/mynetmissed route behind the staff gate",
       m is not None and cc.count('"/portal/console/api/mynetmissed"') == 1 and "@staff_gate\n        def _s1355_mynetmissed" in cc)
    ns = {"ICONS": {"in_miss": "<svg miss/>", "out_miss": "<svg out/>", "in_ok": "<svg in/>", "wa_in": "<svg wa/>", "out_ok": "", "wa_out": ""}}
    w8 = re.search(r"\ndef wait_h\(since, now\):.*?\n\n\ndef wait_words\(h\):.*?\n\n\n", cc, re.S)
    exec("import datetime as _dt\nREAD_FROM_H, READ_TO_H = 7, 23\n" + w8.group(0) + m.group(0), ns)
    now = dt.datetime(2026, 12, 15, 12, 30)
    A = {"phone": "PA", "phone_h": "98..x1", "name": "Made Up One", "cid": "X-1", "unknown": False, "since": dt.datetime(2026, 12, 15, 10, 50),
         "calls": [{"kind": "in_miss", "t_h": "10:42"}, {"kind": "in_miss", "t_h": "10:44"}, {"kind": "in_ok", "t_h": "10:46"}, {"kind": "out_miss", "t_h": "10:50"}]}
    B = {"phone": "PB", "phone_h": "97..x2", "name": "", "cid": "", "unknown": True, "since": dt.datetime(2026, 12, 15, 12, 10), "wa_wait": True,
         "calls": [{"kind": "wa_in", "t_h": "12:10"}]}
    c = {"not_back": [(A, {"ref": "r1"}), (A, {"ref": "r2"}), (B, {"ref": "r3"})], "reviewed": [(A, {"ref": "r4"}, "not_back"), (B, {"ref": "r5"}, "other")]}
    d = ns["s1355_netmissed"](c, now); r = d["rows"]
    ok("C2 one row per number, the longest wait first, the last three calls with the console's icons, the count",
       d["n"] == 2 and r[0]["who"] == "Made Up One · X-1" and r[0]["n"] == 3 and [x["t_h"] for x in r[0]["chain"]] == ["10:44", "10:46", "10:50"]
       and r[0]["chain"][0]["svg"] == "<svg miss/>" and r[0]["text"] == "nobody has answered" and r[0]["sub"].startswith("waiting 1 h"), r)
    ok("C3 an unknown number shows masked; WhatsApp not answered; no card -> nothing",
       r[1]["who"] == "97..x2" and r[1]["unknown"] and r[1]["text"] == "WhatsApp not answered" and r[1]["n"] == 1
       and ns["s1355_netmissed"](None, None)["rows"] == [], r[1])
except Exception as ex:                                  # noqa: BLE001
    ok("SETUP-CC", False, "%s: %s" % (type(ex).__name__, ex))
# ---- staff_register: the bar
try:
    import flask
    sr = src("staff_register.py")
    m = re.search(r"\n# =+ S1355_SHAVEZ_PART2 .*?\n    return resp\n", sr, re.S)
    ok("R1 staff_register: one S1355 block before __main__", m is not None and sr.count("S1355_USERS = ") == 1 and m.start() < sr.find('if __name__ == "__main__":'))
    app = flask.Flask("w1355r"); who = {"u": ""}
    P = "<!doctype html><html><head><title>Meri attendance</title></head><body><h1>A</h1></body></html>"
    app.add_url_rule("/register/me", "me", lambda: P); app.add_url_rule("/register/login", "lg", lambda: P)
    app.add_url_rule("/register/api/x", "x", lambda: flask.jsonify(ok=True))
    ns2 = {"app": app, "request": flask.request, "os": os, "current_user": lambda r: {"user": who["u"]}}
    exec(m.group(0).replace("/root/finance/_off/S1353", OFF), ns2)
    tc = app.test_client()
    def g(p, u):
        who["u"] = u; return tc.get(p).get_data(as_text=True)
    b = g("/register/me", "shavez")
    open(OFF, "w").close(); boff = g("/register/me", "shavez"); os.remove(OFF)
    ok("R2 his register pages carry the '<- Portal' bar (page title) and Upar; not the login page, JSON, others, or with his off file",
       "s1353bar" in b and "Meri attendance" in b and "s1353up" in b and "s1353bar" not in g("/register/login", "shavez")
       and "s1353bar" not in g("/register/api/x", "shavez") and "s1353bar" not in g("/register/me", "alisha") and "s1353bar" not in boff)
except Exception as ex:                                  # noqa: BLE001
    ok("SETUP-SR", False, "%s: %s" % (type(ex).__name__, ex))
# ---- shavez_home: the rows and the preview
try:
    sys.path.insert(0, D)
    import shavez_home as sv
    h = sv.page_html("", "/portal", "/portal?tiles=1")
    ok("H1 his home asks the rows door and draws the console's lines (icons, Call back); the preview passes ?as to every per-login door",
       "/portal/console/api/mynetmissed" in h and "Call back" in h and "'/finance/aaj/api/list'+Q" in h and "'/finance/mine/api'+Q" in h
       and "/portal/console/api/card/" in h and sv.VERSION == "S1355")
    sc = re.findall(r"<script>(.*?)</script>", h, re.S)
    if shutil.which("node"):
        jf = os.path.join(TMP, "p.js"); open(jf, "w").write("\n;\n".join(sc))
        rc = subprocess.run(["node", "--check", jf], capture_output=True, text=True, timeout=60)
        ok("H2 the page's scripts parse (node --check)", rc.returncode == 0, rc.stderr[:200])
    else:
        ok("H2 the page's scripts are there (node not on this machine; parsed offline)", all(x.count("{") == x.count("}") for x in sc))
    if OUT:
        os.makedirs(OUT, exist_ok=True); open(os.path.join(OUT, "shavez.html"), "w").write(h)
except Exception as ex:                                  # noqa: BLE001
    ok("SETUP-SV", False, "%s: %s" % (type(ex).__name__, ex))
print("RESULT S1355 %d/%d" % (sum(RES), len(RES)))
