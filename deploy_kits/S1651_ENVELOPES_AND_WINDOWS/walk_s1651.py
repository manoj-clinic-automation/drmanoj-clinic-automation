#!/usr/bin/env python3
"""walk_s1651.py -- S1651_ENVELOPES_AND_WINDOWS walk on a made-up root.
    python3 -B walk_s1651.py --live <the app folder> --files <folder with the kit's files> [--no-env]
The real app (every module of the live folder, the kit's files over it) on a fresh made-up assets.db, a made-up finance.db of
the parent's shape (slip with logged_at, slip_item, xf_study as a history table, record_check, xray_filing) and a made-up NK
lab.db. C9: the newest film size, a study with no size, a Free X-ray, the count day cut by the count's moment (and a back-entered
count cut at its day's end); C12: the history's 'In stock now' = the page's; C11: one 30-day window on the four readers that
took 31 days. --no-env: the kit's files without stk_env.py (the mount fails) -- everything as before, the page whole.
No live data read or written. Prints 'FAILS <n> of <m>' and 'RESULT GREEN|RED'. The live files (the control) must go red."""
import datetime as _dt
import os, re, shutil, sqlite3, sys, tempfile, time


def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
NO_ENV = "--no-env" in sys.argv
KIT_FILES = ("stationery.py", "stk_sets.py", "stk_give.py", "stk_history.py", "stk_numbers.py", "stk_env.py")
work = tempfile.mkdtemp(prefix="walk_s1651_")
APP = os.path.join(work, "app"); os.makedirs(APP)
for f in os.listdir(LIVE):
    p = os.path.join(LIVE, f)
    if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
        shutil.copy(p, os.path.join(APP, f))
for f in KIT_FILES:
    src = os.path.join(FILES, f) if FILES else ""
    if src and os.path.exists(src) and not (NO_ENV and f == "stk_env.py"):
        shutil.copy(src, os.path.join(APP, f))
if NO_ENV and os.path.exists(os.path.join(APP, "stk_env.py")):
    os.remove(os.path.join(APP, "stk_env.py"))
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
IST = _dt.timezone(_dt.timedelta(hours=5, minutes=30))
TD = _dt.date.today()


def dd(n):
    return (TD - _dt.timedelta(days=n)).isoformat()


def at(n, hh, mm=0, ss=0):
    d = TD - _dt.timedelta(days=n)
    return _dt.datetime(d.year, d.month, d.day, hh, mm, ss, tzinfo=IST).timestamp()


