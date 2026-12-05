# S613 — THE BILL-NAME MAP · findings, the plan (draft for review), and the review + whole-system hunt set up for Fable

*Sanjeevni chat, S613 (Opus 5.5), 04-Dec 21:03 → 05-Dec 06:4x IST. Counts only, read on the 05-Dec 03:27 database copy in the device VM (D656). Nothing built. His words: 06:22 "does this point to a product mapping gap … at the root … for a stable long-term solution?"; 06:31 "update these findings and your plan, and set up its review, along with a thorough analysis of the Sanjeevni system to find other issues that are still not detected, after 10.30 pm IST tonight, by Fable; don't build anything now".*

---

## PART A — WHAT WAS FOUND

### A1 · Step 3 of plan v2 is CLOSED
`doctor_run` 4 (05-Dec 00:20, v1.3, stock captured to 03-Dec): GHOST_ROW 0 · LEDGER_GHOST 0 · PAGE_FIGURE 0 · GONE_HOLDS 0. The only amber is UNSURE_RENAME 1 = METHYL PREDNOSIS 8 (his 03-Dec rename back to PREDNOSIS 8; partners none). The 05-Dec bundle holds every S1089 / S1090 / S1093 pin: `stock_record.py` e68d8963 · `item_ledger.py` 0b33b254 · `data_doctor.py` 9d8b4383 · `order_book.py` f6b68487 · `scan_register.py` 4b3647f8 · crontab `# S1090_ORDER_BOOK` ×2 → CONFIRMED.

### A2 · The order book's first full day (run 73, 05-Dec 00:12)
323 lines (unchanged from 04-Dec: see A8) · came 239 · dropped 71 · out of stock 9 · on the way 3 · still to come 1 · **no reason 0** · flags 19 · scans read 23, unread 3. The nightly check: ORDER_AGREE 11 (was 13) · FALSE_CARRY 8 (was 6).

### A3 · F-1978 answered — the book's one fault, two lines
- **VOLITRA APS SPRAY, order 137 (Janta, 30-Nov, 10):** Janta's bill JP29143 (scan B-0373, 01-Dec) prints **"VOLITRA APS SPRAY 1'S"**, qty 10. The book's `near()` puts every token with a digit, and every size word, in a "sizes" list that must be exactly equal: "1" and "S" (the S is in `SIZES`) against nothing → no pair. `med_names.loose` < 0.9; the estate's `order_track.match_lines` left it unpaired too. So: the paper is recorded **came_unordered** + flagged "came without an order", and line 341 is **dropped 04-12 "not supplied"** — though the goods came.
- **JAKMAC 5, order 136 (Gunina, 30-Nov, 30):** Gunina's two 02-Dec bills (GPPL-26-103225: 22 + 2 free; GPPL-26-103193: 28 + 2 free) print **"JAKMAC 5MG TAB"**; "5MG" ≠ "5" in the sizes list → no pair → line 340 dropped 04-12 "not supplied", four flags.
- Of the 71 dropped lines, 16 have a later same-dealer paper with the same first word; 14 of them are right (ordered again / part came); **2 are this fault (o136, o137).**

