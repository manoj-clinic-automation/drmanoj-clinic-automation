# S1322_LAB_BHAWNA_FEED — NK's part of Dr Bhawna's new portal home (NK Pathology, session 701, 14-Dec-2026)

**Why.** His 09:39: "read the parent's message about Dr Bhawna's home and build your part". The parent's S697 builds her home (owner FINAL 09:28, mock-up M2RCeCApPEmLUaUe96GUxZ). Its lab tile reads NK's data, and the parent asked for three things in `messages/parent_S697_bhawna_home_nkpath`.

**What changes.**
- `/root/finance/lab_door.py` 28f82c65 → TO: one appended mount block.
- NEW `/root/finance/lab_bhawna.py`:
  1. **`GET /finance/lab/api/bhawna_home`** — read-only JSON. It gives:
     - today's counts: samples, reported, pending, urgent;
     - **critical values not yet called**: test, value, patient, lab no, ref doctor;
     - the **URGENT** and **PENDING-TODAY** lists: name, full lab no, tests, ref doctor, DTH flag, promised-by, and the step (Sample in / Running / Entered · not printed / Printed / Sent out);
     - waiting for her signature, at Agilus (count and oldest in days), PS sheets in hand (Lab and DTH);
     - yesterday's lab cash + UPI recorded by staff against Labmate's receipts (`matches`: true, false, or null when staff recorded nothing).
     **`POST /finance/lab/api/bhawna_called`** `{bkey, rid}` records who called and when.
  2. **`/finance/lab/report?k=<bkey>`** — the report check page:
     - the readings Labmate holds, out of range in red, panic values marked CRITICAL;
     - the five steps, and who entered the readings and when;
     - **Looks right** / **Ask to correct** (with an optional note). A correction appears on the lab page and the morning list for the staff, with the name of the login that entered it, until someone taps "ठीक कर दिया ✓".
  3. **The fixed green "Portal home" bar** at the top of every lab page she opens. It is for the desk logins only, not the owner or staff, and never on the JSON.
- Who may see these: the owner always; the desk logins (bhawna) while `lab.journey.on = 1`. Everyone else gets 403.
- Its own tables in lab.db: `lab_crit_call`, `lab_rep_check`. Labmate's tables are never written.

**Critical (panic) limits.** These are conservative defaults by test name, unit-aware: Hb < 7 or > 20; platelets < 20,000; WBC < 2,000 or > 30,000; K < 2.8 or > 6.2; Na < 120 or > 160; glucose < 50 or > 400; creatinine > 7; calcium < 6.5 or > 13; INR > 5. The finance setting `lab.critical.rules` (JSON) replaces them with Dr Bhawna's own limits.

**Proof.**
- `walk_s1322.py` 7/7 through the real mount; the old file goes red on B1–B6.
- The S1317, S1312, S1311, S1308, S1304, S1291, S1293, S1295, S1297, S1301, S1302 and S1303 walks are green on the new files.
- `control_s1322.py` 8/8 red.

**Undo:** `bash undo_s1322.sh`.
