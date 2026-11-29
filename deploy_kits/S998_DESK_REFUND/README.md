# S998_DESK_REFUND — Refund / Discount at the top of the parchi desk (the parent, S560, 29-Nov-2026)

**His words (D1109, 28-Nov 13:10–13:42, "ok" on the six screens, FINAL) — screen 1:** one button at the top of the desk, the same day, the moment the money goes back; the patient found by name or ID; only the slip's two money choices, **Refund** or **Discount** (no reason line); the amount can be part of the slip; **every refund is paid in cash**, even for a UPI payment — the slip records both. **Shavez approves by himself**, each one told to the owner: a refund up to Rs 600; a discount up to Rs 300 consultation · Rs 100 X-ray · Rs 500 procedure (per slip line). Above these it waits for the owner on Chhoot / Radd manzoori, as before.

**The screen:** `https://followup.dr-manoj.in/finance/slips/desk` — the "↩ Paise wapas / Chhoot" button above the three boxes (owner's view: "Refund / Discount"). Search by name, clinic ID or slip number (the last 7 days); tap the slip; Refund or Discount; the amount (a refund filled with what was paid); "Likho". The strip under it lists the day's desk entries and their state.

| file | owner | FROM | TO |
|---|---|---|---|
| /root/finance/desk_money.py | the parent | absent (NEW) | TO_PINS.md5 |
| /root/finance/slip_adjust.py | the parent | 7d44cf3e | own limits, own_ok, the OPD discount; refunds always cash; the owner's pages name a consultation and a cash refund |
| /root/finance/parchi_desk.py | the parent | 08680822 | the box at the top + its three doors mounted |
| /root/finance/slip_log.py | the parent | 3395e71c | the slip list's refund form loses its UPI choice (two lines) |

**What is written — only through slip_adjust's own functions, audited:** a whole refund = the existing radd (`returned`, `refund_t` cash) that the day check, the evening check and the money pages already read; part of a line given back = a discount row on that line marked `refund_t` cash; a consultation has no slip line, so its discount / part refund is a row with no item. Within the login's own limit (settings `slips.own_logins` = shavez, manoj; `slips.own_limit` JSON paise — defaults 600 / 300 / 100 / 500) the row is approved at once by its maker (`check_note` "own limit (S998)"); above it, pending. The owner's devices get each one (his own Web Push, only from the live database; his own entries are not told back). A line that already carries an entry is refused at the desk. No table is created.

**Proof (device VM):** walk_s998 49/49 on the TO (made-up slips, IDs made at run time: find by ID / name / number; whole and part refunds; each limit at and over the line; the Rs 600 per slip across part refunds; an unpriced line; the old forms cannot overwrite or radd over a cash refund; Bhati and the owner; the old form's UPI mapped to cash; his approvals and month pages; the day check reads the rows; the real push road refuses a made-up database), RED on the live files (the control); live_s998 on the 29-Nov database copy: 8 days, 60 IDs, 94 slips, 100 lines, 0 errors, one write on the copy works on the real schema; rehearse_s998 20/20 (undo that cannot prove health · dry with the real walk · install · again · undo · undo twice · reinstall · undo over a later change · red@4 · red@5 · killed@4 · healthz 502 · door 404 · NOT mounted in the log · drift · lock · corrupt kit · control not red · live check red · desk_money already there). **On the server** [3/6] remakes the three TOs from the live bytes and runs the walk, the control and live_s998 on a copy of the live database before anything is placed.

**Install (any hour; seconds of clinic-finance restart):** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s998kit && \cp -rp /root/deploy/repo/deploy_kits/S998_DESK_REFUND /tmp/s998kit && bash /tmp/s998kit/install_S998_DESK_REFUND.sh`
**Undo:** `bash /tmp/s998kit/install_S998_DESK_REFUND.sh --undo`

**Next screens (D1109), each its own kit:** 2 the register's "Cash wapas diye" line (it will also read the part refunds) · 3 the evening push naming refunds · 4 X-ray done, no slip · 5 a repeated line asks once · 6 his revenue report listing every discount and refund.
