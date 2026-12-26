# S1685_LAB_NEXT_NK_SLIP — NK Pathology, session 798, 26-Dec-2026

**His word 21:21:** "the reception NK book, which is used strictly in order: the next number build up, and leave all others for now."
(Read from his login 21:1x: Lab counter slips 8405–8407 on 25-Dec and 8408–8412 on 26-Dec, one after another; the book registered is 8401–8500 since 24-Dec.)

**What changes.** Reception's form (`https://followup.dr-manoj.in/finance/lab/r`, the Lab / Centre tab, today, opened plain) gets its empty **Booking slip no.** box filled with the next number of NK's own counter book, with the line "NK की अगली स्लिप · बदल सकते हैं". Next = the highest number of that book used so far (reception's live entries, Labmate's Req. No., the slips written cancelled — the Slip books page's own sources) + 1; the book's first number when none is used. Past the book's last number nothing is filled and the line says the book is full ("नई बुक Slip books में लिखें"). Tapping the box selects the number, so typing another replaces it — a centre's slip is typed over as before.

**Not changed:** centres' books, DTH, the yesterday page, any form opened from a link that fills it (missed-entry buttons, on-its-way arrivals, home bookings).

**Files** (`/root/finance`): NEW `lab_slipnext.py` · `lab_door.py` 685db69f → TO_PINS (one MOUNTS line after S1679). No table, no setting, no crontab line. Reads lab.db only. Restarts clinic-finance. Off without a restart: `touch /root/labdata/_off/SLIPNEXT_OFF`.

**Proof (offline, made-up data, run at S798 in the device VM, node absent):**
- `walk_s1685` WALK 12/12, CONTROL (was/lab_door.py, no mount) red, MUTANTS 8/8 red.
- On the new files: walk_s1679 18/18 · walk_s1666 24/24 · walk_s1643 30/30 · walk_s1683 10/10 · walk_s1567 12/12 · walk_s1569 9/9; walk_s1482 12/13 (A1, the same red on the live files).
- Installer rehearsed on a box-shaped root (service, health and doors stubbed): DRY green, nothing written · install green, both files at their TO pins · again: ALREADY INSTALLED · undo: lab_door.py back to 685db69f, lab_slipnext.py taken off · lab_slip.py drifted: STOP at [2/5] · a stranger lab_slipnext.py: STOP at [2/5] · forced red at [4/5]: put back. The lock released and the scratch folder removed every time.

**Install:** after his publish, `publish S1685_LAB_NEXT_NK_SLIP` (Termius), or on the server:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1685_LAB_NEXT_NK_SLIP/install_S1685_LAB_NEXT_NK_SLIP.sh`
**Undo:** `bash deploy_kits/S1685_LAB_NEXT_NK_SLIP/undo_s1685.sh`
**check:** none — no new door or job; the filled box is read back from his login after the install.
