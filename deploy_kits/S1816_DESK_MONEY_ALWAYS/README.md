# S1816_DESK_MONEY_ALWAYS — the parent, S831, 2-Jan-2027 (D1801; the owner, 17:24 IST)

**His money strip (consultation · X-ray · procedure · total) was missing on the slip desk, on the PC and the Fold, and a refresh did not bring it back.** The strip (S1549) is drawn only on his own Slip desk, `/finance/slips/deskplace`; the plain desk, `/finance/slips/desk`, is the staff's and never carries it. The address he was given for S1815, and several links on his pages (Balances, day check, discounts), open the plain desk.

**Now** his login opening the plain desk lands on his Slip desk, with the day or the box the address asked for. The staff's desk is not touched and carries no money. `?plain=1` stays on the plain desk.

**Also:** his Slip desk's own head is finger size on an opened Fold, and the Correct card ends above the way-back button at the bottom left.

**Files.** `/root/finance/desk_place.py` 204698a8 → TO · `/root/finance/parchi_desk.py` 0867d1d2 → TO (one length). No table, no setting. One restart: `clinic-finance`. `check: none — a page's address`.
