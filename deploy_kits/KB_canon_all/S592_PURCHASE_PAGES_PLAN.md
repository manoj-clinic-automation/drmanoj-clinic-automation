# S592 — Your five purchase pages: answers and one plan (02-Dec-2026, Sanjeevni)

Read live in your login (manoj) at 07:1x on 02-Dec, then traced in the code and in the 02-Dec database copy. Nothing has been built or changed yet.

## Answers

### A · Purchase check (`/finance/purchase/page/check`)
1. **No way back.** Four of the seven links at the top lead to pages with no way back: Purchase orders, Phone book, Salt list and Stock check. Stock check does not even carry the purchase links. "← BACK" goes to the portal, not to the page you came from.
2. **Spread out.** The page has eight rows. On 02-Dec, five of them say "0 / Nothing here", and each still takes a row of its own. Only rows 4 (reception, 2) and 6 (returns, 1) need anything.

### B · Hub (`/finance/purchase/page/hub`)
3. **The description is confusing.** "Counted months only… Every page reads the one list" describes the machinery, not your purchases.
4. **"0 paper matches".** The two links do give the same numbers: 0 / 2 / 1 / 3 open on all three pages. What differs is that the full list also shows **8 scanned bills (₹33,952) waiting for Marg**, and the check page and the hub never mention them. "Paper matches" counts Marg bills checked against paper. It is 0 because Amir has not entered any December bill in Marg yet: Marg's bills on the server stop at 28-Nov. So the line reads as "nothing matches" when the real state is "8 bills arrived, none entered in Marg yet".
5. **Name and December.** The page calls itself "Marg Purchases" and the link says "Hub". It also has **no December row** in its months table.

### C · Purchase bills (`/finance/purchase/page/scans?month=2026-12`)
6–7. **Tiles.** The four tiles cannot be clicked. "Still to come" (4 orders: Yuvika, Ravi, Deepam, Bass, all due 02-Dec) only sends you to the orders page.
8. **Wording.** About a third of the page is explanation.
9. **Scans open in a new tab.** The inline viewer already exists on the Purchase check ("Show scan"), but this page does not use it.
10. **11 / 8 / 10, and "no scan".**
    - **11** is the orders page's count of arrivals.
    - **8** is the scanned bills that read right.
    - **10** is the scans: the 8, plus B-0374 (Shraddha, unreadable) and B-0377 (Saisun).
    - The page says "arrived with no bill scanned yet: Janta 01-Dec, Shraddha 30-Nov", but Janta's bill **is** scanned (B-0373, read right) and Shraddha's **is** scanned (B-0374, unreadable). The scan is not being tied to its arrival.
    - L.K.'s 01-Dec bill is scanned (B-0370, ₹395). The other L.K. paper you saw is the **return slip R-0001**, a different paper. It is not listed on this page at all.
11. **What each count is:**
    - "2 with reception" = **B-0374** (Shraddha, no number or amount readable, rescan asked once) and **B-0377** (Saisun IP009260, 27-Nov, ₹4,774 — very likely a November bill, already in Marg, that was not found).
    - "1 return pending" = **R-0001**, L.K., NEWTEL H 40, 3 strips, ₹109. Amir enters it in Marg on his next visit.
12. **"0 of 0 settled · 3 open"** means 0 Marg bills paid out of 0, and the same 3 items as point 11. It reads two ways.
13–14. **Scan cards say nothing to act on.** The Marg column is blank, there is no button, and no "who does what next".

### D · Purchase orders (`/finance/porders/flow`)
15. **Jumbled.** The page is 3,047 px long with 167 folds. A 14-row held-items table and the returns sit **above** the status line.
16. **No way back** to the Purchase check, the Purchase hub or the Sanjeevni Hub.
17. **"Still missing" is wrong — the cause is found.** The tracker gives each dealer's bill to only ONE order, so a medicine that came later never closes the older order line. Of the **12** medicines listed as missing, **5 actually came**:
    - **VINDON**: Shivaaz bill 4418, 25-Nov, +30 strips; shelf now 29 strips.
    - **XEPOD 200** and **C2CALZ**: Kedar bill 253, 23-Nov. That bill was credited to an **old 24-Oct order** instead.
    - **CALFLIP CQ**: Shivaaz bill 3780, the day after the order, 17-Oct. It has sat on the list for 47 days.
    - **Q2-7**: Mannat bill scanned 01-Dec as B-0372.

    **PANTAVIN 40** (there is no "PANTAVIN D") really did not come on the 10-Nov and 13-Nov orders — the dealer said out of stock. But the shelf has 43 strips, so it is not short.

    The real ones left are: DFO 4X GEL (Gunina, 20-Nov), FENARIC T4 (Shraddha, dealer out of stock), and Gunina's order of 30-Nov, which is only 2 days old.

### E · Stock check (`/finance/stockcheck/`)
- **Too much.** The page is 7,348 px long with 539 folds, 15 bands and 12 sections.
- **There is no stock list.** Figures are spread across the bands:
  - "Need a look" 43
  - "Deliveries waiting" 16
  - "No shelf figure" 24
  - "Agree": only the 180 items in stock, behind a fold. The 145 at zero are never listed.

## The plan — one kit at a time, your own pages only (no staff screen changes)

| # | what | fixes |
|---|---|---|
| **K1** | **The order tracker reads the bills.** Each bill line closes the oldest open order line of that medicine from that dealer. A medicine that came later on any bill (Marg or a scanned bill) closes itself as "came on bill N, dd-mm". An "out of stock" line whose shelf stock already covers its need closes itself as "not needed now — X strips on the shelf". The same correction reaches Darpan's and reception's lists, so they get fewer false lines. Scans are tied to their arrival (Janta and Shraddha). | 17, 10 |
| **K2** | **One month line, the same words everywhere.** On the hub, the check, the bills page and the console: *"December so far: 8 bills arrived ₹33,952 · none entered in Marg yet (Marg reaches 28-Nov) · 2 scans need reception · 1 return waiting for L.K.'s credit · NEFT waits for these 3"*. Each part opens its items in place. The hub page is named **Purchase hub** and gets its December row. | 3, 4, 5, 11, 12 |
| **K3** | **One navigation bar on every purchase page**, plus a back link to the page you came from. The pages: Purchase hub · Purchase check · Purchase bills · Purchase orders · Stock check · Vendor payments · Sanjeevni Hub. Same tab, never a new one. | 1, 16, and E |
| **K4** | **Purchase bills page.** Tiles open their lists in place ("Still to come" lists the 4 orders here). Every scan opens inline. Each scan card says what it is, what Marg holds, and the next step with its button. B-0377 is shown beside the November Marg bill it most likely is, with *Same bill / Not in Marg*. The explanations are cut. | 6–9, 13, 14 |
| **K5** | **Purchase check, compact.** Only rows with something open are shown. The zero rows become one line. | 2 |
| **K6** | **Purchase orders, re-laid.** The status line goes first, then one folded section per state, each with its one-line summary. Held items and returns move to their own folded sections below. | 15 |
| **K7** | **Stock check: a Stock list first.** Every item with its stock now (the one stock of record), Marg's figure and its last count, a search box and three filters (need a look · waiting for Marg · at zero). The 15 bands become 4 folded groups: *Yours to do · Waiting on Amir / others · Need a look · For reference*. | E |

K1 goes first because it is wrong data. K2 and K3 are small and touch every page. K4 to K7 are layout. Each kit is built and tested on a copy first, then installed with your publish and one server line. You see each page once it is live, and the current view is kept until you say it can go.
