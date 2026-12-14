#!/usr/bin/env python3
"""S1327 mutants. python mutate_s1327.py <to dir with darpan_kal.py + darpan_kal.html> <out dir>: each mutant a folder with both files."""
import os, shutil, sys
src, out = sys.argv[1], sys.argv[2]
M = {"m1_still_refused": ("darpan_kal.py", "and int(amount_p) != int(row[\"handed_p\"]):\n            if int(amount_p) < 0:", "and int(amount_p) != int(row[\"handed_p\"]) and False:\n            if int(amount_p) < 0:"),
     "m2_typed_lost": ("darpan_kal.py", "(_unit, iso, typed, row.get(\"handed_to\"), row.get(\"created_by\"), int(amount_p), u[\"user\"], now_iso()))", "(_unit, iso, int(amount_p), row.get(\"handed_to\"), row.get(\"created_by\"), int(amount_p), u[\"user\"], now_iso()))"),
     "m3_any_party": ("darpan_kal.py", "and not row.get(\"received_at\") and row.get(\"handed_to\") == who[1] \\", "and not row.get(\"received_at\") \\"),
     "m4_no_switch": ("darpan_kal.py", "return _setting(con, \"darpan_kal.s1327_count\", \"1\").strip() == \"0\"", "return False"),
     "m5_page_error": ("darpan_kal.html", 'if(!j.ok&&j.error==="not_yours"){ME={kind:"recipient"};return renderMine();}', ''),
     "m6_owner_blind": ("darpan_kal.py", "out[\"day\"] = dict(out[\"day\"], s1327=c)", "pass")}
for k, (f, a, b) in M.items():
    d = os.path.join(out, k); os.makedirs(d, exist_ok=True)
    for g in ("darpan_kal.py", "darpan_kal.html"):
        shutil.copyfile(os.path.join(src, g), os.path.join(d, g))
    t = open(os.path.join(d, f), encoding="utf-8").read(); assert t.count(a) == 1, k
    open(os.path.join(d, f), "w", encoding="utf-8").write(t.replace(a, b))
print("mutants:", " ".join(sorted(M)))