fin_db = os.path.join(work, "fin", "finance.db")
F = sqlite3.connect(fin_db)
F.executescript("""CREATE TABLE patient_ref(id INTEGER PRIMARY KEY, clinic_id TEXT NOT NULL UNIQUE, name TEXT, phone_last4 TEXT, first_seen TEXT, merged_into INTEGER, note TEXT);
CREATE TABLE slip_book(series TEXT PRIMARY KEY, first_no INTEGER NOT NULL, last_no INTEGER NOT NULL, start_no INTEGER, set_by TEXT NOT NULL DEFAULT '',
  set_at TEXT NOT NULL DEFAULT '', prev_first_no INTEGER, prev_last_no INTEGER, book_id INTEGER);
CREATE TABLE slip(id INTEGER PRIMARY KEY, series TEXT NOT NULL, slip_no INTEGER NOT NULL, day TEXT NOT NULL, clinic_id TEXT NOT NULL DEFAULT '',
  state TEXT NOT NULL DEFAULT 'ok', book_id INTEGER NOT NULL DEFAULT 0, logged_at TEXT NOT NULL DEFAULT '');
CREATE TABLE slip_book_log(id INTEGER PRIMARY KEY AUTOINCREMENT, series TEXT NOT NULL, first_no INTEGER NOT NULL, last_no INTEGER NOT NULL, start_no INTEGER,
  began_day TEXT NOT NULL DEFAULT '', ended_day TEXT NOT NULL DEFAULT '', set_by TEXT NOT NULL DEFAULT '', set_at TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '');
CREATE TABLE slip_item(id INTEGER PRIMARY KEY, slip_id INTEGER, kind TEXT, service_id INTEGER);
CREATE TABLE xf_study(id INTEGER PRIMARY KEY, service_id INTEGER, size TEXT NOT NULL DEFAULT '', films INTEGER NOT NULL DEFAULT 1, set_at TEXT, set_by TEXT);
CREATE TABLE record_check(key TEXT PRIMARY KEY, kind TEXT, clinic_id TEXT NOT NULL DEFAULT '', answer TEXT, note TEXT NOT NULL DEFAULT '',
  answered_by TEXT NOT NULL DEFAULT '', answered_at TEXT NOT NULL DEFAULT '');
CREATE TABLE xray_filing(src_id TEXT PRIMARY KEY, orig_name TEXT NOT NULL DEFAULT '', file_time TEXT NOT NULL DEFAULT '', action TEXT NOT NULL DEFAULT '',
  clinic_id TEXT NOT NULL DEFAULT '', day TEXT NOT NULL DEFAULT '', state TEXT NOT NULL DEFAULT 'planned');
CREATE TABLE physio_session(id INTEGER PRIMARY KEY, slip_no INTEGER, day TEXT, voided_at TEXT NOT NULL DEFAULT '');""")
F.execute("INSERT INTO slip_book_log(series, first_no, last_no, start_no, began_day) VALUES('opd', 18401, 18800, 18401, ?)", (dd(40),))
F.execute("INSERT INTO slip_book_log(series, first_no, last_no, start_no, began_day) VALUES('xp', 1801, 2200, 1801, ?)", (dd(40),))
F.execute("INSERT INTO slip_book VALUES('opd', 18401, 18800, 18401, 'shavez', ?, 20001, 20400, 1)", (dd(40) + " 10:00:00",))
F.execute("INSERT INTO slip_book VALUES('xp', 1801, 2200, 1801, 'shavez', ?, 1401, 1800, 2)", (dd(40) + " 10:00:00",))
for k, n in enumerate(range(18401, 18451)):
    F.execute("INSERT INTO slip(series, slip_no, day, state, book_id, logged_at) VALUES('opd', ?, ?, 'ok', 1, ?)", (n, dd(20 - k // 3), dd(20 - k // 3) + " 11:00:00"))
# the study sizes as a HISTORY table (the parent's xray_film writes a new row on each change; the newest wins)
for sid, sz in ((1, "8x10"), (2, "11x14"), (60, "11x14"), (60, "8x10"), (99, "")):
    F.execute("INSERT INTO xf_study(service_id, size, set_at, set_by) VALUES(?,?,?, 'walk')", (sid, sz, dd(50)))
XN = [1801]


def xslip(day, hhmm, sid, state="ok"):
    n = XN[0]; XN[0] += 1
    cur = F.execute("INSERT INTO slip(series, slip_no, day, state, book_id, logged_at) VALUES('xp', ?, ?, ?, 2, ?)", (n, day, state, day + " " + hhmm + ":00"))
    F.execute("INSERT INTO slip_item(slip_id, kind, service_id) VALUES(?, 'xray', ?)", (cur.lastrowid, sid))


xslip(dd(5), "11:00", 1)            # between the two counts (prev dd(10) 12:00 .. last dd(2) 14:00): small
xslip(dd(2), "10:00", 1)            # the count day, BEFORE the 14:00 count: small, not since
xslip(dd(2), "16:00", 1)            # the count day, AFTER the 14:00 count: small, since (the old reader dropped it)
xslip(dd(1), "12:00", 60)           # a study moved 11x14 -> 8x10: small now (the old reader: large)
xslip(dd(1), "12:30", 99)           # a study with no size: counted small (the old reader: nowhere)
xslip(dd(1), "13:00", 2)            # large
xslip(dd(2), "16:30", 2)            # large on the large count's day, after its back-entered count (cut at the day's end): not since
xslip(dd(1), "14:00", 1, "void")    # a void slip: never
F.execute("INSERT INTO xray_filing(src_id, file_time, clinic_id, day, state) VALUES('srcA', ?, 'C-A', ?, 'done')", (dd(1) + " 12:00:00", dd(1)))
F.execute("INSERT INTO record_check(key, kind, clinic_id, answer, note) VALUES('pg:srcA', 'pg', 'C-A', 'explained', 'free X-ray (walk)')")
F.commit(); F.close()
lab_db = os.path.join(work, "lab.db")
LB = sqlite3.connect(lab_db)
LB.executescript("""CREATE TABLE lab_sample(id INTEGER PRIMARY KEY, slip_no TEXT, day TEXT, cancelled_at TEXT);
CREATE TABLE lab_collect(id INTEGER PRIMARY KEY, slip_no TEXT, day TEXT, state TEXT, cancelled_at TEXT);
CREATE TABLE lab_slip_cancel(id INTEGER PRIMARY KEY, slip_no TEXT);
CREATE TABLE lab_book(id INTEGER PRIMARY KEY, first_no INTEGER, last_no INTEGER, family TEXT, since TEXT);""")
LB.execute("INSERT INTO lab_sample(slip_no, day) VALUES('8401', ?)", (dd(30),))     # exactly 30 days ago: outside 'the last 30 days'
LB.execute("INSERT INTO lab_sample(slip_no, day) VALUES('8402', ?)", (dd(29),))
LB.commit(); LB.close()
os.environ.update(ASSETS_DB=db_path, ASSETS_UPLOADS=os.path.join(work, "uploads"), SHARED_LIB_DIR=os.path.join(work, "shared"),
                  SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "k"), SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1",
                  CLINIC_PORTAL_DIR=os.path.join(work, "no"), FINANCE_LOCAL_URL="http://127.0.0.1:9",
                  FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "s.json"), READER_WATCH_STATE=os.path.join(work, "r.json"),
                  READER_WATCH_STUB=os.path.join(work, "r.l"), READER_WATCH_ALL_OFF=os.path.join(work, "off"),
                  FINANCE_DB_FOR_STOCK=fin_db, FINANCE_DB_FOR_SCANS=os.path.join(work, "n2"),
                  SPINE_DB_FOR_SCANS=os.path.join(work, "n3"), OTHERDOC_ALL_OFF=os.path.join(work, "ALL_OFF"), OTS_LIBRARY_DB=lib_db, OTS_FINANCE_DB=fin_db,
                  LAB_DB_FOR_STK=lab_db)
os.chdir(APP)
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [APP] + [p for p in sys.path if os.path.abspath(p or ".") != _HERE]   # only the made-up app imports
import asset_register as A                                   # noqa: E402
from flask import g                                          # noqa: E402
R = []


def ok(name, cond, extra=""):
    R.append((bool(cond), name)); print(("PASS " if cond else "FAIL ") + name + ((" -- " + str(extra)[:240]) if (extra and not cond) else ""))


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
SH = sys.modules.get("stk_history"); SS = sys.modules.get("stk_sets"); SE = sys.modules.get("stk_env")
if NO_ENV:
    ok("N01 without stk_env.py the app still loads, nothing re-bound", SE is None and getattr(ST.s1214_xrays, "__module__", "") == "stationery")
else:
    ok("W01 stk_env S1651 mounted; s1214_xrays and the history's facts re-bound", SE is not None and getattr(SE, "MOUNTED", False)
       and ST.s1214_xrays is getattr(SE, "s1214_xrays", None) and getattr(SH._facts, "_s1651", False))
con = sqlite3.connect(db_path); con.row_factory = sqlite3.Row
now = "%s 09:00:00" % dd(0)


def setv(k, v):
    con.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (k, v)); con.commit()


