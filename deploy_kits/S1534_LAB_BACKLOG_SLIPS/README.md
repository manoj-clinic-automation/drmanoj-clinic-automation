# S1534_LAB_BACKLOG_SLIPS (NK Pathology, session 753, 22-Dec-2026; his 06:35 - 07:07)

The backlog of unpaid Ayushman / TPA cases settled from the DTH requisition slips. Mock-up X7kjcVsueQKV4DkkaXhbrA. `/finance/lab/register`:
the staff at NK count the slips of an IPD in the month's bundle and tap the box ticked; at DTH they look in DTH's register only for a case the slips did
not settle, or copy the IPD where the Excel has it wrong. They see no amount and decide nothing. The system settles what agrees; a case whose Excel and
Labmate already agree by the IPD needs nobody. The rest are decided by him or Dr Bhawna (Labmate's amount, the Excel's, another, no test; the kind as
ticked; can be opened again). The cases the staff once called "same" while Labmate differs are on the list too (his 07:21).
A decision reaches the receivable, DTH payments, the discharge register and its Excel; the `admissions` table is never written.
One file: `/root/finance/lab_register.py` 26c66151 -> TO_PINS. Install: `publish S1534`. Undo: `bash undo_s1534.sh`. Every name and number here is made up.
