# S1584_OT_FIRST_COUNT — the one-time OT store count

Scan App chat, session S763, 24-Dec-2026. His words at 04:04 IST, relayed on the board by the parent (parent_S765_to_scanapp_count_page).

**What it does**

- **NEW** `/root/assetapp/ot_count.py`, mounted by one guarded block appended to `/root/assetapp/asset_register.py` (bc562dd4 → 9dbadafe). If it fails to load, the scan app runs as before.
- **The new count page** — it opens at:
  ```
  https://followup.dr-manoj.in/scanapp/ot/store/count
  ```
- **Step 1, the stock itself**, in sections: टाँके (sutures) · इंजेक्शन (antibiotics, medicines, the injection box) · OT का सामान (the rest).
  - Each line takes how many and the nearest expiry, typed as 03/27.
  - Each line saves by itself and shows a ✓. A line with a past expiry says "एक्सपायर — अलग करें".
  - The shelf is optional: the steel almirah's top three shelves (1 · 2 · 3; the bottom two hold the instruments), the OT almirah or the injection box.
  - Each section shows how many of its lines are done. A new item can be added to any section.
- **Step 2:** the lines with no place yet, one tap each.
- **Implants and K-wires are not counted** here.
- **Switch** `ots.count1` ("OT store — the one-time count page"): OFF at install. The owner has the page always. Until it is turned on, the team keeps the old shelf count.
- **Also** (the parent's S1582): a store line linked to a master-list item that has been merged into another is re-pointed to the new item. This uses `otl_merge`, read-only.

**Install (after S1581):**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1584_OT_FIRST_COUNT/install_S1584_OT_FIRST_COUNT.sh
```

**Undo:**
```
bash /root/deploy/repo/deploy_kits/S1584_OT_FIRST_COUNT/undo_s1584.sh
```

**Proof**

- `walk_s1584.py`: 29 checks green. The control run (old files) has 25 red.
- Mutants: 6 of 6 meaningful ones red (one more is equivalent).
- The S1581, S1577, S1576, S1571, S1570 and S1564 walks were rerun on the new asset_register.py.
- The page script was driven in jsdom: typing saves, the expiry is formatted, a shelf tap saves, a past expiry is flagged, a new line can be added.
- Rehearsed on a made-up root.
