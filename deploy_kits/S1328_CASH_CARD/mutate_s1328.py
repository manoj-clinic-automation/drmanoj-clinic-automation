#!/usr/bin/env python3
"""S1328 mutants. python mutate_s1328.py <to dir> <out dir>: each mutant a folder holding the four files, one changed."""
import os, shutil, sys
src, out = sys.argv[1], sys.argv[2]
FILES = ("darpan_kal.py", "darpan_kal.html", "darpan_cash_card.js", "darpan_cash_card.html")
M = {"m1_her_sees_his": ("darpan_kal.py", "    days = _pending_days(con, who)\n    return jsonify(ok=True, me=dict(kind=who[0], party=me, user=u[\"user\"])", "    days = _pending_days(con, (\"owner\", None))\n    return jsonify(ok=True, me=dict(kind=who[0], party=me, user=u[\"user\"])"),
     "m2_nr_any_day": ("darpan_kal.py", "    if who[0] == \"recipient\" and row.get(\"handed_to\") != who[1]:\n        return jsonify(ok=False, error=\"not_yours\", message=\"This day was not handed to you.\"), 403\n", ""),
     "m3_remind_sticks": ("darpan_kal.py", "                if r[1] == \"remind\" and row.get(\"handed_p\") is not None:\n                    continue\n", ""),
     "m4_no_confirm": ("darpan_cash_card.js", "data-c=\"1\">Confirm", "data-c=\"1\">OK"),
     "m5_old_block": ("darpan_kal.html", " if(!window.S1328) return pendingHTML_s1327();\n", " return pendingHTML_s1327();\n"),
     "m6_darpan_blind": ("darpan_kal.html", "function renderStaff(j){renderStaff_s1328(j);\n fetch(\"/finance/darpan/kal/api/s1328/asks?_=\"", "function renderStaff(j){renderStaff_s1328(j);return;\n fetch(\"/finance/darpan/kal/api/s1328/asksX?_=\"")}
for k, (f, a, b) in M.items():
    d = os.path.join(out, k); os.makedirs(d, exist_ok=True)
    for g in FILES:
        shutil.copyfile(os.path.join(src, g), os.path.join(d, g))
    t = open(os.path.join(d, f), encoding="utf-8").read(); assert t.count(a) == 1, k
    open(os.path.join(d, f), "w", encoding="utf-8").write(t.replace(a, b))
print("mutants:", " ".join(sorted(M)))
