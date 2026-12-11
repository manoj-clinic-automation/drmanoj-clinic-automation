# S1213_RM_TOP_BLOCK — Repairs & upkeep at the top of every vehicle and machine page

Scan App, session 671, 11-Dec-2026. The owner's OK 10:11 IST on the mock-up https://claude.ai/artifact/WfAjKm2kLBeRTZPTqaEfgv
(the Scooty, Genset and Bike boards are the specification) and his words 10:13–10:16 on the bike meter. F-2101 / A-D271.

**The cause (read live 10:0x):** his scooty repair of 09-Dec was saved in the machine page's older **Service log** (service_logs).
R&M never read that table, so the vehicle page showed nothing and its next due (09-01-2027) reached no list.

**What changes:**
- Every vehicle page (https://followup.dr-manoj.in/scanapp/rm/vehicles/<key>) and every machine page (https://followup.dr-manoj.in/scanapp/assets/<id>)
  opens with **Repairs & upkeep**: next due (amber within 30 days, red when past), last repair / service, open jobs, this year's spend,
  and one list of every entry — R&M jobs and Service-log rows — newest first (8 shown, the rest by "older ›"); "+ Repair / service"
  opens the job form with that machine chosen; "All repairs of this vehicle / machine ›" the R&M list filtered to it.
- A Service log's next due (the newest log of a machine that names one, from 01-12-2026) becomes ONE item on the Renewals list
  (source rm_log; group Vehicle for a vehicle, else Clinic). A newer log moves it; his Done on Renewals is followed; when no log names a date the item it made is closed.
- The old "Service & repairs" section at the bottom of the vehicle page (and its wrong "every 6 months" line) and the R&M fold at the
  bottom of the machine page go — the block replaces them. The Vehicles list card and his table count the Service logs too.
- Bike meter: a reading lower than the last one stays refused; the message is now
  "रीडिंग X पिछली Y (date) से कम है — सही रीडिंग लिखें।" The same reading as yesterday is saved (0 km), as before.

**File:** `/root/assetapp/rm.py` e4c73330 (S1153) → TO in `TO_PINS.md5`. One counted edit (`make_s1213.py`): `block_s1213.py` before
the run section; everything else RE-BOUND at load (F-2038). `asset_machine.py` 542e2649 is not changed — its `sections` is wrapped at init.
One new table `rm_logrenewal`. Data step: `rm.py --sync` once (the Renewals list brought level).

**Proof:** walk 15/15 twice on the real app (made-up 2031 rows), control 12 red on the live file, 3 mutants killed (the vehicle page not
re-bound; the logs never reaching Renewals; his Done not followed). The other kits' walks on the new file: S1059 55 · S1068 20 · S1126 12 ·
S1131 5 · S1142 19 · S1150 18 · S1151 11 · S1153 13 green; S1120 J2 and S1124 M3 red BY DESIGN (the old 'Next service' line and the old
Hinglish lower-reading words); S1077 P1 and S1124 O2/X1 red by design since S1150. S1072's old walk: G5 (the old fold) by design, its other
11 reds as before this kit. Live shape on a copy of the live database at [3/6]. Rehearsal on a made-up root.

**One server line:**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1213kit && \cp -rp /root/deploy/repo/deploy_kits/S1213_RM_TOP_BLOCK /tmp/s1213kit && bash /tmp/s1213kit/install_S1213_RM_TOP_BLOCK.sh`

**Undo:** `bash /tmp/s1213kit/undo_s1213.sh` — rm.py back from `rm.py.bak_S1213_e4c73330`; the Renewals items the logs made stay as rows.
