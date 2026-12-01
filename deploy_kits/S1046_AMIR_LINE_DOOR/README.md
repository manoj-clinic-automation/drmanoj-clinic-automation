# S1046_AMIR_LINE_DOOR — Amir's Aaj ka kaam line reads from his own door (01-Dec-2026, Sanjeevni session 585)

**Found on the live read after S1045 (14:5x IST, built-in browser, Amir's login):** Amir's login has no Purchase orders unit, so
`/finance/porders/bws/api/line` sends him to the portal page. S1044's green line on his Aaj ka kaam fetched that door, so it would read as a
door that failed. S1044's walk called the function, not the door — the gap.

**This kit:** one block at the end of `amir_day.py` — `GET /finance/amir/api/bws_line`, behind Amir's own unit, returns
`purchase_statement.s1041_line` for his login (zeros for anyone not on `bws.amir_logins`, 401 when signed out). `aaj_duties.json`
(the parent's file, PLANNED on the board): `amir.bws_status` reads that door. Reception's and Darpan's lines are unchanged.

Files: `/root/finance/amir_day.py` 4a5d1360 → 878bf801 · `/root/finance/aaj_duties.json` 1da70d11 → bae92eed.
Reads: purchase_statement.py (S1045 TO) · aaj_kaam.py cd232b1c. Database: nothing written. Restart: clinic-finance.
Walk 5/5 through the real door on a test app; control red on the live files. Undo: `undo_s1046.sh`.
