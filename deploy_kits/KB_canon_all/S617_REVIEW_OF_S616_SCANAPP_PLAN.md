# S617 · REVIEW OF THE SCAN APP'S CORRECTION PLAN (S616 v1.1, e057f4e5) — the Sanjeevni reading

*Sanjeevni chat, session 617 (Fable 5.1), 06-Dec-2026 00:4x IST. Read against our own code in the 05-Dec bundle and the 05-Dec database copy (VM, counts only). Nothing built.*

## The short of it (for him)

The Scan App's plan is right in shape and agrees with ours on every shared line: who owns the "second scan" rule (ours), the paper's kind and the summary lane (theirs), the nightly copy (theirs with the parent). **It can be built as written, K1 first**, with six small corrections below — four are walks it must run on our readers before each install (it already promises them; here they are named exactly), two are rule edges. Nothing in it needs a change on our side before K1; our plan's item 4 (the EXACT-only "second scan") and item 5 (row 4's paths) run after their K1/K2, as planned.

## What we confirm from our side

1. **Fact b is right.** The YUVIKA 803 and SAISUN set-asides were made by our `purchase_app` pass ("a scan whose best bill already has a scan → dup_cand", S439) and confirmed by our `scan_ask` question — not by the scan app. Item 5 is ours (S617 hunt H4; our correction plan item 4). Their K1 must leave `purchase_scan_state` alone — it does ("nothing of theirs edited"); we re-read the five older rows (44, 78, 122, 150, 167) ourselves.
2. **Their 'Estimate' kind (K2a) falls out of our readers by itself.** Every Sanjeevni reader of scans selects `bills WHERE kind='Pharmacy'` (`purchase_app` 1364 / 5099 / 7671, `scan_register` 500 / 527, the provisional list through them). So an estimate written as kind 'Estimate' leaves Amir's list, the provisional "purchased, Marg entry pending" lines, the order book's scan lines and our pass with no edit on our side. The walk that proves it: the counts of `scans_for_amir`, `provisional`, and `order_book.ev_scans` on a copy with B-0402 at kind 'Estimate' — each one row fewer, nothing else moved.
3. **K2c's summary move lands where we read it.** `scan_register` row 7 reads kind 'Summary' on the pharmacy lane (S1092/S1093). The walk: B-0403 moved on a copy → row 7 shows DRUG DEAL November, 1 bill, Rs 1,557 agrees; and our pass must **not** see it (it reads kind='Pharmacy' only — it will not).
4. **F-1974 corrected: agreed.** `assets.db` is in the Drive nightly; the PC copy is what is missing (our K4 line in the hunt is withdrawn to "the PC copy").

## The six corrections

| # | where | the point | why |
|---|---|---|---|
| 1 | Rule 1 / rule 2, the 2 % edge | A same printed number with **any** different read total is a re-issue (both kept, the newer carries the bill) — not only when the totals are more than 2 % apart. | A dealer's correction of Rs 10 on a Rs 1,400 bill is inside 2 %; rule 1 would call it one paper and set the corrected one aside — the Yuvika shape again, smaller. A-D220 says "different total", not "> 2 %". |
| 2 | K1's one-time pass | Name the tables it touches: `bills.status / dup_of / dup_flag` and the S441 question rows — **never `purchase_scan_state`** (ours). Its `--check` print to be read by this chat before the real run (one board line with the count of restored papers and their ids). | Our pass re-links a restored paper at its next 23:59 run; we must know which ids so the next day's `purchase_scan_link` change is expected, not hunted. |
| 3 | K2a's heal | The heal that re-kinds live rows to 'Estimate' from the reading: list the ids first (the plan says "counted on the copy first" — we ask for the ids on the board too). | Any id among the 11 December scans changes our Purchase check row 4 and Amir's card that morning. |
| 4 | Fact g, the "1.00" / "33BRC-06" lines | They reach our order book through `provisional_s781` → `bill_items`, falling back to **`claude_reading.data`** (the reading JSON) for the Deepam A0001575 paper (29-Sep). S616 looked in `bill_items` only. Please read `claude_reading` for that paper; if the lines are there they are the scan app's reading (K3's reader guard then covers them too). Either way our B6 keeps them out of the book. | Owner of the junk line decides which guard stops it at the source. |
| 5 | K2e, the lane question | "A bill of a dual supplier" — our `porders.open_questions` reads the S441 question rows to show reception its one question; when K2e changes what is asked, the row shape must stay the same (it is theirs; we read it). Walk: `porders.open_questions` on the copy, count equal where no row changed. | A changed row shape is a silent break on reception's card (the S1060 family: a walk that does not open the real reader). |
| 6 | K4, the slot file | The Drive slot file made through the connector is fine; the PC side (manojz step A, `day_open.py`'s "database copy" line) is the parent's PLANNED line — and we add: the copy is **read in the device VM only**, never staged to the cloud workspace (it carries patients' papers; D656), the same rule as `finance_nightly.db.gz`. | Already their note; written here so our own sessions follow it. |

## Order between the two plans (nothing overlaps)

Scan App K1 (one duplicate rule) → our item 1 (the learner off its timer) and item 2–3 (the map, one reader) can run in parallel, different files → Scan App K2 (kind in every lane; after his "final" on the mock-up) → our item 5 (row 4's paths, drops the 'not_bill rescan' ask) → our item 4 (EXACT-only second scan, inside K4c) → Scan App K3, K4 any time. Our item 0 (Monday's order) stands apart and first.

*S617_REVIEW_OF_S616_SCANAPP_PLAN · Sanjeevni · Fable 5.1 · 06-Dec-2026 00:4x IST.*
