# S1483_LAB_PATIENT_CARD (NK Pathology, session 740, 19-Dec-2026) -- kit A of `S739_PATIENT_CARD_BUILD_PLAN`

- NEW `lab_card.py`: the patient's card (it was in `lab_bhawna_pages.py`), as drawn, FINAL 05:45 19-Dec. One box: where the report is, PS Yes / PS No, the money line (amount, Discount, Paid, Balance), how and when it was paid.
  Which result lines are asked is learned from the printed reports of 90 days, by code (F-2325); words judged (F-2327); a differential count only when complete (F-2326); the discount and each payment in What happened (F-2328).
- NEW `lab_call.py`: `/finance/lab/calls` (him only): the three numbers, finance settings `lab.call.sukhveer`, `.reception`, `.bhawna`; the buttons stand only where the number is there. No number in this kit.
- `lab_bhawna_pages.py` 01bed939 -> TO: the old card out; the day list says tests complete of tests booked. `lab_slip.py` 1dbdb03c -> TO: the card draws its own slip line. `lab_door.py` 013ee8d0 -> TO: one MOUNTS line.

Walk `walk_s1483.py` 11 checks; 1443's and 1454's are re-worded where the card's words changed, 1399's counts 28 mounts. Install: `bash install_S1483_LAB_PATIENT_CARD.sh` (DRY=1 writes nothing). Undo: `bash undo_s1483.sh`.
No patient in this kit: every name and number is made up.
