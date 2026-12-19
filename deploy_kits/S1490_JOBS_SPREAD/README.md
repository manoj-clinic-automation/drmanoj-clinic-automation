# S1490_JOBS_SPREAD — the background jobs stop starting in the same second (the parent, S738, 19-Dec-2026)

F-2316, the owner's word 15:34 and 15:36. The recording of S1479 (46 marks, 08:00 to 15:30): 38 to 66 programs at once on 2 processors; the light health page over 1 s at 39 marks, over 3 s at 9, the worst 7.0 s (09:00).

- **The crontab:** 53 repeating lines. 52 wait their own seconds first (`sleep N; ` in front of the command): same minute fields, command, log and mark. The rules and the order kept inside a round: `spread_cron.py`.
- **The medicine-order jobs rest from 9 pm to 9 am:** `order_rules` 05:30 and 09:00 to 20:50; `order_flow_due` 07:00 and 09:00 to 20:55; `order_book` 09:00 to 20:50 (its 00:12 run stays).
- **The recorder** `/root/finance/mark_watch.py` bb6b921b: the whole ten minutes (`--span 585`), until 20-Dec 21:35. Read at `/finance/freshness?marks=1`.

For a later kit: go by a line's `# S####` mark, or read the live line first; the text after the five time fields now begins with `sleep N; `.
`console_kick.py` leaves minute :X0 to `portal_console.py`: that job must start inside it.

Walk 13/13 on a copy of the live crontab, control red. No service restarted. Undo line by line: a line that came later stays.
