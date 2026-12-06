#!/usr/bin/env python3
"""walk_s1135.py -- S1135_PHYSIO_SAVE_GOOD's walk. Usage: walk_s1135.py <dir holding physio_book.py> <database to copy> <scratch dir>
Runs the real physio_book module in a test Flask app on a COPY of the database (the live one is never opened for writing), as a
maker login 'bhati', and posts day sheets through the real door /finance/physio/book/sheet. Sets its own scene on the copy: the
register switched on, the test day clear of slips, a fresh slip-number range (F-2024). Prints one line per check and RESULT n/m."""
import importlib.util
import os
import re
import shutil
import sqlite3
import sys
import datetime as dt

code, src, scr = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(scr, exist_ok=True)
db = os.path.join(scr, "walk.db")
shutil.copyfile(src, db)
for x in ("-wal", "-shm"):
    if os.path.exists(src + x):
        shutil.copyfile(src + x, db + x)
spec = importlib.util.spec_from_file_location("physio_book_walk", os.path.join(code, "physio_book.py"))
pb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pb)
from flask import Flask  # noqa: E402

AUD = []


def con_get():
    c = sqlite3.connect(db, timeout=10)
    c.row_factory = sqlite3.Row
    return c


DENY = []


def req(*roles, unit=None):
    if DENY:
        return None, ("not permitted", 403)
    return {"user": "bhati", "roles": ["maker"]}, None


def aud(con, table, row_id, action, before, after, who):
    AUD.append((table, action))


app = Flask("walk")
app.secret_key = "walk"
pb.init(app, con_get, req, aud)
cl = app.test_client()
c0 = con_get()
pb._ensure(c0)
pb._s1066_ensure(c0)
c0.execute("INSERT OR REPLACE INTO setting (key, value) VALUES (?, ?)", (pb.ON_KEY, "1"))
c0.commit()
days = [d for d in pb._days_back(c0, None)]
DAY = sorted(days)[-2] if len(days) > 1 else days[0]
c0.execute("DELETE FROM physio_session WHERE day=?", (DAY,))
c0.commit()
BASE = 900000 + int(dt.datetime.now().strftime("%H%M%S")) % 90000
ids = [r[0] for r in c0.execute("SELECT clinic_id FROM physio_patient WHERE clinic_id<>'' ORDER BY id LIMIT 3")]
used = c0.execute("SELECT slip_no FROM physio_session WHERE voided_at='' AND slip_no IS NOT NULL ORDER BY slip_no LIMIT 1").fetchone()
OK, ALL = 0, 0


def check(name, cond, why=""):
    global OK, ALL
    ALL += 1
    OK += 1 if cond else 0
    print("%s %s %s" % ("PASS" if cond else "FAIL", name, why))


def n_day():
    return con_get().execute("SELECT COUNT(*) FROM physio_session WHERE day=? AND voided_at=''", (DAY,)).fetchone()[0]


def post(lines, sess="subah"):
    d = {"day": DAY, "rows": str(len(lines)), "sess": sess}
    for i, (s, w, a, m) in enumerate(lines, 1):
        d.update({"slip_%d" % i: s, "who_%d" % i: w, "amt_%d" % i: a, "mode_%d" % i: m})
    return cl.post("/finance/physio/book/sheet", data=d)


def lines_on(page):
    return len(re.findall(r"name='slip_\d+'", page))


