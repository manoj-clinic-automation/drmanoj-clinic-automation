# S1465_SLIP_DESK_COMPACT (the parent, S735, 18-Dec-2026)

His words: "It is too spread out and mostly used on the PC ... make it more organized and compact" (slips desk); a button to add or edit the
X-rays and procedures with their charges "from here only"; "in the clinic ID box, the default should be the next new clinic ID pre-filled,
which on enter is accepted, and on clicking it we type what we want to". FINAL on the drawing 13:56 IST.

| file | from | what |
|---|---|---|
| /root/finance/parchi_desk.py | e6a3c51c | the desk: one compact PC screen (761px and up), the "To settle" row, the next new ID, the live charge list |
| /root/finance/desk_charges.py | new | his "Charge list: add / edit" panel and its one reading door; every change goes through owner_sheets' own doors |

- A phone keeps its look and order. 761 to 1420px: Blood right under OPD, the two lists share one box with two buttons.
- Next new ID = one above the highest known before today and the new ones since (slips, blood tests, today's export); an ID more than 5 past the
  run does not move it. Over the last 30 days it would have been the one wanted 135 times in 202.
- Walk: 42/42 on made-up rows. Old files red. 14 mutants red. Browser test on made-up data: 41 checks.
- Older walks that look for `class="cols"` or for the word s960w in the page (S840 B2, S960 K16, S998 W1) read the old layout; the rest are as before.
- No table, no setting, no cron. Undo: the same line with --undo.
