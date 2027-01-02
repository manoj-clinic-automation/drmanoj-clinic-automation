# REPORT S1803_NK_DTH_CREDIT_FLOW (NK Pathology, session 829, 02-Jan-2027)

- The lab's list 'Correct in Labmate' now also shows a DTH sample billed under another company, or without a bill after 3 hours. A line closes by itself once Labmate is corrected.
- The DTH entry asks once when an IPD changes from paid to Ayushman or TPA, or back.
- The DTH discharge tab lists the Ayushman / TPA patients whose discharge is not entered. Live since 10:50 IST, 2 Jan, on Dr Manoj's "All ok, proceed".

For the chat
- lab_dthfix.py new bca8767e; lab_collect.py 0ec4b09e -> fc5179f0; lab_correct.py af3dcfad -> f335a505; lab_dthdis.py ea099f40 -> 5ba3fee4. All read back.
- walk_s1803 10/10; control: the old files 8 red. walk_s1643 30/30, walk_s1801 16/16, walk_s1802 7/7, walk_s1804 9/9. Install and undo rehearsed on a copy; pages opened on a copy of the live data as 8 logins.
- Backups: finance.db and lab.db .bak_S1803_20270102_104958, each file .bak_S1803_<old>. clinic-finance restarted; healthz 200; lock released.
- Found and put right: since 19-Dec the matcher's cron had not kept the lab's list (flask hidden from python -I); it was fresh only when a page was opened. After the install the log says 'to correct 41'.
- First lines live: 6 of another company, 4 without a bill.
- Not done: no staff phone tested.