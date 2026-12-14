#!/usr/bin/env python3
"""make_s1333.py <staff_home.py (S1332's)> OUTDIR -- S1333 (the parent, S704, 14-Dec-2026): the attendance machine spells Ranjit
'Ranjeet'; his home's 'Meri attendance' now reads either spelling (still exactly one person must match). Each edit once, else STOP."""
import os, sys
def once(s, o, n, w):
    k = s.count(o)
    if k != 1:
        sys.exit("STOP: %s matched %d times" % (w, k))
    return s.replace(o, n)
s = open(sys.argv[1], encoding="utf-8").read()
s = once(s, 'VERSION = "S1332"', 'VERSION = "S1333"', "VERSION")
s = once(s, '    "ranjit": {"name": "Ranjit", "places": True,', '    "ranjit": {"name": "Ranjit", "att": ("ranjit", "ranjeet"), "places": True,', "ranjit")
s = once(s, '    lg = str(login or "").strip().lower()\n    def first(r):',
         '    lg = str(login or "").strip().lower()\n    names = set(STAFF.get(lg, {}).get("att") or (lg,))       # S1333: the machine\'s own spelling too\n    def first(r):', "names")
s = once(s, '    pres = [r for r in (d.get("present") or []) if first(r) == lg]\n    absn = [r for r in (d.get("absent") or []) if first(r) == lg]\n',
         '    pres = [r for r in (d.get("present") or []) if first(r) in names]\n    absn = [r for r in (d.get("absent") or []) if first(r) in names]\n', "match")
os.makedirs(os.path.join(sys.argv[2], "finance"), exist_ok=True)
open(os.path.join(sys.argv[2], "finance", "staff_home.py"), "w", encoding="utf-8", newline="").write(s)
print("made: staff_home.py")
