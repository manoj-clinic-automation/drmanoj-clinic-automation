#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""watch_look.py -- S1530: the new card's counts on a COPY of the live lab.db (SQLite's backup; the live file is never written).
Prints the 7-day totals per watched login only -- no patient, no amount.
  python3 -B watch_look.py <folder with the new lab_owner.py> <folder with the live lab_*.py> <lab dir> <scratch>  -> 'LOOK ok; ...' last."""
import os
import sqlite3
import sys

NEW, LIVE, LAB, SCR = [os.path.abspath(x) for x in sys.argv[1:5]]
os.makedirs(SCR, exist_ok=True)
db = os.path.join(SCR, "lab.db")
try:
    s = sqlite3.connect("file:%s?mode=ro" % os.path.join(LAB, "lab.db"), uri=True, timeout=30)
    d = sqlite3.connect(db)
    s.backup(d); d.close(); s.close()
except Exception as ex:                                                    # noqa: BLE001
    print("LOOK BAD the copy: %s" % ex); sys.exit(1)
os.environ.update(LAB_HOME=SCR, LAB_DB=db, LAB_DTH_DB=os.path.join(SCR, "none.db"))
sys.path[:0] = [NEW, LIVE]
fa = type(sys)("finance_app")
fa.current_user = lambda: {}
sys.modules["finance_app"] = fa
try:
    import lab_owner as O
    assert os.path.dirname(os.path.abspath(O.__file__)) == NEW
    import lab_journey as J
    c = J.con(db)
    ds, out = O.watch_counts(c, ["sandeep", "surendra"])
    c.close()
    h = O.watch_card()
except Exception as ex:                                                    # noqa: BLE001
    print("LOOK BAD %s: %s" % (type(ex).__name__, ex)); sys.exit(1)
if "<table" not in h or "Could not be read" in h:
    print("LOOK BAD the card did not draw"); sys.exit(1)
tot = dict((w, [sum(out[(w, x)][k] for x in ds) for k in (0, 1)]) for w in ("sandeep", "surendra"))
print("LOOK ok; the card draws; %d days from %s: Sandeep %d taps, %d discharges . Surendra %d taps, %d discharges" % (
    len(ds), ds[-1], tot["sandeep"][0], tot["sandeep"][1], tot["surendra"][0], tot["surendra"][1]))
