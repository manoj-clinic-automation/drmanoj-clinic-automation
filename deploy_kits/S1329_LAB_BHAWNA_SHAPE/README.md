# S1329_LAB_BHAWNA_SHAPE — F-2162: Dr Bhawna's lab tile gets its data (NK Pathology, session 702, 14-Dec-2026)

**Why.** Her new portal home (the parent's S1321, live 09:56) reads `/finance/lab/api/bhawna_home` in one exact shape
(the parent's addendum `messages/parent_S697_bhawna_home_nkpath_2`). S1322 answered in its own first shape, so her
tile still says "Lab data coming" (F-2162). His word 12:45: samples entered late evening or at night and not yet
reported must be on the morning screens. His "ok" 12:52.

**What changes.** `/root/finance/lab_bhawna.py` d755ef5f → 66c4b2ba only. Nothing else.
- The JSON in the parent's shape: `critical[{id, test, value, name, lab_no, doctor}]` + `called_url` (POST `{id}`);
  each row `{name, lab_no (full), tests (text), doctor, dth, due, late_min, step, url}`; pending at most 2 +
  `pending_more`; `to_sign_url`; `agilus{n, oldest_days, url}`; `money{total_p, matches, url}`. S1322's keys stay
  beside them (`lab_no_short`, `tests_list`, `ref_doctor`, `promised_by`, `report_url`, `yesterday`, ...).
- **Carried:** a sample of the last 3 days (finance setting `lab.carry.days`) not yet printed, handed over or sent
  out stays on her urgent / pending list, first; its time slot says when it came in ("yday 21:40"). Read only — the
  journey's own last match (`lab_match`) is read for past days, nothing re-matched or logged.
- **Long tests** (his word 13:00): a test whose own time is over a day (culture ...) or has no fixed time (FNAC,
  Pap smear, biopsy / histopathology, cytology — setting `lab.variable.tat`) is carried up to 30 days
  (`lab.carry.days`); while in its time it shows "due 16-12", the variable ones "variable · day 4", and they come
  after today's on her list. Ordinary tests are carried 3 days (`lab.carry.short`). Sent out (Agilus) stays in the
  Agilus count. `pending_all` gives the whole list (for the staff homes next).
- NK's own "Portal home" bar is removed: the parent's S1321 draws it on every lab page she opens.

**Proof.** `walk_s1329.py` 7/7 twice through the real Flask mount on a made-up lab.db (W1 the parent's keys, every
url under /finance/lab . W2 carried: last night's unprinted sample first with "yday 21:40", printed and 5-day-old
ones not, setting 7 → 2, 0 → none, no event or match written . W3 Called with `{id}` . W4 no NK bar . W5 who may .
W6 Labmate untouched . W7 long tests: culture 'due dd-mm', FNAC 'variable · day 7', a 9-day culture over due, a 5-day ordinary test not carried); the old file 2/7 (the control). Earlier walks on the new file, each equal to the old file:
S1311 6/6 · S1304 22/22 · S1291 22/22 · S1293 16/16 · S1295 8/8 · S1297 18/18 · S1301 22/22 · S1302 11/11 · S1303 5/5.
S1322's own walk is 5/7 on the new file BY DESIGN (B2 asserted the short lab no, B6 NK's bar). S1308's S1 is red on
the old and new file alike (time of day), S1312/S1317 do not import this file.

**Install.** His publish, then the one line in the installer's header. Undo: `undo_s1329.sh`.
