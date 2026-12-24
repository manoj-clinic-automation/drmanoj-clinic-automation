# S1588_OT_STORE_NAMES — the OT store's names written properly

Scan App chat, session S763, 24-Dec-2026. His words at 04:39 IST: the staff's raw spellings (BITADINE SCARVE, CLING DROPE, EPIDURAL CATHETAR …) would never match the OT master list; remove such errors completely before the count is offered to the staff.

**What it does:** a one-time data fix in `/root/assetapp/assets.db`, table ots_item. No code changes and nothing restarts.
- `names_s1588.tsv` holds 92 lines, each by its id: the old name as it stands, the name written properly (as on the pack; the master list's spelling where it has the item), and the master-list item, only where that is certain.
- 87 lines are renamed; 52 are linked.
- A line whose name was changed since is skipped. His own links are never touched. Implants are not in it.
- Every row touched is kept first in `/root/assetapp/s1588_names_backup.json`.

**Install:**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1588_OT_STORE_NAMES/install_S1588_OT_STORE_NAMES.sh
```

**Undo:**
```
bash /root/deploy/repo/deploy_kits/S1588_OT_STORE_NAMES/undo_s1588.sh
```

**Proof**

- `walk_s1588.py` on a made-up store seeded like the live one: 16 checks green.
- 5 mutants all red.
- At install the fix is first tried on a copy of the day's store, then applied, then read back.
