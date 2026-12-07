# S1165_TRACK_ON_BOOK — Shavez's order list and the red "Purane order" box on the order book

**Sanjeevni session 647 · 07-Dec-2026 · S617_BUILD_SEQUENCE row 10 (SJ-7, K4c-a) · S646_SJ7_PLAN kit 3, his "PLAN OK" 11:54 IST · F-2051.**

Two screens still read order state from the raw order columns beside the order book: Shavez's order list `/finance/porders/s454/track` (Not arrived · Came short · Not in Marg · Complete, and the "never scanned" list) and the red **"Purane order"** box at the top of the order screen, with the cards' **"PURANA · N din"** tags. Monday showed what that costs — three readers of one order, three answers.

With this kit, when `book.pages` names `track`:
- **the order list** takes every booked line's state and reason from the book (came · on the way → awaited · still to come → part / awaited · dropped or out of stock → *came short* with the book's reason when goods of that order came, *settled* when nothing of it came). The sections, tiles and "never scanned" follow by `light_all`'s own rule. **When** an order is late is unchanged (its own due time). A short or settled line says the book's reason — the owner in English, Shavez in Roman Hindi. The scan half (stamps, picks, other dealers) and every door are untouched.
- **the red box** lists the book's open lines (on the way / still to come) — the same lines as the print sheet's PURANA rows (S1159). Its own filters stay (3 working days, Out of stock, Dobara order karo, ordered again). Carries and Marg's old group no longer feed it (A-D245).

A book older than 9 hours, no book, or any fault: both exactly as before.

On the 07-Dec copy: Not arrived 4 (RAVI PANSPED L ×2, SILVEREX-HEAL, BASS DYNAPAR — all dropped or re-ordered by the book) → 2 (GUNINA DFO 4X GEL, KEDAR TYRO BR 30 of 40); Came short 36 → 29 (each with its reason); Not in Marg 6 → 1; the red box DFO MR (a dropped carry) + DYNAPAR → DFO 4X GEL 12 tube + TYRO BR 10 patte.

| file | from | to | what |
|---|---|---|---|
| `/root/finance/order_track_page.py` | 37870161 | `TO_PINS` | one block at the end: `model` re-read through the book; `_lines` says the book's reason |
| `/root/finance/order_s778.py` | 9a040be2 | `TO_PINS` | one block before `__main__`: `red_lines` from the book's open lines |
| `/root/finance/order_track_book.py` | — | `TO_PINS` | NEW: `on` · `fresh` · `rows` · `red_cands` · `why_hi` (reads only) |
| setting `book.pages` | `…,print,flow` | `+track` | set at [5/6]; undo takes it out |

**Proof:** walk 16/16 twice on the 07-Dec copy (an oracle read from `order_book_line` by its own SQL: every booked line's state, the Not-arrived and Came-short orders, every red-box line open in the book, every open line ≥ 3 working days in the box or filtered by its own rule, the PURANA tags; off / 9 h stale / no book = the live files' reading exactly; both logins' pages draw with tiles = sections; the reason words on both pages); control on the live files 8/16 red (the installer asks at least 4); three mutants killed (a dropped line always "short" · the stale guard · a dropped line in the red box); rehearsal on a made-up root.
Undo: `bash /root/deploy/repo/deploy_kits/S1165_TRACK_ON_BOOK/undo_s1165.sh` ('track' out of book.pages, the two files back, order_track_book.py out, restart).
