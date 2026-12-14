# S1343_LAB_DAY_STATEMENT — NK Pathology, session 707, 14-Dec-2026

His FINAL 20:50 (canvas `8C3apYzdezXiisL4eMmk5S`, board 4 + 5). Needs S1342 installed first.

| file | from | to |
|---|---|---|
| `/root/finance/lab_journey_web.py` | 45e3b321 (S1342) | `GET /finance/lab/statement[?d=]` — the A4 black-and-white day statement, made by the server when opened (reception, Dr Bhawna, him): summary box · PS used / in hand / spoilt · sugar tests counted per PC (lab PC; DTH laptop from `dth/lab.db`, "not sending yet" until it does) · Labmate's day register line by line with DTH OPD / DTH IPD / AYUSHMAN / TPA tagged (Ayushman and TPA = DTH credit) and reception's entry matched with Labmate's receipt modes (✓ / CHECK) · previous balances received that day (S1342's payments by Date paid) · carried-over balances · signatures. `GET /finance/lab/sugar` — the sugar tests by name per PC, on screen only. The Balance tab's "Day statement — print A4" button. Modules v3 (`lab.day_statement`). |

Walk `walk_s1343` 9/9 (the old file 0/9). Earlier walks green on the new file (`walk_s1341`, `walk_s1342`: S1343 editions — the module list grows). Read only: one `lab_event` 'statement' per statement made. Labmate is never written.
