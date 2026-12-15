#!/usr/bin/env python3
"""S1374 mutants. python mutate_s1374.py <to dir> <out dir> -- one folder each, holding the one file made wrong."""
import os, sys
M = {
 "m1_never_afresh": ("porders.py", "        m = (rnd, self.con.total_changes)\n", "        m = 1\n"),
 "m2_always_afresh": ("porders.py", "        if self.off or self.ctx is None or m != self.mark:\n", "        if True:\n"),
 "m3_kept_answer": ("record_judges.py", 'k[0] in ("carried", "fam_bill")', 'k[0] in ("fam_bill",)'),
 "m4_names_any_type": ("stock_figure.py", "        if type(s) is not str:\n            return f(s)\n", ""),
 "m5_names_clipped": ("stock_watch.py", "        r = seen.get(s)\n", "        s = s[:12]\n        r = seen.get(s)\n"),
 "m6_pace_days": ("darpan_book.py", 'OR._s470_days(con, "order.pace_days")', '7'),
 "m7_purchases_days": ("darpan_book.py", 'OR._s470_days(con, "order.lot_history_days")', '3'),
 "m8_no_switch": ("porders.py", '("ALL_OFF", "S1374_OFF")', '("ALL_OFF",)'),
}
src, out = sys.argv[1:3]
for n, (f, a, b) in M.items():
    t = open(os.path.join(src, f), encoding="utf-8", newline="").read()
    assert t.count(a) == 1, (n, t.count(a))
    os.makedirs(os.path.join(out, n), exist_ok=True)
    open(os.path.join(out, n, f), "w", encoding="utf-8", newline="").write(t.replace(a, b))
