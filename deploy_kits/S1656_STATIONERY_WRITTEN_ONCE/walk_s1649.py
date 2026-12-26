#!/usr/bin/env python3
"""walk_s1649.py -- S1649_STATIONERY_WORDS walk on a made-up root.
    python3 -B walk_s1649.py --live <the app folder> --files <folder with the kit's stationery.py and stk_counts.py>
The real app (every module of the live folder) on a fresh made-up assets.db, a made-up finance.db of the parent's S1644 shape (two
books in one series: the old run 19378-20400 Sep - 15-Dec, the new 18401-18800 from 15-Dec; X-ray 1129-1800 then 1801-2200 from
24-Dec; a voided slip above the number in use) and a made-up NK lab.db. Each finding of kit 2 told as its own small story; the
installer's data step run as the installer runs it. No live data read or written. Prints 'FAILS <n> of <m>'. The live files (the
control: no stk_books.py, the old stk_numbers / stk_give / stk_history) must go red."""
import json, os, re, shutil, sqlite3, sys, tempfile
def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
KIT_FILES = ("stationery.py", "stk_counts.py")
work = tempfile.mkdtemp(prefix="walk_s1649_")
APP = os.path.join(work, "app"); os.makedirs(APP)
for f in os.listdir(LIVE):
    p = os.path.join(LIVE, f)
    if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
        shutil.copy(p, os.path.join(APP, f))
for f in KIT_FILES:
    src = os.path.join(FILES, f)
    if os.path.exists(src):
        shutil.copy(src, os.path.join(APP, f))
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
CP = sys.modules.get("clinic_papers")
ok("W01 stationery carries S1649 and the join guard is on clinic_papers", getattr(ST, "VERSION_S1649", "") == "S1649" and CP is not None and getattr(CP._page_ok, "_s1649", False))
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



import flask
HING = re.compile(r"[\u0900-\u097F]|\b(nahi|chuno|chunein|karo|kitna|kitne|kisko|ginti|baaki|saamaan|dhoondo|likho|likhein|dabao|hai|mein|aur|wahi|sirf|abhi|cheez|cheezein|purana)\b", re.I)
def text_of(h):
    return re.sub(r"<style.*?</style>", " ", h, flags=re.S)
for k, v in ((ST.SWITCH, "on"), ("desk.on", "on")):
    setv(k, v)
for k in ("ISSUE_SWITCH", "ISSUE_ON_KEY"):
    if hasattr(ST, k):
        setv(getattr(ST, k), "on")
setv("stationery.issue_on", "on")
reg2 = item("Register words walk", "regular", "clinic", "", unit="piece")
con.execute("INSERT INTO stationery_count(item_id, counted, stock_before, diff, opening, day, ts, by_whom, at) VALUES(?,9,NULL,NULL,1,?,?,'manoj',?)",
            (reg2, dd(3), __import__("time").time() - 3 * 86400, now))
con.commit()
with A.app.test_request_context():
    from flask import url_for
    URLS = [("one-item screen", url_for("s568_issue", one=1)), ("sort page", url_for("s674_sort")), ("sets page", url_for("stationery_sets"))]
seen = []
def staff_page(label, url, sw=None):
    if sw:
        for k_, v_ in sw:
            setv(k_, v_)
    WHO["u"] = U["manager"]
    r = c.get(url)
    h = r.get_data(as_text=True)
    m = HING.findall(text_of(h))
    seen.append(label)
    ok("E %s (%s) for the staff login: 200, simple English" % (label, url), r.status_code == 200 and not m, (r.status_code, sorted({x if isinstance(x, str) else x for x in m})[:8]))
setv(ST.MANY_SWITCH, "off")
staff_page("the one-item screen", URLS[0][1])
setv(ST.MANY_SWITCH, "on")
with A.app.test_request_context():
    u_issue = flask.url_for("s568_issue")
staff_page("the issue screen (many items on)", u_issue)
for k_ in ("ONE_SWITCH_S1371", "STAFF_SWITCH_S1371"):
    if hasattr(ST, k_):
        setv(getattr(ST, k_), "on")
staff_page("the one page for staff", u_issue)
staff_page("the sort page", URLS[1][1])
staff_page("the sets page", URLS[2][1])
with Ctx("manager") as db:
    try:
        ST.issue(db, 999999, 1, "lab"); msg = ""
    except ValueError as e:
        msg = str(e)
