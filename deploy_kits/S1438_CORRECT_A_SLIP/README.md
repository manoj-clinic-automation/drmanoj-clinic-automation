# S1438_CORRECT_A_SLIP (the parent, S727, 17-Dec-2026) -- a wrong slip is named, and any saved slip is corrected in its own row
The owner, 13:40: an X-ray slip of 16-Dec was written to the wrong patient; "on the slip desk, the flow is very cumbersome for its resolution and correction, even for me".
FINAL on the mock-up 14:27 (canvas 4e98a2c9). F-2275.
**What was wrong.** The desk could only renumber or remove a saved slip; the patient and the items could not be changed. The 8-second refresh redrew the list and wiped a
half-typed reason. The day check's "Remove duplicate" left the second slip empty, and the slip report then called that empty slip MATCHED.
**1 · The slip is named** (slip_correct.py, NEW; top of the slips desk): one patient with one slip too many for what Docterz billed, one patient billed with no slip. Pick the slip
and what was done, one tap. "Something else" opens the slip; "Both are right" is not asked again. 90 days read on a copy: it names 16-Dec and one more day (02-Oct), nothing else.
**2 · Correct / Theek karein** on every saved slip (parchi_desk.py): patient, X-ray / procedure lines, number, remove, in its own row. No reason to type for a correction.
The slip before and after is kept whole (slip_correction, audit_log); Undo puts it back. An open form is no longer wiped.
**3 · slip_log.py:** an empty slip is CHECK in the report; a link from "Needs a look" to that day's desk. **day_check.py:** a whole slip written twice, and a missing slip the desk can name, go to the desk.
**Refused:** a radd, money given back, an answer on "Slips not in Docterz", a slip older than a week, a line with an approved chhoot (staff), a slip changed meanwhile.
**4 · The two slips of 16-Dec** (correct_s1438.py, his word 13:53 and 14:27): 1737 to the patient it was for, Knee studies; 1739 keeps the other patient with the X-ray 1737 held. Through the same door, with Undo.
**Proof:** walk_s1438.py 55/55 with the old files as controls; the real 16-Dec on a copy: 1737, 1738, 1739 all matched, no flag; worked by taps at 360 px; rehearsed with Python 3.9.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1438_CORRECT_A_SLIP/install_S1438_CORRECT_A_SLIP.sh
