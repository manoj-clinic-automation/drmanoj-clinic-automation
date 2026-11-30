#!/usr/bin/env python3
"""reset_s1009.py <finance.db> -- run by undo_s1009.sh and the installer's put-back, AFTER S1007's file is running again.
S1007's file completes step 1 on any version; a month that S1009 listed BEFORE Marg's month-end report must wait for that report again:
its versions made without an export are removed and reception / Darpan's done stamps cleared (marks kept). FINAL months are never touched."""
import sqlite3, sys
db = sys.argv[1]
c = sqlite3.connect("file:%s?mode=rw" % db, uri=True, timeout=30)      # never creates a file
cols = {r[1] for r in c.execute("PRAGMA table_info(bws_month)")}
n = 0
if "proved_md5" in cols:
    ms = [r[0] for r in c.execute("SELECT month FROM bws_month WHERE proved_md5 IS NULL AND month NOT IN "
                                  "(SELECT month FROM purchase_month WHERE status='final')")]
    for m in ms:
        c.execute("DELETE FROM bws_version WHERE month=? AND export_md5 IS NULL", (m,))
        c.execute("UPDATE bws_month SET ready_at=NULL, step1_done_at=NULL, rec_done_by=NULL, rec_done_at=NULL, darpan_ok_by=NULL, darpan_ok_at=NULL, "
                  "rec_ver=NULL, back_note=NULL, back_by=NULL, back_at=NULL, recheck_json=NULL WHERE month=?", (m,))
        n += 1
    c.commit()
print("unproved months reset: %d" % n)
