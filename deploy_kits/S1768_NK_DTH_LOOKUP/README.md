# S1768_NK_DTH_LOOKUP (NK Pathology, session 829, 31-Dec-2026)

**His words, 31-Dec-2026 14:09:** "the other source could be the DTH monthly Excel sheets which were made ... And then we can look it up from our own physical registers also to confirm it ... we have
physical slips and the DTH physical register for the cross matching and verification where required."

`/finance/lab/dthpay/look`, "To look up": two short lists to take to the slips and to DTH's register, to print or on the phone, behind the DTH payments login.
1. Ayushman and TPA stays since April 2024 that DTH's monthly sheets (already loaded, `stmt_lines`) or Labmate have and our discharge register has not; above Rs 200; the register's nearest line is shown as a help.
2. The statement lines still to answer, each with what DTH's own monthly sheet has for that patient and day.
It reads only. No row is written, nobody is marked paid, no total changes. An entry leaves the list when the register has it or the line is answered.
No duty is added (DUTY_MAP unchanged): it is a help for the answering that S1763 brought. The door is a button on the DTH payments page.

| file | from | to |
|---|---|---|
| finance/lab_dthread.py | 00c892fe | see TO_PINS.md5 |

Undo: `undo_s1768.sh`.
