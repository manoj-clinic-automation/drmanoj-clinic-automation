# S1679_LAB_NO_FROM_LABMATE — NK Pathology, session 790, 26-Dec-2026

**What happened today (read from his login, 18:35).** Ranjit took a Dr Bhatia sample (slip 7532, ₹700 UPI) at 12:57. Labmate gave the patient
**Lab No. 9** at 15:06, with its Req. No. left empty. At 16:16 reception saved slip 7532 with the form's own "last + 1", which was **Lab No. 11**.
Labmate's No. 9 then read "not entered at reception" and reception's No. 11 read "Labmate में अभी नहीं". Then (18:43) reception's
"पक्का हटाएँ" on No. 11 did nothing: the refusal was written into the error box at the **top** of the page, out of sight. (No. 11 was
removed from his login at 18:4x.)

**His words, 18:40.** (1) The form fills in the Lab No. Labmate already gave, and asks when another number is typed: **YES**. (2) Reception enters
DTH samples every day: **YES**. (3) The urine-later alert stays as it is.

**What it does**
- **The fill** (`/root/finance/lab_labno.py`). As the slip or IPD is typed, or at once when the form opens with them filled,
  the form asks which Labmate bill of that day this patient already is. It checks the collector's entry (joined to a bill, or a centre's slip
  matched by centre and amount, the joiner's own rule), a bill whose Req. No. is the slip, or a DTH indoor bill of the IPD — only bills that
  no live entry claims. With one bill, its Lab No. goes in the box, unless reception typed one, with a line saying so. With two (an IPD's
  second sample), both numbers are named. The line also says when the slip is already on another entry ("पहले उसे हटाएँ").
- **The ask.** A Save with another Lab No. is answered once: "Labmate में ये मरीज़ Lab No. 9 है, 11 नहीं …". A second press saves it as typed
  and records `lab_event` `labno_other`.
- **Not held.** A centre's slip whose Labmate bill is already there is saved as ever, not put "on its way" (S1619's `centre_hold` is
  re-bound for that case only).
- **Refusals in sight.** On reception's page a button's refusal is also written under the button itself.
- **Today's not-entered** (`lab_missed_tap.py`). Today's page gets its own box, "आज की छूटी एंट्री", once a bill is 30 minutes old, with
  S1666's filled button. A collector's entry fills its own cash / UPI / balance.

**Files.** NEW `/root/finance/lab_labno.py` · `/root/finance/lab_missed_tap.py` 5106c90d → TO · `/root/finance/lab_door.py` 6c0cc487 → TO
(one MOUNTS line). GET `/finance/lab/labno` (reception logins, read only). No crontab line. No doctor check (D1659).
`check: none — one read-only door for reception's own form; the crawl and the login walk open the page`.

**Install:** `publish S1679_LAB_NO_FROM_LABMATE`. **Off at once:** `touch /root/labdata/_off/LABNO_OFF`. **Undo:** `bash undo_s1679.sh`.

**Proof:** walk_s1679 18/18 (the 26-Dec sequence, step by step, plus the page script run in node). The control on S1666's files is red 16/18.
mut_s1679 10/10. walk_s1666 24/24 and walk_s1643 30/30 pass on the new files. walk_s1619 matches the old files except N27, which is red by
design.
