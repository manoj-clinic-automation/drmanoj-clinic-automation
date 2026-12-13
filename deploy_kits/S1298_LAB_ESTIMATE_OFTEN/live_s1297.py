#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1297.py -- S1297_LAB_ESTIMATE, step [5/6]: (1) the data step -- seed_mka() on the LIVE lab.db (the five MKA
sets as lab_answer rows, only for a set with no answer yet; Labmate's tables untouched); (2) the Estimate screen's data
built on a COPY of the live lab.db: counts only -- no patient.
  python3 live_s1297.py <finance dir> <live lab.db> <scratch dir>   -> 'LIVE ok ...' last, exit 0."""
import os
import sqlite3
import sys

FIN, LIVE_DB, SCR = sys.argv[1], sys.argv[2], sys.argv[3]
os.environ["LAB_DB"] = LIVE_DB
sys.path.insert(0, FIN)
import lab_masters_page as P                                               # noqa: E402

n = P.seed_mka(LIVE_DB)
COPY = os.path.join(SCR, "lab_copy_s1297.db")
src = sqlite3.connect("file:%s?mode=ro" % LIVE_DB, uri=True, timeout=30)
dst = sqlite3.connect(COPY)
src.backup(dst)
src.close()
dst.close()
os.environ["LAB_DB"] = COPY
import lab_journey as J                                                    # noqa: E402
import lab_journey_web as W                                                # noqa: E402

c = J.con(COPY)
try:
    items, often = W.est_model(c)
    est = P.estimate_rates(c)
finally:
    c.close()
k = {}
for x in items:
    k[x["k"]] = k.get(x["k"], 0) + 1
grp = {}
for x in items:
    if x["k"] == "package":
        grp[x["g"]] = grp.get(x["g"], 0) + 1
one = sum(1 for e in est if str(e.get("how", "")).startswith("only "))
mka = ", ".join("%s %s" % (x["n"], int(x["r"])) for x in items if x["k"] == "mka")
print("   the MKA sets: %d written now . priced: %s" % (n, mka or "none"))
print("   the estimate: %d tests . %d profiles . %d MKA sets . %d packages (%s) . %d one-source rows labelled . %d often-"
      "together sets . %d need fasting" % (k.get("test", 0), k.get("profile", 0), k.get("mka", 0), k.get("package", 0),
                                          ", ".join("%s %d" % g for g in sorted(grp.items())), one, len(often),
                                          sum(1 for x in items if x["f"])))
os.remove(COPY)
if not items:
    print("LIVE red: the estimate has no item")
    sys.exit(1)
print("LIVE ok")
