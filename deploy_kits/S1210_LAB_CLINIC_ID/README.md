# S1210_LAB_CLINIC_ID — the patient's clinic ID kept as its own field; today's counts (NK Pathology, session 666, 09-Dec-2026)

**Why.** The owner, 12:22 09-Dec: the number staff write in brackets after a Labmate name is the patient's **clinic ID**
— Docterz files the blood report into the patient's history by it; "with this new system we can move to this for
storing patient bloodwork later on". 12:41: "complete foundation work".

**File (NK's own).** `/root/labdata/lab_reader.py` 614e776c (S1207) → TO: `bills.clinic_id` (+ index `bills_cid`) = the
LAST bracketed number in the Labmate name, exactly as typed (leading zeros kept; "(2 YRS)" is not an ID); the name itself
unchanged; a tracked bill field (an ID added later is caught and logged in `bill_changes`); filled once from the names
held when the column is added (no change logged). `reader_health.json` gains `today`: copies read today, the newest live
copy and its age in minutes, patients / slip numbers / clinic IDs today. The report gains two count lines. Counts only —
never an ID or a name in any output.

**Proof.** `walk_reader_s1210.py` 8/8 on made-up Labmate copies · 3 of 3 mutants red (notrack · nofill · first) · the
S1207 walk 11/11 and the S1204 walk 17/17 on the new reader · rehearsal DRY / red@4 / red@5 / install / ALREADY on a
made-up root. [5/6] one reader pass, then `live_s1210.py` (the column, ≥ 20 IDs, all plain numbers, today's block).

**Install:** his publish, then the one line in the installer's header. No service restart. **Undo:** `bash undo_s1210.sh`
(the column stays; the S1207 reader never touches it — walk C8).
