# S1666_LAB_MISSED_ENTRY_TAP — NK Pathology, session 790, 26-Dec-2026

**His word (14:24):** reception sees "3 entries not done" for yesterday; they open it and see the day's list, but there is no way to enter them.

**What was wrong (read live from his login, 14:2x).** Yesterday's Lab Nos. 1, 2, 3 were DTH samples (DTH OPD slip 7786, IPD 4372, IPD 6252)
that Sandeep took, never entered at reception. Every link to them ("Enter now" on the report, "कल की एंट्री में डालें" in reception's box,
the phone message) opened `/finance/lab/r?din=kal` on the **Lab / Centre** tab with the **next** Lab No. filled. The three cards there say
only "रिसेप्शन पर नहीं लिखा" and have no button. Reception had to know to press DTH → IPD paid and type the Lab No. and IPD by hand; nothing said so.

**The repair.** Each missed entry gets its own button, which opens reception's form on the right tab for that day — Lab / DTH OPD / IPD paid /
Ayushman / TPA — with the Lab No. and the IPD or slip (and receipt, and a Lab bill's cash) filled from Labmate's bill and the collector's entry.
Reception looks and presses **Save**: the same Save as ever (a Lab No. already entered is refused there). Where Labmate says only "DTH" for an
indoor bill, the form opens on IPD paid and says "Ayushman या TPA हो तो ऊपर वो बटन दबाएँ — भरा हुआ रहेगा" (the fill follows the tab).

| page | what changes |
|---|---|
| `/finance/lab/r` (today) | reception's box "कल की छूटी एंट्री · N" — one row a patient, each with **एंट्री करें** |
| `/finance/lab/r?din=kal` | the same box at the top of yesterday's page (S1605 kept it off this page; walk_s1619's N27 tested that — now red by design) |
| `/finance/lab/r?…&pl=N&pk=…` | the form filled; once entered, "✓ कल का Lab No. N — इसकी एंट्री हो चुकी है" instead |
| `/finance/lab/check/report` | under "Not entered at reception", one **Enter Lab N · IPD/Slip …** button a patient (yesterday's report; reception logins only) |

**Files.** NEW `/root/finance/lab_missed_tap.py` · `/root/finance/lab_door.py` f83380a0 → TO (one MOUNTS line, after S1605 and S1643).
`lab_day_report.py` (rec_box re-bound at mount), `lab_journey_web.py`, `lab_collect.py`, `lab_journey.py`, Labmate: **not changed**. Reads lab.db only.
No crontab line. No doctor check built (D1659). `check: none — no new door, no job; the pages are the lab's own and the crawl already opens them`.

**Install:** `publish S1666_LAB_MISSED_ENTRY_TAP` (phone), or after the PC publish:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1666_LAB_MISSED_ENTRY_TAP/install_S1666_LAB_MISSED_ENTRY_TAP.sh`

**Proof at [3/5]:** walk_s1666 24/24 (made-up lab.db in Labmate's shape, the 25-Dec live shape: DTH OPD, DTH IPD with Sandeep's entry, DTH IPD
without, a Lab counter bill with cash, Ayushman, one entered, a TEST patient), control (the old lab_door) 15 red, mut_s1666 8/8; walk_s1643 30/30
on the new files; walk_s1619 the same as on the old files but N27 (by design); yesterday's list read once on a COPY of today's lab.db (Lab Nos.,
tabs, IPD last 4 only).

**Off at once:** `touch /root/labdata/_off/MISSED_TAP_OFF` (the pages exactly as before). **Undo:** `bash undo_s1666.sh`.
