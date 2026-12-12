# S1226_RM_BATCH_PICKERS — the batch's date picker and type-to-find; the tile's line counts the service logs

Scan App, session 676, 12-Dec-2026. His words 06:46 IST: "Batch entry - date box - date picker needed, item name, I type a few
letters and suggestions come"; and 07:04: "Next upkeep is scooty in January?" (the tile showed nothing — the scooty's next service,
09-Jan-2027, sits on its Service log, which S1225's line did not read).

**What changes — https://followup.dr-manoj.in/scanapp/rm (+ Batch entry)**
- **Date:** each row's date is a date picker (the phone's or browser's own calendar); today the latest it offers; empty = today, as
  before; a date picked still copies down to the rows below.
- **Machine:** a box to type in — a few letters and the matching machines, printers, vehicles and places come up, each with its
  group beside it. A name that matches nothing turns the box red and the row is not counted until it is put right.
- **The portal tile's line** also reads the machines' Service-log "next due" dates (as the Vehicles page does) and names what is
  due: e.g. **upkeep due 09-Jan · Scooty**; "upkeep overdue · …" when past; within 30 days, as before. Same people as before
  (Shavez never sees Dr MK's own machines).
- Nothing is stored differently; the batch's server is unchanged.

**File:** `/root/assetapp/rm.py` 7e6d8926 (S1225) → TO in `TO_PINS.md5`. One counted edit (`make_s1226.py`): `block_s1226.py` before the
run section; S1221's page template re-bound at load by three counted replacements (F-2038; an anchor not found once = the page as it
was, said in the log) and `tile_line` re-bound. K17 = "S1226".

**Proof (cloud workspace, a code-only pack, made-up 2031 rows):** walk 11/11 twice; control 7 red on S1225's file; 4 mutants killed
(service logs not read; Shavez shown Dr MK's machines; the latest due chosen instead of the earliest; the date not a picker). The batch
driven in a headless browser at desktop and phone width: 12/12 (date picker with today the latest, suggestions with groups, a half-typed
name red and not counted, the pick sets the machine and its payer, copy-down, Save all saves on the picked day). The other kits' walks
as on S1225's file, plus S1225's T2/T4/T6 red by design (the line now names the machine or job). The live shape on a copy of the live
database at [3/6]. Rehearsal on a made-up root.

**One server line:**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1226kit && \cp -rp /root/deploy/repo/deploy_kits/S1226_RM_BATCH_PICKERS /tmp/s1226kit && bash /tmp/s1226kit/install_S1226_RM_BATCH_PICKERS.sh`

**Undo:** `bash /tmp/s1226kit/undo_s1226.sh` — rm.py back from `rm.py.bak_S1226_7e6d8926`.

S1226_RM_BATCH_PICKERS · Scan App S676 · 12-Dec-2026
