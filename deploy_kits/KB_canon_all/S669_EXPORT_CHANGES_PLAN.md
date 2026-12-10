# S669 — MARG'S EXPORTS ON THE PURCHASE CHECK: what changed, when, and a guard against a faulty export — PLAN v1 (no build)

*Sanjeevni chat, session 669, 09-Dec-2026 21:0x IST. The owner, 20:47: "the system should highlight these changes when they occur in the later exports of that month so that everything is clear on that very page where these differences come up. And I cannot see where the latest export is mentioned, when the latest export was done, when the other exports were done, and where I can see those exports of the purchase reports in the purchase check page. Think about the situation, analyse it, and plan a proper solution. Do not build or code anything right now."*

---

## 1 · What happened tonight (facts, read from the files and the server)

| time (IST) | what |
|---|---|
| 05-Dec 15:18 | Marg's November bill-wise export: **78 bills, ₹3,48,797** — reception matched all 78 with the paper. |
| 09-Dec ~20:05 | Marg: L.K. Drug House purchase return 11 re-dated 01-12 → 25-11 (the owner). |
| 09-Dec 20:08 | Marg's November bill-wise export again: **74 bills + 1 return, ₹3,32,728** — return 11 now on 25-11 (right) **and four 10-Nov bills missing**: Daanshi 243 ₹5,377 · Bass 8037 ₹1,597 · Gunina 94390 ₹6,974 · Gunina 94531 ₹2,005 (total ₹15,953). |
| 20:12 | The server took it as the newest truth: the four bills stopped counting; Daanshi "Marg ₹0", Bass "₹1,597 over"; statement version 5; **the 20:08 file was also stamped as Marg's month-end PROOF of November** ("proved by Marg's month-end report (09-12-2026)"). |
| 20:45 | The owner: the purchases ARE in Marg; Marg's statement is not picking them up — a Marg fault, the vendor (Ram Singh / Marg support) to look. |

**A second witness already on the server:** Marg's own November **item-wise** report (05-Dec 09:26, still live) lists all four bills' item lines — so today the server holds item lines (and the stock built from them) for four bills its bill list no longer has. Marg's two reports disagree; nobody is told.

## 2 · What already exists (grepped in the 09-Dec bundle + S1206, F-2096)

