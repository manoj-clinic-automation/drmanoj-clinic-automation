# S1671_RM_PAID_DESK_PAYMENT — the Scan App, session 793, 26-Dec-2026

**F-1956, its first half.** An R&M job's "Paid?" never reached the sorting desk: the genset job RM-0001 says *Paid — cash,
Rs 5,200 on 28-11* while the desk reads its paper B-0368 as unpaid. The owner's word 16:25 on the mock-up: *"Mockup ok"*.

## What changes
- NEW `/root/assetapp/rm_pay.py` — an R&M job marked Paid writes the desk's OWN payment record for its paper(s), through the desk's
  own functions (`sorting_desk.record_payment` / `_s560_update_payment`): one `paper_payment`, one `paper_payment_bill` per paper
  with the paper's fingerprint, ref = the job's number (RM-000n). Papers paid: the job's bills, else its estimates. Amount: what the
  job says was paid (final amount, else the printed total), no paper given more than it still owes — so B-0368 reads
  *Part-paid · Rs 5,200 of Rs 5,593* (the settled-lower figure is kept, never rounded up).
  - Never a second: a paper with a live payment R&M did not write (receipt, statement, the desk's Paid?, noted on the paper) is
    left alone, and the card says "already paid on the desk — nothing written again".
  - A change (mode, day, amount, a bill joining the estimate) moves the same payment in place. **Not yet** or a voided job voids
    only the payment R&M wrote (kept on record, audited). A payment R&M wrote and a person voids on the desk is not written again
    until the job's Paid? line itself changes.
  - Table `rm_desk_pay` (job → payment, the job's paid line at the time) in assets.db; made at the first write.
- `/root/assetapp/rm.py` 8dad6c31 → TO (SUMS), 9 counted edits on S1662's bytes: `_s1671` / `_s1671_mod` / `_s1671_line`; the call
  after `make_job`, `update_job`, `link_paper`, `left_rm`, `post_void`; the job card's line under **Paid on**; its name in `_ctx`.
  A fault in rm_pay undoes only its own writes (a savepoint inside the caller's transaction) — the R&M save always goes on.
- Data step (`data_s1671.py`, beside the real app, once; re-runs write nothing): every job already Paid gets its payment — today
  RM-0001 → B-0368 Rs 5,200 cash. `--undo` voids every payment R&M wrote.
- Not changed: `sorting_desk.py` (read and called, not edited); the desk's own Paid? (it records first in a desk Save, so R&M then
  sees it and writes nothing). F-1956's second half (a renewal marked done records an R&M job — his "Yes" 16:25) is its own kit.

## Proof
- `walk_s1671.py` — the real app on a made-up root: 27/27 green (W01–W23 the flows above, through the job card's own form; W24–W27
  the data step dry / run / again / undo). Control (S1662's rm.py, no rm_pay.py): 16 red. 12/12 mutants red.
- S1662's equality probe (≈2,100 probes × 3 switch settings, live twice + new once): every page, form, POST and table equal except
  the job card template's one added line and the new (empty) table `rm_desk_pay`. `walk_s1613` 29/29 on the new rm.py.

## Install (the owner)
After the publish, on the phone: `publish S1671`. Or the PC fallback:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1671_RM_PAID_DESK_PAYMENT/install_S1671_RM_PAID_DESK_PAYMENT.sh`

## Undo
`bash /root/deploy/repo/deploy_kits/S1671_RM_PAID_DESK_PAYMENT/undo_s1671.sh`

check: none -- no new door; the desk's own paid state (paid_state) shows it on the bill page, and the R&M job card says it.
