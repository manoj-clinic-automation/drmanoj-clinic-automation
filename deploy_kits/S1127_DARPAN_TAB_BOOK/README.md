# S1127_DARPAN_TAB_BOOK — Darpan's order tab on the order book (K4b-1, page 'darpan')

**Sanjeevni session 630 · 06-Dec-2026 · plan v2 step 4 K4b-1 (`S611_STEP4_PLAN_v2` rules 3, 8, 12) · board v2.1 screen 1 (his 12:05 changes).**

## What changes for Darpan
On his phone / PC tab "आज का ऑर्डर", on the Marg-sheet road (the live one while the system order is held, D1240):
- one list, dealer by dealer — exactly the cards reception will order from;
- every line: `Stock 3:4 · ~9 din · 20 strip aa rahe (01-12-2026) · पिछली बार 50 strip 24-11-2026`, with − / + / ✕;
- under each dealer: **Ordered on dd-mm-yyyy — not yet received** — the order book's lines still open from an earlier day; never added to a
  quantity; the one tap is **Out of stock**. Dealers with such lines and no order today: one fold "Pending — दूसरे डीलर";
- **+ दवा जोड़ो**: three letters → hits with stock and days → one tap; the dealer is the one that last supplied it, else he taps one;
- **OK करो — पूरा ऑर्डर पक्का**: order_d1053's own final (two taps, no dialog). After the OK the list does not change.
- Weekday in English, 4-digit years, no explanation lines. The owner sees the same list read-only.

## Files
| file | from | to | what |
|---|---|---|---|
| `/root/finance/darpan_book.py` | NEW | `TO_PINS` | the tab's data (`tab`, `find`) and Darpan's taps (`act`) |
| `/root/finance/darpan_kal.py` | 3b3744f7 (S1102 TO) | `TO_PINS` | one appended block: `book` in the tab's answer; POST `/finance/darpan/kal/api/order/book`; GET `/finance/darpan/kal/api/order/book/find?q=` |
| `/root/finance/darpan_kal.html` | 89cae82f (S1102 TO) | `TO_PINS` | one script block before S1102's: the one list drawn from `book` |

Read only (pinned at [2/6]): order_sheet b3c00c87 · order_d1053 ae7d21a8 · order_book 35988fbc · order_flow 7cc9cdca · order_rules 7201cf1a · porders_s454 5ca706ad · order_s778 34c86e62.

## Where every figure and write comes from (no new store)
- stock: `stock_of_record` (Marg + purchased, Marg entry pending) · days: `order_rules.days_left` at the item's pace (`_s470_inputs`) · on the way: `order_book.open_units` · last purchase: the spine's purchase lines · pending: `order_book.lines(OPEN)` ordered before today.
- − / + / ✕: `s454_line_edit` (as porders_s454's door; ✕ = reason `not_now`; a line reception raised goes through order_d1053's own `remove`) · + दवा जोड़ो: an `order_s778_again` row, kind `darpan` (S778's add-in door, as S1033 does) · Out of stock: `order_flow.act(do=oos)` (his page's door) · OK: `order_d1053.make_final`.

## Switch and undo
The one switch: `book.pages` names `darpan` ([5/6] adds it; old value in `/root/finance/logs/s1127_book_pages_was.txt`). Off → the tab exactly as before (walk W01).
Undo: `bash /root/deploy/repo/deploy_kits/S1127_DARPAN_TAB_BOOK/undo_s1127.sh` (files back, darpan_book.py out, book.pages back, restart).

## Proof (VM, 06-Dec copy + a spine built from the PC's MargArchive)
Walk 19/19 (W19 node-only; 18 on the server) — 03-12's Marg sheet replayed at 13:30 (that day's orders and the system road taken out of the copy only); control 18/19 red; 3 mutants killed; side by side: off = byte-equal to the page before; on = the old answer + `book` only; the list = the cards reception orders from.
Not in this kit (plan K4c): the old-line questions and the S1033 cover checks stop being drawn on this tab when 'darpan' is on (the S1033 "not due today" groups stay at the top); nothing of them is deleted.
