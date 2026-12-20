# S1518_LAB_COLLECTION_CHARGES (NK Pathology, session 747, 20-Dec-2026; his 19:30)

His word: the share goes to the **clinic, centre or hospital, not to the referring doctors**; what the staff get is their **collection charge**. After S1517.
- `lab_month.py` ff979c26 -> TO_PINS: `/finance/lab/month/charges` (each centre, each member of the staff; Excel) . `/charge?c=` (patient by patient: type the charge of a test that
  goes out, leave a patient out, change a figure; undone by one tap) . `/bill?c=` (the A4, made out to the centre, from NK Pathology) . `/collected` (who of the staff collected).
- Every patient of a centre is in its list, in three groups by where the sample was collected (his 19:45): AT THE CENTRE (a slip of its own book); AT OUR LAB (a slip of the
  counter: the test needs it, or the patient prefers it); NOT WRITTEN (no slip number, so he ticks many at once and taps which). A collection charge is worked out only on
  samples the centre collected; the others are listed with their net, without one.
- Our own tests: the per cent (50; each centre its own, from a month on) of the price the patient was BOOKED at (the LFT of 18:48), less the discount, never below 0. Sent out: typed.
- A centre's statement opens once its name is written in Settings. Both charges are taken off in My revenue and The year. The patients' list is never changed by them.
- A table of its own, `lab_month_line` (who, when), made at the first tap. Dr Bhawna, when he shows her the pages, sees and does not set.

Install (the box): in Termius `publish S1518`, after S1517. Undo: `bash undo_s1518.sh`. Every name and number in this kit is made up.
