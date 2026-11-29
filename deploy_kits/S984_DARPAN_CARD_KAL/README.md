# S984_DARPAN_CARD_KAL — Darpan's card = Kal ka hisaab (F-1767)

**29-Nov-2026 · Sanjeevni session 550 · by Opus · START_HERE_SESSION_550 item 3.**

**The fault (F-1767).** Darpan's card (`/finance/darpan`) took off only the UPI matched to a bill, and left out the owner's own day
entries. On the 29-Nov database copy its net cash stood ABOVE Kal ka hisaab on 22 of 25 November days — 26-11 by Rs 1,144
(Rs 979 UPI with no bill + Rs 165 UPI on a bill Marg calls cash), 19-11 by Rs 20,075 (14 UPI payments on "cash" bills),
04-11 and 14-11 also by the owner's entries (Rs 954, Rs 5,580).

**The repair.** The card's UPI and net cash now come from Kal's ONE calculation (`darpan_kal.compute_day`): the bank's whole UPI
total when its statement is in, else the POS / SMS figure or Marg's own modes — exactly as Kal. Under the UPI line: the bills it
matched (as before), "cash bill par UPI aaya (Marg mein CASH likha)", "UPI aaya, koi bill nahi mila", and a "baaki" line only if a
rupee is still unexplained. Under net cash: the +/- line and "Dr sahab ki entry" when they apply, and "Kal ka hisaab jaisa hi ✓".
Fail-soft: if Kal cannot be read the card shows its old figures. Every other card figure is unchanged. Nothing in the database changes.

| file | FROM → TO | what |
|---|---|---|
| `/root/finance/darpan_app.py` | 1bc7c7df → 1a7c76a0 | the card's UPI + net cash from compute_day; the parts by upi_match status; `old_net_cash_p` kept |
| `/root/finance/darpan_card.html` | 679643d8 → 8e3cd949 | the parts named; the net-cash words; the +/- and owner lines |

Reads (pinned, unchanged): `darpan_kal.py` 52b55b93 · `stock_adj.py` 834b7c66.

**Reviews.** Cold review SAFE, 0 MUST; 4 SHOULD built in (the walk asserts the unexplained part = the bank lines with no match row, never below 0; a changed-copy test for the +/- line and the owner's entries; the undo takes the lock, checks the backup, reads healthz; the home / procedure lines as Kal counts them so the card's lines always add up). Second look SAFE, 0 MUST; its 1 SHOULD built in (STOCK as Kal counts it too). Re-look SAFE; its SHOULD built in (the undo puts back each file still new, "already undone" only when both are old). Noted: on a day with no bank statement the 'baaki' line is not drawn.

**Proof.** `walk_s984.py` 13/13 (12 where node is absent) on the real last 45 days of a copy: the card = Kal on every day, the bank
days' three parts add up to the bank total, the owner's entries carried, the shown lines add up to the net cash, a changed copy (STOCK bill + credit note, a home credit note, the owner's two kinds, a day with no bank statement, answered rows) still = Kal, a failing Kal leaves the old figures; the control red on
the live files (41 of 45 days differ). `live_s984.py`: every other card field identical on 45 days, old vs new. Rehearsal on a made-up
root: dry · red@4 · red@5 · install · again · undo · wrong FROM. NO_PHONE_NUMBERS clean.

    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s984kit && \cp -rp /root/deploy/repo/deploy_kits/S984_DARPAN_CARD_KAL /tmp/s984kit && bash /tmp/s984kit/install_S984_DARPAN_CARD_KAL.sh

Undo: `bash /root/deploy/repo/deploy_kits/S984_DARPAN_CARD_KAL/undo_s984.sh`
