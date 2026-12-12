# S1224_RM_TILE — the "Repair & maintenance" tile on the portal (part 3 of 3)

Scan App, session 676, 12-Dec-2026. **The parent's files** (PLANNED line `planned_S676_portal` on the board; the parent told at the close).
Mock-up v3 board 0 — https://claude.ai/artifact/Tu2kt6KQKyGKAzZFkLEKgR (FINAL, D1364) — and his "Build here if possible" 06:38 IST.

**What he sees — https://followup.dr-manoj.in/portal**
- In **Assets & papers**, last: **🔧 Repair & maintenance** — "Log a service in 3 taps · no bill needed". The tile opens the quick log
  (https://followup.dr-manoj.in/scanapp/rm/log).
- Under it, its line, e.g. **2 unpaid · upkeep due 14-Dec** (from kit S1225 — the same jobs the R&M page counts; nothing to say = no
  line), and **Open the full R&M page ›** (https://followup.dr-manoj.in/scanapp/rm).
- His folder's line: "Forms · asset register · procedure room · vehicles · repairs".
- **Shavez** gets the same tile **only while the quick log is switched on for him** (the Scan App's rm.quick_on — its button is on
  the quick log's screen for Dr Manoj). Off = not drawn (a tile that only refuses is a trap — S223, S497).
- Every other login: no tile; their home as it was (one inert script added to the page).

**Files:** `/root/portal/portal.py` f52b1821 (S1203's TO) → `to/portal.py` (one block before `__main__`: the tile, the grant by name
in the fallback dict, Shavez's draw rule reading the switch read-only from `/root/assetapp/assets.db`, the folder line, the script).
`/root/portal/tile_grants.json` v53 dffe6eb4 → v54 (manoj's and shavez's `extra` + "Repair & maintenance"; one sentence on `_note`).
`make_s1224.py` remakes both from the live bytes on the box; the installer refuses if they differ from the kit's.

**Proof (cloud workspace, the 11-Dec bundle's portal, numbers blanked):** `walk_s1224.py` 14/14 on the real portal, nine made-up logins,
the switch absent / off / on; the control (live code) 6/14; 4 mutants killed (Shavez's tile drawn with the switch off; no fallback
grant for Shavez; the switch applied to Dr Manoj too; the switch always read as on). The tile's script in a headless browser 8/8 (the line,
no line on an empty or sign-in answer, the link opens /scanapp/rm). Rehearsal on a made-up root (dry · install · again · undo · install ·
undo · red at [5/6] · kill at [4/6] · a traceback in the log · a drifted FROM).

**One server line — with S1225 first (the tile's line):**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1225kit /tmp/s1224kit && \cp -rp /root/deploy/repo/deploy_kits/S1225_RM_TILE_LINE /tmp/s1225kit && \cp -rp /root/deploy/repo/deploy_kits/S1224_RM_TILE /tmp/s1224kit && bash /tmp/s1225kit/install_S1225_RM_TILE_LINE.sh && bash /tmp/s1224kit/install_S1224_RM_TILE.sh`

**Undo:** `bash /root/deploy/repo/deploy_kits/S1224_RM_TILE/install_S1224_RM_TILE.sh --undo` — both files back from their
`.bak_S1224_` copies; the portal restarted.

S1224_RM_TILE · Scan App S676 · 12-Dec-2026
