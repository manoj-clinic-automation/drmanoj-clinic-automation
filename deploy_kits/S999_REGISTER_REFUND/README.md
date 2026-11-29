# S999_REGISTER_REFUND — the register's own refund line (the parent, S561, 29-Nov-2026)

**His words (D1109, 28-Nov 13:10–13:42, "ok" on the six screens, FINAL) — screen 2:** the register is entered as written in the book — what was taken, and on its own line "↩ Cash wapas diye"; yesterday's desk entries shown beside it as one question ("Haan, ₹X likha hai" / "Register mein nahi hai"); a refund in the register with no desk entry, or a desk entry missing from the register, one card for Shavez; the match gross minus refunds on both sides; the refund off the cash in the drawer, UPI as received.

**The screen:** `https://followup.dr-manoj.in/finance/clinic/register/<day>` — the line under the boxes (from 29-Nov; a day already saved without it keeps its old shape), the desk's refunds of that day (the day the cash went back) as one question, and once saved: "Register ₹G − wapas ₹W = ₹N · Galle mein cash ₹C − ₹W · UPI (jaisa aaya)".

| file | owner | FROM | TO |
|---|---|---|---|
| /root/finance/clinic_register.py | the parent | 42a81900 | the line, its two columns (added on first use, default 0), desk_refunds, net_row, the drawer's expected cash − the line |
| /root/finance/day_check.py | the parent | baca5f66 | a gross day matched gross (a refunded bill Docterz keeps stays in; a radd Docterz cancelled too counted back); the line against the desk (card `rwap:` for Shavez, pkind refund_reg); F-1813: OPD discount / part refund and X-ray part refund named on every day; the day's sum in both shapes |
| /root/finance/evening_check.py | the parent | 9b1e1c8b | F-1813: a part refund (cash) asks no Docterz edit (full bill, or lowered — both right); an OPD discount at the desk asks for the chhoot in Docterz (Consultation Amount / Discount read) |
| /root/finance/clinic_money.py | the parent | 76a05410 | its register read NET (net_row) — the console's match line as before |

**Kept as it was:** every day saved before the line (refund_line 0) is read exactly as before — 61 of 61 real days before 29-Nov read identically by FROM and TO on last night's copy. register_push.py is unchanged (it takes the new day's sum from day_check.breakdown).

**Proof (device VM):** walk_s999 39/39 on the TO (made-up slips on future days of a copy, IDs made at run time); the control on the FROM red (11/34); shape_s999 0 errors. The installer repeats all three on a copy of the live database before placing anything.

**Install (any hour; seconds of clinic-finance restart):** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s999kit && \cp -rp /root/deploy/repo/deploy_kits/S999_REGISTER_REFUND /tmp/s999kit && bash /tmp/s999kit/install_S999_REGISTER_REFUND.sh`
**Undo:** `bash /tmp/s999kit/install_S999_REGISTER_REFUND.sh --undo` (the two columns stay; the old code does not read them).
**Switch:** `REGREFUND=0` in clinic-finance's environment stops offering the line on new entries.
**Known limit:** clinic_money (the console's match line) nets the line off the day the cash went back; a refund of an older slip shows there as a one-day difference, as it always did. The day check (the morning match) reads it right.
