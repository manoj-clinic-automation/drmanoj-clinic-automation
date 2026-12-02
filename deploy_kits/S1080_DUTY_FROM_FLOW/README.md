# S1080_DUTY_FROM_FLOW — Sanjeevni, S602, 02-Dec-2026 (F-1931; his "YES" 12:57 IST)

**What:** two staff lines on Aaj ka kaam now count exactly what his Purchase orders page shows — `order_flow.groups()`, the one
reading of the purchase flow (his page, reception's strip, the console):
- reception `[reception.order_arrival]` "Order ka maal nahi aaya — supplier ko call kijiye" = the LATE orders only (the strip's call row);
- Shavez `[shavez.order_followup]` "Purchase orders ka haal" = the late orders + the orders with a medicine short / came less once their
  due day has passed (out of stock / substitute wait for the doctor's word, not Shavez's to chase).
No wording, no screen changes — only the counts.

**Why (found on the 02-Dec copy):** both lines had their own SQL, blind to the flow's rules (a later order of the same medicine, a
dealer's later bill, "not needed now"). Reception counted 1 late order (Ravi Medical, 20-Nov — the medicine ordered again 30-Nov, done on
his page, 0 late on her own strip); Shavez counted 5 (that order + 4 old carries) against his page's 1.

**The change:**
- NEW `/root/finance/order_flow_due.py` — `write` puts both counts in the table `order_flow_due` (its own table only); cron
  `# S1080_DUTY_FROM_FLOW` every 5 minutes 07–22 IST, behind ALL_OFF, under flock. Orders before the staff's floor (`aaj.from`) never count.
- `claude_code_briefs/DUTY_MAP.json` v28 → v29 (built by `make_s1080.py`, byte for byte; only the two duties' `due_sql` and `coded`) —
  each now reads its row of `order_flow_due`. `DUTY_MAP.md` gets the paragraph and the two rows' words. SHARED with the parent (D646;
  PLANNED on the board v3094).
- `/root/finance/aaj_seed.py` (the parent's; PLANNED) — one block at the end drops the two duties' S645 floor pieces from `REWRITE`
  (kept, they would make both lines UNREAD). Every other piece stays and still fits once (F-1024).

**Install:** his publish, then one line (the git pull in it brings map v29; the installer refuses without it):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1080kit && \cp -rp /root/deploy/repo/deploy_kits/S1080_DUTY_FROM_FLOW /tmp/s1080kit && bash /tmp/s1080kit/install_S1080_DUTY_FROM_FLOW.sh`
Between the box's own repo pull and the line, the two lines read "unread" (the table is not there yet) — never a wrong count.

**Proven:** `walk_s1080.py` on the 02-Dec copy 12/12 (the two rows = groups(); map v29 only two duties changed; all 60 due_sql run;
REWRITE fits; Aaj ka kaam reads the table; the other 74 duties read the same old vs new; a made-up late order counted, then ordered again
-> settled and gone — the Ravi case; the floor; a groups() fault keeps the rows). Control on the live files: 10/12 red (reception 1,
Shavez 5 — the fault). 2 mutants killed (no due-day check; no floor). Rehearsal on a made-up root 10/10.

**Undo:** `bash /root/deploy/repo/deploy_kits/S1080_DUTY_FROM_FLOW/undo_s1080.sh` (aaj_seed back, cron out, the new file aside), then
publish `DUTY_MAP_v28.json` as `claude_code_briefs/DUTY_MAP.json`.

**Backlog (the parent's):** a freshness leg on `order_flow_due.at` in `freshness_legs.json` (a stopped cron freezes the two counts).
