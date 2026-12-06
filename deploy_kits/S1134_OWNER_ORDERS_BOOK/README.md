# S1134_OWNER_ORDERS_BOOK — his Purchase orders page on the order book (K4b-1, page 'owner')

**Sanjeevni session 634 · 06-Dec-2026 · plan v2 step 4 K4b-1 (`S611_STEP4_PLAN_v2` rules 2, 5, 11) · board v2.1 screen 4 (https://claude.ai/artifact/Srcam1bUATs2YePQRH7zKb).**

## What changes for him
His Purchase orders page (https://followup.dr-manoj.in/finance/porders/flow), his login only, gains a section **first under the purchase navigation**, above everything the page drew before (that stays below it, unchanged):
- **the day line** — `Mon 07-12-2026 · Order OK given 12:48 (Darpan) · WhatsApps sent 12:52 · 4 dealers · 11 medicines + 1 pending`; on a Sunday `Sunday — no ordering`; links to the day before / after (`?bday=YYYY-MM-DD`, up to 60 days back);
- **For your information** (the last 7 days) — a bill line that came without an order and nobody ordered in 30 days, that over-covers or does not sell (rule 5, the book's own flag; it clears when the bill is in Marg), and a dealer's "out of stock" (rule 11) with the stock now, what is still pending, and the dealer that last supplied it;
- **Closed today, with why** — every order line the book closed that day, each with the book's own reason; closings with no day of their own (not needed now, cancelled) in a closed fold for the orders of the last 7 days.
English only. No button: nothing on it asks him anything. Shavez (who may open the page) does not see it.

## Files
| file | from | to | what |
|---|---|---|---|
| `/root/finance/owner_book.py` | NEW | `TO_PINS` | the section's data (`model`) and drawing (`section_html`); `init` wraps the page's view once more |
| `/root/finance/porders.py` | 13552087 | `TO_PINS` | one appended block: `porders.init` also mounts `owner_book` |

Read only (pinned at [2/6]): order_flow 7cc9cdca · order_book 35988fbc · reception_book 9ac815c1 · darpan_book 5aa54716 · order_sheet b3c00c87 · order_d1053 ae7d21a8 · purchase_orders_page 92227daf · order_rules 7201cf1a · item_name b4a486cf · bill_name 18328d8c · order_day_watch ac5fedba · porders_s454 387299a0.

## Where every figure comes from (no new store, no writer)
- the day line: Darpan's OK `order_d1053_final` (that day) · the orders `purchase_order` / `_line` (s454, sent/received, not paper) and `supplier_msg` (when each WhatsApp went) · today's dealers, medicines and "+ N pending": `reception_book.model` — reception's own screen, whose pending is the dealer message's reader (A-D235), so his line and her screen agree · Sunday / holiday: `order_day_watch.state` (S1102);
- For your information: `order_book_event` kind `flag` (+ the `came_unordered` quantity of the same bill line) · `order_book_line` state `out_of_stock` (said within 7 days), its `other_dealer` · stock now and days: `darpan_book.Facts` (the figures on Darpan's tab; a paper's spelling through `item_name.of_bill_line`);
- Closed: `order_book_line` (came → its arrival day · "ordered again" → that order's day · "not supplied — dropped" → the day after the drop day · "never came — your word" → that day) with the book's reason word for word.

## Proof
Walk 27/27 on a copy of the 06-Dec database (Thu 03-12-2026 13:30 replayed); control 19/27 red on the live files; rehearsal on a made-up root. The walk compares his page with the live version's page with the section taken out (equal), reception's screen, `?rec=1` and `?old=1` (equal), a fault inside the section (the page as before), and reads the section for five days on a read-only copy (no row changed).

## Switch and undo
The one switch: `book.pages` names `owner` ([5/6] adds it). Off, another login, `?rec=1`, or any fault → the page exactly as before.
Undo: `bash /root/deploy/repo/deploy_kits/S1134_OWNER_ORDERS_BOOK/undo_s1134.sh` (porders.py back, owner_book.py out, `owner` taken out of book.pages — the other pages kept — restart).
