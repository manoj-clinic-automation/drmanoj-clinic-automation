# S1108_BOOK_ON_READER — the order book on the one name reader (SJ-3, first half) · F-2005

Sanjeevni S621, 06-Dec-2026. S617_BUILD_SEQUENCE item 5 (SJ-3), split in two: this kit moves the reader of the ORDER BOOK only
(nothing on a page reads the book yet — the nightly check does); S1109 moves `order_track.match_lines` and `provisional_s781.pair_lines`
(read by live pages), proven side by side on the server's real scans.

| file | from | to | what |
|---|---|---|---|
| /root/finance/order_book.py | f6b68487 | 35988fbc | v1.1: a scanned line reaches its item ONLY through `item_name.of_bill_line` (A-D218); `near()` and the book's call of `order_track.match_lines` retired; B4 'likely' reads "came (item likely)", never closes or drops a line (nor "not needed now"); unsure lines noted `came_unsure`, never flagged; B6 junk lines (`1.00`, `33BRC-06`) at paper level only; B7 paid + free of one item on one paper summed first; the flag's no-sale lookup by the item's key (current Marg name) |
| /root/finance/bill_name.py | d8472c8f | 78db8a53 | v1.1: an item he answered MERGED (`item_name_answer`: THIO Q AP TAB → THIO Q AP) reads as the item it went into; a pair he struck, or a gone key two old names share (A-D215), is never a MAP_CONFLICT |

Readers of these files (Rule 0): `data_doctor.py` (ORDER_AGREE / FALSE_CARRY / NO_REASON read the book's tables; MAP_CONFLICT /
BILL_NAME_UNSURE via `item_name.doctor_checks` → `bill_name`); `item_name.of_bill_line` (calls `bill_name`); `names_learn.py` (bill_name.fill).
No page reads the book (K4b-1 does that later). No crontab change, no restart, no schema change.

Data step done live in the chat (his owner door, audited, Undo = "Put back" on /finance/purchase/page/items): YUVIKA "TY ELASTIC WRIST
SPLINT RT-(L)" was learnt as TYNOR WRIST SPLINT **LF** L ELA (03-Oct, three same-rate lines on bill 571) — struck 09:2x IST 06-Dec.

Proof (VM, 06-Dec copy + spine rebuilt from MargArchive): walk 10/10 · control on the live version 8/10 red · mutant ('likely' as known) killed ·
rehearsal 7/7. W03/W04: o136 JAKMAC and o137 VOLITRA read "came" from their scans (the live version dropped both "not supplied").
W05: '1.00' / '33BRC-06' not flagged (live version flagged both). W08: a 'likely'-only line past its window stays open "came (item likely)".
W09: with no scans the book is line for line the live version's (323 lines, 0 differ).
The server walk adds the real book side by side (old → new: lines changed, flags gone/new) — printed at [3/6].

Install (one line, VPS): see the installer's header. `DRY=1` first runs every gate + the walk + the control on copies.
Undo: `bash /root/deploy/repo/deploy_kits/S1108_BOOK_ON_READER/undo_s1108.sh`