| piece | where | what it does | gap |
|---|---|---|---|
| Every export ever received | `purchase_export` (stamp · received · period · rows · total · replaced-by) | the history is complete | **shown nowhere on the check page**; only the payment sheet's month-end card shows "Received …" for the month-end reports |
| The statement's versions | `bws_version` (purchase_statement.py) — every change of Marg's list makes a version, with the export it came from and every row | v1 01-Dec 08:32 · v2 01-Dec 09:03 · v3 05-Dec 09:25 · v4 05-Dec 15:27 · v5 09-Dec 20:12 | the page says only *"the list changed after reception finished: 2 bills to match again"* — **never what changed** |
| Part-list guard S795 | purchase_app.py push | a newer export with **fewer than half** the rows is set aside | a drop of 4 out of 78 passes straight through |
| Changed-after-the-day watch S803 | marg_billwatch.py, `/finance/sanjeevni/marg-watch` (owner only) | gone · late · changed · re-dated bills between two Marg reports | reads only the **item-wise** reports; a separate page; tonight's export was bill-wise only, so it saw nothing |
| Missed-export watch S240 | export_watch.py → Amir's card | a missing daily export goes red | says nothing about an export that arrived **short** |
| Month-end proof S1009 | purchase_statement.py | the first export after month-end **proves** the list | a short export proves the month just the same |
| Raw files | manojz `D:\Downloads\margsync\MargArchive\<TYPE>\<month>\` + Drive `MargArchive` | every XLS Marg ever made | not openable from the check page |

## 3 · The gaps, in his words

1. **A later export can silently change the month** — remove, add, re-date, re-price bills — and the page shows only the result (a dealer "differs"), never the cause ("Marg's 20:08 export dropped this bill").
2. **No export is visible** on the check page: not the latest, not the earlier ones, not their times, not their contents.
3. **A faulty export is believed whole** — it drops paper-matched bills, it proves the month, and it moves the NEFT figures — while Marg's own item-wise report says otherwise.

## 4 · The solution (four parts, one reader)

### A · "Marg's exports of this month" — one strip at the top of the check page
Under *Where November stands*, one line, always visible:

> **Marg's latest export:** bill-wise · taken 09-Dec 20:08 · reached 20:12 · 74 bills + 1 return · ₹3,32,728 · **4 bills fewer than the export before — see what changed ▾** · all 29 exports of November ▾

- **all exports ▾** (29 for November tonight: 28 before 20:08 + the 20:08 file) opens a table, newest first: *taken* (Marg's own time) · *reached the server* · kind (bill-wise / supplier-wise / item-wise / bill-item-wise) · period · bills · total · **change against the one before** (e.g. "−4 bills ₹15,953 · 1 re-dated") · state in words (*in use* · *replaced by 20:08* · *part list, set aside* · *short — held*) · **View**.
- **View** opens that export in Marg's own bill-wise layout (date-wise, bill no · dealer · amount), in the page, from what the server stored — no Drive, no download. Item-wise exports open as their bills with lines.
- For exports before the build, the contents come once from the XLS files already in manojz's `MargArchive` (a one-time back-fill by the nightly, read-only on his PC); from the build on, every push stores its rows.

### B · "What changed" — on the row where the difference shows, and once at the top
- The top strip's **see what changed ▾** lists every change between the two latest exports of the month, in four kinds: **missing now** (in the export before, not in the latest) · **new** · **re-dated** (old → new date; across months too: *"L.K. return 11 moved from December to November"*, shown in both months) · **amount changed** (old → new).
- **Each dealer row in row 7 and each bill in step 1 that a change touches carries it in the same line**, e.g.
  > Daanshi Pharma · bill 243 · 10-11 · ₹5,377 — **in Marg's export of 05-Dec 15:18, missing from 09-Dec 20:08's · held**
- The step-1 line *"the list changed after reception finished: 2 bills to match again"* names the two bills and the change.
- One reader computes the changes (from the statement versions + the stored rows); the check page, the statement, the Marg-watch page and Amir's card all read it — nothing is worked out twice.

### C · The guard — a short export is not believed whole
- **A bill missing from a later export is HELD, not dropped**, when it was in the export before and any of these is true: reception matched it with the paper · it has a scanned bill · Marg's own item-wise report still lists it · it is on the dealer's summary. A held bill keeps counting at its last figure everywhere (row 7, the statement, the stock, the payment sheet) and says **"held — Marg's export of 20:08 missed it"**.
- **It is released by itself** when a later export shows it again (*"Marg fault — came back in the 10-Dec export"*).
- **It is removed only by a person**, never by an export alone: Amir's card asks once — *"Marg ki bill-wise report mein yeh bill nahi aaya: Daanshi 243, 10-11, ₹5,377. Marg mein bill hai?"* **Haan, hai** (→ Marg fault, stays held, goes on the Marg-fault list below) · **Nahi, hata diya** (→ his reason; then it leaves, and row 7 shows it as *removed by Amir*). Where Amir says *removed* but the bill is paper-matched or on the dealer's summary, it comes to the owner as one line with two taps (*Removed — right* · *Keep it*).
- **A short export does not prove the month.** The proof stays with the last export that dropped nothing held; the lock says *"Marg's statement short by 4 bills — Marg fault open"* until the held bills are settled.
- **Marg-fault list** (on the check page, under the strip, only when something is open): which export, which bills, since when, *told Marg support on* (one tap: *Told Ram Singh* with the date) — the vendor's job tracked to its end.
- **Marg's two reports disagreeing** (bill-wise missing a bill the item-wise has, or the reverse) is itself a change of kind *"reports disagree"*, shown the same way.
- The S795 part-list guard stays as it is (a half-empty export is still set aside whole).

### D · The L.K. kind — a return Marg dated in the wrong month (from earlier tonight)
- A dealer summary's credit that equals one of our slip returns whose Marg purchase return is dated in another month → row 7 reads *"credit ₹116 = our return R-0001, filed in December — Amir moves it to November"*; Amir's card gets the line with the date to set; it settles itself when the export shows the new date (as tonight).
- The credit line printed on the dealer's summary counts as the credit note's paper: the slip closes (*"closed · credit note CN08660"*). Tonight R-0001 is still listed as "waiting for L.K.'s credit".

## 5 · Who sees what

| person | sees |
|---|---|
| **The owner** (check page, PC-first) | the strip; the changes on the rows; the Marg-fault list; a line only when Amir's *removed* conflicts with the paper or the dealer |
| **Amir** (his card) | *"yeh bill report mein nahi aaya — Marg mein hai?"* · the return date to set · Hinglish, action lines only |
| **Reception** | the bills to match again, by name (step 1), as now |
| **Shavez / Shivani** | unchanged — they export; a short export is the server's problem, not theirs |

No phone notice is added; no message goes to a dealer.

## 6 · Build shape (when he says build)

- **Kit 1 — the store and the reader:** every push stores its rows; the back-fill from `MargArchive`; the change reader (kinds: missing · new · re-dated · amount · reports disagree). Read-only for every page. Files: `purchase_app.py` (push: one appended block that stores the rows), a new `export_changes.py` (the reader), the nightly's back-fill job (the parent's `_kbtools` — a PLANNED line first).
- **Kit 2 — the guard:** the hold (one table of held bills; the one *live bill* rule widened in one place so every reader sees a held bill as live), Amir's question, the owner's two taps, the proof rule, the Marg-fault list. Files: `purchase_app.py`, `purchase_statement.py`, `amir_day.py`, `scan_register.py` (row 7 words).
- **Kit 3 — the screens:** the strip, the table, View, the change lines on row 7 and step 1. File: `scan_register.py` (the check page).
- **Kit 4 — the L.K. kind** (part D). Files: `scan_register.py` (row 7 + S740), `purchase_return.py` (the slip's close), `amir_day.py`.
- Each kit: offline, a walk on tonight's real shape (05-Dec 15:18 → 09-Dec 20:08 must show −4 held + 1 re-dated), a control that goes red, side by side with the live page, his publish + one detached server line.
- **Plan v2 (S607):** no new feature before its step 5. This is a guard on the purchase truth that the NEFT rests on, not an order feature — **his word decides whether it goes before or after the remaining plan v2 kits.**
- **Mock-up first:** the strip, the exports table, one View, the Daanshi row with its change line, Amir's question — for his look before Kit 3.

## 7 · Tonight, before any build

- November's NEFT stays on hold (row 8 is open — 5 items). Daanshi and Bass show "differs — yours": **no tap is needed from him**; the answer is the Marg fix.
- When Marg support fixes the statement and November is exported again, the four bills come back by themselves (the import keeps a bill by dealer + number).
- Gunina (awaited) is ₹8,979 short in Marg's latest list — the same fault; when its summary comes it would differ until the fix.

## 8 · For him to decide (only what he can see)

1. A held bill's money: **counts for the NEFT** (it is paper-matched and Marg holds it — the recommendation) or the dealer's NEFT waits until Marg's export shows it again.
2. The strip at the **top** of the check page (recommended) or inside step 1.
3. Before or after the rest of plan v2.

*S669 · plan only · no kit taken · nothing written to the server.*

---

## 9 · HIS REFINEMENTS, 10-Dec-2026 05:07 – 05:55 IST — THESE GOVERN WHERE §4 – §8 DIFFER (D1351)

1. **Late November bills keyed in December are normal, not a fault.** A bill with a November paper or date stays in November's list whenever Amir keys it ("late entry · keyed 02-Dec"); a November bill or return that Marg dates in December (the L.K. return 11 case) is caught by the paper's or the dealer's credit-note date and goes to Amir's card with the date to set. Marg's month-end report is asked for when every November-dated scan has its Marg entry, not by the calendar.
2. **The system's own list is the authority.** It is built all month from the scans, Amir's Marg entries, the export after each visit and the system's cross-check of every entry and item; returns are in the system; a whole bill returned has never happened, and the stock and item ledger would show it. So a Marg month-end report is CHECKED against the system's list, line by line, and its errors are flagged from the system's own evidence — no person is asked about a bill the evidence settles (Amir's "is it in Marg?" question of §4C is dropped); the NEFT runs on the system's verified figures; a report with errors does not prove the month.
3. **The check page shows the FULL-MONTH reports only** (it is used after month end for the payment): reports that agree in sequence sit collapsed; only a report with an issue is highlighted; tapping the issue expands it with every relevant report openable there, and three buttons — **Raise to Ram Singh** · **Raise to Amir** · **Proceed with NEFT on the system's figures** (his override where the Marg report is wrong).
4. **Proportion (his 05:22: "getting very complicated for a one-off erroneous Marg report that has happened for the first time").** §4A's every-export table, §4C's automatic hold machinery and the back-fill are DROPPED. What stays: the full-month reports panel of point 3; the change named on the dealer's row; part D (the L.K. kind).
5. **When (his "ok" 05:55):** the small kit is built AFTER plan v2's step 5, inside the check page's clean rewrite. Exception: if Marg is not fixed by the time November's NEFT is due, the "Proceed with NEFT" override alone, for November, as a tiny stand-alone kit.
6. **Tonight's fault:** Marg's bill-wise statement of 09-Dec 20:08 omits four 10-Nov bills Marg holds (F-2098); Ram Singh / Marg support to fix; November exported again; the four bills come back by themselves. "Accept the dealer's figure" is NOT to be tapped on Daanshi or Bass (it would ask Amir to enter bills already in Marg).

*§9 added at the S669 close, 10-Dec-2026 06:1x IST.*
