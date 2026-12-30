# S825 — DARPAN'S ONE ORDER LIST — agreed flow, for the mock-up (Sanjeevni, 30-Dec-2026, 19:2x IST)

Nothing is built. Next: the mock-up of Darpan's screen, his OK, then the build (one kit). D1770. The flow is settled here, so the mock-up needs no Fable (D1772).

## His words
- 19:04: Darpan sees the system order daily, does − / +, finds and adds any other item; when he makes a Marg purchase order the two are combined and checked.
- 19:12: "Agreed, but with a rider that some products are sold in spurts or are outliers. For these, only a human can take a call. So that check should be there."
- This replaces his 18-Dec 18:48 word (hide the system's list from Darpan's page). His 23-Dec 12:03 word (both roads; his OK or Darpan's) stands.

## The gap found (30-Dec, the restart's first day)
sysorder.on = 1 since 06:1x, the payload reaches the tab (`sysorder`, 13 lines, 9 dealers), but `darpan_kal.html`'s later layer (S1127: `renderOrder` → `bookRender` whenever `book.on`) runs before `k27render` (S1027, the system order's screen), so the tab shows Monday's OK and "नई Marg सूची अभी नहीं आई", no system order and no OK. The 09:30 / 13:00 pushes (push_to manoj,darpan) open that same tab. The owner's page is right. F-2548, open until the kit.

## The flow agreed
1. Every ordering day the system order opens on Darpan's tab, dealer by dealer, stock beside each medicine; − / + · ✕ · search and add (stock shown, dealer picked by itself).
2. No Marg sheet: his OK (or the owner's) sends it to reception.
3. A Marg sheet comes: one list, one OK. In both → once, at Darpan's Marg quantity. Only Darpan's → as he wrote it. Only the system's → a short separate group.
4. System-only and Darpan does nothing: ordered if out or 3 days' stock or less, unless he removes it; the rest stay out unless he taps to add.
5. **THE RIDER — a human's call.** A medicine sold in spurts, or whose figure rests on an unusual sale, is never ordered by itself, even when it is out. It stands on top as a question with its real sales in one line ("sold on 5 days in 6 months, 10 patches; last …"): order (with − / +) or not now. Applies on both roads and overrides rule 4.
6. The look-first check stays (on its way · over 45 days · three times the last purchase · dealer has none).
7. A Marg sheet after his OK: only the new medicines go.

## The rider, measured on the 30-Dec copy (sales 3-Jul to 29-Dec)
- The engine already writes both signs in a line's `why`: "one day was N% of the window's sales — a spike, not a rate" and "sold on only 1 day in 28 — the daily rate is a guess". Today it orders them all the same.
- On the system lists of 1–29 Dec these were 0 to 7 lines a list (2 to 4 on the lists of 22–29 Dec that had any). The same names came back list after list (NEWTEL 40, TELMIKIND 40, JARDIANCE 10, ROSUVAS 10, G DRESS 5) → **"not now" must rest the medicine until it sells again**, or Darpan is asked the same thing daily (his 02-Dec word: nine questions are too many).
- Today's list: POWERGESIC 100 PATCH (5 sale days, 10 patches in 6 months) and TELMIKIND 40 (one sale in 6 months), both at 0 stock — rule 4 alone would have ordered both.
- A wider test for spurts (sold on 4+ days, with two or more breaks of 3 weeks or more): 48 of the 251 medicines sold; a further 76 sold on fewer than 4 days. To add beside the engine's two signs; count it on 10 past lists before fixing the numbers.

## Decided by Claude (say if wrong, on the mock-up)
- These questions hold Darpan's OK until answered (as the look list does); the owner's OK is not held, but he sees the same lines marked. Either may answer; name and time kept.
- Staff screen in Devanagari Hinglish, no explanatory lines (01-Dec, 23-Dec rules).
- Read whole before the build: `darpan_kal.html` / `darpan_kal.py`, `darpan_book.py`, `look_first.py`, `order_road.py`, `order_sheetcheck.py`, `order_today.py`, `order_d1053.py`. The no-new-patch rule: the tab's order screen is written once, not a further layer.
