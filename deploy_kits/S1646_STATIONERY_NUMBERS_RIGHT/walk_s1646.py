#!/usr/bin/env python3
"""walk_s1646.py -- S1646_STATIONERY_NUMBERS_RIGHT walk on a made-up root.
    python3 -B walk_s1646.py --live <the app folder> --files <folder with the kit's stk_*.py>
The real app (every module of the live folder) on a fresh made-up assets.db, a made-up finance.db of the parent's S1644 shape (two
books in one series: the old run 19378-20400 Sep - 15-Dec, the new 18401-18800 from 15-Dec; X-ray 1129-1800 then 1801-2200 from
24-Dec; a voided slip above the number in use) and a made-up NK lab.db. Each finding of kit 2 told as its own small story; the
installer's data step run as the installer runs it. No live data read or written. Prints 'FAILS <n> of <m>'. The live files (the
control: no stk_books.py, the old stk_numbers / stk_give / stk_history) must go red."""
import json, os, re, shutil, sqlite3, sys, tempfile
def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
KIT_FILES = ("stk_numbers.py", "stk_give.py", "stk_history.py", "stk_counts.py", "stk_books.py")
work = tempfile.mkdtemp(prefix="walk_s1646_")
APP = os.path.join(work, "app"); os.makedirs(APP)
for f in os.listdir(LIVE):
    p = os.path.join(LIVE, f)
    if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
        shutil.copy(p, os.path.join(APP, f))
for f in KIT_FILES:
    src = os.path.join(FILES, f)
    if os.path.exists(src):
        shutil.copy(src, os.path.join(APP, f))
    elif f == "stk_books.py" and os.path.exists(os.path.join(APP, f)):
        os.remove(os.path.join(APP, f))
for d in ("uploads", "key", "fin", "shared"):
    os.makedirs(os.path.join(work, d))
open(os.path.join(work, "key", "k"), "w").write("made-up\n")
db_path = os.path.join(work, "assets.db"); lib_db = os.path.join(work, "fin", "lib.db")
L = sqlite3.connect(lib_db)
L.executescript("""CREATE TABLE otl_item (id TEXT PRIMARY KEY, name TEXT NOT NULL, generic TEXT DEFAULT '', form TEXT, kind TEXT, unit TEXT,
  brand_tpa TEXT, brand_package TEXT, store_brand INTEGER DEFAULT 0, active INTEGER DEFAULT 1, created_at TEXT, updated_at TEXT, updated_by TEXT);
CREATE TABLE otl_change (version INTEGER PRIMARY KEY, at TEXT, by_whom TEXT, what TEXT, ids TEXT);
CREATE TABLE otl_merge(old_id TEXT PRIMARY KEY, new_id TEXT, at TEXT, by_whom TEXT);""")
L.execute("INSERT INTO otl_change VALUES(3, 'x', 'x', 'x', '[]')"); L.commit(); L.close()
fin_db = os.path.join(work, "fin", "finance.db")
import datetime as _dt
TD = _dt.date.today()
def dd(n):
    return (TD - _dt.timedelta(days=n)).isoformat()
