# S990_PURCHASE_LINE_READERS — the readers on the line of record (F-1710, kit B)

**29-Nov-2026 · Sanjeevni session 552 · by Opus · kit B of `S552_PURCHASE_ONE_ROW_DESIGN`, on S989 (installed 09:19).**

**The fault.** S989 marked one copy of record per purchase line (`purchase_line.cur`, read by `purchase_app.EFF_LINE`). Two readers that
put lines in front of people still listed every copy Marg ever sent:
- **the Hub's order-line panel** (Needs you → an order line → "Marg's purchases from X since d (N lines)") — on the 29-Nov copy
  KEDAR since 01-Nov showed 141 rows for 33 lines, each line up to 7 times, and the pick list stops at 60 rows, so later real lines
  never reached it. Over the 72 open order lines: 5,385 rows shown for 1,226 lines.
- **the returns tracker** (`scan_register`, the quantities of a purchase-return bill's lines) — one copy today, so correct by luck;
  the next re-export of a return's month would have doubled the quantity it matches.

**The repair.** Both read the line of record (`EFF_LINE`). Nothing else on either page changes; nothing in the database changes.

| file | FROM → TO | what |
|---|---|---|
| `/root/finance/hub_panels.py` | 17e79d72 → 2e63986b | the panel's purchase list on `EFF_LINE` |
| `/root/finance/scan_register.py` | 44d6e05e → 60969945 | NEW `s990_return_lines` (a return bill's lines, each once), used by the tracker |

Reads (pinned): `purchase_app.py` 12d7516b (S989). The rest of the design's list was read and left as it is: their own folds
already count one copy (stock_app's lists, section counts, the items check, the expiry watch, the ledger, last-purchase rates), or they
only test existence or take a first / last date (order_flow, order_s778, claim_queue), or they read every export on purpose
(marg_billwatch watches what changes between exports). The Scan App's sorting desk (its own copy of the old fold) shows an August bill's
lines twice — the Scan App's file, told to its chat.

**Reviews.** Cold review SAFE, 0 MUST. Its SHOULDs: the return-bill read fell silent (an empty list) on a database without S989's column
— now it falls back to the old fold (walk S4); the undo reads each file back. Noted, not changed: the panel's pick list stays oldest-first
and stops at 60 (the largest today holds 56); the old fold still counts one bill-item-wise second copy as its own item name (LINTIDE 145
MCG 1*1, 03-Aug) in stock_app's lists — no item's figure doubled.

**Proof.** `walk_s990.py` 8/8 on the 29-Nov copy (S989's marks laid first): the 72 panels list exactly the lines of record (1,226), no
pick list carries a copy that is not the record, no live bill is missing from a pick list, KEDAR 33; the returns tracker reads every
return bill's lines of record (8 of 8) and, with a made-up second live copy from the other report, still reads them once, and a database without the column reads them on the old fold; the returns
model builds. The control red on the live files (H1, H2, S1). `live_s990.py`: the returns model identical, old vs new. Rehearsal on a
made-up root: dry · red@4 · red@5 · install · again · undo · wrong FROM. NO_PHONE_NUMBERS clean.

    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s990kit && \cp -rp /root/deploy/repo/deploy_kits/S990_PURCHASE_LINE_READERS /tmp/s990kit && bash /tmp/s990kit/install_S990_PURCHASE_LINE_READERS.sh

Undo: `bash /root/deploy/repo/deploy_kits/S990_PURCHASE_LINE_READERS/undo_s990.sh`
