#!/usr/bin/env python3
# mutate_s1256.py <layout dir> <m1..m6> -- one broken copy for the control; each must turn the walk red on a case of its own.
import sys

LAY, M = sys.argv[1], sys.argv[2]
EDITS = {
    "m1": ("amir_day.py", "    return h.replace(anchor, anchor + form, 1) if anchor in h else h\n", "    return h\n"),
    "m2": ("amir_day.py", '"no": "no_punch", "remote": "remote"}', '"no": "no_punch"}'),
    "m3": ("amir_day.py", "    if not rows or _s1256_remote_today(S):\n", "    if not rows:\n"),
    "m4": ("amir_day.py", "                n += cx.execute(\"INSERT OR IGNORE INTO s1256_register (bill_id, done_at, done_by) VALUES (?,?,?)\", (i, t, who)).rowcount\n",
           "                pass\n"),
    "m5": ("amir_visit.py", "    return _s1256_head(t) if rep.get(\"punch\") == \"remote\" else t\n", "    return t\n"),
    "m6": ("amir_day.py", "        out.append((\"Register mein Marg number: %d bill\" % len(rows), 2))\n", "        pass\n"),
}
f, a, b = EDITS[M]
p = "%s/%s" % (LAY, f)
t = open(p, encoding="utf-8").read()
if t.count(a) != 1:
    sys.exit("!! mutant %s: anchor found %d times" % (M, t.count(a)))
open(p, "w", encoding="utf-8").write(t.replace(a, b))
print("MUTANT", M)
