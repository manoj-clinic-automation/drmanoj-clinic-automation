# S1112_TRACK_ON_READER — the live pairers ask the one name reader first (SJ-3, second half)

Sanjeevni S621, 06-Dec-2026. S617_BUILD_SEQUENCE item 5 (SJ-3), second half (first half S1108, live 09:31). A-D218.

| file | from | to | what |
|---|---|---|---|
| /root/finance/order_track.py | e218fc43 | f6a46aec | `match_lines`: a read line the reader KNOWS is the order item pairs ahead of any name score; one it KNOWS is another item never pairs (S1082's dose pair too); otherwise the name score as before. Switch `order.reader_pair` '0' = the old pairing |
| /root/finance/provisional_s781.py | 96fe4810 | bf3f051b | `pair_lines(..., same=)`: the bill check (differences) takes the reader's word the same way; callers that pass no `same` (item_ledger, marg_billwatch, scan_ask) unchanged |
| /root/finance/bill_name.py | 78db8a53 | 5ece2a07 | `verdict(con, dealer, printed, item)` → yes / no / maybe; one cached spine handle |

Readers moved with match_lines (Rule 0): order_track's notes, stock_figure (arrivals on the bill), order_sheet, order_d1053_msg, item_ledger.
'likely' / unsure lines change nothing (A-D218: a likely line never closes a line). clinic-finance restarted at install.

The gate (the installer's [3/6]): both versions run on copies of the live data — every scan of the last 60 days against its dealer's orders,
and this and last month's bill checks — and every pairing that differs must be the reader's own: added = reader 'yes', dropped = reader
'no', or a pair moved because one of its sides was taken by such a change. One unexplained change stops the install.

Proof (VM, 06-Dec copy + spine from MargArchive + a made-up assets.db): walk 5/5 · control on the live version 3/5 red (the tracker misses
JAKMAC 5MG TAB; the bill check pairs the LF splint with the RT line) · comparer catches a planted unexplained pair · rehearsal 7/7 ·
cost +11 ms on a 30×30 pairing.

Undo: `bash /root/deploy/repo/deploy_kits/S1112_TRACK_ON_READER/undo_s1112.sh` (restarts clinic-finance).
