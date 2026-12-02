# S1060_PURCHASE_NAV — K3: one navigation bar (Sanjeevni S596, 02-Dec-2026)

**What changes for him:** the same bar at the top of his seven purchase pages — Purchase hub · Purchase check · Purchase bills · Purchase orders · Stock check · Vendor payments · Sanjeevni Hub. Same tab, the page he is on marked, and "← Back to …" the page he came from (shown only when he came from another page of the site). Reception's strip preview (`?rec=1`), staff pages, JSON doors, POSTs and redirects are untouched.

**File:** `/root/finance/order_flow.py` 6549936c → TO_PINS (one appended S1060 block: an after-request hook mounted by order_flow's init chain).

**Proof:** walk 6/6 on a test Flask app with the kit's own order_flow (all seven pages + a month's payments sheet, the page marked, once, at the top of the body; none on the excluded answers; mounted once; a fault leaves the page as it was; the back script parses). Control 3/3 red. Rehearsal 9/9.
