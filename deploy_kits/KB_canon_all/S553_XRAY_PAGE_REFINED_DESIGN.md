# S553 — THE X-RAYS PAGE REFINED + THE X-RAY COSTING — the design for the build (the parent, Opus 5.5, 29-Nov-2026)

**His word:** layout ok (09:58), "make a slick attractive page, use icons", the Portal button eye-catching (09:58); the costing worked with him 09:58 – 11:57; "the breakeven point and actual expenses are the real eye openers" (11:57); "final mockups only … include the design upgrades in the portal button and the other buttons" (12:00). **D1133** (his rulings), **D1134** (the build decisions below). **FINAL mock-ups** (sample layout; November figures from the working):
`https://claude.ai/artifact/L3cSz1BeUtyfjnXSprnTaW#artboard-RefinedToday` · `https://claude.ai/artifact/L3cSz1BeUtyfjnXSprnTaW#artboard-RefinedIncome`

## 1 · Scope of the kit (one kit, by Opus)
- `/root/finance/xray_place.py` (374139dd, S988) — the header, the wrapper, Today, Income & costs, and a NEW owner-only settings form + its POST route on the same blueprint. The film log, the X-ray list and the prices sheet stay their own code under the new header (A-D166: their bodies byte-equal; only the header and the wrapper width change).
- finance.db: NEW table `xray_cost_setting` (key, value_text, set_by, set_at) + NEW `xray_cost_audit` (every change: key, old, new, who, when). Owner (manoj) only; staff never see the page (403 as now).
- Nothing in the Scan App changes: its bills (films, papers, AMC, batteries) keep coming by its read-only feed `/scanapp/xray/api/fy` — never summed a second time here.

## 2 · The look (every tab)
- Body wrapper max-width 1440 px (was 1100; framed tabs too, by a higher-specificity rule in `_HEAD_CSS`), side padding 16 px, page ground `#eef2f6`.
- Header one white card: **Portal** = a solid accent pill (`#14456e`, white bold text, left chevron icon, 38 px high, 19 px radius, small shadow) · an X-ray icon tile + "X-rays" 20 px bold + the sub-line (12 px) · the tabs as a segmented control (pills 34 px high, an inline stroke icon each: sun Today · film Film & stock · list X-ray list · rupee Income & costs · tag Prices & films per X-ray; the current one filled accent).
- Cards: white, 1 px `#d5dde4` border, 12 px radius, soft shadow, 12–14 px padding; a 30 px icon tile beside each card heading.
- **Every action is a rounded button** (pill, 30 px, 1 px accent or amber border, bold 13 px, right chevron): Open the sorting desk · Set films per X-ray · See them in the X-ray list · Income & costs · Open <month>'s X-ray list · Show it (the Scan App page, a down chevron) · Add an item · Save · Send the order on WhatsApp (solid green with a send icon). Touch targets ≥ 30 px on his laptop; the staff pages are not touched.
- Icons are inline stroke SVG (no emoji, no network).

## 3 · Today
Row 1: the two film cards (status chip — green "No order needed" / red "Order now"; the big films-left number; a thin level bar; days left · spare boxes; the WhatsApp pill when due) + the month card (span 2: icon, "NOVEMBER · SUN 01-NOV TO SAT 28-NOV", a 4-figure strip X-rays · films on the slips · used by the machine · gap, one muted line for the first-count note and who counted). Row 2: **Needs you** (amber, count badge, each line with its pill) + **<Month> so far** (X-rays · X-ray fees · films used · days with a gap · net after all costs with an Income & costs pill) and under it two highlight tiles: **Real cost of one X-ray** (Rs, "of an average fee Rs …") and **Break-even** ("N X-rays a month · this month M, K above/below").

