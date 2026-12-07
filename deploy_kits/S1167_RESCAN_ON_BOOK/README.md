# S1167_RESCAN_ON_BOOK — reception's scan-work page and its "send the paper" door on the order book

**Sanjeevni session 648 · 07-Dec-2026 · S617_BUILD_SEQUENCE row 10 (SJ-7, K4c-c part (a)) · S646_SJ7_PLAN kit 5, his "go" 13:40 IST · F-2055.**

S1165 moved Shavez's order list (`/finance/porders/s454/track`) onto the order book. Two things built from the same rows did not move with it:
- **reception's scan-work page** `/finance/porders/s454/rescan` (`order_track_page.reception_items`) — each "scan nahi hua" card draws its order row (bills, dealer) from `order_track.light_all` raw;
- **the door behind "send this paper to reception"** (`api_paper`) — it decides "never scanned" on the raw rows, while the button sits on the list's book rows.

On the 07-Dec copy the raw rows call 7 orders never scanned, the order list (the book) 5: the door would take a paper ask for orders 53 (VERMA BROS.) and 110 (DRUG DEAL), which the list no longer shows, and reception's cards would print other bill numbers than the list (order 55: none vs 17456; 144: 0877 vs 877; 150: none vs 19995).

With this kit, when `book.pages` names `track` (on since S1165), both read the **same rows as the order list** (`_s1165_rows` → `order_track_book.rows`). Cards, words, the rescan asks (`porders_s454.rescan_list`) and every other door are untouched. No setting changes. A book older than 9 hours, no book, or any fault: exactly as before. Today no paper ask is open (none was ever made), so nothing on reception's screen changes at install.

| file | from | to | what |
|---|---|---|---|
| `/root/finance/order_track_page.py` | 2cf99270 | `TO_PINS` | one block at the end: `reception_items` and `api_paper` take `_s1165_rows` |

**Proof:** walk 12/12 twice on the 07-Dec copy (the oracle: the order list's own `model()['nosc']` and `light_all` raw; paper asks made on the copies only): the door takes every order the list shows never scanned and refuses the raw-only ones; one reception card per ask, each card's order row = the list's row; the page draws for reception and the owner; the rescan asks unchanged; off / 9 h stale / no book = the live files' answers exactly. Control on the live files 2/12 red. Two mutants killed (either half left on the raw rows). Rehearsal on a made-up root.
Undo: `bash /root/deploy/repo/deploy_kits/S1167_RESCAN_ON_BOOK/undo_s1167.sh` (the file back, restart).
