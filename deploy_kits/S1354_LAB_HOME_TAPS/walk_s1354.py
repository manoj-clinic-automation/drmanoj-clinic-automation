#!/usr/bin/env python3
"""walk_s1354.py -- S1354_LAB_HOME_TAPS's walk on a made-up app (no data; a made-up att_core).
    python3 walk_s1354.py <dir holding bhawna_home.py staff_home.py [shavez_home.py]> [--out DIR]   -> 'RESULT S1354 n/6'.
CONTROL: S1353's staff_home.py + S1332's bhawna_home.py -> red. The browser walk (walk_s1354_js.js) runs the two pages it writes."""
import os, re, subprocess, shutil, sys, tempfile
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [x for x in sys.path if os.path.abspath(x or ".") != _HERE]
D = sys.argv[1]; OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
TMP = tempfile.mkdtemp(prefix="w1354_")
for k in ("S1321_OFF", "S1332_OFF", "S1353_OFF"):
    os.environ[k] = os.path.join(TMP, k.lower())
ATT = os.path.join(TMP, "att"); os.makedirs(ATT)
open(os.path.join(ATT, "att_core.py"), "w").write("def compute_day(d):\n    return {'present':[],'absent':[]}\n")
os.environ["CONSOLE_ATT_DIR"] = ATT
sys.path.insert(0, D)
RES = []
def ok(n, c, why=""):
    RES.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:160]))
try:
    import flask
    import bhawna_home as bh
    app = flask.Flask("w1354")
    cu = lambda: {"user": flask.request.headers.get("X-U", ""), "role": ""}
    bh.init(app, lambda: None, lambda *a, **k: (cu(), None), cu)
    c = app.test_client(); g = lambda p, u: c.get(p, headers={"X-U": u}).get_data(as_text=True)
    hb, hs = g("/finance/mine", "bhawna"), g("/finance/mine", "sukhveer")
    ok("K1 her home draws NK's alerts: red first, a row opens its url, 'Open all alerts'",
       "j.alerts" in hb and "Open all alerts" in hb and "x.level==='red'" in hb and "a.href=sh(x.url)" in hb)
    ok("K2 her home otherwise as before (title, cash card, lab tile)", "<title>Dr Bhawna</title>" in hb and "cashf" in hb and "/finance/lab/api/bhawna_home" in hb)
    ok("K3 Sukhveer's off-time rows open their page on tap", "el(r.url?'a':'div','oln')" in hs and "w.href=sh(r.url" in hs)
    ok("K4 F-2180: the lab card says it is coming (no 'yahan aayegi' while NK's route answers)", "Lab ki list aa rahi hai" in hs and "yahan aayegi" not in hs)
    ok("K5 Ranjit's home and Shavez's home still served", "<title>Ranjit</title>" in g("/finance/mine", "ranjit")
       and ("<title>Shavez</title>" in g("/finance/mine", "shavez") or not os.path.exists(os.path.join(D, "shavez_home.py"))))
    sc = re.findall(r"<script>(.*?)</script>", hb + hs, re.S)
    if shutil.which("node"):
        jf = os.path.join(TMP, "p.js"); open(jf, "w").write("\n;\n".join(sc))
        rc = subprocess.run(["node", "--check", jf], capture_output=True, text=True, timeout=60)
        ok("K6 both pages' scripts parse (node --check)", rc.returncode == 0, rc.stderr[:200])
    else:
        ok("K6 both pages' scripts are there (node not on this machine; parsed offline)", all(x.count("{") == x.count("}") for x in sc) and len(sc) >= 2)
    if OUT:
        os.makedirs(OUT, exist_ok=True); open(os.path.join(OUT, "bhawna.html"), "w").write(hb); open(os.path.join(OUT, "sukhveer.html"), "w").write(hs)
except Exception as ex:                                  # noqa: BLE001
    ok("SETUP", False, "%s: %s" % (type(ex).__name__, ex))
print("RESULT S1354 %d/%d" % (sum(RES), len(RES)))
