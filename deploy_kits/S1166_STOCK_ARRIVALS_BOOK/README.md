# S1166_STOCK_ARRIVALS_BOOK — the stock of record's waiting deliveries from the order book

**Sanjeevni session 647 · 07-Dec-2026 · S617_BUILD_SEQUENCE row 10 (SJ-7, K4c-b) · S646_SJ7_PLAN kit 4 · his "PLAN OK" 11:54, "proceed" 12:43 IST.**

The shelf figure (the stock of record that every count is judged against) adds deliveries that came but are not yet in Marg. Those were read from the raw order columns: a tapped line with no Marg bill written on it, and **every line of an order whose bill scan was tied** — even lines the bill does not carry. On the 07-Dec copy that put goods that never came onto six shelves, and kept 14 bottles of DYNAPAR waiting that Marg already holds (bill 19995).

With this kit, when `book.pages` names `stock`, an order line is a delivery waiting for Marg only when the **order book** reads goods of it came and **no Marg bill** carries it. Lines the book reads on the way, dropped, re-ordered, out of stock or on a Marg bill are no waiting delivery. The units, the carried / expired rules, the untied scanned bills (S1040) and every other reading are unchanged. A line the book does not hold: as before. Off, a book older than 9 hours, no book, or any fault: exactly as before.

On the 07-Dec copy (every counted item, today and each of the last 60 days): **six shelves move, nothing else** —
DFO MR 199 → 0 (200 tablets of order 136 the book reads "not supplied — dropped 04-12"; 0 = below zero, named) · OLMETIME H 20 145 → 45 · DFO 4X GEL 13 → 1 · MAGMAG 3 → 1 · RIB BELT UNIVERSAL UNISON 4 → 3 · ANKLE BINDER BAMBOO M 1 → 0. The open-arrivals list (Amir's / the Hub's "came, not in Marg") 13 → 4. DYNAPAR's waiting 14 → 0 (item ledger: expected 27 → 13 = Marg).

| file | from | to | what |
|---|---|---|---|
| `/root/finance/stock_watch.py` | f6da2cf1 | `TO_PINS` | one block before `__main__`: `_arrivals` through `s1166_keep` |
| `/root/finance/stock_figure.py` | 9dc7a5e7 | `TO_PINS` | one block before `__main__`: `scan_lines` through the same rule |
| setting `book.pages` | `…,flow,track` | `+stock` | set at [5/6]; undo takes it out |

**Proof:** walk 12/12 on the 07-Dec copy with a spine built from MargArchive (497 readings, gate passed): every counted item's shelf today + 7 days identical to the live files' reading with `stock` off; on, every remaining booked line is one the book reads waiting, none the book reads waiting is lost, a shelf moves only where its own line left and only downwards, the untied scanned bills unchanged, the open list loses only non-waiting lines; stale / no book = the old reading exactly. Control on the live files 3/12 red; mutants: the bill test dropped (3 red), the stale guard dropped (1 red) killed; the untied-bill guard is equivalent (those lines carry negative ids the book never holds). The installer prints every moved shelf at [3/6].
Undo: `bash /root/deploy/repo/deploy_kits/S1166_STOCK_ARRIVALS_BOOK/undo_s1166.sh` ('stock' out of book.pages, both files back, restart).
