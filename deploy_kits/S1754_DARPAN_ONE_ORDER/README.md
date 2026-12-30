# S1754_DARPAN_ONE_ORDER — Darpan's order tab: one list, one OK (Sanjeevni S830, 30-Dec-2026)

His FINAL 20:40 on mock-up v1 `https://claude.ai/artifact/QP6r78tH3yixV3hvTTBhpa` (D1770, D1773) and his word of 20:41: a day can be marked "no order today" and its list goes to the next ordering day (D1774). It also closes F-2548 (the system's order was live, but Darpan's screen did not draw it).

**What Darpan sees** on `/finance/darpan/kal#order`: no Marg sheet -> the system's order; a Marg sheet of today -> his sheet at his quantity, "System N" beside it where it differs, and a short group "सिर्फ़ System की list में" (out or 3 days left: in unless he takes it out; the rest: out unless he adds); a sheet after the OK -> only its new medicines, one more OK. On top: "ये दवा मँगानी है?" — a medicine sold too rarely to order by itself, with its real sales (3 days or fewer in 6 months · two or more gaps of 3 weeks · one big day making the figure on 12 days or fewer). His OK waits for these answers; the owner's does not, and an unanswered one stays out. "अभी नहीं" rests it until it sells again, at the longest 30 days. "आज Order नहीं": two taps, on his tab and on the owner's page.
**The owner's page** (`/finance/porders/flow#today`): "Ask first" box, "No order today" beside the OK, "Open it again".

**Files** (/root/finance): NEW `order_one.py` (tables order_one_ask, order_one_line, order_one_skip, order_one_act; settings one.*); order_road.py, order_today.py, order_d1053.py, order_day_watch.py, order_owner.py, darpan_kal.py (one hook each); darpan_kal.html — the order tab written once (order code of S485 … S1559, 820 lines, replaced by one block; Kal ka hisaab and the returns desk byte for byte).
**Data step** in the installer: 30-Dec-2026 recorded as a day with no order; its list joins the next ordering day (Fri 1-Jan; Thursday is blocked).
**Switch** setting `one.on` 0: no questions, no carry, no "no order today"; the one list stays.

**Proof** `walk_s1754.py` 23/23 on a copy of finance.db, on four different December mornings (19, 22, 26, 29-Dec); control on the live files 1/23: every tap through the tab's own doors, reception's cards = exactly the list he saw, the owner's OK and undo, the no-order day and its carry, the Marg-sheet day, the sheet after the OK, the switch. The pages drawn in Chrome at 375 and 1280 px, no error, every button 44 px.
**Install** `publish S1754`. **Undo** `bash /root/deploy/repo/deploy_kits/S1754_DARPAN_ONE_ORDER/undo_s1754.sh`.

check: none — the order tab and the owner's page are already in the crawl; the 17:00 watch and the doctor's order-day finding read the no-order day.
