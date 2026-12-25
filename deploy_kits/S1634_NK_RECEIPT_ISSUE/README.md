# S1634_NK_RECEIPT_ISSUE — the Scan App, session 778, 25-Dec-2026

**What it does.** His word 21:46 (F-2439: the NK receipt book is "issued") and "Ok final build" 22:26 on the mock-up
(https://claude.ai/artifact/LD8NphGgkXp6KxqeV9ywJW, the board "NK receipt book — give a book"). On Stationery diya (and his
Stationery page) the **Receipt book — NK** row in Numbered books gets one button, **Give next book to NK: 10301 – 10400**: one tap
gives the next unused printed book, lowest number first, to NK Pathology (no second confirm; the server checks that the book
offered is still the next one). "Saved." with Undo shows until the page is left; the giver may undo the same day, Dr Manoj
any time (Void on his page). The row reads "N books left" and "Old book still in use at NK" until the first new book is given,
then "With NK now: <range> (given dd-mm)". Every book given is a line of the item's history. Also: the history panel is in
simple English for every login (his rule of 15-Dec-2026, Shavez's screens included).

**Comes OFF.** The switch **Stationery: give NK receipt books one by one** (`stationery.give_books`) is on his Switches card.
OFF = the page exactly as before, both doors 403.

**Files.** NEW `/root/assetapp/stk_give.py` · `/root/assetapp/stk_history.py` c4d58065 → bec4501c · `/root/assetapp/stk_numbers.py`
8bae7a3b → 197bdc0a (one more guarded mount line). `stationery.py` 7cc31178 untouched. Table `stk_book_issue` in assets.db.
Needs S1633 installed.

**Install.** Phone: `publish S1634_NK_RECEIPT_ISSUE`. PC fallback, after the double-click of PUBLISH_ALL.bat, on the server:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1634_NK_RECEIPT_ISSUE/install_S1634_NK_RECEIPT_ISSUE.sh`

**Undo.** `bash /root/deploy/repo/deploy_kits/S1634_NK_RECEIPT_ISSUE/undo_s1634.sh` (the two files back from `.bak_S1634_*`,
stk_give.py set aside; the books given stay recorded in stk_book_issue).

**Proof.** walk_s1634 72/72 (S1633's 43 + 29) on the real app with made-up data; the control (S1633's live files) 8 red;
7 of 7 mutants red; the button's script in jsdom 12/12; walk_s1633 on the new files red only where S1634 changes it by design
(its version name, Shavez's Hinglish x2); S1625–S1630 walks as on the live files; the installer rehearsed on a made-up root.
check: the give door (POST /stationery/books/give answers; 404 = fell off); a book given twice is impossible by the 409.
