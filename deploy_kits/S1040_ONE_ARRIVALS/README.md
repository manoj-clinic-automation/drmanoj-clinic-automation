# S1040_ONE_ARRIVALS — the order list's stock is the record's (01-Dec-2026, Sanjeevni session 585)

**The owner's word (11:42–11:43 IST):** "The order list needs to look at stock check and item ledger, to see the existing stock, in Marg and
still not in Marg, then only any pending recent undelivered ordered need to be considered — one truth everywhere." "Yes, please build carefully."
And 11:38: having to take back Darpan's OK to drop a stale dealer row was "very taxing".

**Why VINDON was wrong (01-Dec):** supplied, its bill scanned, Amir's Marg entry after the list was made. An arrival not yet in Marg was
counted only from the open lines of an order TIED to its scan — and no scan has been tied since 25-Nov — while the item ledger reads every
pharmacy scan waiting for its Marg bill. Two readers, two answers.

## What changes (four files, one block each, before `main`)
* `stock_figure.py` 428effea → 9dc7a5e7 — the ONE arrivals rule (scan_lines → scan_arrivals → shelf, the stock record, the count judges, the
  order list) also reads the untied pharmacy scans the ledger reads (provisional_s781, this month and last), by the ledger's rules: not linked,
  not set aside, not "probably already in Marg", not tied to an order (a tied scan is read by its order, as before); a line is the item by the
  tracker's matcher, and each read line goes to the ONE item of Marg's list it reads closest to; units = read qty × the item's own Marg units
  per quantity (unproven → not added); a misread (beyond 5× the item's own) and a stale scan (older than the grace before Marg's newest
  purchase) are not added. A bill line is carried — stops counting — once the spine holds that dealer's bill of that number dated within 10 days. A count
  (its day, or a spot count's moment) holds the bills scanned before it; Marg's closing holds none of them. One bill line answers ONE
  order line of the same dealer (a dealer not read: any): a line tapped on the scan's day or the day before first (bill over tap), else the oldest sent line still on the way, else an
  earlier tap; a tap of a tied order is never taken; a bill whose dealer was not read never takes an order off the way.
* `stock_record.py` 14caf248 → eecd6dbb — the record names the bill ("scanned bill B-xxxx says … · waiting for Amir's Marg entry"); the tap its
  bill counts is not waiting twice.
* `record_judges.py` 85c0d3e3 → ec037f18 — the count judge: a tap its bill now counts is not a second delivery.
* `order_rules.py` a2162a9b → 4fe30793 — on the way = sent, unanswered lines LESS those an untied scanned bill of their dealer answered (on or
  after the order day, within 30 days; one bill line, one order line). The re-make (S997, before 13:00, the list untouched): a new or newly
  read bill scan re-makes the list; a dealer row the newest list no longer carries is HELD by itself with its lines (F-1804's Drop), audited
  'auto' — this also holds a dealer now all-optional and an interim row the new list drops (S997 had kept both); an undo
  leaves held rows held. A touched list is never marked stale for a bill.
* Switch: setting `arrival.untied_bills` (`0` = exactly as before). No setting is written by the install.

## Proof
* walk_s1040.py 30/30 on the 01-Dec copy + the 25-Nov spine (VINDON 2 strips → +20 units; count day; twin; tied; stale; keyed in Marg;
  unproven factor; misread; bill over tap; another dealer's tap; on the way; the record's words; the count judges; the order list's figure
  13 → 33; the switch; two taps one bill; ids; the re-make holds + audits; the bill re-make (untouched yes, touched no, past 13:00 no);
  one line one item; a spot count's moment; the count judge; one bill one line across taps and orders; an old bill number; a dealer
  not read). Control (the live files) red.
* same_s1040.py: with no scan waiting every item's arrivals, taps and the on-the-way EQUAL the live files' (386 items, 36 on the way).
* Speed: 386 items against 174 read lines in 3 s (the line-to-item answer kept ten minutes).
* Known exposure (as for tied scans already): a bill keyed in Marg and in the closing before Amir's purchase export reaches the spine counts
  twice until that export lands.

## Install (AFTER S1033's line)
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1040kit && \cp -rp /root/deploy/repo/deploy_kits/S1040_ONE_ARRIVALS /tmp/s1040kit && bash /tmp/s1040kit/install_S1040_ONE_ARRIVALS.sh`
[1/6] gates · [2/6] FROM pins + 7 read pins + compile · [3/6] the walk twice on copies, the control red, the same-check equal · [4/6] place,
restart, doors, modules, log · [5/6] the live shape on a copy lists the medicines now counting a bill; then the stock record rebuilt once (put back and rebuilt again on a red) · [6/6].
Undo: `bash /root/deploy/repo/deploy_kits/S1040_ONE_ARRIVALS/undo_s1040.sh`.

* Reviews: cold review NOT SAFE (2 MUST: a spot count's moment; the count judge counted tap + bill) → built in with SHOULDs 3-8 (one pool, bill-number date, unknown dealer, listed name, speed, the installer's order); SHOULD 9 recorded above.
* Second look SAFE TO INSTALL; its three SHOULDs built in (W29, W30; one pool per medicine whatever the spelling).
