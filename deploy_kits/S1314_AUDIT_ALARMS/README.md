# S1314_AUDIT_ALARMS — the weekly audit's three alarms (14-Dec-2026)

**The owner, 07:3x IST 14-Dec:** *"Yes, build now"* — on the asks of audit run 16 (`claude/AUDIT_RUN_2026-12-14_slice1.md`).

| audit | what | where |
|---|---|---|
| AF-47 | a freshness leg **online booking watcher**: `online_booking_state.json` `last_ok`, red after **2 h** (the watcher runs every 3 min, # S786_ONLINE_BOOKING) | `/root/finance/freshness_legs.json` (the configuration file; `freshness.py` is not changed) |
| AF-19 | a freshness leg **WhatsApp from patients arriving**: the newest INBOUND row of the inbox store, red after **30 h** | the same file + a one-line read-only view `msgs_inbound` (`SELECT ts FROM msgs WHERE dir='in'`) in `/root/wa/wa_inbox/inbox.db` — `sqlite_max` takes no filter, so the view gives it the inbound rows only (a staff reply never counts) |
| AF-16 | one information line **BACKUP COPIES** in the 08:00 health mail: tonight's off-box copy's file count against this month's keep-forever copy's, from the backup's own `clinic_state_backup.summary.log`; it never raises ATTENTION | `/root/wa/clinic_health_report.py` (one function before "Report assembly", one call, one line after DATA FEEDS) |

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1314_AUDIT_ALARMS/install_S1314_AUDIT_ALARMS.sh

`DRY=1` before `bash` changes nothing. `--undo` at the end puts back the two files from their `.bak_S1314_<from8>` copies (only if
they are still this kit's bytes) and drops the view.

**Pins.** FROM: `freshness_legs.json` 330f943d · `clinic_health_report.py` 648608c8 (both = the 14-Dec 03:22 bundle). TO: 1af9d5a5 ·
4500a538 — checked after writing; a different result is put back at once. A file at neither pin is refused (nothing changed).
The legs file is re-written in its own shape (indent 1, UTF-8; the round trip is checked before any change).

**Steps:** [1/5] SUMS, the build lock, compile · [2/5] the view, the two legs, the mail line · [3/5] `freshness.py check` (what the
hourly cron runs, without `--shout`) and the two new legs' verdicts printed · [4/5] the new mail line printed (nothing sent); if
the report will not load, its file is put back by itself · [5/5].

**Proved before placing (S697, on copies of the 14-Dec bundle's bytes):** walk 10/10 — both legs present, names unique, every
kind known, `load_legs` reports none bad (54 legs); the booking leg reads `last_ok` from the bundle's own state file; the WA leg
returns the newest INBOUND time (06:10) and not a later staff reply (07:20); the mail line reads "nightly of 2026-12-14: 1590 files ·
keep-forever copy of 2026-12-01: 1353 files · 237 more files than the keep-forever copy (it is retaken on the 1st)" (the audit's own
figures; the line shape is the one clinic_state_backup.py itself writes: "<iso> OK files=N ... monthly=yes|no"), appears
once after DATA FEEDS, never under ANYTHING NEEDING YOU, and a missing log is a quiet dash. CONTROL (the bundle's files): 2 of 4 red.
Second run: ALREADY for every part. A cold review (sub-agent) found no MUST-FIX; its wording SHOULD is applied. Avoid installing at
minute :35 (the hourly freshness run).
