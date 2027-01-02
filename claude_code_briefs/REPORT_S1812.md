# REPORT S1812_NK_LAB_LIST_SETTLED (NK Pathology, session 829, 02-Jan-2027)

- 18 lines of the lab's list 'Correct in Labmate' were closed once, on Dr Manoj's word: 14 booking slip numbers blank in Labmate, 3 October IPD numbers, 1 DTH receipt typed short. 24 lines are left.
- A blank booking slip number is listed from now on exactly as before.
- A closed line comes back by itself if a figure on either side changes. Labmate was not written.

For the chat
- lab_correct.py d45fe253 -> 12ae7317. New table lab_fix_settled (17 rows); reception's entry of 23-Dec has the full receipt number, the old one stays in its events.
- walk_s1812 5/5; control: the old file 3 red. walk_s1643 30/30, walk_s1803 10/10, walk_s1806 11/11. Install and undo rehearsed on a copy of the live data: 24 left there too.
- Backups: finance.db and lab.db .bak_S1812_<stamp>, lab_correct.py .bak_S1812_d45fe253. clinic-finance restarted.