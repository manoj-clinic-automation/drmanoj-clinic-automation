# S1215_STATIONERY_SETS_ORDER — K2 of the stationery build (Scan App S673, 11-Dec-2026)

**His OK:** 15:30 IST 11-Dec on the mock-up https://claude.ai/artifact/XA5FWDLgtbYxWQ7YHMdMJK (boards **Sets** and **Order**, FINAL) ·
his order of 16:08 (K1 → K2 → K4 → K3) · his word 16:15 (ad hoc issue must stay) · his 'Proceed' 16:41.

## What he sees
- **https://followup.dr-manoj.in/scanapp/stationery/sets** — Reception · Sanjeevni (medical) · X-ray room · DTH lab: each its set
  (+ Add item to the set, × to take one off), **Issue December's set** (one tap, every line from the main stock, all or none; a second tap
  the same month refused; *Void this month's issue* puts it back), **Ad hoc issue ›** (Stationery diya). DTH lab: *This month +* extras.
  Lab (NK, main): what was issued this month; its shelf counted monthly — used = last count + issued − this count.
- **https://followup.dr-manoj.in/scanapp/stationery/order** — every item at or below its 'Order at' ticked with a suggested quantity (two
  months' use less what is there; blank when the use is not known); a numbered item its next numbers (printed up to + 1, the last print's size);
  *+ Add any item*; the WhatsApp text as the mock-up; **Copy the message** and **Print / save as PDF** keep the order first; kept orders
  show what came since and what is still to come; *Close this order*. **Send from the reception phone** is shown switched off — the
  reception phone's queue is the Sanjeevni chat's (asked on the board; nothing of theirs touched).
- The Stationery page: *Make a demand order ›* and the sets link appear; DTH lab is a place on Stationery diya; the old 'Counts this month'
  card says *used since the count before* for a printed item (not 'not accounted for'); the Lab shelf's *used* counts issues to the Lab.

## How
One block inserted once into `/root/assetapp/stationery.py` (73e4eb25 → see TO_PINS.md5) before its run section; PLACES, ensure, inventory,
s1214_model and init re-bound at load. Tables `stk_set`, `stk_set_issue`, `stk_order`. No data step.

## Proof
`walk_s1215_app.py` 21/21 twice; control on the live (S1214) file 16 red as they must; S1214's walk on the new file 21/1 (P17 by design: it read
'no demand-order button before K2'); S623 34/0 · S674 23/3 (V16 V17 V22, as on the live file) · S735 10/10 · S741 6/6 · S743 6/6 · S746 15/15;
`live_s1215.py` on a copy of the live database (in the installer); `rehearse_s1215.sh` on a made-up root.

## Install (one server line)
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1215kit && \cp -rp /root/deploy/repo/deploy_kits/S1215_STATIONERY_SETS_ORDER /tmp/s1215kit && bash /tmp/s1215kit/install_S1215_STATIONERY_SETS_ORDER.sh
```
## Undo
```
bash /tmp/s1215kit/undo_s1215.sh
```
