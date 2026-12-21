#!/usr/bin/env python3
"""mutate_s1524.py <new month_jobs.py> <out dir> -- one mutant per folded part (each drops that part's addition); the walk must go red on each."""
import os, sys
src = open(sys.argv[1], encoding="utf-8").read()
M = {
    "m1_ensure_s1239": ("    # was S1239: + the repairs table\n    con.executescript(S1239_DDL)\n    con.commit()\n", ""),
    "m2_ensure_s1240": ("    # was S1240: + the done-record table\n    con.executescript(S1240_DDL)\n    con.commit()\n", ""),
    "m3_item_label_s1239": ("    if key in S1239_ROMAN:                                             # was S1239", "    if False and key in S1239_ROMAN:                                   # was S1239"),
    "m4_gv_msg_s1240": ("    if m in S1240_MSG:                                                 # was S1240", "    if False and m in S1240_MSG:                                       # was S1240"),
    "m5_init_s1156": ('        for ep, fix in (("month_jobs.owner_page", "owner"),', '        for ep, fix in () and (("month_jobs.owner_page", "owner"),'),
}
for name, (a, b) in M.items():
    assert src.count(a) == 1, name
    d = os.path.join(sys.argv[2], name)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "month_jobs.py"), "w", encoding="utf-8").write(src.replace(a, b))
print(" ".join(M))
