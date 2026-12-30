# S1749_SHAVEZ_NAME — the Scan App, session 826, 30-Dec-2026

**Why.** His 19:45: the switch for Shavez is on, but the new scanner is not on his phone. The scan app has one shared `manager` row and no
row named shavez; the portal's sign-in is handed that row (`_sso_user`). S1740 tested the row's name for `shavez`, so his switch never
matched him. S1740's walk had made up a `shavez` row, which the box does not have: the walk was wrong with the code.

**What changes.** `_is_shavez_s1749(u)`: a manager here whose portal sign-in says shavez, or who has no portal sign-in (the shared manager
login). Another named manager of the portal is not him. Nothing else: Sanjeevni, reception, his own login byte for byte as before.

**Files.** `/root/assetapp/asset_register.py` 8da6674e → TO.

**Proof.** `walk_s1749.py`: every login comes in through a made-up portal, on an app with the one manager row, as on the box; the control (the
live file) reproduces the fault.

## Install (the owner, in Termius)
`publish S1749`

## Undo
`bash /root/deploy/repo/deploy_kits/S1749_SHAVEZ_NAME/undo_s1749.sh`

check: crawl -- no new address.
