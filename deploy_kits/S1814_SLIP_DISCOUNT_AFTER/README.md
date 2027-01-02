# S1814_SLIP_DISCOUNT_AFTER — the parent, S831, 2-Jan-2027 (D1799; the owner, 14:54 and 15:13 IST)

**A discount on a slip already saved.** On the slip desk, the slip's own *Correct* / *Theek karein* has *Discount* / *Chhoot* beside each X-ray or procedure line, and on an OPD slip. He or Shavez types the amount; slips of the last 7 days.

**Approval — the 28-Nov rule as it is.** The owner's own stands at once. Shavez's stands at once within his own limit (a consultation ₹300, an X-ray ₹100, a procedure ₹500, per line) and the owner's phone is told. Above it, it waits: a red *Discounts* button in the desk's *To settle* row, with OK and Refuse; both phones ring. The row says *waiting OK* or *refused* to every login; a refused one no longer lowers the slip's total. He can change or take off any; Shavez only his own of today that the owner has not answered.

**Refused in words:** a cancelled or refunded slip, a line with cash given back, a pay-later line, more than the rate, and an earlier day's line whose full money Docterz already carries (that is a refund).

**Files.** NEW `/root/finance/slip_discount.py` · `/root/finance/parchi_desk.py` 559a0773 → TO. No table of its own: `slip_adjust`'s rows, functions and audit. `desk_money.py` untouched. One restart: `clinic-finance`. `check: none — a page; what waits stands on his console and the desk`.
