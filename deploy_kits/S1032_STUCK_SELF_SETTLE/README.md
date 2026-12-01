# S1032_STUCK_SELF_SETTLE — kit S1032 · 01-Dec-2026 · the parent's session 584 · D1196 (his words 08:33–08:37, "Do 1 first"; "Start" 09:36)

**What it does:** a stuck X-ray filing (xray_match's rule: planned, re-planned once, still not filed a day later) used to go red to
him and Shavez at once. Now the system looks first. Every 30 minutes (07:00–22:30 IST) `xray_settle.py` looks in Drive — only
reading — for each stuck picture:
- **the copy is in the patient's X-ray day folder** (its planned name and the photo's own md5 — never a name alone) → marked filed through `records.xray_done`, the same path the filing run uses.
  Nobody is told.
- **the picture is still in X-ray upload** → the filing run is not running: shown to the owner only, never Shavez; the health page's
  new leg *x-ray filing run (mailbox)* goes red when the run has not asked for its plan for 90 minutes; a second leg
  *x-ray stuck-filing check* watches the settle job itself (9 hours, or its newest run failed).
- **parked in X-ray check with its ID** (the filing run is already handed it every run) → the owner only.
- **in _filed with no copy / in another folder / Drive unreadable** → the owner only (Drive unreadable: looked at again next run).
- **gone (deleted, or not in Drive)** → only then Shavez's red item, with one step: make it again from the X-ray PC with the clinic ID
  in its name. Not yet looked at: the owner only.
Nothing in Drive is written (the helper stays `drive.readonly`); nothing deleted. S1025's and S1031's walks are not re-run: S1032
changes on purpose what Shavez sees of a stuck filing and the steps it carries.

**Files** (FROM → TO in `TO_PINS.md5`; `make_s1032.py` remakes each from the live bytes and must equal the kit's):
`/root/finance/records.py` 8acfc3fe (one appended block) · `/root/finance/records_drive.py` 83a7171f (two read-only commands:
folders, meta) · `/root/finance/freshness_legs.json` 3f58fdaa (+2 legs, 52) · NEW `/root/finance/xray_settle.py` · crontab
`# S1032_XRAY_SETTLE` (every 30 min 07:00–22:30, behind ALL_OFF, under flock).

**Proof:** `walk_s1032.py` — the real finance modules on a copy of the database, Drive from stub files, thirteen made-up stuck pictures:
each outcome, the copy filed through xray_done by name + md5 (two pictures of one name each to its own copy; a wrong md5 never;
a gone picture only with ONE candidate), a new stuck spell ignoring the old outcome, what Shavez / the owner / reception see, step 4 alone, a Drive fault,
the dry run, the plan call's stamp, the helper's two commands, the health leg, the CLI (counts only); the control on the live files
RED at W01; `rehearse_s1032.sh` on a made-up root. The installer runs the walk twice on the server and a first DRY look on the live
database and Drive (counts only) before the crontab line, then the first real run.

**One line** (after his publish):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1032kit && \cp -rp /root/deploy/repo/deploy_kits/S1032_STUCK_SELF_SETTLE /tmp/s1032kit && bash /tmp/s1032kit/install_S1032_STUCK_SELF_SETTLE.sh`
**Undo:** `bash /tmp/s1032kit/undo_s1032.sh` (refused if a later kit changed a file).
