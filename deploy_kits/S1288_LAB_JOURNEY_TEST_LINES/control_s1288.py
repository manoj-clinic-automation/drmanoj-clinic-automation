#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""control_s1288.py -- S1288_LAB_JOURNEY_TEST_LINES (on install 1 of the NK lab journey). Runs walk_s1281.py on copies of the kit with ONE rule broken
in each; every mutant must turn the walk red (and the unbroken kit must be green first).
  python3 control_s1281.py <the kit's to/ folder> <the folder with the other live lab_*.py>  -> 'CONTROL n/m red' last."""
import os
import shutil
import subprocess
import sys
import tempfile

TO = os.path.abspath(sys.argv[1])
LIVE = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else TO
WALK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "walk_s1288.py")
MUT = [
    ("d1 a subgroup member's parts kept", "lab_journey.py",
     ' or any(x.startswith(p) for p in inside if p and re.match(r"^G\\d\\dS\\d\\d$", p))', ''),
    ("d2 comment lines kept", "lab_journey.py", '        if x.startswith("G99"):                                            # Labmate', '        if x.startswith("GXX"):                                            # Labmate'),
    ("d3 a subgroup billed whole shown as its parts", "lab_journey.py", ' and x[:6] in cs:', ' and False:'),
    ("d4 group headers kept", "lab_journey.py", 'if re.match(r"^G\\d\\d$", x) and any(', 'if False and any('),
    ("d5 members kept on the line", "lab_journey.py", "            inside |= set(members.get(x) or [])", "            pass"),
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
        tmp = tempfile.mkdtemp(prefix="c1288_")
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