## 4 · Income & costs
- Year strip: X-rays · Income · Costs (all) · Net · **Cost per X-ray**.
- Month table columns: Month · X-rays · Income · Costs · Net · **Per X-ray** · Running net; every month closed, the running month open.
- An open month: **Income** (as S988: slips, Docterz only, radd lines, discounts note) | **Costs — all in one place**, two groups with a tag on each line (**bill** = from the Scan App, **yours** = set by him):
  - **Variable** (rise with every X-ray): X-ray films (bill) · Envelopes = X-rays × the envelope rate (yours) · Papers marked for X-ray (bill); the group total and Rs per X-ray.
  - **Fixed** (the same every month): Replacement fund (yours) · Staff share (yours) · AMC (bill) · Electricity and generator (yours) · Batteries (bill) · Cleaning and maintenance (yours) · Other, his estimate (yours) · the capital-charge line (below).
  - "All costs Rs … · Rs … per X-ray", then the green **Break-even** strip: "Break-even: N X-rays a month. Average fee Rs A − variable Rs V = Rs C per X-ray towards the fixed Rs F. <Month>: M X-rays, K above break-even."
- **My X-ray costs** (owner settings, open by default until first saved, then closed): Every month — Staff, whole clinic (35,000) · Electricity and generator (3,000) · Cleaning and maintenance (500) · Envelope per X-ray (4) · Other estimate (0). Bought once — Fuji FDR system 12,00,000 · bought Jul 2023 · recovered in 3 years; Room AC 30,000 · Jul 2023 · 3 years; Replacement fund — next machine 12,00,000 · due Jul 2033; Interest a year 7 %. "+ Add an item", "Save" (POST, audited; refused for any login but manoj).
- The Scan App's own X-ray costs page below, closed, with the "Show it" pill.

## 5 · The costing rules (D1133 — his, worked in chat)
1. **Staff share** of a month = staff total × (X-ray revenue ÷ clinic revenue of that month) from `clinic_day_revenue` (cons + xray + proc of the Docterz day reports). No report for the month → the last three months' share, said on the line. (Sep 27 %, Oct 30 %, Nov 29 %.)
2. **Capital recovered with interest** (his word 11:53): an item's monthly charge = price × r ÷ (1 − (1 + r)^−n) ÷ 12 with r = interest a year, n = recovery years, for the months from the purchase month for n × 12 months; Rs 0 after. Fuji 12,00,000 · 7 % · 3 y → **Rs 38,105** a month Jul 2023 – Jun 2026 (about 13.72 lakh in all); AC 30,000 → Rs 953. One line "Machine and room AC · paid back with interest, Jul 2023 – Jun 2026 · Rs 0" from July 2026.
3. **Replacement fund** (his word 11:57): from the month he set it (November 2026) to the due month, a level monthly set-aside earning r: P × i ÷ ((1 + i)^n − 1), i = (1 + r)^(1/12) − 1, n = the months from the set month to the due month (80 for Nov 2026 → Jul 2033) → **Rs 11,905** a month. Before the set month, nothing.
4. **Variable** per X-ray = (films + papers + envelopes) ÷ the month's X-rays. **Average fee** = the month's income ÷ X-rays. **Break-even** = fixed ÷ (average fee − variable per X-ray), rounded UP to whole X-rays; shown as "not reached" when the fee does not exceed the variable cost. **Real cost per X-ray** = all costs ÷ X-rays.
5. **November's figures** (the check for the walk, 165 X-rays, income Rs 89,400): variable 12,518 (Rs 76 each) · fixed 33,052 · all 45,570 (Rs 276 each) · net 43,830 · break-even 71. A month whose costs feed cannot be read shows dashes and says so (S988's rule); his settings missing → the line says "not set" and the totals say "without your running costs".

## 6 · The walk the kit must carry
S988's `check_s988` / `js_s988` and S985's walk stay green (figures and bodies, not sizes); the other tabs' bodies byte-equal below the header; the costing rules on made-up fixtures (November's numbers above as the control, and a month with no report, a month before the set month, a month inside the recovery); the settings POST refused for a staff login and audited for manoj; control red on the FROM file; a cold review + a second look by sub-agents before placing; his publish + one server line (clinic-finance only, any hour — owner page).

## 7 · Not in this kit
The Portal button style across his other pages (a later small kit per page group, his look first) · the six refund / discount screens (D1109, next after this) · F-1785, F-1774, F-1775.
