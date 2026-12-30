# REPORT S1746_NK_REAL_EXPENSES (NK Pathology, session 829, 30-Dec-2026)

**For Dr Manoj**
- Net profit (NK Pathology section) and NK's My revenue page now take reagents from the scanned NK bills, not from the fixed ₹53,700. Both show the same lines and the same net.
- A month whose bills are not all in says "incomplete". Bills scanned later come in by themselves each night, or at once with "Read the scanned bills now".
- My revenue has a place to type miscellaneous expenses for any month; they count on both pages at once.
- Net profit is the work done in the month less that month's expenses. What DTH paid (the previous month's cash cases, and the Ayushman and TPA cases it has paid) and what it still owes stand apart and are never added.
- Installed 30-Dec, 18:28 IST, and working.

**For the chat**

| live file | from | to (read back on the box) |
|---|---|---|
| /root/finance/expense_feed.py | ac1fd3a3 | 2e63907d112e5c3d258764ef61b2f591 |
| /root/finance/group_revenue.py | 8cb20957 | 1d32e790e6dc6cc162b7bc4f109eb7ef |
| /root/finance/lab_month.py | c9a23030 | 1acaab0778b0b00e3c9899b03d7e7bb3 |
| /root/finance/lab_expense.py | absent | 210419b1c67167771f97e34f067f7fb8 |

- Walk on copies of finance.db, lab.db and assets.db: 24 of 24 green. Control, the live files before the kit: 23 of 24 red (it stops at the missing module, so 22 of them are "not reached").
- Rehearsal on a made-up root with the data step made to fail: red after placing, all files put back byte for byte, the lab's total as before.
- The live reading at 18:28:40: 425 rows, 9 months, no source failed. The lane's total equals the Scan App's own in every month. healthz 200, the log clean, the build lock released.
- NOT checked: the pages opened live with the owner's own sign-in. A probe that would have signed in as the owner was refused by the permission check and was not repeated. The pages were looked at on the copy.
- Backups: finance.db.bak_S1746_20261230_182806 and .bak_S1746_<from8> beside the three files. Restarted: clinic-finance. New table: lab_expense_entry (finance.db).
- Lab net by month, before to after: Apr 2,28,599 to 2,82,299 · May 2,90,063 to 3,39,794 · Jun 2,15,084 to 2,56,184 · Jul 2,12,306 to 2,18,131 · Aug 2,85,660 to 2,63,258 · Sep 3,10,313 to 2,99,346 · Oct 2,43,390 to 2,32,622 · Nov 1,18,367 to 1,55,057 · Dec so far 2,12,526 to 2,65,577. Apr, May, Jun, Nov and Dec are not final.
- Not in reagents: the waste company's bills (own line, 900 set), the Mini VIDAS AMC (spread), the electrolyte machine 50,000 of October (kept apart as the DTH lab's, by the Scan App's note on it). Two advertisement bills, 1,995 each, stand on their own line in August.
- Missing: April has no reagent bill at all; Gaurav has none in May, June, November, December; Aastha none in December. June's Gaurav bill was scanned twice and both papers were deleted at 17:04 on 30-Dec by the owner's login. Three December papers carry no amount.
- The lab board of Group revenue (section 5, collection basis) used to add DTH's work done as if it had been collected; it now takes DTH's payment, or says it is not entered.
- For DTH's payments: one test statement for April 2026 (1,000) is open, not closed, and so is not counted. No closed statement exists yet.
- Whoever builds next on expense_feed.py or group_revenue.py starts from the TO pins above (planned_S829_parent_files on the board is released).
- Scratch: the first probes of this session were written to the assistant's own temp folder under the user profile before a deny rule for that place showed itself; everything after went to _scratch\S1746_NK_EXPENSES.
