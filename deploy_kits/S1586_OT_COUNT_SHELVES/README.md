# S1586_OT_COUNT_SHELVES — where things sit, on the one-time count

Scan App chat, session S763, 24-Dec-2026. His words at 04:28 IST on the count page:

```
https://followup.dr-manoj.in/scanapp/ot/store/count
```

**What it does:** `/root/assetapp/ot_count.py` changes from S1584's ea6306b9, or S1585's 4e021da7 if that went in, to 915d9972. Nothing else changes.
- **Sections:** sutures · injections · the Injection box (its own section; S1585's change is carried, and S1585 is superseded) · OT items.
- **Sutures** live in the suture box: a counted suture is placed there by itself, with no choice shown. Likewise **injection-box** lines go to the injection box.
- **Injections and OT items** get a small drawing of the steel almirah: 3 shelves × left / middle / right, one tap for the place. A second tap takes it off. The chips (OT almirah, injection box) are gone from these lines.
- **Step 2** (the lines with no place) shows the same drawing, or the one fixed place.
- *Suture box* is a new place name ("Suture box" on his page).

**Install (after S1584):**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1586_OT_COUNT_SHELVES/install_S1586_OT_COUNT_SHELVES.sh
```

**Undo:**
```
bash /root/deploy/repo/deploy_kits/S1586_OT_COUNT_SHELVES/undo_s1586.sh
```

**Proof**

- `walk_s1586.py`: 36 checks green. Control on S1584's file: 8 red. Control on S1585's file: 4 red.
- The page script was driven in jsdom: 9 cells to tap, the sutures and the box fixed, no injection-box chip on OT items, step 2 as meant.
- Rehearsed on a made-up root from both starting files.
