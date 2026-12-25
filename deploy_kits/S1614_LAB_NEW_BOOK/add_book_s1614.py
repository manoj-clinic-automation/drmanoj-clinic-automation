"""add_book_s1614.py <lab.db> -- his 12:12 'YES': the Lab counter book 8401 - 8500 in lab_book, once (left alone if any book already holds 8401). Prints one line."""
import datetime as dt
import sqlite3
import sys
c = sqlite3.connect(sys.argv[1], timeout=20)
try:
    if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='lab_book'").fetchone():
        print("BOOK no lab_book table - not added (reception adds it from Slip books)")
    elif c.execute("SELECT 1 FROM lab_book WHERE first_no<=8401 AND last_no>=8401").fetchone():
        print("BOOK 8401 already in a book - left as it is")
    else:
        now = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30)))
        c.execute("INSERT INTO lab_book (first_no, last_no, family, since, who, at) VALUES (8401, 8500, 'Lab counter', ?, 'manoj', ?)",
                  (now.date().isoformat(), now.strftime("%Y-%m-%d %H:%M:%S")))
        c.commit()
        print("BOOK Lab counter 8401 to 8500 added")
finally:
    c.close()
