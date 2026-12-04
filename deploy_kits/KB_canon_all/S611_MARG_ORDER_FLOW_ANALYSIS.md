# S611 · MARG ORDERS ↔ SYSTEM ORDER — how they meet today, and the one flow (Sanjeevni, Fable 5.1, 04-Dec-2026 09:xx IST)

**His ask (09:27 04-Dec):** "Analyse the marg orders integration with system orders, for a smooth hassle free, maximum automated flow for staff, and a feature for darpan to add any order to system order also, he searches an item, it's current stock shows up, he can order from here, supplier is auto picked; for all marg orders, the latest system stock is displayed, so that he gets another window to modify these orders." **Evidence:** the 04-Dec copy (17 Marg sheets since 03-Oct, 328 sheet lines; the sheet-vs-system comparison the server stores with every sheet), `order_sheet.py`, `order_d1053.py`, `order_sheetcheck.py`, `order_today.py`, `darpan_kal.html`, `order_road.py`. Counts only; nothing built. **Placement (plan v2 rule 0.10 of S607: his asks in between go into the step they belong to):** step 4 — rule 12 and K4b-1 of `S611_STEP4_PLAN_v2.md`; the owner's board before K4b shows it.

---

## 1 · How a Marg order reaches the system today (the sheet road, live)
1. Darpan enters the day's purchase orders **in Marg**, dealer by dealer (Marg's own PO screen), and prints **PENDING ORDERS (PURCHASE)**. The medical PC saves the print as text; the agent pushes it; the server takes it **within two minutes** (03-Dec: printed 13:20:13, taken 13:21:46). 17 sheets since 03-Oct; 6 since 20-Nov.
2. Each line (entry number + item as printed) becomes a card under its dealer — **on Darpan's tab (the D1053 "one list") and on reception's To-order page.** The dealer is the one Darpan typed in Marg. A line shows dealer, quantity, packing. **No stock figure on the line.**
3. S1033's check on a first sheet adds three things: a *"Stock 3:0 (~60 din ka), check karo"* line **only on a line the record says is well covered**; *"<Weekday> ko"* for a dealer not due; and **the system's extras** (lines the system wants that the sheet lacks) with a tick to add.
4. Darpan's final (or his) → reception's **"WhatsApp sab ko bhejo"**; call dealers are called. The old-line questions (18, never answered) sit on the same tab.
5. The system list runs beside it (held since 03-Dec, D1240): its own list per dealer with − / + / ✕ / **"+ दवा जोड़ो"** (3-letter search; dealer picked from the item's usual dealer, "सप्लायर चुनिए" chips when none) — **stock is not shown in the hits**, and the door exists only on the system section.

## 2 · What the comparison store says (the server compares every sheet with the system list of that day)
| sheet | agree | only on Darpan's sheet | only on the system list |
|---|---|---|---|
| 20-Nov | 15 | 12 | 32 |
| 23-Nov | 7 | 4 | 32 |
| 30-Nov | 12 | 10 | 30 |
| 02-Dec (braces) | 0 | 3 | 33 |
| 03-Dec | 2 | 3 | 29 |

- **The system proposes ~30 lines a sheet that Darpan does not order.** The system lists every item due by the dealer's rhythm and cover cap; Darpan orders what he sees low. Where both order the same medicine the system's quantity is often larger (TYRO BR 80 vs 30 · JAKMAC 5 60 vs 10 · PATOPAN DSR 60 vs 40). This is the K-C study (D1211: the switch decision after 14-Dec) — not solved here, but it decides how much of the list Darpan will trust at K4d.
- **Darpan orders ~3–12 lines a sheet the system never proposed:** new or rarely sold items (XQ10, RUNVACE TP, ZYCHOLCHIN, IGURATI 25), brace sizes (Yuvika), an item the system had under another dealer (GEN D3 NANO, .CASH). The system cannot see a need it has no sales pace for — **these are exactly the lines his "search → stock → add" door must carry**, so they enter the one order instead of a parallel sheet.
- Two lists, two roads (`order_road`), a comparison screen, the sheet check and 18 questions: **the staff hassle is the parallel list, not any one screen.**

## 3 · The one flow (the target, after K4d; his two asks are its Darpan half)
1. **09:30 — one list, every line with its stock.** The system's list of the day, dealer by dealer; **every line reads the record's figure, the days it lasts, what is on the way, and when it was last bought** ("Stock 3:4 · ~9 din · 20 aa rahe (02-12) · pichhli baar 30 strip 24-11"). The dealer's pending section (rule 3) under it.
2. **Darpan's window — modify anything.** − / + / ✕ on any line; **"+ दवा जोड़ो": he types 3 letters, the hits show the item with its current stock and days of cover; one tap adds it, the dealer picked by itself** (the dealer that last supplied this medicine; else the item's dealer in `med_names`; else the chips, as now). No separate sheet to compare, no questions on old lines.
3. **Marg, if he still prints a sheet, is an input, not a second list:** a sheet line becomes **his add on the same list** (same medicine already proposed → his quantity wins; not proposed → added under the dealer he typed). Nothing to reconcile; the comparison screen and the sheet check go. Marg POs become optional for him (Amir's bill entry in Marg does not need them).
4. **One tap OK** (Darpan or he; the 13:00 reminder as now) → reception's **one tap WhatsApp-all** → arrivals by scan (rule 5/7) → the pending section on the next order → flags to the owner only.

## 4 · What is built where (plan v2)
- **Rule 12 (new):** the stock on every order line and the add-by-search door with stock and auto dealer — on **both roads from K4b-1** (the sheet's cards get the figure and the door now; the system list has the door already and gains the figure). The figure is the stock of record through one function; the dealer pick is one function (`last dealer of the item` → `med_names` → chips).
- **K4b-1 widens:** Darpan's tab = one list with stock on every line + the add door; the Marg sheet merges into it as his adds (the one-list rule, the comparison copy and the S1033 check retired in K4c).
- **The owner's board before K4b** shows exactly this: Darpan's tab with the stock column and the add sheet; reception's card; his page; the vendor message with the pending section.
- **Not changed:** the hold on the system order (D1240) and the K-C switch decision (after 14-Dec). The dealer-by-dealer quantity trust (§2) is K-C's question; the one list makes Darpan's corrections the learning record for it.

*S611_MARG_ORDER_FLOW_ANALYSIS · Sanjeevni · Fable 5.1 · 04-Dec-2026 · counts from the 04-Dec copy · nothing built.*
