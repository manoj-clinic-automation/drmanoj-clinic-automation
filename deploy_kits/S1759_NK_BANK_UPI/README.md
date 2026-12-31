# S1759_NK_BANK_UPI (NK Pathology, session 829, 31-Dec-2026)

**His words, 31-Dec-2026, 09:23:** "Update all our systems and records with this bank UPI".

**What it does.** A month's UPI on NK's pages is what the bank received, by the day the patient paid. What reception entered is never changed and stands beside it. Cash stays as entered.
- The bank's daily report (`upi_txn`, `upi_statement`; the parent's, read only) wins on every day it has. Without one, the day's total from the lab's account statement, in NK's own new
  table `lab_bank_day` (finance.db): 1-Apr to 30-Dec, 274 day totals, no name, reference or account number. The two agree on all 149 days both have.
- A day the bank has not reported yet counts as entered, and the page says so.
- `lab_month.whole()` gives `upi` (the bank's) and `upi_in` (entered). Pages: My revenue, The year and its Excel, The month's work, the dashboard; through the same sum the
  parent's Group revenue lab page and the console's month view. The parent's files are not touched.
- A payment reception entered on the bill's day and Labmate got on a later day was counted on both (3,360, 26 and 27-Dec). `lab_journey_web._late_lines` now counts it once, so the
  day statement is right too. Every other late payment stays (the walk compares all 274 days).

| file | from | to |
|---|---|---|
| finance/lab_bankupi.py | new | see TO_PINS.md5 |
| finance/lab_month.py | 0f05408a | see TO_PINS.md5 |
| finance/lab_dashboard.py | bea03340 | see TO_PINS.md5 |
| finance/lab_journey_web.py | 54da6f2d | see TO_PINS.md5 |

Data: `lab_bank_day` made and filled in finance.db. No staff duty is added or moved. Undo: `undo_s1759.sh` (the table stays; nothing reads it then).
