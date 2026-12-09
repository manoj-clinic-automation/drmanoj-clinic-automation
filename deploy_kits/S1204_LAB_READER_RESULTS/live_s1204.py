#!/usr/bin/env python3
"""live_s1204.py <lab.db> <lab_state.db> -- kit S1204 [5/6]: after the first reader pass, the new tables against the
live lab.db -- COUNTS ONLY, never a name or a value. Exit 0 = every line holds. Minimums (env, for the rehearsal):
MIN_RESULTS 120000 . MIN_REPORT 7000 . MIN_ACTIVITY 11000 . MIN_RECEIPTS 450 (j_prove_S665 08:43 09-Dec read 126,560 .
7,537 . 11,604 . 507 in the live copy)."""
import os
import sqlite3
import sys

DB, ST = sys.argv[1], sys.argv[2]
MIN = {k: int(os.environ.get(k, d)) for k, d in (("MIN_RESULTS", 120000), ("MIN_REPORT", 7000), ("MIN_ACTIVITY", 11000),
                                                 ("MIN_RECEIPTS", 450))}
ORPHAN_MAX = int(os.environ.get("ORPHAN_MAX", 20))     # result lines whose bill Labmate no longer holds: counted, a few allowed
c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True, timeout=60)
one = lambda sql: c.execute(sql).fetchone()[0]                                         # noqa: E731
bad = []
err = one("SELECT COUNT(*) FROM copies WHERE status='error'")
rule = (c.execute("SELECT v FROM settings WHERE k='part3_rule'").fetchone() or [None])[0]
n = {"results": one("SELECT COUNT(*) FROM lm_results"), "report": one("SELECT COUNT(*) FROM lm_report"),
     "activity": one("SELECT COUNT(*) FROM lm_activity"), "receipts": one("SELECT COUNT(*) FROM lm_receipt_user")}
unit = one("SELECT COUNT(*) FROM lm_results WHERE unit IS NOT NULL")
orphan = one("SELECT COUNT(*) FROM lm_results r WHERE NOT EXISTS (SELECT 1 FROM bills b WHERE b.source=r.source AND b.refno=r.refno)")
printed = one("SELECT COUNT(*) FROM lm_report WHERE first_print IS NOT NULL")
gone = one("SELECT COUNT(*) FROM lm_activity WHERE gone_at IS NOT NULL")
if err:
    bad.append("copies in error %d" % err)
if rule != "S1204":
    bad.append("part3_rule %s" % rule)
for k, m in (("results", "MIN_RESULTS"), ("report", "MIN_REPORT"), ("activity", "MIN_ACTIVITY"), ("receipts", "MIN_RECEIPTS")):
    if n[k] < MIN[m]:
        bad.append("%s %d < %d" % (k, n[k], MIN[m]))
if n["results"] and not unit and MIN["MIN_RESULTS"]:
    bad.append("no result line carries a unit")
if orphan > ORPHAN_MAX:                                # S665 09:16: the live install found 1 -- a result line of a bill
    bad.append("%d result lines with no bill (more than %d)" % (orphan, ORPHAN_MAX))   # deleted inside Labmate
s = sqlite3.connect("file:%s?mode=ro" % ST, uri=True)
st_act = s.execute("SELECT COUNT(*) FROM lm_activity").fetchone()[0] if s.execute(
    "SELECT COUNT(*) FROM sqlite_master WHERE name='lm_activity'").fetchone()[0] else None
st_res = s.execute("SELECT COUNT(*) FROM sqlite_master WHERE name IN ('lm_results','lm_report','bills')").fetchone()[0]
if st_act != n["activity"]:
    bad.append("the nightly copy holds %s activity rows, lab.db %d" % (st_act, n["activity"]))
if st_res:
    bad.append("the nightly copy carries results or bills")
print("LIVE results %d (with a unit %d; with no bill in Labmate %d) . reports %d (first print %d) . activity %d (gone %d) . receipts %d . nightly "
      "activity %s . copies in error %d . rule %s" % (n["results"], unit, orphan, n["report"], printed, n["activity"], gone,
                                                     n["receipts"], st_act, err, rule))
if bad:
    print("RED " + " . ".join(bad))
    sys.exit(1)
print("GREEN")
