# S1484_LAB_RECEIVE_AUTHORISE (NK Pathology, session 740, 19-Dec-2026) -- kit B of `S739_PATIENT_CARD_BUILD_PLAN`

- NEW `lab_pay.py`: `/finance/lab/r/pay` (reception): Receive payment for any patient, a full discount in Labmate included (F-2324): Cash, UPI, Paid by, Paid on. While Labmate shows a balance it is `lab_journey.bal_take`, as before;
  where Labmate shows none it is the same kind of row (`lab_bal` 'taken'), after one question, never above the whole bill, counted on its Paid on day and once when Labmate gets it too. Her own payment of the day can be taken back (Change).
- Authorise: a full discount of a patient who is not DTH (a part discount only with a slip) waits for him or Dr Bhawna: `lab_bal` kinds 'disc_ok' / 'disc_ok_x', the amount kept with it. On the card, on You, counted on both homes. Nobody else.
- `lab_card.py` 556772f4: the money line by our own payments, the Paid on day, Authorise. `lab_bhawna_pages.py` 57d9dd8f: the section on You, the day list's 'Full discount'. `lab_payfix.py` ffc706c0: such a payment can be put back.
  `lab_owner.py` b2001e76: his line of the count. `lab_door.py` 8976da5c: one MOUNTS line.

Walk `walk_s1484.py` 10 checks; 1483's one word and 1399's count of mounts (29) re-worded. Install: `bash install_S1484_LAB_RECEIVE_AUTHORISE.sh` (DRY=1 writes nothing). Undo: `bash undo_s1484.sh`.
No patient in this kit: every name and number is made up.
