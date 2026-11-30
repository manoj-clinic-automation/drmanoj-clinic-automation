# S1011_MONTH_STOCK_LINE — the parent, S568, 30-Nov-2026 (F-1768)

**What he sees:** on his month page (`/finance/console/month`), under *Sanjeevni — counter*, one more line when the month holds
Darpan's STOCK bills (the batch swap, S982): **"− STOCK bills (the batch swap, no cash)"** with *sale ₹… · return ₹…* beside it.
A matched pair nets to 0 and is still shown; a lone STOCK sale comes off (never income); a lone return shows as "+".
The Sanjeevni subtotal now follows the Hub's own rule (`sanjeevni_cash.month_rows`: cash income − (stock_p − stock_back_p)).

| file | owner | FROM | TO |
|---|---|---|---|
| /root/finance/month_read.py | the parent | 5fe72275 (S1006's TO) | cd7db9eb |

- No table, no data written, **no restart** — `month_read.py` is read only by `owner_console.py --build`, a fresh process each time.
- Proof on the 30-Nov database copy: walk 8/8 (W1 every month's Sanjeevni subtotal = the Hub's income; W2 November's 28-Nov pair
  shown, nets to 0; W3 no line in a month without STOCK bills; W4 a lone STOCK sale; W5 a lone return; W6 nothing unread; W7 grand total = the heads);
  the control (the live file) red on 4; the month reading FROM vs TO (every part that reads from finance.db) equal but the one line and the totals it moves.
- Install (one line, any hour):
  `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1011kit && \cp -rp /root/deploy/repo/deploy_kits/S1011_MONTH_STOCK_LINE /tmp/s1011kit && bash /tmp/s1011kit/install_S1011_MONTH_STOCK_LINE.sh`
- Undo (one line): `cd /root/deploy/repo && rm -rf /tmp/s1011kit && \cp -rp /root/deploy/repo/deploy_kits/S1011_MONTH_STOCK_LINE /tmp/s1011kit && bash /tmp/s1011kit/install_S1011_MONTH_STOCK_LINE.sh --undo`
- Known limit: the walk dates its made-up STOCK rows on 27-Nov and reads November; it needs that day in the database (it is).
