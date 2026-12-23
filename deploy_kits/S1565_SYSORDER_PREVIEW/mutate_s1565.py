#!/usr/bin/env python3
"""mutate_s1565.py <new code dir> <old code dir> <copy of finance.db> [first last] -- each mutant of the kit's files must turn the walk red."""
import os, shutil, subprocess, sys, tempfile
NEW, OLD, DB = [os.path.abspath(x) for x in sys.argv[1:4]]
WALK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "walk_s1565.py")
SP, OB = "sys_preview.py", "owner_book.py"
M = [("m1 the hold set on the live database, not the copy", SP, "    d.execute(\"UPDATE setting SET value='1' WHERE key='sysorder.on'\")",
      "    s.execute(\"UPDATE setting SET value='1' WHERE key='sysorder.on'\"); s.commit()"),
     ("m2 anyone may open it", SP, "        if kind != \"owner\":", "        if False:"),
     ("m3 the copy left behind", SP, "            shutil.rmtree(tmp, ignore_errors=True)", "            pass"),
     ("m4 no banner", SP, "        return (h[:i] + b + h[i:]) if i >= 0 else (b + h)", "        return h"),
     ("m5 not mounted", OB, "        sys_preview.mount(app, auth)", "        pass")]
a, b = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (1, len(M))
live = 0
for name, f, old, new in M[a - 1:b]:
    t = tempfile.mkdtemp(prefix="s1565m_"); d = os.path.join(t, "code"); shutil.copytree(NEW, d, symlinks=True)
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
