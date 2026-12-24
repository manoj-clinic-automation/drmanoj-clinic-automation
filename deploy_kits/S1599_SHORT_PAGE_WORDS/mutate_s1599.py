#!/usr/bin/env python3
# mutate_s1599.py -- each mutant breaks one rule of S1599; the walk must go red on each. usage: mutate_s1599.py NEWDIR CTLDIR DB WALK
import os, shutil, subprocess, sys, tempfile
NEW, CTL, DB, WALK = sys.argv[1:5]
M = [("m1 branch gone", 'elif rs.startswith("never came"):', 'elif rs.startswith("never came NOT"):'),
     ("m2 no year turn", '                y += 1 if int(m.group(2)) < int(str(l["day"] or "0000-12")[5:7] or 12) else 0\n', ''),
     ("m3 no day", '                wd = " (%s)" % day_name("%04d-%s-%s" % (y, m.group(2), m.group(1)))', '                wd = ""'),
     ("m4 tag Waiting", 'tag, words = "Closed", "Never came: your word" + wd', 'tag, words = "Waiting", "Never came: your word" + wd')]
bad = 0
for name, a, b in M:
    d = tempfile.mkdtemp(prefix="m1599_")
    try:
        for x in os.listdir(NEW):
            if x.endswith((".py", ".json")):
                shutil.copy2(os.path.join(NEW, x), d)
        p = os.path.join(d, "order_short.py")
        s = open(p, encoding="utf-8").read()
        if s.count(a) != 1:
            print("RED %s: anchor %d" % (name, s.count(a))); bad += 1; continue
        open(p, "w", encoding="utf-8").write(s.replace(a, b))
        out = subprocess.run([sys.executable, "-W", "ignore", "-B", WALK, d, CTL, DB], capture_output=True, text=True, timeout=120).stdout
        reds = [l.split()[1] for l in out.splitlines() if l.startswith("RED")]
        print("%s %s -> red %s" % ("ok " if reds else "RED", name, reds or "NONE"))
        bad += 0 if reds else 1
    finally:
        shutil.rmtree(d, ignore_errors=True)
print("MUTANTS %d/%d red" % (len(M) - bad, len(M)))
