# S824 — ONE EXPENSE TABLE FOR THE ESTATE, AND THE GROUP REVENUE PAGE — plan for the build (the parent, 30-Dec-2026, Fable)

**His rulings today (08:15 → 11:14 IST), all on the mock-up `https://claude.ai/artifact/7SASsyYmtLu85NZXiet8PX` (v4, 16 versions):**
08:15 refine the look; the lab's net from *his* patients as a separate view beside the whole lab · 08:38 one more view counting the clinic, Sanjeevni and only his patients' net lab collection; a corporate, professional look · 08:57 monthly averages; the lab on the collection basis (gross collection, net after the centres and DTH); every expense pipeline into the dashboard so the net profits show · 09:35 the Sanjeevni Expenses page is live (a few heads still being added) · 09:40 petty-book small costs out; merchant charges out; NK reagent bills are scanned in; salaries from the register; NK electricity as the clinic's; the procedure room, stationery (from the Scan App statements when the payment is reported) and the X-ray costing page are the sources · 11:06 Alisha is lab staff; a month's expense counts against that month's income only; **one source for all expense data, every page reads it** · 11:14 **the revenue dashboard is FINAL; the expense part finalised below.**

## 1 · What is FINAL — the Group revenue page (six boards)
`/finance/group` (new, the parent, his login only), the corporate look of the mock-up, tabs **Group revenue · My practice · The lab, my patients · Net profit · The year · Settings**, month arrows, Print; one phone layout.
- **Group revenue:** clinic (Docterz) + Sanjeevni's *profit from sales* + the lab's net revenue; the three head by head with cash / UPI; against the month before; kept apart (physio, clinic balances owed, lab dues, DTH receivable). The headline total takes Sanjeevni's profit, the sales figure stands on the line below ("Sales of the three").
- **My practice:** clinic + Sanjeevni's profit + the lab's net on **his referred patients only**; per clinic day, per patient, patients sent to the lab; the year month by month with the monthly average.
- **The lab, my patients:** his patients' net beside the whole lab, month by month with his share; December by source (him first, then the named doctors, others, self); **the collection basis** — gross collection (cash + UPI) → − centre charges → + DTH our share → + sugar = net collection, beside the billed basis; DTH's gross and its own deduction marked *to be fed from the DTH statement* (not on any page today).
- **The year:** FY from April, month by month, **Monthly average** row under Year so far (on the practice and lab year tables too).
- **Net profit:** §2.
- Every figure read from its owner's page, never re-summed (A-D166): clinic `clinic_revenue.month()` · Sanjeevni `/finance/sanjeevni/revenue/api/month` (`month_data`) · NK `lab_month.month()` and its sources table · physio and NK heads as the console month view reads them · balances `slip_balance.owed()`. The tab says *to 30 Dec · to 28 Dec* per source. F-2527 (the console month view adds Bhati's physio into the grand total) is fixed in the same kit.

## 2 · The expense part — ONE table, one reader, every page reads it (D-series at the close)

**The table** `expense_month(ym, unit, head, amount_p, basis, source, read_at, note)` in finance.db — unit ∈ clinic · sanjeevni · lab · dth; basis ∈ feed (read by itself) · std (his standard figure) · bill · spread. One row per (ym, unit, head); rewritten whole for the month on every read; a month whose source is *locked* or *frozen* is marked and never changes again.

**The reader** `/root/finance/expense_feed.py` (the parent): runs in the nightly after the revenue reads, and on his *Re-read* button on the Net profit tab. It never adds figures up; it asks each owner for its month and writes the rows. In the finance process it calls the owner's own function; across a process it calls the owner's read-only door.

