# S1641_SHEETS_SMALL_TABS — the parent, S781, 26-Dec-2026

`/root/state_backup/sheets_pull.py` 3985824a (S1639) → see TO_PINS. **The fault:** the tracker book's backup froze on 28-Nov — a month — because its `Callbacks_Today` tab, a few rows that change every day, went 9 → 7, "a fall of more than 20%", and the guard held the whole book every night. **Now** a shrink (to zero, a tab gone, or past the 20%) is held only when it also loses at least `SHRINK_MIN_ROWS` rows (default 25; `SHRINK_MIN_ROWS=0` in the conf gives the old guard back). A big tab's loss is held exactly as before; `run --accept <book>` (S1639) stays for those. The tracker comes current at the next 01:45 run by itself. No service, crontab or table.

Walk `walk_s1641.py` 7/7 (with S1639's sheets walk inside); control: the live file 4/7; mutant red. check: `jobs` (sheets_pull.py's mark at 01:45).

Install: `publish S1641`, or after the double-click of `PUBLISH_ALL.bat`:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1641_SHEETS_SMALL_TABS/install_S1641_SHEETS_SMALL_TABS.sh`
