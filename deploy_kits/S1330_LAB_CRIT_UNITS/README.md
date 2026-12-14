# S1330_LAB_CRIT_UNITS — no false "Critical · call now" on Dr Bhawna's tile (NK Pathology, session 702, 14-Dec-2026)

**Why.** Read live at 13:3x after S1329: her tile showed three critical lines that are not critical — two TLCs
(11,530 and 16,110 "/cu mm": the per-cumm rule did not read "cu mm" with a space, so the value was judged as
x10^3) and a Serum Ionic Calcium of 4.35 mg/dL judged by total calcium's limit of 6.5.

**What changes.** `/root/finance/lab_bhawna.py` 66c4b2ba → TO only: the platelet and TLC unit rules read
"cu mm" / "cmm"; ionised calcium has its own panic limits (below 3.2 or above 6.2 mg/dL; 0.8–1.55 mmol/L) before
the total-calcium rule. The finance setting `lab.critical.rules` (Dr Bhawna's own limits) still replaces them all.

**Proof.** `walk_s1330.py` 8/8 twice (S1329's seven + W8: ten real-shaped readings, each judged as it should be);
the old file red on W8. walk_s1329 and the S1311 · S1304 · S1291 · S1293 · S1295 · S1297 · S1301 · S1302 · S1303
walks green on the new file. Rehearsal dry / red4 / red5 / install / again / undo / reinstall / drift.
