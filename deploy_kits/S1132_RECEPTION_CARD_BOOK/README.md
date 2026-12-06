# S1132_RECEPTION_CARD_BOOK — reception's order screen on the order book (K4b-1, page 'reception')

**Sanjeevni session 630 · 06-Dec-2026 · plan v2 step 4 K4b-1 (`S611_STEP4_PLAN_v2` rule 9, his 08:31) · board v2.1 screen 2.**

## What changes for reception
Screen "आज के ऑर्डर" (https://followup.dr-manoj.in/finance/porders/s454/order), on the Marg-sheet road (live while D1240 holds the system order):
- top line: **Darpan ka OK · Thu 03-12-2026 13:30 ✓** — before it: **Darpan ka OK baaki · WhatsApp band, call chalu**;
- **one line per dealer**: `KEDAR — 6 दवा + 1 pending (30-11-2026)` and how it went: `WhatsApp गया 12:52` · `अभी नहीं गया` · `WhatsApp लाइन में 12:50` · `Call se order 13:05`;
- a dealer with no Order-WhatsApp number (or withdrawn after the phone): tag `call`, **List dekho ▾** (the numbers, the medicines, the pending
  section — to read out on the call) and **Call ho gaya**;
- **WhatsApp सब को भेजो** (the existing confirm screen; locked until Darpan's OK) and **माल आया — bill साथ नहीं आया** (the existing Maal aaya? screen);
- earlier days' orders whose goods have not come: one closed fold **पहले भेजा — माल नहीं आया · N ▾**; the print links stay, small, at the bottom.
- No message text on the screen; no explanation lines. The owner sees the same in English. Gone from this screen: the per-dealer card with
  Kholiye / Order ho gaya, the Marg-open-order line, the old-lines box (Darpan's tab and his page carry them).

## Files
| file | from | to | what |
|---|---|---|---|
| `/root/finance/reception_book.py` | NEW | `TO_PINS` | the screen's data (`model`) and drawing (`page`), through porders_s454's own shell |
| `/root/finance/porders_s454.py` | 5ca706ad | `TO_PINS` | one appended block: the order screen drawn by reception_book when book.pages names `reception` |

Read only (pinned at [2/6]): order_sheet b3c00c87 · order_d1053 ae7d21a8 · order_book 35988fbc · order_flow 7cc9cdca · order_rules 7201cf1a · porders 13552087 · order_s778 34c86e62 · order_d1053_msg f639a2b5 · purchase_return d92393c5 · darpan_kal ad7ea70a · darpan_book 5aa54716.

## Where every figure and write comes from (no new store, no new writer)
- the dealers: `order_sheet.entries` (the list the send-all sends) and `wa_plan` (which go by WhatsApp, which by call) · "+ N pending": `order_sheet.s1125_pending` — the dealer's WhatsApp text's own reader (only when book.pages names `wa`) · Darpan's OK: `order_d1053.final_row` / `locked` · today's orders: `purchase_order` (s454, sent/received) and `supplier_msg` · earlier un-arrived: `order_d1053.sent_record`.
- Call ho gaya: `/finance/porders/api/s454/ordered` (the existing call order) · WhatsApp: `/finance/porders/s454/order/whatsapp` · माल आया: `/finance/porders/s454/maal`.

## Switch and undo
The one switch: `book.pages` names `reception` ([5/6] adds it; old value in `/root/finance/logs/s1132_book_pages_was.txt`). Off, Darpan's flow not live, the order list frozen, or any fault → the screen exactly as before (walk W02, W22, W23, W25).
Undo: `bash /root/deploy/repo/deploy_kits/S1132_RECEPTION_CARD_BOOK/undo_s1132.sh` (porders_s454.py back, reception_book.py out, book.pages back, restart).

## Proof (VM, 06-Dec copy)
Walk 25/25 — 03-12's Marg sheet replayed at 13:30 (S1127's scene; one dealer made a call dealer in the child only): before/after Darpan's OK, Call ho gaya through the real door, the owner's English, a fault, not live, off again; off = byte-equal to the live screen. Control on the live code: 15/25 red. Four mutants killed (switch ignored, call dealers lost, pending dropped, OK line lost).
Number: first built as S1131 (taken on the board at v3356); the Scan App's S631 installed its own S1131_VEHICLE_PAPERS at 13:47, so this kit was renumbered S1132 (v3365) before any install. Its first server run (as S1131) stopped itself at [3/6] -- walk W15: the server's shared reception login asks who is working on a POST; the walk now sets that cookie as the phone's picker does (S441 present in the VM too), so W15 tests the real path.
