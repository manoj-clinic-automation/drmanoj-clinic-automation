#!/usr/bin/env python3
"""live_s1207.py <lab.db> -- kit S1207 [5/6]: after the first reader pass, the slip-number column against the live
lab.db -- COUNTS ONLY, never a number or a name. Exit 0 = every line holds. MIN_FILLED (env, default 1: j_reqno_S667
10:59 09-Dec found 1 bill with Req. No in the live Labmate copy)."""
import os
import sqlite3
import sys

c = sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True, timeout=60)
one = lambda sql: c.execute(sql).fetchone()[0]                                         # noqa: E731
MIN_FILLED = int(os.environ.get("MIN_FILLED", 1))
bad = []
cols = [r[1] for r in c.execute("PRAGMA table_info(bills)")]
if "req_no" not in cols:
    print("RED bills has no req_no column")
    sys.exit(1)
n = one("SELECT COUNT(*) FROM bills")
filled = one("SELECT COUNT(*) FROM bills WHERE req_no IS NOT NULL")
late = one("SELECT COUNT(*) FROM bill_changes WHERE field='req_no'")
err = one("SELECT COUNT(*) FROM copies WHERE status='error'")
dec = one("SELECT COUNT(*) FROM bills WHERE req_no LIKE '%.%'")
idx = one("SELECT COUNT(*) FROM sqlite_master WHERE type='index' AND name='bills_req'")
if filled < MIN_FILLED:
    bad.append("slip numbers filled %d < %d" % (filled, MIN_FILLED))
if err:
    bad.append("copies in error %d" % err)
if dec:
    bad.append("%d slip numbers kept with a decimal point" % dec)
if not idx:
    bad.append("no index bills_req")
print("LIVE bills %d . slip number filled %d . changes logged on it %d . copies in error %d" % (n, filled, late, err))
if bad:
    print("RED " + " . ".join(bad))
    sys.exit(1)
print("GREEN")
