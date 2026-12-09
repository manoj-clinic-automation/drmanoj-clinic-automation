# S1207_LAB_REQ_NO — the booking-slip number kept in the lab database (NK Pathology, session 666, 09-Dec-2026)

**Why.** The owner, 10:56 09-Dec: the booking-slip number goes in Labmate's **"Req. No"** (the staff typed it on 08-Dec
Srl 7). 11:29: "build what you proposed, as a check". The column was PROVEN on the live copy first (`j_reqno_S667`,
lab PC 10:59, counts only: `patient.Req_no`, filled 1 of 7,537, in the lab-reception slip range 8200–8299).
Found while checking: `lab_reader.py` wrote a bill's raw row only when one of its tracked fields changed — so a slip
number typed **after** the bill's first copy reached the server would never have arrived.

**File (NK's own).** `/root/labdata/lab_reader.py` 1e66b6c2 → 614e776c: `bills.req_no` (+ index `bills_req`) =
Labmate `Req_no`, normalised (8250.0 → 8250, blank → nothing); a tracked bill field (`BILL_FIELDS`), so a late entry is
caught, logged in `bill_changes` (field `req_no`) and `raw` refreshed; filled once from `bills.raw` when the column is
added (no change logged); the report's line `slip numbers in Req. No (S1207)` — filled, last 7 days, in a slip-book
range, typed late (counts only). Nothing else on a bill changes.

**Proof.** `walk_reader_s1207.py` 11/11 on made-up Labmate copies (the three ways Labmate gives the number; a late
entry caught and logged; an older copy never overwrites; the S1204 database filled from raw, once, nothing else
touched, no false change after; an old file with no `Req_no` column; the counts-only report; the undo with the S1204
reader) · the control: 3 of 3 mutants red (notrack · nofill · nonorm) · the S1204 walk on the new reader 17/17 ·
rehearsal DRY / red@4 put back / red@5 put back / install / ALREADY on a made-up root. [5/6] on the server: one reader
pass, then `live_s1207.py` (the column, ≥ 1 number, none with a decimal point, no copy in error).

**What it feeds.** Reception's own entry of Lab No. + slip no. (the next kit) is checked against this column: a slip
number staff forgot in Labmate is still known from reception's entry, and a mismatch is shown.

**Install:** his publish, then the one line in the installer's header. No service restart. **Undo:** `bash undo_s1207.sh`
(the column stays; the S1204 reader never touches it — walk W11).
