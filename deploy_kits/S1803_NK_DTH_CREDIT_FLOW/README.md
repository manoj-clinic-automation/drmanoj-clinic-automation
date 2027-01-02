# S1803_NK_DTH_CREDIT_FLOW (NK Pathology, session 829, 02-Jan-2027)

Dr Manoj, 2-Jan: the DTH staff's entry is the best check; the lab staff at Labmate should resolve queries the same day; "first streamline ayushman and tpa flow with their discharge etc".

1. 'Correct in Labmate' (the lab's page) gets two more lines: the bill is under another company than the DTH entry; a DTH entry of three hours or more without a bill (one tap joins it to a
   bill whose IPD differs by one digit). They close by themselves when Labmate is put right, like the others. Bills of Rs 0 are left out.
2. The DTH entry asks once when an IPD changes its kind (paid to Ayushman or TPA, or back).
3. The DTH discharge tab lists the Ayushman / TPA admissions without a discharge; one tap puts the IPD in the form.

| file | from | to |
|---|---|---|
| finance/lab_dthfix.py | new | see TO_PINS.md5 |
| finance/lab_collect.py | 0ec4b09e (S1804) | |
| finance/lab_correct.py | af3dcfad | |
| finance/lab_dthdis.py | ea099f40 (S1801) | |

Found on the way: the matcher's cron (every 2 minutes) had not kept this list, flask being hidden from python -I; the list was fresh only when a page was opened. Put right in lab_correct.tick.

Not here: the amount against Labmate, balances, discounts, payment with the hospital's bill (next). Proof: walk_s1803 (10), the live files red; walk_s1643, walk_s1801, walk_s1802, walk_s1804 as before.
DUTY_MAP unchanged: NK's duties live in lab.db and none is in the map. Restarts clinic-finance once. Undo: `undo_s1803.sh`.
