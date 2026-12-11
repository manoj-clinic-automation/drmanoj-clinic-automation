# S1216_SCANAPP_HOME — K4 of the stationery build (Scan App S673, 11-Dec-2026)

**His OK:** 15:30 IST 11-Dec on the mock-up https://claude.ai/artifact/XA5FWDLgtbYxWQ7YHMdMJK (boards **Home** and **Pharm**, FINAL) · his 'Build k4' 17:21.

## What he sees
- **The scan-app home** (https://followup.dr-manoj.in/scanapp/) — six tiles first (his login only): **All scans** (N today · M on the desk) ·
  **X-ray** (films · envelopes) · **Procedure room** (slips · stock · month) · **Stationery** (N to order) · **Vehicles** (fuel · repairs · papers) ·
  **Sanjeevni** (pharmacy scans only · newest first). Below, unchanged: recent scans, the dashboard, the switches, renewals due.
- **Go to ▾** — *Go to — every page*, in five groups: 1 Papers coming in · 2 Clinic stock · 3 Machines & vehicles (Repair & maintenance,
  Vehicles, Genset diesel, Machines, Batteries, Renewals) · 4 Dealers & staff (Sanjeevni scans, Implant stock ledger, Vendors, Sanjeevni Hub ↗;
  Sukhveer's jobs joins with K3) · 5 Yours only. Each person still sees only his own pages. The bar itself unchanged.
- **Sanjeevni — pharmacy scans** (https://followup.dr-manoj.in/scanapp/pharmacy-scans) — the pharmacy lane only, newest first, by day; duplicates
  and set-asides kept, greyed and tagged; chips This month · Last month · All · Not matched to Marg · Duplicates & set aside. *Marg* is read
  from the Sanjeevni side (read only): matched or waiting. Open goes to the paper. The owner and Shavez; not the reception login.

## How
NEW `/root/assetapp/scanapp_home.py`; `/root/assetapp/stationery.py` d21a9caf → one block that mounts it (guarded). `sorting_desk.py` and
`asset_register.py` are NOT edited: S838's groups (`_s838_parts`) and the home's top (`_s737_home`) are re-bound at load, as S838 itself does.

## Proof
`walk_s1216_app.py` 16/16 twice; control on the live files 13 red as they must; K1 21/1 (P17 by design), K2 21/0, S737 14/14, S838 8/1 (B1 by design:
it read the old group titles the mock-up renames), S623 / S674 / S735 / S741 / S743 / S746 as before; `live_s1216.py` on a copy of the live
database (in the installer); `rehearse_s1216.sh` on a made-up root.

## Install (one server line)
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1216kit && \cp -rp /root/deploy/repo/deploy_kits/S1216_SCANAPP_HOME /tmp/s1216kit && bash /tmp/s1216kit/install_S1216_SCANAPP_HOME.sh
```
## Undo
```
bash /tmp/s1216kit/undo_s1216.sh
```
