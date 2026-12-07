# S1178_BOOK_BILL_MATCH — the order book reads the Marg bill of a call / paper order written after its goods came

**Sanjeevni session 652 · 07-Dec-2026 · S651_SHORT_SUPPLY_PLAN kit A (F-2061) · his "Mockup okay to build" 17:09 IST.**

The order book (`finance/order_book.py`, every 10 minutes) matched a Marg bill only to orders placed on or before the bill's day. Reception often writes a **call / paper order after the goods and Marg's bill came** — Marg's own match puts that bill on the line (`purchase_order_line.billed_bill_no`), and `order_judge` keeps it (rule (c)), but the book read the bill as "came without an order" and the order as "came — reception's Maal aaya, no bill scanned", or dropped it. And a line that **came from another dealer** kept that dealer and bill only in its words.

**What changes** (two counted edits in `_build` and `_state` + one block before `__main__`; 35988fbc → e2e25a97), behind the new `book.pages` word **`match`**:
- (a) before the arrivals are shared out, a call / paper line (never a WhatsApp message order — order_judge rule 6; never a cancelled line or one he said never came) takes, from the bill Marg's own match put on it, the lines of its medicine dated **before** its day and inside its own window (≤ 7 days) — oldest order first, never more than it ordered; the rest of the bill is shared out as before.
- (b) "came from X instead" keeps X in `other_dealer` and, when that arrival is X's **Marg bill**, its number in `bill_no` (a scan's stamp never).
Word off, or any fault in (a): the book exactly as before (worked out whole first, nothing given until it is).

**On the 07-Dec copy:** 26 old lines (Oct–Nov, all settled) on orders o25, o33, o39, o56, o57, o58, o60, o65, o67, o68, o70, o71, o82, o114, o127 read their Marg bill — came 243 → 248, dropped 70 → 65. Named: L.K. 70 LANZOL JUNIOR reads "4 of 56 came; ordered again 04-11 (order 79)" (Marg billed 4; order 79 re-ordered 52 — reception's 'all came' tap was wrong); Gunina 57 BIO D3 MAX reads its own bill 86865 (was 10 of 20 on 90978); Kedar 25 LOFTYPRED now 'ordered again 24-10 (order 58)' (bill 226 is order 58's by Marg's match); two later bills (Kedar 244 16-11, Gunina 100075 23-11) now read "came without an order" — no flag.

**Every reader side by side** (book written on two copies): the flow (reception's strip, his page, Darpan's old view, the duties, judge) — counts identical, rows differ only on those 15 old orders (their bills named); late / awaited lists, Darpan's tab, reception's paper asks, the dealer messages, the sent record — identical; Shavez's order list — 'came short' Gunina 57 off, L.K. 70 on; 'done' +56 +57 +65; the Hub's 373 arrival panels — identical; the stock figure of all 146 ordered items — identical; the nightly's ORDER_AGREE / NO_REASON — 0 both sides, FALSE_CARRY unchanged.

**Proof.** `walk_s1178.py` 17/17 on the 07-Dec copy: off = the live file's book, every line and event; a forced fault = the live file's book; (a) an oracle from Marg's own match + Marg's current lines (22/22 lines); WhatsApp never takes an earlier bill; (b) on both real lines and a made-up scan of another dealer; no line loses the bill Marg's own match gave it (A-D252); every reader side by side, a difference only on a changed order. Control on the live file 3/8 red (K3, K5, K8). Mutants killed: WhatsApp allowed (K4), a scan's stamp as a bill (K8). Rehearsal 13/13 on a live-shaped root (dry . install . again . undo . red at 4, 5 and after the word -- the file and book.pages back each time).

**Install** (one line, on the server; keeps running if the window closes):
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1178kit && \cp -rp /root/deploy/repo/deploy_kits/S1178_BOOK_BILL_MATCH /tmp/s1178kit && : > /root/deploy/S1178_install.log && (setsid nohup bash /tmp/s1178kit/install_S1178_BOOK_BILL_MATCH.sh > /root/deploy/S1178_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1178_install.log)
```
[3/6] prints the walk and every line that moves on today's live copy; [5/6] the book's counts off and on, then sets `match` (the book's next 10-minute run writes it). Undo: `bash /root/deploy/repo/deploy_kits/S1178_BOOK_BILL_MATCH/undo_s1178.sh`.
