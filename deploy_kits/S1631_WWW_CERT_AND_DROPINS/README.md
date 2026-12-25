# S1631_WWW_CERT_AND_DROPINS — four fixes in one kit (the parent, S777, 25-Dec-2026; his "build" 21:00; the entry point's F-2435 + F-2331)

**What he gets**
1. **Shivani's and Alisha's phones get the reception messages.** His word 20:56: the evening Docterz-export messages (and the others) reached his phone but not theirs. Cause: every message for reception went to the one login `reception` — since S1533 that is the reception mobile alone. Now a message for `reception` also goes to whichever of Shivani and Alisha is at the clinic now (punched in and not punched out; the roster when the machine is silent; both when the punches cannot be read). The reception mobile still gets it. This covers every sender on the call-back clock's road: the evening export check ("export the follow-up log", "PC band kar sakte hain"), the morning match, the morning lines, the pharmacy alerts and the call-back clock itself. Off: `/root/portal/_off/S1631`.
2. **F-2331 — the systemd drop-ins are in the encrypted state backup.** Every `/etc/systemd/system/<unit>.d/*.conf` is found at run time (the six `s1479.conf`, the watchdog's `s578-doctor-first.conf`, any later one). They go under `shape/systemd/dropins/<unit>.d/<file>`, so the six files named `s1479.conf` cannot collide. They are part of the shape, not a source, so a drop-in removed on purpose never refuses the night (FATAL 41 stays for the data). The personal cluster's units stay out. The restore drill compares the bundle with its inventory, which lists them.
3. **The job check judges a cron line only from when the line came.** S1627's `doctor_probe.py` was called "missed" for its 20:12 slot, but its line went into the crontab at 20:25. `/root/finance/pulse/.seen.json` records when each marked line first stood in the crontab. Every line that was there at the install is as old as the marks, and S1627's two lines are dated 20:25 on 25-Dec. A line with a mark of its own is never new.
4. **F-2435 — www.drmanojagarwal.com's certificate.** DNS is right: www is a CNAME of drmanojagarwal.com, A 93.127.195.49, this server. The certificate named the bare name only. `to/www_cert.py --fix` checks that a test file in the website's folder reads back through www on this server. If it does, it copies acme.sh's folder for the site aside (`/root/deploy/s1631_acme_*.tgz`, 0600) and issues ONE certificate for both names (Let's Encrypt production, the same key length, the same web folder). `cert_land.py` (S974) then lands it with its own guards and read-back, and www is asked again. If the issue fails, acme.sh's folder is put back exactly, so the nightly renewal keeps renewing the old working certificate. If www does not reach the website, nothing is touched. Afterwards the nightly renewal renews both names by itself.

**Files.**
- `/root/portal/callback_clock.py` 8e88b685 → TO_PINS.
- `/root/state_backup/clinic_state_backup.py` f699c687 → TO_PINS.
- `/root/finance/job_marks.py` 31b56c1b → TO_PINS, plus NEW data `/root/finance/pulse/.seen.json`.
- `to/www_cert.py` is run from the kit and not placed.
- The website's certificate pair is landed by cert_land.py.

**Proof.**
- `walk_s1631.py` **39/39** on the new files. Its four parts: reception (the stub, plus the real duty read through `presence.py` on a made-up roster); the cron line from when it came; the drop-ins (three `s1479.conf`, no collision, a personal, a secret-named and a non-.conf file left out, the inventory, none at all); the certificate (a failed issue put back byte for byte, www not reaching the site stops before anything, the good road, already right, STAGING, no record, `--look` prints no key).
- The control on the live files goes red.
- S1624's walk is no worse on the new `job_marks.py` (58/59 on both; check 13 is a crontab-shape check).
- `rehearse_s1631.sh` covers the installer: DRY, install, the second run, undo, red at [4/6] and [5/6], killed at [4/6] and [5/6], a file changed since the build, a certificate stop.

**Install:** `publish S1631_WWW_CERT_AND_DROPINS`, then on the server: `bash /root/deploy/repo/deploy_kits/S1631_WWW_CERT_AND_DROPINS/install_S1631_WWW_CERT_AND_DROPINS.sh`
**Undo** (the three files and the record; the certificate stays): `bash /root/deploy/repo/deploy_kits/S1631_WWW_CERT_AND_DROPINS/install_S1631_WWW_CERT_AND_DROPINS.sh --undo`
**check:** sites (www), jobs, the restore drill (Sunday 02:35) + health (backup); reception staff: the evening messages on their own phones.
**fixes:** sites/the website (www) · jobs/doctor_probe.py.
