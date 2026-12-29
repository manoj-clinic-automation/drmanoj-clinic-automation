# S813 — TEST VOLUMES AND COSTS PAGE — build plan v1 (NK Pathology, 29-Dec-2026, Fable 5.1)

**His FINAL 16:23 IST on mock-up v1:** https://claude.ai/artifact/MsYuzqKSjpS1xwF5UViZ1J (D1741). The build is OPUS's, a fresh NK chat. Nothing is built by this session.

**His words (29-Dec 11:58 / 12:07):** "collect data on the various parameters which are tested and their volume monthly so that later on we can use that data"; "the monthly, annual, various views should be there, at cost also, as you have the reagent cost per test with you for both semi-automated and the proposed ERBA EM200."

## 1 · What the page is

`/finance/lab/volumes` — for him and Dr Bhawna only (`P.may`, as the Costs page). English. One page, five views (a `#view` hash each: `#month` `#year` `#one` `#source` `#em200`), a month picker (Apr-2026 … the current month, plus "FY so far"), the Now / EM200 toggle, an Excel download.

| view | what it shows (as the FINAL mock-up) |
|---|---|
| This month | strip (parameters reported · ~bills · biochemistry parameters · reagents now · reagents EM200 · tests with no cost) · one row per test grouped by family (groups open/close; Biochemistry open), sorted by volume: parameters done, share, price, reagent now, reagent EM200, reagents this period in the toggled mode, difference |
| The year | one row per test, a cell per month Apr → now (darker = busier), the total, the monthly average, reagents in the toggled mode |
| One test | a test picker; its months as bars; total, a month, reagents Apr–now on both set-ups; the ERBA sheet's assumed volume where it has one; where it comes from (walk-in / DTH / centres / sugar slips) |
| By source | the four sources as columns, one row per test |
| EM200 check | the ERBA CPRT sheet's 19 parameters: assumed per month vs the lab's real average, real ÷ assumed, EM200 reagent each, EM200 reagents a month at real volume, the same tests now |

Rules shown on the page: price × volume is not revenue (packages bill as one); fixed costs stay on Monthly expenses; a closed month is frozen on the 1st, the current month is read again with every Labmate copy.

## 2 · Where the numbers come from (all on the server, read-only)

- **Volume = result lines.** `lm_results` (source, refno, rid, code, …) joined to `bills` (bill_date, cancelled=0): one line per parameter reported. A CBC counts its 20, a KFT its 5 — the number a reagent is used for. Bills carrying the test (`bill_tests`, COUNT DISTINCT refno) shown beside it.
- **The test a code belongs to:** `lab_master.master(c)["by"]` and each test's `keys` (`lm:<code>` → test id), exactly as `lab_costs.reagents()` maps them. Result codes not in the master go to a last group "Not in the master" so nothing is silently lost.
- **Costs:** `by[id]["cost"]["now"]` and `["em"]` (the m_cost rows); `TL.COST_ASK` / `COST_ASK_EM200` mark "to confirm". Panels: `TL.PANELS` as `lab_master.cost()` does.
- **Sources:** walk-in = NK's Labmate bills (`source='labpc'`) not matched to a centre or DTH; DTH = the DTH lab's copy (`lab_month.W.DTH_DB` / its tally) ; centres = `lab_month.centre_of()` (the slip families); sugar slips = `W._sugar_n()` counts, shown as glucose only. Reuse those functions; do not re-derive.
- **ERBA sheet:** the 19 parameters and assumed monthly volumes are typed into the module as a constant (`ERBA_CPRT = {...}`, from `ERBA EM200 CPRT Analysis copy.xlsx`, May 2026) — the file is not read at runtime.
- **From 1-Apr-2026**, FY 2026-27 first; earlier months later only on his word.

## 3 · Frozen months

Table `lab_vol_month (ym, test_id, src, n_lines, n_bills, cost_now, cost_em, frozen_at)` in lab.db, written once per closed month by the existing lab tick (lab_door's 5-minute tick) on the 1st at or after 02:00 IST, after that day's Labmate copy. The page reads frozen rows for closed months and computes the current month live. A re-freeze only by a tap on the page ("Read this month again") that writes a note.

## 4 · Files

- NEW `/root/finance/lab_volumes.py` — the page, its `/api/state` (JSON the page draws from), `/api/xlsx` (openpyxl, one sheet per view, costs on both set-ups side by side; the VPS venv has openpyxl), the freeze step.
- `/root/finance/lab_door.py` — ONE MOUNTS line (read whole from the newest bundle first: drift +5 since S810, F-472).
- Link from the Tests and packages page's Costs card and from his NK page (`/finance/lab/me`): one line each, in their own files only if a PLANNED line stands.
- No Labmate write; no patient name or number on the page or in the Excel; lab.db opened `mode=ro` for every read; the freeze through `P.con_rw()` only.

## 5 · The walk (before install)

`walk_s####.py`: the month view's totals equal a direct SQL count on a made-up lab.db; a closed month reads from `lab_vol_month` and does not change when a bill is added to it; the current month changes; panel costs equal `lab_master.cost()`; the Excel opens and its sheets' totals equal the page; a control that goes red. Rehearsed on a box-shaped root; no node on the box.

## 6 · Not in this build

Fixed-cost share per test (stays on Monthly expenses); revenue per test (packages); months before Apr-2026; staff screens (none — his and Dr Bhawna's page only).

*S813 · NK Pathology · 29-Dec-2026 16:2x IST · the plan is canon at the S813 close; project knowledge `claude/S813_TEST_VOLUMES_PLAN.md`.*