| unit · head | single source (owner) | how the feed reads it | today |
|---|---|---|---|
| all · **salaries** by unit | the staff register, the **locked** month only; base salary; the staff → unit map kept in the register (Alisha, Sukhveer, Ranjeet, Surendra, Sandip, Vikki = lab; Darpan, Amir = Sanjeevni; Shavez, Shivani, Awdhesh = clinic) | the register is its own service (`staff-register.service`) → **one read-only door** `/register/salary/api/month?ym=` (locked months only; unit totals and the per-person base) | **to make — the parent** |
| clinic · X-ray, all costs | the X-ray page's Income & costs (`xray_place.month_costs`), which already takes the Scan App's `/scanapp/xray/api/fy` for films, machine, batteries; envelopes and the replacement fund from his settings | in-process call; staff, electricity and cleaning are **not** taken from it (they are the clinic's own lines) so nothing is counted twice | exists; F: the page's in-browser read of the Scan App failed today ("bills could not be read just now") — the feed reads server-side |
| clinic · electricity and generator · cleaning | his figures in `xray_cost_setting` (power_month 3,000, clean_month 500) until the two electricity bills on the packs shelf are read the way NK reads its bank line | in-process | exists (std) |
| clinic · Rahul, social media | the petty book, monthly payees | in-process (`petty_book`, kind=pay, party with head monthly) | exists |
| clinic · procedure room bought | the Scan App's procedure room (dealer challans, "Bought ₹" by month) | **door** `/scanapp/procroom/api/fy` on the `/xray/api/fy` pattern (owner gate, no write) | **to make — the Scan App** |
| clinic · lab · consumables, repair & maintenance, contractors, pathology bills (reagents, outsourced tests, lab consumables) | the scanned-paper lanes | **door** `/scanapp/papers/api/lanes?ym=` — month totals by lane and unit, paid and unpaid apart | **to make — the Scan App** |
| clinic · lab · stationery | the Scan App's statements (Variety and the others), on the month the payment is reported | **door** `/scanapp/stationery/api/month?ym=` — statements paid in the month, by unit | **to make — the Scan App** |
| sanjeevni · every head | the Sanjeevni Expenses page (S1720: salaries by itself, spread payments, typed heads) | in-process `sanjeevni_revenue.expenses(con, m)` per head; the total already on its door | exists; **refine — Sanjeevni:** the salaries head reads the register's locked figure once the register's door exists (today typed: Darpan 20,000 · Amir 2,500; the register's November: 15,000 · 2,500) |
| lab · every head | **NK's expenses sheet** (S1445 `lab_costs.py`, `/finance/lab/tests/expenses`): salaries, electricity = one third of the ICICI bill read from the bank line, internet 2,500, waste 900, other 1,500, machines (AMC spread, breakdowns, the set-aside at 7 %), reagents standard 53,700, the DTH group apart | in-process: a `month(ym)` reader added to `lab_costs.py` returning the sheet's heads for the month | exists; **refine — NK:** salaries from the register (in place of the typed 70,000); reagents from the pathology lane's bills from the month they are complete (in place of the 53,700 standard); electricity stays NK's rule (one third of the bill), not the clinic's 3,000 — his 09:40 word is superseded by the single-source rule, told to him |
| not an expense of any month | construction payments (petty book) · income tax (the Tax page) · equipment bought new · the DTH lab's own lines · merchant charges (his 09:40: out) | the table carries them with basis=apart, never in a net | — |

**The Net profit tab** reads only `expense_month`: per unit the lines with the source name and a status chip (*live feed* · *your figure*), **Expenses in so far**, **net so far**; the headline is the **last complete month** (every line figured, salary locked); the running month says *so far* and names what is still to come. A month's expense counts against that month's income only — no carry of November's salary into December.

**Then the other readers switch to the table (a later kit each, no change to what they show):** the console month view, the accountant packs' income sheet, the X-ray page's own costs block (reads the same rows it wrote — one number everywhere).

**Manual fills left after this, and how each goes away:** Sanjeevni's licences, GST, CA, accountant (typed) → from the scanned bills and the GST section when CMP-08 is drafted · NK's internet, waste, other (standards) → the bank line, as electricity · clinic electricity (3,000) → the two bills on the packs shelf · reagents (53,700) → the pathology lane · envelopes (4 per X-ray) stays a rate.

## 3 · What each project does (PLANNED lines on `board/_numbers`, each chat told at this close)
- **The Scan App:** three read-only doors — procedure room by month, paper lanes by month and unit, stationery statements by month and unit — on the `xray_costs.api_fy` pattern (owner gate, `assets.db` read, no write, no audit). Nothing else changes.
- **Sanjeevni:** the Expenses page's salaries head reads the register's door; nothing else.
- **NK Pathology:** `lab_costs.month(ym)`; salaries from the register; reagents from the lane when complete; the sheet's own rules otherwise unchanged.
- **The parent:** the register's door; `expense_feed.py` + `expense_month`; `/finance/group` with the six boards; the nightly line; F-2527; the Re-read button; the console month view and the packs switched in a later kit.

## 4 · Build order (Opus), three kits
1. **The register's door** + `expense_feed` + the table + the Net profit tab reading it with the sources that exist today (salaries, X-ray, his figures, petty monthly, Sanjeevni, NK's sheet) — the lanes, procedure room and stationery rows marked *waiting for the Scan App's door*.
2. **The Scan App's three doors** (the Scan App chat) → the feed fills the three rows the next night.
3. **The Group revenue page** (the five revenue boards + phone) reading the revenue owners and the table.

*Written S824 (Fable), 30-Dec-2026 11:4x IST. Mock-up final: `341a3f64-ab92-495c-81b4-3764e70ee57e` v1798609601-d30b. Nothing built; the build is an Opus session's.*
