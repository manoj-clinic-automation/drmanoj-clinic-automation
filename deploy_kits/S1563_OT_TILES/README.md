# S1563_OT_TILES — the two OT tiles on his portal (the Scan App, session 745, 23-Dec-2026; THE PARENT'S FILE)

**His word:** "proceed" 09:54 IST on mock-up v4 (https://claude.ai/artifact/Uu1Wr6Wttx8VjtiUFwd7BJ) — Shavez, he, Awdhesh use the
drums and the store; Bhati the store only; he adds OT staff as and when needed — and "proceed with remaining builds" 11:07.

**What it places** — `/root/portal/portal.py` 606bb80d → one guarded block before `__main__` (rebuilt on the box from its own bytes by
make_s1563.py; PLANNED line `take_S745_kit2` on the board). `tile_grants.json` is NOT touched.
- Two tiles in the **Surgery** folder: *OT drums* (https://followup.dr-manoj.in/scanapp/ot/drums, kit S1562) and *OT store*
  (https://followup.dr-manoj.in/scanapp/ot/store, kit S1564).
- Dr Manoj: both, always, opening his own pages (`/scanapp/ot/drums/admin`, `/scanapp/ot/store/admin`).
- Shavez and the staff logins on each module's list — the lists he keeps on his OT page (seeded: drums Awdhesh; store Awdhesh,
  Bhati) — each tile only while that module's switch is ON (`otd.on`, `ots.on` on his Switches card), read read-only from
  `/root/assetapp/assets.db`; unreadable = not drawn. A login whose only work is OT is not shown the "no work set" page.
- Every other login's home exactly as it was.

**Proved:** walk_s1563 14/14 on the real portal (a made-up user store and a made-up assets.db; switches absent / off / on, a
login added, the lists missing); the control (the live code) red, 8/14; 6 mutants each red; the installer rehearsed on a made-up
root: dry, install, again, undo, install, undo, a red at [5/6], a kill at [4/6], a traceback in the log, a drifted file.

**Install (after the publish, after S1564):**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1563_OT_TILES/install_S1563_OT_TILES.sh
```

**Undo:**
```
bash /root/deploy/repo/deploy_kits/S1563_OT_TILES/install_S1563_OT_TILES.sh --undo
```
