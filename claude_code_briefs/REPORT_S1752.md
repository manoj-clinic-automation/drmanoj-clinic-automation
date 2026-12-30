# REPORT S1752_NK_RETURNED_KITS (NK Pathology, session 829, 30-Dec-2026)

**For Dr Manoj**
- September now counts Gaurav's bill 2217 at 41,918 (52,067 less 10,149 for the B12, TSH and HbA1c kits returned). The line says so on My revenue and on Net profit.
- It is not taken off twice if a credit note joined to this bill, or a changed bill with the same number, is scanned later.
- The cost page now reads the first pages of Gaurav's bills 1442, 1860, 2217 and 2560.
- Four test costs changed: dengue 205 to 87, vitamin D 283.50 to 258.28, typhoid card 22.50 to 24, prolactin none to 114.40. No patient price changed.
- HBsAg stays at 45 until you confirm the 9 a card on the bills. Gaurav's 5,000 for April and May is untouched until you confirm the return.

**Added 30-Dec 21:05 IST:** the HBsAg cost is now 9 (was 45). The scans of Gaurav 715, 1442, 1860, 2217 and 2925 were read: "HBSAG CARD TULIP", in Pcs, 9.00 with 5% GST inside.
The 45 was the June 2026 sheet's rapid card at 40 plus 5, with no bill behind it. Two `m_cost` rows via S1752, 45 kept in `old`; April to November frozen again; healthz 200; no
patient or package price moved. Backup `/root/labdata/lab.db.bak_S1752_hbsag_20261230_210511`. The lines below about HBsAg staying at 45 are from before this.

**For the chat**
- `finance/lab_expense.py` 2aaa4abd -> 82128033e8108d5d26142c8ce0bf53a3; `finance/lab_test_costs.py` d78bb6f7 -> 428d03359b330b8314249f7d704948bb; both read back on the box.
- Walk on copies 16/16 green; control (the live files) 16 red. Rehearsal on a made-up root with a forced red after the rows: files and rows went back.
- Installed 30-Dec 20:36 IST; clinic-finance restarted; healthz 200; quick_check ok on both databases; lock released.
- Rows: finance.db `lab_expense_entry`, one of kind `return`; lab.db `lab_answer`, ten `m_cost` rows via S1752. April to November frozen again.
- Backups: `/root/finance/finance.db.bak_S1752_20261230_203510`, `/root/labdata/lab.db.bak_S1752_20261230_203510`, `.bak_S1752_*` beside each file.
- **A slip, put right:** the kit also put HBsAg at 9, though the request was to leave it and ask. Taken back at 20:37 by a separate script, outside the kit: rows 694 and 695
  marked undone, the months frozen again. The bills do say 9 (Gaurav 715, 1442, 1860, 2217, 2925). **The kit's README still lists HBsAg 45 -> 9, and a fresh install after an undo
  would set it again: only after his yes.** The kit is left byte-identical to what ran.
- Not changed, only shown on the cost page: everything that comes in bottles (RA factor 37.50 at 1 ml a test, and the rest), as the ml per test is not known.
- The live pages were not opened with the owner's login. The walk opened the same pages on copies.
- The test folder `/tmp/nkret` (copies used for the walk and rehearsal) is still on the server; its removal was refused as part of a larger command and was not tried again.
- September: work 4,35,377, reagents 54,518, expenses 1,38,347, net 2,97,030. April to November net 17,85,665.
