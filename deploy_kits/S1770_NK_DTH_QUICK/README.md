# S1770_NK_DTH_QUICK (NK Pathology, session 829, 31-Dec-2026)

"Check against paper" (`/finance/lab/dthpay/look`, S1769_NK_DTH_PAPER) kept its rows until `lab.db` changed. The live lab.db is written every few seconds, so on the live box the rows were made again at every
opening: about ten seconds. Found after S1769 was installed; its walk ran on a copy nobody writes to.

- The rows are kept by the content of what they are made of (the register, DTH's sheets, the statements and their answers). Lab bills that came since are taken in behind the page, ten minutes apart.
- An answer is put into the kept rows, so the page after it opens at once.
- A row's number (A1, B4) is written down in the new table `dthlook_no`: when a row leaves the page the others keep theirs, so the printed paper and the screen always agree.
- The page no longer holds lab.db locked while it counts.

| file | from | to |
|---|---|---|
| finance/lab_dthlook.py | 6f008433 | see TO_PINS.md5 |

W61 to W63 are new; W61 writes a bill before every opening, as the live box does. No duty is added or moved (DUTY_MAP unchanged). Undo: `undo_s1770.sh`.
