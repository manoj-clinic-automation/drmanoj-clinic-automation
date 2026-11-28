# S983_CERT_DOCTOR — the certificates section of clinic-doctor: it watches and renews by itself (D1111, D1118, F-1761)

**Why.** 28-Nov-2026: followup.dr-manoj.in served a certificate with 10 days left while CyberPanel's renewal had succeeded
(F-1731, mended by S974's cert_land). The owner (28-Nov 14:05): a certificates section in clinic-doctor that monitors AND
corrects by itself.

**What it places.**
- NEW `/root/deploy/cert_doctor.py`, hourly (cron :41 UTC = :11 IST, `# S983_CERT_DOCTOR`). Every site the web server hosts (LiteSpeed's own
  list, less the retired drmanojagarwal.in): the certificate it SERVES and the one in its file. A site serving **12 days or
  fewer** is due. At night (22:00–04:59 IST), each step at most once a night, then what the site serves is read again:
  1 the file already holds a newer certificate that a browser accepts (verified, right name, not staging, key matches)
    → the web server restarted once (CyberPanel's self-signed fallback is never put live);
  2 `cert_land.py` (S974, unchanged) lands a renewed pair from acme.sh with all its guards;
  3 CyberPanel's own `renew.py` run once more, then cert_land, then a restart if the file is now newer.
  A phone line only when it fixed a site, or when all three steps were tried that night and a site is still due (once a night).
  Each step at most once a night for each due site. Never during an install, never while `/root/deploy/_off/CERT_DOCTOR_OFF` exists.
- `/root/deploy/clinic_doctor.py` 32c4a916 → section 4 "The certificates": by hand it reads every site and renews what is due
  at once (only reads while another part of the portal is down); `--check` only reads; `--auto` (the 5-minute run) only carries the hourly result into its status file.
- `/root/wa/cert_watch.py` d10be1a0 → family.dr-manoj.in watched (placed only when the web server hosts it).
- One health leg, "certificate doctor" (Watchdog), in `/root/finance/freshness_legs.json` (47 → 48).

**Install** (after the publish):
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s983kit && \cp -rp /root/deploy/repo/deploy_kits/S983_CERT_DOCTOR /tmp/s983kit && bash /tmp/s983kit/install_S983_CERT_DOCTOR.sh
```
Undo: `bash /tmp/s983kit/install_S983_CERT_DOCTOR.sh --undo`

**Proof before placing.** `walk_s983.py`: a made-up server (LiteSpeed lists, vhost files, openssl-made certificates with chosen
days, a web server that serves and reloads, acme.sh's folder, a stand-in for renew.py, the real cert_land.py and the kit's
clinic_doctor.py) — 36 checks; the control (a copy that does not re-read what the site serves) goes red at B2. S578's own walk
of clinic-doctor, 55 of 55, on the kit's file. cert_watch's selftest on the kit's file.
