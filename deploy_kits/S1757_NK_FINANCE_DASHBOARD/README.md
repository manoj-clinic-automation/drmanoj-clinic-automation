# S1757_NK_FINANCE_DASHBOARD (NK Pathology, session 829, 30-Dec-2026)

**His words, 30-Dec-2026:** "give a proper finance dashboard in nk pathology revenue system"; 22:28 "I also need revenue versus expenses, one with current revenue calculation,
and one with the collection centres charges included in revenue"; 23:30, on the preview and the offer of the year's estimate and the UPI check, his login only: "Proceed".

**What it does:** `/finance/lab/month/dashboard`, English, his login only; the first tab of Monthly accounts and a button on his NK home. The month's net profit, final or not
final; work done, expenses, cash and UPI, what DTH paid; what is left to complete; profit by month; the year and its estimate; revenue and expenses in two views; where the work
came from and the money went; what is to come and to pay; UPI entered beside the bank's report. Reads only: every figure is the one its own page shows (the walk compares them).

**Made here, and said so on the page:** the year's estimate. Final months stand; the rest follow the same months of the last whole year in Labmate, scaled to this year; reagents at
this year's share of the work; other costs as in the last three final months; the range is a fifth more or less work in the days to come.

**Not built, for his later word:** entering what a centre is paid; the cash counted and handed over each day.

| file | from | to |
|---|---|---|
| finance/lab_dashboard.py | new | see TO_PINS.md5 |
| finance/lab_month.py | 3c46fdc0 | see TO_PINS.md5 |
| finance/lab_owner.py | b552f431 | see TO_PINS.md5 |

No staff duty is added or moved. No database row is written. Undo: `undo_s1757.sh`.
