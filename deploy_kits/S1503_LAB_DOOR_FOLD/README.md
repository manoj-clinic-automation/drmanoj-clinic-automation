# S1503_LAB_DOOR_FOLD (NK Pathology, session 744, 20-Dec-2026; his words 05:39 and 05:57) -- the clean-up, tidy-up 1 of 5

The lab door (`/root/finance/lab_door.py`, the lab PC's and the DTH laptop's signed road, and the mount of the 32 lab modules) with its
layers written once: `_signed` (S1312's and S1317's refusals after the first body's checks), `_thin_names` (per computer, the small
updates apart, then the first body), `SNAP_NAME_RE` and `PART_NAME_RE` (the dthpc_ names, once). Nothing a page shows changes;
no table, cron line, grant or setting. Plan: `S744_CLEANUP_BUILD_PLANS.md`, kit c2.

- `lab_door.py` f9eedb0a -> a9686bea (1,042 -> 1,020 lines; names bound more than once 4 -> 0).
- NEW `fold_look.py` + `fold_pages.txt`: THE CLEAN-UP'S PROOF, used by every later tidy-up -- every lab page as every login,
  old files beside new, each on its own copy of the live lab.db, and the Step 0 table (which function each route and name holds).
- `walk_s1503.py`: the signed road, old door beside new, on made-up keys (its own Ed25519 signer, checked on RFC 8032's first
  vector); 435 cases alike; five mutants of the new door, each red.

Install (the box): `bash install_S1503_LAB_DOOR_FOLD.sh` -- or in Termius: `publish S1503`. Undo: `bash undo_s1503.sh`.
Every name, key and number in this kit is made up.
