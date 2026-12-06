# S1144_VEHICLES_TILE — the parent, S640, 06-Dec-2026

**Why.** The S638 plan §2 and his mock-up v6 FINAL ("Okay", 19:03 IST): a **Vehicles** tile on his portal, in his **Assets & papers**
folder, opening the Scan App's Vehicles page `https://followup.dr-manoj.in/scanapp/rm/vehicles` (five vehicles, papers, petrol,
battery; live since S1120). His login only.

**What.** `/root/portal/portal.py` 5421ed9d (S1116's TO) → TO: one block before `__main__` — the tile (no role; granted by name to
manoj, also in the fallback dict so a lost grants file still shows it to him; placed last in the folder) and his folder's line
"Forms · asset register · procedure room · vehicles". `/root/portal/tile_grants.json` v51 71d4aaa8 → v52: manoj's
`extra` + "Vehicles", one sentence on `_note`; every other byte as it was. The page's own gate is the Scan App's, unchanged. The
morning line under the tile (this morning's vehicle entries, papers due) comes with S1145.

**Proof.** `walk_s1144.py` 12/12 (twice) on the real portal with a made-up user store, nine logins: his tile once, in his folder,
last; every other login's home byte-equal to today's; his other tiles and folders unchanged; a lost grants file keeps it for him
and never for Dr Bhawna; grants v52 differ only by that line. The control (live code) 6/12; 2 mutants killed (a doctor role on the
tile; no fallback grant). Rehearsal on a made-up root: dry · install · again · undo · install · undo · red at [5/6] · kill at [4/6] ·
a traceback in the log · a drifted FROM.

**Install (one server line):**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1144kit && \cp -rp /root/deploy/repo/deploy_kits/S1144_VEHICLES_TILE /tmp/s1144kit && bash /tmp/s1144kit/install_S1144_VEHICLES_TILE.sh`

**Undo:** `bash /root/deploy/repo/deploy_kits/S1144_VEHICLES_TILE/install_S1144_VEHICLES_TILE.sh --undo`
