# REPORT S1723_LAB_COSTS_IN_FORCE (NK Pathology, session 818, 29-Dec-2026)

- 15 tests now carry the cost from the purchase bills. The 2022 sheets' costs were already in force (S1721).
- Each shows the bill it is from. The old cost is kept, and all of it can be taken back.
- Reagents since April: Rs 5,05,457 -> Rs 4,51,321 on the semi-automatic. The cost of 34 packages moved.
- Tests sold in bottles were left as they are: how many ml one test uses is not known.

## For the chat
| live file (/root/finance) | FROM | TO, read back |
|---|---|---|
| lab_master.py | 589650eb | 7cae3b0a |
| lab_test_costs.py | 9b1aaa8b | 64407901 |

| test | cost before | now | source |
|---|---|---|---|
| Malaria antigen card | none | 14 | bill 2560 |
| Beta HCG | none | 185.84 | bill 2560 |
| ASO | none | 29 | bill 1860 |
| ESR | 5 | 6.50 | Prachi, 10 Dec |
| HbA1c | 200 | 94.48 | bill 2560 |
| TSH | 75.50 | 49.88 | bill 1673 |
| T4 | 48 | 49.88 | bill 1226 |
| Thyroid profile | 123.50 | 99.76 | T4 + TSH |
| Free thyroid profile | 151 | 125.38 | FT4 (June 2026 sheet) + TSH |
| Vitamin D | 224 | 283.50 | bill 1992 |
| Vitamin B12 | 221 | 210.01 | bill 1673 |
| Anti HCV | 85 | 23.50 | bill 1037 |
| HIV | 85 | 22.50 | bill 1442 |
| VDRL | 15 | 3.56 | bill 1860 (RPR) |
| Typhidot | 125 | 22.50 | bill 2560 |

- Installed 20:46 IST under the build lock (released). clinic-finance restarted, healthz 200, doors 302 unsigned, the log clean, the pages 200 from his login.
- Walk 84/84; control (the live files alone) red, 2 of 84. Rehearsed on copies: forced red put back, full pass, second run, undo (figures exactly as before).
- lab.db: 29 rows `m_cost` via `S1723`, who `claude`; Apr-Nov 2026 frozen again. Backup `lab.db.bak_S1723_20261229_204550`; files `.bak_S1723_*`.
- Undo: `bash /tmp/S1723_LAB_COSTS_IN_FORCE/undo_s1723.sh`. Undo S1723 before S1722.
- The chat's calls: the newest bill wins over the older sheets; the closed months stand on the new costs too.

## Not put in force: bottles (1 ml a test is only a guess)
Creatinine 5 (bill 1.80), SGPT 5 (8.40), urea 5 (3.84), uric acid 10 (8.33), ALP 20 (14.75), cholesterol 10 (8.67), CRP 30 (31.90), RA factor 20 (37.50), amylase none (63.25),
lipase none (121.80). SGOT, bilirubin and the rest are on no scanned page.

## The older price copies: nothing changed
- The walk-in card and website prices inside the system are dated copies (08-Dec-2026). They set no price: every test in use has one in Tests and packages.
- The public website nkpathology.com is a separate place. Read today, 17 tests differ (S1722's report said 20; three were wrong matches: haemoglobin = HbA1c, clotting time = corrected ESR,
  TSH = the thyroid profile). List / website: MP 300/200, Rh antibody titre 600/500, cross matching 200/100, Coombs direct and indirect 600/500, Hb electrophoresis 1250/860, calcium
  350/300, phosphorus 350/300, GGT 600/400, proteins A/G 450/400, LDL 300/250, total lipids 200/250, troponin T 1500/1200, B12 1100/1000, urine culture 800/600, AFB stain 300/250,
  semen 500/400. Patients see these: held for his word.

## Bills
Bill 2560's first page was scanned at 20:32 today, so it is whole. Still to come: the first pages of 1442, 1860 and 2217.
