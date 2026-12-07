# S1150_RECEPTION_FUEL_DOORS — reception may fill the genset diesel and the scooty / bike petrol

Scan App, session 642, 07-Dec-2026. The owner's word 18:10 / 18:57 IST 06-Dec (the parent's S638 plan s1; `messages/parent_S638_2`) and
05:22 IST 07-Dec ("build it"). For the parent's S1145 morning-entry cards: their "Haan / Bhariye" opens these two screens.

**What changes:** the genset diesel screen https://followup.dr-manoj.in/scanapp/rm/fuel and the bike meter / scooty-bike petrol screen
https://followup.dr-manoj.in/scanapp/rm/vehicles/log open to the **reception** login too, each while its switch is ON (`rm.diesel_on`,
`rm.vehicles_staff_on`) — as Shavez's door already was. The screens are unchanged (Roman Hinglish for staff, English for him). The shared
Reception login is recorded as the person its "Kaun kaam kar raha hai?" picker names — "Shivani (Reception)"; a personal staff login
under its own name. Reception reaches nothing else of R&M (the section, the Vehicles pages, his view, a slip, people, a job, void, the
switch). His Vehicles page line reads "Shavez and reception". **Data step:** both switches ON; their earlier values kept in
`assets.db.s1150_switches_before` for the undo.

**File:** `/root/assetapp/rm.py` 35373600 (S1142) → TO in `TO_PINS.md5`. One counted edit (`make_s1150.py`): the block
`block_s1150.py` before the run section; the six doors and the two gates are RE-BOUND there (F-2038), nothing edited in place. No new table.

**Proof:** walk 18/18 twice on the real app (made-up 2031 rows), control 9 red on the live file, 2 mutants killed (the diesel gate;
the picker name); the other kits' walks on the new file: S1059 55 · S1068 20 · S1120 20 · S1126 12 · S1131 5 · S1142 19 green;
S1077 17/1 (P1 "a reception login reaches neither the scanner nor the slip upload" — now it may, its own slip) and S1124 15/2
(O2 the line's wording, X1 "reception never") red BY DESIGN; S1072's old walk 20/11 (its 10 earlier reds are S1077's wording, +P0 by
design) is not run by the installer. Rehearsal on a made-up root; the live shape on a copy of the live database at [3/6].

**One server line:**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1150kit && \cp -rp /root/deploy/repo/deploy_kits/S1150_RECEPTION_FUEL_DOORS /tmp/s1150kit && bash /tmp/s1150kit/install_S1150_RECEPTION_FUEL_DOORS.sh`

**Undo:** `bash /tmp/s1150kit/undo_s1150.sh` — rm.py back from `rm.py.bak_S1150_35373600`; the two switches back to their earlier
values; what reception entered stays.
