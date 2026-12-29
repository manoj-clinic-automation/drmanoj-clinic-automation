# S815 — THE SANJEEVNI REVENUE DASHBOARD — build plan for Opus (written at S815, the Sanjeevni chat, Fable 5.1, 29-Dec-2026 18:5x IST)

**His FINAL 18:50 IST on mock-up v1.4:** `https://claude.ai/artifact/4wCLxU2sqXiASJrgvGVxy3` — five views: My revenue · The year · The month's work · Expenses · Settings. Rulings D1744 (17:30–17:45) and his words of this session (18:28 – 18:50) govern. The build is a fresh Sanjeevni chat on **Opus**, one kit (two if the Expenses tab is split off — the builder's call), on the newest bundle's bytes. Nothing of the parent's or NK's is changed.

## 1 · What the page is

Sanjeevni's own revenue page in NK's shape (`lab_month.py`) and the clinic's (`clinic_revenue.py`, S1712/S1713 — read it whole from the 30-Dec bundle; it is the nearest sibling), for the owner's login only, PC-first, from **1-Apr-2026**. Every month that has ended is frozen on the 1st; the current month is re-figured each night after the day's sale report is in.

**Doors (owner only, `require_fn` manoj):**
- `/finance/sanjeevni/revenue` · `/finance/sanjeevni/revenue/year` · `/finance/sanjeevni/revenue/work` · `/finance/sanjeevni/revenue/expenses` · `/finance/sanjeevni/revenue/settings` (`?m=YYYY-MM` on the month pages; ‹ month links as on the mock-up)
- `GET /finance/sanjeevni/revenue/api/month?m=` — the month's figures as data (the parent's `month_read` and combined revenue page read THIS; tell the parent the shape at the close, D1659)
- `POST /finance/sanjeevni/revenue/expenses/api/add` · `/api/void` — the expense boxes (two-tap, no confirm dialog — his rule of 18-Nov)
- `/finance/sanjeevni/revenue/api/healthz`

