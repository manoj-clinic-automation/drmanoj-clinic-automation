# S1160_FLOW_ON_BOOK — the purchase flow's one reading on the order book

**Sanjeevni session 644 · 07-Dec-2026 · S617_BUILD_SEQUENCE row 9 (SJ-6, plan v2 step 4 K4b-2) · S644_SJ6_PLAN v1, his "ok" 09:23 IST.**

`order_flow.groups()` is the one reading behind reception's home strip, the lower part of his Purchase orders page, Darpan's old view, the Hub / console line "Purchase orders: …", the two order duties (reception's "call the dealer", Shavez's "follow up") and the per-line questions. Row 8 put new book sections beside these screens; the reading under them still came from the raw order columns.

With this kit, when `book.pages` names `flow`, every order line's **state** is the order book's, and the rows are regrouped by `groups()`' own rule. **When** an order is late is unchanged (the order's day + `order.deliver_days`, skip days not counted, the due hour). A line his word already settled stays settled even when the book reads the dealer's "out of stock". The team list, the layout, the buttons and every writer are untouched. A book older than 9 hours, no book, or any fault: the old reading exactly.

On the 07-Dec copy: reception's call list RAVI · PANSPED L (dropped 04-12) → GUNINA · DFO 4X GEL (03-12, nothing came); Shavez's 3 → 2 (DFO 4X GEL, TYRO BR); "Dawa baaki" DFO MR · TYRO BR · CALFLIP CQ → TYRO BR; the console "1 late · 3 medicines still missing" → "1 late · 1 medicine still missing".

| file | from | to | what |
|---|---|---|---|
| `/root/finance/order_flow.py` | 7cc9cdca | `TO_PINS` | one block at the end: `groups` wrapped |
| `/root/finance/order_due_book.py` | — | `TO_PINS` | NEW: `on` · `book_at` · `book_lines` · `regroup` (reads only) |
| setting `book.pages` | `…,expiry,print` | `+flow` | set at [5/6]; undo takes it out |

**Proof:** walk 16/16 twice on the 07-Dec copy (15 checks against an oracle read from `order_book_line` by its own SQL, plus the 07-Dec figures); control on the live files 5/16 red; two mutants killed (out of stock waking a settled line · the stale guard); his page, the strip, Darpan's view, the Hub panel, the night check and the purchase bills read all run on the book; rehearsal on a made-up root.
Undo: `bash /root/deploy/repo/deploy_kits/S1160_FLOW_ON_BOOK/undo_s1160.sh` ('flow' out of book.pages, order_flow.py back, order_due_book.py out, restart).
