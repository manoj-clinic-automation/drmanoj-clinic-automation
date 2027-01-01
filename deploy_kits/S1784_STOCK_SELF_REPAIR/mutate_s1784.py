"""mutate_s1784.py -- kit S1784's control mutants: python mutate_s1784.py CODE_DIR m1..m5 (always a scratch copy). The case each must turn red:
  m1 F  a report that was there at the last full build is set aside too     m2 B  a healed build counts as a full one
  m3 D  only one report at a time is tried                                  m4 H  an hour still does not ring
  m5 G  Amir is asked for any report"""
import os
import sys

M = {
    "m1": ("spine/spine_build.py", 'if r.get("family") and _plain(r.get("read_at")) > full:', 'if r.get("family") and str(r.get("stamp") or "") > "20261231":'),
    "m2": ("spine/spine_build.py", "full_success_iso=(now if passed and not aside else", "full_success_iso=(now if passed else"),
    "m3": ("spine/spine_build.py", " + [set(order[:k]) for k in (2, 3)] + [set(order)]", ""),
    "m4": ("doctor_core.py", "hours(t, fs) >= 1 ", "hours(t, fs) >= 99 "),
    "m5": ("stock_ask.py", 'if str(a.get("family") or "").startswith("PURCHASE_") and re.match', 'if re.match'),
}
f, a, b = M[sys.argv[2]]
p = os.path.join(sys.argv[1], f)
s = open(p, encoding="utf-8").read()
if s.count(a) != 1:
    print("MUTANT %s: anchor found %d times" % (sys.argv[2], s.count(a)))
    sys.exit(1)
open(p, "w", encoding="utf-8").write(s.replace(a, b))
print("MUTANT %s made" % sys.argv[2])
