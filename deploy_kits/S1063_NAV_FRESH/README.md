# S1063_NAV_FRESH — the Hub's bar even when the browser cached it (Sanjeevni S596, 02-Dec-2026)

After S1061 a fresh load of the Sanjeevni Hub carries the bar, but a browser that cached the Hub earlier asks "changed since?" with the old file's tag and gets 304 -- its old copy, no bar. One appended S1063 block in `/root/finance/order_flow.py` (d4ccbc30 -> TO_PINS) drops those headers on the seven pages before the view, so the answer is always whole. Walk 7/7 (W07: the old tag now gets 200 with the bar), control 1/1 red on S1061's file (304, as live), rehearsal 9/9.
