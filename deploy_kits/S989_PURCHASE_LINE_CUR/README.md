# S989_PURCHASE_LINE_CUR — one copy of record per purchase line (F-1710)

**29-Nov-2026 · Sanjeevni session 552 · by Opus · kit A of `S552_PURCHASE_ONE_ROW_DESIGN` (analysed by Fable, D1127; his "ok . build with opus" 08:37).**

**The fault (F-1710).** `purchase_line` keeps every copy Marg ever sent: each item-wise / bill-item-wise export inserts its rows again —
5,715 rows for 1,467 bill lines on the 29-Nov copy (Sep lines up to 20 copies). The readers of `pa.EFF_LINE` ("the line's export is live")
were right for every month but **August**: its item-wise exports (01–26 and 28–29 Aug, stamped 27/30-Aug) and its bill-item-wise export
(01–31 Aug, stamped 22-Sep) are all live — two report families — so August read **Rs 6.12 lakh / 256 lines for 151 lines**.

**The repair.** A column `purchase_line.cur` marks the copy of record, set by ONE pass (`s989_mark`) at the end of every push (in the
push's own transaction, after the re-dating, inside a savepoint) and once per process start. Per BILL (number, date, supplier): the bill's **item-wise** copy when a live item-wise export carries it (Marg's own item names, which
every name-keyed reader uses), else its newest live **bill-item-wise** copy. A row of the other report's copy is `cur = 0` only when it is a
second copy of a line of record (matched one for one: the same quantity and free, the same item or the item plus the pack); a line the record
does not carry, and every row of another live copy of the SAME report, stay `cur = 1` — a bill never loses a line; a superseded export's rows `cur = 0`;
a row with no bill number, date or supplier `cur = 1` while its export is live — never joined to a bill on line evidence, so a bill can never lose its only copy. Marg's own repeated line on one bill stays two rows. `pa.EFF_LINE` becomes
`COALESCE(l.cur,1) = 1 AND the export is live` — a row not yet marked reads exactly as before, and a stale mark can only drop a second
copy, never revive a superseded export. The view `purchase_line_now`; `s989_check(con)` per month. **Nothing is deleted.**

**What changes, figure by figure (the 29-Nov copy).** Only August, for the readers of `pa.EFF_LINE` that take every line (porders,
order_rules, order_sheet, order_d1053, purchase_app's own): **256 lines / Rs 6,12,353 → 151 lines / Rs 3,54,857** (the bills
Rs 3,54,924; the Rs 67 = three bills Marg edited after the 27-Aug item-wise export). Every other month identical, row for row. A reader of
item-wise lines (last purchase rate, new items) sees exactly the 1,422 rows it saw; the items check (`item_check.marg_lines`, its own
bill-item-wise-first fold, for the amounts) reads every one of the 699 live bills' lines exactly as before — it keeps the old fold by one line. The 105 rows dropped are all bill-item-wise second copies.
The readers with their own fold (the Hub's order-line panel, scan_register, order_flow, stock_app, the ledger, the expiry watch, the Scan
App's sorting desk …) are kit B (S990), on this column.

| file | FROM → TO | what |
|---|---|---|
| `/root/finance/purchase_app.py` | c124adf3 → 12d7516b | the S989 block at the end: the column, the view, the mark, `EFF_LINE`; `_ensure` and `_redate_lines` wrapped |
| `/root/finance/item_check.py` | 6f3faf89 → d3527b1f | two lines: `marg_lines` reads `EFF_LINE_BEFORE_S989` (unchanged meaning) |

**The database:** one new column + one view + the marks, written **before** the swap by the new file (so no reader ever meets the new
`EFF_LINE` without the column), again after the restart (idempotent); a full copy `finance.db.bak_S989_<stamp>` taken first. The undo (and
a red after placing) puts the files back and clears the marks (`cur = NULL`, so a stale mark is never read); the column and the view stay —
the old files never read them.

**Reviews.** Re-look NOT SAFE, 1 MUST — two live bill-item-wise copies could each answer the same single item-wise line (a bill only July's
bill-item-wise report carries, beside August's same item under a reused number: one purchase lost) — fixed: a line of record answers once per
bill, and only the SAME report's kept lines join the record. Its SHOULDs built in: the same name first, then the nearest amount; a quantity
stored as text no longer stops the whole mark; the installer's mark line shows `kept`. Second look NOT SAFE, 1 MUST — the same mis-join one step earlier: the store gives a bill-item-wise line (no supplier) the
supplier of the one bill of that number and day it knows, so B's line, filed under A's bill, would have been dropped as A's copy — fixed: a
row is dropped only as the matched second copy of a line of record; the same report's other live copy never (the store also files a reused
number's older bill under the newer date — an older fault of the import, noted for the close). Its SHOULDs: the walk now has the reused number
in two months, the same item and quantity, and real pack-suffix names. Cold review SAFE on today's data, 1 MUST (a row with no supplier joined to the one supplier its live rows name: B's bill 101,
only in the bill-item-wise export, would lose every line beside A's 101 of the same day — the live bills hold such shared numbers) — fixed:
such a row is never joined. SHOULDs built in: the check counts unowned rows beside another copy; the items check keeps its own fold; the
mark inside a savepoint, the start mark retried until it succeeds; the undo and a red clear the marks. Noted, not changed: a database
restored from before S989 under a running service needs a restart of clinic-finance (the column comes with the first request of a process);
a same-bytes re-push (restamp) re-marks at the next push or start; the nightly `purchase_app.py rematch` runs the file as a script, so its
own process keeps the old fold (it reads bills, not lines).

**Proof.** `walk_s989.py` 24/24 on the 29-Nov copy: every row marked; no current row of a superseded export; no bill with current rows
from two exports; every one-family month exactly as the old fold; August nearer its bills; item-wise readers the same rows; idempotent;
the view = EFF_LINE; an unmarked row reads as before; the items check the same on all 699 bills; made-up pushes through the real push door
(January 2027): the bill statement, item-wise with Marg's repeated line, a bill-item-wise over it (item-wise kept), a newer item-wise
without one bill (that bill kept from the bill-item-wise, the first item-wise superseded), and a bill number two suppliers used the same
day — the second supplier's line that only the bill-item-wise report carries is kept, also when the store filed it under the first supplier's
bill beside a line of the same quantity; a number reused in two months (its lines, and the same item and quantity, both kept); a bill only one month's bill-item-wise report carries
beside the next month's same item under that number (both kept). The control red on the live file (no mark). Mutants red: min for max; no re-mark at the push; the
family order dropped; the EFF_LINE guard broken; the item-name match dropped; the same-report rule dropped; the once-per-bill answer. Rehearsal on a made-up root: dry · red@4 · red@5 · install · again ·
undo (marks cleared) · undo again · reinstall over a marked database · wrong FROM. NO_PHONE_NUMBERS clean.

    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s989kit && \cp -rp /root/deploy/repo/deploy_kits/S989_PURCHASE_LINE_CUR /tmp/s989kit && bash /tmp/s989kit/install_S989_PURCHASE_LINE_CUR.sh

Undo: `bash /root/deploy/repo/deploy_kits/S989_PURCHASE_LINE_CUR/undo_s989.sh`
