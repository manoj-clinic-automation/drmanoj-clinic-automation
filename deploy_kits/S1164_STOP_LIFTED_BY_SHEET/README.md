# S1164_STOP_LIFTED_BY_SHEET — a stop lifted by Darpan's newer Marg order, told to the owner

**Sanjeevni session 646 (Fable) · 07-Dec-2026 · S617_BUILD_SEQUENCE row 10 (K4c) — SJ-7's second kit · his "ok build" 11:27 IST**

Monday 07-Dec: **CHEXID D** (Gunina) and **LINVIZ 600** (Kedar) were on Darpan's Marg sheet, both nearly out (3:8 strips; 3 tabs) — and both under the owner's **"Stop it everywhere"** of November (`order_s778_na`, after "Ab nahi milta" taps). The order screen's hold takes a stopped medicine off every card until a Marg bill brings it or the owner taps Undo; Darpan's fresh order was dropped without a word to anyone.

**Now:** a 'stop' row whose medicine Darpan puts on a Marg sheet line **created after the stop** is lifted by itself through the one door the Undo button uses (`na_answer(…, 'undo')`: the S778 'never' rule taken off and the rule it replaced put back, the held sheet line given back, the row 'keep' with `answered_by = sheet:<line id>`). The line goes on the cards at that read. The owner is told twice: one push (`owner_notice.deliver`, key `stoplift:<row>`, "Stop lifted: CHEXID D — You stopped CHEXID D on 25-Nov (after Gunina said out of stock). Darpan ordered it again on his Marg sheet of 07-Dec (Gunina) — the stop is lifted, it is back on the order.") and a line in **For your information** on his Purchase orders page for 7 days. An **'asked'** row (a staff tap he has not answered) is never lifted — his answer stays his. A sheet line older than the stop lifts nothing. Runs at the cards' read (`adjust_entries`, where the hold is applied) and in the cron pass (`clear_by_bills`); idempotent.

| file | from | to | what |
|---|---|---|---|
| `/root/finance/order_s778.py` | 34c86e62 | `TO_PINS` | one block before `__main__`: `lift_by_sheet`, `lifted_recent`, `adjust_entries` and `clear_by_bills` wrapped |
| `/root/finance/owner_book.py` | e88e7826 | `TO_PINS` | one appended block: `model` wrapped — the 'stoplift' lines |
| setting `s778.lift_by_sheet` | absent (= on) | — | `0` lifts nothing, the files in place |

**The install's first live pass ([5/6])** runs `lift_by_sheet` on the live database once: whatever it lifts is printed, pushed to him and on his page — on 07-Dec, CHEXID D and LINVIZ 600 unless he has tapped Undo on them already.

**Unchanged:** every other screen and write; the Out of stock page and its buttons; the 'asked' road; the bill road (`clear_by_bills` as before, the lift added after it).

**Proof:** walk 10/10 on the 07-Dec copy and on a live-shaped copy (today's sheet with the two stopped medicines): the two lifted through the Undo door, on the cards, the 'never' rules gone (W2); once only (W3); an 'asked' row untouched (W4); the switch (W5); his page's words and their 7-day fade (W6); one push per lift, no number (W7); the door failing → nothing written (W8); the cron pass (W9); a line older than the stop (W10); the live copy as it is: exactly the expected lifts, no more (W1). Control on the live files 7/10 red. Mutants: a lift ignoring the line's date killed (W10); no push killed (W7); lifting 'asked' rows too — equivalent (the Undo door itself refuses a row that is not stopped). Rehearsal on a made-up root (dry · install · again · undo · red at 4 · red at 5 · files at FROM).

Undo: `bash /root/deploy/repo/deploy_kits/S1164_STOP_LIFTED_BY_SHEET/undo_s1164.sh` (both files back, restart; a lift already made stays — it was his rule).
