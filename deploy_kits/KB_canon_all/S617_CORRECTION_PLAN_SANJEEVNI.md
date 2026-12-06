# S617 · THE CORRECTION PLAN — the Sanjeevni part (in step with the Scan App's 616)

*Session 617 (Fable 5.1), 05-Dec-2026 23:4x IST. For his OK; every build by Opus, in a fresh session, one kit at a time, on plan v2 (S607) and its step-4 text (S611). Nothing built here.*

## In one look

| order | what | fixes | kind | files (all Sanjeevni's unless said) |
|---|---|---|---|---|
| 0 | **Monday's order** — if Darpan did not order by phone on Fri/Sat, Monday's Marg sheet first thing; and while the hold lasts, K-C's due list shown on Darpan's tab as a reminder (read only) and a 17:00 "no order made today" line on an order day | H1 | small kit, no new reader | `order_today`, `order_notice` |
| 1 | **The learner off its timer** — `item_check.learn` + the bill check ride the 23:59 rematch and the purchase push; the trial setting retired | H3 | one block, one cron | `purchase_app` (rematch entry), setting |
| 2 | **The map widened + one reader** (S617_PLAN_REVIEW Part B v2): `s454_item_name` gains item_key / certainty / source; `item_name.of_bill_line()`; backfill since 10-Oct; nightly BILL_NAME_UNSURE / MAP_CONFLICT | F-1981, F-1982, H7 | step 2 part C | `item_name.py`, `item_check.py`, `data_doctor.py` |
| 3 | **The readers move to it** — the book's `near()` retired; `order_track` name score retired (S1082 folds in); `provisional_s781.pair_lines` and the flag's no-sale lookup through the reader; B6/B7 (junk out, paid+free one line) | F-1981, F-1982 | step 2 part C, before K4b | `order_book`, `order_track`, `provisional_s781`, `purchase_app` (one line) |
| 4 | **"Second scan" only on an EXACT match with the same total**; same number + different total = re-issue → the new paper takes the bill, the old becomes its second scan (A-D220), the staff question never asked for a PROBABLE match; the 5 old set-asides (44, 78, 122, 150, 167) re-read once against their papers and corrected through the pair door if wrong | F-1987, F-1988, H4 | **inside K4c's rewrite of the pass, not an add-on** (rule 0.2); the 5 old rows a data step now | `purchase_app` pass, `scan_ask` |
| 5 | **December row 4's paths** (F-1989): a negative Marg purchase entry is a return, never a bill (row 6 only); a return slip pairs its Marg return by item + batch, free units aside; a bill-number typo reads "Amir: N → M", not "reception scans"; an estimate/not-a-bill leaves every purchase list on the Scan App's lane move (no rescan asked) | F-1989 | K4b-1 / K4c wording and paths | `purchase_check_page`, `purchase_return`, `scan_ask` |
| 6 | **Step 4 as planned** — K4a done (shadow); his look at the board; K4b-1, K4b-2, K4c (the eleven windows → three, H5; the six writers stop, H9; the event words, H10), K4d the restart | H5, H6, H9, H10 | plan v2 step 4 | per S611_STEP4_PLAN_v2 |
| 7 | **Watch lines** — a freshness leg each for the order book, data_doctor, K-C, order_flow_due, the stock record build, the rematch; the day page and the health mail carry the stale legs (the parent's; PLANNED lines first) | H2 | JSON rows + two one-line changes | `freshness_legs.json`, `_kbtools/day_open.py`, `/root/wa/clinic_health_report.py` — **the parent's** |

**Owner per shared rule** (board `coord_S617_owners`): the pharmacy pass's second-scan rule and staff question — Sanjeevni (item 4); the scan app's own duplicate layers, the desk's pharmacy-summary / estimate / unread-paper paths, `assets.db` in the nightly — the Scan App (616); the bill-name map and the book's flags — Sanjeevni (items 2–3).

**What waits on him:** his word on items 0–3 (one "go"), and whether Friday's order happened by phone.

*S617_CORRECTION_PLAN_SANJEEVNI · Fable 5.1 · 05-Dec-2026.*
