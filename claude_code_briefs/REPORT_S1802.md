# REPORT S1802_NK_DTH_AMOUNT (NK Pathology, session 829, 02-Jan-2027)

- The DTH entry for paid patients (OPD and IPD paid) now has the receipt number and the amount. OPD had only the receipt number before; IPD paid had neither.
- If either is left empty it asks once; a second Save keeps the entry. A receipt number already on another patient is asked about too.
- Ayushman, TPA and NK's own patients are unchanged. Live since 09:48 IST, 2 Jan.

For the chat
- finance/lab_collect.py 2f8dff00 -> bdcbecca, read back on the box. New column lab_collect.amt, added by the page itself on first use.
- walk_s1802 7/7 on made-up data; control: the same walk on the old file, 7 red. walk_s1643 30/30 and walk_s1801 16/16 as before.
- Backups: finance.db.bak_S1802_20270102_094806, lab.db.bak_S1802_20270102_094806, lab_collect.py.bak_S1802_2f8dff00. Restarted clinic-finance; healthz 200; lock released.
- Not done: not opened on a staff phone. walk_s1696 (NK's own patients on the same page) cannot run on today's file layout, with the old file either; the tile's form is covered by r01 only.
- Nothing compares the amount with Labmate yet; that is the next work.