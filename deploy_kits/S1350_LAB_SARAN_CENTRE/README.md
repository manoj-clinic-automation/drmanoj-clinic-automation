# S1350_LAB_SARAN_CENTRE — NK Pathology, session 708, 15-Dec-2026

His FINAL 05:43 on the canvas `L52jRA3pChfrw53VVwxyMY` (Saran Hospital — its own centre; cash only; other rows stay "Lab counter"). Needs S1348 installed first. Closes F-2181.

| what | from | to |
|---|---|---|
| `/root/finance/lab_door.py` | 7ee0d99a (S1348) | one appended block that mounts `lab_centre.py` (any fault: everything else as before) |
| `/root/finance/lab_centre.py` | — | NEW. Saran Hospital (Dr G.S. Khanduja) recognised from Labmate's referrer or company (KHANDUJ / SARAN; never a DTH / Ayushman / TPA company) wherever NK names a bill's centre · its balances sit on the hospital: off reception's take lists, the report goes without the balance check · his balances page gains the Saran account · `/finance/lab/centre/saran[?m=YYYY-MM]` the month's A4 black-and-white statement · `/finance/lab/centre/saran/pay` cash received for a month (cash only) · a month paid in full closes its rows, a part payment carries to the next statement · module `lab.centre_statement` live, list version 6 · `python3 lab_centre.py counts <lab.db>` (the installer's read-only count) |

Walk `walk_s1350` 28/28 (the old files 19/28): S1345's harness + S1–S10. Mutants m1–m5 each red. Earlier walks green on the new files (walk_s1348 is an S1350 edition: version ≥ 5). Writes only `lab_centre_pay` (when cash is saved). Labmate is never written. Undo: `undo_s1350.sh`.
