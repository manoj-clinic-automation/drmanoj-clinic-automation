# S1806_NK_DTH_PAID_CASES (NK Pathology, session 829, 02-Jan-2027)

Dr Manoj, 2-Jan: paid patients are sometimes converted to Ayushman or TPA, have a balance or a discount, or pay with the hospital's discharge bill; "in staff friendly manner"; "All ok, proceed".

1. The DTH entry's money against Labmate, the same day, on the lab's list 'Correct in Labmate': amount with balance, discount, an OPD receipt number. 'Labmate is right' sends it to the DTH page
   ('लैब पूछ रही है'), where the staff correct their entry or say it stands. Closes by itself.
2. A balance can be marked as received with the hospital's discharge bill; no receipt number then.
3. On IPD paid: 'Paid मरीज़ Ayushman / TPA में बदल गया?' -- by IPD, each paid sample of 60 days with one tap. What the patient paid stays paid unless it was given back (asked). The lab is then asked to change
   the company in Labmate.
4. The morning list no longer asks a receipt number the DTH staff already wrote, or one that does not exist yet (a balance, a full discount, the hospital's bill).

| file | from | to |
|---|---|---|
| finance/lab_collect.py | fc5179f0 (S1803) | see TO_PINS.md5 |
| finance/lab_correct.py | f335a505 (S1803) | |
| finance/lab_dthfix.py | bca8767e (S1803) | |

Proof: walk_s1806 (11), the live files red; walks s1643, s1801, s1802, s1803, s1804 as before. DUTY_MAP unchanged (NK's duties live in lab.db, none is in the map). Restarts clinic-finance once. Undo: `undo_s1806.sh`.
