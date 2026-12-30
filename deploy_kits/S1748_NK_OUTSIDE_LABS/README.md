# S1748_NK_OUTSIDE_LABS (NK Pathology, session 829, 30-Dec-2026; D1768)

**Why (the owner, 30-Dec-2026, 19:21):** DTH's 40 % and the centres' 50 % are right; no staff member is paid for collecting; NK paid for the electrolyte machine. The outside
labs' rates are largely in the system; where one is missing, a way to add it.

**What it does**
- October carries "Machine bought, one time" 50,000 in NK's own expenses (it stood apart as the DTH lab's).
- A new line "Tests sent to outside labs", every month: all of Agilus's own bills (agilus_line), then each test Labmate has as sent out that is on no bill, at its rate:
  the cost typed in the test master, else what Agilus last billed for it. A bill's line and a test are one within ten days. DTH's patients are in it.
- A test without a rate is counted by number and named; the month says incomplete. My revenue has a box for each; Save keeps it in the test master (lab_master.save).
- A bill of MDC or Charak scanned in the pathology lane takes the place of the rates of that lab's tests in its month.

**Left as it is:** the centres' share on tests that go out (his rule of S1518: typed case by case). Every culture is taken as sent to MDC, as the test master says.

| file | from | to |
|---|---|---|
| finance/expense_feed.py | 2e63907d | see TO_PINS.md5 |
| finance/group_revenue.py | 1d32e790 | see TO_PINS.md5 |
| finance/lab_month.py | 1acaab07 | see TO_PINS.md5 |
| finance/lab_expense.py | 210419b1 | see TO_PINS.md5 |

New table `lab_outside_month` in finance.db (rewritten by each reading). Undo: `undo_s1748.sh`.