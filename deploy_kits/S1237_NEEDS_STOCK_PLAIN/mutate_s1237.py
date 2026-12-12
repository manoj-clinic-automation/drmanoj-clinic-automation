"""S1237 mutants: python mutate_s1237.py <finance_dir> m1|m2|m3 -- each must turn the walk red."""
import os, sys
d, m = sys.argv[1], sys.argv[2]
p = os.path.join(d, "sanjeevni_approvals.py"); s = open(p, encoding="utf-8").read()
a, b = {"m1": ("        if vou_seen and _S1237_STAGE.match(t):\n            continue", "        if False:\n            continue"),
        "m2": ('return "Marg took %s %s than voucher %s" % (q, "more" if neg else "less", vno)', 'return "Marg took %s %s than voucher %s" % (q, "less" if neg else "more", vno)'),
        "m3": ('            new = [l for l in new if l.get("key") not in seen]', '            new = list(new)')}[m]
assert s.count(a) == 1, m
open(p, "w", encoding="utf-8").write(s.replace(a, b))
print("MUTANT", m)
