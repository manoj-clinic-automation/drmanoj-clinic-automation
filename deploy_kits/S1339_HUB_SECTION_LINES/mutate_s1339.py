#!/usr/bin/env python3
"""S1339 mutants: each breaks ONE rule and has a case only it turns red. python mutate_s1339.py <to sanjeevni_approvals.py> <out dir>"""
import os, sys
src = open(sys.argv[1]).read(); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
M = {
 "m1_register_silent": ('        r = _s1339_unread(r, "The Stock Register ask", _e1339)\n', '        pass\n'),
 "m2_scans_misnamed": ('_s1339_unread(r, "Pharmacy scans not found in Marg", _e1339)', '_s1339_unread(r, "Scans", _e1339)'),
 "m3_month_silent": ("        r = _s1339_unread(r, \"The month's open asks\", _e1339)\n", '        pass\n'),
 "m4_alerts_silent": ('        r = _s1339_unread(r, "Pharmacy alerts", _e1339)\n', '        pass\n'),
 "m5_red_not_grey": ('[dict(cls="info", target="", text="%s could not be read', '[dict(cls="warn", target="", text="%s could not be read'),
 "m6_count_raised": ('    r = dict(r)\n    r["lines"]', '    r = dict(r)\n    r["count"] = int(r.get("count") or 0) + 1\n    r["lines"]'),
}
for k, (a, b) in M.items():
    assert src.count(a) == 1, k
    open(os.path.join(out, k + ".py"), "w").write(src.replace(a, b))
print("mutants:", " ".join(sorted(M)))
