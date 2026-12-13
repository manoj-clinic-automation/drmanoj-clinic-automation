#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1293.py -- S1293_LAB_RATES_FINALISE, step [5/6]: the reworked masters page's model read on a COPY of the live
lab.db (the live file only read, by sqlite's backup) with the live masters_sources.json. Counts only -- no patient.
  python3 live_s1293.py <finance dir> <live lab.db> <scratch dir>   -> 'LIVE ok ...' last, exit 0."""
import os
import sqlite3
import sys

FIN, LIVE_DB, SCR = sys.argv[1], sys.argv[2], sys.argv[3]
COPY = os.path.join(SCR, "lab_copy_s1293.db")
src = sqlite3.connect("file:%s?mode=ro" % LIVE_DB, uri=True, timeout=30)
dst = sqlite3.connect(COPY)
src.backup(dst)
src.close()
dst.close()
os.chmod(COPY, 0o600)
os.environ["LAB_DB"] = COPY
sys.path.insert(0, FIN)
import lab_masters_page as P                                               # noqa: E402

c = P.con_ro(COPY)
m = P.model5(c)
c.close()
os.remove(COPY)
t = m["tiles"]
print("   tests in use %d . profiles in use %d . unused folded %d . rows that differ %d . decided %d . left %d (bills read: %s)"
      % (t["in_use"], t["profiles"], t["unused"], t["differ"], t["decided"], t["left"], "yes" if t["act_known"] else "NO"))
print("   bulk 1 (card = Labmate) %d rows . bulk 2 (card on every row left) %d rows" % (len(m["b1"]), len(m["b2"])))
print("   duplicate families found: %s" % (" . ".join("%s x%d" % (d["key"], len(d["members"])) for d in m["dups"]) or "none"))
print("   MKA sets: %s . the Estimate table today %d rates . the engineer's list %d lines . the vendor's list %d lines" % (
    " . ".join("%s%s" % (d["key"], " (Labmate profile)" if d["lm"] else "") for d in m["mka"]), len(m["est"]), len(m["eng"]),
    len(m["vendor"])))
ok = t["in_use"] > 0
print("LIVE %s" % ("ok" if ok else "no test in use was found -- tell Claude"))
sys.exit(0 if ok else 1)
