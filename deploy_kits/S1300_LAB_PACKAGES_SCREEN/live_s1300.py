#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1300.py -- S1300_LAB_PACKAGES_SCREEN, step [5/6]: the Packages tab's data and the Estimate built on a COPY of the
live lab.db -- counts only, no patient, nothing written.
  python3 live_s1300.py <finance dir> <live lab.db> <scratch dir>   -> 'LIVE ok' last, exit 0."""
import os
import sqlite3
import sys

FIN, LIVE_DB, SCR = sys.argv[1], sys.argv[2], sys.argv[3]
COPY = os.path.join(SCR, "lab_copy_s1300.db")
src = sqlite3.connect("file:%s?mode=ro" % LIVE_DB, uri=True, timeout=30)
dst = sqlite3.connect(COPY)
src.backup(dst)
src.close()
dst.close()
os.environ["LAB_DB"] = COPY
sys.path.insert(0, FIN)
import lab_masters_page as P                                               # noqa: E402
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
t = m5["pk_tiles"]
grp = {}
for x in items:
    if x["k"] == "package":
        grp[x["g"]] = grp.get(x["g"], 0) + 1
print("   the packages: %d (%d verified, %d to verify; %d with two taps -- the master and the website differ)" % (
    t["pk"], t["pk_ok"], t["pk_left"], sum(1 for d in m5["m"]["pkgs"] if d.get("two"))))
print("   the MKA sets: %d (%d to verify) . Labmate's MKA profiles: %d (%d beside a set)" % (
    t["mka"], t["mka_left"], t["lm_mka"], sum(1 for x in m5["lm_mka"] if x["set"])))
print("   the Estimate: %d MKA sets . %d packages (%s)" % (sum(1 for x in items if x["k"] == "mka"),
                                                          sum(1 for x in items if x["k"] == "package"),
                                                          ", ".join("%s %d" % g for g in sorted(grp.items()))))
os.remove(COPY)
if not t["pk"] or "Packages to verify" not in h or "+ Add a package" not in h:
    print("LIVE red: the Packages tab did not draw")
    sys.exit(1)
print("LIVE ok")