### A4 · The 19 flags, one by one
- **Real "came without an order" — 5:** ZYLORIC 100 (L.K., RT-117188, 01-Dec) · XQ-10 TAB (A.A., 0000549, 01-Dec) · (Unison) Tylor Brace XL (Yuvika, YS/0877, 02-Dec) · DEFVAX-6 (Shivaaz, SF 004540, 02-Dec; last ordered 23-Nov, came then) · 3ML SYRINGES ROMO JET (Agarwal Surgical, G-6971, 04-Dec).
- **False — 14:** VOLITRA ×1 and JAKMAC ×4 (A3; JAKMAC counted four times because each bill's paid and free quantities are two read lines, each flagged) · **9 lines dated 29-Sep** from old papers misread: L.K. OSMEGA 500; Deepam A0001575 read as "33BRC-06" and four lines named "1.00" (numbers and codes read as medicine names); A.A. RYCOBAL D3 on a bill numbered "1"; Bass GST/2023-24/412 "Copper Wire 1.5mm" and "PVC Insulation" (an electrical bill filed under a pharmacy dealer).
- **The flag's second clause "no sale in 28 days" is wrong on all 19:** it looks up sales under the bill's printed spelling, which never appears in Marg's sales, so every paper line reads "no sale". JAKMAC, VOLITRA, DEFVAX, ZYLORIC sell every week.

### A5 · The disagreements, judged
- **ORDER_AGREE 11:** the book is right on 9 — PANSPED L o141 ×2 and ROSIKA FORTE o134 (past their window, the plan's rule 3); CALFLIP CQ o154 and OLMETIME H 20 o149 ("not needed now", D1214); DFO 4X GEL o152 (ordered 03-12, nothing has come; the flow's "awaiting" is the old tracker's); KNEE SUPPORT XL HINGED o144 (came on B-0382); MAGMAG o109 (out of stock, his stop); DYNAPAR QPS PLUS o150 (14 of 20 came, 6 due by 07-12). **Wrong on 1: VOLITRA (A3).** The 11th, DYNAPAR line 361, is the **stock record** holding B-0399 against the superseded line, not the book.
- **FALSE_CARRY 8:** every one a carry the book reads finished — the old carry fault (F-1949). JAKMAC's carry 66 is wrong twice (it came; A3).

### A6 · The root — names are mapped for dealers and for Marg, never for a dealer's bill
| what | mapped? | where |
|---|---|---|
| a dealer's printed name → the dealer | yes | `purchase_scan_alias` (12 learned rows) |
| a Marg dealer name → the phone book | yes | `purchase_vendor_alias` (S263, S1094) |
| a Marg item name → the one item | yes | the evidence spine, `item_name.current_name()` (plan v2 step 2) |
| **a dealer's printed medicine name → the one item** | **no** | each reader guesses by its own rules |

The readers that guess today (first count — Fable completes it): `order_track.match_lines` (+ S1082's strength rule for DOLONEX), `order_book.near()` + `med_names.loose`, `purchase_app` (the Sarvam check's `items_wrong`), the flag's no-sale lookup. **DOLONEX (02-Dec, S1082), VOLITRA and JAKMAC (today) are one root; each patch fixed one reader.**

### A7 · The match is already made once — by Amir, in Marg
When Amir enters a dealer's bill, he chooses the real item for every line. The copy holds what is needed to learn from that: `purchase_scan_link` **227** scans ↔ Marg bills (same dealer, bill number); `purchase_line` **5,883** Marg bill lines (item, packing, batch, qty, free, rate); `purchase_sarvam_check` **228** rows (items read / items wrong per paper). **The papers' read lines are in the Scan App's `assets.db`, which is NOT in the nightly copy** — the learnable share and the ambiguity rate are measured by Fable (A9 below says how).

### A8 · Found at the close, not judged — no order of any kind on Fri 04-Dec
`purchase_order` last row o154, 03-Dec 18:11. `order_sheet_line` last 03-Dec 13:21; `order_d1053_final` last 03-Dec. The medical PC's 04-Dec heartbeat counts 2 captures (the sale report 10:00, the closing stock 09:57) — no Marg order sheet. With the system order held (D1240), Darpan orders from his Marg sheet: either nothing was ordered on Friday, or the ordering happened outside every record. **Fable answers this first** (the 06-Dec copy will show Saturday too if read after its nightly).

### A9 · The incident of 04-Dec (F-1980, the parent's tool)
The monthly kit clean-up (`_kbtools\kit_archive.py`, S1018) removed on night 2 (02-Dec ~03:xx) four repository folders that manojz's scheduled pushers import from: `S206_SANJEEVNI_MARG_PURCHASE` (marg_stock, marg_purchase) · `S206_SANJEEVNI_RECONCILE` (packmap, resolve) · `S212_SUPERSEDE` (marg_effective) · `S240_SANJEEVNI_PC` (PUSH_MARG_EVERY_30.bat, push_sale_bills.py). Every push from 02-Dec 07:13 failed ("No module named …", 623 times in `push_stock_log.txt`); the freshness page showed three Marg legs stale for three days and **nothing told anyone** until he looked (21:03). Restored 04-Dec 21:0x by `kit_archive.py --restore --only`, 58 files byte-equal to the zip; the pushes recovered 21:11 – 22:30; 22:35 page 51 of 51 OK. Its keep rules do not see Task Scheduler, `margsync\*.bat`, or a kit file's `os.path.join(KITS, "<folder>")` — the next night 1 is on or after 29-Dec. Named to the parent.

---

## PART B — THE PLAN (a draft for Fable's review; nothing built)

**B1 · One map, one reader.** A table `bill_item_map` (dealer · printed name normalised · item key · source · times seen · first / last seen · confirmed by) and one reader beside the name reader: `item_name.of_bill_line(dealer, printed) → (item key, certainty)` — certainty one of *known* · *likely* · *unsure*. Every page and job that reads a paper's line asks it; nothing else decides a bill line's item (A-D218).

**B2 · Learned from Marg, not guessed.** For every paper tied to a Marg bill (`purchase_scan_link`: same dealer, same bill number), its read lines are paired with that Marg bill's lines one-to-one — by quantity + free, rate, line order and name likeness together; a pair is kept only when it is the only possible one on that bill. Learned pairs become *known* for that dealer for good. Amir's tap on the one-tap list (B4) also teaches. A guess never teaches.

**B3 · Normalising a printed name proposes, never decides.** Pack words (1'S, 10'S, 1*10, STRIP), forms (TAB, CAP, INJ, GEL) and strength spellings (5 / 5MG) are put aside to propose a *likely* item; the map still decides.

**B4 · Before Amir's Marg entry.** A *known* spelling counts at once (the arrival, the stock record's "purchased, Marg entry pending", the order line's came). A *likely* one marks the order line "came (item likely)" — it **never closes or drops a line by itself**. With no candidate, the line reads "came, item unsure" and goes to Amir's one-tap list (pick the item, or "not ours"). When the Marg bill arrives, B2 settles it.

**B5 · Every reader moves to it:** the order book (its `near()` retired), `order_track.match_lines` (S1082's rule folded in), the flags (and their "no sale" check — by the item, not the spelling), the stock record's pending arrivals, the purchase app's paper check. Their own matching rules retire.

**B6 · Junk never enters.** A read line whose "name" is a number or a code (1.00, 33BRC-06), and a paper whose lines are not stock (an electrical bill), are kept out of the book at paper level ("not a stock bill" / "line unreadable"), counted, never flagged as a medicine.

**B7 · One item on one paper is one line.** Paid and free quantities of one item on one paper are summed before any flag or match (JAKMAC's four flags become none).

**B8 · Backfill and watch.** The map is filled once from every linked paper since 10-Oct; the nightly check gains BILL_NAME_UNSURE (lines waiting on Amir) and MAP_CONFLICT (one spelling learned as two items).

**B9 · Where it sits.** Plan v2 step 2 part C (Marg's names done in 2a – 2f; the bills' names here), **before K4b**, replacing the narrow K4a patch offered at 06:10. Proof by replay on copies: o136 and o137 come; the 14 false flags gone, the 5 real ones kept; ORDER_AGREE down to the stock record's DYNAPAR; FALSE_CARRY unchanged until K4c.

**B10 · Not in it.** No Marg change; no Scan App file changed (its `assets.db` read only; any Scan App change by a PLANNED line, D646); no screen for him except Amir's one-tap list (a mock-up first).

---

## PART C — FABLE'S SESSION 614 (reserved; not before 22:30 IST 05-Dec)

**C0 · Data.** The newest `D:\Downloads\_kbtools\vps_code\finance_nightly.db.gz` (05-Dec 03:27 — 06-Dec's arrives ~03:27 tomorrow) and `code_nightly.tar.gz`, read in the device VM only (D656). `assets.db` is in neither: first find whether the state bundle carries it; otherwise read papers' lines on the Scan App's own pages in his browser, read only. Counts only in the papers; no patient detail.

**C1 · The review of Part B** against the data: the learnable share (linked papers whose every read line pairs one-to-one with its Marg bill), the ambiguity rate, the number of *unsure* lines Amir would see per visit, the readers missed in A6, and anything in B that breaks plan v2's rules 0.1 – 0.9 or A-D211 / A-D212 / A-D216 / A-D217. Corrections written as a v2 of this plan, for his OK.

**C2 · The whole-system hunt — faults no check catches yet.** Each finding: evidence, count, since when, who owns the file, severity, and the check that would have caught it.
1. **Silent jobs** — every scheduled job on the four machines (manojz Task Scheduler and `margsync\*.bat`, the medical PC agent, the VPS crontab, the nightly): its last success, and whether a freshness leg or the nightly check would notice it dying. A9 went unseen for three days.
2. **Own matching** — every place a name is matched its own way (bills, Marg, Darpan's sheet, dealers, reception's taps): candidates for B1 or `current_name()`.
3. **Second readers and writers** still live: order and stock state written outside the book (F-1971), names shown outside `current_name()` (A-D212), figures shown that are not the one reader's (PAGE_FIGURE covers stock only).
4. **The numbers end to end on the copy:** Marg closing vs the stock record; Marg purchases vs papers (`purchase_scan_link` coverage per month; papers with no Marg bill after 7 days; Marg bills with no paper); sales vs attribution; orders vs arrivals; returns vs dealer credit. Each gap explained or named.
5. **The hold (A8):** what ordering happened 03 – 05 Dec and where it is recorded.
6. **Temporary states left on:** the system-order hold, the K-C shadow, `book.pages` "", switches and settings "for now", their intended end.
7. **Old junk inside live tables** (the 29-Sep lines of A4): where else misread papers feed live figures.

**C3 · Output.** `S614_PLAN_REVIEW.md` (the corrections; Part B v2) and `S614_SYSTEM_HUNT.md` (findings in order of harm), both for his reading; the board told; **nothing built** — every build waits his word, Opus.

---

*Numbers taken at S613's close (`_numbers` v3190 → 3191): D1249 (his words) · D1250 (S613's decisions) · A-D218 · F-1980 – F-1983; 614 reserved for Sanjeevni (Fable). Supersedes nothing; it extends S611_STEP4_PLAN_v2 (the K4a fix becomes Part B) and S607_CONSOLIDATION_PLAN_v2 step 2.*
