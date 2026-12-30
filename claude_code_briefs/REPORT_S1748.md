# REPORT S1748_NK_OUTSIDE_LABS (NK Pathology, session 829, 30-Dec-2026)

**For the owner.** Live since 30-Dec 19:41 IST, on My revenue (NK Pathology) and on Net profit, NK Pathology section.
- The electrolyte machine, 50,000, counts in October as one line of its own.
- What outside labs charge for the tests we send is now deducted, month by month.
- Seven tests have no rate in the system. My revenue lists them with a box for each; a rate typed there counts in every month at once.

**His answers of 19:21 (decisions):** DTH's 40 % and the centres' 50 % are right. No staff member is paid for collecting samples apart from salary. NK paid for the electrolyte machine.

## For the chat
| file | from | to, read back on the box |
|---|---|---|
| /root/finance/expense_feed.py | 2e63907d112e5c3d258764ef61b2f591 | 8d62ae1e4bb8ba36f4ed85472abeefa0 |
| /root/finance/group_revenue.py | 1d32e790e6dc6cc162b7bc4f109eb7ef | 8b72a74e3d6085dfbc2af9f76df88d4e |
| /root/finance/lab_month.py | 1acaab0778b0b00e3c9899b03d7e7bb3 | 3c46fdc063fcfccd2baf8238519ab799 |
| /root/finance/lab_expense.py | 210419b1c67167771f97e34f067f7fb8 | 2aaa4abdb7bf7523dba16b2dc7d184d6 |

- Walk 18 of 18 green; control (the files before) 17 red. Rehearsal with a failing data step: red, all four files back byte-identically, NK's total as before.
- Reading after the install: 434 rows, no source failed. healthz 200. clinic-finance restarted once. The lock is released.
- Backups: finance.db.bak_S1748_20261230_194014 and .bak_S1748_<from8> beside each file. New table finance.db lab_outside_month.
- NK's expenses, Apr to Dec: 82,067 / 83,476 / 93,107 / 1,32,307 / 1,68,608 / 1,42,761 / 1,89,097 / 88,693 / 14,495 (Apr to Jun, Nov, Dec: supplier bills still missing).
- Outside labs, Apr to Dec: 3,760 / 1,200 / 2,200 / 2,685 / 10,225 / 6,730 / 3,350 / 2,150 / 2,780. Agilus's own bills in full, then the tests on no bill at the rate typed, else at Agilus's last bill.
- Without a rate, 74 tests: urine culture 58, pus culture 8, vaginal swab culture 4, one each of blood, sputum, synovial fluid culture and insulin (fasting).

**Not done, and why.** The centres' share on 18 patients' outside tests (Jul to Oct): his rule (S1518) is that a test that goes out is typed case by case, so it is left. The live pages were not opened with his
login; they were checked on a copy of the live data and by the live figures.
**Assumed.** Every culture is taken as sent to MDC, as the test master says; one done in our own lab or sent to Charak is not told apart before mid-December.
**DUTY_MAP.** No staff duty is added, moved or removed.
**To the parent.** expense_feed.py and group_revenue.py have new pins; one more source (lab_out) and one more line (outside).