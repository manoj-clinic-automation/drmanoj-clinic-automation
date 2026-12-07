# S1156_VEHICLE_PAPERS_ONE — one record for the vehicle papers (the parent · S641 · 07-Dec-2026 · F-2045)

**What it does.** The Renewals list (the Scan App's `renewal_item`) becomes the only record of when a vehicle's RC, insurance and PUC run out.
Darpan's *Kaagaz ki yaad*, his *Monthly jobs* page, the jobs card, the month view's vehicle-paper line and Darpan's Aaj-ka-kaam line all read it
(through `veh_papers.py`, which calls the Scan App's own `renewals_one.py` functions — that file is not touched).

- His *Monthly jobs* page: the paper dates read-only, each with **Open ›** to `/scanapp/rm/vehicles/<vehicle>`; the dates typed on 1 Nov stay below
  as *Typed dates (history, no longer read)*; the paper lead boxes go (each Renewals row carries its own reminder days).
- Until he has answered it, a button at the top opens **One record for the vehicle papers** (`/finance/monthjobs/owner/papers`, his login only):
  A · 4 dates differ (Keep Renewals / Use the typed date — saved through `fix_expiry`, kept as a correction) · B · 4 typed but not on the list
  (Add to Renewals — through `add_vehicle_row`, under BEGIN IMMEDIATE so a double tap cannot add twice — or Leave it off) + Bike PUC with no date anywhere · C · 6 the same · **Done**. Every answer is kept in
  `mj_paper_join` (finance.db). No confirm() dialogs.
- Darpan's line `darpan.paper_renewal`: kind *sql* on the typed dates → kind *fetch* on `/finance/monthjobs/kaagaz/api/open`.
- Fail-soft: Renewals unreadable → the pages show no date (never the stale typed ones) with a red line saying so; the count door answers `{ok:false}` (Darpan's line shows a door fault, never 'nothing due'); the month view keeps its old line.

**Files** (all `/root/finance/`, the parent's): `month_jobs.py` 33fa557f → 77a1b16d · `month_read.py` 6611215f → e71831f7 ·
`aaj_duties.json` 9c9d3a2e → e25e91ef · NEW `veh_papers.py` 0c4b5c0a. Restart: clinic-finance only. No data step at install.
Writes to `/root/assetapp/assets.db` happen only when he presses Use / Add on the join page.

**Proof.** `walk_s1156.py` 23/23 (day pinned to 07-Dec) on a copy of the 07-Dec database with a made-up assets.db holding the 07-Dec Renewals rows, incl. a paper inside its reminder; control (FROM bytes) red 5/23. `gate_s1156.py` at [2/6] reads the LIVE finance.db and assets.db read-only with the kit's veh_papers.py: every active vehicle must be on the Renewals side and ≥10 papers dated, else nothing is installed. The installer also refuses if clinic-finance does not run as root.
`rehearse_s1156.sh` on a made-up root (16 paths, incl. gate red). Cold review by a sub-agent: 1 MUST + 8 SHOULD taken; the delta re-reviewed (no MUST; 4 SHOULD taken: the fault flag per request, the hub and gaadi pages say a fault, unknown vehicles marked).

**Install** (server):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1156kit && \cp -rp /root/deploy/repo/deploy_kits/S1156_VEHICLE_PAPERS_ONE /tmp/s1156kit && bash /tmp/s1156kit/install_S1156_VEHICLE_PAPERS_ONE.sh`

**Undo:** `bash /root/deploy/repo/deploy_kits/S1156_VEHICLE_PAPERS_ONE/install_S1156_VEHICLE_PAPERS_ONE.sh --undo` — the three files back,
`veh_papers.py` set aside as `.off_S1156`; Renewals rows he added stay (they are his dates).

**Other project:** reads and (on his answer) writes the Scan App's `assets.db` through its own functions — PLANNED line on board/_numbers; the Scan App chat told at close.
