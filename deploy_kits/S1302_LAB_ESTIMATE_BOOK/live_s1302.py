#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1302.py -- S1302_LAB_ESTIMATE_BOOK, step [5/6]: on a COPY of the live lab.db -- a booking priced from the live rate
table (the two commonest tests + the first package, 10 %), kept, listed on Samples as "आने वाले" and pre-filled; counts only,
no patient; the live lab.db is not written (its table is made at the first real booking).
  python3 live_s1302.py <finance dir> <live lab.db> <scratch dir>   -> 'LIVE ok' last, exit 0."""
import os
import sqlite3
import sys

FIN, LIVE_DB, SCR = sys.argv[1], sys.argv[2], sys.argv[3]
COPY = os.path.join(SCR, "lab_copy_s1302.db")
src = sqlite3.connect("file:%s?mode=ro" % LIVE_DB, uri=True, timeout=30)
dst = sqlite3.connect(COPY)
src.backup(dst)
src.close()
dst.close()
os.environ["LAB_DB"] = COPY
sys.path.insert(0, FIN)
import lab_journey as J                                                    # noqa: E402
import lab_journey_web as W                                                # noqa: E402

c = J.con(COPY)
try:
    items, _often = W.est_model(c)
    tests = [x["c"] for x in items if x["k"] == "test"][:2]
    pk = [x["c"] for x in items if x["k"] == "package"][:1]
    keep, sub, d, amt, txt, fast = W.bk_price(c, tests + pk, 10, 0)
    bid, day = W.book(c, "S1302-live", {"slot": "tom", "items": tests + pk, "dp": 10, "name": "LIVE CHECK", "amt": amt})
    n = c.execute("SELECT COUNT(*) FROM lab_booking WHERE state='open'").fetchone()[0]
    c.execute("UPDATE lab_booking SET day=? WHERE id=?", (J.today(), bid))
    c.commit()
    sec = W._bk_section(c)
finally:
    c.close()
os.remove(COPY)
print("   the basket: %d items . total %s . 10%% off %s (the package not discounted) . amount %s . fasting %s" % (
    len(keep), J.inr(sub), J.inr(d), J.inr(amt), "yes" if fast else "no"))
print("   on the copy: booking kept for %s . open bookings %d . 'आने वाले' drawn %s" % (
    J.dm(day), n, "yes" if "आने वाले · 1" in sec and "?bk=%d" % bid in sec else "NO"))
if not keep or "आने वाले · 1" not in sec:
    print("LIVE red: the booking did not keep or show")
    sys.exit(1)
print("LIVE ok")
