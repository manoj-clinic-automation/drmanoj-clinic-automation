# S1050_FULL_MOBILE — kit S1050 · 01-Dec-2026 · the parent's session 588 · his 17:53 IST ("full mobile numbers reach the server, as the follow-up tracker now lives on the server itself")

**What it does:** the follow-up tracker (on the server since S895) builds the patient workbook the server's patient list is filled
from. It sent only a fingerprint and the last four digits — a rule written before his 31-Aug ruling (D356) that the full number is
kept. The receiving side (`finance_patient_sync.py`) already stores a `mobile` column in `patient_ref`. Now the workbook carries the
full ten-digit number in that column, beside the fingerprint and the last four (still the matching keys). Check karein, the patient
search and every page that reads `patient_ref.mobile` then show the full number.

**File:** `/root/followup_tracker/push_patient_join.py` 7d3d9ef3 → `TO_PINS.md5` (four exact edits; `make_s1050.py` remakes it from the
live bytes). After placing: the workbook pushed once and the server's sync run once (counts only), unless the tracker is switched off.

**Proof:** `walk_s1050.py` (8 checks, made-up patients and numbers on a copy of the database, through the server's own sync); the
control (the live file) RED at M01; `rehearse_s1050.sh` on a made-up root.

**One line** (after his publish):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1050kit && \cp -rp /root/deploy/repo/deploy_kits/S1050_FULL_MOBILE /tmp/s1050kit && bash /tmp/s1050kit/install_S1050_FULL_MOBILE.sh`
**Undo:** `bash /tmp/s1050kit/undo_s1050.sh` (the next tracker pass sends the workbook without the full number again).
