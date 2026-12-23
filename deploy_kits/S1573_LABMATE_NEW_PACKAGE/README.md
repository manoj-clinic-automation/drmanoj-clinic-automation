# S1573_LABMATE_NEW_PACKAGE (NK Pathology, session 761, 23-Dec-2026)

His 21:00 "ADD IT": his MKA set PP3 (Rs 4,400, 10 tests) is no package in Labmate, so the staff book its tests one by one. The For Labmate page
(`/finance/lab/tools/labmate`) now also asks support to MAKE such a package: in MKA PROFILES (G00S06), named exactly as his set, at his rate, with every test by
its Labmate code -- on the page ("New packages to make"), in the message to copy and in the Excel file (sheet "New packages to make"). The sets asked for are named in
the setting `lab.labmate.newpack` (names joined by |; PP3 when it is not set; '-' = none); a set Labmate already carries, or one never looked at on the masters page,
is not asked for. The line leaves by itself when Labmate has a package of that name; from then on its tests are checked like any other package's.

One file of `/root/finance`: `lab_labmate.py` 82d83497 -> TO_PINS. Install: `publish S1573`. Undo: `bash undo_s1573.sh`. Every name and number here is made up
(made/: the same two frozen lists as S1478's, no patient).
