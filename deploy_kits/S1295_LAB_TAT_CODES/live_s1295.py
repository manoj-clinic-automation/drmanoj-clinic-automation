#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1295.py -- S1295_LAB_TAT_CODES, step [5/6]: (1) the data step -- seed_tat_codes() on the LIVE lab.db (only
lab_answer rows, only where a list row has no map yet; Labmate's tables untouched); (2) the journey read on a COPY of the
live lab.db: how many of the last 3 days' tests now carry the SRL mark. Counts only -- no patient.
  python3 live_s1295.py <finance dir> <live lab.db> <scratch dir>   -> 'LIVE ok ...' last, exit 0."""
import datetime as dt
import os
import sqlite3
import sys

FIN, LIVE_DB, SCR = sys.argv[1], sys.argv[2], sys.argv[3]
os.environ["LAB_DB"] = LIVE_DB
sys.path.insert(0, FIN)
import lab_masters_page as P                                               # noqa: E402

n = P.seed_tat_codes(LIVE_DB)
c = P.con_ro(LIVE_DB)
mp = P.tat_code_answers(c)
rows = (P.sources().get("tat") or {}).get("rows") or []
c.close()
met = sum(1 for x in rows if (mp.get(P.norm(x["name"])) or {}).get("codes"))
srl = sum(1 for x in rows if "SRL" in (x.get("by") or "").upper())
srl_met = sum(1 for x in rows if "SRL" in (x.get("by") or "").upper() and (mp.get(P.norm(x["name"])) or {}).get("codes"))
print("   the map: %d rows written now . %d of the list's %d rows met to Labmate (SRL rows met %d of %d)" % (
    n, met, len(rows), srl_met, srl))
COPY = os.path.join(SCR, "lab_copy_s1295.db")
src = sqlite3.connect("file:%s?mode=ro" % LIVE_DB, uri=True, timeout=30)
dst = sqlite3.connect(COPY)
src.backup(dst)
src.close()
dst.close()
os.chmod(COPY, 0o600)
import lab_journey as J                                                    # noqa: E402

cj = J.con(COPY)
t = J.today()
items = out = 0
for i in range(3):
    d = (dt.date.fromisoformat(t) - dt.timedelta(days=i)).isoformat()
    for x in J.items(cj, d):
        items += 1
        out += bool(x["sent_out"])
cj.close()
os.remove(COPY)
print("   the journey, last 3 days: %d items . %d carry the SRL mark" % (items, out))
ok = len(rows) == 0 or met > 0
print("LIVE %s" % ("ok" if ok else "no list row met to Labmate -- tell Claude"))
sys.exit(0 if ok else 1)
