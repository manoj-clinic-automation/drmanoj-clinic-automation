# S1245_STAFF_JOBS_LINES — the lines for Sukhveer's jobs (Scan App S683, 12-Dec-2026; THE PARENT'S FILES)

Under PLANNED `planned_S683_staffjobs` on the board. His OK 15:30 IST 11-Dec on the mock-up https://claude.ai/artifact/XA5FWDLgtbYxWQ7YHMdMJK (board Flow). Needs S1244 installed first (the installer checks `staff_jobs.py` 2ea4b7a1).

**What changes**
- `/root/portal/portal.py` bb4cbb6d + `tile_grants.json` v55 → v56: a **Staff jobs** tile for manoj only, last in Assets & papers, opening `/scanapp/staff-jobs`; its line ("1 late", "1 battery problem", "all done", "off for Sukhveer") from `/scanapp/staff-jobs/api/tile`, amber when something waits.
- `/root/finance/aaj_duties.json` fdc905d5 + `aaj_seed.py` ce9eda9a: Sukhveer's **महीने के काम** line, first on his list in "Sabse pehle", read from the Scan App's door. It arrives on his panel **switched off and marked new** (the list's own rule) — switch it on there.
- `/root/finance/owner_console.py` 52e5efdd: one **Needs you** line when one of his jobs is late or a battery problem is unseen (S1079's shape: staff_jobs.py loaded read-only), opening Staff jobs. Your console's panel for Sukhveer also notes his new line (grey).

**One line (the VPS):**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1245_STAFF_JOBS_LINES/install_S1245_STAFF_JOBS_LINES.sh
```
**Undo:** the same script with `--undo` (all five back from `.bak_S1245_*`, both services restarted).

**Proof:** walk 22/22 twice (every login's portal home; the list's files and its engine on a copy of the finance database; the console built by its own builder on copies with a made-up asset database), control on today's files 12 of 22 red as they must; rehearsed on a made-up root.
