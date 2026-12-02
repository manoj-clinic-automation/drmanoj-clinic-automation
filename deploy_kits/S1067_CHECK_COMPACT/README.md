# S1067_CHECK_COMPACT — K5: Purchase check, compact (Sanjeevni S596, 02-Dec-2026)

**What changes for him** on https://followup.dr-manoj.in/finance/purchase/page/check : only the rows with something open stay (December today: 4 With reception · 6 Returns · 8 Lock & NEFT). The rows with nothing open become one line — "Nothing open in: 1 Paper matches 0 / 0 · 2 Differences → Amir · 3 Confirm — yours · 5 You & Shavez · 7 Dealer summaries" — each name a tap that shows its row in place (a second tap hides it). Row 8 always stays. The old blue BACK bar goes (the purchase bar's Back replaces it). Every row's own words are unchanged.

**Files:** NEW `/root/finance/purchase_check_page.py` (the page alone; reads and writes nothing else) · `/root/finance/order_flow.py` 43176007 → TO_PINS (an appended S1067 block on the bar's hook).

**Proof:** walk 9/9 — the real check page drawn by purchase_app's own route on the 02-Dec copy (December and November) through a test Flask app with the bar's hook; jsdom 3/3; control 2/2 red; mutants 2/2 killed; rehearsal below.
