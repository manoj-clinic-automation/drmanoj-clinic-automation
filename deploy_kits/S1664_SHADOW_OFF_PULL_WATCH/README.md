# S1664_SHADOW_OFF_PULL_WATCH — a dead watcher retired, the pull watchdog told the truth (Sanjeevni S769, 26-Dec-2026)

The parent's D10 review, items 2 and 3 (board `parent_S791_to_sanj_d10`), clubbed as it asked.

**On the server (this kit's installer).** `marg_shadow.py` (S240 phase 1b) retired: its two cron lines (23:20 and 06:20,
`# S240_MARG_SHADOW`, as in `shadow_lines.txt`) taken out of root's crontab; every other line byte-identical. The module
`/root/marg_ingest/marg_shadow.py` stays; `shadow_last.json` stays as its last record. It wrote 'differs 151 of 374' against a
03-Sep baseline twice a day that nobody read. The crontab is backed up to `/root/deploy/crontab_before_S1664_<time>.txt` first; a crontab
that does not read back as written is put back byte for byte. No file of /root changes, no restart.

**On manojz (placed by Claude through the file tools, 26-Dec 14:00 IST — not by this installer).**
`D:\Downloads\margsync\MargPull\pull_watchdog.py` 8d7fc79d → c248b8b5 (backup `pull_watchdog.py.bak_S1664_8d7fc79d`; the copy is in
`manojz/`). The pull rewrites `_last_pull.txt` with its START first, so at every :02 and :32 (the :00/:30 pull still running) the watchdog
read no END and logged `state=unknown` (781 of 2,336 readings in December). Now, while a pull runs, it judges the previous pull's end
(`_pull_facts.txt` at=, written at the end of every pull); with no facts, the START itself. A pull that hangs still goes 'asleep' 35
minutes after the last one ended. The log line gains ` (a pull running since HH:MM)`. First live run (dry): `state=ok age=9 min
last_end=13:51 (a pull running since 14:00)`.

Install (phone): `publish S1664` — or after PUBLISH_ALL.bat on the PC:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1664_SHADOW_OFF_PULL_WATCH/install_S1664_SHADOW_OFF_PULL_WATCH.sh`
Seconds. Undo: `bash /root/deploy/repo/deploy_kits/S1664_SHADOW_OFF_PULL_WATCH/undo_s1664.sh` (the two lines appended again).

**Proof.** Watchdog: `manojz/walk_watchdog_s1664.py` 11/11 — the live shape (START only, the 13:50 pull running → ok 10 min), a hung pull
→ asleep, no facts → the START, facts newer than the START → the START, a finished pull judged by its END as before, an empty file
unknown, a slept PC 'woke', the log line, the picture untouched; and a REPLAY of December's 781 'unknown' readings judged the new way:
780 ok, 1 'woke' (the PC had just woken), none unknown. The live file (control) 5 red / crashes. Three mutants all red.
Crontab: rehearsed on a copy of the 26-Dec crontab — dry, install (178 → 176 lines), again, undo (twice), a forced red at [3/3] put back
byte for byte, lines not as built STOP, the lock held STOP.

**For the parent:** the doctor's 'jobs' check should stop expecting `marg_shadow.py` / `marg_shadow.py.2`; the old `job_pulse.py` maps
`/root/marg_ingest/logs/shadow.log`. `stock_figure.py witness` (a manual command) will show the shadow's last run date.

**check: none — a removal; the watchdog's own log (state=unknown at :02/:32 gone) is read by the parent's doctor.**
