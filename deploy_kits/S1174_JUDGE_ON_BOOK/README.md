# S1174_JUDGE_ON_BOOK — an order the order book reads in Marg leaves "goods came, Marg pending"

**Sanjeevni session 651 · 07-Dec-2026 · S646_SJ7_PLAN kit 5 (K4c-c), order_judge · his "yes" 15:29 IST.**

The order flow (`order_flow.groups`, behind reception's strip, the lower part of his Purchase orders page, Darpan's old view, the Hub line and the two order duties) already takes every line's state from the order book (S1160). One verdict was still read from the raw order columns through `order_judge`: whether an arrived order is **in Marg**. That word alone decides between "goods came, Marg entry pending" and settled. On the 07-Dec copy two orders sat in "Marg pending" though the book reads their Marg bill — **L.K. Drug House 20-11 (KETOTRAM TAB, bill 12490)** and **Bass Pharma 20-10 (DYNAPAR QPS PLUS, bill 17456)**.

**What changes.** One block at the end of `finance/order_due_book.py` (59627418 → TO): when setting `book.pages` names **`judge`**, an order on whose lines the book reads a Marg bill stands in Marg, its bills joined. **One way only** — the book adds the word, never takes it away: the book reads no bill on seven call / paper orders written after their goods and Marg bill came (Mannat 60/71/82, Gunina 67, Janta 68, L.K. 70, Jubilee 114), which `order_judge` rightly keeps in Marg — a gap of the book's own match, recorded as a fault for the book before kit 6. Line states, words, layout and buttons are unchanged. Off, a stale book (> 9 h) or any fault: as before.

**Not in this kit (decided):** `order_today`'s "scanned, not yet in Marg" line is not drawn while the system order is held (`sysorder.on` 0) and its file gets step 5's clean rewrite — no add-on now. The scan box (S1058 scan ties) stays `order_judge`'s: a scan fact, not an order state.

**On the 07-Dec copy, side by side:** came, Marg pending 3 → 1; done 127 → 129; the oldest open item 48 → 5 days. No line changes.

**Proof.** `walk_s1174.py` 10/10 — off = the live files whole; on = an oracle (the live files fed the book's in-Marg word, computed independently); one way only; stale and failing book = the live files; 'flow' off = raw; writes nothing. Control 2/10 red; mutants killed: two-way (J2, J8, J10), the wrong word (J1), bills replaced not joined (J2); skipping the staleness check is equivalent (the old regroup stops on a stale book itself). Rehearsal on a live-shaped root.

**Install** (one line, on the server):
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1174kit && \cp -rp /root/deploy/repo/deploy_kits/S1174_JUDGE_ON_BOOK /tmp/s1174kit && bash /tmp/s1174kit/install_S1174_JUDGE_ON_BOOK.sh
```
[3/6] prints every order that moves on today's live copy; [5/6] prints the flow's counts off and on, then sets `judge`.

**Undo:** `bash /root/deploy/repo/deploy_kits/S1174_JUDGE_ON_BOOK/undo_s1174.sh` ('judge' out, the file back).
