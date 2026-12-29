# S1716_LAB_VOLUMES_HEADINGS — the test-volume page counts parameters only (NK Pathology, session 814, 29-Dec-2026)

Read on his live data straight after S1714 (installed 17:48): Labmate prints each report section's heading as a result line of its own — a bare
group code (G01 Haematology, G02 Biochemical examination, G06, G07, G08, G00 …). S1714 counted them as parameters under "Not in the master"
(about 5,250 lines Apr–Dec). The lipid profile's calculated lines (VLDL, the two ratios) stood there too, and its INTERPRETATION line.

- `/root/finance/lab_volumes.py` 15fe4283 → TO: a bare group code and G02S02T14 (as `lab_card.skip`) are not parameters; a line the master does
  not know, booked under a package it knows, counts under that package. New command `refreeze <why>`.
- The installer freezes every closed month (Apr–Nov) again with a note, then prints each month's counts.
- No other file, no crontab change.

Proof: `walk_s1716.py` 43/43 (S1714's walk + heading lines + a lipid profile), control = S1714's file: red. `walk_s1714.py` 41/41 on the new file.
Rehearsed on a box-shaped root: dry · install · again · undo · red at 4 · red at 5 · wrong FROM.

Undo: `bash deploy_kits/S1716_LAB_VOLUMES_HEADINGS/undo_s1716.sh` (S1714's file back, the months frozen again by it).

check: crawl — the page's doors are signed-in pages; the doctor's login walk reaches them.
