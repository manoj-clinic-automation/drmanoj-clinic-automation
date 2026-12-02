# S594 — Your five purchase pages: the FINAL build plan (Fable, 02-Dec-2026 · supersedes the plan in S592_PURCHASE_PAGES_PLAN.md)

Your own pages only — no staff screen changes, except that Darpan's and reception's lists read the same corrected tracker (they call `order_flow.groups()`), so their false "missing" lines go too. Each kit is built and tested on a copy first, installed with your publish and one server line; you see each page live; the current view stays until you say it can go. **The stock of record is not touched by any kit here.**

| # | kit | what it fixes |
|---|---|---|
| **K1a** | **The order tracker's own judgement** (order_track / order_flow — Sanjeevni's own; `stock_figure.carried()` untouched). Rules: (1) a bill line closes the **newest** open order line of that medicine from that dealer dated on or before the bill; (2) **earlier** open lines of the same medicine from that dealer close with it — "came later, on bill N dd-mm"; (3) **another dealer's** bill closes a line only within 7 days of the order — "came from X instead"; (4) reception's **"missing" tap** = "not in this delivery", so the line still closes when the dealer's later bill carries it; (5) an order whose scan is **tied but not yet in Marg waits** — "arrived — Marg will confirm" — and takes no older bill; (6) an order with **no arrival** (no tap, no scan) is never "in Marg", whatever bill rule (c) found; (7) **"not needed now — N strips on the shelf, about D days"** when the stock of record lasts past the dealer's cover days (the morning list's own test), on an out-of-stock or short line. Today's 12 "still missing" become **2** (DFO 4X GEL, FENARIC T4) + 1 "not needed now" (PANTAVIN 40). | 17; Q2-7, Gunina 30-Nov |
| **K1b** | **Scan ties.** One scanned bill answers **every** order of that dealer received the same day that has no scan of its own (Janta 30-Nov + 01-Dec = one bill). An unreadable scan reads **"bill scanned — unreadable, rescan asked"**, never "no bill scanned". A scan with a **new** bill number tied to an arrived order is a new bill awaiting Marg — no duplicate question to reception (B-0377). | 10, 11 |
| **K3** | **One navigation bar on every purchase page** + a back link to the page you came from: Purchase hub · Purchase check · Purchase bills · Purchase orders · Stock check · Vendor payments · Sanjeevni Hub. Same tab, never a new one. | 1, 16, E |
| **K2** | **One month line, the same words everywhere** (hub, check, bills page, console): *"December so far: 8 bills arrived ₹33,952 · none entered in Marg yet (Marg reaches 28-Nov) · 1 scan needs a rescan · 1 return waiting for L.K.'s credit · NEFT waits for these"*. Each part opens its items in place. The hub is named **Purchase hub** and gets its December row. | 3, 4, 5, 11, 12 |
| **K4** | **Purchase bills page.** Tiles open their lists in place ("Still to come" lists the 4 orders here). Every scan opens inline (the check page's viewer). Each scan card: what it is · what Marg holds · the next step with its button. December scans read "bill scanned dd-mm · not in Marg yet · Amir's next visit". Explanations cut. | 6–9, 13, 14 |
| **K5** | **Purchase check, compact.** Only rows with something open; the zero rows become one line. | 2 |
| **K6** | **Purchase orders, re-laid.** Status line first; one folded section per state with a one-line summary; held items and returns in their own folded sections below. | 15 |
| **K7** | **Stock check: a Stock list first.** Every item with its stock now (the one stock of record), Marg's figure, its last count; a search box; three filters (need a look · waiting for Marg · at zero). The 15 bands become 4 folded groups: *Yours to do · Waiting on Amir / others · Need a look · For reference*. | E |

**Order:** K1a → K1b → K3 → K2 → K4 → K5 → K6 → K7. K1a first because it is wrong data on three screens (yours, Darpan's, reception's); K1b closes the two scan faults; K3 is the smallest and touches every page, so it goes before the month line.

**What changed from S592's plan:** K1 split in two and re-founded (the tracker reads for itself; the spine is not rebuilt); its rules written out (above); the B-0377 "Same bill / Not in Marg" item dropped (it is order 118's new bill); K3 before K2; the December wording. **Nothing else changed.**

**Proof each kit must carry (S258 / F-1912):** K1a is measured on **every** open line of the 02-Dec copy before install — the walk prints the 12 → 3 change line by line and the 102 "done" orders unchanged; K1b on every December scan; the layout kits by a jsdom page walk and your live look.

**For your decision — one thing:** rule (3): when a medicine comes from *another* dealer within 7 days, the line closes as "came from X instead". Say **no** if you would rather it stayed open until you tap it. Everything else is settled.

**Next after K7 (not in these kits):** your command console's data feed (`/finance/console`, `/finance/console/month`) — Runbook §2B item 1.

*S594 · Fable 5.1 · the Sanjeevni chat · 02-Dec-2026 · the build by Opus in a fresh Sanjeevni session, K1a first, on the newest bundle's bytes.*
