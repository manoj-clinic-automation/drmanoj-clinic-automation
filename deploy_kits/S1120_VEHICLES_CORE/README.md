# S1120_VEHICLES_CORE — Repair & maintenance > Vehicles (V1)

Scan App, session 629, 06-Dec-2026. V1 of `S624_VEHICLES_RENEWALS_PLAN`; the specification is mock-up v2 (his word "final", 10:52 IST
06-Dec): the Vehicles list and one vehicle's page.

**What changes for him:** a "Vehicles" button on Repair & maintenance opens
https://followup.dr-manoj.in/scanapp/rm/vehicles — the five vehicles (Scooty, Bike, Wagon R, VW Vento, Kia Carnival): km, fuel, Rs per km,
service and repairs for the month; the RC / insurance / PUC dates read from his Renewals list; the battery read from the Batteries page;
"Add for a car" (fuel with an optional odometer and slip; a service or repair opens its R&M job card); the five side by side. Everything
counts from 01-12-2026. Shavez (while R&M is switched on) sees the scooty and the bike only, without papers or battery.

**File:** `/root/assetapp/rm.py` b02a053a (S1077) → TO in `TO_PINS.md5`. Three counted edits (`make_s1120.py`): the Vehicles button,
the vehicles block (`block_s1120.py`), the `--vehicles` data step. New tables only: `rm_vehicle`, `rm_vreading`, `rm_vfuel`.
Read only: `batteries.py`, `renewals_one.py`.

**Data step (once):** five machine records in category *Other* (never *Vehicle* — that would make the Batteries page add a second
place each); the cars on the Personal entity, hidden from staff; each linked to its battery place and given its last four from its own
Renewals row. A second run makes nothing.

**Not in this kit:** the staff phone screen (V2), the tracker door (V3), Renewal Done and the papers' scans (V4), the mail as a table (V5).

**Proof:** walk 20/20 on the real app (made-up 2031 rows), control 18 red on the live file, 3 mutants killed; S1059 55 · S1068 20 ·
S1077 18 unchanged on the new file; rehearsal on a made-up root; the live shape on a copy of the live database at [3/6].

**One server line:**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1120kit && \cp -rp /root/deploy/repo/deploy_kits/S1120_VEHICLES_CORE /tmp/s1120kit && bash /tmp/s1120kit/install_S1120_VEHICLES_CORE.sh`

**Undo:** `bash /tmp/s1120kit/undo_s1120.sh` — rm.py back from `rm.py.bak_S1120_b02a053a`; what was entered stays in the database.
