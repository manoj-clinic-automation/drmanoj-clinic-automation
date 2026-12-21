# S1532_LAB_REGISTER_LIVE (NK Pathology, session 753, 22-Dec-2026; his 04:58)

"1 april 2026 entry is a query from excel sheet data, it's Labmate data shd be available for verification?" -- The register sheet showed only the
one-time join of the workbook to Labmate (lab_k2, 08-Dec). Now, for every row, it also looks in Labmate live: the bills of the row's IPD and year
(the staff's IPD answers on the morning list included), and, when still none, a bill of the same name from two days before admission to a day after
discharge ("name only — check"). A bill shown under one row is never shown under another. An Excel discharge date before admission, or the year written
as the IPD, is said on the row. One file: `/root/finance/lab_register.py` 57f15662 -> TO_PINS. Proof: walk_s1532 (28 checks; control = the old file,
red; 8 mutants red); walk_s1531 and the mount walks on the new file; reg_look on a copy of the live lab.db. Install: `publish S1532`. Undo:
`bash undo_s1532.sh`. Every name and number in this kit is made up.
