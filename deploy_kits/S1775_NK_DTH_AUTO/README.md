# S1775_NK_DTH_AUTO (NK Pathology, session 829, 31-Dec-2026)

Dr Manoj, 31-Dec: a confirm with nothing to check is no check; the system can confirm what agrees, and only the differences should come. So, on `/finance/lab/dthpay`:

- A statement whose lines add up to its printed total is confirmed by the system (login `system` on the statement, its lines and the log) as soon as its PDF is read.
- A line is marked paid by itself when its case is found and the rupees are ours, or a person has answered it before. A case the Excel has as paid is not asked.
- The rest is one short list, one tap each: another amount (paid, or keep it unpaid), a doubtful name (same patient or not), no case or more than one (choose it, type the IPD, or not with us). Until then the case stays owed and the statement's total stays whole.
- Every answer can be changed. He alone takes a whole statement back, and the system then leaves that one to him.
- A statement that does not add up is named in the list and confirmed when its total or line is put right.

| file | from | to |
|---|---|---|
| finance/lab_dthauto.py | new | see TO_PINS.md5 |
| finance/lab_dthsum.py | de373db7 | see TO_PINS.md5 |
| finance/lab_dthread.py | 95cbf535 | see TO_PINS.md5 |
| finance/lab_dthpay.py | df8428c9 | see TO_PINS.md5 |
| finance/lab_dthpdf.py | 2bd092af | see TO_PINS.md5 |

W75 to W88 are new; the older checks walk the way by hand, which stays for a statement taken back. The install itself confirms nothing. No staff duty is added (DUTY_MAP unchanged). Undo: `undo_s1775.sh`.
