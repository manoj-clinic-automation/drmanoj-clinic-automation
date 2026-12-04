# S610 · STEP 4 OF PLAN v2 — ONE ORDER BOOK: the FINAL plan for Fable's review (Sanjeevni, Opus 5.5, 04-Dec-2026 08:4x IST)

**Governs:** `S607_CONSOLIDATION_PLAN_v2` step 4. **Evidence:** `S610_STEP4_ANALYSIS.md` (the 04-Dec copy: twelve places decide an order line's state, eleven day-windows; I-1 … I-9). **His words:** 06:34 · 06:39 · 07:55 (the analysis) · 08:24 (rules 3, 4, 6, 7 refined) · 08:31 (no message text on reception's card) · **08:36 "i want fable to review this step 4 final plan before it's build"**. Nothing of step 4 is built before that review and his OK on it.

---

## 1 · The rules (his rulings folded in)

1. **One order book.** Every page — his Purchase orders, Darpan's tab, reception's strip, the console, the duties, the item page's "on the way", the system order's "on the way", his Hub arrival panel — reads an order line's state from ONE reader. Nothing else computes it. Every closed line says **why**, in words.
2. **A line is one of five things:** on the way · came · still to come · dropped · out of stock.
3. **Undelivered lines ride the next order (his 08:24).** When a new order goes to a dealer, that dealer's lines not yet received from the last **7 days** (the dealer's delivery days + 3, never more than 7) appear as **their own section under that dealer** — "Ordered on 30-11 — not yet received" — on Darpan's order list, on his page, and **in the dealer's WhatsApp message** ("Pichhle order (30-11) ka baaki maal: PANSPED L – 30 strip"). They are a reminder: **never added again to the new quantities** (no double order). Sent → accepted (rule 5). Dealer says he cannot → reception taps "out of stock" once (his page shows it, for information). After 7 days the line drops by itself — "not supplied — dropped dd-mm" — and the next order works out the need again from stock. No staff question at any point.
4. **A newer order to the same dealer settles that dealer's older open lines:** on the new order → the old line closes "ordered again dd-mm"; not on it but inside 7 days → the pending section of rule 3; past 7 days → dropped.
5. **Whatever a scanned bill shows arriving is accepted and counted** — against an open, pending, dropped or settled line of that dealer (last 30 days), matched through the one item list. **Flags go to him, never block the flow (his 08:24):** only a medicine ordered from nobody in 30 days **and** (it takes stock well past its cover, or its rate differs from the last bill) — shown on his Purchase orders page and console "for your information", asking nobody anything; it clears itself when the bill is in Marg. Darpan's OK, reception's sending and Amir's entry never wait on a flag.
6. **Arrived = the order is done.** Marg entry is Amir's bill-entry job (his list; the stock record's "purchased (Marg entry pending)") — never an order line kept open (I-3).
7. **The bill scan is the arrival (his 22-Nov rule; 08:24 asked why "Maal aa gaya").** Since 15-Nov: 29 orders tapped "Maal aa gaya", 25 of them had their bill scanned the same day or earlier — the tap repeated the scan. The general tap goes. One explicit button stays on reception's late / on-the-way card for the exception only: **"Maal aaya — bill saath nahi aaya"** (goods came, no bill with them); the bill scanned later joins that delivery by itself.
8. **Darpan's OK is the one confirmation (his 08:24 asked for clarity; agreed as written):**
   1. In the afternoon the day's order shows on Darpan's tab, dealer by dealer — from his Marg sheet now, from the system order once restarted — new medicines with quantities, and under each dealer rule 3's pending section.
   2. Darpan checks: changes a quantity, removes a line, adds a medicine — mobile or PC. No questions about old lines (rules 3–5 settle them).
   3. **One tap: OK** — the whole day's order is fixed. He (the owner) can give the OK too. Not OK by 13:00 → Darpan's reminder, as now.
   4. Reception: **"WhatsApp sab ko bhejo"** — one tap, the server sends every dealer's message (new lines + pending section), as today; a call dealer is called.
   5. He is told: "Order OK given", then "WhatsApps sent"; flags for information.
9. **Reception's card stays one line per dealer (his 08:31).** The message text is never shown on it: "KEDAR — 6 medicines + 2 pending from 30-11 · WhatsApp sent 15:12". For a dealer ordered by phone, a closed fold "List dekho" to read the medicines out during the call. The full list with the pending section is on his page and Darpan's tab only.
10. **One window per idea** — the eleven become three: the dealer's delivery days · the pending / drop limit (rule 3, 7 days) · the bill look-back (rule 5, 30 days).

## 2 · The build (Opus, after Fable's review and his OK)

- **K4a · the order book in shadow.** NEW `order_book.py`: rules 1–6, 10 as one reader, read only, beside today's flow. First, on the server: confirm I-8 (the 8 items in both "purchased, Marg entry pending" and the order list's "on the way"). Nightly check gains ORDER_AGREE (each page's order figure vs the book) and FALSE_CARRY through the book. Proven on a copy: every line one state with its reason; 0 lines without a reason; I-1's five lines read finished everywhere.
- **K4b · mock-up first, then the pages on the book.** One board for him and the staff: Darpan's tab (rule 8), reception's card (rule 9), his Purchase orders page, the dealer's WhatsApp message with the pending section (rule 3). Then the pages, the console, the duties, the item page's "on the way", the order list's "on the way" — and the order list's and the Hub's **stock from the stock record** (step 3's K3c, moved here).
- **K4c · the questions and the extra taps go.** The bill-line flag on rule 5 (his page only); Darpan's per-line late / carry questions retired; `carry_pass` stops writing `order_carry`; the general "Maal aa gaya" replaced by rule 7's one button; no page reads the raw order columns.
- **K4d · the system order restarts — on his word** (D1240 hold), on the book and the record.
- **Closed when:** FALSE_CARRY 0 · ORDER_AGREE 0 · lines without a reason 0 · a week of flags all genuine.

## 3 · For Fable's review

Check the rules against the analysis evidence and the live code: (a) rule 3's 7 days against the dealers' real delivery days (Kedar Thursdays; Sundays closed; Thursdays no ordering); (b) rule 5's flag test — whether "well past its cover" can be read from the record and the K-C pace without a new source; (c) rule 7's exception against the 4 orders that had no scan of their own; (d) what the existing flows lose when per-line questions and `order_carry` go (Darpan's "later" marks, his "keep / stop" on out-of-stock); (e) whether K4a–K4d can each install and undo on its own; (f) anything in the twelve readers this plan misses.

**Not in step 4:** the clean rewrite of `order_rules.py` / `purchase_app.py` / `porders_s454.py` (step 5 measures the five most-patched files at its start).
