#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1643.py <code dir> -- S1643: the scan run once on a COPY of today's lab.db (LAB_DB / FIN_DB point at the copies; the installer
removes them). Counts only: no name; an IPD by its last 4. Prints 'LIVE ...' lines; exit 1 if the scan cannot run."""
import collections
import os
import sqlite3
import sys

sys.path.insert(0, os.path.abspath(sys.argv[1]))
import types                                                                # noqa: E402

fa = types.ModuleType("finance_app")
fa.current_user = lambda: {}
sys.modules["finance_app"] = fa
import lab_staff as LS                                                      # noqa: E402
import lab_journey as J                                                     # noqa: E402

LS._fin_db = lambda: sqlite3.connect("file:%s?mode=ro" % J.FIN_DB, uri=True, timeout=10)
import lab_urine_later as UL                                                # noqa: E402

c = UL.con()
try:
    n = UL.scan(c)
    rs = UL.rows(c)
    by = collections.Counter(r["state"] for r in rs)
    late = sum(1 for r in rs if r["state"] == "open" and UL.age(r["day0"]) >= UL.REMIND)
    money = collections.Counter(r["money"] for r in rs if r["state"] == "linked")
    print("LIVE scan: %s" % " . ".join("%s %d" % kv for kv in sorted(n.items())))
    print("LIVE rows: %s . waiting 3+ days %d . money of the linked: %s" % (" . ".join("%s %d" % kv for kv in sorted(by.items())) or "none", late,
                                                                         " . ".join("%s %d" % kv for kv in sorted(money.items())) or "-"))
    for r in rs[:8]:
        print("LIVE   IPD …%s . %s . Lab No. %s %s . %s%s" % (r["ipd"][-4:], r["kind"], r["lab0"], r["day0"], r["state"],
                                                          (" -> Lab No. %s %s (%s)" % (r["lab1"], r["day1"], r["money"])) if r["bk1"] else ""))
finally:
    c.close()
