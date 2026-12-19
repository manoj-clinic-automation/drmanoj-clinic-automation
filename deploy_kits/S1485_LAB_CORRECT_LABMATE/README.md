# S1485_LAB_CORRECT_LABMATE (NK Pathology, session 740, 19-Dec-2026) -- kit C of `S739_PATIENT_CARD_BUILD_PLAN`

- NEW `lab_correct.py`: where Labmate differs from reception (payment, discount, a balance written off, booking slip, IPD, receipt number), on top of the lab's page (`/finance/lab/pending`): left from earlier days first, then today's. A line goes by itself when
  Labmate is corrected and stays till then. "Labmate is right" sends it to reception (Correct our entry / Ours is right); an older payment or a balance received later goes to Dr Bhawna's You. One line on the morning list. Table `lab_fix` (bill, kind, both figures, times; no name).
- `lab_journey.py` 1119ab83: the matcher keeps the list every 2 minutes; the alerts "Entry differs" and "wrong entry" are no longer raised. `lab_staff_push.py` 4747f00a: one reminder from 8 pm to the lab staff while any is open.
- `lab_activity.py` 52573a40: a correction of the money the list asked for, and that put the bill right, is not red (a deleted bill always is). `lab_bhawna_more.py` 7ec71fc5: the Day check says what was still open at the day's end.
- `lab_journey_web.py` bf9811a4 (the old desk page without Differences), `lab_bhawna_pages.py` 7c3d590f, `lab_owner.py` 80f9a8b3 (their count), `lab_door.py` bd23cc3c (one MOUNTS line).

This changes S1461's rule: the lab staff see amounts, for these patients only (told to him 05:41, his "proceed" 05:45, 19-Dec). Never a DTH patient's money.
Walk `walk_s1485.py` 10 checks; 1291's W14 and 1446's K1 re-worded, 1399's count 30. Install: `bash install_S1485_LAB_CORRECT_LABMATE.sh` (DRY=1 writes nothing). Undo: `bash undo_s1485.sh`. No patient in this kit: every name and number is made up.
