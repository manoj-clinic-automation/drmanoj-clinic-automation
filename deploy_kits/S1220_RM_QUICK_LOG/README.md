# S1220_RM_QUICK_LOG — the repair & maintenance quick log (part 1 of 3)

Scan App, session 676, 12-Dec-2026. The owner's 'Looks right' 22:41 IST 11-Dec on mock-up v3 — https://claude.ai/artifact/Tu2kt6KQKyGKAzZFkLEKgR,
board 1 'Log a service' is the specification (D1364) — and his 'Ok build' 00:38 12-Dec. His words 21:13–22:18 11-Dec: most services have
NO bill — the technician is paid and noted; no repeat reminder; later, see when it was done on a machine and by whom (name + mobile).

**What changes:**
- **https://followup.dr-manoj.in/scanapp/rm/log** — one phone screen in English for Dr Manoj and Shavez: *Recent* (the last 3 machines),
  seven groups (Printer / computer · Vehicle · Genset / UPS / inverter · Lab machine · Clinic machine · AC / appliance · Building / wiring) and
  the group's machines → *What was done?* (several ticks; 'Other' asks a few words) → *Done by* (saved names with the mobile masked, or
  *+ New person*: name + mobile) → Parts Rs · Service Rs → Cash / UPI → *Scan slip* (the app's own scanner after Save) or *Upload scan* →
  'Today · paid by <the machine's place> · change' (date and payer: Clinic / NK Pathology / Sanjeevni / Dr MK) → **Save — Rs <total>**.
  A green line confirms; the screen stays ready for the next one.
- Each service is an **ordinary R&M job with no paper** (A-D275): the works its title, the machine, the payer its For whom, final = parts +
  service, paid cash / UPI on the day. Five new columns on rm_job (works, parts_rs, service_rs, slip_file, quick) — no new table. A new
  person is an R&M contractor with the mobile as a contact (database only, F-185).
- The R&M page gains **+ Log a service** before + New job; a quick-log job's card shows 'From the quick log · ticked … · parts … · service … ·
  slip ›'. 'Sanjeevni' is a For whom on the job card; a Sanjeevni job never takes a paper through the scan app's lanes (refused).
- **Shavez: OFF.** The switch `rm.quick_on` (absent = OFF); its button is on the screen for Dr Manoj. While ON, Shavez's bar shows
  'Log a service'. Reception never. Dr Manoj's bar is unchanged (the button is on the R&M page; the portal tile is part 3).
- The machine groups come from the register's category (a few names help: genset, UPS, inverter, printer…); the payer from the machine's place
  (D1363: the register's entity; a vehicle's own For whom).

**File:** `/root/assetapp/rm.py` 0c130ac0 (S1213) → TO in `TO_PINS.md5`. One counted edit (`make_s1220.py`): `block_s1220.py` before the run
section; ensure, _ctx, _hist_text, _place_paper, desk_for_whom, menu_items and init RE-BOUND at load, MAIN_TPL / JOB_TPL one line each on a
counted anchor (F-2038). scanner_widget.js is used, not changed. No data step.

**Proof (cloud workspace, a code-only pack of the 11-Dec bundle + the live rm.py, made-up 2031 rows):** walk 14/14 twice on the real app;
control 13 red on the live file; 3 mutants killed (the total without the service; Shavez let in with the switch off; a Sanjeevni paper not
refused). The other kits' walks on the new file exactly as on S1213's: S1213 15 · S1059 55 · S1068 20 · S1126 12 · S1131 5 · S1142 19 ·
S1150 18 · S1151 11 · S1153 13 green; S1120 J2, S1077 P1, S1124 O2/M3/X1 red by design (as before). The screen driven in a headless browser:
12/12 (pick, ticks, Other, new person, the total on Save, payer change, upload, save, Recent, scan, a refusal keeping the form). The live
shape (a copy of the live database) runs at [3/6] on the box. Rehearsal on a made-up root.

**One server line:**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1220kit && \cp -rp /root/deploy/repo/deploy_kits/S1220_RM_QUICK_LOG /tmp/s1220kit && bash /tmp/s1220kit/install_S1220_RM_QUICK_LOG.sh`

**Undo:** `bash /tmp/s1220kit/undo_s1220.sh` — rm.py back from `rm.py.bak_S1220_0c130ac0`; the services already saved stay as R&M jobs.
S1220_RM_QUICK_LOG · Scan App S676 · 12-Dec-2026
