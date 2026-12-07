# S1175_HUB_PANEL_BOOK — the Hub's arrived panel reads the order book

**Sanjeevni session 651 · 07-Dec-2026 · S646_SJ7_PLAN kit 5 (K4c-c), hub_panels' arrived panel · his "Go" 15:52 IST.**

The panel that opens from the Hub's "counted as arrived, not in Marg" line (and from the folded old lines) decided "Settled" and wrote its head ("counted as arrived <time> by <who>") from the raw order columns. On the 07-Dec copy 76 lines read differently from the order book: 49 lines the book reads dropped or out of stock still offered "Ask Amir to enter it / Never came"; 18 lines the book reads came on a Marg bill still opened unsettled.

**What changes.** One block at the end of `finance/hub_panels.py` (21aaf511 → TO): when setting `book.pages` names **`panel`** and the book is fresh (9 h), a line the book holds reads the book's word — **one way only**, the book settles a line, never unsettles one (a line Marg's raw match already billed keeps its panel, S1075's "came instead" undo included):
- the book reads a Marg bill on it → "Settled: Marg bill N carries it now." (the panel's own words)
- the book reads it dropped / out of stock → "Settled: <the book's reason>" (e.g. "not supplied -- dropped 06-11")
- anything else → the panel as it was, its head reading "the order book: <reason>"; every button (S1075's four) unchanged.
Off, a stale or missing book, a line the book does not hold, or any fault: the panel exactly as before.

**On the 07-Dec copy, side by side:** settled by the book's Marg bill 18 · settled by the book's drop / out of stock 49 · head from the book 9; the old-lines panel the same; every panel already settled unchanged.

**Proof.** `walk_s1175.py` 10/10 — every order line's panel off = the live file; on = an oracle (the live panel and the book's row judged independently); one way only; lines the book does not hold, a stale and a failing book = the live file; buttons kept; writes nothing. Control 2/10 red; mutants killed: two-way (P2, P4), the wrong word (P1), out of stock not settled (P2), no freshness check (P6, P7). Rehearsal on a live-shaped root.

**Install** (one line, on the server):
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1175kit && \cp -rp /root/deploy/repo/deploy_kits/S1175_HUB_PANEL_BOOK /tmp/s1175kit && bash /tmp/s1175kit/install_S1175_HUB_PANEL_BOOK.sh
```
[3/6] prints the kinds of change on today's live copy; [5/6] the panels off and on, counted, then sets `panel`.

**Undo:** `bash /root/deploy/repo/deploy_kits/S1175_HUB_PANEL_BOOK/undo_s1175.sh` ('panel' out, the file back).
