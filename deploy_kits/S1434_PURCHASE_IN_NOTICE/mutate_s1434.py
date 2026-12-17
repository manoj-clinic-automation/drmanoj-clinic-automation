#!/usr/bin/env python3
"""mutate_s1434.py <layout with the NEW files> <finance.db copy> <spine.db copy> -- each mutant must turn the walk red."""
import os, shutil, subprocess, sys, tempfile
new, db, sp = [os.path.abspath(x) for x in sys.argv[1:4]]
here = os.path.dirname(os.path.abspath(__file__))
O, H = "owner_notice.py", "marg_hand_change.py"
M = [(O, "if max(r[\"got\"] for r in g) < floor:", "if False:"),
     (O, "PUR_WAIT_MIN = 45", "PUR_WAIT_MIN = 0"),
     (O, "PUR_WAIT_MIN = 45", "PUR_WAIT_MIN = 600"),
     (O, "str(v)[:10] > pt:", "str(v)[:10] >= pt:"),
     (O, "str(v)[:10] > pt:", "False:"),
     (O, "elif pt[:7] == day[:7] and any(", "elif any("),
     (O, "elif pt[:7] == day[:7] and any(r[\"type\"] in (\"BILLWISE\", \"ITEMWISE\") for r in g)", "elif True"),
     (O, "for r in rows if (r[\"pf\"], r[\"pt\"]) == (pf, pt)):", "for r in rows if False):"),
     (O, "if any(lo <= z <= hi for r in rows", "if False and any(lo <= z <= hi for r in rows"),
     (O, "parts += [(\"purchase_in\", lambda: _part_purchase_in(con, now, since)),", "parts += ["),
     (O, "WATCH_URL if str(key).startswith(\"purchase_\") else CONSOLE_URL", "CONSOLE_URL"),
     (O, "(\"bill-wise\", \"item-wise\") if st else", "(\"item-wise\", \"bill-wise\") if st else"),
     (O, "head = head[:-2]", "head = head[:-3]"),
     (H, "new = owed >= TOL and _newer_bill(", "new = False and _newer_bill("),
     (H, "want = fall + paid_now", "want = fall"),
     (H, "if abs(want - sum(c)) < TOL:", "if sum(c) > 0:"),
     (H, "                    owed = new  ", "                    owed = 0.0  ")]
bad = 0
for n, (f, a, b) in enumerate(M, 1):
    t = tempfile.mkdtemp(); d = os.path.join(t, "c"); shutil.copytree(new, d, symlinks=True)
    s = open(os.path.join(d, f), encoding="utf-8").read()
    assert s.count(a) == 1, (n, s.count(a), a)
    open(os.path.join(d, f), "w", encoding="utf-8").write(s.replace(a, b))
    r = subprocess.run([sys.executable, "-B", os.path.join(here, "walk_s1434.py"), d, db, sp], capture_output=True, text=True)
    red = [x[4:8].strip() for x in r.stdout.splitlines() if x.startswith("RED")]
    print("m%d %s %s" % (n, "red" if red else "SURVIVED", ",".join(red))); bad += not red
    shutil.rmtree(t)
print("MUTANTS %d, survived %d" % (len(M), bad)); sys.exit(1 if bad else 0)
