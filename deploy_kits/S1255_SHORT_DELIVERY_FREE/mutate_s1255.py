#!/usr/bin/env python3
# mutate_s1255.py <layout dir> <m1..m4> -- one broken copy for the control; each must turn the walk red on a case of its own.
import sys

LAY, M = sys.argv[1], sys.argv[2]
EDITS = {
    "m1": ('                    x["billed_qty"] = max(0, int(round(int(bq) - fr)))\n', '                    pass\n'),
    "m2": ('                if fr > 0 and int(round(r["bill"] - fr)) == int(r["tap"]):\n                    continue\n', '                pass\n'),
    "m3": ('    r["fixes"] = [f for f in (r.get("fixes") or []) if "poochhein" not in str(f.get("fix") or "")]\n', ''),
    "m4": ('    con.execute("UPDATE stock_trace SET status=\'fixed\', seen_by=?, seen_at=? WHERE id=37", (who, now_iso()))\n', ''),
}
a, b = EDITS[M]
p = "%s/stock_watch.py" % LAY
t = open(p, encoding="utf-8").read()
if t.count(a) != 1:
    sys.exit("!! mutant %s: anchor found %d times" % (M, t.count(a)))
open(p, "w", encoding="utf-8").write(t.replace(a, b))
print("MUTANT", M)
