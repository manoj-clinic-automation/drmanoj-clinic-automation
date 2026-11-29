# S997_ORDER_LIST_STORE — kit S997 · 29-Nov-2026 · Sanjeevni session 558 · S558_KB_DESIGN K-B1 (as ruled after the cold review) · F-1805

**What it does.** The system's own medicine order is kept whole, ready for K-B2's screens. **No screen changes; nothing staff see
changes**: every `order_proposal` row keeps exactly the shape S994 writes, and no row is ever made with no line. Two files:
`/root/finance/order_rules.py` c7e335f3 → 280c79d9 (the S997 block before the file's last lines) and `/root/finance/order_track.py`
aa39daf7 → c8b1659a (`_s997_system()` + one line in `carry_pass`, one in `carries_plan`). `order_s778.py` is only read, never changed.
Everything sits behind **order.s997 (1)**; **order.s997=0 puts every path back as S994 left it.**
- **1 · optional lines kept** in a new table `order_optional` (day, supplier, kind, vendor, lines, updated_at; one per day + supplier +
  kind) — never in `order_proposal`, never in a total. A supplier whose every line is optional gets **no** order_proposal row. The
  re-make treats a supplier now all-optional exactly as S644 treats a supplier no longer in the plan: its row is left as it is; its
  optional set never repeats a medicine that row carries.
- **2 · the edits** `s997_tick`, `s997_set_qty`, `s997_remove`, `s997_add` (no screen calls them yet), each written to the new table
  `order_proposal_edit`. A tick ON moves a line into order_proposal (making the row in S994's shape, status open, when the supplier has
  none); OFF moves it back. The last line of a row is never taken away (S644: a row is never emptied). Refused once the row is sent,
  merged or pakka. One BEGIN IMMEDIATE transaction each with a compare-and-set; an open transaction on the connection or a locked
  database answers 'busy' (the caller's work is never committed or rolled back). The re-make reads the edits inside its own BEGIN
  IMMEDIATE write transaction, so an edit lands either before it (re-applied from the log) or after it (on the re-made row): none is lost.
- **3 · goes once.** A line whose medicine is an OPEN old line is stamped `old_also` {date, qty, supplier, ref}. The old lines are read
  **read only** (order_s778's red-box sources and filters without its wrong-dealer write or commit; D1053's "came" filter only while
  order_d1053.live(), exactly as porders_s454 wraps the red box -- on any other setting the set is red_lines' own). Exact name or
  the one name list — never the 20-character clip. **The quantity is raised (same dealer: the larger) ONLY on order.source = system;
  on marg_sheet (live) the stamp is the only change.** Any fault in the guard: no guard today, one line in the log, the list unchanged.
- **4 · F-1805** `order_track.carry_pass`: only on order.source = system, a short that Marg's open order carries still gets its carry
  row. **On marg_sheet carry_pass is unchanged.**

**The proof** (29-Nov finance copy, 25-Nov spine, every clock set to the day). Walk `walk_s997.py` **50/50**, twice (G1/G2: the read-only set = red_lines with order.d1053 0 and 1). Control on the
FROM files: the same scenario calls (prepare_day, the re-make, carry_pass) go **red on 40 of 50**, and `--compare` shows the two files'
outputs of the same calls differ only where meant (**6/6**: the stamp on marg_sheet, the one raised line on system, the carry on
system). Live shape (`live_s997.py` runs on the next order day on or after the day given, by the engine's own order-day and
holiday rule: asked Sun 29-Nov it ran Mon 30-Nov, ok=1), 30-Nov: switched off 12 rows = 12 byte for byte; switched on, marg_sheet: the same 12 rows, 27 lines, quantities,
values and totals (Rs 72,517) — only the stamp may differ; no row without a line; 1 optional line kept (KEDAR: TYRASE) = the plan's
own. A **seeded** open carry (RYCOBAL D3, A.A. PHARMACEUTICALS, 5 packs more): on marg_sheet stamped, nothing else changed; on system
raised 10 → 15 (+Rs 548); every other change on system is a same-dealer raise (BRUTAFLAM GEL: on system
D1053's filter is off, as red_lines has it -- a K-C question). order_s778_wd untouched; the read-only old-line set = order_s778.red_lines + D1053
(3 lines). carry_pass on marg_sheet old = new (from no carry: 15 = 15). Also 01-Dec and 04-Dec ok=1. Rehearsed on a made-up root:
dry run, reds at [3/6] [4/6] [5/6] (files put back atomically: a temp in the same folder, then mv; undo the same), install, again, undo, wrong FROM refused, a later kit's file refused by undo, corrupt kit refused.

**Install:** the one server line (`DRY=1` first runs every gate, the walk and the live-shape check on copies):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s997kit && \cp -rp /root/deploy/repo/deploy_kits/S997_ORDER_LIST_STORE /tmp/s997kit && bash /tmp/s997kit/install_S997_ORDER_LIST_STORE.sh`
**Undo:** `bash undo_s997.sh` (both files back) or order.s997=0. Undo leaves the two new tables, `order_optional` and
`order_proposal_edit`: the old files never read them, and `order_proposal` was never altered — harmless to the old code.
