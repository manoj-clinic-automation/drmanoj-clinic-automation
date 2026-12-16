#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_same.py <folder with lab_journey.py> <the live finance folder> -- S1399's live-shape gate. Reads the LIVE lab.db
read-only (mode=ro), with the clock held still, through that folder's lab_journey.py: the last 45 days' bills, items,
bulk counts and day signatures and the test names. Prints ONE line: a fingerprint, counts, seconds. The installer runs it
with the old file and the new: the fingerprints must be equal. Never prints a name, a number or a line. Writes nothing."""
import datetime as dt
import hashlib
import json
import sqlite3
import sys
import time

sys.path.insert(0, sys.argv[2])
sys.path.insert(0, sys.argv[1])
import lab_journey as J                                                    # noqa: E402
import lab_door                                                            # noqa: E402,F401 -- every module's wraps, as in the service
import lab_bhawna as LB                                                    # noqa: E402

f = sqlite3.connect("file:%s?mode=ro" % J.FIN_DB, uri=True, timeout=10)
LB.LS._fin_db = lambda: f
NOW = dt.datetime.combine(dt.date.fromisoformat(sys.argv[3]), dt.time(6, 0), J.IST)
J.now = lambda: NOW
c = sqlite3.connect("file:%s?mode=ro" % J.LAB_DB, uri=True, timeout=20)
c.execute("BEGIN")                                                         # one snapshot for the whole reading
t0, n_i, n_b, h = time.time(), 0, 0, hashlib.md5()


def add(x):
    h.update(json.dumps(x, ensure_ascii=False, default=str, sort_keys=True).encode())


add(J.test_master(c))
for k in range(45):
    d = (NOW.date() - dt.timedelta(days=k)).isoformat()
    b = J.day_bills(c, d)
    its = J.items(c, d, LB._matched_ro(c, d))
    add([d, b, J.day_bills(c, d, "dthpc"), J.bulk_count(c, d), J.bk_day_sig(c, d), its])
    n_b, n_i = n_b + sum(len(v) for v in b.values()), n_i + len(its)
c.close()
print("LIVE %s %d bills, %d items of 45 days, %d test names; read in %.2f s" % (h.hexdigest()[:12], n_b, n_i, len(J.test_master(
    sqlite3.connect("file:%s?mode=ro" % J.LAB_DB, uri=True))[0]), time.time() - t0))
