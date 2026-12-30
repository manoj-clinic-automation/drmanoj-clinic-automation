# S1755_EOD_ON_HIS_HOME — the evening sheet on the page Darpan's phone really opens (Sanjeevni S830, 30-Dec-2026)

His word 20:46: the evening check built yesterday is not showing on Darpan's mobile. The sheet itself is live (`https://followup.dr-manoj.in/finance/darpan/eod`); its door was put on Darpan's portal **tiles** (S1730/S1731) and as a tab on Kal ka hisaab (S1728). Since S1476 (18-Dec) `/portal` sends Darpan to his **own home** (`/finance/mine`), and the walk of S1730 looked only at `/portal?tiles=1`. So he never saw it.

**File.** THE PARENT'S `/root/finance/darpan_home.py` ce9daaaf -> TO, one line in its Sanjeevni box, between Kal ka cash and Order: **Aaj ka hisaab** (the page is written in Roman letters) — before 18:00 "shaam ko"; from 18:00 "Marg se sale report save karein · baaki"; the report in: "report aa gayi · baaki"; saved: "✓ save HH:MM". It opens the sheet. New reader `eod()` (darpan_eod's own functions, read only). An open page reloads itself once (its version changed).

**Proof.** `walk_s1755.py` 9/9 on a copy of finance.db, control (the live file) 1/9; the page drawn in Chrome at phone width in four states.

**Install.** `publish S1755`. Undo: `bash /root/deploy/repo/deploy_kits/S1755_EOD_ON_HIS_HOME/undo_s1755.sh`.

check: none — the login walk already opens his home; the page's parts report their own failures.