print("scene: day %s . slips from %d . patients %s . the switch on" % (DAY, BASE, ", ".join("..." + str(x)[-2:] for x in ids)))
check("W00 the scene", len(ids) >= 2 and used is not None, "need 2 patients with an ID and one used slip number")
# W01 two good, one wrong (a name with no mobile)
b, a0 = BASE, len(AUD)
r = post([(str(b), ids[0], "250", "cash"), (str(b + 1), "Zqxw Unknownname", "250", "cash"), (str(b + 2), ids[1], "200", "upi")])
p = r.get_data(as_text=True)
check("W01 good lines kept when one is wrong", n_day() == 2, "saved %d" % n_day())
check("W02 the page says how many were saved", r.status_code == 200 and "✓ 2 slip save ho gayi" in p)
check("W03 only the wrong line comes back", lines_on(p) == 1 and "Zqxw Unknownname" in p and str(b + 1) in p, "lines %d" % lines_on(p))
check("W04 its reason is shown", "Naya patient: naam ke saath mobile likhiye" in p)
check("W05 the saved two are audited", sum(1 for x in AUD[a0:] if x == ("physio_session", "insert")) == 2)
# W06 fix the wrong line and save again
r = post([(str(b + 1), ids[0], "250", "cash")])
check("W06 the fixed line saves; back to the day", r.status_code in (302, 303) and n_day() == 3, "status %s saved %d" % (r.status_code, n_day()))
# W07 all good -> as before: a redirect
r = post([(str(b + 3), ids[0], "250", "upi"), (str(b + 4), ids[1], "250", "cash")])
check("W07 an all-good sheet saves and goes back", r.status_code in (302, 303) and n_day() == 5)
# W08 all wrong -> nothing kept, the old words
r = post([(str(b + 5), "Qqq Nobody", "250", "cash"), ("x", ids[0], "250", "cash")])
p = r.get_data(as_text=True)
check("W08 an all-wrong sheet keeps nothing", n_day() == 5 and "kuch bhi save nahi hua" in p and lines_on(p) == 2)
# W09 a number already used + the same number twice on the sheet
r = post([(str(used[0]), ids[0], "250", "cash"), (str(b + 6), ids[0], "250", "cash"), (str(b + 6), ids[1], "250", "cash")])
p = r.get_data(as_text=True)
check("W09 used / twice: the good one saved, two come back", n_day() == 6 and lines_on(p) == 2 and "pehle se likha hai" in p
      and "do baar hai" in p, "saved %d lines %d" % (n_day(), lines_on(p)))
# W10 a bad amount and no cash/upi
r = post([(str(b + 7), ids[0], "", "cash"), (str(b + 8), ids[1], "250", ""), (str(b + 9), ids[1], "300", "upi")])
p = r.get_data(as_text=True)
check("W10 amount / mode: good saved, two back", n_day() == 7 and lines_on(p) == 2 and "Amount sahi likhiye" in p and "Cash ya UPI" in p)
# W11 the session cookie still set on a part save
r = post([(str(b + 10), ids[0], "250", "cash"), (str(b + 11), "Zz Nomob", "250", "cash")], sess="shaam")
check("W11 Subah/Shaam remembered on a part save", "s1066" in (r.headers.get("Set-Cookie") or "").lower() or pb.S1066_SESS_COOKIE in (r.headers.get("Set-Cookie") or ""))
# W12 a day not allowed
r = cl.post("/finance/physio/book/sheet", data={"day": "2001-01-01", "rows": "1", "slip_1": str(b + 12), "who_1": ids[0], "amt_1": "250", "mode_1": "cash"})
check("W12 a day outside the list is refused", r.status_code in (302, 303) and "err=day" in (r.headers.get("Location") or ""))
# W13 an empty sheet
r = post([("", "", "250", "")])
check("W13 an empty sheet asks for a slip", "Kam se kam ek slip likhiye" in r.get_data(as_text=True))
# W14 the rows saved carry the day, the session, bhati
rows = list(con_get().execute("SELECT sess, by_whom FROM physio_session WHERE day=? AND voided_at=''", (DAY,)))
check("W14 every saved row is bhati's, on that day", rows and all(x["by_whom"] == "bhati" for x in rows))
# W15 the same sheet posted twice (a reload): the kept lines are not saved again, not called errors
pre = n_day()
lst = [(str(b + 20), ids[0], "250", "cash"), (str(b + 21), "Zz Nomob Two", "250", "cash")]
post(lst)
mid = n_day()
r = post(lst)
p = r.get_data(as_text=True)
check("W15 a reload saves nothing twice; only the wrong line back", mid == pre + 1 and n_day() == mid and lines_on(p) == 1
      and "pehle se save thi" not in p and "pehle se likha hai" not in p, "pre %d mid %d now %d lines %d" % (pre, mid, n_day(), lines_on(p)))
r = post([(str(b + 20), ids[0], "250", "cash")])
check("W16 a reload of an all-kept sheet goes back quietly", r.status_code in (302, 303) and n_day() == mid)
r = post([(str(b + 20), ids[0], "300", "cash")])
check("W17 the same number with another amount is still 'used'", "pehle se likha hai" in r.get_data(as_text=True) and n_day() == mid)
DENY.append(1)
r = post([(str(b + 30), ids[0], "250", "cash")])
check("W18 a login without the register is refused, nothing saved", r.status_code == 403 and n_day() == mid, "status %s" % r.status_code)
DENY.clear()
print("RESULT %s %d/%d" % (os.path.basename(code.rstrip("/")), OK, ALL))
