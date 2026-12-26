# S1655_LOGIN_WALK — the pages as each login sees them (plan D6b, v1)

*The parent · S788 · 26-Dec-2026 · Opus 5.5. Plan: `claude/D6B_PAGES_BY_LOGIN_PLAN.md` (S785; rescued to `D:\Downloads\ClaudeCowork\01_RESCUED_FROM_PROJECT_KNOWLEDGE\S788_RESCUE\`).*

**What it does.** Every night at 05:45, each active login's home and the tiles on it are opened **as that login**, and the owner-only pages are tried as every staff login. The box signs its own 120-second cookie for each login (`clinic_sso.make_token`, the secret read where the portal reads it, never printed or written); no password is read, typed or stored. GET only. The findings reach the Doctor card as the check **`logins`** through `doctor_core.reconcile()` — `doctor_core.py` is not changed.

**Files.** NEW `/root/portal/login_walk.py` · NEW `/root/portal/login_walk_config.json` (kept if present) · crontab +1 line `# S1655_LOGIN_WALK` (05:45, `timeout 1800`, S1624's run mark `login_walk.py`). It writes `/root/finance/logs/login_walk.json` (counts, broken addresses with long numbers masked, title hashes — never a page body), `/root/portal/login_walk_learned.json` (pages that wrote on open). Off: `/root/finance/_off/S1655_WALK_OFF`. No service restarts.

**The GET census first (START_HERE_788 item 1).** Every GET handler of finance, portal, register and the Scan App read for writes (`D:\Downloads\ClaudeCowork\S788\S788_GET_CENSUS.txt`, 105 handlers). The ones that write something a person sees as theirs — an 'opened by' (records' file open, Amir's board), a read / seen mark (the inbox, the lab mobile's `msg/next`), a queue claim (the reception phone's `supplier-msg/next`), the phone desk's session, a voice note taken into a list, a verdict made on view — are never opened (`CENSUS_SKIP`). As the backstop, every clinic database's `PRAGMA data_version` is read (read only) before and after each page; a page after which one moved is learned and not opened again (S3 'writes on open'). Links with a long number (a patient's page), files, doors (`/api/`, `/next`), sign-in/out and other hosts are never followed. **The walk can never mark a staff member's message seen.**

**Severities.** S1 an owner-only page answers a staff login · S2 a login's home or a tile on it does not open for that login · S2 the walk could not run · S3 a grant for a login not active · a grant naming no tile · a page that writes on open. **Calibration:** until `login_walk_config.json` says `"calibrated": true`, every finding is S3 and starts 'Calibration:' — the parent reads the first runs and sets it.

**Proof.** `walk_s1655.py` 21/21 on a loopback clinic with the real `clinic_sso.py` and `doctor_core.py`; the CONTROL (`--hole`, the owner's console made to answer a staff login) goes red on W04. `rehearse_s1655.sh` 16/16 (dry, install, again, undo ×2, red/kill at [4/5], the probe refused, no server, no config, a foreign file, doctor_core without reconcile, the lock held, the config kept, a changed kit file). The installer's [5/5] opens the owner's home once as him (`--probe`).

**check: logins** (the `DOCTOR_CHECKS` row is written at the close).

**Install:** `publish S1655` (Termius), or after the double-click: `cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1655_LOGIN_WALK/install_S1655_LOGIN_WALK.sh`
**Undo:** `bash /root/deploy/repo/deploy_kits/S1655_LOGIN_WALK/install_S1655_LOGIN_WALK.sh --undo`
