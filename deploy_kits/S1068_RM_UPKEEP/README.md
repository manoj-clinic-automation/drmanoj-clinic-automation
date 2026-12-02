# S1068_RM_UPKEEP — kit S1068 · 02-Dec-2026 · Scan App session 597 · K2 of S595_RM_FINAL_PLAN (D1217, D1219)

**What it is.** The recurring upkeep of the Repair & Maintenance section (S1059, live 10:05 IST) on his **Renewals list**, through the
Renewals list's own add and *Mark renewed* (`renewals_one.add_item` / `renew_item`); and the job card's machine list limited to real
machines (his look at the live page 10:1x: licence records were offered).

**What he sees.**
- *Renewals:* **Genset service** — Clinic — due **28-05-2027**, every 6 months (from RM-0001). Every job with "Repeat every N months"
  is ONE item there: Clinic jobs under Clinic, Dr MK personal under Personal (his only), NK Pathology under NK Pathology.
- *"Done again — new job"* on the R&M page renews that item (the old row closed as history, the new date opened) — once, never twice.
- A date changed on the job card (date of work, repeat, For whom) moves the same item; repeat removed, or the job voided → the item
  R&M made is closed.
- *Mark renewed* tapped on the Renewals page itself is followed: R&M never overrules his date and never adds a second item.
- *The R&M page:* each upkeep line says "on Renewals" (and the Renewals date when he changed it there); the add-upkeep line links +New job.
- *The machine list* on a job card: real machines only — no licence / document record, no consumable, nothing retired or sold.

**Files** (FROM → TO in `TO_PINS.md5`): `/root/assetapp/rm.py` 360c5de8 (S1059) only. Read only, pinned: asset_register 725aa710 ·
sorting_desk 22c8c3d0 · clinic_papers f65085aa · renewals_one a0b155f1 (not changed). Built by `make_s1068.py` — exact, counted edits
on rm.py's live bytes; the installer rebuilds it on the box and refuses if it differs. New table `rm_renewal` (job ↔ Renewals item, one
live link per job); no other table changed.

**Proof.** `walk_s1068_app.py` 20/20 on the REAL scan app (made-up database, rows dated 2031): RM-0001's item (Clinic, 28-08-2031 from a
28-02-2031 job, every 6); a second sync adds nothing; "Done again" renews through renewals_one's own Mark renewed (the day recorded) —
one item, the next date; the card's repeat 6→12 moves the same item, no new row; a job without repeat makes none (control); Dr MK →
Personal, NK → NK Pathology; repeat removed → closed; a person's Mark renewed followed, nothing added; a voided job's item closed (a
person's own renewed item stays); the desk still saves; the Renewals page and the R&M page render; the licence record not offered.
Also (cold review: SAFE, its fixes built in and walked): a "Done again" not yet dated keeps the item; a double-tapped "Done again" -- each its own item; one unreadable date never stops the others or breaks a page; a renamed job renames its item; the card keeps its own machine. **Control on the live rm.py: 17 of 17 red.** Mutants: not following a person's Mark renewed — killed (D6); renewing without
renewals_one's own function — killed (D1). S1059's own walk 55/55 on the new rm.py. `live_s1068.py` on a copy of the live database
(counts only): one R&M item per repeating job, every other Renewals row unchanged, a second sync adds nothing, the pages 200.
`rehearse_s1068.sh` 9/9 on a made-up root.

**Install** (his publish + one line):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1068kit && \cp -rp /root/deploy/repo/deploy_kits/S1068_RM_UPKEEP /tmp/s1068kit && bash /tmp/s1068kit/install_S1068_RM_UPKEEP.sh`

**Undo:** `bash /tmp/s1068kit/undo_s1068.sh` — rm.py back to S1059's; every open Renewals item R&M made closed (an item he renewed on
the Renewals page is his and stays). The database before: `assets.db.bak_S1068_<time>`.

**First server run (10:24 IST 02-Dec) stopped itself and put rm.py back:** the log check met gunicorn's own shutdown traceback of the OLD
master ("Worker ... was sent SIGTERM!"), not this kit's -- the new workers started clean at 10:24:31. The check now reads only the new
server's lines (after its "Starting gunicorn"); rehearsal 11/11 with both cases. The Renewals item the 10:24 start sync made stays and is
taken over by the reinstall (one item).
