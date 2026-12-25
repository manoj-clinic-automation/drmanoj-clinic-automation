# S1615_PETROL_PAST_FILLS — the two fills the broken petrol page lost (the parent, S767, 25-Dec-2026)

His word 12:18 IST: "20 SCOOTY 200/-, 23 BIKE 200/- Add these two readings." The staff petrol page refused every Save from 19 to
25-Dec (S1613 repaired it at 11:45); its own page takes only today and yesterday, so these two are written here, exactly as the page
writes a fill: a row in rm_vfuel and a line in rm_audit, by 'owner (S1615)', in /root/assetapp/assets.db (the Scan App's database;
PLANNED on the board). Data only — no code, no restart. A fill already there is never doubled; --undo voids the two rows (kept).

Proof: walk_s1615.py 9/9 on a made-up database with the live tables' columns; the installer tries the write on a copy of today's
assets.db first and backs the database up before writing.

Install: `publish S1615`, or after PUBLISH_ALL.bat:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1615_PETROL_PAST_FILLS/install_S1615_PETROL_PAST_FILLS.sh`
