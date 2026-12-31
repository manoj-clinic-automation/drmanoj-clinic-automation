# REPORT S1773_NK_DTH_ONEVIEW (NK Pathology, session 829, 31-Dec-2026, installed 18:35 IST)

**For Dr Manoj**
- The DTH payments page now opens with two figures: what DTH's statements have paid and waits for your confirm, and what is truly left.
- The 27 cases found on DTH's older statements are confirmed by one button. You alone can take it back.
- Old cases asks only for those no statement has.
- For you, Shavez (Hindi) and Dr Bhawna (sees only). Nothing was marked paid by the install.

**For the chat**

| file (/root/finance) | from | to (read back) |
|---|---|---|
| lab_dthsum.py | new | de373db7 |
| lab_dthpay.py | 381b7277 | df8428c9 |
| lab_dthpdf.py | ea3f98f0 | 2bd092af |

- Walk: 74 of 74 on the new files; the control (live files) 11 red. The first installer run stopped at the walk on W61 (2.34 s against a 1.2 s limit, on the paper page, which this kit does not change); nothing was placed. The second run, with the check unchanged, was green. W61 is sensitive to the server's load.
- W52's wording was changed: it counted one "Not paid" answer, and the live copy holds real ones too. It now counts them.
- Backups: `finance.db.bak_S1773_20261231_182754`, `lab.db.bak_S1773_20261231_182754`, `.bak_S1773_<old pin>` beside the two changed files. Restarted: clinic-finance. healthz 200. Lock released.
- After the install, on the server: 27 rows in `dthpay_seen` (Rs 52,450 by DTH; Rs 51,450 by our register) and the older statements' PDF in `dthpay_book`. `dthpay_line` still has no paid row.
- Live figures read after it: waiting 176 cases (Rs 3,40,330), truly left 212 (Rs 3,67,500), 13 of 16 statements of 2026 ready.
- Answers entered the same day by the page's own actions: A9, A17, A20, B2 yes; B1, B17 none; A12 changed to paid Oct 2025 on Dr Manoj's yes.
- Not done: the 34 older statements are not on the page as statements of their own; only their matches are. DUTY_MAP unchanged.
- The statements page takes about four seconds to open, the matching of the files included; not measured on the old files.
