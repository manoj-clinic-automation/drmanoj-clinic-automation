# S1129_DARPAN_ONE_READER — Darpan's tab: the book is the one reader

**Sanjeevni session 630 · 06-Dec-2026 · K4b-1 page 'darpan', found at S1127's live read (13:0x).**

S1127's view still drew two old folds under the book's list: the order tracker's "डीलर से अभी आना बाकी" (order_flow.dar_view) and
"भेजा गया — माल आने तक" (order_track) — a second reader of the same orders, with figures that differ from the book (TYRO BR 40 strip vs 10 left;
PANSPED L / DFO MR the book had closed). Plan v2 rule 1: one reader.

| file | from | to | what |
|---|---|---|---|
| `/root/finance/darpan_book.py` | 85ba27e7 (S1127) | `TO_PINS` | v1.1: `tab()` also carries `sent` — today's order lines from the book, per dealer |
| `/root/finance/darpan_kal.html` | 2d39b1d3 (S1127) | `TO_PINS` | the book view: the two old folds out; "आज भेजा — माल आने तक" from `sent` |

Nothing else changes; book.pages unchanged (the switch stays S1127's). Off ('darpan' not in book.pages): the tab as before, folds and all.
Proof (VM, 06-Dec copy + spine from the PC's MargArchive): walk 22/22 (S1127's 19 + W20 today's sent from the book, W21 no old folds,
W22 version), control on S1127's files 3/22 red. Undo: `bash /root/deploy/repo/deploy_kits/S1129_DARPAN_ONE_READER/undo_s1129.sh`.
