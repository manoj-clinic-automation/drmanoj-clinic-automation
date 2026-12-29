# S1720_SANJ_REVENUE — the Sanjeevni revenue page (Sanjeevni, session 817, 29-Dec-2026)

**D1747 · plan `S815_REVENUE_DASHBOARD_PLAN` · his FINAL 18:50 on mock-up v1.4 (4wCLxU2sqXiASJrgvGVxy3).** Sanjeevni's own files.

## What it does
- **NEW `/root/finance/sanjeevni_revenue.py`** — `/finance/sanjeevni/revenue` for his login only (the medical unit's checker, manoj): My revenue · The year (+ Excel) · The month's work (+ Excel) · Expenses · Settings. `GET /finance/sanjeevni/revenue/api/month?m=YYYY-MM` for the parent (console month view, combined revenue page): `{net_sale_p, profit_sales_p, expenses_p, profit_month_p, counter_sales_p, returns_p, home_proc_p, losses_p, cost_sold_p, days, bills, upto, frozen, figured_at, estimated_p}`.
- **`/root/finance/sanjeevni_day.py` f3d7fae5 → TO** — one guarded mount block at the end of `init` (the hub_cash / patient_events pattern).
- **`/root/finance/finance_ui/finance_approvals.html` 74424710 → TO** — one link "Revenue" first in the Hub's Go to › Returns & sale.
- **finance.db** — NEW `sanj_rev_month` (a row a month: frozen, or the running month 'live'), `sanj_rev_line` (every sale line's price), `sanj_expense` + `sanj_expense_head` + `sanj_rev_setting` (his entries; the heads seeded in his order). Papers in `/root/finance/sanj_expense_papers/`.
- **crontab +1** `# S1720_SANJ_REVENUE` — 02:50 IST: every ended month not yet frozen is frozen; the running month re-figured. The installer runs it once (April – November frozen, December live) and prints the months.

## The rules (as proven)
Counter sales = `sale_item.amount_p` of the medical bills; returns = its CN rows; home / procedure medicines (`day_noncash_bill`, open) a pass-through — off the sales, their lines off the cost; losses at purchase price = Stock-watch gaps + an Expiry-watch batch on the day it is destroyed + a count's write-off spread over the months since the count before it by counter sales (months frozen before the count do not move: their share goes to the open months of the range); a line's value = strip rate × (strips + loose/pack); its cost = units × the item's price per unit from `purchase_line_now` (net ÷ ((qty+free) × pack); the bill on/before the sale else the nearest later; a 20-letter cut name by its first letters; no bill → the shop's average share, marked estimated). Expenses are read live (salaries 20,000 + 2,500 a month by themselves; every other head typed in, spread over the months it covers; 'Equipment bought' shown apart). Electricity / rent / internet / phone: asked once on the Expenses tab.

## Proof
- In the VM on the 29-Dec copy (the plan's `figures.json`): `walk_s1720.py NEW LIVE DB --expect` — WALK 21/21: December to the rupee (counter sales 4,82,240 · returns 7,482 · home 897 · proc 1,961 · losses 4,055 · net 4,67,845 · cost 3,14,245 · profit 1,53,600 · estimated 3,262), FY net 51,58,004; CONTROL red (0/21).
- On the box the installer runs the same walk on a copy of today's finance.db without `--expect` (the data is newer): WALK 20/20 — the doors, his login only, the nightly's freeze, every month's sums, cost = its lines, the pass-through, the strip-rate rule, the write-off spread whole, a frozen month unmoved by a late bill, an expense added with its paper / spread / taken back, wrong entries refused in words, salaries by themselves, the utilities question, no patient field, the Hub link, an old night said, healthz.
- The five pages looked at in Chromium at 1366 and 390 by a sub-agent; its findings fixed (the year table's width, a note row, the Settings layout and wording, the form's checkbox) and looked at again.
- Rehearsed in the VM on a box-shaped root (a copy of the 29-Dec finance.db, stubbed service and crontab): dry (WALK 20/20, nothing written) · install (April – November frozen, December live, figures as above) · again (ALREADY INSTALLED) · undo (both files back to their FROM pins, the line out, the two figure tables dropped, the entry tables kept) · drift (STOP at [2/5], nothing installed) · red at 4 and red at 5 (put back to the FROM pins, nothing left).

## Off / undo
- `touch /root/finance/_off/S1720_SANJ_REVENUE` — the nightly stops; the page keeps the last figures.
- `bash deploy_kits/S1720_SANJ_REVENUE/undo_s1720.sh` — sanjeevni_day and the Hub page back, the page off, the cron line out, the two figure tables dropped; **his expense entries kept**; restart.

check: none — a reading page for his login; its doors join the doctor's login walk (crawl).
