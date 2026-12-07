# S1151_FUEL_DAY_TABLE — scooty, bike and genset fuel and readings in one table

Scan App, session 642, 07-Dec-2026. The owner's word 05:22 IST 07-Dec ("scooty bike genset fuel and odometer in one single table") and
his 'ok' 05:46 on mock-up v1 — https://claude.ai/artifact/FoSxh5mQJrAT9bbgzzJvTy (the Main artboard is the specification).

**What changes:** at the top of HIS Vehicles page https://followup.dr-manoj.in/scanapp/rm/vehicles, under the page's own Month, one
row a day from 01-12-2026 (or the month's first day) to today: Scooty petrol + km (the tracker mail; it arrives next day) · Bike
petrol + the morning meter + km (this reading less the one before) · Genset diesel litres + Rs + tank before → after · who entered.
A "slip" link beside an amount opens its slip. A day with a reading missing (the bike's meter not noted, the scooty's tracker mail not
come — before today) is shaded amber. Then the month's totals and the cost per km / per litre. The cars stay on their own pages. No
genset hour meter (his word 06-Dec). His login only — Shavez's and reception's pages are unchanged. Read only: nothing is written.

**File:** `/root/assetapp/rm.py` 26d2b4b5 (the reception doors kit S1150) → TO in `TO_PINS.md5`. One counted edit (`make_s1151.py`):
the block `block_s1151.py` before the run section; the page's template is RE-BOUND at load on one counted anchor (F-2038). No new
table, no data step.

**Proof:** walk 11/11 twice on the real app (made-up 2031 rows), control 7 red on the live file, 3 mutants killed (today flagged;
a voided entry counted; the table shown to Shavez); the other kits' walks on the new file: S1059 55 · S1068 20 · S1120 20 · S1126 12 ·
S1131 5 · S1142 19 · S1150 18 green; S1077 P1 and S1124 O2/X1 red BY DESIGN since S1150. Rehearsal on a made-up root; the live shape
on a copy of the live database at [3/6].

**One server line:**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1151kit && \cp -rp /root/deploy/repo/deploy_kits/S1151_FUEL_DAY_TABLE /tmp/s1151kit && bash /tmp/s1151kit/install_S1151_FUEL_DAY_TABLE.sh`

**Undo:** `bash /tmp/s1151kit/undo_s1151.sh` — rm.py back from `rm.py.bak_S1151_26d2b4b5`.
