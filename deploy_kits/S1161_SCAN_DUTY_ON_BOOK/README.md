# S1161_SCAN_DUTY_ON_BOOK — "Bill scan karna hai" on the order book

**Sanjeevni session 644 · 07-Dec-2026 · S617_BUILD_SEQUENCE row 9 (SJ-6, plan v2 step 4 K4b-2) · S644_SJ6_PLAN v1 decision 4, his "go" 09:34 IST.**

Reception's duty "Bill scan karna hai" counted a received order with no tied scan from the raw order columns. With this kit, while `book.pages` names `flow` (S1160), a received order asks for its paper only when the **order book** reads its goods came on her tap alone — no Marg bill, no scan. An order whose goods came on a Marg bill has its paper on that bill (the Marg-bill half asks for it, once). Every other condition of the duty is unchanged.

On the 07-Dec copy: the order half [148 YUVIKA, 150 BASS] → [148]; the duty 6 → 5. BASS 150's goods came on Marg bill 19995, whose paper is already scanned and linked — she was asked to scan it again.

| file | from | to | what |
|---|---|---|---|
| `/root/finance/order_due_book.py` | 12f9ac36 (S1160) | `TO_PINS` | + `staff_floor` · `tap_only` · `scan_due` |
| `/root/finance/order_flow_due.py` | 715e6df8 | `TO_PINS` | + the row `reception.bill_scan_orders` (deleted while `flow` is off or the book is stale) |
| `/root/finance/porders_s454.py` | 387299a0 | `TO_PINS` | her screen's order lines filtered the same (`scan_lines`, one block) |
| `claude_code_briefs/DUTY_MAP.json` (the parent's, PLANNED) | v29 24fe1a0b | v30 `TO_PINS` | bill_scan's order half = `COALESCE(the row, the old order half)` — arrives by the git pull; safe before the install (no row = the old count); `aaj_seed.py`'s REWRITE piece still fits once (not touched) |

**Proof:** walk 11/11 twice on the 07-Dec copy (an oracle: the v29 map's own order half × `order_book_line` by its own SQL; the row, the map, her screen and the Hub line agree); control on the live files 5/11 red; two mutants killed (the Marg-bill test · the stale-book delete); rehearsal on a made-up root.
Undo: `bash /root/deploy/repo/deploy_kits/S1161_SCAN_DUTY_ON_BOOK/undo_s1161.sh` (the row out, the three files back, restart; map v30 without the row is the old count).
