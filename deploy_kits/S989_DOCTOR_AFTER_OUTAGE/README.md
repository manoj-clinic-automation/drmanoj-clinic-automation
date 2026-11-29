# S989_DOCTOR_AFTER_OUTAGE — clinic-doctor after the morning's outages (the parent, S551, 29-Nov-2026)

**Why.** 29-Nov 08:10–08:34: the portal dropped again and again (13 times since 17-Nov). Cause, from the web server's own log: LiteSpeed 1.8.4's built-in certificate feature (`autoSSL 1` in `/usr/local/lsws/conf/httpd_config.conf`, set by CyberPanel) tried four failing certificates at every restart, the old process holding the listeners about a minute each; each doctor restart started the round again. Switched off by his line at 08:34 (backup `httpd_config.conf.bak_S551c`). The same morning showed that S983's certificate section saw **no site at all**: the box spells `virtualHost x {`, the code looked for `virtualhost`.

**What changes (his "proceed" 08:42):**
| file | FROM | TO |
|---|---|---|
| /root/deploy/cert_doctor.py | a381fd36 (S983) | see TO_PINS.md5 — reads `virtualHost` in any case (brace touching or not), leaves out LiteSpeed's sample host `Example`, says a site with no certificate, calls an empty site list a fault (the health leg goes red) |
| /root/deploy/clinic_doctor.py | 10ca7a9f (S983) | see TO_PINS.md5 — section 3a: the web server's own certificate feature: `--check` tells; every other run writes every autoSSL line back to 0 (a dated backup; owner, mode, line endings and every other byte kept; never over a file changed meanwhile) and restarts NOTHING for it -- the harm comes only at a restart, and the next one reads it as off. One phone line at most once in 6 hours. After a web server restart it looks again for up to 60 s (was 24 s). |

No service is restarted by the install. Proof: walk_s989 19/19 (control red 3/19), S578's walk 55/55, S983's walk 41/41 on the box's spelling (its FROM goes red), rehearsal; the walks never read the box's own LiteSpeed file or run its cert_doctor.

**Install:** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s989kit && \cp -rp /root/deploy/repo/deploy_kits/S989_DOCTOR_AFTER_OUTAGE /tmp/s989kit && bash /tmp/s989kit/install_S989_DOCTOR_AFTER_OUTAGE.sh`
**Undo:** `bash /tmp/s989kit/install_S989_DOCTOR_AFTER_OUTAGE.sh --undo`
