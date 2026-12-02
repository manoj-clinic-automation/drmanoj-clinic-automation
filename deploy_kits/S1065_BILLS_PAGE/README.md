# S1065_BILLS_PAGE — K4: his Purchase bills page (Sanjeevni S596, 02-Dec-2026)

**What changes for him** on https://followup.dr-manoj.in/finance/purchase/page/scans :
- The four tiles open their lists in place — In Marg · Arrived and scanned · both · **Still to come** (the orders on the way, listed here; same tab).
- Every "Open the paper" becomes **Show scan**: the scan opens under its row, on the page; a second tap folds it.
- "Scans with no Marg bill": one card per scan — *B-0370 · L.K. DRUG HOUSE · RT-117188 · ₹395 / bill scanned 01-12 · not in Marg yet · Amir's next visit / [Show scan]*; the unreadable one reads *bill scanned — unreadable, rescan asked 01-12 · reception rescans it*.
- Explanations cut (the intro, "Your orders page …", "Provisional means …", "Each counts …", "never here", the old blue BACK bar — the purchase bar's Back replaces it). The reads-right tolerance is folded, kept whole.

**Files:** NEW `/root/finance/purchase_bills_page.py` (read only) · `/root/finance/order_flow.py` e25a9c66 → TO_PINS (an appended S1065 block on the bar's hook).

**Proof:** walk 10/10 — the real page drawn by purchase_app's own route on the 02-Dec copy through a test Flask app with the bar's hook (stand-in scans where the scan app is out of reach). Page behaviour in jsdom 8/8 (tiles open, swap, close; Show scan opens under its row and under a card, folds again; no new-tab paper link). Control 3/3 red. Mutants 3/3 killed. Rehearsal below.
