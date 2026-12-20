# S1521_LAB_DTH_PAYMENTS (NK Pathology, session 747, 20-Dec-2026; his 20:59 and 21:01, on the drawing v7)

DTH's payments for the Ayushman and TPA cases. **Shavez and Dr Manoj enter, Dr Bhawna sees**; others are added on Who has what. The staff's pages in Hindi, theirs in English.
- NEW `lab_dthpay.py`: `/finance/lab/dthpay` (the statements) . `/s?id=` (one: its scan, the IPD numbers and what DTH paid, sugar, cash patients; it closes only when the total
  matches) . `/old` (the cases the discharge Excel holds as unpaid, checked once) . `/diff` (DTH paid another amount; he accepts or asks) . `/file?id=` (a photo or PDF).
- The IPD number is the main box. A second box (name or UHID) finds a case with no IPD, or tells two years' same number apart. One case alone is marked at once; else he chooses.
- `lab_month.py`: the receivable is the Excel's unpaid cases AND the discharges marked since, less those paid here; DTH's closed statements stand in My revenue and the year.
- `lab_discharge.py`: the register shows a case paid here as paid. `lab_door.py`: one mount line.
- `/root/labdata/lab_state_export.py`: **the nightly encrypted copy kept only the tables of 08-Dec**; reception's entries, the payments taken and the taps were not in it. Now every
  table of NK's own is, by its name, the scans too; a mobile number kept 7 days here is blanked there.
- Own tables: dthpay_stmt, dthpay_line, dthpay_file (the scans), dthpay_log. Nothing is deleted: a line taken off is marked, with who and when.

Install (the box): `publish S1521`, after S1520. Undo: `bash undo_s1521.sh` (what was entered stays). Every name and number in this kit is made up.
