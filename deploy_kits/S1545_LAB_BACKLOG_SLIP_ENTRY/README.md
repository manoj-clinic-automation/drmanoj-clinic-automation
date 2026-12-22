# S1545_LAB_BACKLOG_SLIP_ENTRY (NK Pathology, session 753, 22-Dec-2026; his 13:44 and 13:51)

The DTH backlog, `/finance/lab/register`, done from the hospital's slips. Each case is one card: the name, the IPD and the kind as on the slip; every test held for
the patient (Labmate's by the IPD and by the name, the statement's lines Labmate has not), each with a tick and its amount; a slip not held is added with its date
and amount. The total of the ticked ones is final and reaches the receivable, DTH payments and the discharge register. A saved case can be changed; every earlier
answer stays on record. Any case, a settled one too, is found by its name or IPD. A test saved in one case cannot be saved in another. An IPD Labmate has otherwise
goes to the lab's list "Correct in Labmate". No slip is counted any more.
Two files of `/root/finance`: `lab_register.py` 09efb4e6 -> TO_PINS, `lab_correct.py` 407e29e4 -> TO_PINS. Install: `publish S1545`. Undo: `bash undo_s1545.sh`.
Every name and number here is made up.
