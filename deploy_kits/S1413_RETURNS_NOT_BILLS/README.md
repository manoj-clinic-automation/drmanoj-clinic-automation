# S1413_RETURNS_NOT_BILLS · Sanjeevni S718 · 16-Dec-2026

His 14:23 (A and B).

**A. Returns are not bills.** "Bill scan karna hai" asked for three purchase returns (L.K. 8660, Ess Kay 9, Shivaaz 10). Cause: `porders.unscanned_bills` took every Marg purchase entry with no scan, minus amounts too; every page and count reads it. Now a minus amount is left out there, once, for all months: her list, "Aaj ka bill kaam", the card and home counts, his Needs you, the month-end check. The hub, the scan links page, the month page, the register and Today's inputs follow. `DUTY_MAP.json` v37: the fallback count too.
An order whose goods came with no bill still asks for its paper when the dealer's only Marg entry since is a return (`order_sheet`, `order_due_book`).
The credit note has its own row and page, **Dealer ka credit note** (`/finance/porders/s454/credit`): the return's number, the dealer, Marg's number, the amount. It reads S740's own stage ("paper"), so a line leaves by itself when the note is scanned or a later bill takes the return off. `/finance/porders/api/reception_card` gains `credit` and `url_credit`; `scan` never holds a return.

**L.K. 11 and 8660** are one entry: Amir changed the number in Marg. No. 11 stands only in exports since replaced; every total reads the live export. Nothing was counted twice; nothing changed there.

**B. One bill, every open order.** `strength_check` judged a scan against the ONE order it is tied to. PRETOL 8 (order 161, 07-12) and PRETOL-4 (order 175, 12-12) came together on B-0443. Now: every line of that dealer still open when the paper was scanned (30 days back; a line dropped as not supplied explains goods up to 7 days later; never one already come, ordered again, cancelled). Each pass judges the open alerts again and withdraws a false one with its reason (`pharm_alert.withdraw`).
Words: reception "PRETOL: box Darpan ko dikhaiye" + "Dikha diya"; Darpan "PRETOL: box check kijiye"; a Marg slip "X: shelf par M hai, Marg mein L — dekh kar bechiye".

**Proof.** `walk_s1413.py` 37/37; the old files 28 red; 25 mutants each red (`mutate_s1413.py`). Rehearsed on a made-up root.

Undo: `undo_s1413.sh`.