F = sqlite3.connect(fin_db)
F.executescript("""CREATE TABLE patient_ref(id INTEGER PRIMARY KEY, clinic_id TEXT NOT NULL UNIQUE, name TEXT, phone_last4 TEXT, first_seen TEXT, merged_into INTEGER, note TEXT);
CREATE TABLE slip_book(series TEXT PRIMARY KEY, first_no INTEGER NOT NULL, last_no INTEGER NOT NULL, start_no INTEGER, set_by TEXT NOT NULL DEFAULT '',
  set_at TEXT NOT NULL DEFAULT '', prev_first_no INTEGER, prev_last_no INTEGER, book_id INTEGER);
CREATE TABLE slip(id INTEGER PRIMARY KEY, series TEXT NOT NULL, slip_no INTEGER NOT NULL, day TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'ok', book_id INTEGER NOT NULL DEFAULT 0);
CREATE TABLE slip_book_log(id INTEGER PRIMARY KEY AUTOINCREMENT, series TEXT NOT NULL, first_no INTEGER NOT NULL, last_no INTEGER NOT NULL, start_no INTEGER,
  began_day TEXT NOT NULL DEFAULT '', ended_day TEXT NOT NULL DEFAULT '', set_by TEXT NOT NULL DEFAULT '', set_at TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '');
CREATE TABLE slip_item(id INTEGER PRIMARY KEY, slip_id INTEGER, kind TEXT, service_id INTEGER);
CREATE TABLE xf_study(service_id INTEGER, size TEXT);
CREATE TABLE physio_session(id INTEGER PRIMARY KEY, slip_no INTEGER, day TEXT, voided_at TEXT NOT NULL DEFAULT '');""")
F.execute("INSERT INTO slip_book_log(series, first_no, last_no, start_no, began_day, ended_day) VALUES('opd', 19378, 20400, 19378, ?, ?)", (dd(98), dd(11)))
F.execute("INSERT INTO slip_book_log(series, first_no, last_no, start_no, began_day, ended_day) VALUES('opd', 18401, 18800, 18401, ?, '')", (dd(11),))
F.execute("INSERT INTO slip_book_log(series, first_no, last_no, start_no, began_day, ended_day) VALUES('xp', 1129, 1800, 1129, ?, ?)", (dd(118), dd(2)))
F.execute("INSERT INTO slip_book_log(series, first_no, last_no, start_no, began_day, ended_day) VALUES('xp', 1801, 2200, 1801, ?, '')", (dd(2),))
F.execute("INSERT INTO slip_book VALUES('opd', 18401, 18800, 18401, 'shavez', ?, 20001, 20400, 2)", (dd(11) + " 13:27:41",))
F.execute("INSERT INTO slip_book VALUES('xp', 1801, 2200, 1801, 'shavez', ?, 1401, 1800, 4)", (dd(2) + " 19:22:39",))
for k, n in enumerate(range(19378, 20401)):
    F.execute("INSERT INTO slip(series, slip_no, day, state, book_id) VALUES('opd', ?, ?, 'ok', 1)", (n, dd(98 - k * 86 // 1023)))
for k, n in enumerate(range(18401, 18527)):
    F.execute("INSERT INTO slip(series, slip_no, day, state, book_id) VALUES('opd', ?, ?, 'ok', 2)", (n, dd(11 - k * 11 // 126)))
F.execute("INSERT INTO slip(series, slip_no, day, state, book_id) VALUES('opd', 18530, ?, 'void', 2)", (dd(0),))      # a typo, voided
for k, n in enumerate(range(1129, 1801)):
    F.execute("INSERT INTO slip(series, slip_no, day, state, book_id) VALUES('xp', ?, ?, 'ok', 3)", (n, dd(118 - k * 115 // 672)))
for n in range(1801, 1808):
    F.execute("INSERT INTO slip(series, slip_no, day, state, book_id) VALUES('xp', ?, ?, 'ok', 4)", (n, dd(1)))
for k, n in enumerate(range(4601, 4701)):
    F.execute("INSERT INTO physio_session(slip_no, day) VALUES(?, ?)", (n, dd(20 - k // 5)))
for k, n in enumerate(range(4001, 4101)):
    F.execute("INSERT INTO physio_session(slip_no, day) VALUES(?, ?)", (n, dd(60 - k // 5)))
F.commit(); F.close()
OK30 = sqlite3.connect(fin_db).execute("SELECT COUNT(*) FROM slip WHERE series='opd' AND state='ok' AND day>?", (dd(30),)).fetchone()[0]
lab_db = os.path.join(work, "lab.db")
LB = sqlite3.connect(lab_db)
LB.executescript("""CREATE TABLE lab_sample(id INTEGER PRIMARY KEY, slip_no TEXT, day TEXT, cancelled_at TEXT);
CREATE TABLE lab_collect(id INTEGER PRIMARY KEY, slip_no TEXT, day TEXT, state TEXT, cancelled_at TEXT);
CREATE TABLE lab_slip_cancel(id INTEGER PRIMARY KEY, slip_no TEXT);
CREATE TABLE lab_book(id INTEGER PRIMARY KEY, first_no INTEGER, last_no INTEGER, family TEXT, since TEXT);""")
for n in range(8401, 8407):
    LB.execute("INSERT INTO lab_sample(slip_no, day) VALUES(?, ?)", (str(n), dd(1)))
LB.execute("INSERT INTO lab_slip_cancel(slip_no) VALUES('8705')")                # a book whose only use is a cancelled slip
LB.commit(); LB.close()
os.environ.update(ASSETS_DB=db_path, ASSETS_UPLOADS=os.path.join(work, "uploads"), SHARED_LIB_DIR=os.path.join(work, "shared"),
                  SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "k"), SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1",
                  CLINIC_PORTAL_DIR=os.path.join(work, "no"), FINANCE_LOCAL_URL="http://127.0.0.1:9",
                  FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "s.json"), READER_WATCH_STATE=os.path.join(work, "r.json"),
                  READER_WATCH_STUB=os.path.join(work, "r.l"), READER_WATCH_ALL_OFF=os.path.join(work, "off"),
                  FINANCE_DB_FOR_STOCK=fin_db, FINANCE_DB_FOR_SCANS=os.path.join(work, "n2"),
                  SPINE_DB_FOR_SCANS=os.path.join(work, "n3"), OTHERDOC_ALL_OFF=os.path.join(work, "ALL_OFF"), OTS_LIBRARY_DB=lib_db, OTS_FINANCE_DB=fin_db,
                  LAB_DB_FOR_STK=lab_db)
os.chdir(APP); sys.path.insert(0, APP)
import asset_register as A                                   # noqa: E402
from flask import g                                          # noqa: E402
R = []
def ok(name, cond, extra=""):
    R.append((bool(cond), name)); print(("PASS " if cond else "FAIL ") + name + ((" -- " + str(extra)[:220]) if (extra and not cond) else ""))
def trial(name, fn):
    try:
        return fn()
    except Exception as e:                                   # noqa: BLE001  (a red, never a crash: the control must report)
        ok(name, False, "%s: %s" % (type(e).__name__, e)); return None
U = {"owner": {"id": 1, "username": "manoj", "display_name": "Dr Manoj", "role": "owner", "active": 1},
     "manager": {"id": 2, "username": "shavez", "display_name": "Shavez", "role": "manager", "active": 1}}
WHO = {"u": None}
A.current_user = lambda: WHO["u"]
c = A.app.test_client()
ST = sys.modules.get("stationery"); SN = sys.modules.get("stk_numbers"); SG = sys.modules.get("stk_give")
SH = sys.modules.get("stk_history"); SB = sys.modules.get("stk_books")
ok("W01 stk_books mounted after stk_counts (S1646)", SB is not None and getattr(SB, "MOUNTED", False) and SB.VERSION == "S1646")
ok("W02 stk_numbers / stk_give / stk_history are S1646's", all(getattr(m, "VERSION", "") == "S1646" for m in (SN, SG, SH) if m) and SN and SG and SH)
con = sqlite3.connect(db_path); con.row_factory = sqlite3.Row
def setv(k, v):
    con.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (k, v)); con.commit()
now = "%s 09:00:00" % dd(0)
def item(name, kind, place, src="", unit="book", low=None):
    cur = con.execute("INSERT INTO stationery_item(name, unit, rate, active, made_by, made_at, low_level) VALUES(?, ?, 12, 1, 'walk', ?, ?)", (name, unit, now, low))
    con.execute("INSERT OR REPLACE INTO stk_meta(item_id, kind, place, src) VALUES(?,?,?,?)", (cur.lastrowid, kind, place, src))
    return cur.lastrowid
opd = item("OPD slip walk", "numbered", "clinic", "opd")
xp = item("X-ray slip walk", "numbered", "clinic", "xp")
phy = item("Physio slip walk", "numbered", "clinic", "physio")
bkg = item("Booking slip walk", "numbered", "lab", "lab_booking", low=300)
nk = item("Receipt book NK walk", "numbered", "lab", "nk_receipt")
crb = con.execute("SELECT id FROM stationery_item WHERE name=?", (SB.RETIRE if SB else "Receipt book — Clinic",)).fetchone()
crb = crb[0] if crb else item("Receipt book — Clinic", "numbered", "clinic", "")
con.execute("UPDATE stationery_item SET active=1 WHERE id=?", (crb,))
for _c, _ty in (("page_of", "INTEGER"), ("dup_of", "INTEGER"), ("challan_state", "TEXT"), ("challan_of", "INTEGER"), ("lane", "TEXT"),
                ("subgroup", "TEXT"), ("doc_kind", "TEXT"), ("stamp_no", "TEXT"), ("bill_no", "TEXT"), ("bill_date", "TEXT"), ("vendor", "TEXT")):
    if _c not in {r[1] for r in con.execute("PRAGMA table_info(bills)")}:
        con.execute("ALTER TABLE bills ADD COLUMN %s %s" % (_c, _ty))
bcols = {r[1] for r in con.execute("PRAGMA table_info(bills)")}
def paper(stamp, no, day, created=None):
    d = {"stamp_no": stamp, "bill_no": no, "bill_date": day, "lane": "clinic", "subgroup": "stationery", "doc_kind": "challan", "status": "submitted",
         "created_at": created or (day + " 10:00:00"), "vendor": "Variety Stationers"}
    d = {k: v for k, v in d.items() if k in bcols}
    cur = con.execute("INSERT INTO bills(%s) VALUES(%s)" % (", ".join(d), ", ".join("?" * len(d))), list(d.values()))
    return cur.lastrowid
lcols = {r[1] for r in con.execute("PRAGMA table_info(stationery_line)")}
def line(b, no, name, qty, iid, day, side="clinic", unit="book", at=None):
    cr = con.execute("SELECT created_at FROM bills WHERE id=?", (b,)).fetchone()[0]
    d = {"bill_id": b, "bill_created_at": cr, "line_no": no, "name": name, "qty": qty, "unit": unit, "rate": 12, "item_id": iid, "not_stock": 0,
         "day": day, "ts": 0, "by_whom": "shavez", "at": at or now, "side": side, "voided_at": ""}
    d = {k: v for k, v in d.items() if k in lcols}
    return con.execute("INSERT INTO stationery_line(%s) VALUES(%s)" % (", ".join(d), ", ".join("?" * len(d))), list(d.values())).lastrowid
def prt(iid, a, b, day, state=""):
    return con.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, note, by_whom, at, state) VALUES(?,?,?,?,?,?,?,?)",
                       (iid, a, b, day, "walk", "manoj", now, state)).lastrowid
for a, b in ((18402, 18800), (19201, 20000), (20001, 20400), (20401, 24384)):
    prt(opd, a, b, dd(13))
prt(xp, 1401, 1800, dd(13)); prt(xp, 1801, 2200, dd(13))
prt(phy, 4601, 4972, dd(13)); prt(phy, 4001, 4400, dd(13), "spare")
prt(bkg, 8401, 8800, dd(1)); prt(bkg, 8801, 8900, dd(13), "used")
prt(nk, 9201, 10300, dd(250))
setv(ST.SUPPLIERS_KEY, ST._skey("Variety Stationers")); setv(ST.FLOOR_KEY, dd(60))
con.commit()
class Ctx:
    def __init__(s, k): s.k = k
    def __enter__(s):
        s.c = A.app.test_request_context(); s.c.__enter__(); WHO["u"] = U[s.k]; g.user = U[s.k]; return A.get_db()
    def __exit__(s, *a):
        s.c.__exit__(*a)
def model_row(iid):
    with Ctx("owner") as db:
        m = ST.s1214_model(db)
        return next((dict(r) for r in m.get("num") or [] if r["id"] == iid), {})

# ================================================================== N0 + B2: the number in use, inside the open book
r = trial("N0 opd model", lambda: model_row(opd)) or {}
ok("N01 OPD 'in use' is 18526 -- the open book's highest live slip (not 20400, not the voided 18530)", r.get("now") == 18526, r.get("now"))
ok("N02 OPD books: 18402-18800 is the book in use, 274 left, first", (r.get("books") or "").startswith("18402–18800 (in use, 274 left)"), r.get("books"))
ok("N03 OPD: the old run's prints are gone (20001-20400, 19201-20000 not shown); 20401-24384 stock", "20001" not in (r.get("books") or "") and
   "19201" not in (r.get("books") or "") and "20401–24384" in (r.get("books") or ""), r.get("books"))
ok("N04 OPD Remaining = 274 + 3,984 = 4,258", r.get("rem") == 4258, r.get("rem"))
ok("B201 OPD used in 30 days counts live slips only (the voided typo out)", r.get("used") == OK30, (r.get("used"), OK30))
x = trial("N0 xp model", lambda: model_row(xp)) or {}
ok("N05 X-ray: 1801-2200 in use, 393 left; 1401-1800 finished", x.get("now") == 1807 and (x.get("books") or "") == "1801–2200 (in use, 393 left)" and x.get("rem") == 393, (x.get("now"), x.get("books"), x.get("rem")))
p = trial("B11 physio model", lambda: model_row(phy)) or {}
ok("B1101 Physio's spare book 4001-4400 counts Bhati's register: 300 left (Remaining 272 + 300)", p.get("rem") == 572, (p.get("books"), p.get("rem")))
# ================================================================== B5 + B3: the lab's books reach Remaining
bk = trial("B5 booking model", lambda: model_row(bkg)) or {}
ok("B501 Booking slip Remaining = 2 books left x 100 (8401-8500 used, 8701-8800 a cancelled slip, the 'used' print not a book)", bk.get("rem") == 200, bk.get("rem"))
ok("B502 Booking slip is low (200 <= 300) -- the order and the tile see it", bk.get("is_low") is True, bk.get("is_low"))
with Ctx("owner") as db:
    lown = trial("B5 low_n", lambda: ST.s1214_model(db).get("low_n"))
    one = trial("B5 one page", lambda: ST.s1357_issue_rows(db, True)) or ([], [])
ob = next((x for x in one[1] if x["id"] == bkg), {})
ok("B503 the page's 'To order' count includes the Booking slip", isinstance(lown, int) and lown >= 1, lown)
ok("B504 the one page's Booking slip row keeps its own words (2 books, 2 with the doctors and desks, No. 8705 last used)",
   ob.get("stock_text") == "2 books" and "with the doctors and desks" in (ob.get("sub") or ""), (ob.get("stock_text"), ob.get("sub")))
with Ctx("owner") as db:
    bs = trial("B3 booking_state", lambda: SN.booking_state(db, bkg, 100)) or {}
ok("B301 a print marked 'used' adds no book left", bs.get("left") == 2, bs)
# ================================================================== the NK receipt book: tie, B4, B13
PN = paper("B-9601", "4001", dd(0), created=dd(0) + " 08:00:00")
LN = line(PN, 1, "Receipt book NK", 10, nk, dd(0), side="nk")
con.commit()
with Ctx("owner") as db:
    sv = trial("S01 save", lambda: SN.save(db, {"line": LN, "how": "print", "ranges": [{"from": 10301, "to": 10800}, {"from": 10901, "to": 11400}]}, "Shavez", now))
    db.commit()
ok("S01 the NK challan line takes its two ranges", bool(sv and sv.get("ok")), sv)
prt(nk, 10801, 10900, dd(0)); setv(SG.FROM_KEY % nk, "11001 %s" % dd(1)); con.commit()
with Ctx("owner") as db:
    s2 = trial("B4 state", lambda: SG.state(db, nk, 100)) or {}
ok("B401 books counted used are the untied prints below the lowest tied one (9201-10300): 11 left, 10301 next", s2.get("left") == 11 and (s2.get("next") or [0])[0] == 10301, (s2.get("left"), s2.get("next")))
with Ctx("manager") as db:
    gv = trial("G01 give", lambda: SG.give(db, nk, None, "Shavez", now)); db.commit()
ok("G01 the first book given is 10301-10400", bool(gv) and gv.get("range") == "10301 – 10400", gv)
def dup():
    con.execute("INSERT INTO stk_book_issue(item_id, print_id, from_no, to_no, place, day, ts, by_whom, at) VALUES(?,?,10301,10400,'lab',?,0,'x',?)", (nk, None, dd(0), now))
try:
    dup(); con.rollback(); twice = True
except sqlite3.IntegrityError:
    con.rollback(); twice = False
ok("B1301 the same book cannot be given twice (one live book per first number)", not twice)
# ================================================================== A5: a re-save keeps the numbers
def bill(b):
    return con.execute("SELECT * FROM bills WHERE id=?", (b,)).fetchone()
with Ctx("owner") as db:
    trial("A5 re-save", lambda: ST.save_lines(db, db.execute("SELECT * FROM bills WHERE id=?", (PN,)).fetchone(),
          [{"no": 1, "item": str(nk), "qty": 10, "unit": "book", "rate": 55, "name": "Receipt book NK", "side": "nk"}], "Shavez")); db.commit()
newl = con.execute("SELECT id FROM stationery_line WHERE bill_id=? AND voided_at='' AND item_id=?", (PN, nk)).fetchone()
newl = newl[0] if newl else None
ok("A501 the re-save made a new line (the old one voided)", newl is not None and newl != LN, newl)
with Ctx("owner") as db:
    pend = [x["line"] for x in (trial("A5 pending", lambda: SN.pending(db)) or [])]
ok("A502 the re-saved line does not ask its numbers again", newl not in pend, pend)
ok("A503 its tie moved to the new line (both ranges)", con.execute("SELECT COUNT(*) FROM stk_numfor_part WHERE line_id=?", (newl,)).fetchone()[0] == 2)
with Ctx("owner") as db:
    try:
        ST.void_lines(db, db.execute("SELECT * FROM bills WHERE id=?", (PN,)).fetchone(), "Dr Manoj", "walk"); refused = False
    except ValueError as e:
        refused = "given out" in str(e)
    db.rollback()
ok("A504 the paper cannot leave Stationery while a book of its print is given out", refused)
# ================================================================== A10: a print voided by hand
pid2 = con.execute("SELECT id FROM stk_print WHERE item_id=? AND from_no=10901", (nk,)).fetchone()[0]
pid1 = con.execute("SELECT id FROM stk_print WHERE item_id=? AND from_no=10301", (nk,)).fetchone()[0]
WHO["u"] = U["owner"]
rv = c.post("/stationery/k1-void", data={"what": "print", "id": str(pid2)})
with Ctx("owner") as db:
    pend = [x["line"] for x in (trial("A10 pending", lambda: SN.pending(db)) or [])]
ok("A1001 voiding a print of a line lets the line ask again", rv.status_code in (200, 302) and newl in pend, (rv.status_code, pend))
rv = c.post("/stationery/k1-void", data={"what": "print", "id": str(pid1)})
ok("A1002 voiding the print a book was given from voids that book", con.execute("SELECT COUNT(*) FROM stk_book_issue WHERE item_id=? AND voided_at=''", (nk,)).fetchone()[0] == 0)
# ================================================================== A5: a line taken off the paper lets its print go
PB = paper("B-9602", "4002", dd(0), created=dd(0) + " 08:10:00")
LB2 = line(PB, 1, "Booking slip", 1, bkg, dd(0), side="nk")
con.commit()
with Ctx("owner") as db:
    trial("A5b save", lambda: SN.save(db, {"line": LB2, "how": "print", "ranges": [{"from": 9001, "to": 9100}]}, "Shavez", now)); db.commit()
with Ctx("owner") as db:
    trial("A5b re-save without it", lambda: ST.save_lines(db, db.execute("SELECT * FROM bills WHERE id=?", (PB,)).fetchone(),
          [{"no": 2, "item": "ns", "qty": 1, "unit": "piece", "rate": 5, "name": "Pen", "side": "clinic"}], "Shavez")); db.commit()
ok("A505 a numbered line taken off the paper: its own print is voided, its tie gone",
   con.execute("SELECT voided_at FROM stk_print WHERE item_id=? AND from_no=9001", (bkg,)).fetchone()[0] != "" and
   con.execute("SELECT COUNT(*) FROM stk_numfor WHERE line_id=?", (LB2,)).fetchone()[0] == 0)
# ================================================================== A6, B7, B6: pending
PA = paper("B-9603", "4003", dd(20), created=dd(0) + " 08:20:00")
LA = line(PA, 1, "OPD slip", 1, opd, dd(20))
PP = paper("B-9604", "4004", dd(0), created=dd(0) + " 08:30:00")
LP = line(PP, 1, "Booking slip", 1000, bkg, dd(0), side="nk", unit="piece")
con.commit()
with Ctx("owner") as db:
    pend = {x["line"]: x for x in (trial("A6 pending", lambda: SN.pending(db)) or [])}
ok("A601 a paper dated before 14-Dec but first sorted today asks its numbers", LA in pend, list(pend))
q = pend.get(LP) or {}
ok("B701 'Booking slip 1000' is read as 1,000 numbers (10 books), From / To span 1,000", q.get("nums") == 1000 and q.get("to") != "" and q.get("from") != "" and
   q.get("to") - q.get("from") + 1 == 1000, (q.get("books"), q.get("from"), q.get("to")))
with Ctx("owner") as db:
    trial("B6 save", lambda: SN.save(db, {"line": LA, "how": "print", "ranges": [{"from": 18001, "to": 18400}]}, "Dr Manoj", now)); db.commit()
ok("B601 a new print wholly below the number in use is a spare book", (con.execute("SELECT state FROM stk_print WHERE item_id=? AND from_no=18001", (opd,)).fetchone() or [""])[0] == "spare")
# ================================================================== B9 + B15: the card
ST.may_sort = lambda db, role=None: True
with Ctx("manager") as db:
    cm = trial("B9 card", lambda: SN.card(db)) or ""
ok("B901 the numbers card is in English for the staff login", "Numbers to enter" in cm and "नंबर" not in cm, cm[:120])
with Ctx("owner") as db:
    trial("B15 none", lambda: SN.save(db, {"line": LP, "how": "none"}, "Dr Manoj", now)); db.commit()
with Ctx("owner") as db:
    co = trial("B15 card", lambda: SN.card(db)) or ""
ok("B1501 the owner's card lists the line closed with no numbers, with Undo", "Closed with no numbers" in co and ('data-line="%d"' % LP) in co, co[-300:])
rv = c.post("/stationery/numbers/undo", json={"line": LP})
with Ctx("owner") as db:
    pend = [x["line"] for x in (trial("B15 pending", lambda: SN.pending(db)) or [])]
ok("B1502 Undo puts it back on the list", rv.status_code == 200 and LP in pend, (rv.status_code, pend))
WHO["u"] = U["manager"]
rv = c.post("/stationery/numbers/undo", json={"line": LP})
ok("B1503 only the owner may undo", rv.status_code in (403, 404, 409), rv.status_code)
# ================================================================== A9 = B12: an order typed '2 books'
con.execute("INSERT INTO stk_order(day, lines, text, how, by_whom, at) VALUES(?,?,?,?,?,?)",
            (dd(0), json.dumps([{"item_id": bkg, "name": "Booking slip walk", "num": True, "text": "2 books", "count": None}]), "", "copied", "manoj", dd(0) + " 23:59:00"))
con.commit()
o = dict(con.execute("SELECT * FROM stk_order ORDER BY id DESC LIMIT 1").fetchone())
with Ctx("owner") as db:
    st = trial("B12 order", lambda: ST._s1357_order_state(db, o)) or [{}]
ok("B1201 an order line typed '2 books' wants 200 numbers and waits for them", st[0].get("wantn") == 200 and st[0].get("left") == 200, st[0])
# ================================================================== B14 + the switch: the history
WHO["u"] = U["owner"]
h = c.get("/stationery/history/%d" % bkg).get_json(silent=True) or {}
ok("B1401 the Booking slip's history has no line dated 1970 (a book used only by a cancelled slip)", h.get("ok") and not any((x.get("day") or "").startswith("1970") for x in h.get("rows", [])),
   [x.get("day") for x in h.get("rows", [])][:12])
h2 = c.get("/stationery/history/%d" % nk).get_json(silent=True) or {}
ok("B1402 with giving switched off, the NK receipt book's facts do not say 'With NK now'", h2.get("ok") and not any(f.get("k") == "With NK now" for f in h2.get("facts", [])),
   [f.get("k") for f in h2.get("facts", [])])
# ================================================================== the installer's data step
con.execute("INSERT INTO stk_numfor(line_id, print_id, how, by_whom, at) VALUES(?, NULL, 'none', 'x', ?)", (LA + 1000, now))   # placeholder off any line
PS = paper("B-9605", "4005", dd(0), created=dd(0) + " 08:40:00")
LSa = line(PS, 1, "OPD slip", 1, opd, dd(0)); con.execute("UPDATE stationery_line SET voided_at=? WHERE id=?", (now, LSa))
LSb = line(PS, 1, "OPD slip", 1, opd, dd(0))
pz = prt(opd, 30001, 30400, dd(0))
con.execute("INSERT INTO stk_numfor(line_id, print_id, how, by_whom, at) VALUES(?,?,?,?,?)", (LSa, pz, "print", "x", now))
con.execute("INSERT INTO stk_numfor_part(line_id, print_id, how, by_whom, at) VALUES(?,?,?,?,?)", (LSa, pz, "new", "x", now))
con.commit()
if opt("--keep"):
    shutil.copy(db_path, opt("--keep")); shutil.copy(fin_db, opt("--keep") + ".fin")      # the rehearsal's made-up databases
d1 = trial("D01 the data step runs", lambda: SB.data_step(db_path)) if SB else None
ok("D01 the data step retires 'Receipt book — Clinic' and moves a stranded tie", bool(d1) and any("retired" in s for s in d1) and any("moved" in s for s in d1), d1)
ok("D02 the item is retired; the tie is on the live line", con.execute("SELECT active FROM stationery_item WHERE id=?", (crb,)).fetchone()[0] == 0 and
   con.execute("SELECT COUNT(*) FROM stk_numfor WHERE line_id=?", (LSb,)).fetchone()[0] == 1)
d2 = trial("D03 again", lambda: SB.data_step(db_path)) if SB else None
ok("D03 again = nothing to do", d2 == ["nothing to do"], d2)
u1 = trial("U01 undo", lambda: SB.undo_step(db_path)) if SB else None
ok("U01 the undo puts the row back and the tie where it was", bool(u1) and con.execute("SELECT active FROM stationery_item WHERE id=?", (crb,)).fetchone()[0] == 1 and
   con.execute("SELECT COUNT(*) FROM stk_numfor WHERE line_id=?", (LSa,)).fetchone()[0] == 1)
fails = sum(1 for g_, _ in R if not g_)
print("FAILS %d of %d" % (fails, len(R)))
print("RESULT %s" % ("GREEN" if fails == 0 else "RED"))
shutil.rmtree(work, ignore_errors=True)
