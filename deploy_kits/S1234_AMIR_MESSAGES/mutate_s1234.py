"""S1234 mutants: python mutate_s1234.py <finance_dir> m1|m2|m3|m4 -- each must turn the walk red."""
import sys, os
d, m = sys.argv[1], sys.argv[2]
f = "amir_day.py" if m == "m4" else "amir_visit.py"
p = os.path.join(d, f); s = open(p, encoding="utf-8").read()
a, b = {"m1": ('        if it["key"] == "batchstock":\n            continue', '        if False:\n            continue'),
        "m2": ('    if len(bills) < _int(con, "amir_visit.bills_min", 5):', '    if len(bills) < 1:'),
        "m3": ("total_seconds() > 12 * 3600:", "total_seconds() > 99 * 3600:"),
        "m4": ("    if login not in _av1234.owners(cx):\n        return jsonify(ok=False, error=\"not_allowed\"), 403", "    pass")}[m]
assert s.count(a) == 1, m
open(p, "w", encoding="utf-8").write(s.replace(a, b))
print("MUTANT", m)
