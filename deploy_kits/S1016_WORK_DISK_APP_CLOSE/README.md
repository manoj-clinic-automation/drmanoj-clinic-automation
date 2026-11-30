# S1016_WORK_DISK_APP_CLOSE — the parent, S571, 30-Nov-2026 (D1166; his "Okay", 16:23 IST)

**Why:** S1015 clears the Claude work disk only with the Claude app closed — and his app is always open ("My claude app is
always running in pc", 16:22). His word 16:23: at night, when the disk is near full, close the app, clear it, open it again.

| file (manojz) | owner | FROM | TO |
|---|---|---|---|
| D:\Downloads\_kbtools\vm_disk_check.py | the parent | 7ad5ac1c (S1015, v1.1) | see TO_PINS.md5 (v1.5) |

NIGHTLY.bat and day_open.py are unchanged (S1015's): the check is still called first on every nightly run; HELD / OK /
REMOVED / NONE are fine on the day page, WAITING / UNKNOWN / FAILED are a WARN.

- **Only at night:** 00:00–05:59 IST, disk at 80 % or more, the app open. Never in a dry run, never with `--no-close-app`.
- **Only the app:** its own processes in THIS run's own Windows session, picked by the app's install place (AnthropicClaude,
  or the Store's Claude package), never Claude Code (the command-line tool), never Claude's Update.exe. Closing ends the
  app's own background work with it, and any unattended Claude task running on this PC at that hour.
- **Opened again** by Windows' own Start-menu entry for Claude (Get-StartApps → `explorer.exe shell:AppsFolder\…`), else a
  Start-menu shortcut, else the app's exe (never one inside \WindowsApps\) — always through explorer.exe, so his own shell
  starts it. "Open again" = a Claude app process back in his session from the same install place (an update between close
  and reopen still counts). If it will not open: STATE FAILED "COULD NOT BE OPENED AGAIN", and every later run (07:30,
  log-on) tries again and says "STILL CLOSED" until it is open.
- **Removal still needs a fresh header read** after the app has closed; the disk's known 10 GiB only decides whether closing
  is worth it when the running VM holds the file unreadable.
- **If the disk stays held with the app closed** (the Claude service holds it; the task cannot stop services): FAILED, the app
  opened again, and no night close for 7 days. The PC is kept awake while the app is closed.
- **Reviews:** cold review NOT SAFE (4 MUST) + second look NOT SAFE (3 MUST) on v1.2; re-look NOT SAFE (1 MUST: the update
  folder; the session number) on v1.3; final re-look SAFE on v1.4 (3 SHOULD built in: Update.exe never closed, beta folders,
  an old reopen file's folder). Every MUST built in, each with its own walk case.
- **Proof:** `walk_s1015.py` 84/84 (S1015's cases + N1–N21); `mutants_s1016.py` 30 of 30 mutants red; control = v1.1
  (no night close: N1 red). Rehearsal: a dry run at 03 h on an 86 % made-up disk touches nothing.
- **First proof:** the first night the disk is at 80 %: VM_DISK_LATEST.txt says REMOVED and the app is open in the morning.
- **Undo:** put back `vm_disk_check.py.bak_S1016_7ad5ac1c`; or `--no-close-app` on its NIGHTLY.bat line.
