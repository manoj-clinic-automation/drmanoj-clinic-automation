# S1769_NK_DTH_PAPER (NK Pathology, session 829, 31-Dec-2026)

**His words, 31-Dec-2026 14:35:** "This page has very poor formatting and it should allow printing so that staff can check it and then the page itself can be updated by me or my assistant. In it, you
have written some cases which I think they nearly match. So include them only if you think they are required." 14:36: "It will be read only on the computer."

`/finance/lab/dthpay/look`, "Check against paper", made for a computer's screen:
1. **Is this the same patient?** DTH's row and our register's beside each other; Yes, or Check on paper.
2. **Check on paper**, with an A4 print for the staff (`/look/print`, Hindi heads, boxes to tick, heads on every page, page numbers). The answer is typed beside the row.
3. **Answered**: what, note, who, when; Change.
4. **Settled without paper**, folded, with the reason.

What an answer does: a stay's answer is kept in the new table `dthlook` and changes no total, no month and no register; "Not paid" is added up on the page as still owed. A statement line's answer is the
pick of the statement's own page (S1763): the case is joined, and paid only by that statement's Confirm button.

Fewer rows: a line is matched by itself when DTH's own monthly sheet has the stay with the same rupees and the register has it too ("sheet"); when the register has the stay in two lines that together make
the rupees ("split"); when the statement pays one stay in two lines ("part"). A month mistyped in DTH's sheet is read by its file's own month. Each can be taken back on the statement's page.

| file | from | to |
|---|---|---|
| finance/lab_dthread.py | 1f805396 | see TO_PINS.md5 |
| finance/lab_dthlook.py | new | see TO_PINS.md5 |

DUTY_MAP unchanged: the answering of DTH's statements is S1763's; this is its page for the paper. The rows are kept in `/root/labdata/cache/dthlook.pkl` (0600) until lab.db changes, so the page opens at once.
Undo: `undo_s1769.sh` (the answers stay in lab.db).
