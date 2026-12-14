# S1335_ADVANCES_PAGE (the parent, S704, 14-Dec-2026)
His FINAL 15:03 on mock-up https://claude.ai/artifact/7wQcypNMGtY7ri5oDXY4Cm -- the Staff Ledger's Advances page, one person at a time:
- names across the top (open count each); 'All' = the old page (/ledger/advances?view=all), unchanged;
- 'Owed: Loan A 1.66 + Loan B 1.80' (lakhs) and '<Month> salary (paid in <next>) will have Rs N cut = Rs a advance + Rs b Loan A';
- recent advances first, newest on top, each with Change repayment / Cancel -- wrong entry (while nothing is cut);
- Loan A: each month = principal + interest; principal left and after the coming cut; this financial year's months
  (paid / skipped / held / old book / due); Skip <month> behind one more tap (reason; no pop-up); collect for a closed month folded;
- Loan B: one line (interest-free, begins after Loan A is cleared); cleared advances folded.
Read only: figures from the ledger's own loans view and the close's dry run; buttons post to the existing routes.
Months left on Loan A are counted on the principal part (Rs 4,000), not the whole Rs 5,000 the old page used.
Files: NEW ledger_advances.py; staff_ledger.py 864e99aa -> one guarded block in /advances (make_s1335.py, one exact anchor).
Proof: walk_s1335.py 14/14 on a made-up ledger (control 0/1); live_s1335.py on the box READ ONLY (every person draws, ledger unchanged).

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1335_ADVANCES_PAGE/install_S1335_ADVANCES_PAGE.sh
