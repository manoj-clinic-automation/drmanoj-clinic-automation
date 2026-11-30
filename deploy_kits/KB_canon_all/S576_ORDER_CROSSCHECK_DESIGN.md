# S576 — ORDER CROSS-CHECK + ORDER FREQUENCY — design (Sanjeevni, Opus 5.5, 30-Nov-2026 20:4x IST)

Owner's word, in order: 19:47 (D1180) · 20:21 · 20:24 · 20:27 · 20:30 · 20:33 · 20:36 · 20:39 · "yes" 20:45 to the plan below.
Mock-up (his look, v2): https://claude.ai/artifact/UN4zBVsWb9SajUHLL2isHm (artifact v 1796050694) — PLUS the changes in §3 (no pre-ticks; slow zero-stock folded).

## 1 · Why Darpan did not see the system order on 30-Nov (sub-agent, GET only, as manoj)
- 09:00 list made (re-made 12:50: 37 lines / 14 dealers + 1 optional). S1005's darpan_kal.html drew it LAST (below the 23-11 Marg sheet, 3 old decisions, the final line) until S1010 at 13:49.
- Every S1005 push goes to manoj only (setting sysorder.push_to); the portal box calls an owner-only endpoint — hidden for Darpan. The 09:30 notice is silent on order.source = marg_sheet (_s485_notice).
- Darpan's Marg sheet 12:34 (39 / 16), final 14:39 by Darpan; 12 dealers WhatsApp 14:50-15:01 + BASS by phone 15:18 (13 dealers, 31 lines sent).
- 22 of the system's 37 in his order. The system list stays open (not final); its 'final' only writes order_sysfinal (a shadow) — nothing can be sent from it.
- D1169 ('either list') never built. order_proposal: 437 rows all 'merged' since Sep — nightly() at 05:30 merges yesterday's unsent rows forward; since S994 nothing is carried; Needs-you 'not sent' warnings fire only on source system/darpan.

## 2 · THE FLOW (his rulings 20:21-20:27)
1. 09:00 the system list; 09:30 a push on DARPAN's phone (and his) opening the order part of his tab. He may OK it as it is (no Marg sheet).
2. When his Marg sheet arrives: the cross-check, by itself, into ONE suggestion —
   in both -> Darpan's qty + dealer win (system qty shown as a grey note when different, no tap);
   Darpan only -> goes as is; system only -> 'for review' under his sheet.
3. ONE button 'OK' (NOT 'Pakka' — his word 20:24): the day's order = his sheet + the ticked review lines; loaded as the day's order sheet so reception / WhatsApp / D1053 add-ins run unchanged.
4. On OK the day's system list CLOSES itself (status closed, record kept — not erased); his 'Close today's system list' button on his PC for a day nobody uses it.
5. A later hand sheet the same day: only medicines not sent today; anything sent today struck out, never twice.
6. No sheet and no OK by 13:00: push to him + Darpan.
7. His PC: one table of the day's order, 'came by' per line (Darpan / both / system ticked / system left out / added later), counts; the MATCH bar (system vs Darpan, day by day) — month-edge days (last 2, first 3) marked and kept out of the score (20:30).
8. Every review 'no' recorded (the learning record).

## 3 · Changes from the past-data test (sub-agent, 30-Nov copy, VM, scripts $HOME/s576an; OLD engine rules, before S994/S997)
15 days: overlap 97 of Darpan's 273 (36%); 176 Darpan-only (58 medicines never in any system list); system-only 220 (~15/day); of 122 with a full 14-day window, 44 bought <=7 d, 17 in 8-14 d, 61 never; Darpan's lines 87% bought <=7 d (data complete). In shared lines qty higher 23 / equal 37 / lower 37 (median 1.0).
- The '<2 days -> pre-ticked' rule is DROPPED (9 of 46 pre-ticked bought in 14 d; most were zero-stock slow items kept at zero on purpose). NOTHING pre-ticked.
- Review list order: sold in the last 30 days on top; slow zero-stock folded into one line.
- Darpan's sheet keeps deciding; the system earns trust by the match bar.

## 4 · Quantities + frequency (his words 20:33-20:39) — the STUDY, figures before any change
- Data-based quantities every day; NO month-start stock-up (data: purchases on month-edge bill-days ~Rs 20,600 vs ~Rs 17,100 other days, Jun-Nov; sales in days 1-7 not higher ~Rs 19,000 vs 21,900).
- Fewer orders: 154 dealer bills in 8 weeks (28-Sep to 22-Nov) = ~19.2 a week; KEDAR, SHIVAAZ, GUNINA ~19 each (2-2.4 a week).
- Plan: a rhythm per dealer (the big three 1-2x a week on set days, small dealers weekly or less); each order covers to the dealer's next day from the medicine's own sales + small safety; an urgent small order only for a run-out before then. Slow sellers never start an order (ride along, smallest pack); very slow (<= 1 sale a month) one pack or on demand.
- Replay the CURRENT rules (S994 + S997) on the 15 test days and 2-3 rhythms over Jun-Nov: orders/week, stock value, empty-shelf days; why the 58 were missed. He picks the rhythm. Nothing live changes before.

## 5 · Next session (577, Opus): build the cross-check (kit, mock-up v2 + §3), then the study (or the study by Fable alongside).
