# S1645_DOCTOR_SLIPS_ROAD — the parent, S781, 26-Dec-2026 (his "proceed", 07:49)

`/root/finance/doctor_core.py` 63e95c2a (S1637) → see TO_PINS: two more read-only checks on the Doctor card.

| check | what it watches | severity |
|---|---|---|
| `slips-book` ("The parchi books") | after S1644's book key: every live parchi has its book; the book in use has its book row, the same range, is open, and is the only open book of its series; no number twice inside one book; the book in use not written to its last number | no book / pointer / two open: S2 · twice: S1 · run out: S3 with the parchi desk's address (Shavez sets the new book) |
| `road` ("The money road's copy") | `code_bundle.log` after the night's bundle: S1638's money-road sibling shipped, or its WARNING line; a bundle from 27-Dec with no S1638 line at all | S3 |

Counts and book numbers only; no clinic ID, name or phone; numbers of 6+ digits masked in a log line. No crontab change (the doctor's own 15-minute run reads them). Its installer's `allgreen()` treats a walk with no RESULT line as red (the S1638/S1639 template counted it green — an F at the S781 close).

Walk `walk_s1645.py` 16/16 on a copy of finance.db (made-up faults one at a time) and made-up logs; control (the live file) red; S1637 16/16 · S1636 16/16 · S1632 20/20 · S1627 43/43 · S1623 22/22 = live. check: slips-book, road.

Install: `publish S1645`, or after the double-click of `PUBLISH_ALL.bat`:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1645_DOCTOR_SLIPS_ROAD/install_S1645_DOCTOR_SLIPS_ROAD.sh`
