# S1513_LAB_DISCHARGE_TEST_NAMES (NK Pathology, session 746, 20-Dec-2026; his photos of 12:06) -- a fault repair

**Sukhveer's discharge screen ("देखकर पक्का कीजिए") showed Labmate codes for the tests** (G01S05, G17S01T05, G99S01T01 ...): it listed every result
line of each bill from Labmate's old, partial name list. Read from his login 12:2x: of 260 lab pages only this one did (the Labmate list shows codes
beside names by design); both discharge Excel files clean.
- `lab_staff.py` c02d4b36 -> e750b91a: `test_words` words each bill as the DISCHARGE REGISTER does (lab_discharge.billed_items: what was billed,
  a package with its tests, full names -- the words of Dr Bhawna's register and both Excel files); where the register cannot word a bill, its lines
  with the complete name list, never Labmate's comment lines or the collection charge. `card_words`: the cards' short words of the same bill.
- `lab_bhawna_more.py` 1028627b -> 1c9db1bd: Dr Bhawna's admission page takes the short words (it patched the codes over before).
- `walk_s1513.py`: every IPD's discharge screen (staff, owner) and her admission page (her, owner), old beside new, the tests' words masked: alike;
  on the new files no code left, every bill worded as the register, her page in the short words. On the made-up root: 14 codes -> 0. Mutant m2 its control.
- `fold_look.py`: every lab page, the same masks, alike. The 50 earlier walks green (S1446, S1469, S1472 hold the two wordings).
- Before or after S1510: either (its two files are accepted at both pins).

Install (the box): in Termius `publish S1513`. Undo: `bash undo_s1513.sh`. Every name and number in this kit is made up.