def item(name, kind, place, src="", unit="piece", low=None):
    cur = con.execute("INSERT INTO stationery_item(name, unit, rate, active, made_by, made_at, low_level) VALUES(?, ?, 12, 1, 'walk', ?, ?)", (name, unit, now, low))
    con.execute("INSERT OR REPLACE INTO stk_meta(item_id, kind, place, src) VALUES(?,?,?,?)", (cur.lastrowid, kind, place, src))
    return cur.lastrowid


def count(iid, n, day, ts):
    con.execute("INSERT INTO stationery_count(item_id, counted, stock_before, diff, opening, day, ts, by_whom, at) VALUES(?,?,NULL,NULL,0,?,?,'manoj',?)",
                (iid, n, day, ts, now))


for _c, _ty in (("page_of", "INTEGER"), ("dup_of", "INTEGER"), ("challan_state", "TEXT"), ("challan_of", "INTEGER"), ("lane", "TEXT"), ("mixed", "INTEGER"),
                ("subgroup", "TEXT"), ("doc_kind", "TEXT"), ("stamp_no", "TEXT"), ("bill_no", "TEXT"), ("bill_date", "TEXT"), ("vendor", "TEXT")):
    if _c not in {r[1] for r in con.execute("PRAGMA table_info(bills)")}:
        con.execute("ALTER TABLE bills ADD COLUMN %s %s" % (_c, _ty))
