# REPORT S1804_NK_DTH_BALANCE (NK Pathology, session 829, 02-Jan-2027)

- The DTH paid entry (OPD, IPD paid) now has Balance and Discount beside the Amount.
- A balance stays in a list, 'बाकी पैसा', below the form until it is received: receipt number, amount, and a discount if given. It can come in parts.
- Live since 09:59 IST, 2 Jan. Ayushman, TPA and NK's own patients are unchanged.

For the chat
- finance/lab_collect.py bdcbecca -> 0ec4b09e, read back. New columns lab_collect.dbal, ddisc; new table lab_dth_rcv.
- walk_s1804 9/9; control: the old file 9 red. walk_s1643 30/30, walk_s1801 16/16, walk_s1802 7/7 as before. Pages opened on a copy of the live data as 8 logins.
- Backups: finance.db and lab.db .bak_S1804_20270102_095850, lab_collect.py.bak_S1804_bdcbecca. Restarted clinic-finance; healthz 200; lock released.
- Not done: no staff phone tested. The amounts, balances and discounts are not compared with Labmate yet; conversions and payment with the hospital's bill are still to come.
- S1803_NK_DTH_CREDIT_FLOW is built, rehearsed on top of this file, and NOT installed: it waits for Dr Manoj's word.