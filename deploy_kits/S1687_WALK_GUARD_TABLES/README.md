# S1687_WALK_GUARD_TABLES — the login walk's guard names the table (the parent, S800, 26-Dec-2026)

F-2480 ("GET /finance/lab/pending as Surendra moved finance.db") read whole at D12: the page opens lab.db only, and the walk's guard
compared `PRAGMA data_version`, which moves on ANY commit to finance.db by any of the twenty cron writers at 05:45. D12 named a
loopback test on a copy; the copy test cannot run in the device VM (lab.db is NK's, patient data, in no bundle), so the test is
folded into the walk itself, where the real pages are:

* `Guard.mark()` reads every table's highest rowid beside the version (the same read-only connections; a WITHOUT ROWID table is left
  out; a busy database's remaining tables are not judged that mark).
* A 'writes on open' confirmed on the second open now says **which table's rows moved** — `finance.db: rows moved in tax_log` — or
  **`no row added or removed (an update in place, or another process's commit)`**. The doctor's `writes:` finding and
  `login_walk_learned.json` carry the words.
* The installer clears the three learned rows (`/finance/lab/statement`, `/finance/lab/b/changes`, `/finance/lab/pending`; backup
  `login_walk_learned.json.bak_S1687`) so the 05:45 walk of 27-Dec opens them again under the new guard: a table named → F-2480 goes
  to that table's owner; none → F-2480 CLOSED as the guard's noise (the next parent session reads the walk's report).

| file | from | to |
|---|---|---|
| /root/portal/login_walk.py | 2c0d5555 (S1674) | see TO_PINS.md5 |

Proof: walk_s1687 11/11 (a row added names its table; an update in place names none; WITHOUT ROWID skipped; the quiet database never
named; confirm_write blames on the second open only and carries that open's tables; a busy database is not blamed; the learned step
3 out / 1 kept, twice), control on S1674's file red (0/2); S1674's own walk 30/30 on the new file (the calibrated rules kept) and
the planted hole red; the installer rehearsed (10 cases + a real DRY). No restart. **check: logins.**

Install: `publish S1687`, or after PUBLISH_ALL.bat:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1687_WALK_GUARD_TABLES/install_S1687_WALK_GUARD_TABLES.sh`
Undo: `bash /root/deploy/repo/deploy_kits/S1687_WALK_GUARD_TABLES/install_S1687_WALK_GUARD_TABLES.sh --undo`
