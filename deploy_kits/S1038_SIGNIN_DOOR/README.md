# S1038_SIGNIN_DOOR — kit S1038 · 01-Dec-2026 · the parent's session 587 · AF-43 of the weekly audit (23-Nov), his word 11:11 IST

**What it does:**
- **The sign-in doors count wrong passwords and pause when they are being guessed.** `/portal/login` and the staff register's own
  `/register/login`: 5 wrong for one name from one address in 15 minutes, 20 wrong from one address (any names), or 20 wrong for one
  real name in an hour → a 15-minute pause ("Too many wrong tries. Please wait N minutes and try again."). A success starts the
  count again. Every try is written to `/root/portal/signin_log.db` (30 days kept); a name only when it is a real login, anything
  else as "(unknown)" — a password typed into the name box is never written. The address is the proxy's own (last)
  X-Forwarded-For entry, so a made-up header does not get round it (the installer checks this once on the live door and says so).
  **An address a person has signed in from before is held only to that person's own five tries** — so nobody on the internet can
  keep a person, or the clinic's shared WiFi, out by guessing (cold review). At the staff register, the right password with no
  place in the register is written "norole" and never counted. A broken guard never stops anybody signing in.
- **A changed password signs that person out on every device and in every app.** `clinic_users.set_password` (and switching a login
  off) stamps that person's own `tokens_from`; `clinic_sso.verify_token` — which every app calls — refuses a sign-in issued before it,
  or for a person no longer in the store or switched off. Nobody else is signed out (the epoch "sign out everyone" is unchanged).
  When he changes his own password on the users page, his browser is signed in again at once. The staff register's own sessions end
  the same way.
- **The daily health mail has one more line:** `SIGN-INS (24h)` — wrong and paused tries and the most-tried name; ATTENTION when a
  door was paused or there were 20 or more wrong passwords.
Nothing deleted; no crontab line; no finance.db table; nobody is signed out by the install.

**Files** (FROM pins in the installer, TO in `TO_PINS.md5`; `make_s1038.py` remakes each from the live bytes): NEW
`/root/portal/signin_guard.py` · `/root/portal/clinic_users.py` 2e85a7c8 · `clinic_sso.py` 6344e09c · `portal.py` 12f60b11 ·
`/root/staff_register/staff_register.py` eccef586 · `/root/wa/clinic_health_report.py` 02b909e7. Six services restarted (they all
read clinic_sso): clinic-portal, clinic-finance, staff-register, assetapp, attendance-dashboard, staff-ledger.

**Proof:** `walk_s1038.py` through the REAL portal and staff register (Flask test clients), a made-up user store and record — the
pauses, the address rule, the record, sign-outs after a reset / one's own change / a switch-off, a broken guard, the health line;
the walk refuses to run with a real secret or the real store in its folder; the control on the live files RED at P01; the two
modules' own selftests; `rehearse_s1038.sh` on a made-up root.

**One line** (after his publish):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1038kit && \cp -rp /root/deploy/repo/deploy_kits/S1038_SIGNIN_DOOR /tmp/s1038kit && bash /tmp/s1038kit/install_S1038_SIGNIN_DOOR.sh`
**Undo:** `bash /tmp/s1038kit/undo_s1038.sh` (refused if a later kit changed a file; the record is kept).
