# S1670_ASSET_RESTORE_DRILL — the parent, S792, 26-Dec-2026

**What:** the asset archive's Sunday restore drill (D11 D). NEW `/root/state_backup/verify_restore_assets.py` (5796f3fe) on
`verify_restore_code.py`'s pattern + one crontab line `40 2 * * 0 … ; /root/finance/pulse_mark.sh verify_restore_assets.py $? # S1670_ASSET_DRILL`.

The newest `assetapp_nightly.tar.gz` is pulled from the Drive slot (the same conf and folder as the backup), its md5 checked against
Drive's (listed again once if the slot was just replaced), the tar read through member by member (every gzip CRC; only `assets.db`
written), `PRAGMA integrity_check` on the restored database, and its counts of assets, bills and stationery lines held against the
live `assets.db` opened read only (the live one equal or newer; fewer is a warning, never a failure). It waits for
`assetapp_backup.py` if it is still running (up to 30 minutes), refuses to start without room, and cleans the work dir on every path.
Drive is only listed and downloaded; `assetapp_backup.py` is not touched.

**Proof:** walk_s1670 20/20 on made-up archives and a stand-in Drive (sound · torn · md5 · no database · damaged database · unsafe
member · link · no papers · fewer live rows · the backup still running · no room · no conf); control (a tree without the drill) red;
rehearsal 13 cases. The installer runs ONE REAL drill at install (as S1199's did).

**Install:** `publish S1670` — or after the double-click:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1670_ASSET_RESTORE_DRILL/install_S1670_ASSET_RESTORE_DRILL.sh`
**check: jobs** (the drill's exit on the card, as every other drill; no new check).
