# REPORT: S1769_NK_DTH_PAPER and S1770_NK_DTH_QUICK (NK Pathology, session 829, 31-Dec-2026)

**For Dr Manoj**
- The page of cases to look up on paper is made again for the computer, and is called "Check against paper" (`https://followup.dr-manoj.in/finance/lab/dthpay/look`).
- Of its 60 rows, 24 are left for paper. 17 were settled from our own records and 19 need only your yes or no on the screen.
- "Print for the staff (A4)" gives a two-page Hindi sheet with boxes to tick. The answers are then entered beside each row, by you or Shavez. The page keeps who and when, and an answer can be changed.
- No answer marks anybody paid or changes the money received from DTH.

## The 60 rows
| group | before | settled by our data | a yes or no | on paper |
|---|---|---|---|---|
| stays not in our discharge register | 29 | 6 | 6 (₹20,200) | 17 (₹28,360) |
| statement lines with no case | 31 | 11 | 13 (₹26,830) | 7 (₹17,650) |

How the 17 were settled:
- 9 lines: DTH's own monthly sheet has the patient with the same rupees, and so has the register.
- 1 line: the register has the stay in two rows, which together make the rupees.
- 1 line: the statement pays one stay in two lines, which together make the register's rupees.
- 5 stays: a date was mistyped in DTH's sheet; the register has them on the right date.
- 1 stay of 14-Dec-2026 waits for DTH's December sheet, which has not been loaded.

They are listed under the folded "Settled without paper" with the reason. The 11 lines are matched only; each can be taken back on its statement's page, and is paid only by that statement's Confirm button.
January 2026 is untouched: Dr Manoj will confirm it.

## For the chat
| live file | from | S1769 | S1770 |
|---|---|---|---|
| finance/lab_dthread.py | 1f805396 | 95cbf535 | same |
| finance/lab_dthlook.py | absent | 6f008433 | a074ffcb |

- S1769: walk 60/60, control 19 red, installed 15:15 IST. Backups `lab_dthread.py.bak_S1769_1f805396`, `finance.db.bak_S1769_20261231_150929`, `lab.db.bak_S1769_20261231_150929`.
- S1770: walk 63/63, control 3 red (W61 to W63), installed 15:35 IST, healthz 200, both doors 302 without a login, lock released. Backups `lab_dthlook.py.bak_S1770_6f008433`, `finance.db.bak_S1770_20261231_152935`, `lab.db.bak_S1770_20261231_152935`. On the live data the rows took 10.5 s the first time and 0.1 to 0.5 s after that. They take about ten seconds again only when the register, DTH's sheets or a statement change.
- Why S1770: S1769 kept its rows until lab.db changed, and the live lab.db is written every few seconds, so the page still took about ten seconds. Its walk had not seen this, because nobody writes to the copy. S1770's walk writes a bill before every opening.
- New tables in lab.db, made by the page: `dthlook` (answers; an old answer is closed, never deleted) and `dthlook_no` (row numbers). Cache: `/root/labdata/cache/dthlook.pkl`, 0600.
- Looked at: made-up patients at 1600, 1366 and 1280 wide and as an A4 PDF. The live page was not opened with anybody's login.
- **Number clash:** the parent also has an S1769 (`S1769_SPINE_RETURNS_KEPT`). Its note asking for a new name was read only after S1769_NK_DTH_PAPER was installed, so both keep their names. Always use the whole name.
- **GitHub:** a publish at 14:49 took an unfinished copy of S1769_NK_DTH_PAPER. The next publish puts the installed one there.
- DUTY_MAP unchanged: answering DTH's statements is S1763's work and this is its page for the paper; no new duty with a due date.
