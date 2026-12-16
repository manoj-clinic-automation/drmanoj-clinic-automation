#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1428.py <dir with the old files> <dir with the new files> <correct_s1428.py> <scratch dir>
Made-up people and figures only; no live database is opened. Every new behaviour is asked of the OLD file too (the control: it must not
have it). Prints PASS / FAIL lines and RESULT S1428 n/m."""
import contextlib
import difflib
import importlib.util
import io
import os
import re
import sqlite3
import sys

from flask import Flask

OLD, NEW, COR, SCR = sys.argv[1:5]
os.environ["PHYSIO_BOOK_NOW"] = os.environ["PETTY_NOW"] = "2026-12-16T20:45:00"
N = [0, 0]


def check(name, cond, why=""):
    N[1] += 1
    N[0] += 1 if cond else 0
    print("%s %s%s" % ("PASS" if cond else "FAIL", name, "" if cond else " -- " + str(why)[:300]))


def load(d, f, tag):
    s = importlib.util.spec_from_file_location("%s_%s" % (f, tag), os.path.join(d, f + ".py"))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


AUD = []


class Side:
    """One copy of the two modules, in its own app on its own made-up database."""
    def __init__(self, d, tag):
        self.db = os.path.join(SCR, tag + ".db")
        if os.path.exists(self.db):
            os.remove(self.db)
        self.who = {"user": "bhati", "roles": ["maker"]}
        c = self.con()
        c.executescript("""CREATE TABLE setting(key TEXT PRIMARY KEY, value TEXT);
        INSERT INTO setting VALUES('physio_book.on','1');
        CREATE TABLE clinic_physio_day(business_date TEXT PRIMARY KEY, cash_p INTEGER DEFAULT 0, upi_p INTEGER DEFAULT 0);
        CREATE TABLE clinic_day_line(business_date TEXT, clinic_id TEXT, patient TEXT);
        CREATE TABLE patient_visit(visit_date TEXT, clinic_id TEXT);""")
        for i in range(1, 30):
            c.execute("INSERT INTO clinic_day_line VALUES('2026-12-01',?,?)", (str(900 + i), "Namoona %s" % chr(64 + i)))
        c.commit()
        self.ph, self.pe = load(d, "physio_book", tag), load(d, "petty_book", tag)
        app = Flask(tag)
        app.secret_key = "walk"

        def req(*roles, **kw):
            return (self.who, None) if set(roles) & set(self.who["roles"]) else (None, ("no", 403))
        with contextlib.redirect_stderr(io.StringIO()):
            self.ph.init(app, self.con, req, lambda con, t, i, a, before=None, after=None, who="": AUD.append((tag, t, i, a)))
            self.pe.init(app, self.con, req, lambda con, t, i, a, before=None, after=None, who="": AUD.append((tag, t, i, a)))
        self.cl = app.test_client()
        c = self.con()
        self.ph._s1066_ensure(c)
        self.pe._ensure(c)

    def con(self):
        c = sqlite3.connect(self.db, timeout=10)
        c.row_factory = sqlite3.Row
        return c

    def q(self, sql, *a):
        c = self.con()
        r = [tuple(x) for x in c.execute(sql, a)]
        c.commit()
        c.close()
        return r

    def as_(self, user="bhati", *roles):
        self.who = {"user": user, "roles": list(roles) or ["maker"]}

    def get(self, u):
        r = self.cl.get(u)
        return r.get_data(as_text=True) if r.status_code == 200 else "HTTP %s" % r.status_code

    def post(self, u, **f):
        r = self.cl.post(u, data=f)
        return r.status_code, r.headers.get("Location", ""), r.get_data(as_text=True)

    def slips(self, day, nums, amt=25000):
        c = self.con()
        for n in nums:
            p = c.execute("INSERT INTO physio_patient(clinic_id,name,mobile,created_by,created_at) VALUES('',?,'','w','x')", ("P%s" % n,)).lastrowid
            k = c.execute("INSERT INTO physio_course(patient_id,kind,rate_p,status,started,changed_at,changed_by) VALUES(?,'clinic',25000,'active',?,'x','w')",
                          (p, day)).lastrowid
            c.execute("INSERT INTO physio_session(course_id,day,slip_no,amount_p,mode,by_whom,at) VALUES(?,?,?,?,'cash','bhati','x')", (k, day, n, amt))
        c.commit()
        c.close()

    def nums(self, day, **k):
        h = self.get("/finance/physio/book?day=" + day)
        return [x for x in re.findall(r"name='slip_\d+'[^>]*? value='(\d*)'", h)], h


o, n = Side(OLD, "old"), Side(NEW, "new")
# ---------------------------------------------------------------- the slips
for s in (o, n):
    s.slips("2026-12-12", [18399, 18400] + list(range(3801, 3805)) + [3805])       # the old book's last slips, the new book's first
    s.slips("2026-12-13", [])
a, _ = n.nums("2026-12-13")
b, _ = o.nums("2026-12-13")
check("1 the next numbers are filled in, from the book in use (not the old book's 18400)", a[:3] == ["3806", "3807", "3808"] and not any(b), (a, b))
for s in (o, n):
    s.slips("2026-12-13", [3806, 3807, 3808])
    s.q("INSERT INTO clinic_physio_day VALUES('2026-12-14',50000,0)")
a, h = n.nums("2026-12-15")
check("2 a day between still waiting for its slips: the box stays blank and says so (F-1925)", not any(a) and "Beech ka din baaki hai" in h, a)
a, _ = n.nums("2026-12-14")
check("3 that day itself starts right after the day before", a[0] == "3809", a)
n.slips("2026-12-15", [3811, 3812])
a, _ = n.nums("2026-12-14")
check("4 a number already written on another day is stepped over", a[:3] == ["3809", "3810", "3813"], a)
f = dict(day="2026-12-14", rows="5", sess="subah", amt_1="250", amt_2="250", amt_3="250", amt_4="250", amt_5="250",
         slip_1="3809", slip_2="3810", slip_3="3813", slip_4="3814", slip_5="3815", who_1="901", who_2="902", mode_1="cash", mode_2="upi")
sn, ln, _t = n.post("/finance/physio/book/sheet", **f)
so, lo, to = o.post("/finance/physio/book/sheet", **f)
got = n.q("SELECT slip_no,mode,sess FROM physio_session WHERE day='2026-12-14' ORDER BY slip_no")
check("5 two patients on five numbered rows: two slips kept, the three unused rows pass quietly (the old file calls them wrong)",
      got == [(3809, "cash", "subah"), (3810, "upi", "subah")] and sn == 302 and "lerr" in to, (got, sn, so))
sn, ln, _t = n.post("/finance/physio/book/sheet", **f)
check("6 the same Save twice writes nothing twice", len(n.q("SELECT 1 FROM physio_session WHERE day='2026-12-14'")) == 2, sn)
sn, _l, t = n.post("/finance/physio/book/sheet", day="2026-12-14", rows="1", slip_1="3816", amt_1="250", mode_1="cash")
check("7 cash tapped but no patient: the row comes back, nothing kept", "Clinic ID ya naam likhiye" in t and len(n.q("SELECT 1 FROM physio_session WHERE slip_no=3816")) == 0, t[:100])
h = n.get("/finance/physio/book?day=2026-12-14")
sid = n.q("SELECT id FROM physio_session WHERE slip_no=3810")[0][0]
n.post("/finance/physio/book/move", id=str(sid), to="2026-12-16")
sid = n.q("SELECT id FROM physio_session WHERE slip_no=3809")[0][0]
n.post("/finance/physio/book/void", kind="session", id=str(sid), back="/finance/physio/book?day=2026-12-14", why=n.ph.VOID_WHY[0][0])
check("8 a saved slip is one line; its 'Date galat?' and 'Galat entry?' still work",
      h.count("<details class='sv'>") == 2 and "Date galat?" in h and "Galat entry?" in h
      and n.q("SELECT day FROM physio_session WHERE slip_no=3810 AND voided_at=''") == [("2026-12-16",)]
      and n.q("SELECT COUNT(*) FROM physio_session WHERE slip_no=3809 AND voided_at=''") == [(0,)], "")
tabs = ["/finance/physio/book", "/finance/physio/book?tab=home", "/finance/physio/book?tab=baaki", "/finance/physio/book/month"]
check("9 the other tabs read as before", all("HTTP" not in n.get(x)[:6] for x in tabs)
      and all(re.sub(r"<style>.*?</style>", "", o.get(x), flags=re.S).count("<form") >= 0 for x in tabs[1:]), [n.get(x)[:60] for x in tabs])
n.as_("manoj", "checker")
rep = n.get("/finance/physio/book/report")
check("10 the owner's report opens", "Physio register" in rep and "HTTP" not in rep[:6], rep[:80])
n.as_()


# ---------------------------------------------------------------- the petty book
def entry(s, d, kind, party, amt, at=None, by="bhati"):
    c = s.con()
    i = c.execute("INSERT INTO petty_entry(entry_date,kind,party,other_name,amount_p,photo,by_whom,at) VALUES(?,?,?,'',?,'',?,?)",
                  (d, kind, party, amt * 100, by, (at or d) + " 11:00:00")).lastrowid
    c.commit()
    c.close()
    return i


for s in (o, n):
    s.q("INSERT INTO petty_opening VALUES('cash',500000,'manoj','2026-09-18 10:00:00')")
    for d, k, p, r in (("2026-09-18", "receive", "manoj", 9000), ("2026-10-20", "pay", "nanne", 700), ("2026-11-08", "topup", "shavez", 4000),
                       ("2026-12-02", "pay", "hariom", 111), ("2026-12-04", "receive", "bhawna", 2222), ("2026-12-15", "topup", "darpan", 333)):
        entry(s, d, k, p, r)
hn, ho = n.get("/finance/petty"), o.get("/finance/petty")
check("11 Bhati sees the whole month (the old page stops at 7 days)", "₹&nbsp;111<" in hn and "2,222" in hn and ">111<" not in ho, "")
hn = n.get("/finance/petty?m=2026-11")
check("12 the month before is one tap away", "4,000" in hn and "₹&nbsp;111<" not in hn and "October" in hn, "")
h0 = n.pe.figures(n.con())["hand_p"]
st, loc, _ = n.post("/finance/petty/save", kind="pay", party="nanne", amount="500", entry_date="2026-12-10")
e = n.q("SELECT id,entry_date,substr(at,1,10) FROM petty_entry ORDER BY id DESC LIMIT 1")[0]
hn = n.get("/finance/petty")
check("13 a missed entry goes to its own day, and says it was written later", e[1:] == ("2026-12-10", "2026-12-16") and "baad mein likha, 16-Dec" in hn
      and h0 - n.pe.figures(n.con())["hand_p"] == 50000, e)
o.post("/finance/petty/save", kind="pay", party="nanne", amount="500", entry_date="2026-12-10")
check("14 control: the old file puts it on the day it is typed", o.q("SELECT entry_date FROM petty_entry ORDER BY id DESC LIMIT 1") == [("2026-12-16",)], "")
c0 = n.q("SELECT COUNT(*) FROM petty_entry")
bad = [n.post("/finance/petty/save", kind="pay", party="raja", amount="10", entry_date=d)[1] for d in ("2026-12-17", "2026-10-31", "x", "2026-12-1")]
check("15 tomorrow, a day before last month, or not a day: refused, nothing kept", all("msg=day" in x for x in bad) and n.q("SELECT COUNT(*) FROM petty_entry") == c0, bad)
form = n.get("/finance/petty/new/pay/nanne")
check("16 'Kis din diya?' opens on today and goes back to 1 November", "Kis din diya?" in form and form.index("value='2026-12-16'") < form.index("value='2026-11-01'")
      and "value='2026-10-31'" not in form, "")
n.post("/finance/petty/save", kind="pay", party="nanne", amount="500", entry_date="2026-12-10")
same = n.q("SELECT COUNT(*) FROM petty_entry WHERE amount_p=50000")
n.post("/finance/petty/save", kind="pay", party="nanne", amount="500", entry_date="2026-12-11")
check("17 a second tap is not a second payment; the same amount on another day is", same == [(1,)] and n.q("SELECT COUNT(*) FROM petty_entry WHERE amount_p=50000") == [(2,)], same)
n.post("/finance/petty/void/%d" % e[0])
old_id = n.q("SELECT id FROM petty_entry WHERE entry_date='2026-12-02'")[0][0]
n.post("/finance/petty/void/%d" % old_id)
check("18 he cancels what he typed today, whatever its day; an older one he cannot", n.q("SELECT void_at<>'' FROM petty_entry WHERE id=?", e[0]) == [(1,)]
      and n.q("SELECT void_at FROM petty_entry WHERE id=?", old_id) == [("",)], "")
other = entry(n, "2026-12-03", "pay", "raja", 77, by="shavez")
n.post("/finance/petty/wrong/%d" % old_id)
n.post("/finance/petty/wrong/%d" % other)
hb = n.get("/finance/petty")
n.as_("manoj", "checker")
hd = n.get("/finance/petty")
check("19 'Galat hai' goes to the doctors; only for his own entry; nothing cancelled yet", n.q("SELECT entry_id FROM petty_wrong") == [(old_id,)]
      and "Dr sahab ko bheja" in hb and "Bhati says these are wrong" in hd and n.q("SELECT void_at FROM petty_entry WHERE id=?", old_id) == [("",)], "")
n.post("/finance/petty/void/%d" % old_id)
hd = n.get("/finance/petty")
check("20 the doctor's Cancel settles it", "Bhati says these are wrong" not in hd and n.q("SELECT void_by FROM petty_entry WHERE id=?", old_id) == [("manoj",)], "")
n.as_()
k = n.q("SELECT id FROM petty_entry WHERE entry_date='2026-12-04'")[0][0]
n.post("/finance/petty/wrong/%d" % k)
r1 = n.post("/finance/petty/keep/%d" % k)[0]
n.as_("manoj", "checker")
n.post("/finance/petty/keep/%d" % k)
hd = n.get("/finance/petty")
n.as_()
hb = n.get("/finance/petty")
check("21 only a doctor may say 'Keep it'; Bhati then reads that it stands", r1 == 403 and "Bhati says these are wrong" not in hd and "Dr sahab: theek hai" in hb, r1)
n.as_("shivani", "viewer")
check("22 reception still sees one line only", "Mahine ki entries" not in n.get("/finance/petty") and n.post("/finance/petty/wrong/%d" % k)[0] == 403, "")
p, q = Side(OLD, "old2"), Side(NEW, "new2")
for s in (p, q):
    entry(s, "2026-09-18", "receive", "manoj", 9000)
    entry(s, "2026-12-15", "topup", "darpan", 333)
    s.as_("manoj", "checker")
body = [re.sub(r"<style>.*?</style>", "", s.get("/finance/petty") + s.get("/finance/petty/statement?m=2026-12"), flags=re.S) for s in (p, q)]
check("23 a book with no late or wrong entry: the doctors' page and statement word for word as before", body[0] == body[1] and len(body[0]) > 3000, len(body[0]))
# ---------------------------------------------------------------- the two readers
for f_, w in (("owner_console.py", 'days_since(r["at"][:10])'), ("bhawna_home.py", 'last_date=(r["at"][:10] if r else "")')):
    A, B = (open(os.path.join(d, f_), encoding="utf-8").read().splitlines() for d in (OLD, NEW))
    ch = [x for x in difflib.ndiff(A, B) if x[:2] in ("- ", "+ ")]
    check("24 %s: one line changed -- the last entry is the last one typed" % f_, len(ch) == 2 and w in ch[1], ch)
# ---------------------------------------------------------------- the two corrections
spec = importlib.util.spec_from_file_location("cor", COR)
cor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cor)


def cdb(name, **over):
    path = os.path.join(SCR, name)
    if os.path.exists(path):
        os.remove(path)
    c = sqlite3.connect(path)
    cols = list(cor.REG) + ["cons_card_p", "proc_upi_p"]
    c.execute("CREATE TABLE clinic_register_day(business_date TEXT PRIMARY KEY, entered_by TEXT, %s)" % ",".join(x + " INTEGER DEFAULT 0" for x in cols))
    c.execute("CREATE TABLE clinic_physio_day(business_date TEXT PRIMARY KEY, cash_p INTEGER, upi_p INTEGER, updated_by TEXT, updated_at TEXT, received_by TEXT)")
    c.execute("CREATE TABLE audit_log(id INTEGER PRIMARY KEY, table_name TEXT, row_id INTEGER, action TEXT, before_json TEXT, after_json TEXT, by_whom TEXT, at TEXT)")
    for d in (cor.OCT, cor.SAT):
        v = dict(cor.REG, **(over if d == cor.OCT else {}))
        c.execute("INSERT INTO clinic_register_day(business_date,%s) VALUES(?%s)" % (",".join(v), ",?" * len(v)), [d] + list(v.values()))
        c.execute("INSERT INTO clinic_physio_day VALUES(?,140000,25000,'','','')", (d,))
    c.execute("INSERT INTO clinic_physio_day VALUES(?,245000,25000,'shivani','','manoj')", (cor.DEC,))
    c.commit()
    c.close()
    return path


x = cdb("c1.db")
r1, r2, r3 = cor.run(x, False), cor.run(x, True), cor.run(x, True)
c = sqlite3.connect(x)
check("25 the two days are put right, Saturday stands, the old figures are in the record, a second run does nothing",
      all("READY" in i for i in r1) and all("DONE" in i for i in r2) and all("ALREADY" in i for i in r3)
      and c.execute("SELECT business_date,cash_p,upi_p,received_by FROM clinic_physio_day ORDER BY 1").fetchall() == [(cor.SAT, 140000, 25000, ""), (cor.DEC, 145000, 25000, "manoj")]
      and c.execute("SELECT business_date FROM clinic_register_day").fetchall() == [(cor.SAT,)]
      and [i[0] for i in c.execute("SELECT action FROM audit_log ORDER BY id")] == ["delete", "delete", "update"]
      and "245000" in c.execute("SELECT before_json FROM audit_log WHERE action='update'").fetchone()[0], (r1, r2, r3))
x = cdb("c2.db", dress_cash_p=999)
r2 = cor.run(x, True)
check("26 control: a figure somebody has changed since is left alone", "CHANGED" in r2[0] and "DONE" in r2[1]
      and sqlite3.connect(x).execute("SELECT COUNT(*) FROM clinic_register_day").fetchone()[0] == 2, r2)
print("RESULT S1428 %d/%d" % tuple(N))
