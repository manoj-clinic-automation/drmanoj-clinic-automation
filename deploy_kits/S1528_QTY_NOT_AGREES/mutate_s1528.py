#!/usr/bin/env python3
"""mutate_s1528.py <new code dir> <old code dir> <copy of finance.db> [first last] -- each mutant of the kit's files must turn the walk red."""
import os, shutil, subprocess, sys, tempfile
NEW, OLD, DB = [os.path.abspath(x) for x in sys.argv[1:4]]
WALK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "walk_s1528.py")
P = "bill_lines.py"
M = [("m1 money to the rupee: Agrees again", P, "    elif sq and paid is not None and abs(sq - paid) > 0.01 and abs(sq - paid - free) > 0.01:    # S1528", "    elif False:    # S1528"),
     ("m2 within 2 per cent: 'no cost' again", P, "            qdoubt = (sq, paid)                               # S1528 (F-2339): never 'Agrees'", "            pass                               # S1528 (F-2339): never 'Agrees'"),
     ("m3 the doubt never said", P, "    if qdoubt:                                                # S1528", "    if False:                                                # S1528"),
     ("m4 the quantities not named", P, "% (g(qdoubt[0]), g(qdoubt[1])))", "% (\"\", \"\"))")]
a, b = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (1, len(M))
live = 0
for name, f, old, new in M[a - 1:b]:
    t = tempfile.mkdtemp(prefix="s1528m_"); d = os.path.join(t, "code"); shutil.copytree(NEW, d, symlinks=True)
    p = os.path.join(d, f); s = open(p, encoding="utf-8").read()
    if s.count(old) != 1:
        print("MUTANT-ANCHOR-MISSING", name, s.count(old)); live += 1; shutil.rmtree(t); continue
    open(p, "w", encoding="utf-8").write(s.replace(old, new))
    r = subprocess.run([sys.executable, "-B", "-W", "ignore", WALK, d, OLD, DB], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    w = [l for l in r.stdout.splitlines() if l.startswith("WALK ")]
    killed = bool(w) and w[-1].split()[1].split("/")[0] != w[-1].split()[1].split("/")[1]
    reds = [l.split()[1] for l in r.stdout.splitlines() if l.startswith("RED")]
    print("%s %s  %s" % ("killed" if killed else "LIVED ", name, " ".join(reds[:8])))
    live += 0 if killed else 1
    shutil.rmtree(t)
print("MUTANTS %d/%d killed" % (len(M[a - 1:b]) - live, len(M[a - 1:b])))
