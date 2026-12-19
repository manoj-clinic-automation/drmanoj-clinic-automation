# S1487_LAB_TYPED_VALUES (NK Pathology, session 740, 19-Dec-2026) -- kit D of `S739_PATIENT_CARD_BUILD_PLAN`

- `lab_reader.py` (`/root/labdata`) de9d69b8: the full copies' table Resultcomment is read too: the plain words of each typed letter, in lm_letter (source, id, refno, code, text). Only what changed is written; a fault there never holds up the bills. Once, at the first
  pass, the letters of the newest copy held. Labmate's small updates do not carry the letters: a value follows its report by up to about 15 minutes.
- NEW `lab_typed.py`: the patient's value out of the letter, one pattern a test, tied to the words before it; the range is the letter's own. Two figures, an empty form, unknown words: not read. A test read in fewer than 95 of 100 letters stays on paper.
  HbA1c, T3 T4 TSH, FT3 FT4 TSH, TSH, Vitamin D, Vitamin B12, CRP, RA factor, APTT (seconds), PT and INR, Beta HCG, prolactin, anti-CCP, dengue, Typhidot, Widal, VDRL, Mantoux, urine pregnancy.
- `lab_card.py` 048536f6: these values on the card in place of "On the printed report", red when out of range. `lab_door.py` 1b3ef296: one MOUNTS line.
- `lab_correct.py` 852a9e02 (S1485, seen on the live list at 10:50): a write-off is said alone, without "Labmate is right"; a balance received later stands against what Labmate still has due; a part payment waits till the bill is settled (Labmate's balance less our payment would else be taken off twice).

Not a critical value yet: Dr Bhawna first sees a week of them beside the paper. Walk `walk_s1487.py` 7 checks; 1399's count 31. Install: `bash install_S1487_LAB_TYPED_VALUES.sh` (DRY=1 writes nothing). Undo: `bash undo_s1487.sh`.
No patient in this kit: every letter, name and number is made up.
