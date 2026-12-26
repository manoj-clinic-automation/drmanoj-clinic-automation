# S1643_LAB_URINE_LATER (NK Pathology, session 783, 26-Dec-2026)

D1686 and `S771_DTH_URINE_LATER_PLAN.md` (his 06:51–07:12, 26-Dec): DTH admitted patients (IPD paid, Ayushman, TPA) have urine booked and
paid with the day's tests, but the sample often comes a day or two later and gets a new Lab No. The look-back (S1640) found 43 such cases
from 11-Jul-2023 to 25-Dec-2026. The later bill always carried other tests too, the kind changed in 14 of the 43, and the gap was never more
than 7 days.

- NEW `/root/finance/lab_urine_later.py` (NK's):
  - **Pending:** an indoor bill that books urine and has no urine values gets a row in lab.db table `lab_urine_wait`. It counts from the
    next day, or the same day once the bill's other values are in. Bookings from 23-Dec-2026 (setting `lab.urine.since`); the older ones
    are not pursued (his word 07:12).
  - **DTH staff** (`/finance/lab/dth`, the IPD tabs): "यूरिन बाकी" cards and one tap, "यूरिन सैंपल लिया". The tap uses today's entry of that
    IPD, or makes one exactly as the screen's own Save does, so the sample goes to NK in the usual batch. No money anywhere.
  - **Reception** (`/finance/lab/r?k=dth`): the same list. The "रास्ते में" card reads "+ Lab No. X (date) का यूरिन". When only reception
    enters it, the form asks once for that IPD: "क्या यह वही यूरिन है?" हाँ / नहीं. A "नहीं" keeps that day's bill from being linked by
    itself; Dr Bhawna decides on her page.
  - **The link** covers the urine line only: a later bill of the same IPD (any of the three kinds), within 7 days, after the booking-day
    bill, holding urine. The later bill is never a pending of its own.
  - **Money:** Labmate's bills stand as they are, so the urine is counted once, on the booking-day bill, wherever the lab's pages count a
    bill. If the later bill charges the urine again (its amount equals its tests with the urine at Labmate's own charges), it is shown as
    "charged twice — correct in Labmate". When this cannot be told, it shows "check".
  - **Never came:** after 3 days, one phone reminder goes to the DTH logins (07:00–21:59) and a line appears on Dr Bhawna's desk. After
    7 days it shows as "urine booked, not done".
  - **`/finance/lab/urine`** (Dr Bhawna and the owner, English): waiting · to check · done on a later Lab No. · not done, with Link /
    Not this / Close.
- `/root/finance/lab_door.py` 7b09ea92 -> TO: one MOUNTS line (after lab_month, before the button guard).
- crontab +1 line `# S1643_LAB_URINE_LATER`: every 5 minutes, `lab_urine_later.py tick`, ending with S1624's pulse mark.
- **Switches:** finance setting `lab.urine.on` ('0' = off: the pages as before and the tick idle); `/root/labdata/_off/URINE_OFF`
  (the tick only).
- **Not changed:** lab_collect.py, lab_journey_web.py, lab_journey.py, Labmate. No doctor check is built here (D1659); what to watch goes
  to the parent on the board.

**Proof:** walk_s1643 30/30 on made-up data. Control (the old lab_door) 29/30 red, the one green being "other pages answer as before".
mut_s1643 8/8. walk_s1619 (S1619's 91, carried with its `made/` and `book_since_s1617.py`) 91/91 on the new files as on the old, offline
on the 26-Dec bundle; the installer runs all of them again at [3/5], then the scan once on a copy of today's lab.db. Installer rehearsed
on a made-up root.

check: errors, crawl (the new page and its door), jobs (lab_urine_later.py's run mark).

Undo: `bash /root/deploy/repo/deploy_kits/S1643_LAB_URINE_LATER/undo_s1643.sh`
