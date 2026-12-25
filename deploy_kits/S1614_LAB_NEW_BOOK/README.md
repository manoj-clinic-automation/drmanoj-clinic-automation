# S1614_LAB_NEW_BOOK (NK Pathology, session 770, 25-Dec-2026)

His 12:05 ("How to add a new slip book in the system reception app. It did not get added.") and 12:12 "YES". The app took a new book only when its first
number lay in a known range (Dr Bhatia 7500s, DTH OPD 7700s, Dr Mehta 7900s, Dr Anju 8000-8199, Lab counter 8200s, Dr Renuka 8300s); the new Lab counter
book starts at 8401, so it was refused and its slips (8401 - 8404 on 24-Dec) counted as plain 'Lab'.
- `/root/finance/lab_journey_web.py` 82b7fe96 -> TO: reception's Slip books (`/finance/lab/r/books`) gains "किसकी बुक" (auto first, then each slip book;
  never an admission book); a number the app knows names itself, a new number needs the pick; a book entered twice is refused. `new_book_family`, `book_choices`.
- `/root/finance/lab_bhawna_more.py` 1c9db1bd -> TO: Dr Bhawna's slip books (`/finance/lab/b/slips`) the same, in English.
- `add_book_s1614.py`: the Lab counter book 8401 - 8500 into lab.db `lab_book`, once (left alone if a book already holds 8401).
Undo: `bash /root/deploy/repo/deploy_kits/S1614_LAB_NEW_BOOK/undo_s1614.sh` (the book stays).
Proof: walk_s1614 81/81 (walk_s1612's 78 kept + N43-N45), control (the old files) 3 red, mut_s1614 7/7 red; installer rehearsed on a made-up root.
