# S1773_NK_DTH_ONEVIEW (NK Pathology, session 829, 31-Dec-2026)

The DTH payments page (`/finance/lab/dthpay`) said "347 to check, 138 matched" from the discharge Excel alone. It now shows the combined record (the register, DTH's sheets and all statements in hand):

- On top, two figures: paid by DTH's statements and waiting for the confirm; truly left, by the time of discharge.
- The cases found on DTH's older statements (Aug 2024 to Mar 2026) as one list with ONE button; he alone can take it back. Nothing is paid before the tap.
- Old cases asks only for those no statement has. The matched ones are a list of their own (`?show=held`), each with the way to its statement.
- The old progress bar and the empty "No statement is open" list are gone.

The older statements' matches are in the table `dthpay_seen`, their PDF in `dthpay_book` (lab.db), put there on the server; neither is in this repository. The tap writes ordinary `dthpay_line` rows, noted "older statement <month>".

| file | from | to |
|---|---|---|
| finance/lab_dthsum.py | new | see TO_PINS.md5 |
| finance/lab_dthpay.py | 381b7277 | see TO_PINS.md5 |
| finance/lab_dthpdf.py | ea3f98f0 | see TO_PINS.md5 |

W64 to W74 are new. No duty is added or moved (DUTY_MAP unchanged). Undo: `undo_s1773.sh`.
