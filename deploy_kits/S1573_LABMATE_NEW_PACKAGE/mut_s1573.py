#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mut_s1573.py <to> <was> <live> <home_frame.py> <portal.py> -- runs walk_s1573 on the new lab_labmate.py, on the old one (the control) and on 8 mutants of the new one.
Last lines: WALK n/m . CONTROL red|GREEN . MUTANTS k/8 red."""
import os
import re
import shutil
import subprocess
import sys
import tempfile

KD = os.path.dirname(os.path.abspath(__file__))
TO, WAS, LIVE, FRAME, PORTAL = [os.path.abspath(x) for x in sys.argv[1:6]]
MUT = {"mA": ('if not p or not d.get("verified") or d.get("lm") or', 'if not p or d.get("lm") or'),
       "mB": ('or P._sq(d["key"]) in have or not p["price"]', 'or not p["price"]'),
       "mC": ('or not d.get("verified") or d.get("lm") or P._sq', 'or not d.get("verified") or P._sq'),
       "mD": ('    for q in d.get("newp") or ():                                         # S1573\n', '    for q in ():\n'),
       "mE": ('    if d.get("newp"):                                                      # S1573\n        sh = LD._Sheet("New packages', '    if False:\n        sh = LD._Sheet("New packages'),
       "mF": ('    if d.get("newp"):                                                      # S1573\n        h += ', '    if False:\n        h += '),
       "mG": ('want = set(P._sq(x) for x in (LS.setting(NEWPACK, None) or NEWPACK_FIRST).split("|") if x.strip() and x.strip() != "-")', 'want = set(P._sq(d["key"]) for d in M["m5"]["mka"])'),
       "mH": (' + len(d.get("newp") or ())\n', '\n')}
TMP = tempfile.mkdtemp(prefix="m1573_")


def run(folder):
    p = subprocess.run([sys.executable, "-B", "-W", "ignore", os.path.join(KD, "walk_s1573.py"), folder, LIVE, FRAME, PORTAL], capture_output=True, text=True, timeout=600, env=dict(os.environ, TZ="Asia/Kolkata"))
    w = [x for x in p.stdout.splitlines() if x.startswith("WALK ")]
    if not w:
        return None, (p.stderr or p.stdout)[-400:]
    a, b = w[-1][5:].split("/")
    return int(a) == int(b), "\n".join(x for x in p.stdout.splitlines() if x.startswith("RED"))[:600] + w[-1]


ok, out = run(TO)
print(out if not ok else "new: " + out.splitlines()[-1])
wk = re.search(r"WALK \d+/\d+", out or "")
cok, cout = run(WAS)
red, src = 0, open(os.path.join(TO, "lab_labmate.py"), encoding="utf-8").read()
for k, (a, b) in MUT.items():
    if src.count(a) != 1:
        print("MUTANT %s not found" % k); continue
    d = os.path.join(TMP, k); os.makedirs(d)
    open(os.path.join(d, "lab_labmate.py"), "w", encoding="utf-8").write(src.replace(a, b))
    m, mo = run(d)
    print("-- mutant %s: %s" % (k, "red" if m is False else "GREEN" if m else "crashed"))
    red += 1 if m is False else 0
shutil.rmtree(TMP, ignore_errors=True)
print(wk.group(0) if wk else "WALK did not finish")
print("CONTROL %s" % ("red" if cok is False else "GREEN (proves nothing)"))
print("MUTANTS %d/%d red" % (red, len(MUT)))
