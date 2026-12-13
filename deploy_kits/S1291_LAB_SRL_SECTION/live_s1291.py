#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1291.py -- S1291 (on install 1 of the NK lab journey), step [5/6]: the journey read on a COPY of the live lab.db (the
live file is only read, by sqlite's backup). Counts only -- no name, no number of a patient.
  python3 live_s1291.py <finance dir> <live lab.db> <scratch dir>   -> 'LIVE ok ...' last, exit 0."""
import os
import sqlite3
import sys

FIN, LIVE_DB, SCR = sys.argv[1], sys.argv[2], sys.argv[3]
COPY = os.path.join(SCR, "lab_copy_s1291.db")
src = sqlite3.connect("file:%s?mode=ro" % LIVE_DB, uri=True, timeout=30)
dst = sqlite3.connect(COPY)
src.backup(dst)
src.close()
dst.close()
os.chmod(COPY, 0o600)
os.environ["LAB_DB"] = COPY
os.environ["FIN_DB"] = os.path.join(FIN, "finance.db")
sys.path.insert(0, FIN)
import datetime as dt                                                     # noqa: E402

import lab_journey as J                                                   # noqa: E402

c = J.con(COPY)
t = J.today()
tot = {"days": 0, "bills": 0, "items": 0, "entry_t": 0, "print_t": 0, "printed": 0, "tests": 0, "srl": 0, "long": 0, "bulk": 0}
hours = {}
for i in range(0, 3):
    d = (dt.date.fromisoformat(t) - dt.timedelta(days=i)).isoformat()
    its = J.items(c, d)
    tiles, rows, seq = J.day_check(c, d)
    tot["days"] += 1
    tot["bills"] += tiles["patients"]
    tot["bulk"] += sum(tiles["bulk"].values())
    tot["items"] += len(its)
    for x in its:
        tot["entry_t"] += x["entry_at"] is not None
        tot["printed"] += bool(x["printed"])
        tot["print_t"] += x["first_print"] is not None
        tot["tests"] += bool(x["tests"])
        tot["srl"] += bool(x["sent_out"])
        tot["long"] += (x["hours"] or 0) >= 24 and not x["sent_out"]
        hours[x["hours"]] = hours.get(x["hours"], 0) + 1
print("   last 3 days (lab PC, daily series): bills %(bills)d . items %(items)d . Labmate entry time read %(entry_t)d . "
      "printed %(printed)d (print time read %(print_t)d) . tests found %(tests)d . SRL by the masters %(srl)d . 24 h+ kept in the lab %(long)d . the bulk %(bulk)d"
      % tot)
print("   report hours in use: %s" % " . ".join("%gh x%d" % (h, n) for h, n in sorted(hours.items())))
print("   the journey's own tables: %s" % " ".join("%s:%d" % (x, int(J.has(c, x))) for x in J.OWN_TABLES))
c.close()
os.remove(COPY)
ok = tot["bills"] == 0 or tot["entry_t"] > 0
print("LIVE %s" % ("ok" if ok else "the Labmate entry time was read for no bill -- tell Claude"))
sys.exit(0 if ok else 1)
