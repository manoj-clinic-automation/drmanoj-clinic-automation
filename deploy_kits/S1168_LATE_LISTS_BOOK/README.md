# S1168_LATE_LISTS_BOOK — the late and awaited lists on the order book

**Sanjeevni session 648 · 07-Dec-2026 · S617_BUILD_SEQUENCE row 10 (SJ-7, K4c-c part (c)) · S646_SJ7_PLAN kit 5, his "go" 13:40 IST.**

`order_track.late_orders()` and `awaited()` still built from `light_all`'s raw rows. Through them: `late_count`, his Needs-you line "Orders: N late", reception's **"Order ka maal nahi aaya — call karo"** page and its home count, her **Maal aaya** list, and the callers in order_rules (system order, held) and order_d1053 (questions, neutralised). On the 07-Dec copy they called **4 orders late — 117 and 141 RAVI MEDICAL, 121 VERMA BROS., 150 BASS PHARMA** — every one dropped or ordered again in the order book, while the order list, the flow and her duty (S1160, S1165) had let them go. The book's late orders are **152 GUNINA (DFO 4X GEL)** and **153 KEDAR (TYRO BR, 30 of 40 came)**.

With this kit, when `book.pages` names `lists`, those lists build from `light_all`'s rows re-read through the order book (`order_track_book.rows`, the order list's own reader); `porders_s454._s619_rows` (the call page, the order-list link's counts) the same. A caller that passes its own rows keeps them. `light_all` itself and `carry_pass` (a writer — kit 6) are untouched. A book older than 9 hours, no book, or any fault: as before.

| file | from | to | what |
|---|---|---|---|
| `/root/finance/order_track.py` | adcf19df | `TO_PINS` | one block at the end: `book_rows`; `late_orders` / `awaited` take it |
| `/root/finance/porders_s454.py` | d9f1c9bb | `TO_PINS` | one block at the end: `_s619_rows` takes `order_track.book_rows` |
| setting `book.pages` | `…,track,stock` | `+lists` | set at [5/6]; undo takes it out |

**Proof:** walk 13/13 twice on the 07-Dec copy with book.pages as live (an oracle from `order_book_line` and light_all's own due times): late = the book's open orders past due; Maal aaya = nothing came by the book; no late order the book has let go; late_count = his Needs-you number = her home count; the S619 rows = the order list's rows; the call page draws one card per late order for reception and for him; every order her duty counts is on her call page; the order list itself unchanged; off / 9 h stale / no book = the live reading exactly. Control on the live files 4/13 red. Two mutants killed (the late list or the S619 rows left raw). Rehearsal on a made-up root.
Undo: `bash /root/deploy/repo/deploy_kits/S1168_LATE_LISTS_BOOK/undo_s1168.sh` ('lists' out, the two files back, restart).
