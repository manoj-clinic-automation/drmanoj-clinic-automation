# S1430_TWO_SLIP_BOOKS (the parent, S727, 16-Dec-2026, after its close) -- the Docterz day statement on a day with two slip books (F-2270)
The owner, 21:21: "Today's statement gives lot of slips in the upper part which it never gave."
**What was wrong:** on 15-Dec the OPD slip book ended at 20400 and a new one began at 18401 (Shavez set it at 13:27). The statement read the day as ONE book
from 18401 to 20400 and named about 2,000 numbers as skipped; the new book's slips also stood above the morning's. The first change of book to a lower number.
**Now:** numbers more than 50 apart are two books: a line each ("OPD book" / "OPD new book"), a number is skipped only inside its own book, the book written first
comes first. The page and its PDF both read slip_lookup.py; nothing else changes.
**File:** /root/finance/slip_lookup.py 46e67c65 -> TO_PINS.md5. **Proof:** walk 7/7 with two controls; 72 days of the 16-Dec copy read by both files, only 15-Dec differs.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1430_TWO_SLIP_BOOKS/install_S1430_TWO_SLIP_BOOKS.sh
