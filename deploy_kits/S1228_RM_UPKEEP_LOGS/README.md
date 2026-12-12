# S1228_RM_UPKEEP_LOGS — Recurring upkeep shows the machines' service-log dates (the scooty's)

Scan App, session 676, 12-Dec-2026. His words 08:42 IST on https://followup.dr-manoj.in/scanapp/rm?view=list#rmupkeep: "it also
doesn't show scooty dec job done and 9th January due". The scooty's December service sits on its Service log (S1213: a log's
"next due"), which the portal tile (S1226) and the Vehicles page read but Recurring upkeep did not.

**What changes**
- **Recurring upkeep** (the R&M list view): under the R&M repeat jobs, a second table **From the machines' service logs** — each
  machine whose newest log names a next due: the service, the machine, last done, next due (overdue marked), done by, and
  **Log the next one** (opens that machine on the R&M page, its "+ Log a service" there). The heading counts both.
- **The R&M page**: Needs attention lists a service-log due within 30 days ("Upkeep due 09-01 · Scooty — Service (service log)");
  the Recurring upkeep tile counts them and shows the earliest next date.
- Same people as before (Shavez never sees Dr MK's own machines). Read only: nothing stored.

**File:** `/root/assetapp/rm.py` ca716e92 (S1227) → TO in `TO_PINS.md5`. One counted edit (`make_s1228.py`): `block_s1228.py` before the
run section; MAIN_TPL (two counted replacements — an anchor not found once = the section as it was, said in the log), `_ctx` and
`s1221_model` re-bound at load (F-2038). K19 = "S1228".

**Proof (cloud workspace, a code-only pack, made-up 2031 rows):** walk 10/10 twice; control 6 red on S1227's file; 4 mutants killed
(Shavez shown Dr MK's machines; every log due in Needs attention, not only within 30 days; the list not ordered by next due; the
tile's count without the R&M repeat jobs). Every other kit's walk exactly as on S1227's file. The live shape on a copy of the live
database at [3/6]. Rehearsal on a made-up root.

**One server line:**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1228kit && \cp -rp /root/deploy/repo/deploy_kits/S1228_RM_UPKEEP_LOGS /tmp/s1228kit && bash /tmp/s1228kit/install_S1228_RM_UPKEEP_LOGS.sh`

**Undo:** `bash /tmp/s1228kit/undo_s1228.sh` — rm.py back from `rm.py.bak_S1228_ca716e92`.

S1228_RM_UPKEEP_LOGS · Scan App S676 · 12-Dec-2026
