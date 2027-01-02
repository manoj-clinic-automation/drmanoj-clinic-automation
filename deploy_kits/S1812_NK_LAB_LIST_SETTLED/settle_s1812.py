#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""settle_s1812.py <finance folder> <cut stamp> [most] -- run once by the installer. Dr Manoj, 2-Jan-2027 12:36: "Close the 18 lines but keep listing blank slip numbers from now on."
Of the lines first listed up to the cut: booking slip numbers Labmate has blank, IPD numbers already put right from the hospital's slip, and a DTH receipt number typed short where Labmate has the full one (our entry is
corrected, the old number stays in its events). Labmate is never written. Needs FIN_DB and LAB_DB. Prints counts alone."""
import re
import sys

sys.path.insert(0, sys.argv[1])
import lab_correct as X                                                    # noqa: E402
import lab_journey as J                                                    # noqa: E402

cut, most = sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 18
c = J.con()
X.ensure(c)
c.commit()
L = c.execute("SELECT key, bkey, kind, ours, lab FROM lab_fix WHERE gone_at IS NULL AND first_at<=? ORDER BY key", (cut,)).fetchall()
num = lambda s: re.sub(r"\D", "", s or "")                                 # noqa: E731
slip = [x for x in L if x[2] == "slip" and x[4] == "Not entered"]
hipd = [x for x in L if x[2] == "hipd"]
rc = [x for x in L if x[2] == "receipt" and len(num(x[3])) < 3 <= len(num(x[4]))]
if len(slip) + len(hipd) + len(rc) > most:
    sys.exit("settle_s1812: %d lines, more than the %d he was told of - nothing closed" % (len(slip) + len(hipd) + len(rc), most))
for k, bk, _k, ours, lab in rc:
    i = c.execute("SELECT s.id FROM lab_sample s JOIN lab_match m ON m.sample_id=s.id WHERE m.bkey=? AND s.cancelled_at IS NULL", (bk,)).fetchone()
    J.correct_sample(c, i[0], "system", receipt=num(lab), owner=True)
for xs, why in ((slip, "slip blank in Labmate, ours kept"), (hipd, "IPD as on the hospital's slip, ours kept")):
    for k, bk, _k, ours, lab in xs:
        c.execute("INSERT OR REPLACE INTO lab_fix_settled (key, ours, lab, who, at, why) VALUES (?,?,?,'manoj',?,?)", (k, ours, lab, J.stamp(), why))
c.commit()
X.keep(c)
print("settled: slips %d, IPD numbers %d, receipt %d; still open %d" % (len(slip), len(hipd), len(rc), c.execute("SELECT COUNT(*) FROM lab_fix WHERE gone_at IS NULL").fetchone()[0]))
