# S1217_PHARM_SCANS_IST — F-2107 (Scan App S673, 11-Dec-2026)

**What was wrong:** S1216's Sanjeevni scans page (https://followup.dr-manoj.in/scanapp/pharmacy-scans) and the home's *All scans · N today*
read a paper's scan time (created_at, kept by the database in UTC) as if it were IST: the times showed 5½ hours early (B-0436: 05:35, the home's
Recent scans 11:05), and a scan after 18:30 IST would sit under the day before — and, on the last evening of a month, in the wrong month.
Caught on the live page at 17:4x IST, minutes after the install.

**The fix:** `/root/assetapp/scanapp_home.py` 9b10768b → see TO_PINS.md5: created_at read +330 minutes — the home's Recent scans' own rule
(asset_register S737; clinic_papers.MONTH_OF). Seven counted edits (make_s1217.py). Nothing else changes.

**Proof:** `walk_s1217_app.py` 17/17 twice (a made-up scan at 20:00 UTC on 09-03 shows 01:30 under Today 10-03; one at 20:00 UTC on 28-02 falls
in March); control on the live file: the 5 IST checks red, the rest green on both; S1216's walk on the new file 16/16; S737 14/14; S838 8/1
(B1 by design, run with --box as its own install did); `rehearse_s1217.sh` on a made-up root.

## Install
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1217kit && \cp -rp /root/deploy/repo/deploy_kits/S1217_PHARM_SCANS_IST /tmp/s1217kit && bash /tmp/s1217kit/install_S1217_PHARM_SCANS_IST.sh
```
## Undo
```
bash /tmp/s1217kit/undo_s1217.sh
```
