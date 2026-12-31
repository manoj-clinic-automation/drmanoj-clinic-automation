# S1760_NK_DTH_MONEY (NK Pathology, session 829, 31-Dec-2026)

**His words, 31-Dec-2026:** "What matters is what amount we received in our bank and what TDS was deposited"; the eight months' figures; "nk cash, nk upi, nk total, collection centre, dth
payment, dth tds, salary, total of upi + dth payment + dth tds, net cash after salary and collection centre ... monthly with running totals of the work done till now as a part of the
dashboard and as an Excel sheet"; "From dashboard, I should be able to download this as an Excel sheet for the entire financial year."

**What it does**
- What DTH paid and its TDS, one row for a month of WORK (DTH pays the month after), in NK's own table `lab_dth_month` (lab.db); every change kept in `lab_dth_month_log`. He enters and
  corrects it on the dashboard ("Enter or correct what DTH paid"). A TDS that is not 10% of the whole is pointed out.
- The dashboard: his nine columns, each month or as a running total. `/finance/lab/month/dashboard/year.xlsx`: the same for April to March, with working formulas; the months to come are
  empty and in no total; a second sheet has the UPI entered beside the bank's.
- `lab_month.dth_paid()` takes his figure before the closed statements, so My revenue, The year, the dashboard's tile and the parent's Group revenue lab page show it. It is never added to
  the work done or the profit; TDS is not an expense. Shavez's statements (Ayushman, TPA) are not touched.
- A salary not made yet = the last one made (in a running month for the days gone), marked as an estimate.

| file | from | to |
|---|---|---|
| finance/lab_dthmoney.py | new | see TO_PINS.md5 |
| finance/lab_month.py | 292d15f4 | see TO_PINS.md5 |
| finance/lab_dashboard.py | 5fb88e21 | see TO_PINS.md5 |

His login only. No staff duty is added or moved. Needs S1759. Undo: `undo_s1760.sh` (the tables stay; nothing reads them then).
