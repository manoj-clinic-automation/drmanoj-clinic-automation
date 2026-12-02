# S1064_MONTH_LINE — K2: one month line (Sanjeevni S596, 02-Dec-2026)

**What changes for him:** under the bar of Purchase hub, Purchase check and Purchase bills, the same one line — e.g. "December so far: 8 bills arrived ₹33,952 · none entered in Marg yet (Marg reaches 28-Nov) · 1 scan needs a rescan · 1 return waiting for L.K.'s credit · NEFT waits for these". Each part opens its items in place. The hub is named "Purchase hub" and its months table carries the running month's row. On the orders page, "Your word — out of stock" keeps only what the purchase flow still reads out of stock (PANTAVIN 40 and FENARIC T4 drop off, settled as "not needed now").

**Files:** NEW `/root/finance/purchase_month_line.py` (read only) · `/root/finance/order_flow.py` 66eb1fcb → TO_PINS (an appended S1064 block on the bar's hook) · `/root/finance/order_d1053_msg.py` d06f8bc4 → TO_PINS (one line + an appended helper).

**Proof:** walk 8/8 on the 02-Dec copy + a test Flask app. Control 3/3 red. Mutants 2/2 killed. Rehearsal on a made-up root.
