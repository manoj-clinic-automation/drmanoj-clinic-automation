# S1494_ORDER_WORK_LIGHTER (Sanjeevni, S718, 19-Dec-2026) -- the order work waits for nobody and nobody waits for it
The owner, 17:37, on the parent's answer_4 (board, sanj_S718_parent_ten_minute_lock). Nothing anyone sees changes.
1. **darpan_book.py** -- the pace and purchases behind the order tab: today's last reading at once, made again behind (one thread, own connection, 1.5 s after the page has gone). The visitor waits only for the day's first reading of a web process, after a failed try, or when the reading is over an hour old and what it was made from has changed. The search and the add (their dealer and quantity are written) still use a reading under two minutes old.
2. **med_names.py, shelf_figure.py** -- the two places where order_rules.py tick held the write lock: the learner's stamp is saved before its reading and each learnt name at once; the closing's gaps are all worked out, then written in one go. order_rules.py itself is not touched.
3. **order_sheet.py** -- ensure() once per process and database; what the caller wrote is still saved.
4. **order_flow_due.py, order_short.py, NEW work_seen.py** -- the five-minute job takes one short mark of what it reads (content, not file times) and stops when it is the mark of its last finished run. It always works after a change, a due time, half an hour, a new day, an unfinished run. The order engine (nearly all of its cost) is asked again only when its own figures moved or an hour turned. Table order_work_seen.
**Proof:** walk_s1494.py 26/26 (old beside new on the 19-Dec copies: the tab, 396 medicines' facts, the search, the learnt names, the gaps, 16 steps of the five-minute job -- all equal); mutate_s1494.py 29 mutants red; rehearsal on a made-up root.
**V2 kit 6:** order_sheet.py is one of its files -- build it on f3756258.

**From the phone (Termius):**

    publish S1494
