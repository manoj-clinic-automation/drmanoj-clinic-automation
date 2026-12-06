# S1102_ORDER_DAY_WATCH — Sanjeevni, S618, 06-Dec-2026 · S617_BUILD_SEQUENCE item SJ-0 · F-1991

**His word:** 00:40 06-Dec — "start building from next session" (the build sequence FINAL; SJ-0 first). 00:33 — Darpan ordered by phone only on Fri 04-Dec.

**Why:** Fri 04-Dec and Sat 05-Dec had K-C's list due (22 and 18 medicines) but no Marg sheet and no order anywhere; the system order is held
(D1240) and nothing said a day had passed without an order. The 17:00 reminder (order_rules R1700) answered "silent: nothing pending" both days.

**What changes (Sanjeevni's own files):**
- NEW `/root/finance/order_day_watch.py` — ONE reader: `state(con, day)` = an order day (K-C's due lines that day; never a Sunday or an
  `order_holiday`) and whether anything is recorded (a Marg sheet taken that day, or an order made that day — not one made by a bill's scan).
  `tick()` from 17:00 Mon–Sat, once a day (its own table `order_day_watch`): an order day with nothing recorded → one push to `manoj`
  (English, opens Purchase orders) and `darpan` (Hinglish, opens his order tab); any other day → a silent row. `box()` → K-C's due list.
- `/root/finance/darpan_kal.py` (S1033 TO bc6224d6) — one appended block: while `sysorder.on = 0` and today is such a day, the order tab's
  answer carries `kc_hold` (read only).
- `/root/finance/darpan_kal.html` (S1083 TO ec2e458b) — one appended script: a folded box at the top of Darpan's order tab, "Aaj ka order
  record nahi hua — system ke hisaab se N dawa (M dealer) due", the dealers and medicines inside, **no button, no door**.
- One crontab line `# S1102_ORDER_DAY_WATCH`: 17:00, 17:30 … 19:30 Mon–Sat (the first tick decides; later ticks say "already").

**The one road that writes an order is unchanged:** Darpan's Marg sheet → his OK → reception's card "Order ho gaya" (order_via `call`).
A phone order goes on the record by that road the same day; the push and the box only say that it has not.

**Switches (setting table):** `orderwatch.on` (1) the push · `orderwatch.box` (1) the box · `orderwatch.to` (manoj,darpan) · `orderwatch.at` (17:00).

**Readers (Rule 0):** `order_day_watch` reads `order_kc_line` / `order_kc_run` (K-C, S1056), `order_sheet`, `purchase_order`, `order_holiday`,
`setting` — writes only its own table and its four settings. `darpan_kal._s485_payload` gains one field; every route that answers with it
(`/api/order`, the S1033 `/x` door and the others) carries it; the tab draws it read-only. No other reader changes.

**Proof:** walk on the 06-Dec copy 16/16 (Fri 04-Dec told: 22 lines / 7 dealers; Sat 05-Dec 18; Tue 01-Dec, Thu 03-Dec, Sun 06-Dec silent;
a call order before 17:00 → silent; a scan-made order does not count; once a day; nothing else written; the box only while held; Darpan's
answer carries it on 04-Dec, not 03-Dec; the box draws once, folded, escaped, no button). Control on the live files 12/12 red. Mutants 3/3 killed.
Rehearsal on a made-up root (dry, red at 4 and 5, install, again, undo, reinstall, undo refused, wrong FROM refused).

**First proof live:** Monday 07-Dec — an order day (K-C Mon); at 17:00 either a silent row (Darpan's sheet / reception's tap made) or one push
each. Read: `order_day_watch` row of 07-Dec; `/root/finance/spine/order_day_watch.log`.

**Undo:** `bash /root/deploy/repo/deploy_kits/S1102_ORDER_DAY_WATCH/undo_s1102.sh` (crontab line out, the two files back, the new file set aside).