**File:** NEW `/root/finance/sanjeevni_revenue.py` (one file, HTML inside as the sibling pages do), mounted by ONE guarded block in `sanjeevni_day.init` (the pattern of `hub_cash` / `hub_panels` there; off by `/root/finance/_off/<KIT>`). One tile on the Sanjeevni Hub (owner's) and one link on his console's month view are the parent's/hub's one-line adds — hub tile ours, console link told to the parent.

**Tables (finance.db, ours):** `sanj_rev_month` (frozen months: every figure of §2 as columns, `frozen_at`, `kit`), `sanj_rev_line` (every sale line's price: `line_id, sale_date, bill_no, is_return, item, units, value_p, cost_p, how, src_bill, estimated`), `sanj_expense` (`id, head, amount_p, on_date, covers_from, covers_to, paid_from, paper_path, note, by, at, void_at, void_by`), `sanj_expense_head` (the heads of §3, seeded by the installer). Append-only where a value changes (a re-price writes a new row, the old row keeps `superseded_at`).

## 2 · The figures — the rules, exactly as proven on the 29-Dec copy

Working scripts: `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S815\price_engine.py` · `figures.py` · `mk_mock.py` · `add_expenses.py` (the mock-up's own numbers came from them; the builder reproduces them before changing anything).

**Counter sales** = Σ `sale_item.amount_p` of the medical unit's bills (`source_ref` A… / S…, joined to `day_entry.business_date`), i.e. Marg's bill after discount. **Returns** = Σ `sale_item` rows whose `source_ref` starts `CN` (stored positive). *Credit notes before June are not in the copy (April–May show 0); the spine holds them — read `spine_read.credit_notes` if the builder can, else note it on the page.*

**Home · procedure medicines** = `day_noncash_bill` rows, `status='open'`, `head in ('home_medicine','procedure_medicine')`, by `bill_date`. **His ruling 18:28: a pass-through** — taken off the counter sales AND their lines left out of the purchase price of what was sold (match the bill's lines in `sale_line_item` by `(business_date, bill_no)`).

**Expired stock and losses, at purchase price** = (a) `stock_watch_loss_line` with `void_at IS NULL`: `gap_units × unit purchase price` on the line's day; (b) an Expiry-watch Dump batch **on the day it is dumped** (the outcome row; a batch returned to the dealer — `wapas` — is never a loss); (c) a stock count's write-off (`stock_writeoff_run.cost_p`) **spread over the months since the count before it, in proportion to each month's counter sales** — his ruling 18:28 (the 27–28 Sep count: ₹44,850 over April–September). Until a Dump outcome exists, the Dump's value at purchase price shows apart in section 3 ("still on the shelf"), never deducted.

**Net sale** = counter sales − returns − home − procedure − expired and losses.

**Purchase price of what was sold** (D1744): for every `sale_line_item` row (`is_return=0`, not a pass-through bill): `units = strips × packn(pack) + loose` (qty_raw `s:l`; packn = the last number of `pack`, e.g. `1*15` → 15); **`amount_p` is the rate per pack, not the line's value** — line value = `amount_p × (strips + loose/packn)` (proven: 491 of 523 December bills add up to `sale_item.gross_p`; the 32 others were edited after export — priced as exported, said on Settings). **Unit price** from `purchase_line_now` (`direction='PURCHASE'`, `net_amount_p>0`, `qty>0`): `net_amount_p ÷ ((qty + free) × packn(packing))` — one price per bill line, free strips included, no batch matching. **Which bill:** the same normalised name (`[^A-Z0-9]` stripped), the latest `bill_date ≤ sale date`, else the earliest later. **A name Marg cuts at 20 letters:** a purchase name whose first 20 letters normalise to the sale name (one candidate → it; several → the one with most purchase lines). **No bill at all** (50 names, ₹60,015 since April — the 42 pre-April items + a few respellings): `cost = value × the shop's average share` (= Σcost ÷ Σvalue of every priced line, 64.9 % on the copy), row marked `estimated`; the page shows the month's estimated rupees. A return line's cost (same engine) is put back. **Cost of sold** = Σ sale-line cost − Σ return-line cost. A purchase bill entered late re-prices the current month that night; frozen months never move.

**Profit from sales** = net sale − cost of sold. **Store expenses** = §3's month figure. **Profit of the month** = profit from sales − store expenses. Per-day, average bill, bills, days (= days with a bill), vs last month — as on the mock-up.

December on the copy (sales to 26-Dec): counter sales 4,82,240 · returns 7,482 · home 897 · proc 1,961 · losses 4,055 · net 4,67,845 · cost of sold 3,14,245 · profit 1,53,600 (32.8 %); FY Apr–Dec net 51,58,004. The builder's walk reproduces these on the 29-Dec copy to the rupee before the install.

## 3 · Expenses — his heads (18:33 – 18:47)

Heads, in this order: **Salaries** (Darpan 20,000 + Amir 2,500 a month, by themselves; Darpan's perks typed in on the month given — *the staff register's sheet shows Darpan 15,000: his word 20,000 wins here; told him*), **Marg ERP licence** (annual ÷ 12), **Licences & renewals** (drug licence, shop, fire…; each ÷ its term), **GST paid** (the composition levy per quarter ÷ 3), **Accountant (GST filing)** (monthly), **Chartered accountant** (annual ÷ 12), **Stationery**, **Carry bags**, **Consumables**, **Equipment upkeep** (the Sanjeevni PC = the medical PC, UPS, printer, the reception mobile — repairs, batteries, recharges; a NEW machine is shown apart as equipment bought, never a month's expense), **Miscellaneous**. Electricity · rent · internet · phone: NOT in the plan — the page's section 2 asks him once; a head is added on his word.

**For now every head the system does not hold is typed in its own box** (his 18:39): `+ Add an expense` → head · amount · date · paid from (drawer / bank / his pocket) · covers (this month / a quarter / a year — spread by itself over the months covered) · paper (photo or scan, or 'no paper') → Save, then Yes on the line (two taps). Later, and NOT in this kit: a Marg or licence renewal saved on the Scan App's Licences page and a bill tagged Sanjeevni land here by themselves (a PLANNED line with the Scan App first).

Sections of the tab: tiles (expenses · profit from sales · profit after expenses · annual heads spread) · 1 by head (figure · where it comes from · when) · 2 not listed by you · 3 paid this month (every line with its paper) · 4 add an expense · 5 the year.

## 4 · What runs by itself

- Nightly cron line `# <KIT>_SANJ_REVENUE` after the sale ingest (02:4x IST): re-figure the current month into a cache; on the 1st freeze the month that ended into `sanj_rev_month`. The page reads the cache; a cache older than 36 h says so (never a wrong figure).
- `/api/month` for the parent (console month view, combined revenue page). The parent's `month_read.py` today shows "Sanjeevni — counter" from `sanjeevni_cash`; the new rule replaces both old figures (the parent's message `parent_S812_to_sanjeevni_revenue_rule`) — the parent switches on his word, told at the close.
- Excel of The year and The month's work (as the lab page: one button).
- Doctor: `check: none — a reading page; its healthz joins the parent's walk` (CLOSE_ROUTINE §2b).

## 5 · Proving it (BUILD_NORM)

py_compile · `walk_<kit>.py` on a copy of finance.db: December's figures to the rupee against `figures.json`, the line-value formula on the 491 bills, the pass-through, the write-off spread, an expense added/voided and spread over its months, a frozen month that does not move after a late purchase bill, every door 200 as manoj and 302 as a visitor, no patient field read or shown · control red on the old files · rehearsal dry/install/again/undo/drift/red4 on a box-shaped root · NO_PHONE_NUMBERS clean · `.gitignore` allows · his `publish <KIT>` line (phone) + the PC fallback line.

## 6 · Not in this kit

Marg's own sale-profit report as a cross-check (the medical PC, later); the respelling table (0.1 %); the Scan App links of §3; the console link (the parent's one line); the combined revenue page (the parent's).

*S815 · the Sanjeevni chat · canon at the close; also `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S815\`.*
