# S549 — X-RAY INCOME & COSTS — design for the build (the parent; his "mockups ok" 07:43 IST 29-Nov-2026, D1124)

**His words.** 07:34: "where to see xray income and expenses together, monthly, cumulative, expandable, collapsed". 07:36 "yes please" (the screen); 07:43 "mockups ok".
**Screen (approved):** `https://claude.ai/artifact/L3cSz1BeUtyfjnXSprnTaW#artboard-Income` (board "NEW: Income & costs (replaces the Costs tab)").

## What is built

The X-rays page's **Costs** tab becomes **Income & costs** (the tab key stays `costs`, so every link to `?tab=costs` keeps working):

1. **This year so far** (April → the running month; a year picker for earlier years): X-rays · Income · Costs · Net (income − costs).
2. **Month by month**, every month a closed `<details>` row: Month · X-rays · Income · Costs · Net · **Running net** (from April). Tap opens:
   - **Income:** X-ray fees on the slips · billed in Docterz only (no slip) · minus refunds and discounts on X-rays · link "Open this month's X-ray list" (`?tab=list&m=YYYY-MM`).
   - **Costs:** film 8×10 (boxes, ₹) · film 11×14 (boxes, ₹) · service / AMC · batteries · a film bill waiting in the sorting desk named (not in the costs yet).
3. **Below it, as now:** the Scan App's own X-ray costs page (`/scanapp/xray`), in a closed `<details>`.

## Where each figure comes from (one source each — A-D166)

| figure | source |
|---|---|
| X-rays, fees on slips, Docterz-only | `clinic_lists.rows_for(con, 'xray', first, last)` + `summary()` per month — the X-ray list's own figures (amount; `dz` rows for Docterz-only) |
| refunds and discounts | the slip's own refund / radd / discount records as `clinic_lists` and `day_check` read them (S962's refund_t, the S442 discount); when the six screens (D1109) land, their lines too |
| costs per month | **the Scan App's own** `xray_costs.month_view(db, ym)` — `films_total` · `papers_total` (marked service / AMC papers) · `machines_total` · `batteries_total` · `total` — and `film_ledger(db, cache, fr, to)` for boxes and ₹ per size. **Never re-summed in finance (F-1771).** |
| waiting film bills | as Today: assets.db mode=ro, film-group bills status 'draft' |

## The Scan App side — a read-only feed (the Scan App's file; PLANNED line + the Scan App chat told, D646)

The finance process cannot run `xray_costs` (it needs the Scan App's own modules: the sorting desk, batteries, asset_register). So the Scan App gains ONE read-only route, its owner gate as `/xray`:

`GET /scanapp/xray/api/fy?ym=YYYY-MM` → `{ok, from, to, rows:[{ym, films, papers, machines, batteries, total}], total, films_by_size:{ym:{size:{boxes, rs}}}}` — built from `fy_rows()` and `film_ledger()`, no write, no audit. Added in `xray_costs.py` beside the `/xray` rule (`add_url_rule`, owner gate). The X-rays page's tab fetches it in the browser (same origin, his session) and fills the cost columns; income is drawn by the server. When the feed does not answer, the cost columns say "the Scan App's costs could not be read just now" and the Scan App's page below still opens.

## Build notes (Opus, a fresh parent chat)

- Files: `/root/finance/xray_place.py` 07dc6007 (the Costs tab → Income & costs; the year picker) — the parent's own; `/root/assetapp/xray_costs.py` (the feed) — the Scan App's: a PLANNED line on `board/_numbers` first, FROM bytes from the newest bundle, the Scan App chat told at the close.
- Walk on a copy (the device VM): income per month equals the X-ray list's own month totals; the feed's rows equal `fy_rows()` on a made-up assets.db; the running net adds up; every other tab byte-equal (S985's walk); control red. Cold review + second look. Live read by a sub-agent, counts only.
- Not in this kit: the six screens (D1109); F-1775's words and landings may ride with it.
