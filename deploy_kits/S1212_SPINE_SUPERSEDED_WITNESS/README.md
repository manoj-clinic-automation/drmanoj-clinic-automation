# S1212_SPINE_SUPERSEDED_WITNESS — Sanjeevni S670, 10-Dec-2026 — F-2105

**What went wrong.** At about 09:3x IST on 10-Dec, Marg's purchase return of L.K. Drug House (25-Nov, Rs 116, NEWTEL H 40 × 3) was renumbered from 11 to 8660. Marg's 09:35 exports carry 8660. Two older item-wise purchase exports in the spine's evidence store still print 11: November's of 09-Dec 20:37 and December's (1–5 Dec) of 05-Dec 09:19. They no longer tie to a RETURN bill, so their returns witness fails. The gate line *"every purchase line export passes its own witness, or the returns witness"* counted them, although a later export is the authority for every day they hold and none of their lines is used. The spine has not built since 09:41 IST (the health page: *Marg spine gate (S331) — newest build FAILED*). It would not have cleared by itself: the old exports stay in the store for good.

**The change.** `finance/spine/spine_build.py` 402a4d7a → 2df1d361, ONE block at the gate line: a refused item export that is the authority for **no** day is listed for information (*"refused but superseded on every day by a later export (information, S1212)"*). A refused export that is still the authority for some day blocks exactly as before. Nothing else in the build changes. No table, no setting, no service restart: the cron builds the spine every 10 minutes from 08:00 to 23:59, and the services import only spine_build's helper functions (`filed_vouchers`, the voucher-day rule), which are not touched. The switches `/root/finance/spine/OFF` and `/root/finance/_off/ALL_OFF` still stop the build.

**Proof (device VM: the 10-Dec 05:45 bundle's spine folder, the evidence store rebuilt from MargArchive on manojz by spine_evidence's own folder source, the 10-Dec database copy).** Reproduced first: the live file fails the gate 12/13 on that one line with today's exports and passes 13/13 without them. Walk, 5 cases:
- **A** the store as it is: the new file passes 13/13.
- **B** the control: with November's newer item export removed, the 09-Dec export is the authority again, and the gate stays **red** on the witness line, as it must.
- **C** the store before 10-Dec 09:35: the old file and the new build the **same** spine (digest e60fed67…, every table; only the build time and the gate's wording left out).
- **D** the oracle: L.K. 8660 of 25-Nov is in `sp_purchase_bill` as a RETURN of −Rs 116; no L.K. bill 11 is left.
- **E** the witness line names the superseded 09-Dec export as information.

The new file passes 5/5, twice, with the same digest. The live file fails A, D and E (the control). Three mutants each have a case only they turn red: m1 (everything information → B), m2 (the test turned round → A), m3 (the information list dropped → E). The installer was rehearsed on a made-up root: full · again (ALREADY INSTALLED) · undo · forced red at [4/6] and at [5/6] (both put back to 402a4d7a) · a changed live file stops at [2/6] · DRY.

**On the server** [3/6] runs the same walk, control, mutants and digest on copies of the live evidence store and finance.db. [5/6] builds the spine once, live, under the cron's own lock (`/tmp/spine.lock`), and puts the old file back unless the gate passes.

Install (one line; keeps running if the window closes; output also in `/root/deploy/S1212_install.log`):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1212kit && \cp -rp /root/deploy/repo/deploy_kits/S1212_SPINE_SUPERSEDED_WITNESS /tmp/s1212kit && : > /root/deploy/S1212_install.log && (setsid nohup bash /tmp/s1212kit/install_S1212_SPINE_SUPERSEDED_WITNESS.sh > /root/deploy/S1212_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1212_install.log)`

Undo: `bash /root/deploy/repo/deploy_kits/S1212_SPINE_SUPERSEDED_WITNESS/undo_s1212.sh`
