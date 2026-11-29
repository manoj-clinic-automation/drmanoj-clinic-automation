# S557 — STAFF ADVANCE VIEW — the design for the build (the parent, 29-Nov-2026)

**His words:** 14:43 "Staff asks for advance — I need to know the running advances and their updated attendance and late, overtime etc. to see how much allowance is left in the month, quickly." 15:51 "Absents amount, Late minutes and overtime fines and allowances should be there to truly assess amount payable. 50 percent limit to be removed from here." 15:55 "Okay, build" — on mock-up v2:

```
https://claude.ai/artifact/1pFpUw8S54tQYgyhBVXv1F
```

## What he sees (mock-up v2, final)

1. **Everyone this month** — one card per staff: **Left to give now** (large; red at Rs 0), the money lines in short (absent − Rs, late min − Rs, overtime + Rs, fines, allowances), *Earned so far*, *cut in Nov*, running advances. Tap → screen 2.
2. **One person** — LEFT TO GIVE NOW = Earned so far − advances against this month − instalments due at this month's close (each line shown). **If I give now** (box + 1,000/2,000/3,000/5,000): left after; warns only when more than earned so far. **Give Rs X now** → the ledger's New entry with staff + amount filled (S995's chooser does the rest). **Earned so far — line by line** (base for d of n days · absent · late minutes + marks · early leaving · fines · overtime "waits for your OK" · allowances = Earned so far), the whole-month estimate, running advances, Full statement.
3. **No 50 % limit on this view** (D at the close). The ledger's own ceiling at entry (D331: above it the SPECIAL tick + narration) is unchanged unless he says so.

## Where each figure comes from — one formula, never a second

| figure | source (read only) |
|---|---|
| every money line of the person's month: absent, late (minutes + marks), early leaving, fines (dress, i-card), extra duty / cover, outstation, **overtime** (`ot_min`, `ot_rs`, `ot_paid`), this month's advances and instalments (`adv_ded`), the net | **`/root/staff_register/salary_policy.py` `compute(ym)`** — the salary sheets' own engine, "pure computation — writes nothing", already running-month aware (S199-C: cut-off = yesterday, so a morning view never reads today as absent). **OVERTIME IS PAID**: v1.11 (S238, his word 11-Sep-2026) setting `ot_pay = 1`, OT = 2 x own minute-rate, real out-punch only, in the net (his correction 15:57 29-Nov — the first draft of this paper read the older `salary_engine.py`, D288, which had removed OT; `salary_policy.py` is the live engine). The view shows exactly what `compute()` puts in the net, nothing it leaves out. |
| base for the days so far | `compute()` carries the whole month's base; the view shows base × (days counted ÷ days in month) once, the days counted = `compute()`'s own cut-off — the build proves it (control below) |
| cuts due this month | the ledger's close dry run: `staff_ledger.month_plan()` rows for the person (ADVANCE_INSTALMENT + LOAN_INTEREST; holds shown) — checked equal to `compute()`'s `adv_ded` on the same day, a difference said aloud |
| running advances | `staff_ledger.loans_view()` tranches (S995 words) |
| left to give now | Earned so far − cuts due (never below 0; the shortfall said in red) |

## Where it lives (decision)

The **Staff Register app**, beside the salary pages that already run this money: `https://attendance.dr-manoj.in/register/salary/advances` (owner only, English), new module `/root/staff_register/advance_view.py` (read only, on `salary_policy.compute`), one route + a link on the salary desk; the ledger gains only a query prefill on New entry (`?staff=&amount=&category=ADVANCE_ISSUE`) and an "Advances view" link in its nav. Files: `/root/staff_register/staff_register.py` (route), NEW `advance_view.py`, `/root/staff_ledger.py` (prefill + link; S995's 3a712d08 is its FROM). `att_month_report.py` and `salary_policy.py` NOT touched. All the parent's. The portal tile: his look first.

## Proof the build owes

- **Control on a real closed month:** the view computed for 31-Oct-2026 on the database copy equals, per staff, the locked October salary sheet's net + that month's advance cuts — the same rupee (counts only into the chat). The live file has no view → red.
- `salary_policy.compute()` called, never changed: its output for October identical before/after (no side effect, file hashes of the register and attendance folders unchanged).
- Walk on a made-up register + ledger: each line, the OT rule, the prefill, owner-only (403 for staff), nothing written anywhere (file hashes before/after).
- Sub-agent live read after install: counts and layout only, never a name with a figure (staff pay is personal).
- Cold review + second look before placing.

*S557 · 29-Nov-2026 · the build in a fresh parent chat by Opus (context of S557 long).*