small = item("X-ray envelope small walk", "counted", "xray", "env_small")
large = item("X-ray envelope large walk", "counted", "xray", "env_large")
count(small, 100, dd(10), at(10, 12)); count(small, 80, dd(2), at(2, 14))
count(large, 50, dd(10), at(10, 12)); count(large, 40, dd(2), at(2, 23, 59, 59))     # a count entered for its day: its day's end
reg = item("Register walk", "regular", "clinic", "")
count(reg, 50, dd(40), at(40, 12))
for d, q in ((30, 3), (29, 2), (5, 1)):
    con.execute("INSERT INTO stationery_move(item_id, qty, place, day, ts, by_whom, at) VALUES(?,?, 'reception', ?, ?, 'shavez', ?)", (reg, q, dd(d), at(d, 12), now))
bkg = item("Booking slip walk", "numbered", "lab", "lab_booking", unit="book")
con.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, note, by_whom, at, state) VALUES(?, 8401, 8800, ?, 'walk', 'manoj', ?, '')", (bkg, dd(40), now))
nk = item("Receipt book NK walk", "numbered", "lab", "nk_receipt", unit="book")
pid = con.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, note, by_whom, at, state) VALUES(?, 10301, 11400, ?, 'walk', 'manoj', ?, '')", (nk, dd(40), now)).lastrowid
for SG_ in (SG,):
    if SG_ is not None:
        for ddl in (SG_.DDL if isinstance(SG_.DDL, tuple) else (SG_.DDL,)):
            con.execute(ddl)
for d, a in ((30, 10301), (29, 10401)):
    con.execute("INSERT INTO stk_book_issue(item_id, print_id, from_no, to_no, place, day, ts, by_whom, at) VALUES(?,?,?,?, 'lab', ?, ?, 'manoj', ?)",
                (nk, pid, a, a + 99, dd(d), at(d, 12), now))
con.commit()


class Ctx:
    def __init__(s, k): s.k = k

    def __enter__(s):
        s.c = A.app.test_request_context(); s.c.__enter__(); WHO["u"] = U[s.k]; g.user = U[s.k]; return A.get_db()

    def __exit__(s, *a):
        s.c.__exit__(*a)


def cnt_row(iid):
    with Ctx("owner") as db:
        return next((dict(r) for r in ST.s1214_model(db).get("cnt") or [] if r["id"] == iid), {})


rs, rl = trial("model small", lambda: cnt_row(small)) or {}, trial("model large", lambda: cnt_row(large)) or {}
es, el = rs.get("exp") or {}, rl.get("exp") or {}
if NO_ENV:
    ok("N02 without stk_env: small envelopes as before (now 80: the count, nothing since -- the old rule)", rs.get("now") == 80, rs)
    ok("N03 without stk_env: large as before (now 38: two large since)", rl.get("now") == 38, rl)
