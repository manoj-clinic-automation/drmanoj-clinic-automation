# S1131_VEHICLE_PAPERS — the vehicle pages' papers: Open and Done ✓ (V4b, part 1)

Scan App, session 631, 06-Dec-2026. V4b part 1 of `S624_VEHICLES_RENEWALS_PLAN` — board 2 of the FINAL mock-up v2
(https://claude.ai/artifact/JufALunn6HpgBJJq5Jrqi7), his "go" 13:25 IST.

**What changes:** on each vehicle's page (e.g. https://followup.dr-manoj.in/scanapp/rm/vehicles/scooty) the Papers table's Scan column
says **Open** when a paper is kept with that paper's Renewals row (S1130), else "not on file"; its last column is **Done ✓**, opening that
row's form on the Renewals list (unfolded, scrolled to). A paper with no row on the list keeps "Renewals ›". The note under the table says
so. The Renewals page unfolds the row a link names (`#s1130x<id>`).

**Files:** `/root/assetapp/rm.py` e3e22ff5 (S1126) → fabfa286; `/root/assetapp/renewals_one.py` ff3a02f1 (S1130) → 146fb889
(`TO_PINS.md5`). Counted edits (`make_s1131.py`): rm.py R1 `papers()` carries the kept paper's id (renewals_one.paper_of, read only) ·
R2 the two cells · R3 the note; renewals_one.py N1 one line of the page's own script. No table, no data step.

**The desk's "this looks like the X renewal" line is part 2** (sorting_desk.py — 5 patches since a whole read: read whole first, in a
fresh session).

**Proof:** walk 5/5 on the real app (made-up rows, a made-up kept paper), twice; control 2 red on the live files (A0 · V2 · V4 green on
both, by design); 2 mutants killed; S1130 20 · S890 27/28 (B4, the words "Mark renewed") · S1126 12 · S1124 17 · S1120 20 · S1059 55 ·
S1068 20 · S1077 18 on the new files; rehearsal on a made-up root (3 parts); the live shape at [3/6] opens every vehicle page on a COPY
of the live database (Done ✓ links = papers on the list, Open links = papers kept). No warning from either file under `python -W error`.

**One server line:**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1131kit && \cp -rp /root/deploy/repo/deploy_kits/S1131_VEHICLE_PAPERS /tmp/s1131kit && bash /tmp/s1131kit/install_S1131_VEHICLE_PAPERS.sh`

**Undo:** `bash /tmp/s1131kit/undo_s1131.sh` — both files back from their `.bak_S1131_*`; nothing else to put back.
