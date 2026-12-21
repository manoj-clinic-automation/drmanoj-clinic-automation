#!/usr/bin/env python3
"""mutate_s1527.py <dir with the three new files> <out dir> -- one mutant per folded part (each drops or turns off that part); the walk must go red."""
import os, shutil, sys
SRC, OUT = sys.argv[1], sys.argv[2]
M = [
 ("day_check.py", "m01_fix_id_s1029", "    if msg:\n        return \"\", msg\n    return _fix_id_own(", "    if False:\n        return \"\", msg\n    return _fix_id_own("),
 ("day_check.py", "m02_reg_s1034", "    if getattr(_S1034_TL, \"net\", False):\n", "    if False:\n"),
 ("day_check.py", "m03_check_s1034", "        if w <= 0 or g != w or", "        if True or w <= 0 or g != w or"),
 ("day_check.py", "m04_check_s1074", "        if len(nf) != 1:\n", "        if True:\n"),
 ("day_check.py", "m05_cards_s1036", "        if english and msg:\n", "        if False:\n"),
 ("check_screens.py", "m06_attach_s1022", "        rec.bp.add_url_rule(rec.CP + \"/bar.js\", \"s1022_bar_js\", _s1022_bar_js)\n", "        raise RuntimeError(\"m06\")\n"),
 ("check_screens.py", "m07_attach_s1026", "        rec.bp.add_url_rule(rec.CP + \"/go.js\", \"s1026_go_js\", _s1026_go_js)\n", "        raise RuntimeError(\"m07\")\n"),
 ("check_screens.py", "m08_view_s1026", "    v[\"go\"] = ", "    v[\"_go\"] = "),
 ("check_screens.py", "m09_staff_s1042", "        ordered = _s1042_order(list(others))\n", "        ordered = list(others)\n"),
 ("check_screens.py", "m10_auto_s1054", "        n = s1054_auto(con)\n", "        n = 0\n"),
 ("check_screens.py", "m11_pick_s1054", "        for s in _s1054_slips(con, row[\"day\"]):\n", "        for s in []:\n"),
 ("check_screens.py", "m12_answer_s1054", "    if key.startswith(\"xf:\") and m:\n", "    if False:\n"),
 ("check_screens.py", "m13_lab_week", "LAB_WEEK = 14 ", "LAB_WEEK = 7 "),
 ("check_screens.py", "m14_joint_badge", "if STAFF_PAGE.count(S1042_BADGE_FROM) == 1:\n", "if False:\n"),
 ("slip_log.py", "m15_blood_s1462", "        _s1462_hold(con)\n    except Exception as ex:                              # noqa: BLE001 -- never blocks the list\n        _s1025_log(\"S1462 hold",
  "        pass\n    except Exception as ex:                              # noqa: BLE001 -- never blocks the list\n        _s1025_log(\"S1462 hold"),
 ("slip_log.py", "m16_blood_s1023", "    pend = [o for o in pend if not (o.get(\"outcome\") == \"lab_missed\"", "    pend = [o for o in pend if True or not (o.get(\"outcome\") == \"lab_missed\""),
 ("slip_log.py", "m17_xray_s1035", "        if cut:\n            rows = [o for o in rows", "        if False:\n            rows = [o for o in rows"),
 ("slip_log.py", "m18_xray_s1029", "        rows = _s1029_split(con)[0]\n", "        rows = _xray_pending_own(con)\n"),
 ("slip_log.py", "m19_split_s1051", "        if done:\n            keep = [o for o in keep", "        if False:\n            keep = [o for o in keep"),
 ("slip_log.py", "m20_split_s1036", "            if memo and memo[0] is con and memo[1] == con.total_changes:\n", "            if False:\n"),
 ("slip_log.py", "m21_match_s1462", "    nm, cid = _s1462_split(name)\n    if cid:\n        p = patient(con, cid)\n", "    nm, cid = _s1462_split(name)\n    if False:\n        p = patient(con, cid)\n"),
 ("slip_log.py", "m22_cand_s1462", "    if cid:\n        try:\n            near = []\n", "    if False:\n        try:\n            near = []\n"),
 ("slip_log.py", "m23_cand_s1468", "        if more:\n            fixed = ", "        if False:\n            fixed = "),
 ("slip_log.py", "m24_pendb_s1462", "        box = _s1462_box(con, u)\n", "        box = \"\"\n"),
 ("slip_log.py", "m25_pendx_s1029", "        if not ans:\n            return h\n", "        if True:\n            return h\n"),
 ("slip_log.py", "m26_lab_window", "LAB_WINDOW_DAYS = 30 ", "LAB_WINDOW_DAYS = 14 "),
 ("slip_log.py", "m27_pend_blood", "PEND_BLOOD_DAYS = 30 ", "PEND_BLOOD_DAYS = 14 "),
]
for f, name, a, b in M:
    src = open(os.path.join(SRC, f), encoding="utf-8").read()
    assert src.count(a) == 1, (name, src.count(a))
    d = os.path.join(OUT, name); os.makedirs(d, exist_ok=True)
    for g in ("check_screens.py", "slip_log.py", "day_check.py"):
        shutil.copy(os.path.join(SRC, g), d)
    open(os.path.join(d, f), "w", encoding="utf-8").write(src.replace(a, b))
print(len(M), "mutants")
