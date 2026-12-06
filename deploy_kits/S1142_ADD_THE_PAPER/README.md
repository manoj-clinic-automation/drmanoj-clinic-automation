# S1142_ADD_THE_PAPER — Add the paper (the row stays open) · Add it here

Scan App, session 639, 06-Dec-2026. His words after S637's close (17:21–17:32 IST) and mock-up v2
(https://claude.ai/artifact/Hz1qWfDE6WDdjhTwH9ThB6), his "address this gap and then build it" 17:47 IST.

**What changes:**

- **On https://followup.dr-manoj.in/scanapp/renewals** every row gets **Add the paper** just before its **Done ✓**. It opens under the
  row: *Valid till (as on the paper)*, filled from the row and correctable · **Scan it now** · **Choose a file / photo** ·
  **Already scanned — pick it** (by its stamp, B-0412). The paper is kept with the row; the row stays open — nothing is renewed or
  closed. A corrected date changes the row's expiry in place, is kept in the new table `renewal_fix` (old date, new date, who, when),
  and the row's reminder cadence starts afresh; the 08:42 mail reads the corrected date.
- **On each vehicle's page** (e.g. https://followup.dr-manoj.in/scanapp/rm/vehicles/vento) each paper row on the list gets the same
  **Add the paper** beside its Done ✓; a paper **not on the Renewals list** gets **Add it here**: the vehicle and the paper filled in
  (from the vehicle's own record), he types *Valid till*, *Remind me before* (by rule: PUC 7 · insurance 30 · RC 45 days), and the
  paper now or later; Save puts the row on the list (group Vehicle; RC repeats in 15 years, the rest yearly) and it shows on the page.
- Done ✓ (a renewal) is unchanged. Owner: every row; manager: Clinic / NK Pathology / Civic rows, as before; Vehicle is the owner's.

**Files:** `/root/assetapp/renewals_one.py` 0fd49a34 (S1141; read WHOLE at S639) → f4ef5c61 · `/root/assetapp/rm.py` fabfa286 (S1131)
→ 35373600 (`TO_PINS.md5`). Counted edits (`make_s1142.py`): renewals_one.py N1 `init()` mounts the doors · N2 the block
(`block_s1142_renewals.py`); rm.py R1 the paper row's last cell asks renewals_one (the old cell stays as the fallback, drawn as before
when renewals_one is absent or errs) + the folded row + once the style and the pick list · R2 the note under the table. New table
`renewal_fix`. No data step; nothing of a scanned paper changes.

**Doors (login):** POST `/renewals/one/keep/<id>` · GET `/renewals/one/keep/<id>/scan` · POST `/renewals/one/vrow/<vehicle>`.

**Proof:** walk 19/19 on the real app (made-up rows dated 2031, a made-up scanned paper, made-up files), twice; control 14 red on the
live files (A0 · B1 · B2 · V07 · V08 green on both, by design); 5 mutants killed (no correction recorded · a doubled vehicle row · any
"back" · a manager adding a vehicle row · the cadence kept); the other kits' walks today = with the kit: S1130 20 · S1131 5 · S890
27/1 (B4, as before) · S1140 18 · S1141 10 · S1120 20 · S1124 17 · S1126 12; rehearsal on a made-up root (3 parts); the live shape at
[3/6] draws the Renewals list and every vehicle page on a COPY of the live database and does one Add the paper and one Add it here there.

**One server line:**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1142kit && \cp -rp /root/deploy/repo/deploy_kits/S1142_ADD_THE_PAPER /tmp/s1142kit && bash /tmp/s1142kit/install_S1142_ADD_THE_PAPER.sh`

**Undo:** `bash /tmp/s1142kit/undo_s1142.sh` — both files back from their `.bak_S1142_*`; papers already kept stay with their rows.
