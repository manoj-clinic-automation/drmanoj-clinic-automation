# S1336_LAB_BALANCE_BACKLOG — NK Pathology, session 705, 14-Dec-2026

**His words 14:50** (hand-over was never recorded before; balances are cleared outside Labmate) **and 15:14** ("seems okay" + a PC version; every report till yesterday counted as given; the senior staff marks the ones not given; open some days).

| file | from | to |
|---|---|---|
| `/root/finance/lab_journey.py` | 0453461f (S1334) | TO_PINS — a balance taken here CLOSES the line; `bk_mark` (bk_paid · bk_owed [+ holder] · bk_waive → him + Dr Bhawna told), `report_kept`, `backlog()`; `_item` counts a printed report before `lab.backlog.cut` (default 2026-12-14) as given unless 'kept'; `_given`, `_bal_row` re-bound |
| `/root/finance/lab_journey_web.py` | 2afbd141 (S1334) | TO_PINS — `/finance/lab/backlog` 'पुराना बाकी' (a table on a PC, cards on a phone); a 'not to take' shows on the balances page with its Let go ready; links on the balances page and reception's बाकी पैसा |

Who opens the backlog page: `lab.backlog.logins` (written from `BACKLOG_LOGIN.txt` at install when it names a login), the desk logins and the owner; open until `lab.backlog.until` (default 2026-12-21), the owner always. Labmate never written.

Walk `walk_s1336` 12/12 (old files 2/12); `walk_s1334` (this kit's copy: B7 now expects the taken line CLOSED — his 14:50) 14/14; S1330 · S1329 · S1311 · S1304 · S1291 · S1293 · S1295 · S1297 · S1301 · S1302 · S1303 green on the new files.
