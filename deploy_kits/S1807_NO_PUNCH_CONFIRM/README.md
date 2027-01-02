# S1807_NO_PUNCH_CONFIRM — the parent, S831, 2-Jan-2027 (D1797; the owner's "Build", 10:50 IST)

**Every staff member answers the whole list of days without a punch.** Under the *No Punch* button on his home (and on `https://followup.dr-manoj.in/register/me`): a Hindi line says what a tap does; a tap still sends a request for a day he worked; the green button, pressed twice, says he did not work on the days left. The button then reads *No Punch ✓*. *Badalna hai* takes the word back until the month's attendance is approved.

**The owner** sees it in step 1 of `https://followup.dr-manoj.in/register/salary`: staff, no-punch days, says worked, other days, confirmed absent or not yet. It never holds his approval.

**Rules.** The word is the staff's own, kept in the new table `no_punch_confirm` (who, when, which days; taken back = `undone_at`, never deleted) and in `audit_log`. No day, minute or rupee is read from it. It stands only while it covers every day still without a request; a day it does not know asks again. Someone with no such day is not asked.

**Files.** `/root/staff_register/no_punch.py` 3f1e2a26 → af6d4890 · `/root/staff_register/salary_month.py` 3e7e0f46 → 35b8c5a2. One restart: `staff-register`.
