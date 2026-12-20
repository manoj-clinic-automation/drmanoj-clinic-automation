# S1505_DARPAN_LOOK_FIRST — Darpan looks first, then OK

Sanjeevni session 742 · 20-Dec-2026 · the owner's "1b, build" (06:41 IST) on the look-first mock-up v3, screen 1b and screen 2
(https://claude.ai/artifact/8rF2LtmsXTpRJVwA33gK9N); the plan S718_DARPAN_LOOK_FIRST.

**What changes on Darpan's order tab** (`/finance/darpan/kal#order`), only when a new Marg sheet is in and not yet OK'd:
- On top, "Pehle ye check kariye": the sheet's own lines that need a look, each with its reason — already on the way (the order book) ·
  stock for more than `s1033.cover_days` (45) · `look.times` (3) times the last Marg purchase or more · the same dealer said "out of stock"
  (an open `order_s778_na` row) — its stock, and "Kitna mangana hai" − / +. Rakho / Hatao; Badlo opens a line again.
- The rest of the order is one fold below ("Poora order — N dawa"). The OK reads "OK band hai — abhi N dawa check karni hain" until each
  line is answered; the server refuses Darpan's OK too (`order_d1053.make_final` → 409 `look`), so no page goes round it. The owner's own
  OK is not held. A ✕ or − / + in the list below answers the line as well.
- After the OK: the sheet's orders dealer by dealer from the order book (Bhejna baaki · Raste mein · Late · Aa gaya · Kuch aaya · Nahi aaya ·
  Dealer ke paas nahi); medicines named only where a dealer sent part, or another quantity.

**Doors:** `POST /finance/darpan/kal/api/order/look {do: keep|remove|qty|undo, line_id}` (Darpan) · `GET /finance/darpan/kal/api/order/look`
(read only: sheet, OK, look list, dealer states — staff or owner). Remove and quantity go through darpan_book's own door.

**Tables (new):** `order_look_sheet` (one row per judged sheet) · `order_look` (the lines and their answers) · `order_look_act` (every tap, name
and time). Settings: `look.on` (1; 0 = everything as before) · `look.times` (3). Reads the order book only; no order state is written.

**Proof:** walk 16/16 on a copy (a new sheet made from the fullest recent one; four lines seeded "dealer has none"), the old files 14 red;
mutants 11/11 killed; Python 3.9; the 172 pages as Darpan: only the tab's answer, the new door and the page's script differ.

**Undo:** `bash /root/deploy/repo/deploy_kits/S1505_DARPAN_LOOK_FIRST/undo_s1505.sh`
