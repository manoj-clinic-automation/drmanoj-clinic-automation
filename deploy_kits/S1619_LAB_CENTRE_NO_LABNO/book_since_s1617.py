"""book_since_s1617.py <lab.db> -- the S770 ask: the Lab counter book 8401 - 8500 counts from 24-Dec (its first slips 8401 - 8404 were
written that day; S1614 put it in on 25-Dec). Moves its start date 2026-12-25 -> 2026-12-24, once; a book of any other date is left
alone. Only the Slip books page's 'used' count reads this date. Prints one line."""
import sqlite3
import sys
c = sqlite3.connect(sys.argv[1], timeout=20)
try:
    if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='lab_book'").fetchone():
        print("BOOK no lab_book table - nothing changed")
    else:
        n = c.execute("UPDATE lab_book SET since='2026-12-24' WHERE first_no=8401 AND last_no=8500 AND family='Lab counter'"
                      " AND since='2026-12-25'").rowcount
        c.commit()
        r = c.execute("SELECT since FROM lab_book WHERE first_no=8401 AND last_no=8500 AND family='Lab counter'").fetchone()
        if n:
            print("BOOK Lab counter 8401 to 8500 now counts from 24-Dec (8401 - 8404 included)")
        elif r and r[0] == "2026-12-24":
            print("BOOK Lab counter 8401 to 8500 already counts from 24-Dec - left as it is")
        else:
            print("BOOK the Lab counter book 8401 to 8500 is %s - left as it is" % ("from %s" % r[0] if r else "not there"))
finally:
    c.close()
