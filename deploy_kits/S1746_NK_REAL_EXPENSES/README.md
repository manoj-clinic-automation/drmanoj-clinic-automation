# S1746_NK_REAL_EXPENSES (NK Pathology, session 829, 30-Dec-2026; D1768)

**Why (the owner, 30-Dec-2026):** reagents on the Net profit page were a fixed 53,700; they should be the scanned NK bills, on NK's revenue page too, from the one
expense table. Bills still missing come soon. A miscellaneous section filled by hand. The work done is one figure; DTH's payment (the previous month's cash cases,
and the Ayushman and TPA cases it has paid) is another. Net profit = work done less the same month's expenses ("Your plan is ok, go ahead").

**What it does**
- `lab_expense.py` (new): reads the Scan App's pathology lane read-only, sorts each bill (reagents, advertisements, waste, AMC, machine, other), says when a month is
  not complete (a supplier of nearly every month has no bill, or a paper has no amount), and checks the lane's total against the Scan App's own.
- `expense_feed.py`: sources `lab_bills` and `lab_misc`; basis `part` = counted, not whole yet. No reagent bill at all = no figure, never 0.
- `lab_month.py`: My revenue gets sections 4 expenses (Net profit's own lines) with the typed miscellaneous, 5 net profit, 6 what DTH paid and still owes.
- `group_revenue.py`: the "incomplete" mark, the lab's revenue named as work done, DTH's payment shown and not added; the lab board's collection basis takes DTH's
  payment, no longer the work done for it.

**Left out of reagents, counted elsewhere:** waste (its own line), the Mini VIDAS AMC (spread over the year), the electrolyte machine (the DTH lab's, kept apart).

| file | from | to |
|---|---|---|
| finance/expense_feed.py | ac1fd3a3 | see TO_PINS.md5 |
| finance/group_revenue.py | 8cb20957 | see TO_PINS.md5 |
| finance/lab_month.py | c9a23030 | see TO_PINS.md5 |
| finance/lab_expense.py | absent | see TO_PINS.md5 |

New table `lab_expense_entry` in finance.db. Undo: `undo_s1746.sh` (what was typed is kept).