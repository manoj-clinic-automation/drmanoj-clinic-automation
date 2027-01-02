# S1802_NK_DTH_AMOUNT (NK Pathology, session 829, 02-Jan-2027)

Dr Manoj, 2-Jan: "In the DTH module, in the paid payment section, add the amount field if not present first." OPD had the receipt number only, IPD paid neither.
Both now have the receipt number and the amount. Left empty, it asks once and the second Save keeps the entry (the money may come later). A receipt number already
on another patient is asked about too. Kept in lab_collect.receipt_no and a new column lab_collect.amt; Ayushman, TPA and NK's own patients are unchanged.

| file | from | to |
|---|---|---|
| finance/lab_collect.py | 2f8dff00 | see TO_PINS.md5 |

Proof: walk_s1802 (7), the live file red; walk_s1643 and walk_s1801 as before. No duty added (the same entry). Restarts clinic-finance once. Undo: `undo_s1802.sh`.
