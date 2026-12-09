# S1206 control: makes one mutant copy of the new files in <dir> (argv: <dir> <m1|m2|m3|m4>). Each has a walk case only it turns red.
import sys, os
d, m = sys.argv[1], sys.argv[2]
R = {"m1": ("purchase_app.py", '        f2["bill_no"] = b.get("bill_no")\n', '        f2["bill_no"] = f.get("bill_no")\n'),
     "m2": ("purchase_app.py", '        same2, why2 = _s1189_same_bill_before_s1206(cx, s, f2, b)\n', '        same2, why2 = True, "mutant"\n'),
     "m3": ("scan_register.py", '        if d.get("state") == "agrees" and n > 0:\n', '        if n > 0:\n'),
     "m4": ("scan_register.py", '            if d.get("s1200"):\n                d["words"] = _s750_words(d)\n', '            pass\n')}
f, old, new = R[m]
p = os.path.join(d, f); s = open(p, encoding="utf-8").read()
assert s.count(old) == 1, "mutant anchor %s not found once" % m
open(p, "w", encoding="utf-8").write(s.replace(old, new))
print("MUTANT %s made" % m)
