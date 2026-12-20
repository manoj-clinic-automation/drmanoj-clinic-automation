# S1519_TASKS_REFINED -- his own lists, the jobs he gives, messages (the parent, S743, 20-Dec-2026)

His "Final" 19:41 IST on the mock-up 7b60fade. One page, `/finance/tasks`: **Mine** (his own checklists, private to his login; Voicenotes lines come to the top of the first list),
**Jobs** (given to one, several or 'either one'; seen; another day asked and allowed; change, give to another, remind, remove), **Messages** (who has read; answers).
The staff's side, `/finance/tasks` on their login and the top of Aaj ka kaam: one compact line for each job. A line on every staff home while something waits. The portal's Tasks tile.

| file | was | is |
|---|---|---|
| `/root/finance/task_desk.html` | new | d41e4909 |
| `/root/finance/task_staff.html` | new | 9d204431 |
| `/root/finance/task_desk.py` | new | d723feb5 |
| `/root/finance/aaj_kaam.html` | 4b24dd0a | c9606f0f |
| `/root/finance/aaj_panel.html` | 6ea5fb34 | 29e2029e |
| `/root/finance/aaj_kaam.py` | e594de83 | 5bbeb6ef |
| `/root/finance/escalate.py` | e57e96b8 | 60361c97 |
| `/root/finance/home_foot.py` | 2c3a23c0 | c34f82a5 |
| `/root/finance/owner_console.py` | df3ac225 | c02fa5e1 |
| `/root/portal/portal.py` | 6679696c | f3fbaff2 |

`/root/finance/task_fonts/`: Hind and Poppins (SIL Open Font License 1.1, Indian Type Foundry), Latin and Devanagari, 12 files.

The store: `aaj_task` and `aaj_task_note` as before (every old reader stands), + `task_x`, `my_list`, `my_item`, `task_msg`, `task_msg_to`, `task_msg_say`, `task_photo`, `task_push`.
Phone alerts: a row of `task_push`, sent by `task_desk.py --send` through the portal's `ring_common.push_user`; `escalate.py`'s five-minute run sends what waits, rings his 'Remind' lines from 08:00
and a late job's holder once a day, one hour after the punch, when the same job reaches his 'Staff jobs late'. Alerts off: `/root/finance/_off/S1519_PUSH_OFF`.
The old 'September, for you' list is gone; the staff's daily lists keep their own page, `/finance/aaj`.

Proof: walk 90/90 on made-up people (22 mutants, 20 red, two equal in effect), the page clicked through 38/38 in a browser, no text over another at 11 widths (and 3 letter sizes), the real finance app on a
copy of the 20-Dec database, rehearsal dry / red4 / red5 / door / log / install / again / undo / drift.
Papers: `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S743\s1519\`. Undo: the installer with `--undo` (the new tables and what is in them stay).
