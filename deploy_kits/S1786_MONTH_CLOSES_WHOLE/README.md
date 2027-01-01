# S1786_MONTH_CLOSES_WHOLE — a month of the revenue page closes only once its last day is in (Sanjeevni S830, 01-Jan-2027; F-2567)

* **The fault:** the nightly of 1-Jan 02:50 closed December for good; Marg's report of 31-Dec comes the next morning (09:37). December stood at 30-Dec.
* **The rule now:** a month that has ended stays open, figured again each night, until a sale of a later month is in; then it closes and never moves.
* **Data step:** December is opened again (`reopen --month 2026-12`, only because a later sale of it is known) and figured at once with 31-Dec. No other month moves.
`/root/finance/sanjeevni_revenue.py`. `walk_s1786.py` 7/7 on made-up sales, the control red; rehearsed on the night's database.
Undo: `undo_s1786.sh` (the file only).

check: https://followup.dr-manoj.in/finance/sanjeevni/revenue?m=2026-12
