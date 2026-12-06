# S1113_ASSETS_DB_NIGHTLY — the scan app's database, alone, in the nightly (Scan App S623, 06-Dec-2026; plan S616 v1.3 K4; F-1974)

**What changes, in his words:** every night the scan app's database is also kept on its own, small and checked, in the same Drive
folder as the finance database — so the PC's nightly copy can carry it too. Nothing on any page changes.

| file | FROM | change |
|---|---|---|
| `/root/state_backup/assetapp_backup.py` | b816504c | nine exact edits: on a good night the integrity-checked copy of assets.db is also written gzipped (no clock in its bytes, so an unchanged database gives the same file) as `/root/backups/assets_nightly.db.gz`, read back whole, and shipped to the Drive slot `assets_nightly.db.gz` (made from the owner's account through the Drive connector, 06-Dec 09:33) only when it changed, md5 read back. Any trouble with the copy is a warning on the night's line, never the night's verdict; a failed night never replaces the last good copy. The file's selftest gains five checks. |

## Proven (PC shell, the 06-Dec bundle's bytes)
- own walk `walk_s1113.py` **10/10** twice; control on the FROM file **8 red**; 3 mutants, 3 killed (the read-back, the Drive md5, the clock in the gzip).
- the file's own selftest PASSED (old checks and the five new).
- rehearsal `rehearse_s1113.sh` on a made-up root **8/8**.

## The parent's half (its own kit, PLANNED by the parent)
manojz's maintenance STEP A copies `assets_nightly.db.gz` beside `finance_nightly.db.gz` into `D:\Downloads\_kbtools\vps_code\`, and
`day_open.py`'s "database copy" line names it. The copy is read in the device VM only (D656).

## Install — one line, no restart
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1113kit && \cp -rp /root/deploy/repo/deploy_kits/S1113_ASSETS_DB_NIGHTLY /tmp/s1113kit && bash /tmp/s1113kit/install_S1113_ASSETS_DB_NIGHTLY.sh`
First proof: tonight's 02:30 line in `/root/backups/assetapp_backup.log` ends "db copy shipped … md5 verified".

## Undo
`bash /tmp/s1113kit/undo_s1113.sh` — the file back from `.bak_S1113_b816504c`.
