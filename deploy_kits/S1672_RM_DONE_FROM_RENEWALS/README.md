# S1672_RM_DONE_FROM_RENEWALS — the Scan App, session 793, 26-Dec-2026

**F-1956, its second half.** An R&M upkeep row (the genset service, every 6 months) marked done on the Renewals page closed the
row and opened the next one, but R&M never recorded that the work was done. The owner's "Yes" 16:25 and "Ok" 17:11 on the mock-up.

## What changes
- `/root/assetapp/rm.py` bf93c6e7 (S1671) → TO (SUMS), 3 counted edits:
  1. `_s1672_done_again` (new): a person's **Done**, **Mark renewed** or a mail **Apply** on a row R&M made is the upkeep done
     again — the "Done again" job is made by itself, one per such renewal since R&M last looked: dated the day it was marked;
     name, trade, place, contractor, machine, for whom and repeat copied exactly as the "Done again" button copies them; the Paid
     amount typed on the Renewals page as its final amount; **Paid? left for a person** (the Renewals page does not ask cash /
     bank / cheque); its note says where it came from and to scan its bill onto the job. The person's new expiry stands — the
     row's link moves to the new job, R&M renews nothing itself.
  2. `sync_renewals` calls it where it used to only follow a person's renewal (a renewal R&M cannot read as a person's is still
     only followed, as before).
  3. `_s1213_after` also runs R&M's level-up after the Renewals page's three renewal saves — the job appears at once.
- `rm_pay.py` (S1671) unchanged; `renewals_one.py` untouched. No data step: renewals already followed before this kit make no job.

## Proof
- `walk_s1672.py` — the real app on a made-up root, through the Renewals page's own doors: 12/12 green (Done → one job, copied,
  dated, Paid amount, note; the person's date stands; never a second; Mark renewed → the next one, chained; R&M's own "Done again"
  still renews as before; a row that is not R&M's makes no job; two renewals before R&M looks → two chained jobs). Control
  (S1671's rm.py): 8 red. Mutants 6/8 red, 2 equivalent (the source filter — R&M's own renewals move the link themselves; Paid?
  '' — make_job's columns default to it).
- S1671's walk 27/27 on the new rm.py; S1662's equality probe (≈2,100 probes × 3 switch settings) against S1671's rm.py: equal.

## Install (the owner)
After the publish, on the phone: `publish S1672`. Or the PC fallback:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1672_RM_DONE_FROM_RENEWALS/install_S1672_RM_DONE_FROM_RENEWALS.sh`

## Undo
`bash /root/deploy/repo/deploy_kits/S1672_RM_DONE_FROM_RENEWALS/undo_s1672.sh` (jobs it made stay; each can be voided on its card).

check: none -- no new door; the R&M page and the job card show it.
