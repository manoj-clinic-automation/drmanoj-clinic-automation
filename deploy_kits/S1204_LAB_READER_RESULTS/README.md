# S1204_LAB_READER_RESULTS — the lab database completed: results, print times, the activity log, receipts' logins (NK Pathology, session 665, 09-Dec-2026)

**Why.** The owner, 08:15 and 08:55 09-Dec: "complete the lab database" — "write reader part". S664's survey found what
Labmate holds; **every column used here was proven on the live copy** by `j_prove_S665` (lab PC, 08:43 09-Dec, counts
only): `resultvalue1` 126,560 lines (27 columns; its own `ID`; 131 bills carry the same test twice) · `patient` 7,537
bills (`ReportPrintDatetime` 6,977 · `ReportRePrintDatetime` 2,185 · `ReportingDateTime` 7,044 · `DeliveryDateTime`
7,515 · `printed` · `User_Id` · `Machine_name`) · `Lab_moniter` 11,604 rows (its own unique `ID`; money as text with
commas; `M_Date` + `M_time`) · `receipt` 507 (`User_Id`, `Cancelflag`) · `TEST.meas` (unit) on 152 of 987 tests.

**Files (NK's own).**
- `/root/labdata/lab_reader.py` f95bb414 → TO: part 3, additions only — `lm_results` (every result line by Labmate's
  line ID: value, unit from `TEST` group+subgroup+Tgrpcod → `meas`, normal range, reported time or Labmate's note,
  login, printed, billed package; a bill's lines replaced together when a newer file differs; an older file never
  overwrites) · `lm_report` (per bill: printed, first print, last reprint, reporting, promised, login, PC) ·
  `lm_activity` (Labmate's log, **append only**: a row gone from Labmate is kept and marked `gone_at`; an altered row
  keeps its first values, marked `altered_at`; live copies only) · `lm_receipt_user` (rebuilt from `receipts`); a
  one-time fill from the copies held (setting `part3_rule` = S1204); the report's four new count lines. Nothing an
  existing table holds changes.
- `/root/labdata/lab_state_export.py` c3843fc6 → TO: `KEEP` + `lm_activity` — the log is the server's own record (a
  row removed inside Labmate exists nowhere else), so it rides the nightly encrypted bundle. Results and print times
  are NOT exported: they are rebuilt from Labmate's own copies.

**Proof.** `walk_reader_s1204.py` 17/17 on made-up Labmate copies in the proven shapes (results by line ID, units, notes
vs times, archive precedence, print times, the log's time, live-only log, receipts, a newer copy changing / removing /
altering, the one-time fill once and no bill touched, the counts-only report, the nightly carrying the log and no
result, the undo with the S1202 reader) · the control: 7 of 7 mutants red (nogone · older · nounit · archlog · noonce ·
pairkey · noexport) · rehearsal DRY / red@4 put back / red@5 put back / install / ALREADY on a made-up root.
[5/6] on the server: one reader pass (the fill), the nightly copy made once, `live_s1204.py` — the counts against the
proven minimums, result lines with no bill counted (at most 20 — the first live run found 1, a bill deleted inside Labmate), the nightly copy holding every log row and no result or bill.

**Install:** his publish, then the one line in the installer's header. No service restart. **Undo:** `bash undo_s1204.sh`.
