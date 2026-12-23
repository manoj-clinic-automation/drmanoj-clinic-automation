# S1564_OT_STORE — the OT store and package kits (the Scan App, session 745, 23-Dec-2026)

**His word:** "proceed" 09:54 IST on mock-up v4 (https://claude.ai/artifact/Uu1Wr6Wttx8VjtiUFwd7BJ) and "proceed with remaining
builds" 11:07: Shavez, he, Awdhesh and Bhati use it (Bhati: stock only, he checks the iron almirah when needed); the drums stay
their own module (S1562).

**What it places**
- NEW `/root/assetapp/ot_store.py` (pin in the installer) — the OT store and kits module, seeded once from his Drive sheets:
  *OT MEDICIN DTH.xlsx* (the maintain list, 85 lines with the 26-Jul-2026 counts and the suppliers of its first list; the sutures
  sheet; the four kits), *ALL TYPS WIRE.xlsx* (K-wires, screws, pins — on the iron almirah, shelf recorded at the first count) and
  *ot emergency injection box.xlsx* (19 lines, minimum 1 each). 146 store lines. His old *ORTHO PACK 2023* lists and the spinal list
  are offered on the kit editor to copy from — never applied by themselves (the surgical OT medicines list is the parent's case pack).
- `/root/assetapp/asset_register.py` 3ef64c4f → one guarded block appended (rebuilt on the box from its own bytes by make_s1564.py):
  mounts the module and adds *OT store* to the one bar after *OT drums* (the owner: his page; Shavez: the team's screen while on).

**Pages** (all under https://followup.dr-manoj.in/scanapp)
- `/ot/store` — the team's home: alerts (count due, a kit to make, items out, expired), *Item ढूँढें*, *स्टोर गिनती*,
  *सामान आया*, *सामान लगा*, the kits.
- `/ot/store/find` — by shelf (iron almirah 3 × 3, OT almirah top / middle / lower, injection box) or by category; a search box.
- `/ot/store/count` — the weekly count, shelf by shelf (13): the number seen and the nearest expiry; the first count records
  each line's shelf; *यहाँ कोई और चीज़ भी रखी है* adds one; *यहाँ नहीं* takes one off the shelf.
- `/ot/store/in` — a supplier's paper: its photo and the lines (count up, the nearer expiry kept). `/ot/store/use` — used in a case.
- `/ot/store/kits` — Admission, OT, First day, Second day kit, one each: make (tick every line; the store count goes down by
  itself) and *किट case में दी* (one fewer ready: the kit shows *बनानी है*).
- `/ot/store/admin` — his page, laptop and phone (English): the drums table, to order by supplier, expiry, the kits, his settings
  (autoclave days, count days, expiry warning), who uses what (add / remove for store and for drums), every store line
  (name, category, supplier, minimum, shelf), the last 40 changes. `/ot/store/admin/kits` — add and edit kits.

**Who:** the owner always; a manager (Shavez) and the logins on his store list (seeded: awdhesh, bhati) only while `ots.on` is ON
(the Switches card: *OT store and kits for the team*, OFF at install). No rupee; no patient number.

**Proved:** walk_s1564 72/72 on the real app with a made-up database (the control, the old files, 72 red); 10 mutants each red;
the owner's other pages equal old beside new but for the bar's one link and the Switches card's one new switch; installer
rehearsed on a made-up root: dry, red at 4 and 5 (put back), install, again (ALREADY), undo, drift (STOP).

**Install (after the publish):**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1564_OT_STORE/install_S1564_OT_STORE.sh
```

**Undo:**
```
bash /root/deploy/repo/deploy_kits/S1564_OT_STORE/undo_s1564.sh
```
