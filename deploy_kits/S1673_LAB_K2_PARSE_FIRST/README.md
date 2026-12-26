# S1673_LAB_K2_PARSE_FIRST — the parent, S792, 26-Dec-2026 (D9_NK_REVIEW fix 5, under D1659)

NK Pathology's `/root/labdata/lab_k2.py` 6c0037df → TO_PINS: `load_statements()` reads and parses every DTH statement workbook
**before** it takes lab.db's write lock (`parse_statements`); the transaction holds only the inserts — S1653's shape for `lab_reader`.
Same rows, same answer; `load_workbook` (already parsed first), `join` and everything else unchanged. PLANNED line
`planned_S792_lab_k2` on the board; bytes read whole from the 17:09 26-Dec bundle (the first carrying /root/labdata).

**Proof:** walk_s1673 6/6 (rows equal the live file's row for row; during a 1.5 s parse another writer takes the lock; run_pass end
to end), control (the live file) red; rehearsal 12 cases. No restart.
**Install:** `publish S1673` — or after the double-click:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1673_LAB_K2_PARSE_FIRST/install_S1673_LAB_K2_PARSE_FIRST.sh`
**check: lab-lock** (lab.db's lock times on the card).
