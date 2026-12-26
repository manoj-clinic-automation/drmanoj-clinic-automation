# S1646_STATIONERY_NUMBERS_RIGHT — kit 2 of S780's stationery review: the numbers right

**Scan App session 784, 26-Dec-2026.** The Scan App's own files. Install: `publish S1646` (phone), or after the double-click of
`D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat` one server line:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1646_STATIONERY_NUMBERS_RIGHT/install_S1646_STATIONERY_NUMBERS_RIGHT.sh`

| file | from | to |
|---|---|---|
| `/root/assetapp/stk_books.py` | — (new) | see SUMS.md5 |
| `/root/assetapp/stk_numbers.py` | `197bdc0a` | written once (S1625 + S1626 + S1628 + S1629 + S1630 + S1634's line: six patches, read whole) |
| `/root/assetapp/stk_give.py` | `e600fe5b` | B3, B4, B13 |
| `/root/assetapp/stk_history.py` | `946268e2` | B3, B4, B14, B15, the switch |
| `/root/assetapp/stk_counts.py` | `55180949` | one guarded line at the end of `mount()`: mounts stk_books last |
| `/root/assetapp/assets.db` | — | the data step, once: 'Receipt book — Clinic' retired; table `stk_s1646_undo` |

`stationery.py daae6711` stays (its functions are re-bound at the mount, the file untouched). The parent's `/root/finance/finance.db`
is read READ ONLY (tables slip, slip_book, slip_book_log, physio_session) exactly as stationery's S1214 reader already does; NK's
`/root/labdata/lab.db` READ ONLY as S1630 (planned_S768_labdb_ro).

**What changes on his pages** (S780_STATIONERY_REVIEW part 2.2):
N0 / F-2447 (the parent's F-2370) the OPD and X-ray "in use" is read inside the book the slip desk has open — S1644's
`slip_book.book_id` — so the OPD row says No. 18526 in use and 18402–18800 is the book in use (274 left), not "No. 20400 / 20001–
20400"; the old run's prints drop out as finished; a print's numbers are matched to the desk's books (the newest print made before
the book began) · B2 / F-2452 a voided slip is never "used" (the 30-day count too) · B11 Physio's spare book counted from Bhati's
register · B5=C5 the Booking slip's and NK receipt book's books left reach Remaining / "lasts" / low — so the order list, the home
tile's "to order" and the console see them (the one page keeps its own words) · A5=B1 / F-2451 a re-save keeps a line's numbers
(its tie moves to the new line); a numbered line taken off a paper, or a paper taken out of Stationery, lets its own prints go —
refused while a book of them is given out · A10=B8 voiding a print lets its line ask again and voids the books given from it ·
B3+B6 a print marked "used" is never a book left or offered; a new print below the number in use is "spare" · B4 the NK receipt
books counted as used are the untied prints below the lowest tied one (the tie, not the once-written setting) · A6 a line asks
by its paper's first sort, not the paper's date · B7 a line counted in pieces ("Booking slip 1000") is 1,000 numbers, and a long
range is not pre-filled · B13 one live book per first number · B14 no 1970 line in the Booking slip's history; the NK receipt
facts follow the giving switch · B15 'No numbers on these' has an Undo on the owner's numbers card (30 days) · A9=B12 an order
typed "2 books" closes when they come · B9 the numbers card in English for every login · his word 07:07: 'Receipt book —
Clinic' retired (not used).

**Proof:** walk_s1646 39/39 on the real app (made-up assets.db, a made-up finance.db of S1644's shape: two books in one series,
the recycled range, a voided slip above the number in use; a made-up NK lab.db); control (live files) 34 red; 14/14 mutants red;
walk_s1642 42/42 on the new files; walk_s1633 and walk_s1634 = live; walk_s1625 / walk_s1630 (lines sorted on their own day) and
walk_s1635 differ from live only by design: the version names, B9 (English, not Devanagari), and B4 (S1635's once-written start
number gives way to the tie). The real 26-Dec finance.db copy, keyed by S1644's own `book_key` in the device VM (removed after):
OPD in use 20400 -> 18526, X-ray 1807. Installer rehearsed on a made-up root (see the close report).
The installer prints, read only on a copy of the live database and the live finance.db, the OPD / X-ray rows old -> new and what
the data step will do, before anything is written.

**Undo:** `bash /root/deploy/repo/deploy_kits/S1646_STATIONERY_NUMBERS_RIGHT/undo_s1646.sh` (data step put back from
`stk_s1646_undo`, the four files back, stk_books set aside, restart).

check: none — every change is a rule of an existing figure, proven by the walk; the doctor's errors check sees the pages (the
new door `/stationery/numbers/undo` is POST only).
NOT in this kit: kit 3 (sets and words: F-2449, F-2453, C9–C12, C15, A7, A8, C17 — B9 rode here as the numbers card is this file).
