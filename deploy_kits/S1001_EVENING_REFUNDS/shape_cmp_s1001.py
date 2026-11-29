"""shape_cmp_s1001 -- FROM and TO give the same missing count, shape lines and error on every real day; TO adds only refunds."""
import json, sys
a, b = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
diff = [d for d in sorted(set(a) | set(b)) if (a.get(d) or [None])[:2] + (a.get(d) or [None] * 4)[3:4] != (b.get(d) or [None])[:2] + (b.get(d) or [None] * 4)[3:4]]
err = [d for d in b if str(b[d][0]).startswith("ERR")]
rf = sum(int(v[2]) for v in b.values() if len(v) > 2)
print("SHAPE1001 %s days %d same %d differ %d errors %d refund lines (TO) %d" % ("PASS" if not diff and not err and a else "FAIL", len(b),
      len(b) - len(diff), len(diff), len(err), rf))