with A.app.test_request_context():
    OWN = [flask.url_for(e) for e in ("s568_stock", "stationery_order", "s674_sort", "stationery_sets", "s568_issue") if e in A.app.view_functions]
WHO["u"] = U["owner"]
codes = [(u_, c.get(u_).status_code) for u_ in OWN]
ok("E08 his own stationery pages answer 200 with the new words (%d pages)" % len(codes), len(codes) >= 4 and all(s_ == 200 for _u, s_ in codes), codes)
with Ctx("manager") as db:
    sel = (ST._W("en", "hi"), ST._s1357_words({"x": ("en", "hi")})["x"], ST._s1371_words({"x": ("en", "hi")})["x"])
ok("E09 every word selector serves its English half to the staff login (_W, the S1357 and S1371 tables)", sel == ("en", "en", "en"), sel)
ok("E06 issue()'s refusal is English", msg == "Pick the item from the list.", msg)
ok("E07 the screens' 'off' line is English", ST.OFF_LINE.startswith("This page is off"), ST.OFF_LINE)
# ================================================================== A12 + A7: the sort page's answer
PS = paper("B-9701", "5001", dd(0), created=dd(0) + " 08:50:00")
con.commit()
with Ctx("manager") as db:
    b = db.execute("SELECT * FROM bills WHERE id=?", (PS,)).fetchone()
    try:
        ms = ST.sort_save(db, b, {"n1": "Brand new pad walk", "q1": "3", "u1": "piece", "f1": "clinic"}, "Shavez", owner=False)
    except Exception as e:                                   # noqa: BLE001
        ms = ["%s: %s" % (type(e).__name__, e)]
    db.rollback()
ok("A701 a new product made from an unmatched name is named in the answer", any("“Brand new pad walk”" in m for m in ms), ms)
with Ctx("manager") as db:
    b = db.execute("SELECT * FROM bills WHERE id=?", (PS,)).fetchone()
    try:
        ST.sort_save(db, b, {"n1": "", "q1": "3", "u1": "piece", "f1": "clinic"}, "Shavez", owner=False); em = ""
    except ValueError as e:
        em = str(e)
    db.rollback()
ok("A1201 the sort's refusal is English for the staff login", em == "Line 1: type or pick the product.", em)
WHO["u"] = U["manager"]
rv = c.post("/stationery/sort/save", data={"paper": str(PS), "n1": "Another new pad walk", "q1": "2", "u1": "piece", "f1": "clinic", "back": "sort"}, follow_redirects=False)
with c.session_transaction() as sess:
    fl = " ".join(m for _c, m in sess.get("_flashes", []))
ok("A1202 the staff login's answer after Save is the full answer, the new product named", rv.status_code in (302, 200) and "“Another new pad walk”" in fl, (rv.status_code, fl[:200]))
# ================================================================== A8: a listed challan is never joined into another paper
PC = paper("B-9702", "5002", dd(0), created=dd(0) + " 09:00:00")
line(PC, 1, "Register words walk", 2, reg2, dd(0))
PN2 = paper("B-9703", "5003", dd(0), created=dd(0) + " 09:05:00")
con.execute("UPDATE bills SET vendor='Someone Else Traders' WHERE id=?", (PN2,))
HB = paper("B-9704", "5004", dd(0), created=dd(0) + " 09:10:00")
con.execute("UPDATE bills SET status='captured' WHERE id IN (?, ?)", (PC, PN2))
con.execute("UPDATE bills SET doc_kind='bill' WHERE id=?", (HB,))
con.commit()
with Ctx("owner") as db:
    rowp = lambda i: db.execute("SELECT * FROM bills WHERE id=?", (i,)).fetchone()          # noqa: E731
    o1 = trial("A8 page_ok listed", lambda: CP._page_ok(db, rowp(PC), rowp(HB)))
    o2 = trial("A8 page_ok other", lambda: CP._page_ok(db, rowp(PN2), rowp(HB)))
ok("A801 a listed supplier's challan with stationery lines may not be joined into another paper", o1 is False, o1)
ok("A802 another supplier's challan may still be joined", bool(o2), o2)
fails = sum(1 for g_, _ in R if not g_)
print("FAILS %d of %d" % (fails, len(R)))
print("RESULT %s" % ("GREEN" if fails == 0 else "RED"))
shutil.rmtree(work, ignore_errors=True)
