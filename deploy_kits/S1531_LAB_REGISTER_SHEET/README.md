# S1531_LAB_REGISTER_SHEET (NK Pathology, session 753, 21-Dec-2026; his 20:07 and 20:09)

"Why not give them a tool sheet for PC, for ease and speed?" — mainly on the lab PC, and on any connected PC. Plan: `claude/S740_REGISTER_SHEET_PLAN.md`.

**The page** `https://followup.dr-manoj.in/finance/lab/register`: every unpaid, discharged Ayushman / TPA row of the discharge workbook not yet answered, in
the paper register's order (year, kind, S.No), a year filter, the count at the top. Each row: year, S.No, patient, IPD, admitted and discharged with the
year, the workbook's amount and its source ("Excel: Ayushman 2025-26, S.No …"), the lab visits found — Labmate with the day's Lab No., a DTH statement line
(no Lab No.), or a name-only match to check — and their total. A row where the workbook and the visits differ, or no visit was found, is shaded; "Differences
first" puts them on top. Per row: **Same**, or the register's amount and a short note — saved at once. Print. His and Dr Bhawna's **Register differs** view:
workbook, lab visits and register side by side.

The answers are the morning list's own (`lab_answer`, kind `register`; S1531 adds the fields `amount` and `note`): nothing answered on the phone is asked
again; a "No" given on the phone without a figure is shown again for the amount. Rows marked paid under DTH payments are left out, as on the discharge register.
**Who:** him, Dr Bhawna, reception, the lab staff (setting `lab.register.logins` names others; `-` = him alone). Staff screens Hindi, his and hers English.

**At install:** the register card leaves the morning list (`lab.staff.register_per_day` 2 → 0, the old value kept as `s1531.was`); links on the morning
list (top, with the count), the lab staff's tabs, reception's lab tabs, his NK page and Dr Bhawna's DTH tabs; the morning list's dates carry the year when
it is not this year. Files: NEW `/root/finance/lab_register.py` · `lab_door.py` bf72352b → TO_PINS (one MOUNTS line). `lab_staff.py` is not changed.

Proof: walk_s1531 (the real mount on made-up data, 24 checks; control = the old lab_door.py, red; 5 mutants red); S1521's 50 earlier walks on the new
files (walk_s1399's mount count now 35); reg_look (the sheet's counts on a copy of the live lab.db).
Install: `publish S1531`. Undo: `bash undo_s1531.sh`. Every name and number in this kit is made up.
