# S1522_LAB_DTHPAY_MONTH (NK Pathology, session 747, 21-Dec-2026; his 05:32)

For the backfill of DTH's old statements: **the statement's month is enough**. The day it was paid and cheque / bank are optional, and are written later under "Change the day,
total or TDS". `lab_dthpay.py` 05e81888 -> TO_PINS. A day given must fall in the month chosen. The cases on such a statement are paid in that month.
His 05:43: Ayushman and TPA come as separate statements. Each statement is one of them (chosen when it is made); a case of the other kind is shown with a
warning and never marked by itself. Statements made before this (none was closed) get their kind when opened and changed.
Install: `publish S1522`, after S1521. Undo: `bash undo_s1522.sh`. Every name and number in this kit is made up.
