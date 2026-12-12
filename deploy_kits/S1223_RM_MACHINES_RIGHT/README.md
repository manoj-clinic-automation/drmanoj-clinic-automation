# S1223_RM_MACHINES_RIGHT — the quick log lists the right things; batteries in the flow; Back

Scan App, session 676, 12-Dec-2026. The owner's words 05:00–05:14 IST on the live quick log: UPS units missing; lab machines shown by
supplier name; 'FDR AMC'; the X-ray family (FDR detector panel with its batteries, charger cable and laptop, its own router, the DPX
printer, the X-ray machine); IFT and traction are physiotherapy in the clinic; the Mobiles to be named; why batteries separately; how to
replace a battery in this flow; no Back button; "Any new ups comes with fitted battery".

**Read first (his live records, read only, 05:0x):** the UPS units and inverters live only as places on the Batteries page; the register
names the FDR after its AMC (B-0203: AMC for the FDR SE Lite C35 and the DPX Smart); 'Aastha medical' / 'Gaurav scientific' are reagent
purchases (VIDAS TSH kit, consumables); the new LAB UPS SMALL 2026 has no purchase date, its B.L. statement line has.

**What changes:**
- The quick log's list: the UPS / inverters from the Batteries page (Online UPS — Digital X-ray, NK Pathology, DTH lab; Small UPS — Medical
  PC, Lab PC, Lab analysers …; Clinic inverter; Home inverter for him only); a place tied to a listed machine is not listed twice. The battery
  records in Machines are off the list — a battery is 'Battery' on its vehicle / UPS / machine. The X-ray family and physiotherapy under
  Clinic machine.
- 'Battery' ticked on something with a battery place → 'New battery fitted — record it on the Batteries page' (on), make / model, warranty
  months; Save records it through the Batteries page's own save (its price = Parts Rs; the old battery to history) — job and battery
  together or neither.
- A UPS comes with its battery: a UPS place tied to a machine with no battery on record gets one, fitted on the machine's purchase date or
  its B.L. statement line's date (that line's warranty) — at start, whenever the Batteries page adds a place, and now.
- '‹ Back' at the top (the form → the list → the R&M page); the phone's back gesture does the same.
- The register (data step, once; each old name kept in the row's notes): FDR AMC → X-ray — FDR detector panel (Fujifilm FDR SE Lite C35) ·
  X RAY LAPTOP → X-ray — laptop · Ift → Physiotherapy — IFT machine · Traction → Physiotherapy — traction unit · Mobile → Mobile — Samsung
  M06 5G / Mobile — Samsung Galaxy F05 (their serial field) · Beetel telephone → Beetel telephone (bought <date>) · added at the FDR's
  place: X-ray — machine · X-ray — DPX Smart printer (Fujifilm) · X-ray — router.
- His 05:45–05:48 (same data step): 'Aastha medical' and both 'Gaurav scientific' off the machine list (reagent purchases — kind
  Consumable, noted, nothing deleted); the lab's machines added as Lab Equipment — NK lab (beside 'Lab PC (NK Pathology)'): 5-part cell
  counter · Mini VIDAS · Lamuno Plus · Transasia Chem 7 analyser · Centrifuge 1 and 2 · Microscope · Incubator · Fridge · Labmate ERP
  licence (lab PC, under AMC); DTH lab (beside 'DTH lab laptop'): Transasia Chem 5 analyser · Transasia 3-part cell counter · Centrifuge ·
  Microscope · Incubator · Fridge · Labmate ERP licence (lab laptop) · Electrolyte analyser ST-200 (PSR) (billed by Gaurav, B-0191);
  two split ACs — Mitsubishi 1 ton (NK lab), Voltas 1 ton (X-ray room), both older. His 06:00: the 2026 ACs are 'Air conditioner'
  (Rs 30,000) → AC — Panasonic split 1 ton (Dr Manoj's chamber), and 'Panasonic AC' (Rs 45,000, entered twice with the same model) →
  AC — Panasonic split 2 ton (reception), its second entry Retired with a note (kept with its scan). 'Lab Equipment' always groups as Lab
  machine; an AC is an AC.

**File:** `/root/assetapp/rm.py` cebf7f38 (S1222) → TO in `TO_PINS.md5`. One counted edit (`make_s1223.py`): `block_s1223.py` before the
run section; ensure (rm_job.bplace_id), qgroup, quick_items, quick_save, _quick_page, QUICK_TPL (5 counted anchors), init RE-BOUND at load
(F-2038). batteries.py is not changed: its save_fit is called, its auto_places wrapped at init.

**Proof (cloud workspace, code-only pack, made-up 2031 rows):** walk 15/15 twice; control 13 red; 6 mutants killed (battery records listed;
the battery not recorded; a refused battery still saving the job; the statement date not read; the Lab Equipment rule out; the double AC entry not taken off). Headless screen 8/8 (Back on both
levels, the back gesture, the battery box, the save into the Batteries page). Other walks unchanged: S1220 14 · S1213 15 · S1059 55 ·
S1068 20 · S1126 12 · S1131 5 · S1142 19 · S1150 18 · S1151 11 · S1153 13 green; S1120 J2, S1077 P1, S1124 O2/M3/X1 as before; S1222's G1
red by design (traction → Clinic machine; battery records off the list). The live shape runs the data step on a copy at [3/6].

**One server line:**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1223kit && \cp -rp /root/deploy/repo/deploy_kits/S1223_RM_MACHINES_RIGHT /tmp/s1223kit && bash /tmp/s1223kit/install_S1223_RM_MACHINES_RIGHT.sh`

**Undo:** `bash /tmp/s1223kit/undo_s1223.sh` — rm.py back; the names and batteries recorded stay (the database before them is kept as
`assets.db.bak_S1223_<time>`).
S1223_RM_MACHINES_RIGHT · Scan App S676 · 12-Dec-2026
