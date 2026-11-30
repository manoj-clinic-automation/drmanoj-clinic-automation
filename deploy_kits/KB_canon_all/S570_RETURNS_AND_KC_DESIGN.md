# S570 — PURCHASE RETURNS (D1155 a) + K-C THE SWITCH — design for his look — 30-Nov-2026 (Sanjeevni, Opus)

Nothing built. Measured on the 30-Nov database copy (device VM only) and the 30-Nov bundle + deploy_kits S1005/S1010.

## A · Purchase returns — the physical side (mock-up v1: https://claude.ai/artifact/NiDXtGiVqDn8AbxTTwZhLZ)

Found: S740_PURCHASE_RETURNS (07-Nov) already tracks the PAPER side — a return written on a delivery bill (s740_answer 3 rows),
every Marg minus bill ('marg'; 8 since April, Rs 10,886; none in Oct/Nov), and the owner's own "Record a return" (s740_own: 0 rows
ever). Nothing records the PHYSICAL side: goods set aside, picked up later by the dealer's man, gone from the shelf before Marg knows.

The flow (one kit, Sanjeevni's own files + one Scan App reader line, D646):
1. SET ASIDE — Darpan (Kal ka hisaab, a folded "Dealer ko wapsi" part) or the owner (Expiry watch row button; his Returns section):
   item search, batch from the shelf, quantity, one-tap reason (expiry near · not selling · wrong goods · broken · excess); the dealer
   = the supplier of that batch's own bill (changeable among that item's dealers); value at that bill's purchase rate. No rate typed.
2. SLIP — one A5 "Goods return slip R-nnnn" per dealer (items, batch, exp, qty, rate, value, two signature lines), printed by Darpan.
3. PICKED UP — the signed slip scanned by reception on the pharmacy lane with the evening bills (the reader knows the title + R-number).
   No staff tap: the scan is the event (11-Oct rule). A slip printed and not scanned in 3 days -> the owner's line only.
4. IN MARG — Amir's card from the scan: "Purchase return Marg mein daalein" with the slip inline + lines; "Kar diya"; proved by his next
   purchase export (that dealer's minus bill of that size) -> S740 'marg' row claimed by its R-number.
5. CREDIT — closed by S740's existing roads: credit note scanned / taken off a later bill / the dealer's month summary.
   Credit open > 30 days -> red on his list; Ask the dealer (reception's WhatsApp) · Wait 15 days · Accept the loss.
Stock: from SET ASIDE the units are "in the return box" (Stock check explains a shortfall up to that, never a loss; the system order
does not count them as shelf); from the scan until Marg's return, "gone for return R-nnnn".
HIS ONE CHOICE (on the mock): a credit still awaited at month end — A hold that month's NEFT (today's S740 rule) · B pay the month,
the credit stays on his list and on that dealer's next payment line.
Returns at delivery (S740 on_bill) unchanged.

## B · K-C — the switch to the system's order

Today (S1005/S1010): the system list is made final by Darpan or the owner into order_sysfinal — a SHADOW; reception's cards,
WhatsApp, arrivals, scans and every D1053 add-in (lock, nudges, 20:00 summary, late, wrong bill) run on Darpan's Marg sheet
(order.source = marg_sheet, order.d1053 = 1). The legacy order.source = darpan/system paths (S410/S485) predate D1053 and would drop
reception back to an older screen — NOT the road.
The switch (decided): on the final, the final's snapshot is loaded as the day's order sheet through order_sheet.load_rows(src='system')
— so reception's screens and every D1053 add-in run unchanged on it. Setting order.sheet_from = system | marg (the owner's one switch on
his page); fallback the same day: not final by order.sys_cutoff (13:00) -> the owner's push + one tap "use Darpan's Marg sheet today".
Marg entry numbers are absent on a system sheet: old lines close by D1053's decisions and the bill scans (S543 2.8's Marg-closing rule
does not apply). Visible change: reception — the heading says whose list; Darpan's tab — the Marg fold stays off unless fallback.
TIMING: after item 3 of START_HERE_570 (Darpan's first live day, 01-Dec) shows the list made final in time; build on his word.

## C · Addendum at the S570 close (16:4x IST) — his rulings after this paper, and what S1014 built

- **15:50 "Purchase return — all good, proceed" (D1167):** the flow in A stands; his one choice taken as **B** — a credit still awaited at month end does not hold the NEFT; it stays on his list and on that dealer's next payment line. **15:51:** the slip is **A5**, printed by **reception and Darpan** (and him) — not Darpan alone as A.2 says.
- **15:50 on K-C (D1169) — supersedes B's "owner's one switch":** no switch. Whichever list is made final first that day — the system's or Darpan's Marg sheet — becomes the day's order (the system final loaded as the day's order sheet, source `system`); the other list is shown beside it, its extra lines one tap to add. Build after Darpan's first day on the new tab.
- **Built as S1014_RETURNS_DESK (part 1, live 16:21):** set aside + the A5 slip — `purchase_return.py` (NEW), an appended block in `order_flow.py`, one script in `darpan_kal.html`; one open unprinted return per dealer; a printed slip takes no line in or out; withdraw the owner's only. Parts 2 (the scan, Amir's card, S740's claim, the credit roads, the month rule) and 3 (Stock check, the order engine, the Expiry watch) follow — Runbook §2B items 3 – 4.
