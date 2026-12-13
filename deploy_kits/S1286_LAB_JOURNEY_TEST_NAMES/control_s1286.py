#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""control_s1286.py -- S1286_LAB_JOURNEY_TEST_NAMES (on install 1 of the NK lab journey). Runs walk_s1281.py on copies of the kit with ONE rule broken
in each; every mutant must turn the walk red (and the unbroken kit must be green first).
  python3 control_s1281.py <the kit's to/ folder> <the folder with the other live lab_*.py>  -> 'CONTROL n/m red' last."""
import os
import shutil
import subprocess
import sys
import tempfile

TO = os.path.abspath(sys.argv[1])
LIVE = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else TO
WALK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "walk_s1286.py")
MUT = [
    ("c1 a package's members kept on the line", "lab_journey.py",
     "            inside |= set(members.get(x) or [])", "            pass"),
    ("c2 a group code kept on the line", "lab_journey.py",
     "and not any(y != x and y.startswith(x) for y in cs)", ""),
    ("c3 dots kept in the name for the report time", "lab_journey.py", '.upper().replace(".", "")', ".upper()"),
    ("c4 lm_master not read", "lab_journey.py", '            if t == "test":', '            if t == "testX":'),
    ("c5 yesterday's row not marked", "lab_journey_web.py", '("कल " if d["day"] and d["day"] != J.today() else "", ', '("", '),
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
        tmp = tempfile.mkdtemp(prefix="c1286_")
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
