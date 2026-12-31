# S1762_NK_DTH_PDFS (NK Pathology, session 829, 31-Dec-2026)

**His words, 31-Dec-2026 10:52:** "For each statement is very cumbersome. The file names are saved properly, like Ayushman TPA with the month they are for, and it means that the payment
is in the subsequent month only. So keep minimal manual work in this. Revise your flow. IPD numbers are not mentioned in the statement. Neither UHID numbers are mentioned."

**Step 1 of 2.** On `/finance/lab/dthpay`, on top: one button takes all the PDFs together. The kind (Ayushman, TPA or both) and the month of the work come from the file's name, paid the
month after. Only a file whose name does not say it is asked about. The same PDF twice is kept once. The way by hand stays, folded below.

The PDFs live in lab.db (`dthpay_in`; the nightly encrypted copy carries every `dthpay_` table) and are read by this server's own pdftotext; nothing is sent out. No case is marked paid
and no total moves by a PDF being added. Step 2 (reading the patients and matching them by name, date and amount, one tap to confirm) is built on the real files.

| file | from | to |
|---|---|---|
| finance/lab_dthpdf.py | new | see TO_PINS.md5 |
| finance/lab_dthpay.py | aeb3bf4b | see TO_PINS.md5 |
| finance/lab_door.py | e5ca4205 | see TO_PINS.md5 |

Shavez and he add; Dr Bhawna sees. No staff duty is added or moved. Undo: `undo_s1762.sh` (the table stays).
