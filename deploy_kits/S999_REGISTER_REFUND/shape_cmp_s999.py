"""shape_cmp_s999: FROM vs TO digests -- every day before 29-Nov must be identical; later days are counted, not judged."""
import json, sys
a, b = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
old = [d for d in a if d < "2026-11-29"]
same = sum(1 for d in old if a[d] == b.get(d))
errs = sum(1 for x in list(a.values()) + list(b.values()) if str(x).startswith("error"))
late = sum(1 for d in a if d >= "2026-11-29" and a[d] != b.get(d))
ok = same == len(old) and errs == 0
print("SHAPE999 %s: %d of %d days before 29-Nov identical, errors %d, %d later day(s) read differently (the desk's rows)" % (
    "PASS" if ok else "FAIL", same, len(old), errs, late))
