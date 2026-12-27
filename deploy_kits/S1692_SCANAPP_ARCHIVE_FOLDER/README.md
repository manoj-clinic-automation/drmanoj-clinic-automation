# S1692_SCANAPP_ARCHIVE_FOLDER — the Scan App, session 805, 27-Dec-2026

**Why.** Plan card c2h, tidy-up 8 of 8 (S724 kit 8). Seven files sit in `/root/assetapp` that nothing uses: an old copy of the app
from before the sign-on change (`asset_register_BACKUP_S158_pre_sso.py`), three one-time patchers already applied
(`patch_assetapp_prefix_s222.py`, `patch_pharma_lane_s219.py`, `patch_lane_sizeprior_s219.py`) and three one-time tools
(`delete_test_assets.py`, `diag_sarvam.py`, `inspect_assets.py`). They make the folder harder to read and one of them deletes rows if run.

**What he sees.** Nothing changes on any page. The seven are moved — kept, not deleted — into `/root/assetapp/_archive_S1692/`.

**Proof.** Nothing in the 27-Dec bundle names them (the code of every project, root's crontab, the service units; only the bundle's own
MANIFEST lists them); the installer looks again on the box itself before moving anything (the app folders, `/etc/systemd/system`,
root's crontab) and stops if anything does. `walk_s1692.py` on the real app, made-up root, run twice as it is and once without the
seven: the route table, the views, the hooks, the modules loaded and every GET page for the owner, Shavez, reception and no login
byte for byte as before; none of the seven is imported. Control (a file the app does mount, `asset_machine.py`, taken away too) red.
Each file is pinned by md5 (`FILES.md5`) and read back after the move. Rehearsed on a made-up box-shaped root.

## Install (the owner)
After the publish, on the phone: `publish S1692`. Or the PC fallback:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1692_SCANAPP_ARCHIVE_FOLDER/install_S1692_SCANAPP_ARCHIVE_FOLDER.sh`

## Undo
`bash /root/deploy/repo/deploy_kits/S1692_SCANAPP_ARCHIVE_FOLDER/undo_s1692.sh` (moves the seven back, restarts the scan app)

check: none -- no page, door or reader changes; the pin rows of the seven become ARCHIVED at the close.
