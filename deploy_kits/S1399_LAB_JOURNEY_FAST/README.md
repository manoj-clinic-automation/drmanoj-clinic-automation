# S1399_LAB_JOURNEY_FAST — NK Pathology, session 719, 16-Dec-2026

Found at S1398's read-back from his login: `/finance/lab/api/bhawna_home` took 10–17 s at every open. Same answers, read quickly; nothing new on any screen.

| what | from | to |
|---|---|---|
| `/root/finance/lab_journey.py` | 6d6dc31d (S1341) | (1) `_master_sig`: whether Labmate's masters changed is read from their load stamp (`lm_master_meta`), not by adding up the length of all ~10,700 master rows at every test name; (2) `day_span`: a day's bills are read by the date index — `LIKE 'day%'` cannot use one, so each day of each page read the whole bills table |
| `/root/labdata/lab.db` | — | one small index, `test_master_asof`, made by `con()` |

Measured on a made-up database of live size: Dr Bhawna's home 6.0 s → 0.4 s, reception 0.95 → 0.07, reports 1.03 → 0.16, pending 0.38 → 0.03.

Walk `walk_s1399` 6/6 (the old file red on G3, G4; G5 by speed); mutants m1–m5 red; `walk_s1398` and the 25 earlier lab walks green; `live_same.py`: 45 days of bills, items and signatures on the live lab.db, read only — old = new before anything is placed. Undo: `undo_s1399.sh` (the index stays).
