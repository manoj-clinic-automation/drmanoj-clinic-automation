# S668 — Labmate's test masters: the group → subgroup → test hierarchy (NK Pathology, 10-Dec-2026)

*Owner: the NK Pathology chat. Status: REFERENCE for the masters page, the rate card and the reader. Basis: read-only job `20261210T075259_j_groups_S668.py` on the lab PC (07:53 IST, 10 s, agent S655.3) — master tables only, no patient table touched. Output: Drive `FromLab\results\20261210T075259_j_groups_S668.py.out.txt`.*

## 1 · How a Labmate code is built

A code like `G01S01T22` is **group G01 · subgroup S01 · test T22**. Three master tables carry the names: `Group` (24 rows, `booked_code` + `desc`), `subgroup` (72 rows, `group` + `desc`; its own `booked_code` is filled on 8 rows only — the subgroup code lives in `TEST.subgroup`), `TEST` (987 rows, `group` + `subgroup` + `tgrpcod` + `desc`, `shortname`, `meas`, normal values by age/sex, charge, `testnotinuse`). `GROUPHEAD` (19 rows) holds the short heads Labmate prints (Heam, Bio, Uri, Horm, Immu, Cult …). `PanelRates` (9,549 rows) is the rate per company category per test — the rate card.

**What the study's "booked items" were:** a bill books tests *and* the group heading of each group used — so "G02" on 447 of 710 bills means *Biochemistry appears on the report* (the heading row), not a test; "COMMENT" (group G99) is the comment line Labmate adds to nearly every report. The reader counts tests by `tgrpcod` and headings separately.

## 2 · The groups (24)

| Code | Name | Head | Code | Name | Head |
|---|---|---|---|---|---|
| G00 | PROFILE (packages) | — | G12 | Sputum examination | Sputm |
| G01 | Haematology | Heam | G13 | Pleural fluid examination | — |
| G02 | Biochemical examination | Bio | G14 | Clinical pathology | CPath |
| G03 | Urine examination | Uri | G15 | Ultrasound | Ultr |
| G04 | Stool examination | Stool | G16 | X-ray report | X-Ray |
| G05 | Miscellaneous tests | — | G17 | CSF examination | CSF |
| G06 | Hormone assays | Horm | G20 | Histopathology | Histo |
| G07 | Immunoassay | ECG (head mismatch) | G27 | Semen analysis | — |
| G08 | Immunology and serology | Immu | G11 | General blood picture | — |
| G09 | Culture and antibiotic sensitivity | Cult | G99 | Comment | — |

Groups with a name but **no code** (unusable for booking): USG guided FNAC, PFT, Bone densitometry, MER. Heads with no group row: G10 EEG, G18 Echo, G19 CT scan, G22 USG-guided. Ultrasound, X-ray (29 subgroups by body part), CT, Echo, EEG are imaging leftovers from the software's template — not the lab's work.

## 3 · The subgroups that matter for the lab (of 72)

- **G01 Haematology:** S01 Haematology general (22 tests) · S03 Differential leucocyte count (47) · S05 Special haematology (8) · Atypical cells · Cross matching.
- **G02 Biochemistry:** S01 Routine (44) · S02 Special (27) · S03 Special I (11) · Glucose tolerance test · **Blood sugar by glucometer** (the Ayushman bulk sugar line).
- **G03 Urine:** S01 Physical (the 20 sub-items seen on every urine routine) · S02 Chemical · S03 Microscopic · S05 Urine special tests (57).
- **G06 Hormones:** S01 General (35) · S02 Thyroid profile (26).
- **G08 Immunology / serology:** S01 Routine (70) · S02 (30) · S03 (21) — three subgroups all named "Immunology routine".
- **G09 Culture:** S01 (9 tests — the 25 culture profiles of S664 all point here).
- **G00 Profiles (packages), 90:** S01 (22 profiles, mostly printed as tests "T") · S02 (14, printed as panels "P") · S03 **culture profiles** (26, one test each) · S04 (2) · **S05 "NK PROFILES"** (20 — the lab's own packages; **G00S05T10 and T11 are empty**, as S664 found) · **S06 "MKA PROFILES"** (12 — the clinic's packages). Profile names are `TEST.desc` for the G00 rows; the member tests are the `profile` table's `test1…test30`.

## 4 · What this settles

1. The masters page can show **group → subgroup → test → short name** with real names, from these four tables, joined on the server from each copy (no build yet).
2. The rate card is `PanelRates` by company category — the 9 unnamed categories (C1–C9) of S664 are the `compcatid` values; the engineer's list names them.
3. The study's test counts are re-read as tests + headings; nothing in the study's findings changes.
4. Clean-up list for the engineer (one document, later): the 2 empty NK profiles · 3 identically named immunology subgroups · the 4 code-less groups · imaging groups not in use · G07's head "ECG" for the immunoassay group.

*Written at S668, 10-Dec-2026 ~08:1x IST.*
