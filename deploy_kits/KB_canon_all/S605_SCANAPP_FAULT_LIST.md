# S605 · the Scan App's fault list (open) — 05-Dec-2026, 17:5x IST

Collected from this session (S605) and from the Sanjeevni chat's notes to the Scan App on the System Board: S612, S613, and S615
(05-Dec, 15:2x–16:46). Each item is read live before any build. The owner's rule is one fix at the root, never an add-on.

| # | Fault | Seen on | Source | What the fix must do |
|---|---|---|---|---|
| 1 | The duplicate checks sit in five layers (S409 image + triple, S441 pass + question, S651 clearer, S826 amounts, S1091 kinds) across `asset_register.py` and `scan_checks_s441.py`. *(Corrected at the close: `asset_register.py` was read whole at S597's K1 on 02-Dec and has one patch since, S1091 — not seven as said in chat 04-Dec; `claude_reader.py` is at drift 6, `scan_checks_s441.py` is unmeasured.)* | — | S605 (own) | Read the file whole. Put the duplicate checks in ONE place: one rule for kind, dealer, number, amount and month. No behaviour change unless the walk proves it. |
| 2 | A dealer's month summary that is **not read** gets a lane by guess (Clinic) and lands on the desk "unsorted · no suggestion" | B-0403 DRUG DEAL Nov summary, Rs 1,557 | S615 (`s615_to_scanapp` 1) | An unread paper is never given a lane by guess. It is asked about. |
| 3 | The sorting desk has **no Summary path for a pharmacy dealer**. "Statement" asks for a payment and ticks clinic bills, but a pharmacy summary is paid later by NEFT and belongs on the Pharmacy lane as kind Summary (Sanjeevni's row 7 reads it there) | B-0403 | S615 (1) | A "Dealer's month summary" choice on the desk → Pharmacy lane, kind Summary. |
| 4 | A handwritten **estimate** was read as a Pharmacy bill (Sanjeevni then asked for a rescan, which can never fix it). After the move to Clinic, the desk hints "a bill — this supplier has open challans" | B-0402 Yuvika gloves estimate, procedure room | S615 (2, dec_row4 d) | An estimate (no rates, no total) is never filed as a bill and never hinted as a covering bill. Its home is Clinic consumables / procedure room. |
| 5 | A **corrected re-issue** (same number, new total) or a **new bill with the same dealer and amount** as an older one is called a "second scan" | YUVIKA 803 B-0262/B-0272 · SAISUN B-0377 vs IP007443 | S615 (for_S614, yuvika803) | Sanjeevni fixed the data (S1095). The rule is to be checked on the Scan App side too: a different number or date is never a double, and two amounts are never one paper. If the cause is only in Sanjeevni's purchase pass, it stays theirs. |
| 6 | Old papers misread: numbers and codes read as item names, an electrical bill filed under Bass | 9 lines of 29-Sep papers | S613 (F-1982) | Find these papers, correct the readings or kinds, and find why the reader let them through. |
| 7 | The scan app's database (`assets.db`) is **not in the nightly copy**, so the other chats test against made-up papers and miss real shapes | — | S612 (F-1974), S613 | A read-only nightly copy of `assets.db` beside `finance_nightly.db` (patient-free check first; the parent's nightly carries it). |
| 8 | A statement read as a bill is not caught by S1091's guard | (possible) | S605 (own, told 04-Dec) | Part of #1: recognise a statement by its content as well as by its kind. |
| 9 | The look-alike flag shows for a few minutes after scanning, until the paper is read | (cosmetic) | S605 (own) | Part of #1: hold the flag until the reading is done. |

**Order of work (decided):** #1 first (the whole read and one duplicate rule), with #5, #8 and #9 folded in. Then #2 + #3 + #4 together:
one paper-kind decision on the desk, with a mock-up first because his screen changes. Then #6, then #7 (with the parent).
**Not the Scan App's:** JAKMAC's paid and free lines counted apart, and the false order-book flags (F-1982 rest, F-1981) — the
Sanjeevni chat's bill-name map.

## Rule 0 — his word, 17:54 IST 05-Dec: the scan app is the hub for every lane that uses a scanned paper

Every change to the scan app is judged by its **readers**, not by the scan app alone. Before a kit, list which readers below read what
the kit changes (a column, a kind, a status, a duplicate mark, a lane, a reading). Walk those readers on the new files, or on a copy
of the database with the change applied, beside the scan app's own walk. The kit's README names them. A reader in another project's
file gets a PLANNED line and the owning chat is told. Map read from the 04-Dec code bundle (files that read `assets.db`, its `bills` /
`claude_reading` tables, `scan_checks_s441` or `scanner_widget.js`):

- **The scan app itself** (`/root/assetapp/`): asset_register · sorting_desk · clinic_papers · claude_reader · claude_reread ·
  reader_watch · asset_machine · rm · renewals_one · procroom · stationery · batteries · xray_costs · scanner_widget.js (also on
  five finance surfaces)
- **Shared** (`/root/shared/`): scan_checks_s441 · scan_quality
- **Sanjeevni — the pharmacy lane** (`/root/finance/`): scan_register (row 7, summaries) · purchase_app · porders · porders_s454 ·
  scan_ask · order_book · order_flow · order_sheet · order_track · order_d1053_msg · purchase_return · voucher_scan · stock_record ·
  med_names · marg_right · provisional_s781 · amir_day · owner_notice
- **The parent — the clinic, X-ray, money and packs lanes**: finance_app · packs (the accountants' pack) · month_read ·
  owner_console · xray_film · xray_place · section_count · /root/staff_ledger.py
- **The backups**: state_backup/assetapp_backup · clinic_state_backup · code_bundle

**S1091 against this rule:** its walks covered the scan app's own readers and the shared checks (S973, S1052, S826, S754). The
Sanjeevni readers of what it changed (the duplicate marks, the restored statements) were proven only by reading the live pages
afterwards: Sanjeevni's S612 read them at 12:3x on 04-Dec and they were right. From the next kit on, those readers are walked before
the install.
