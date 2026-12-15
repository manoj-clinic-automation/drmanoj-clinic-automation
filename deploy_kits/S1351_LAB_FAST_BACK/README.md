# S1351_LAB_FAST_BACK — NK Pathology, session 708, 15-Dec-2026

His "proceed" 05:56 (the entry point's item: the old-balances page's cold first load; S1348's follow-up: "Back" in English). Needs S1350 installed first.

| file | from | to |
|---|---|---|
| `/root/finance/lab_door.py` | 4d516bdb (S1350) | one appended block that mounts `lab_fast.py` |
| `/root/finance/lab_fast.py` | — | NEW. The old-balances page's past days (S1341's per-day lists) also kept on disk in `/root/labdata/cache/bk/<day>.pkl` (folder 700, files 600), shared by every finance worker and kept across restarts; rebuilt only when that day changes (S1341's own signature) or after 6 hours; any fault → S1341 exactly. The page's answer is unchanged. |
| `/root/finance/lab_alerts.py` | 4e72e86c (S1348) | "‹ Back" in English on Dr Bhawna's alert pages; Sukhveer's Hindi page unchanged |

Walk `walk_s1351` 15/15 (the old files 10/15): S1341's F checks (S1351 edition: F3 clears the disk copy too) + K1–K6. Mutants m1–m4 each red. Earlier walks green on the new files. Labmate is never written. Undo: `undo_s1351.sh` (also removes the cache folder).
