# S1374_ORDER_PAGES_FAST · Sanjeevni S714 · 15-Dec-2026

His 17:11 "start all": Darpan's order tab and the Purchase orders pages were slow (3 to 7 seconds live). Same screens, same figures, same lines billed; only the repeated reading is gone.

**Cause.** Every Purchase orders page first runs the whole "match the orders with Marg's bills" pass (`porders.detect_supplies`). That pass made a fresh reading context for every order line (S598 R1-C10: a context must see each write), so the same names, splits and bills were read about 170 times per page view -- 90% of the page's time. The order tab's first opening in each two minutes worked out every medicine's shelf figure and then used only the pace and the purchases.

| file | from | change |
|---|---|---|
| `porders.py` | 86bf84c0 | `_S1374Ctx`: one context per round, afresh after any write on the connection |
| `record_judges.py` | ec037f18 | `plan_repair` (read only) keeps one context; the answers about a line are asked again |
| `stock_figure.py` | e3a4fde4 | `norm`, `_bill`, `_clip20` fold one spelling once per process |
| `stock_watch.py` | 9c1a2b26 | `pad_norm`, `supkey` the same |
| `darpan_book.py` | 5aa54716 | `s1374_inputs`: the engine's own pace and purchase reads without the shelf step |

**Proof.** `walk_s1374.py`: four scenes (as it is, 120 lines un-billed, 12 twin orders, switch off), old and new files on their own copies, the clock stopped: 514 tables and 11 pages identical byte for byte, every medicine's figures identical. Offline 38/38; the old files as control 4 red or more; eight mutants (`mutate_s1374.py`), each red.

**Measured on the copy.** Purchase orders home 4.8 s first / 1.6 s after -> 1.2 / 0.25; late, maal, scan 1.5 -> 0.2; order tab first 2.1 -> 0.9.

**Not changed.** No table, no setting, no wording. The owner's `api/day` "inputs" note now names the engine's own last plan only (the order tab no longer overwrites it).

Off: `/root/finance/_off/S1374_OFF`. Undo: `undo_s1374.sh`.
