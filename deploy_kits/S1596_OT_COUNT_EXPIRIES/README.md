# S1596_OT_COUNT_EXPIRIES — one item, more than one expiry, on the one-time count page

Scan App chat, session S768, 24-Dec-2026. His words at 11:59 IST: injections, sutures and similar items can have more than one expiry date. Five pieces of one item may carry different dates, and the counting page had no way to enter this. The same request is on the board as `messages/parent_S767_to_scanapp_count_expiries`.

**What it does**

- `/root/assetapp/ot_count.py` changes from f4ada19e to dfe1c309.
- On `https://followup.dr-manoj.in/scanapp/ot/store/count` every line has **"+ दूसरी expiry"**. Each press adds one more count-and-expiry pair, up to 8. A ✕ takes a pair off again. With two or more pairs the line shows "कुल N" (the total).
- The split is kept in a new table, `ots_lot` (item, count, expiry), in `assets.db`.
- The line's own count becomes the **total**, and its expiry becomes the **nearest** date in the split. So the counts door's `nearest_expiry`, which the parent's case pack reads, works exactly as before. Its field names are unchanged.
- A line with only one expiry saves exactly as before.
- Rules on save:
  - pairs with the same expiry are added together;
  - a pair with an expiry but no count is refused;
  - an expired pair is marked by itself on the page.
- The page shows the split only while it still adds up to the line's count. A use or a receipt after the count changes the count, not the split.
- Nothing else is touched. The switch is still `ots.count1`; the owner always has the page.

**Install** (after his publish):
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1596_OT_COUNT_EXPIRIES/install_S1596_OT_COUNT_EXPIRIES.sh
```

**Undo:**
```
bash /root/deploy/repo/deploy_kits/S1596_OT_COUNT_EXPIRIES/undo_s1596.sh
```

**Proof**

- `walk_s1596.py`: 32 checks green. The live file (the control) has 23 red.
- 6 mutants all red.
- The page's own script, driven in a headless browser: 17 checks green.
- The earlier walks on the new file:
  - S1585: 31 of 31 green.
  - S1586: 36 of 36 green.
  - S1592: 7 of 8 green. The one red is its version-name check.
  - S1584: 2 red, the same two as on the live file (S1585 changed those sections on purpose).
- Rehearsed on a made-up root.
