# S594 — Review of the S592 purchase-pages plan (Fable, 02-Dec-2026, the Sanjeevni chat · D1214)

**How it was checked.** Every finding of `S592_PURCHASE_PAGES_PLAN.md` (A–E) was traced in the pages' own code from the 02-Dec bundle (`order_flow.py` v2.2, `order_track.py`, `porders.py` detect_supplies, `stock_figure.py` carried(), `purchase_scan_state`) and run against the 02-Dec database copy in the device VM (D656). `order_flow.groups()` on the copy reproduces the live page exactly: **arrived 11 · on the way 4 · in Marg with a gap 8 orders / 12 medicines · late 0** — so the copy is the page S592 read at 07:1x, and no second live read was needed. Nothing was built or changed.

## 1 · F-1919 — CORRECTED (the "still missing" list)

S592 wrote: *"the tracker gives each dealer's bill to only ONE order."* That is not the rule in the code. The tracker's bill-to-line rule is `stock_figure.carried()` (THE ONE RULE, shared with the stock of record), applied by `porders.detect_supplies` line by line. The 12 "still missing" medicines are wrong for **four** different reasons, none of them "one bill per order":

| medicine | order | what the data says | why the tracker still says missing |
|---|---|---|---|
| **XEPOD 200**, **C2CALZ** | Kedar 20-Nov (o107) | came on Kedar bill **253, 23-Nov** (10 + 10) | (i) **Rule 0 (S952)**: o107's scan is linked to Marg bill 250, so *only* bill 250 may answer it — a medicine on the dealer's *next* bill never closes it. (ii) **Reception's "missing" tap freezes the line**: `detect_supplies` skips `missing=1` lines ("it never takes a bill"). (iii) **Oldest open line first + no time cap on rule (d)**: 253's C2CALZ line went to the **24-Oct** order (o58, line 140 — ordered 2, billed 10); 253's XEPOD line went to nobody. |
| **VINDON** | Shivaaz 20-Nov (o120) | came on Shivaaz bill **4418, 25-Nov** (25+5); shelf 29 strips ✓ | Rule 0 (o120 linked to bill 4364) + the missing tap. 4418 is tied to o131 (23-Nov), which has no VINDON line → credited to nobody. o103's VINDON (13-Nov, tapped 20) sits as "settled" with no bill for the same reason. |
| **CALFLIP CQ** | Shivaaz 16-Oct (o42) | came on Shivaaz bill **3780, 17-Oct** (20+4), the next day ✓ | Rule 0 (o42 linked to bill 3750 of 16-Oct) + the missing tap. On the list 47 days ✓. Carry 59 still open. |
| **Q2-7 CAP** | Mannat 30-Nov (o140) | **arrived 01-Dec**, scan B-0372 tied, Marg not entered (Marg's bills end 28-Nov) | **Rule (c) back-credit**: TRAMATEE on the same order was credited from Mannat bill A000516 of **28-Nov** (two days *before* the order; `arrival.back_days` 2), so the order reads "in Marg" and Q2-7 reads "did not come". It should read "arrived — Marg will confirm". |
| **DFO MR, BRUTAFLAM GEL, CCM, JAKMAC 5** | Gunina 30-Nov (o136) | the order is **still `sent`** — no arrival tap, no scan; due 02-Dec | Same rule-(c) back-credit: BIO D3 MAX credited from Gunina bill 102255 of **28-Nov** → an *undelivered* order is shown "In Marg, 4 medicines still missing". S592 called these "real, only 2 days old"; they are not missing at all — the order is on the way. |
| **PANTAVIN 40** | Shivaaz 10/13-Nov (o93, o103) | dealer out of stock (Darpan's word, `order_s778_na` asked); no Shivaaz PANTAVIN bill after 05-Nov ✓ | Stock of record **418 units = 42 strips** (Marg 438 = 43.8 — S592's "43" is Marg's figure); sales ≈ 1 strip/day → covers ~40 days against Shivaaz's 11 cover days. "Not needed now" is right. |
| **DFO 4X GEL** | Gunina 20-Nov (o112) | 0 of 12 came; the 10-Nov order got 12 of 20 | **Real.** |
| **FENARIC T4** | Shraddha 10-Nov (o94) | out of stock (asked 30-Nov) | **Real** (dealer out of stock, awaiting his word). |

**Net: of 12 "still missing", 5 came, 4 are not yet due, 1 is out of stock but stocked, 2 are real.** S592's count ("5 of 12 came") is confirmed; its cause is corrected to the four mechanisms above. **Side finding:** rule (d) has no upper time bound and takes the oldest open line, so a bill can land on a weeks-old order (C2CALZ: 24-Oct line billed 10 against 2 ordered, from a 23-Nov bill). **Side finding 2:** a scan **tied but not yet linked** (Marg pending) does not make `carried()` wait — rule 0 returns None only for *linked* scans — so rules (c)–(e) run and an older bill gets taken (o136, o140).

## 2 · F-1920 — CORRECTED (scans "not tied to arrival")

- **Janta B-0373** *is* tied — to **o137** (Janta 30-Nov, VOLITRA), `arrived=1`. The order the page calls "Janta 01-Dec, no bill scanned" is **o147** (POWERGESIC, vendor spelt *JANTA PHARMACEUTICALS BAREILLY*, same `supplier_norm`), received **23 seconds after o137** (18:37:00 / 18:37:23) — one delivery, one bill, two orders. `order_scan_tie` is **one order ↔ one scan** (`order_id PRIMARY KEY, asset_bill_id UNIQUE`), so the second order of the same delivery can never carry the scan. The vendor spelling is not the cause (both normalise to JANTA PHARMACEUTICALS).
- **Shraddha B-0374** is untied because it **read nothing** (`purchase_scan_state` `no_digits`; rescan asked 01-Dec 20:41, reason "cut"). The page's words "no bill scanned" are wrong; the state is "bill scanned — unreadable, rescan asked".

## 3 · B-0377 (Saisun) — S592 point 11 CORRECTED

B-0377 reads **IP009260, 27-Nov, ₹4,774** and is **tied to o118** (Saisun 20-Nov, IGURATI 25 × 20; `received_by` = "bill scan B-0377"). The server's "likely bill" is **IP007443 of 07-Oct** — also IGURATI 25 × 20, also ₹4,774 (same item, same quantity, same rate → same total), already scanned as #141. So the "number differs" question to reception is a false duplicate; B-0377 is a **new bill awaiting Marg**, like the other December scans. S592's K4 line ("shown beside the November Marg bill it most likely is, with *Same bill / Not in Marg*") would have pointed him at an October bill — dropped.

## 4 · The other findings

| S592 | verdict |
|---|---|
| A1 no way back (4 of 7 links), A2 eight rows five empty | **Confirmed** from the page code (`check_body`; no back link; rows drawn regardless of count). |
| B3 wording, B4 "0 paper matches" | **Confirmed**: paper matches = Marg bills checked against paper; Marg's bills end **28-Nov** (`purchase_bill` max 28-Nov; 77 November bills); 8 December scans in `no_bill_yet`. |
| B5 name / no December row | **Confirmed** (months table from `purchase_month`, December absent until a Marg bill exists). |
| C6–9, C13–14 tiles / wording / new tab / cards | Layout — read live by S592, consistent with the templates; **not re-measured**. |
| C10 11 / 8 / 10 | **11 confirmed** (`groups()['arr']` = 11). 8 and 10 are asset-app counts (not in finance.db) — taken as read. |
| C11 "2 with reception" | B-0374 ✓ (no digits); **B-0377 — see §3, not a reception item.** |
| C12 "0 of 0 settled · 3 open" | **Confirmed** reads two ways. |
| D15–16 layout, no way back | Layout, as read. |
| D17 | **See §1.** |
| E | **Confirmed in substance** on the 03:21 copy: look 40 (live 43) · waiting 16 ✓ · no shelf figure 24 ✓ · agree in stock 165 (live 180) · at zero 144 (live 145). The zero items are never listed ✓. |

## 5 · What this changes in the plan

1. **K1 is not "read the bills" — it is the tracker's judgement, and it must not touch the stock of record.** `carried()` is the stock spine's rule; changing it moves stock figures. The fix is a read layer in the order tracker (`order_track` / `order_flow`, Sanjeevni's own) that decides each open line from the bills, the carry chain, the ties and the stock cover — the stock of record keeps rules (a)–(e) untouched. One line: *the tracker gets its own reading; the spine is not rebuilt.*
2. **K1 splits in two kits** — K1a the line judgement, K1b the scan ties (one scan to a dealer's same-day orders; unreadable wording; the tied-new-number scan is not a duplicate). Both before any layout kit.
3. **The K1 rules, settled** (full text in the final plan): the bill line closes the **newest** open order line of that medicine from that dealer dated on or before the bill; **earlier** open lines of the same medicine from the same dealer close with it ("came later, on bill N dd-mm"); **another dealer's** bill closes it only inside `names.window_days` (7) as "came from X instead"; a reception "missing" tap means *not in this delivery*, never *never takes a bill*; an order whose scan is **tied but not yet in Marg waits** ("arrived — Marg will confirm") and takes no older bill; an **undelivered** order is never "in Marg"; **"not needed now"** = `days_left(stock of record, pace) ≥ cover_days` of the dealer's rule (gap + lead + safety, the morning list's own test), worded "not needed now — N strips on the shelf, about D days".
4. **K4 drops the B-0377 duplicate item**; the December scans all read "bill scanned dd-mm · not in Marg yet · Amir's next visit".
5. K2, K3, K5, K6, K7 stand as S592 wrote them (K3 moves ahead of K2: it is the smallest and every page gets it).

*S594 · Fable 5.1 · the Sanjeevni chat · 02-Dec-2026. Evidence: `order_flow.groups()` on the 02-Dec copy (counts 11/4/8/12), `purchase_order_line` rows 101, 140, 285, 286, 307, 351, 336–340, `order_scan_tie` 137/147, `purchase_scan_state` 370–378, `stock_of_record` PANTAVIN 40 / VINDON. Database copy device-VM only (D656).*
