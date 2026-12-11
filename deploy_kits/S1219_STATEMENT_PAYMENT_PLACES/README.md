# S1219_STATEMENT_PAYMENT_PLACES — the statement's payment is the paper's; the places; the supplier's ledger (Scan App S675, 11-Dec-2026)

**His word:** 20:48–20:52 IST 11-Dec (D1363: the accountants see the paper and its payment only; whoever paid decides whose books;
his own pages show where each item is installed — replaced = R&M of that machine, added = new equipment of its place); 20:53 'build
in a fresh session'; 22:43 'Do 1219 here'. No mock-up: S1218's screens with these changes. Closes F-2109, F-2110, F-2111.

## What he sees
- **The statement** (https://followup.dr-manoj.in/scanapp/statements/1): the payment box now reads the **paper's own payment** and
  says *Filed once: My expense — Dr MK*; the closing line says **Paid 04-12-2026 — nothing due**; each line shows its machine's place
  (his view); a box **Where the money went — your view only** (Clinic R&M · NK R&M · NK new · Sanjeevni new).
- **The paper B-0432** — paid on its own page and on the sorting desk; a bill (no longer a challan on Bills awaited).
- **'+ another machine'** asks *Where is it?* — Clinic / NK Pathology / Sanjeevni / Home — nothing ticked until he taps.
- **The supplier's ledger** (https://followup.dr-manoj.in/scanapp/statements/supplier/1): every BL Computers paper, each payment,
  Billed · Paid · Balance; linked from the statement, Supplier statements, Computers and BL's vendor page.
- Shavez (when `s1218.on`): the same statement without the place totals.

## How
`/root/assetapp/supplier_statement.py` a65baa9a → S1219 (23 counted edits + one block of new functions; `make_s1219.py` rebuilds it on
the box from the box's own bytes). The payment goes through `sorting_desk.save` (paid by Dr MK: dest pe / mk, a bill, its 'Paid?') or
`sorting_desk.record_payment` (paid by the Clinic; the filing stays the desk's) — sorting_desk.py is NOT edited. `stmt_pay` gains a
column `paper_payment_id` (additive) — a pointer, one record of the money (A-D275). The vendor page's link by re-binding
`vendor_view` at load. No other file edited.

## Data step (once, guarded, one write lock; a second run changes nothing)
The Medical PC → Sanjeevni (the entity 'Sanjeevni Medicos' made if none) · LAB UPS SMALL 2026 → NK Pathology (its battery place NK's) ·
S1218's extra place 'LAB UPS SMALL 2026 UPS' retired (kept), a battery set on it moved to the UPS's own place · each statement payment
made the paper's own (B-0432: 04-12-2026, cheque …0799, Rs 10,350, Dr MK → filed once under My expense — Dr MK).

## Proof
`walk_s1219_app.py` 28/0 twice; the control on the live file 25 red as they must; four mutants each red on their own checks (no desk
Save → D3–D6, P1–P3, G1, G2, V1–V3 · the place defaulted → N1, N2 · the F-2110 rule off → F1 · the ledger counting a joined bill → G2);
S1218 34/6 (A4, N1, P2, C1, T5, T6 by design) · S1217 16/1 (H1) · S1216 15/1 (H1) · S1213 15/0; `live_s1219.py` on a copy of the live
database (the data step run on the COPY, twice); `rehearse_s1219.sh` on a made-up root.

## Install (one server line)
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1219kit && \cp -rp /root/deploy/repo/deploy_kits/S1219_STATEMENT_PAYMENT_PLACES /tmp/s1219kit && bash /tmp/s1219kit/install_S1219_STATEMENT_PAYMENT_PLACES.sh
```
## Undo
```
bash /tmp/s1219kit/undo_s1219.sh
```
(The data step's results stay — they are true records; S1218's pages show the statement as before.)
