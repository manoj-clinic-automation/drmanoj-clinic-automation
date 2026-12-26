# S1639_MIRROR_AND_SHEETS — the parent, S781, 26-Dec-2026 (his "Proceed", 07:00)

| what | from | to | why |
|---|---|---|---|
| `/root/finance/job_marks.py` | 821cffd1 (S1638) | see TO_PINS | S1638's causes showed the refusal but not the tab. Now the held line (`HOLD <book> / <tab> : n rows last run, m now`) comes first, the log's own time stamps are dropped, 190 characters. |
| `/root/state_backup/sheets_pull.py` | 09b08eae | see TO_PINS | The shrink guard had no way out: a tab that shrank for a good reason froze that book's backup for ever. `sheets_pull.py run --accept <book>` takes that ONE book's new size once; its previous export is first copied whole to `<SHEETS_DIR>/_held/<book>_<stamp>/` and never removed; every other book keeps the guard; a book not in `SHEETS=` is refused. The 01:45 line is unchanged. |
| the health mirror | — | — | His own record's 02:30 copy to Drive has failed with "rclone is not installed". `mirror_s1639.sh` finds rclone (or installs Ubuntu's package), links it into `/usr/bin` where cron's PATH looks, checks the existing `healthmirror` sign-in without printing it, and starts the 02:30 line once in the background. A dead sign-in (rclone's shared Google client was due to retire during 2026) is said in one line: then it needs his one Google sign-in. No health-systems file is changed. `--undo` takes the link away (the apt package stays). |

No crontab change, no table, no door. Restarts clinic-finance.

**Walk:** `walk_s1639.py` (jobs 9 · sheets 11) = 20/20; control: the live files red. S1624's walk on the new `job_marks.py` = live. The mirror step: 7 stand-in cases (found elsewhere and linked · undo · apt fails · apt puts it in · no sign-in · a refused sign-in · dry).

**check:** `jobs` (the held line first) · the mirror: `jobs` (health_mirror.py's mark after its run).

**Install:** `publish S1639` (Termius), or after the double-click of `PUBLISH_ALL.bat`:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1639_MIRROR_AND_SHEETS/install_S1639_MIRROR_AND_SHEETS.sh`
