#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mut_s1574.py <to> <was> <live> <home_frame.py> <portal.py> -- runs walk_s1574 on the new files, on the old lab_labmate.py with no lab_masters_now.py (the control)
and on 10 mutants of the new ones. Last lines: WALK n/m . CONTROL red|GREEN . MUTANTS k/10 red."""
import os
import re
import shutil
import subprocess
import sys
import tempfile

KD = os.path.dirname(os.path.abspath(__file__))
TO, WAS, LIVE, FRAME, PORTAL = [os.path.abspath(x) for x in sys.argv[1:6]]
L, N = "lab_labmate.py", "lab_masters_now.py"
MUT = {"mA": (L, '    if not LT.may(u, "labmate"):\n        return jsonify(ok=False, error="This is not for this login."), 403\n    if request.method', "    if request.method"),
       "mB": (L, 'if v["state"] == "running" or (v["state"] in ("done", "failed") and _age(v["finished"]) < 60):', 'if v["state"] == "running":'),
       "mC": (L, 'if v["state"] == "running" or (v["state"] in ("done", "failed") and _age(v["finished"]) < 60):', 'if (v["state"] in ("done", "failed") and _age(v["finished"]) < 60):'),
       "mD": (L, '    if st == "running" and _age(s.get("started")) > 600:\n        st = "failed"\n', ""),
       "mE": (L, '    if not request.is_json:\n        return jsonify(ok=False, error="JSON only"), 415\n    v = _view()', "    v = _view()"),
       "mF": (L, "<button type='button' class='kbt' id='rdb' onclick='rd(this)'>Read Labmate again</button>", ""),
       "mG": (N, 'if any(os.path.basename(x).lower() == "lab.mdb" for x in z.namelist()):', "if True:"),
       "mH": (N, "        fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)\n", "        pass\n"),
       "mI": (N, "    if os.path.exists(M.OFF):", "    if False:"),
       "mJ": (N, "why=type(ex).__name__)", "why=str(ex))")}
TMP = tempfile.mkdtemp(prefix="m1574_")


def run(folder):
    p = subprocess.run([sys.executable, "-B", "-W", "ignore", os.path.join(KD, "walk_s1574.py"), folder, LIVE, FRAME, PORTAL], capture_output=True, text=True, timeout=600, env=dict(os.environ, TZ="Asia/Kolkata"))
    w = [x for x in p.stdout.splitlines() if x.startswith("WALK ")]
    if not w:
        return None, (p.stderr or p.stdout)[-400:]
    a, b = w[-1][5:].split("/")
    return int(a) == int(b), "\n".join(x for x in p.stdout.splitlines() if x.startswith("RED"))[:600] + w[-1]


ok, out = run(TO)
print(out if not ok else "new: " + out.splitlines()[-1])
wk = re.search(r"WALK \d+/\d+", out or "")
cok, cout = run(WAS)
red = 0
for k, (fn, a, b) in MUT.items():
    src = open(os.path.join(TO, fn), encoding="utf-8").read()
    if src.count(a) != 1:
        print("MUTANT %s not found" % k); continue
    d = os.path.join(TMP, k); os.makedirs(d)
    for x in (L, N):
        shutil.copy(os.path.join(TO, x), d)
    open(os.path.join(d, fn), "w", encoding="utf-8").write(src.replace(a, b))
    m, mo = run(d)
    print("-- mutant %s: %s" % (k, "red" if m is False else "GREEN" if m else "crashed"))
    red += 1 if m is False else 0
shutil.rmtree(TMP, ignore_errors=True)
print(wk.group(0) if wk else "WALK did not finish")
print("CONTROL %s" % ("red" if cok is False else "GREEN (proves nothing)"))
print("MUTANTS %d/%d red" % (red, len(MUT)))
