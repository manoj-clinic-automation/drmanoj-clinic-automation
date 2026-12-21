#!/usr/bin/env python3
"""mutate_s1526.py <new code dir> <old code dir> <copy of finance.db> [first last] -- each mutant of the kit's files must turn the walk red."""
import os, shutil, subprocess, sys, tempfile
NEW, OLD, DB = [os.path.abspath(x) for x in sys.argv[1:4]]
WALK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "walk_s1526.py")
P = "porders_s454.py"
M = [("m1 the row and title keep the old name", P, '"r_credit": ("Purchase return", "Purchase return")', '"r_credit": ("Dealer ka credit note", "Purchase return")'),
     ("m2 the button keeps the old words", P, '"credit_scan": ("Purchase return scan karein", "Scan the purchase return")', '"credit_scan": ("Credit note scan karo", "Scan the purchase return")'),
     ("m3 the top line keeps 'credit note'", P, '"credit_top": ("Purchase return ka kaagaz aate hi scan karein."', '"credit_top": ("Dealer se credit note aate hi scan kijiye."'),
     ("m4 English not changed", P, '"r_credit": ("Purchase return", "Purchase return")', '"r_credit": ("Purchase return", "Dealer\'s credit note")')]
a, b = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (1, len(M))
live = 0
for name, f, old, new in M[a - 1:b]:
    t = tempfile.mkdtemp(prefix="s1526m_"); d = os.path.join(t, "code"); shutil.copytree(NEW, d, symlinks=True)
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