else:
    ok("C9a small since the 14:00 count = 4 (after-count slip on the count day . moved study . no-size study . free X-ray)", es.get("n") == 4, es)
    ok("C9b large since its back-entered count = 1 (its day's later slip not counted; the moved study not large)", el.get("n") == 1, el)
    ok("C9c small now = 80 - 4 = 76 on the page", rs.get("now") == 76, rs.get("now"))
    ok("C9d large now = 40 - 1 = 39 on the page", rl.get("now") == 39, rl.get("now"))
    ok("C9e the between-counts check: the count-day slip before 14:00 is the previous span's (off -18)", es.get("off") == -18, es.get("off"))
    xs = trial("xrays", lambda: ST.s1214_xrays(dd(2), None, at(2, 14)))
    ok("C9f the reader says what it folded in: 1 without a size, 1 free X-ray", bool(xs) and xs.get("unsized") == 1 and xs.get("free") == 1 and xs.get("") == 0, xs)
    x30 = trial("x30", lambda: ST.s1214_xrays(dd(30)))
    ok("C9g used in 30 days: small 6, large 2 (the void slip never)", bool(x30) and x30.get("8x10") == 6 and x30.get("11x14") == 2, x30)
    xd = trial("xday", lambda: ST.s1214_xrays(dd(2)))
    ok("C9h a plain day still cuts at its end (the old call)", bool(xd) and xd.get("8x10") == 3 and xd.get("11x14") == 1, xd)
    WHO["u"] = U["owner"]
    r = c.get("/stationery/history/%d" % small)
    j = r.get_json(silent=True) or {}
    fn = next((f for f in j.get("facts") or [] if f.get("k") == "In stock now"), {})
    ok("C12a the history's 'In stock now' = the page's (76)", r.status_code == 200 and (fn.get("v") or "").split(" ")[0] == "76", (r.status_code, fn))
    ok("C12b it says why: less 4 X-rays since, 1 without a film size, 1 free X-ray", "less 4 X-rays since" in (fn.get("s") or "")
       and "1 without a film size" in (fn.get("s") or "") and "1 free X-ray" in (fn.get("s") or ""), fn)
    r = c.get("/stationery/history/%d" % large)
    fl = next((f for f in (r.get_json(silent=True) or {}).get("facts") or [] if f.get("k") == "In stock now"), {})
    ok("C12c large: 39, less 1 X-ray", (fl.get("v") or "").split(" ")[0] == "39" and "less 1 X-ray since" in (fl.get("s") or ""), fl)
    r = c.get("/stationery/history/%d" % reg)
    fr = next((f for f in (r.get_json(silent=True) or {}).get("facts") or [] if f.get("k") == "In stock now"), {})
    ok("C12d a regular item's 'In stock now' untouched (50 - 6 = 44)", (fr.get("v") or "").split(" ")[0] == "44", fr)
# C11 -- one 30-day window (day > today - 30) on every reader
with Ctx("owner") as db:
    u30 = trial("used30", lambda: ST._s1356_used30(db)) or {}
    ok("C11a 'used in 30 days' (the list): 3 (the line exactly 30 days old left out)", u30.get(reg) == 3, u30.get(reg))
    o30 = trial("use30", lambda: ST._s1215_use30(db, reg))
    ok("C11b the demand order's 30 days: 3, the same window", o30 == 3, o30)
    st = trial("give", lambda: SG.state(db, nk, 100)) or {}
    ok("C11c NK receipt books given, last 30 days: 1", st.get("n30") == 1, st.get("n30"))
    bs = trial("booking", lambda: SN.booking_state(db, bkg, 100)) or {}
    ok("C11d booking slips used, last 30 days: 1", bs.get("month") == 1, bs.get("month"))
WHO["u"] = U["owner"]
r = c.get("/stationery/history/%d" % reg)
fo = next((f for f in (r.get_json(silent=True) or {}).get("facts") or [] if f.get("k") == "Went out, last 30 days"), {})
ok("C11e the history's 'Went out, last 30 days': 3", (fo.get("v") or "").split(" ")[0] == "3", fo)
for k_ in ("owner", "manager"):
    WHO["u"] = U[k_]
    r = c.get("/stationery")
    h = r.get_data(as_text=True)
    ok("P the one page for %s: %s, no Traceback" % (k_, "200" if k_ == "owner" else "as before"),
       (r.status_code == 200 if k_ == "owner" else r.status_code in (200, 302, 403)) and "Traceback" not in h, r.status_code)
fails = sum(1 for x, _ in R if not x)
print("FAILS %d of %d" % (fails, len(R)))
print("RESULT %s" % ("GREEN" if fails == 0 else "RED"))
shutil.rmtree(work, ignore_errors=True)
sys.exit(1 if fails else 0)
