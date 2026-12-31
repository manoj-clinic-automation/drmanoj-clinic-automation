# S1777_NK_DTH_TREE (NK Pathology, session 829, 31-Dec-2026)

Dr Manoj, 31-Dec: "Segregate unpaid by financial year, then by months, and then by patients, all expandable at same page, inline, and i should be able to add my entries there to update each". On `/finance/lab/dthpay`:

- "All unpaid cases": year, month, patient; the newest first; each with its number and rupees; everything closed until tapped. The sums are those of the receivable.
- On a patient's row: paid by DTH (month, rupees) / checked, not paid / patient paid cash / not Ayushman or TPA / part of another stay, and a note. It is saved in place; the numbers above follow. Change takes it back.
- Cash, not Ayushman/TPA and part of another stay are new states of `dthpay_line`: DTH owes nothing for the case, and it is not counted as paid by DTH.
- A case on a statement whose line waits for an answer is shown with the way to that answer.
- The four period rows of the summary and the "Old cases" box of this page went, as the list has them; the Old cases tab stays.

| file | from | to |
|---|---|---|
| finance/lab_dthtree.py | new | see TO_PINS.md5 |
| finance/lab_dthsum.py | 91dcfd79 | see TO_PINS.md5 |
| finance/lab_dthpay.py | d12d6428 | see TO_PINS.md5 |
| finance/lab_discharge.py | b5f8acd0 | see TO_PINS.md5 |

W89 to W97 are new. No staff duty is added (DUTY_MAP unchanged). Undo: `undo_s1777.sh`.
