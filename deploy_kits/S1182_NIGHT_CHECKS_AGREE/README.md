# S1182_NIGHT_CHECKS_AGREE — Sanjeevni S653, 08-Dec-2026

**Why.** The 00:20 nightly check of 08-Dec (night 1 of the seven toward SJ-7 kit 6) read 7 reds, none of them a wrong figure on a screen:
- **ORDER_AGREE I-8 ×3** — MOTIF FORTE (order 157), POWERGESIC 200 PATCH and VOLITRA APS SPRAY (order 159): part deliveries. The scanned part waits for Marg on the stock record; the rest is still due on the order list. Since S1157 the list counts only the rest, so the units add up exactly (120 + 80 = 200; 3 + 2 = 5; 5 + 5 = 10). I-8 was written when the list counted the whole order.
- **FALSE_CARRY ×4** — order_carry 46 C2CALZ, 62 XEPOD 200, 64 VINDON (goods came in November), 74 CALFLIP CQ (rest not supplied, dropped 07-12 — the system's short re-order, S1179, decides). Carries ride no card (order.carry_on_card 0) and no screen while the book is on; only the check reads them.

**What changes.**
- `finance/data_doctor.py` 9d8b4383 → TO: I-8 names an order only when the record's waiting units plus the units on the way pass the units ordered (a real double count), with the units in its words. Every other check unchanged.
- `finance/order_track.py` d7ee352e → TO: after its own pass, `carry_pass` closes an open carry whose line the order book reads came / dropped (`dropped_by` book_came / book_dropped, audited `s1182_carry_closed`), one way, when `book.pages` names `carry` and the book is fresh. Off, stale or any fault: as before.

**Install.** His publish, then the one detached line in the installer's head. [5/6] adds `carry` to `book.pages`, closes the settled carries once (the tick's own function) and reads the night check on a copy.
**Proof.** The 00:20 run of 09-Dec: ORDER_AGREE (I-8) 0 and FALSE_CARRY 0 — night 1 of 7.
**Undo.** `bash /root/deploy/repo/deploy_kits/S1182_NIGHT_CHECKS_AGREE/undo_s1182.sh` — `carry` off, the closed carries open again, both files back.

Walk 10/10 on the 08-Dec copy (oracles from the tables; a made-up double count still named with its units; ten made-up carries of open lines left open), control 6/10 red, two mutants killed (close any state; drop every I-8); rehearsal 10/10.
