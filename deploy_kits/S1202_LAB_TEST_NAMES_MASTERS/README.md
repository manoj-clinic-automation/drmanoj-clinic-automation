# S1202_LAB_TEST_NAMES_MASTERS — his register names each visit's tests from Labmate's own lists; Rs 0 shown as a dash (NK Pathology, session 664, 09-Dec-2026)

**Why (F-2081, the S1201 follow-up).** S1201 proved Labmate's shape on the live copy (22:16 08-Dec): a test is group +
subgroup + Tgrpcod (G01S01T13 = ESR); a sub-test / group billed whole carries its own Charge; a package is a G00 TEST
row whose members are `profile.Test1..30`; `resultvalue1.BookingTestCode` = the billed PACKAGE (G00S01T09 = CBC on
63,039 lines), blank = a single test. S1197 had read it as "the billed test" — its gate went red and it put itself back.
Read first: `drill_S1199.txt` PASS 03:20 09-Dec (his paste 05:13).

**Files (NK's own).**
- `/root/labdata/lab_reader.py` f9a8af93 → TO: `bill_tests.booked` = BookingTestCode on every read — `''` for a single
  test (read), NULL only where a copy has no such column (never read); the reader's own INSERT names its five columns;
  a ONE-TIME fill from the copies held (newest live per source + every archive in keep/; resultvalue1 only; no bill
  touched); the report line "result lines read for their package (S1202)". (S1197's reader change, carried; its
  meaning corrected.)
- `/root/finance/lab_discharge.py` 70715951 → TO: a Labmate visit = its packages, each "NAME (its own members met)" — a
  nested package named as a member (CBC inside a health check), a heading line (G01) and a comment (G99) never an
  item — and its single tests by the item billed whole (sub-test with a Charge, with its group in front; else the
  test; else the group), all from `lm_master`; items joined by "; ". A bill with a line never read keeps S1196's
  reading. The Excel carries the same words. No bill number anywhere (D1328).
- `/root/finance/lab_masters_page.py` e6690c55 → TO: a Labmate Charge of 0 (a test or package billed only inside a
  package) is no rate — drawn "—", never a difference, never "Labmate charges ₹0".
- Untouched, checked at their live pins: `lab_door.py` fcd4d5e6 · `lab_staff.py` 3bc49ce0 · `lab_k2.py` 6c0037df.

**Proof.** `walk_s1202.py` 25/25 (made-up lab.db in the proven shape, through the real Flask mount; the masters page
too) · `walk_reader_s1202.py` 8/8 (made-up Labmate copies; the fill once; a copy gone; a copy with no column; the undo
then the S1193 reader) · the control 17/17 mutants red · rehearsal DRY / red@4 put back / red@5 put back / install /
ALREADY on a made-up root. [5/6] on the server: one reader pass (the fill), then `live_s1202.py` — every figure equal to
the database; Labmate's lists there; ≥ half the visits named from them; ≥ 19 in 20 items named; packages shown; no font
name; no Labmate ₹0 left on the masters page.

**Install:** his publish, then the one line in the installer's header. **Undo:** `bash undo_s1202.sh` (the three files
back; `bill_tests` back to five columns inside the reader's lock).
