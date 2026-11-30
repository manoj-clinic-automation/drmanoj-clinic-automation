# S1013_PULL_LOCK_AGE — the parent, S569, 30-Nov-2026 (F-1834)

**What changes:** nothing on any screen except one new line on the health page, **"repository pull"** (group Watchdog).
The server copies the repository from GitHub every half hour (S822, 7 and 37 past) so a published kit, a PC kit and the duty map
arrive with no server line. Until now that pull stopped **silently and for good** if an installer died while holding the build
lock (`/root/deploy/.claude_code_build.lock`), and nobody read its log.

| file | owner | FROM | TO |
|---|---|---|---|
| /root/deploy/repo_pull_s822.sh | the parent | 17ce188f (S822) | see TO_PINS.md5 |
| /root/finance/freshness_legs.json | the parent | 355d8d3c (48 legs, S983) | + 1 leg (49) |

- **A left-over lock is cleared by itself:** its owner's process gone and the lock 30 minutes old, or any lock 3 hours old (no
  install runs that long). A live install's lock is waited for up to three hours. Each clearing is one line in `/root/deploy/repo_pull_s822.log`.
  The process number is read from the owner line whatever follows it (installers write "KIT pid", "KIT pid date", "KIT date", "KIT undo").
- **Every run writes `/root/deploy/repo_pull_s822.state.json`** (`last_ok_iso`, `last_fail_iso`, `last_run_iso`, `last_result`, `head`, `fails_in_row`).
  The leg reads it: red when a pull failed twice running, or none reached GitHub for 3 hours (a skip behind a live install counts as none);
  one passing failure is logged, not shouted.
- The cron line `# S822_REPO_PULL` is untouched. No restart: the script and the legs file are read fresh each run.
- Proof: `walk_s1013.sh` on a made-up root with a stand-in git (no real repository, no network): 22/22; the control (S822's file)
  red (6/22). The installer repeats it on the box, loads the new legs file with the live `freshness.py`, then runs the placed pull
  once and reads its state and the leg.
- **Undo:** `bash /root/deploy/repo/deploy_kits/S1013_PULL_LOCK_AGE/install_S1013_PULL_LOCK_AGE.sh --undo` — both files back,
  the state file removed.
