# REPORT S1809_NK_DTH_EXCEL (NK Pathology, session 829, 02-Jan-2027)

- The DTH payments page has a box 'Monthly DTH Excel' with a button for each finished month from December 2026. Only Dr Manoj's login sees it and can download the file.
- Each sample is what the DTH staff entered, else reception, else Labmate; the last sheet, TO CHECK, lists what does not agree.
- December: paid 71 bills Rs 88,100; Ayushman/TPA 36 bills Rs 34,050; 45 discharges; 15 lines to check.

For the chat
- lab_dthxl.py new 78b36ee2; lab_dthpay.py 0d38a5e6 -> 7dff2be8. Read only: the file is made at the tap and kept nowhere.
- walk_s1809 7/7; control: the old files 7 red. walk_s1643 30/30 as before. Install and undo rehearsed on a copy.
- Backups: finance.db and lab.db .bak_S1809_<stamp>, lab_dthpay.py .bak_S1809_0d38a5e6. clinic-finance restarted.
- Not done: the live button was not tapped with Dr Manoj's login; the same code was run on the live data, read only.