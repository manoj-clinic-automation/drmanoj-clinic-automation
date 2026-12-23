# S1562_OT_DRUMS — the OT drums module (the Scan App, session 745, 23-Dec-2026)

**His word:** "proceed" 09:54 IST on mock-up v4 (https://claude.ai/artifact/Uu1Wr6Wttx8VjtiUFwd7BJ), with: Shavez, he, Awdhesh use it;
Bhati the store only (a later kit); he adds OT staff to the drums as and when needed. Autoclave: one tick selects all drums, any can be
unticked (09:49).

**What it places**
- NEW `/root/assetapp/ot_drums.py` (pin in the installer) — the drums module: six drums seeded from his Drive sheet
  *Orthopedic_Drums_Inventory_Sets_Template.xlsx* with his corrections of 23-Dec (Manman: drill handpiece 2, K-wire handpiece 1,
  cable 1, drill chuck key (चाबी) 2; *Manman SAW pack* with SAW handpiece, Spanner (चाबी), SAW blades; TENS sizes from *OT STUMENT.xlsx*).
- `/root/assetapp/asset_register.py` de3707e7 → one guarded block appended (rebuilt on the box from its own bytes by make_s1562.py):
  mounts the module and adds *OT drums* to the one bar (the owner: his page; Shavez: the team's screen while the switch is on).

**Pages** (all under https://followup.dr-manoj.in/scanapp)
- `/ot/drums` — the team's home: alerts (a drum short, an autoclave overdue), *Autoclave आज — सब चुनें* + each drum's tick + Save,
  each drum's state and last autoclave.
- `/ot/drums/<drum>` — *सर्जरी के बाद भरें* (one item at a time, photo, how many, ✓ / कम है / टूटा; a pack's lines ticked) and
  *पहले check करें* (the whole list).
- `/ot/drums/admin` — his page (English): drums, last check and what was short, autoclave dates, the period (all drums and each),
  every drum's lines (names, how many, packs and their lines, add / edit / remove), photos, who opens the drums.
- `/ot/drums/api/summary` — JSON for his card and console (owner and manager).

**Who:** the owner always; a manager (Shavez) and the logins on his people list (seeded: awdhesh) only while `otd.on` is ON
(the Switches card: *OT drums for the team*, OFF at install). An OT staff member he adds needs a portal staff login of the same name.
Photos: the owner and Shavez. No rupee; no patient detail.

**Proved:** walk_s1562 61/61 on the real app with a made-up database (the old files, the control, 61 red); 9 mutants each red;
the owner's other pages equal old beside new but for the bar's one link and the Switches card's one new switch; installer rehearsed
on a made-up root: dry, red at 4 and 5 (put back), install, again (ALREADY), undo, drift (STOP).

**Install (after the publish):**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1562_OT_DRUMS/install_S1562_OT_DRUMS.sh
```

**Undo:**
```
bash /root/deploy/repo/deploy_kits/S1562_OT_DRUMS/undo_s1562.sh
```
