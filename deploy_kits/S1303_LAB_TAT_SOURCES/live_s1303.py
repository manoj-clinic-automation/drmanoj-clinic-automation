#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1303.py -- S1303_LAB_TAT_SOURCES, step [5/6]: on a COPY of the live lab.db and the live masters_sources.json --
the SRL tests before (the unfixed reader) and after; the Estimate's items marked SRL. Counts only, nothing written.
  python3 live_s1303.py <finance dir> <live lab.db> <scratch dir>   -> 'LIVE ok' last, exit 0."""
import os
import sqlite3
import sys

FIN, LIVE_DB, SCR = sys.argv[1], sys.argv[2], sys.argv[3]
COPY = os.path.join(SCR, "lab_copy_s1303.db")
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
    _a0, before = J._tat_rules_s1281_unfixed(c)
    agreed, after = J.tat_rules(c)
    items, _o = W.est_model(c)
finally:
    c.close()
os.remove(COPY)
print("   the outsource list's SRL rows read now: %d . SRL names before %d, after %d . agreed times %d . Estimate items "
      "marked SRL %d" % (len(J.srl_from_sources()), len(before), len(after), len(agreed), sum(1 for x in items if x.get("s"))))
if not J.srl_from_sources():
    print("LIVE red: no SRL row read from the outsource list")
    sys.exit(1)
print("LIVE ok")
