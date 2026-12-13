#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1301.py -- S1301_LAB_MKA_FROM_LABMATE, step [5/6]: (1) the data step, his word 01:49 14-Dec ("a1+ is 3200 now"):
the set A1 plus at Rs 3,200 with its tests as they stand -- written ONLY while its newest answer is still the camp-sheet
seed (S1297), so nothing he set is ever overwritten; (2) the MKA sets and the Estimate built on a COPY of the live lab.db --
counts and set names only, no patient.
  python3 live_s1301.py <finance dir> <live lab.db> <scratch dir>   -> 'LIVE ok' last, exit 0."""
import json
import os
import sqlite3
import sys

FIN, LIVE_DB, SCR = sys.argv[1], sys.argv[2], sys.argv[3]
os.environ["LAB_DB"] = LIVE_DB
sys.path.insert(0, FIN)
import lab_masters_page as P                                               # noqa: E402

c = P.con_rw(LIVE_DB)
try:
    a = P.answers(c).get(("m_mka", "A1 plus", "all"))
    wrote = 0
    if a and str(a.get("who") or "").startswith(P.SEED_WHO):
        v = json.loads(a["value"])
        c.execute("INSERT INTO lab_answer (kind, key, field, value, old, who, at, via, status, note) VALUES"
                  " ('m_mka','A1 plus','all',?,?,?,?,'S1301',NULL,?)",
                  (json.dumps({"tests": v.get("tests") or [], "rate": 3200}, ensure_ascii=False), a["value"],
                   "S1301 (his word 01:49 14-Dec)", P.stamp(), "his word in chat: a1+ is 3200 now"))
        c.commit()
        wrote = 1
finally:
    c.close()
COPY = os.path.join(SCR, "lab_copy_s1301.db")
src = sqlite3.connect("file:%s?mode=ro" % LIVE_DB, uri=True, timeout=30)
dst = sqlite3.connect(COPY)
src.backup(dst)
src.close()
dst.close()
os.environ["LAB_DB"] = COPY
import lab_journey as J                                                    # noqa: E402
import lab_journey_web as W                                                # noqa: E402

c = P.con_ro(COPY)
try:
    m5 = P.model5(c)
    h = P.draw5(m5, "packages")
finally:
    c.close()
c = J.con(COPY)
try:
    items, _often = W.est_model(c)
finally:
    c.close()
a1 = next((d for d in m5["mka"] if d["key"] == "A1 plus"), None)
print("   A1 plus: %s written now . rate %s . verified %s . beside Labmate %s" % (
    wrote, ((a1 or {}).get("v") or {}).get("rate"), bool(a1 and a1["verified"]), ((a1 or {}).get("lm") or {}).get("code")))
print("   the MKA sets: %d (%d to verify) . from Labmate: %s" % (
    len(m5["mka"]), m5["pk_tiles"]["mka_left"], ", ".join(d["key"] for d in m5["mka"] if d.get("from_lm")) or "none"))
print("   the Estimate's MKA row: %d sets . the engineer's list: %d MKA lines" % (
    sum(1 for x in items if x["k"] == "mka"), sum(1 for x in m5["eng"] if "(MKA set " in x)))
os.remove(COPY)
if not m5["mka"] or "+ Add a set" not in h:
    print("LIVE red: the MKA sets did not draw")
    sys.exit(1)
print("LIVE ok")
