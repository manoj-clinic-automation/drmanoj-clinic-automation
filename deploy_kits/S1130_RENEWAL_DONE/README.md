# S1130_RENEWAL_DONE — Done ✓ on the Renewals list (V4a)

Scan App, session 631, 06-Dec-2026. V4a of `S624_VEHICLES_RENEWALS_PLAN` — board 4 of the FINAL mock-up v2
(https://claude.ai/artifact/JufALunn6HpgBJJq5Jrqi7), his "go" 13:02 IST.

**What changes, on https://followup.dr-manoj.in/scanapp/renewals:** every row of "Licences, documents and subscriptions" gets a
**Done ✓** button (filled on an overdue row). It opens under the row: *Renewed — new expiry* (one cycle on filled in) · *Renewed —
paper to come* · *Not renewing — close it*; *Paid (optional)*; *The paper*: Scan it now (the scan app's own scanner) · Choose a file /
photo · Already scanned — pick it (by its stamp, B-0412, from a list of the last 200 scanned papers) · Paper to come. Save closes the
old row (kept as history) and opens the next one through `renew_item` — exactly what "Mark renewed" did (that door stays; nothing
else used it on the page). "Not renewing" closes the row with nothing after it; on a row a repeating R&M job keeps it is refused (the
repeat comes off the job card). A renewal whose paper has not come keeps one quiet "Paper to come (N)" line above the list — Scan it
now · Choose a file / pick — until the paper is kept. A row with a paper shows "· paper" (a file opens; a picked scan opens its page).
The morning mail's last line says "tap Done ✓" (the table is V5). Owner: every group; manager: Clinic / NK Pathology / Civic, as before.

**File:** `/root/assetapp/renewals_one.py` a0b155f1 (S890; read WHOLE at S631) → `ff3a02f1` (`TO_PINS.md5`). Seven counted edits
(`make_s1130.py`): the two new tables in DDL and TABLES; each row drawn by `_s1130_row`; the "Paper to come" line + pick list; the
mail's word; `init()` mounts four doors; the block (`block_s1130.py`). New tables `renewal_done` (each Done: how, the new row, the
new date, Paid) and `renewal_paper` (a file of its own under `uploads/renewals/`, or a scanned paper's id + created_at). Nothing of a
scanned paper changes; no lane, desk, pack or Sanjeevni reader touches these tables.

**Doors (login):** POST `/renewals/one/done/<id>` · GET `/renewals/one/paper/<id>/scan` · POST `/renewals/one/paper/<id>/add` ·
GET `/renewals/one/paperfile/<paper id>`.

**Readers of `renewal_item`, walked (Rule 0):** S890's own walk 27/28 — its ONE red is B4, which looks for the words "Mark renewed"
(now Done ✓); with B4 reading "Done ✓" it is 28/28 · S1068 (R&M upkeep rides `add_item` / `renew_item`; a person's Done on its row is
followed, as Mark renewed was) 20/20 · S1120 vehicles (papers read by words + kind) 20/20 · S1124 17/17 · S1126 12/12 · S1059 55/55 ·
S1077 18/18. The parent's health page reads `/root/finance/renewals_state.json`, written after every Done (walked: D11). The Janitor's
`api/due` drops a renewed row (D2).

**Proof:** walk 20/20 on the real app (made-up rows dated 2031, a made-up scanned paper, made-up files), twice; control 17 red on the
live file (A0 · D13 · D14 green on both, by design); 3 mutants killed (the rm refusal, the after-the-old-date rule, the papers-to-come
test); rehearsal 11/11 on a made-up root (3 parts); the live shape at [3/6] draws the page and does ONE Done on a COPY of the live
database.

**The desk's "this looks like the X renewal" line and the vehicle pages' paper link are V4b.**

**One server line:**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1130kit && \cp -rp /root/deploy/repo/deploy_kits/S1130_RENEWAL_DONE /tmp/s1130kit && bash /tmp/s1130kit/install_S1130_RENEWAL_DONE.sh`

**Undo:** `bash /tmp/s1130kit/undo_s1130.sh` — renewals_one.py back from `renewals_one.py.bak_S1130_a0b155f1`; every Done already
tapped stands; the two tables and any paper files stay (the old file never reads them).
