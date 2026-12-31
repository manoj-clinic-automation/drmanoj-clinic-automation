# REPORT S1777_NK_DTH_TREE (NK Pathology, session 829, 31-Dec-2026, installed 21:14 IST)

**For Dr Manoj**
- The DTH payments page now lists every unpaid Ayushman and TPA case by financial year, then month, then patient. Each opens on the same page.
- On a patient's row you enter what happened: paid by DTH, checked and not paid, patient paid cash, not Ayushman or TPA, or part of another stay. A note can be added.
- It saves on the spot and the totals above follow. Any entry can be changed.
- Shavez has the same list in Hindi. Dr Bhawna sees it and cannot enter.

**For the chat**

| file (/root/finance) | from | to (read back) |
|---|---|---|
| lab_dthtree.py | new | accc3176 |
| lab_dthsum.py | 91dcfd79 | c60252ae |
| lab_dthpay.py | d12d6428 | 0d38a5e6 |
| lab_discharge.py | b5f8acd0 | 6ba2acf3 |

- Walk: 97 of 97 on the new files; the control (live files) 11 red. The first install run stopped on 3 red checks and placed nothing: two checks needed correcting for the new list and for a repeated made-up name; the third was a page time over its limit by 0.4 s, after which the waiting cases are counted once, not twice.
- The walk now first puts the system's confirms of 31-Dec back on its own copy, because its older checks need statements that still wait.
- Backups: `finance.db.bak_S1777_20261231_210609`, `lab.db.bak_S1777_20261231_210609`, `.bak_S1777_<old pin>` beside the three files. Restarted: clinic-finance. healthz 200. Lock released.
- The list: 219 cases, Rs 3,83,300, equal to the receivable (2026-27 153, 2025-26 25, 2024-25 31, 2023-24 10). 7 of them wait for an answer on their statement and are answered there, not on the row.
- New states of `dthpay_line`: cash, other, same. DTH owes nothing for such a case; it is not counted as paid by DTH, and it leaves the receivable and the staff's pending lists.
- One register row of 2026-27 has its discharge year written as 2006; it stands under its register month.
- Off this page: the summary's four period rows and the "Old cases" box, which the list replaces. The Old cases tab stays.
- DUTY_MAP unchanged.
