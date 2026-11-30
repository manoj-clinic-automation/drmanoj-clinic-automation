# S1015_WORK_DISK_CLEARS — the parent, S571, 30-Nov-2026 (D1166, F-1838)

**What changes:** nothing on any screen. On manojz, the nightly now looks after the device VM's scratch disk by itself.
The owner, 30-Nov 15:39: *"can you build a system for tackling VM memory issues, a permanent fix?"* The disk
(`sessiondata.vhdx`, ~10 GB) fills with finished chats' folders; at ~95 % the device shell dies (F-1435, F-1838).
His own recipe (S568, 14:17): with the Claude app closed, stop the Claude services, remove the file; the app makes a fresh one.

| file (manojz) | owner | FROM | TO |
|---|---|---|---|
| D:\Downloads\_kbtools\vm_disk_check.py | the parent | (new) | see TO_PINS.md5 |
| D:\Downloads\_kbtools\NIGHTLY.bat | the parent | 4d266b38 (S723) | see TO_PINS.md5 |
| D:\Downloads\_kbtools\day_open.py | the parent | 4aa393f6 (S658/S474) | see TO_PINS.md5 |

- **When:** first thing in `NIGHTLY.bat`, on every call of it — the 03:10 task, the 07:30 morning task and at log-on
  (before the morning guard, so it runs even when the nightly already ran). It never changes the nightly's result.
- **What it does:** finds `%LOCALAPPDATA%\Claude-Data\*\vm_bundles\claudevm.bundle\sessiondata.vhdx`; reads the disk's
  ceiling from the file's own VHDX header (never a guess: an unreadable or unbelievable ceiling = no action; a ceiling read
  from this same file on an earlier run is remembered in `VM_DISK_STATE.json` so a file the running VM holds can still be
  judged). **At 80 % or more, and only with the Claude app closed** (no process named *claude* / *cowork* in a user session;
  session 0 is the services'; a process list that fails or looks incomplete = no action), it looks for the app once more,
  then renames the file aside and deletes it. If the VM still holds it (Windows sharing violation, 32): it writes
  `VM_DISK_RESTART.json`, stops the Claude services that run (no `-Force`), looks again for the app (stops if it came up),
  re-reads the header, removes only if still at 80 % or more, and **starts back every service that ran** (a run cut
  half-way, or a start that fails: the next run starts them from the list, which keeps only those not yet started).
  A remembered ceiling is never enough on its own to remove: the header is read afresh just before acting. Any other refusal (access denied, an aside name in the way) = FAILED,
  no service touched. The sibling files of the bundle are never touched.
- **What it says:** `D:\Downloads\_kbtools\VM_DISK_LATEST.txt` — STATE OK / REMOVED / NONE / HELD (held by the running VM,
  no ceiling known yet; not a warning) / WAITING (over the line, app open; at 90 % it says "close the Claude app once") /
  UNKNOWN / FAILED (a WARN, here and on the day page) — with the sizes, the app, the Claude services and whether the run is an administrator; one line per run in
  `reports\VM_DISK_LOG.txt` (last 400). No disk found for 3 days running = UNKNOWN (the folder may have moved), and it stays so on every run after until a disk is found.
  `day_open.py` section 7 prints the page's line: WAITING / UNKNOWN / FAILED or a page older than 48 h = WARN.
- **Not known before the first real run (its first proof, the 01-Dec page):** the names of the Claude services, whether the
  nightly task runs as an administrator, and how often the app is closed at 03:10 / 07:30 / log-on. If the file is ever
  held and the stop is refused, the page says FAILED "likely not an administrator" — the next step then is to give the task
  that right once, not a guess now. If the app is open at every run, the page says WAITING; the VM's own measure (`/sessions`,
  section 7) still warns at 80 %.
- **Reviews:** cold review SAFE with 2 MUST (a file held against reading never reached the service step; a slow stop could
  leave a service stopped) + second look NOT SAFE, 1 MUST (an empty process list read as "app closed") — all built in, with
  their SHOULDs (rename errors classified, a second look for the app, no `-Force`, `cowork` names, a restart list, HELD,
  NONE for 3 days, day_open catches any page error, stdout never raises) + a re-look NOT SAFE, 2 MUST (a failed restart dropped
  from the list; the 3-day warning broke its own streak) + SHOULDs (fresh read before acting on a remembered ceiling; the stops
  inside the try; FAILED a WARN both sides) — all built in, each with its own walk case; final re-look SAFE (0 MUST; its 3 SHOULD built in: the restart list a union, a vanished disk is NONE, fresh figures on the page).
- **Proof:** `walk_s1015.py` on made-up folders with a stand-in Windows and VHDX files laid out per MS-VHDX: 58/58; the control
  (today's `day_open.py` / `NIGHTLY.bat`) red at E1; eleven mutants red (threshold, session-0 rule, start-back, app check,
  short-list trust, the second look, any-error-as-lock, a failed start forgotten, the streak, a removal on memory alone, the restart list overwritten). Rehearsal: a real dry run on an 86 % made-up disk -> page written,
  file untouched, no restart list; the new `day_open.py` prints its line.
- **Undo:** put back `NIGHTLY.bat.bak_S1015_4d266b38` and `day_open.py.bak_S1015_4aa393f6`, delete `vm_disk_check.py`.
