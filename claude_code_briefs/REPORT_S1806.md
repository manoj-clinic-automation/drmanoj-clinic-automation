# REPORT S1806_NK_DTH_PAID_CASES (NK Pathology, session 829, 02-Jan-2027)

- A DTH paid patient's amount, balance, discount or OPD receipt number that differs from Labmate now reaches the lab staff the same day. If the lab says Labmate is right, the DTH staff answer on their own page.
- A balance can be marked as paid with the hospital's discharge bill, without a receipt number.
- A paid patient who becomes Ayushman or TPA can be changed test by test. What was already paid stays paid unless DTH gave it back.
- The morning list no longer asks for a receipt number the DTH staff already wrote. Live since 11:14 IST, 2 Jan, on Dr Manoj's YES.

For the chat
- lab_collect.py fc5179f0 -> 8a21f8b0; lab_correct.py f335a505 -> d45fe253; lab_dthfix.py bca8767e -> 3575b665. All read back. New column lab_dth_rcv.via.
- walk_s1806 11/11; control: the old files 10 red. walks s1643 30/30, s1801 16/16, s1802 7/7, s1803 10/10, s1804 9/9. Install and undo rehearsed on a copy; pages opened on a copy of the live data as 8 logins.
- Backups: finance.db and lab.db .bak_S1806_20270102_111432, each file .bak_S1806_<old>. clinic-finance restarted; healthz 200; lock released. The first matcher run after it: 'to correct 42', one of them a new OPD receipt difference.
- Not done: no staff phone tested; no DTH entry with an amount had been made when this was written, so the money check has run on made-up entries only.