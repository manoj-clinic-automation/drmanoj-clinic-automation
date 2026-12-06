# S1115_RESOLVER_STEADY (06-Dec-2026, Sanjeevni S621)

Found by S1114's first server run: order_sheet._resolver keeps the first of several dealer names that read the same words
(BASS PHARMA DISTRIBUTORS PVT / PVT LTD), walking a Python set -- whose order changes with every program start. So a Bass scan
resolved to "...PVT" (no orders) on some starts and to "...PVT LTD" (the orders) on others: the tracker, the order sheet and the
orders pages could lose Bass's scans depending on which worker answered.

Fix: one helper _s1115_order() + one changed loop line in order_sheet.py. The names are walked in a steady order: a name with orders
first (newest first), then more Marg bills, then the longer name. Exact-name matches and learnt aliases are unchanged.

File: finance/order_sheet.py fa1536ee -> TO. Walk 2/2 (W01: every same-word group resolves to one name with orders under 10 program
starts; W02: the order on a made-up table), control 2/2 red (the live file: Bass splits across starts). Compare: a tracker pair may
change only on a scan whose resolved dealer changed. Undo: undo_s1115.sh.
