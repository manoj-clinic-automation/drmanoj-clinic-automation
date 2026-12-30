# REPORT S1757_NK_FINANCE_DASHBOARD (NK Pathology, session 829, 30-Dec-2026)

**For the owner**
- NK Pathology has a finance dashboard, for your login only: the first tab of Monthly accounts, and a "Finance dashboard" button on your NK home. Live since 23:39 IST.
- First screen: the month's net profit (final or not final), work done, expenses, cash and UPI, what DTH paid, and what is left to complete.
- Below: profit by month, the year and its estimate, revenue and expenses in two views (centres' charges taken off, or included), where the work came from, where the money went,
  what is to come and to pay, and the UPI entered beside the bank's report.
- It only reads. Every figure is the one its own page shows.

**For the chat**

| live file | from | to (read back on the box) |
|---|---|---|
| /root/finance/lab_dashboard.py | new | bea033408090ed3cb7f1e18829048176 |
| /root/finance/lab_month.py | 3c46fdc063fcfccd2baf8238519ab799 | 0f05408a4eb50271e159b4a4afddc705 |
| /root/finance/lab_owner.py | b552f4313dc4ca1c5b32ddd9d20feb52 | ec5df2d8d8f9de766f1046ca3e873229 |

- Walk 19/19 on copies of the live databases; the control (the files before the kit) 19 red. It compares each figure with Net profit, My revenue, DTH's list, the balances and the
  bank's rows, and checks that any other login gets 403 and no tab.
- Rehearsed on a made-up root: a forced red after placing put every file back by itself; a full pass; the undo.
- Installed 23:39 IST; clinic-finance restarted; healthz 200; the page answers 302 to a visitor; no traceback in the log. Not opened with the owner's own login.
- Backups: finance.db.bak_S1757_20261230_233924, lab.db.bak_S1757_20261230_233924, lab_month.py.bak_S1757_3c46fdc0, lab_owner.py.bak_S1757_b552f431. No row was written.
- The year's estimate is the only figure made here: about 24.3 lakh (22.9 to 25.8). The hand estimate given earlier was 24.2. The rule is in the README and in words on the page.
- UPI beside the bank: June 25,604 less in the bank over 22 days, July to September more in the bank. The cause was not looked into; the page links to the days.
- No duty was added or moved, so DUTY_MAP is unchanged.

**Not built, waiting for his word:** a place to enter what a centre is paid (only Saran has one), and the cash counted and handed over each day.
