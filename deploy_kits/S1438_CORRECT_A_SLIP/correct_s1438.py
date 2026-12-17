#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""correct_s1438.py <finance dir> <finance.db> [--apply] -- the owner's word of 17-Dec-2026 (13:53 and 14:27 IST) on the X-ray slips of 16-Dec:
slip 1737 was the other patient's, Knee studies (K/S); slip 1739 is the patient's whose name both carried, with the X-ray 1737 held. Done through the desk's own door (slip_correct.apply_hint), so it has
its record and its Undo; only while the desk itself names exactly these two slips. Prints no name, no clinic ID."""
import os
import sqlite3
import sys

DAY, MINE, HIS, WHO = "2026-12-16", 1737, 1739, "S1438 (Dr Manoj's word)"


def main():
    fd, db = sys.argv[1], sys.argv[2]
    go = "--apply" in sys.argv[3:]
    sys.path.insert(0, fd)
    import slip_correct as C
    import slip_log as SL
    con = sqlite3.connect(db, timeout=20) if go else sqlite3.connect("file:%s?mode=ro" % os.path.abspath(db), uri=True, timeout=20)
    con.row_factory = sqlite3.Row
    SL._audit = lambda c, t, i, a, before=None, after=None, who="": c.execute(
        "INSERT INTO audit_log (table_name, row_id, action, before_json, after_json, by_whom, at) VALUES (?,?,?,?,?,?,?)", (t, i, a, before, after, who, SL._stamp()))
    h = [x for x in C.hints(con, DAY) if [s["no"] for s in x["slips"]] == [MINE, HIS] and x["sec"] == "xray"]
    o = [x["id"] for x in (h[0]["opts"] if h else []) if "K/S" in x["n"] and not x.get("both")]
    if not h or len(o) != 1:
        print("slips %d and %d: left as they are (already put right, or changed since) -- look at them on the desk" % (MINE, HIS))
        return 0
    if not go:
        print("slips %d and %d: READY to be put right" % (MINE, HIS))
        return 0
    sid = [s["id"] for s in h[0]["slips"] if s["no"] == MINE][0]
    C.apply_hint(con, WHO, h[0]["key"], sid, o[0])
    m = {r["slip"]["slip_no"]: r["verdict"] for r in SL.match_day(con, DAY)["xp"]}
    print("slips %d and %d: put right . the day's report: 1737 %s, 1738 %s, 1739 %s" % (MINE, HIS, m.get(1737), m.get(1738), m.get(1739)))
    return 0


sys.exit(main())
