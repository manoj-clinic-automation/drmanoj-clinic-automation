# S1019_SERVER_BAK_TIDY — the parent, S574, 30-Nov-2026 (D1172 A0, the server half)

**What changes:** nothing on any screen. One new line on the owner's day page (section 8, "server .bak tidy"), read from the nightly bundle.
Every installer leaves `<file>.bak_S<kit>…` beside the file it changes, for its `--undo`. None was ever removed: on 30-Nov
2,231 files, 5.1 GB under `/root` (database backups 221 files, 4.8 GB). His word 30-Nov 16:53: housekeeping "with a one time
clean-up to start with".

| file | owner | FROM | TO |
|---|---|---|---|
| /root/finance/server_tidy.py | the parent | — (new) | see TO_PINS.md5 |
| crontab | the parent | + one line `# S1019_SERVER_BAK_TIDY` | Sunday 03:00 IST, `[ -e /root/finance/_off/ALL_OFF ] ||` and `flock` |

- **Age = when the backup file was made** (its ctime, never its mtime: installers copy with `cp -p`, which gives a backup made
  yesterday the old file's months-old mtime — the cold review's MUST).
- **Kept, always:** every backup under 30 days old (a kit still waiting for its bundle confirm is days old) · the NEWEST backup of
  every file, whatever its age (the last undo stays possible; newest by making time, then kit number) · any kit named in
  `/root/finance/server_tidy_keep.txt` (one `S1234` a line; the LAST `.bak_S` in a name is the kit).
- **finance.db backups older than 30 days are removed** (`/root/finance/finance.db`, `-wal`, `-shm` only) — `/root/backups/finance`
  keeps 30 daily copies and a month-end copy for a year, and Drive pins each month's copy. No other database has that cover.
  The cover is CHECKED each run: no `finance_*.db` under 2 days old there = the finance.db backups are kept (HELD).
- **Every other backup older than 30 days** (code, pages, settings, crontab, every other database — spine, assets, calls …) goes
  first into ONE archive `/root/backups/bak_archive/baks_<day>_<hhmmss>_<pid>.tar.gz` (0600, fsynced, never overwritten, a stale `.part` swept, outside the code bundle by its own
  wall); the archive is re-read and each member compared by md5 with its file; only then are those files removed. Archive not
  made or not proven = none of them removed (HELD), no `.part` left. Other projects' backups are archived the same way (D646: their
  chats told at the close).
- **Never** while an installer holds `/root/deploy/.claude_code_build.lock` (the tidy takes that lock itself for its run); never
  through a link; never inside the deploy clone, any git working tree, `/root/backups`, a venv, `node_modules`, `__pycache__`. Only names holding `.bak_S<digit>`.
- **Record:** `/root/finance/server_tidy_latest.json` (counts only, no path); the nightly code bundle carries it (`root/finance *.json`),
  `D:\Downloads\_kbtools\day_open.py` section 8 reads it (WARN if not DONE or over 8 days old). Log: `/root/finance/logs/server_tidy.log`.
- **The one-time clean-up** is the installer's step [5/6] (after a dry look at `/root` in [3/6], counts only).
- Proof: `walk_s1019.py` on a made-up root (35 checks, one on the real ctime, one stopped mid-run, one with no finance cover); the control — the same file with a 0-day age — red
  (a pending kit's backup would go); ten mutants red. Rehearsal on a made-up box with a stand-in crontab.
- **Undo:** `bash /root/deploy/repo/deploy_kits/S1019_SERVER_BAK_TIDY/install_S1019_SERVER_BAK_TIDY.sh --undo` — the cron line out,
  the script removed. Removed backups stay removed; the code ones are in the archive.
