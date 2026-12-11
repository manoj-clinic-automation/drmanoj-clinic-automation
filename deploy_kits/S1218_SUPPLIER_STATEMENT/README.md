# S1218_SUPPLIER_STATEMENT — BL Computers' statement, where each item went, the payment (Scan App S674, 11-Dec-2026)

**His OK:** 18:56 IST 11-Dec on the mock-up https://claude.ai/artifact/QwtDE9mYjcain5YoNXyru7 (boards Statement, One tap, Machine,
Batteries, Payment, Join, Reach — FINAL). His words 10:30 (board item), 18:11, 18:13, 18:14, 18:43, 18:46, 18:49.

## What he sees
- **The scan-app home** — a 7th tile **Computers** (PCs · laptops · printers · *N to allot*, amber while anything waits).
- **Go to — every page** — *Computers* in group 3, *Supplier statements* in group 4.
- **Computers** (https://followup.dr-manoj.in/scanapp/computers) — PCs (Medical PC, Lab PC (NK)) · Laptops (DTH lab, Reception,
  Chamber (Shavez), manojz) · Printers (Epson L455 + HP 1007 in his chamber, the HP laser shared by reception and medical, one HP mono
  laser each in the Lab and the DTH lab), each with its parts in use; a waiting statement on top.
- **BL Computers — statement** (from Supplier statements, or B-0432's own page: *Supplier statement — open as statement ›*) — the eight
  bills of Sep–Nov line by line, each with its own bill no. and date; the Rs 32,900 receipt matched to B-0104; *N of 9* allotted; their
  bills joined; the payment.
- **The one tap** (*Allot*) — the machine, then **Replaced** (that machine's old one of the same kind goes out on the bill's date, by
  itself) or **Added (new)**. A UPS battery: the UPS list of the Batteries page (+ a new UPS). Nothing typed.
- **Warranty chip** per line (none · 6 · 12 · 24 months; a UPS battery starts at BL's 1 year) → the Renewals list.
- **Their own bills**, when scanned, join their line by bill no. by themselves; the bill's date wins (the part's dates move with it);
  an amount that differs is shown amber and not joined.
- **Payment** — cash / cheque (date, cheque no., account, paid by Dr MK / Clinic), filled from his pen note; recorded once.
- A wrong tap: **undo** on the statement (the owner) — the old part back in use; nothing deleted.
- Shavez: switched OFF (`s1218.on` absent). The owner always.

## How
NEW `/root/assetapp/supplier_statement.py`; `/root/assetapp/scanapp_home.py` 6b6cb7e5 → f88c1fec, ONE guarded block that mounts it.
At load it re-binds `scanapp_home.tiles`, `sorting_desk._s838_parts`, `asset_machine.paper_line` (S1216's own way). Its own tables
(additive): it_machine · stmt_paper · stmt_line · stmt_allot · stmt_pay. Parts are written as asset_machine writes them (fingerprints;
reminders through `sync_asset`); batteries through `batteries.save_fit` / `fix_fit`. No other file edited; no paper ever written.

## Data step (once, guarded, one write lock)
Ten machine records of his 18:46 list; manojz = the register's HP laptop (Rs 84,000) when exactly one record matches; B-0432 as a
statement (the paper's stamp, supplier and total must match exactly one paper). A second run changes nothing.

## Proof
`walk_s1218_app.py` 40/0 twice; the control on the live files 37 red as they must; S1217 16/1 and S1216 15/1 (H1 by design: the home
has a 7th tile), S1213 15/0; `live_s1218.py` on a copy of the live database (the data step run on the COPY, then the pages);
`rehearse_s1218.sh` 11/11 on a made-up root.

## Install (one server line)
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1218kit && \cp -rp /root/deploy/repo/deploy_kits/S1218_SUPPLIER_STATEMENT /tmp/s1218kit && bash /tmp/s1218kit/install_S1218_SUPPLIER_STATEMENT.sh
```
## Undo
```
bash /tmp/s1218kit/undo_s1218.sh
```
(The machine records, the statement and the taps stay in the database; the pages go.)
