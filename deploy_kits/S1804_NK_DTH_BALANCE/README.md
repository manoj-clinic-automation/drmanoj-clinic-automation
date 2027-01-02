# S1804_NK_DTH_BALANCE (NK Pathology, session 829, 02-Jan-2027)

Dr Manoj, 2-Jan: "The DTH paid patients balance and discount option should be there." On S1802's paid entry (OPD, IPD paid): Amount, Balance and Discount side by side; the last two only when there
are any. 'Balance' lines stand below the form till received: receipt number, amount, and a discount on it; in parts if need be; the one who entered it can undo it the same day.
Kept in lab_collect.dbal, lab_collect.ddisc and a new table lab_dth_rcv. Ayushman, TPA and NK's own patients are unchanged. Nothing compares these with Labmate yet.

| file | from | to |
|---|---|---|
| finance/lab_collect.py | bdcbecca (S1802) | see TO_PINS.md5 |

Proof: walk_s1804 (9), the live file red; walk_s1643, walk_s1801, walk_s1802 as before. Restarts clinic-finance once. Undo: `undo_s1804.sh`.
