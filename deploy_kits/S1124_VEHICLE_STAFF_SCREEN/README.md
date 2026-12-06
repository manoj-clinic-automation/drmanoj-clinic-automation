# S1124_VEHICLE_STAFF_SCREEN — the staff phone screen for the bike and scooty (V2)

Scan App, session 629, 06-Dec-2026. V2 of `S624_VEHICLES_RENEWALS_PLAN`; the specification is mock-up v2 FINAL, board
"Bike reading aur petrol".

**What changes:** a phone screen https://followup.dr-manoj.in/scanapp/rm/vehicles/log — the bike's morning meter (any time of the day; a
day may be skipped), scooty / bike petrol in rupees, and the slip scanned through the scan app's own scanner. Roman Hinglish for Shavez,
English for him. **Installed OFF**: his Vehicles page carries a line "Staff phone screen — OFF" with a **Switch on** button; while ON,
Shavez sees "Bike reading aur petrol" in his bar. Today's date only; one meter reading a day (a second replaces it, the old one kept);
a reading lower than an earlier day's, or 2,000 km past it, is refused. The scooty's km stay the tracker's (V3).

**File:** `/root/assetapp/rm.py` 5ef7de8b (S1120) → TO in `TO_PINS.md5`. Two counted edits (`make_s1124.py`): one line on the Vehicles
page; the block (`block_s1124.py`). No new table, no data step; `scanner_widget.js` used, not changed.

**Proof:** walk 17/17 on the real app (made-up 2031 rows), control 15 red on the live file, mutants 3 killed + 1 equivalent (a slip is
also refused by the database write itself); S1120 20 · S1059 55 · S1068 20 · S1077 18 unchanged; rehearsal on a made-up root; the live
shape on a copy of the live database at [3/6].

**One server line:**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1124kit && \cp -rp /root/deploy/repo/deploy_kits/S1124_VEHICLE_STAFF_SCREEN /tmp/s1124kit && bash /tmp/s1124kit/install_S1124_VEHICLE_STAFF_SCREEN.sh`

**Undo:** `bash /tmp/s1124kit/undo_s1124.sh` — rm.py back from `rm.py.bak_S1124_5ef7de8b`; readings and petrol entries stay.
