# S1714_LAB_TEST_VOLUMES — the test-volume page (NK Pathology, session 814, 29-Dec-2026)

**D1742 · plan `S813_TEST_VOLUMES_PLAN` · his FINAL 16:23 on mock-up v1 (MsYuzqKSjpS1xwF5UViZ1J).** NK Pathology's own files.

## What it does
- **NEW `/root/finance/lab_volumes.py`** — `/finance/lab/volumes` for him and Dr Bhawna (the Costs page's rule): This month · The year · One test · By source · EM200 check; a month picker (Apr-2026 … now, FY so far); Now / EM200; Excel (`/finance/lab/volumes/xlsx`: This month, The year, By source, EM200 check). A closed month has "Read this month again" (re-frozen with a note).
- **`/root/finance/lab_door.py` 178b28ea → TO** — one MOUNTS line (`S1714`, after `S1517` lab_month).
- **lab.db** — NEW tables `lab_vol_month` (ym, test_id, src, n_lines, n_bills, cost_now, cost_em, frozen_at) and `lab_vol_note`; counts only, no patient field. Written only by the freeze (`lab_masters_page.con_rw`); every read `mode=ro`.
- **crontab +1** `# S1714_LAB_TEST_VOLUMES` — 02:40 IST: any closed month (from 02:00 on the 1st after it) not yet frozen is frozen. The installer runs it once (Apr–Nov 2026) and prints each month's counts.
- Two links: one line on `/finance/lab/tests/costs` (him and Dr Bhawna) and on `/finance/lab/me` (his), by an after-request on the lab's blueprint; no other file changed.

## How a number is made
- A **parameter** = one Labmate result line (`lm_results`) on a lab-PC bill (not cancelled, not the 7000/8000 sugar series). Comment (G99), fee and imaging codes are not parameters.
- The **test** of a line: the master's own keys (`lm:<code>` or the rates row's code5, as `lab_costs.reagents`); a group/subgroup key (lm:G03, lm:G01S05) takes the codes under it. A line booked under a G00 package that is run as one (not in `TL.PANELS` — the CBC) counts under that package; KFT/LFT/lipid lines under their own tests. Unknown codes: "Not in the master", by Labmate's name.
- **Tests done** = bills carrying the test; **reagents** = tests done × the reagent cost of one test (m_cost, now / EM200).
- **Source**: DTH = `lab_journey_web._co_tag`; centre = `lab_month.centre_of`; else walk-in; sugar slips = `_sugar_n` on both PCs, as random blood sugar.

## Proof (in the VM, on the 29-Dec bundle's bytes with S1710's lab_door 178b28ea)
- `walk_s1714.py <to> <live>` — WALK 41/41; CONTROL red (the live lab_door, no mount). Mutants: comments counted, no package rule, the live month frozen, the sugar series as lines, no DTH source, frozen costs lost — each red.
- `jswalk_s1714.js` — the page's script in jsdom on the walk's state: JSWALK 14/14 (the PC only: the box has no node).
- Rehearsed on a box-shaped root: dry · install · again · undo · red at 4 · red at 5 · wrong FROM.

## Off / undo
- `touch /root/labdata/_off/VOLUMES_OFF` — the nightly and the two links stop; the page stays.
- `bash deploy_kits/S1714_LAB_TEST_VOLUMES/undo_s1714.sh` — lab_door back, lab_volumes off, the cron line out, the two tables dropped, restart.

check: crawl — the page and its doors are signed-in pages; the doctor's login walk reaches them.
