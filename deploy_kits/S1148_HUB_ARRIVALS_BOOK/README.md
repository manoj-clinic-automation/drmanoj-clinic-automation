# S1148_HUB_ARRIVALS_BOOK — the Hub's arrival questions read from the order book

**Sanjeevni session 636 · 07-Dec-2026 · START_HERE_636 step 3 · S617_BUILD_SEQUENCE row 8 (K4b-1), his "start that now" 05:15 IST.**

The Hub's Needs-you list asks him about medicines "counted as arrived when the dealer's bill was scanned — not in Marg's purchases". Those lines came from the stock figure's own arrival list. On the 07-Dec copy there were 9 such questions (4 shown, 5 folded as "old arrivals"). The order book, which reads the scanned bill's actual lines, says **7 of the 9 never came** (dropped or ordered again) and **2 came and are already in Marg**. All 9 were false questions.

With this kit, when `book.pages` names `hub`, those lines come from the order book: a line the book reads **"came — bill X scanned dd-mm, Marg entry pending"**, once Marg's purchases reach past its arrival day + `arrival.bill_grace_days` (3). Same look and the same panel and doors as before; S1075's "N old arrivals" fold still applies. Today that is **no line** (the one pending line, TRAMATEE P TAB 15T scanned 05-12, is still within its 3 days).

| file | from | to | what |
|---|---|---|---|
| `/root/finance/stock_watch.py` | 5895c406 | `TO_PINS` | one block before the job's main (61 lines, nothing else changed): `s1148_on` · `s1148_lines` · the arrival reader's name rebound — off, no book, or any fault: as before |
| setting `book.pages` | `wa,darpan,reception,owner` | `+hub` | set at [5/6]; undo takes it out |

**Not touched:** `stock_figure.py` (the stock of record — arrivals still counted exactly as before), `hub_panels.py`, `owner_console.py`, Amir's tapped-arrival lines (D712).

**Proof:** walk 15/15 on copies of the 07-Dec database with a spine built from the Marg archive; control on the live file 9/15 red (the kit's own checks), the rest green; 2 mutants killed (the grace edge; the "Marg entry pending" filter); the Hub's whole Needs-you list identical with `hub` off, and with `hub` on every non-arrival line unchanged; the 06:30 job runs clean; rehearsal on a made-up root.
Undo: `bash /root/deploy/repo/deploy_kits/S1148_HUB_ARRIVALS_BOOK/undo_s1148.sh` ('hub' out of book.pages, stock_watch.py back, restart).
