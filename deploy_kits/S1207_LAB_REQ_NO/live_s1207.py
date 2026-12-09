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
import re                                                                              # noqa: E402
vals = [v for (v,) in c.execute("SELECT req_no FROM bills WHERE req_no IS NOT NULL")]
dec = sum(1 for v in vals if re.fullmatch(r"\d+\.0+", v))          # a whole number kept as 8250.0 = the reader's fault
shapes = sorted(set(re.sub(r"\d", "9", v) for v in vals if not v.isdigit()))     # other forms: shown masked, never a value
idx = one("SELECT COUNT(*) FROM sqlite_master WHERE type='index' AND name='bills_req'")
if filled < MIN_FILLED:
    bad.append("slip numbers filled %d < %d" % (filled, MIN_FILLED))
if err:
    bad.append("copies in error %d" % err)
if dec:
    bad.append("%d whole slip numbers kept as x.0" % dec)
if not idx:
    bad.append("no index bills_req")
print("LIVE bills %d . slip number filled %d . changes logged on it %d . copies in error %d . not a plain number %d%s" % (
    n, filled, late, err, len([v for v in vals if not v.isdigit()]), (" (forms: %s)" % " ".join(shapes[:6])) if shapes else ""))
if bad:
    print("RED " + " . ".join(bad))
    sys.exit(1)
print("GREEN")
