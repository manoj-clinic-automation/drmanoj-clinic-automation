# S1154_ITEM_ON_ORDER — the item page shows what is on order, from the order book

**Sanjeevni session 636 · 07-Dec-2026 · S617_BUILD_SEQUENCE row 8 (K4b-1), "the item page's on the way" · his "ok" 06:11 IST on the mock-up https://claude.ai/artifact/5wCDoYjPCJ5qzYYxkrzizz**

The item ledger (https://followup.dr-manoj.in/finance/sanjeevni/ledger) gains one box in its top row, beside Marg stock, Expected stock and Needs a look: **On order**. It is read from the order book only — the same reader as Darpan's tab, reception's card and his Purchase orders page — and shows what is still to come: the quantity in the page's own units, then one line per order (dealer · day ordered · what came and on which bill · the day it is due by). Nothing open: "—", "nothing on order".

On the 07-Dec copy: TYRO BR "10:0 — KEDAR · ordered 03-12-2026 · 30 of 40 came on bill 265 · rest due by 07-12-2026"; DFO 4X GEL "12 tubes — GUNINA · ordered 03-12-2026 · due by 07-12-2026"; PATOPAN DSR "— nothing on order".

| file | from | to | what |
|---|---|---|---|
| `/root/finance/item_ledger.py` | f4f706bb | `TO_PINS` | one appended block (nothing else changed): `s1154_on` · `s1154_lines` · `s1154_box` · `_item_body` wrapped |
| setting `book.pages` | `…,owner,hub` | `+item` | set at [5/6]; undo takes it out |

**Unchanged:** Expected stock (goods on order have not arrived), every other part of the page, every write. Dropped, out-of-stock and arrived lines are not shown in the box. "Add to order" waits for the system order's restart (row 14, his word).

**Proof:** walk 8/8 twice on copies of the 07-Dec database with a spine from the Marg archive; control on the live file 4/8 red (the kit's own checks); a mutant killed (every order line shown); with the box taken out each page is byte-identical to the live file; rehearsal on a made-up root.
Undo: `bash /root/deploy/repo/deploy_kits/S1154_ITEM_ON_ORDER/undo_s1154.sh` ('item' out of book.pages, item_ledger.py back, restart).
