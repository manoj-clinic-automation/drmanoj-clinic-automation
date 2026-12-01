# S1053_RETURN_BOX — kit S1053 · 01-Dec-2026 · Sanjeevni session 589 · purchase returns, part 3

**His word:** "part 3 first, then K-C" (19:52 IST); **"ok" 20:08 IST** on boards 5 and 6 of the returns mock-up
(https://claude.ai/artifact/NiDXtGiVqDn8AbxTTwZhLZ — the outline he approved 30-Nov, D1167; "Add to return" on Near expiry and Dump, D1177).

**What it does** — one block in each of four Sanjeevni files (before any main guard; the S638/S975/S1040 code untouched):
* **The return box** (`purchase_return.py` 16064305 → 9aacc09a): `box_lines` — every line of a return set aside (printed or not) or picked
  up whose purchase return Marg does not hold yet (no `marg_ref`); removed lines, withdrawn and closed returns are out. Units = strips × the
  stock record's pack (else the line's packing). Switch `preturn.box` = 0: the box reads empty everywhere (also when `preturn.on` = 0).
* **Add to return on his Expiry watch** (`expiry_watch.py` 2f507382 → 85d505f7): every row of *2 · Near expiry* and *3 · Dump* (orthotics and
  medicines) gets a button; it opens a form on the row — the dealer and batch from the item's purchase bills (purchase_return's own list:
  a near row opens on its batch, a dump row on the newest bought), the strips (its stock, whole), the reason (Near expiry / Not selling),
  the value at the batch's purchase rate — and posts to the returns desk's own door (`/finance/porders/api/preturn/act`, `do=add`): the line
  joins that dealer's open return exactly as Darpan's does; Darpan or reception prints the slip as today. A row already in the box shows
  its chip. One JSON island + one script at the page's end; the page itself drawn as before. Section 1 (expired) unchanged.
* **Stock check** (`stock_check.py` 03a2f557 → 1834c4eb): on the desk's own rows (box 1 and the allowance group), before S975 draws its
  bands: the units set aside BEFORE the count a row stands on are in the box. All of the short → no Write off, no Pursue, no group
  button, green "in the return box — not a loss", the path names the return; part of it → the row's short is the rest only (the Write
  off writes that), the box named. The write door builds the desk through the same function. The header count of box 1 less the rows fully explained.
* **The order list** (`order_rules.py` 4fe30793 → 7201cf1a, S1040's TO): Marg's figure (`_s470_snap`) loses every box unit; where the shelf
  figure replaces it (`_s454_shelf_snap`, the count basis) only the units set aside after that count (`stock_of_record.base_at`). Never below 0.
  Known edge: a count made after a set-aside that the record has not yet taken as its base subtracts those units once more until it does.

**Proof:** `walk_s1053.py` 28/28 on the 01-Dec database copy (days 30-Nov and 01-Dec), 20/20 without node (as on the server): the box's
rules, the desk on the copy's own short rows (all in the box / after the count) and box 1 on made-up rows (all / part / after), the
order wrappers (Marg's figure, the shelf figure, an empty box exactly as before, the cron's main guard), the page's data, the returns
desk's own add, the switch; **the page script in a real DOM** (`js_s1053.js`, jsdom: buttons or chips on every row, the tables even, the
form's defaults, the post it sends, the chip after, Cancel, a medicine with no bill); **same-checks**: with an empty box the Expiry watch
page is the FROM page byte for byte (island aside) and the desk (boxes and bands) equals the FROM desk. Control on the FROM files: 13/13
red. Two mutants killed (the count-time rule on Stock check; the after-count rule on the order list). `rehearse_s1053.sh` on a made-up root.

**Install** (his publish + one line):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1053kit && \cp -rp /root/deploy/repo/deploy_kits/S1053_RETURN_BOX /tmp/s1053kit && bash /tmp/s1053kit/install_S1053_RETURN_BOX.sh`
**Undo:** `bash undo_s1053.sh` (the four files back) · softer, no restart: `preturn.box` = 0.
