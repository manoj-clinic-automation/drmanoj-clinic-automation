# REPORT S1721_LAB_VOLUMES_REVIEW -- NK Pathology, session 818, 29-Dec-2026

**For Dr Manoj**
- The test volumes page is corrected to your review and is live since 20:04 IST. Only you and Dr Bhawna see it.
- It now shows the semi-automatic costs. The EM200 appears only on its own button and tab, marked as proposed.
- Headings, interpretations and empty lines are no longer counted; TLC, DLC and platelets count as a CBC; a lipid profile is charged once.
- April to December: 66,304 parameters became 43,687; reagents Rs 4,89,771 became Rs 5,05,457.
- To answer: does the thyroid profile also run T3 (the free profile FT3)? The page uses T4 + TSH, as you said.

**For the chat**

| file | FROM | TO (read back on the box) |
|---|---|---|
| /root/finance/lab_volumes.py | 89d36100 | 17f0e28997f350a8da021096ca71e32c |
| /root/finance/lab_test_list.py | ab3bbb0a | b37addbd1c1d11b12ae680886999df8c |

- lab.db: new column `lab_vol_month.n_cost`; Apr-Nov frozen again with a note; December live until the 1-Jan 02:40 freeze.
- Walk 54/54. Control (the live files): 18 of 54 red. The whole installer rehearsed on scratch folders and a copy of lab.db: forced red at 5 (both files put back), full pass, second run, undo.
- Backups: `lab_volumes.py.bak_S1721_89d36100`, `lab_test_list.py.bak_S1721_ab3bbb0a`, `/root/labdata/lab.db.bak_S1721_20261229_200335`.
- Restarted clinic-finance only; healthz 200; build lock released. Page, year view, Excel and the Tests and packages page read 200 from his login.

| month | parameters before | after | reagents before | after | EM200 before | after |
|---|---|---|---|---|---|---|
| Apr | 7,336 | 4,819 | 50,886 | 53,940 | 53,746 | 79,792 |
| May | 7,560 | 5,067 | 60,380 | 63,364 | 63,623 | 88,235 |
| Jun | 6,808 | 4,537 | 50,048 | 51,238 | 53,468 | 70,747 |
| Jul | 6,804 | 4,510 | 52,560 | 53,904 | 54,646 | 78,095 |
| Aug | 7,786 | 5,046 | 63,298 | 64,356 | 67,531 | 83,680 |
| Sep | 8,868 | 5,851 | 68,739 | 71,395 | 72,488 | 94,768 |
| Oct | 8,283 | 5,308 | 59,000 | 60,475 | 61,412 | 79,161 |
| Nov | 6,533 | 4,197 | 41,352 | 42,609 | 41,827 | 53,050 |
| Dec (live) | 6,326 | 4,352 | 43,509 | 44,174 | 44,268 | 56,061 |
| all | 66,304 | 43,687 | 4,89,771 | 5,05,457 | 5,13,008 | 6,83,588 |

- Tests done 21,436 -> 20,991. EM200 real volume 659 -> 1,132 a month (every blood sugar now in it) against 21,125 assumed.
- The EM200 rose because HbA1c, CRP and RA factor now carry their fixed monthly controls at the lab's own volume (his June 2026 model's sums).
- Sources: `HEALTH PLANS PLANNING 2022 MKA CALCULATIONS.xlsx` (PATHOLOGY RATE LIST) and `NK_Pathology_Internal_Cost_Profitability_Model_3_REVIEWED_CORRECTED.xlsx` (CPRT Engine, Rate List).
- **Side effect:** Tests and packages reads the same starting costs, so 15 of 53 package costs moved: 10 to 20 up where calcium or triglycerides are in it; thyroid ones 38 to 70 down (T3 / FT3 no longer added). No price changed.
- PSA 200 is from an old sheet, marked to confirm. GGT and ionic calcium are blank: their earlier figures were not the semi-automatic machine's.

**No cost yet: 64 tests, 1,178 done since April (84 tests before)**
Ionic calcium 444, glucose consumption 59, malaria QBC 57, amylase 56, beta HCG 47, lipase 46, GBP 46, malaria antigen 44, sputum AFB 41, prolactin 37, anti CCP 36,
ANA 30, APTT 25, Mantoux (A) 19, semen 15, bleeding time 14, clotting time 14, urine ketones 13, ADA 12. Under ten each: GGT, ascitic fluid, stool R/M, Gram stain,
urine pregnancy, bile pigment, bile salts, troponin T and I, ASO, magnesium, pleural fluid, CPK-MB, CPK, wet film, vaginal swab culture, vaginal smear, reticulocyte,
HLA-B27, Gram stain in fluid, CSF, sputum Gram stain, Pap smear, prostatic fraction, microalbuminuria, malignant cells, estradiol, indirect Coombs, albumin creatinine ratio,
AFB in fluid, typhidot IgM, TIBC, iron, synovial fluid and its culture, sputum, pus and blood cultures, Mantoux (C), LH, FSH, insulin, HPV, fluid cytology, FNAC.
Not asked for, on his word: urine albumin and urine sugar (in Urine R/M), urine culture (sent out).

- Numbers: kit S1721, D1749, F-2532, F-2533 (both closed by this kit). No staff duty added or moved.
- Not done: the publish (his double-click); the canon records go in at S818's close.
