# S1360_MONEY_SECOND_WITNESS (the parent, S712, 15-Dec-2026)
S1358 named the pharmacy whenever one of its bills had the same amount as money in the clinic's bank. On 05-Dec that was wrong: Darpan
handed the full cash, so that bill was paid; the Rs 3,200 is lab bill 7 (written UPI), and the lab's own bank is short by exactly Rs 3,200.
Now the same day's filings are the second witness, read only: **the pharmacy** only when one bill has the amount AND darpan_kal_day's handed
cash was short by it; **the lab** only when one Labmate bill was received by UPI for the amount AND its receipts exceed upi_txn (unit lab) by
it. Otherwise the flag names nobody. Reads NK's lab.db (bills, lm_receipt_user) mode=ro.
Proof: walk_s1360.py 9/9 (control 4/9); S1358's walk 21/23 (M8, M12 expect the old guess).

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1360_MONEY_SECOND_WITNESS/install_S1360_MONEY_SECOND_WITNESS.sh
