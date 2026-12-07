# S1153_PETROL_AAJ_KAL — "Kab bhara? Aaj / Kal" on the staff petrol screen

Scan App, session 642, 07-Dec-2026. The owner's 'yes' 05:46 and 'final' 05:57 IST on the mock-up —
https://claude.ai/artifact/FoSxh5mQJrAT9bbgzzJvTy (the Petrol artboard is the specification).

**What changes:** the staff bike / scooty screen https://followup.dr-manoj.in/scanapp/rm/vehicles/log asks **Kab bhara?** with two big
buttons — **Aaj · dd-mm** (chosen) and **Kal · dd-mm** — above "Kaunsi gaadi". Petrol is saved for the day chosen; the bike's morning
meter is always today's. A 'kal' entry says so: "Scooty petrol Rs 200 — kal (06-12) ka — save ho gaya." Opened with `?kab=kal` (the
morning card's "kal petrol") the screen starts on Kal. English for him ("When filled? Today / Yesterday"). Also his Vehicles table's
per-unit line as the S1151 mock-up: "Rs 1.9 per km", a dash when there is nothing to divide (it read "Rs 0.00", seen live 06:0x).

**File:** `/root/assetapp/rm.py` e9420480 (S1151) → TO in `TO_PINS.md5`. One counted edit (`make_s1153.py`): the block
`block_s1153.py` before the run section; the screen's template, words and page_staff, and the table's template, are RE-BOUND at load
on counted anchors (F-2038). No new table, no data step.

**Proof:** walk 13/13 twice on the real app (made-up 2031 rows; reception's shared login included), control 9 red on the live file,
3 mutants killed (petrol always today; the meter dated yesterday; ?kab=kal ignored); the other kits' walks on the new file: S1059 55 ·
S1068 20 · S1120 20 · S1126 12 · S1131 5 · S1142 19 · S1150 18 · S1151 11 green; S1077 P1 and S1124 O2/X1 red BY DESIGN since S1150.
Rehearsal on a made-up root; the live shape on a copy of the live database at [3/6].

**One server line:**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1153kit && \cp -rp /root/deploy/repo/deploy_kits/S1153_PETROL_AAJ_KAL /tmp/s1153kit && bash /tmp/s1153kit/install_S1153_PETROL_AAJ_KAL.sh`

**Undo:** `bash /tmp/s1153kit/undo_s1153.sh` — rm.py back from `rm.py.bak_S1153_e9420480`; petrol entered for yesterday stays.
