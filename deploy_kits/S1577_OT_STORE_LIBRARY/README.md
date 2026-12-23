# S1577_OT_STORE_LIBRARY — the OT store linked to the OT master list

Scan App chat, session S763, 23-Dec-2026. The OT sequence, steps 2 and 3, agreed with the parent on the board (scanapp_S763_to_parent_ot_sequence; the parent's go: parent_S765_to_scanapp_kit1_live).

**What it does**

- **NEW** `/root/assetapp/ot_library_link.py`, mounted by one guarded block appended to `/root/assetapp/asset_register.py` (fe81dcc9 → 46617e65). If it fails to load, the scan app runs as before.
- It adds four columns to `ots_item` (lib_item_id, lib_how, lib_at, lib_by) and writes nothing else.
- It reads the parent's master list (`otl_item` in `/root/finance/finance.db`) **read-only** and never writes it.
- **Automatic links** are made only when the names are word for word the same (13 of today's store lines).
- Implant and K-wire lines are marked "not in the master list" by their group.
- **Nothing else is guessed.** The page names the closest match under a line and he taps "Use it".
- **His page:**
  ```
  https://followup.dr-manoj.in/scanapp/ot/store/admin/library
  ```
  It shows the lines to check, then the linked lines and the lines not in the list, each changeable, with one Save. His choices are never moved by the system.
  A card on his OT store page shows how many lines wait to be checked.
- **The counts door** (read-only; owner and manager logins only):
  ```
  https://followup.dr-manoj.in/scanapp/ot/store/api/counts
  ```
  It gives `items[]` = {item_id, name, unit, have, nearest_expiry, places, lines}, the store's lines added up per master item, and `own[]` for implants, K-wires and lines not in the list.

**Install (after S1576):**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1577_OT_STORE_LIBRARY/install_S1577_OT_STORE_LIBRARY.sh
```

**Undo:**
```
bash /root/deploy/repo/deploy_kits/S1577_OT_STORE_LIBRARY/undo_s1577.sh
```

**Proof**

- `walk_s1577.py`: 35 checks green. The control run (old files) has 31 red.
- 7 mutants all red.
- The S1576, S1571, S1570 and S1564 walks are green on the new asset_register.py.
- Rehearsed on a made-up root: dry run, red at step 4 and step 5, install, again, undo, and drift.
