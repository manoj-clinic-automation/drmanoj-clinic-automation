#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""control_s1293.py -- S1293_LAB_RATES_FINALISE (on install 1 of the NK lab journey). Runs walk_s1293.py on copies of the kit with ONE rule broken
in each; every mutant must turn the walk red (and the unbroken kit must be green first).
  python3 control_s1293.py <the kit's to/ folder> <the folder with the other live lab_*.py>  -> 'CONTROL n/m red' last."""
import os
import shutil
import subprocess
import sys
import tempfile

TO = os.path.abspath(sys.argv[1])
LIVE = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else TO
WALK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "walk_s1293.py")
MUT = [
    ('k1 the unused tests shown', 'lab_masters_page.py',
     '        if act is not None and code not in act:\n            continue\n        if t.get("lm") is None',
     '        if t.get("lm") is None'),
    ('k2 the sub-lines shown', 'lab_masters_page.py',
     '            continue                                          # a sub-line',
     '            pass                                              # a sub-line'),
    ('k3 a stale bulk count accepted', 'lab_masters_page.py',
     'if n != len(lst):',
     'if False:'),
    ('k4 bulk 1 on unequal rows', 'lab_masters_page.py',
     '_close(r["lm"], r.get("card"))]',
     'True]'),
    ('k5 Goes to never says Labmate', 'lab_masters_page.py',
     'if r.get("lm") is None or not _close(r["lm"], r["rate"]):',
     'if False:'),
    ('k6 an undecided row priced', 'lab_masters_page.py',
     '(vals[0] if r["state"] == "same" else None)',
     '(vals[0] if vals else None)'),
    ('k7 a stranger kept in a family', 'lab_masters_page.py',
     'if d is None or code not in [x["code"] for x in d["members"]]:',
     'if d is None:'),
    ('k8 an MKA set with no test', 'lab_masters_page.py',
     'if not tests:\n            return _bad("Tick or add',
     'if False:\n            return _bad("Tick or add'),
    ("k9 the profile's card not met", 'lab_masters_page.py',
     '                    if side == "card":',
     '                    if False:'),
    ('k10 the old actions dropped', 'lab_masters_page.py',
     '        return _api_s1201()\n    key',
     '        return _bad("Unknown action.")\n    key'),
    ('k11 a bulk undo that undoes nothing', 'lab_masters_page.py',
     '                c.execute("UPDATE lab_answer SET status=\'undone\' WHERE id=?", (rid,))\n',
     '                pass\n'),
]


def run(folder):
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", WALK, folder, LIVE], capture_output=True, text=True,
                       timeout=600, env=dict(os.environ, TZ="Asia/Kolkata"))
    last = (p.stdout.strip().splitlines() or ["(no output)"])[-1]
    return last, p.stdout + p.stderr


def main():
    base, _ = run(TO)
    a, b = base.replace("WALK ", "").split("/") if base.startswith("WALK ") else ("0", "1")
    if a != b:
        print("CONTROL the unbroken kit is not green: %s" % base)
        return 1
    red = 0
    for name, fn, old, new in MUT:
        tmp = tempfile.mkdtemp(prefix="c1293_")
        try:
            for x in os.listdir(TO):
                if x.endswith(".py"):
                    shutil.copy(os.path.join(TO, x), tmp)
            p = os.path.join(tmp, fn)
            s = open(p, encoding="utf-8").read()
            if s.count(old) != 1:
                print("%s ANCHOR %s (found %d)" % ("BROKEN", name, s.count(old)))
                continue
            open(p, "w", encoding="utf-8").write(s.replace(old, new))
            last, _out = run(tmp)
            ok = not (last.startswith("WALK ") and last.split()[1].split("/")[0] == last.split()[1].split("/")[1])
            red += ok
            print("%s %s -> %s" % ("red " if ok else "GREEN?", name, last))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    print("CONTROL %d/%d red" % (red, len(MUT)))
    return 0 if red == len(MUT) else 1


if __name__ == "__main__":
    sys.exit(main())
