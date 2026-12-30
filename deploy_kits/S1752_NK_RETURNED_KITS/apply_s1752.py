#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""apply_s1752.py apply | undo -- S1752's rows. finance.db (FINANCE_DB): the kits returned from Gaurav's bill 2217. lab.db (LAB_DB): the costs the newly scanned bills prove,
by S1723's rule: only where a pack's number of tests is certain (written on it, or a card), never a bottle in ml, never a cost he typed. The bills must say the figure listed
here at that moment, else nothing is written. PYTHONPATH holds the folder of the lab files."""
import json
import os
import sqlite3
import sys

import lab_master as M
import lab_masters_page as P
import lab_test_costs as T

VIA = "S1752"
RET = dict(bill=494, no="2217", total_p=5206700, said="B12, TSH and HbA1c kits returned, no changed bill given")
RET_P, RET_YM = 1014900, "2026-09"
PLAN = {
    "lm:G08S02T13": (45, 9.0, "Bill 2925, 30 Nov: ₹450 for 50 cards."),
    "lm:G08S01T20": (205, 87.0, "Bill 2925, 30 Nov: ₹870 for 10 cards."),
    "vitamin d": (283.5, 258.28, "Bill 2925, 30 Nov: ₹6,457 for 25 tests (Finova)."),
    "lm:G06S01T10": (None, 114.4, "Bill 1860, 31 Aug: ₹2,860 for 25 tests (Finova)."),
    "lm:G08S02T23": (22.5, 24.0, "Bill 2925, 30 Nov: ₹24 a card."),
}


def main(what):
    import expense_feed as F                                               # noqa: PLC0415
    now = F.now().strftime("%Y-%m-%d %H:%M:%S")
    f, c = sqlite3.connect(F.DB, timeout=60), P.con_rw()
    if what == "undo":
        a = f.execute("UPDATE lab_expense_entry SET gone_at=?, gone_by=? WHERE kind='return' AND who=? AND gone_at IS NULL", (now, "undo " + VIA, VIA)).rowcount
        b = c.execute("UPDATE lab_answer SET status='undone' WHERE kind='m_cost' AND via=? AND status IS NULL", (VIA,)).rowcount
        f.commit(); c.commit()                                             # noqa: E702
        print("UNDONE %d return, %d cost rows" % (a, b))
        return 0
    c.execute("BEGIN IMMEDIATE")
    try:
        L = M.master(c)
        best, todo, mine = T.bills(L["ans"])[0], [], []
        for i, (old, new, note) in PLAN.items():
            o, k = c.execute("SELECT who FROM lab_answer WHERE kind='m_cost' AND key=? AND field='now' AND status IS NULL ORDER BY id DESC LIMIT 1", (i,)).fetchone(), L["by"][i]["cost"]
            if o and o[0] != "claude":
                mine.append(i)
                continue
            if k["now"] != old or i not in best or abs(best[i]["cost"] - new) > .011:
                raise ValueError("%s: in force %s (%s expected), the bills say %s (%s expected)" % (i, k["now"], old, (best.get(i) or {}).get("cost"), new))
            todo.append((i, new, note, k))
        for i, new, note, k in todo:
            for md in ("now", "em"):
                M._put(c, "m_cost", i, md, ("%.2f" % new).rstrip("0").rstrip("."), None if k[md] is None else str(k[md]), "claude", note, VIA)
        if not f.execute("SELECT 1 FROM lab_expense_entry WHERE kind='return' AND gone_at IS NULL AND what=?", (json.dumps(RET),)).fetchone():
            f.execute("INSERT INTO lab_expense_entry (ym, kind, what, amount_p, who, at) VALUES (?, 'return', ?, ?, ?, ?)", (RET_YM, json.dumps(RET), RET_P, VIA, now))
        c.commit(); f.commit()                                             # noqa: E702
    except Exception as ex:                                                # noqa: BLE001
        c.rollback(); f.rollback()                                         # noqa: E702
        print("STOP %s" % ex)
        return 1
    print("APPLIED 1 return, %d tests; left as he typed them: %s" % (len(todo), ", ".join(mine) or "none"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))