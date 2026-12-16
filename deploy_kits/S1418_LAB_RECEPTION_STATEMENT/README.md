# S1418_LAB_RECEPTION_STATEMENT -- NK Pathology, session 725, 16-Dec-2026

His 16:14: (1) an earlier day's report still with us (an FNAC of yesterday) was nowhere in front of reception; (2) Rs 150 cash
was not in the day statement; (3) a patient entered at reception and not yet in Labmate was not in it; (4) cash and UPI not clear.

**Why.** (2) Labmate writes its receipt table only for a payment that is not cash (PaymodeMaster: 1 cash, 7 cheque, 8 UPI; the
July file: 223 of 223 lines equal their bill's receipt, 836 cash bills have none). The statement added up that table alone, so
"Cash received" was 0 every day since S1343. (3) It listed Labmate's bills only. (1) The Samples page showed one day; the
Reports page kept the earlier ones folded, and a report made outside Labmate (FNAC) had no 'given' button anywhere.

**What.** `lab_journey_web.py`: `day_money` (one sum: statement and Dr Bhawna's "yesterday"), the A4 page redrawn, `_with_us`
(every earlier report not handed over, 60 days) on Samples and Reports, `earlier_open` on the reception card.
`lab_journey.py`: `no_name`. `lab_bhawna.py`: `yesterday_cash`. `lab_activity.py`: "Dr Dr.x".

**Which money counts:** reception and Labmate agree on the total -> reception's cash / UPI split; Labmate shows no payment ->
reception's; the totals differ -> Labmate's. Every difference is marked CHECK on the patient's line.

**His 16:35:** the word "Balance" stands only where a patient owes or has paid one (no empty "Balance" column, box or line).
**His 16:36:** it also headed lists of samples not done (the lab staff's home: "Balance", "Pehle se balance", "print balance";
the morning list: "10 Balance"). Those say "pending" now: `lab_staff.py` and the parent's `staff_home.py`, words only.

Walk `walk_s1418.py` 27/27; the old files 26 red. Walk 1291's W13 posts the deposit with its patient.

**His 16:51:** a staff member's deposit is always one patient's. The Reports page took one sum against the person: no patient on the
statement, and the patient's own balance stayed open. Now `staff_dues` (lab_journey) lists whose money each one holds, on Reports and
Balance alike; each deposit is written against the patient (cash / UPI / part) and shows with name, Lab No., date, doctor, bill and
what is left on the statement, the payments page and the staff member's own account (`lab_collect.py`). A sum with no patient is
refused. Money reception marked 'to come' counts on the day it comes, even where Labmate shows the bill all paid. Walks 1345 and 1350 changed in T3-T6 (the new page) and R6 (the new field).
**17:03, the first try on the server stopped at [3/5], nothing placed:** walk_s1399 5/6 there (the red line was not printed; its speed check is the likely one); the Reports page worked out the
whole balance ledger for the new staff list and opened the database once per card (0.6 s here, the limit is 1.5 s). Now 0.1 s (it was 0.33
before this kit). The installer tries a red earlier walk three times and prints its red line.

Install: `bash install_S1418_LAB_RECEPTION_STATEMENT.sh` (DRY=1 looks only). Undo: `undo_s1418.sh`.
