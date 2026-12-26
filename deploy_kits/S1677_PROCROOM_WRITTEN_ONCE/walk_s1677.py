#!/usr/bin/env python3
"""walk_s1677.py -- the procroom.py fold's proof on a made-up root (S794, plan card c2c, tidy-up 3 of 8).
    python3 -B walk_s1677.py --live <the app folder> --files <folder holding the procroom.py to test>
The real app (every module of the live folder) is run three times on one made-up root and one frozen clock -- the live procroom.py
twice (what moves between two equal runs is noise) and the tested one once -- with the new procedure room off, on (with Yuvika's
challans home and the morning screen for the staff), and on alone: every /procroom page for the owner, Shavez, reception and no
login (ten query forms), the pages' own forms filled and posted, every POST door, the functions each re-bound chain ends in, the
database after each, the route table, the view names, what each page wrapper and the reading step hold, the Jinja globals, the
schema, the templates. GREEN only when the tested file answers byte for byte as the live one. Setup from walk_s1662. No live data.
Prints 'FAILS <n> of <m>' and 'RESULT GREEN|RED'. The control (S1406's part of init dropped) must go red."""
import sys as _sys0
if "--probe" not in _sys0.argv:
    import json as _j, os as _o, re as _r, subprocess as _sp, tempfile as _tf
    def _opt(k, d=None):
        return _sys0.argv[_sys0.argv.index(k) + 1] if k in _sys0.argv else d
    LIVE0, FILES0 = _opt("--live", "/root/assetapp"), _opt("--files")
    W = _tf.mkdtemp(prefix="walk_s1677_"); R0 = []
    def _run(sw, files, out):
        p = _sp.run([_sys0.executable, "-B", "-W", "ignore", _o.path.abspath(__file__), "--probe", "--live", LIVE0, "--files", files, "--out", out],
                    env=dict(_o.environ, EQ_SWITCHES=sw), capture_output=True, text=True, timeout=600)
        return p.returncode == 0 and _o.path.exists(out), (p.stdout + p.stderr)[-600:]
    def _rd(p, k):
        return open(p + ".d/" + _r.sub(r"[^A-Za-z0-9_.-]+", "_", k)[:150], "rb").read().decode("utf-8", "replace").split("\n")
    total = 0
    import concurrent.futures as _cf
    _POOL = _cf.ThreadPoolExecutor(max_workers=int(_opt("--jobs", "3")))
    SETS = tuple(_opt("--settings", "off,on,mid").split(","))
    _JOBS = {}
    for sw in SETS:                                            # the first live run and the tested run of every setting side by side;
        a, b, c = ["%s/%s_%s.json" % (W, n, sw) for n in ("old", "old2", "new")]
        _JOBS[sw] = (_POOL.submit(_run, sw, LIVE0, a), _POOL.submit(_run, sw, FILES0 or LIVE0, c))
    _B = {sw: _POOL.submit(lambda sw=sw: (_JOBS[sw][0].result(), _run(sw, LIVE0, "%s/old2_%s.json" % (W, sw)))[1]) for sw in SETS}
    for sw in SETS:                                            # the second live run starts only AFTER the first: the real clock's moves show as noise
        a, b, c = ["%s/%s_%s.json" % (W, n, sw) for n in ("old", "old2", "new")]
        oks = [_JOBS[sw][0].result(), _B[sw].result(), _JOBS[sw][1].result()]
        if not all(x[0] for x in oks):
            R0.append((False, "switches %s: a run failed -- %s" % (sw, [x[1] for x in oks if not x[0]][0][-300:]))); continue
        A, B, C = (_j.load(open(x)) for x in (a, b, c)); bad = []
        total += len(A)
        noise = set()                                          # the tables the real clock moved between the two live runs (reported)
        for k in sorted(set(A) | set(C)):
            if k == "st_names" or A.get(k) == C.get(k):
                continue
            if k not in A or k not in C:
                bad.append(k); continue
            if k.startswith("DB") or k == "db0":
                la, lb, lc = _rd(a, k), _rd(b, k), _rd(c, k)
                noise.update(x.split(" ")[0] for x, y in zip(la, lb) if x != y)
                if len(la) != len(lc) or any(x == y and x != z for x, y, z in zip(la, lb, lc)):
                    bad.append(k)
            else:
                bad.append(k)
        R0.append((not bad, "switches %s: %d probes; the tested file answers as the live one (noise tables: %s)%s" % (sw, len(A), ",".join(sorted(noise)) or "none", (" -- NOT: %s" % bad[:4]) if bad else "")))
        nm = (_rd(a, "st_names"), _rd(c, "st_names"))
        gone = sorted(set(nm[0]) - set(nm[1]))
        R0.append((all(_r.fullmatch(r"(_?S\d+_[A-Z0-9_]+|_s\d+_init_(was|old)|_s1137_month_view) \w+", g) for g in gone) or not FILES0,
                   "switches %s: no name other modules read is gone (gone: %d, the patch anchors and the init/ensure steps only)" % (sw, len(gone))))
    for ok_, name in R0:
        print(("PASS " if ok_ else "FAIL ") + name)
    nf = sum(1 for x in R0 if not x[0])
    print("FAILS %d of %d" % (nf, len(R0))); print("RESULT " + ("GREEN" if nf == 0 else "RED"))
    import shutil as _sh; _sh.rmtree(W, ignore_errors=True)
    _sys0.exit(0)
# ------------------------------------------------------------------ the probe (one run)
import time as _t0, datetime as _d0, sqlite3 as _sq0
_FIX = _d0.datetime(2026, 12, 26, 6, 0, tzinfo=_d0.timezone.utc).timestamp()   # 26-Dec-2026 11:30 IST, the one clock of every run
_RT, _RLT, _RGM, _RSF = _t0.time, _t0.localtime, _t0.gmtime, _t0.strftime
_t0.time = lambda: _FIX
_t0.localtime = lambda s=None: _RLT(_FIX if s is None else s)
_t0.gmtime = lambda s=None: _RGM(_FIX if s is None else s)
_t0.strftime = lambda f, tt=None: _RSF(f, _RLT(_FIX) if tt is None else tt)
_RD, _RDT = _d0.date, _d0.datetime
class _FD(_RD):
    @classmethod
    def today(cls):
        d = _RD.fromtimestamp(_FIX); return cls(d.year, d.month, d.day)
class _FDT(_RDT):
    @classmethod
    def now(cls, tz=None):
        d = _RDT.fromtimestamp(_FIX, tz); return cls(d.year, d.month, d.day, d.hour, d.minute, d.second, d.microsecond, d.tzinfo)
    @classmethod
    def today(cls):
        return cls.now()
    @classmethod
    def utcnow(cls):
        d = _RDT.utcfromtimestamp(_FIX); return cls(d.year, d.month, d.day, d.hour, d.minute, d.second)
_d0.date, _d0.datetime = _FD, _FDT
_sq0.register_adapter(_FD, lambda v: v.isoformat()); _sq0.register_adapter(_FDT, lambda v: v.isoformat(" "))
import datetime as _dt
import os, re, shutil, sqlite3, sys, tempfile, time


def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
NO_ENV = "--no-env" in sys.argv
KIT_FILES = ("procroom.py",)
work = tempfile.mkdtemp(prefix="walk_s1677p_")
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
fin2_db = os.path.join(work, "fin", "finance_scans.db")
F2 = sqlite3.connect(fin2_db)
F2.executescript("""CREATE TABLE clinic_day_revenue(business_date TEXT);
CREATE TABLE clinic_day_line(business_date TEXT, section TEXT, clinic_id TEXT, patient TEXT);
CREATE TABLE slip(id INTEGER PRIMARY KEY, series TEXT, slip_no INTEGER, day TEXT, clinic_id TEXT NOT NULL DEFAULT '', no_id_name TEXT NOT NULL DEFAULT '',
  state TEXT NOT NULL DEFAULT 'ok', book_id INTEGER NOT NULL DEFAULT 0, logged_at TEXT NOT NULL DEFAULT '');
CREATE TABLE slip_item(id INTEGER PRIMARY KEY, slip_id INTEGER, kind TEXT, service_id INTEGER, name TEXT, side TEXT NOT NULL DEFAULT '', sort INTEGER NOT NULL DEFAULT 0);
CREATE TABLE owner_service(id INTEGER PRIMARY KEY, name TEXT, grp TEXT, kind TEXT, active INTEGER);
CREATE TABLE owner_service_item(id INTEGER PRIMARY KEY, service_id INTEGER, item TEXT, qty REAL, unit TEXT, ask INTEGER NOT NULL DEFAULT 0, sizes TEXT NOT NULL DEFAULT '');
CREATE TABLE patient_ref(id INTEGER PRIMARY KEY, clinic_id TEXT, name TEXT);
CREATE TABLE slip_adjust(id INTEGER PRIMARY KEY, slip_id INTEGER, item_id INTEGER, kind TEXT, state TEXT);""")
F2.executemany("INSERT INTO owner_service VALUES(?,?,?, 'proc', 1)", ((1, "ILI injection", "ILI"), (2, "Plaster cast", "Cast"), (3, "Dressing", "Minor")))
F2.executemany("INSERT INTO owner_service_item(service_id, item, qty, unit, ask, sizes) VALUES(?,?,?,?,?,?)",
               ((1, "Syringe 5ml walk", 1, "piece", 0, ""), (1, "Gloves walk", 1, "pair", 0, ""), (1, "Depomedrol walk", 1, "vial", 1, ""),
                (2, "Fibrecast 3 inch walk", 2, "roll", 1, "3 inch,4 inch"), (2, "Stockinet walk", 1, "roll", 0, ""), (3, "Cotton walk", 1, "packet", 0, "")))
for _d in (2, 1, 0):
    _day = dd(_d)
    if _d: F2.execute("INSERT INTO clinic_day_revenue VALUES(?)", (_day,))
    for _k, (_cid, _svc) in enumerate((("C-W1", 1), ("C-W2", 2), ("C-W3", 3), ("", 1))):
        _sid = F2.execute("INSERT INTO slip(series, slip_no, day, clinic_id, no_id_name, state, logged_at) VALUES('xp', ?, ?, ?, ?, ?, ?)",
                          (1900 + _d * 10 + _k, _day, _cid, "" if _cid else "Walk Noid", "ok" if (_k != 2 or _d != 1) else "void", _day + " 11:00:00")).lastrowid
        F2.execute("INSERT INTO slip_item(slip_id, kind, service_id, name, side, sort) VALUES(?, 'proc', ?, ?, ?, 0)", (_sid, _svc, "svc %d" % _svc, "R" if _k else ""))
        if _cid and (_d or _k < 2):
            F2.execute("INSERT INTO clinic_day_line VALUES(?, 'proc', ?, ?)", (_day, _cid, "Walk Patient %d" % _k))
        if _cid: F2.execute("INSERT INTO patient_ref(clinic_id, name) VALUES(?, ?)", (_cid, "Walk Patient %d" % _k))
F2.commit(); F2.close()
os.environ.update(ASSETS_DB=db_path, ASSETS_UPLOADS=os.path.join(work, "uploads"), SHARED_LIB_DIR=os.path.join(work, "shared"),
                  SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "k"), SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1",
                  CLINIC_PORTAL_DIR=os.path.join(work, "no"), FINANCE_LOCAL_URL="http://127.0.0.1:9",
                  FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "s.json"), READER_WATCH_STATE=os.path.join(work, "r.json"),
                  READER_WATCH_STUB=os.path.join(work, "r.l"), READER_WATCH_ALL_OFF=os.path.join(work, "off"),
                  FINANCE_DB_FOR_STOCK=fin_db, FINANCE_DB_FOR_SCANS=fin2_db,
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




# ================================================================ S794: the probes for procroom.py
import hashlib, json
from flask import request as _rq
OUT = opt("--out"); DUMP = OUT + ".d"; os.makedirs(DUMP, exist_ok=True)
H = {}
PR = sys.modules.get("procroom")
def h(b):
    if isinstance(b, str): b = b.encode("utf-8", "surrogatepass")
    return hashlib.sha256(b).hexdigest()[:16]
def rec(k, b):
    H[k] = h(b); open(os.path.join(DUMP, re.sub(r"[^A-Za-z0-9_.-]+", "_", k)[:150]), "wb").write(b if isinstance(b, bytes) else str(b).encode("utf-8", "surrogatepass"))
def dbdump():
    d = sqlite3.connect(db_path); out = []
    for (t,) in d.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
        rows = d.execute("SELECT * FROM [%s]" % t).fetchall()
        out.append("%s %d %s" % (t, len(rows), h(repr(sorted(map(repr, rows))))))
    d.close(); return "\n".join(out)
_sso0 = A._sso_user
def _walk_sso():
    k = _rq.headers.get("X-Walk-Staff")
    if k:
        return {"id": None, "username": k, "display_name": k.title(), "role": "reception", "active": 1}
    return _sso0()
A._sso_user = _walk_sso
U["reception"] = {"id": 3, "username": "shivani", "display_name": "Shivani", "role": "reception", "active": 1}
_SW = os.environ.get("EQ_SWITCHES", "off")
keys = {"off": (), "on": ("procroom.new_on", "procroom.challan_home", "proc.morning"), "mid": ("procroom.new_on",)}[_SW]
for _k in keys:
    setv(_k, "on")
setv("proc.gloves_box", "50"); setv("proc.morning_from", dd(10)); setv("procroom.orders_from", dd(60) + " 00:00:00")
YM = dd(0)[:7]; D1 = dd(1); D0 = dd(0)
# ---- the procedure room's own made-up rows (each in its own try: a seed that does not fit is reported, the same in every run)
def seed(name, sql, args=()):
    try:
        cur = con.execute(sql, args); con.commit(); return cur.lastrowid
    except Exception as e:
        con.rollback(); rec("seed " + name, "EXC %s: %s" % (type(e).__name__, e)); return None
items = {}
for nm_, unit, rr in (("Syringe 5ml walk", "piece", 20), ("Gloves walk", "box", 2), ("Fibrecast 3 inch walk", "roll", 5), ("Stockinet walk", "roll", None),
                      ("Depomedrol walk", "vial", 3), ("Cotton walk", "packet", 4)):
    items[nm_] = seed("item " + nm_, "INSERT INTO proc_item(name, unit, reorder, made_by, made_at) VALUES(?,?,?, 'walk', ?)", (nm_, unit, rr, now))
seed("slip", "INSERT INTO proc_slip(day, supplier, note, by_whom, at) VALUES(?, 'Yuvika Surgicals', 'walk', 'manoj', ?)", (dd(8), now))
for k, (nm_, q) in enumerate((("Syringe 5ml walk", 50), ("Gloves walk", 4), ("Fibrecast 3 inch walk", 10))):
    seed("line %d" % k, "INSERT INTO proc_line(slip_id, line_no, name, qty, unit, item_id, place, rate, day, ts, at) VALUES(1, ?, ?, ?, '', ?, 'proc', 12, ?, ?, ?)",
         (k + 1, nm_, q, items[nm_], dd(8), at(8, 12), now))
for nm_, q, d in (("Syringe 5ml walk", 30, 6), ("Gloves walk", 2, 6), ("Cotton walk", 0, 3)):
    seed("count " + nm_, "INSERT INTO proc_count(day, item_id, qty, by_whom, at) VALUES(?,?,?, 'shavez', ?)", (dd(d), items[nm_], q, now))
# a scanned Yuvika challan on the desk (clinic lane), and one under Pharmacy (S1406's way home)
for k, (lane, kind, st) in enumerate((("clinic", "Challan", "approved"), ("pharmacy", "Challan", "captured"))):
    bid = seed("bill %d" % k, "INSERT INTO bills(vendor, bill_no, bill_date, status, lane, kind, doc_kind, created_at, subgroup) VALUES('Yuvika Surgicals', '', ?, ?, ?, ?, 'challan', ?, ?)",
               (dd(4), st, lane, kind, now, "proc" if lane == "clinic" else None))
    if bid and lane == "clinic":
        seed("paper", "INSERT INTO proc_paper(bill_id, bill_created_at, role, by_whom, at) VALUES(?, ?, 'slip', 'manoj', ?)", (bid, now, now))
        for j, (nm_, q) in enumerate((("Syringe 5ml walk", 20), ("Unknown walk thing", 3))):
            seed("pline %d" % j, "INSERT INTO proc_line(bill_id, bill_created_at, line_no, name, qty, unit, item_id, place, day, ts, at) VALUES(?,?,?,?,?, '', ?, 'proc', ?, ?, ?)",
                 (bid, now, j + 1, nm_, q, items.get(nm_), dd(4), at(4, 12), now))
# a month photo, read (made-up reading), with its file
_ph = os.path.join(work, "uploads", "procroom_walk.jpg"); open(_ph, "wb").write(b"\xff\xd8walk\xff\xd9")
_rj = json.dumps({"slips": [{"day": dd(3), "lines": [{"name": "Syringe 5ml", "qty": 5, "rate": 12}]}], "lines": [{"name": "Syringe 5ml", "qty": 5, "rate": 12, "amount": 60}], "total": 60})
seed("photo", "INSERT INTO proc_photo(ym, stored, orig_name, md5, bytes, by_whom, at, read_state, read_json, read_at) VALUES(?, ?, 'walk.jpg', 'x', 8, 'manoj', ?, 'read', ?, ?)",
     (YM, os.path.basename(_ph), now, _rj, now))
seed("photo2", "INSERT INTO proc_photo(ym, stored, orig_name, md5, bytes, by_whom, at, read_state) VALUES(?, ?, 'walk2.jpg', 'y', 8, 'manoj', ?, 'failed')", (YM, os.path.basename(_ph), now))
seed("useslip", "INSERT INTO proc_use_slip(slip_ref, slip_no, day, procs, grp, by_whom, at) VALUES('xp:2', 1902, ?, 'ILI injection', 'ILI', 'shavez', ?)", (dd(2), now))
seed("use", "INSERT INTO proc_use(use_slip_id, day, item_id, name, qty, unit, src) VALUES(1, ?, ?, 'Syringe 5ml walk', 2, 'piece', 'kit')", (dd(2), items["Syringe 5ml walk"]))
rules = sorted((r.rule, r.endpoint, ",".join(sorted(m for m in r.methods if m not in ("HEAD", "OPTIONS")))) for r in A.app.url_map.iter_rules())
rec("route_table", "\n".join("%s %s %s" % x for x in rules))
vf = A.app.view_functions
rec("view_names", "\n".join("%s %s.%s" % (k, getattr(v, "__module__", ""), getattr(v, "__qualname__", getattr(v, "__name__", ""))) for k, v in sorted(vf.items())))
def _cells(f):
    try:
        return sorted("%s.%s" % (getattr(c.cell_contents, "__module__", ""), getattr(c.cell_contents, "__qualname__", type(c.cell_contents).__name__))
                      for c in (f.__closure__ or ()))           # what each cell holds (a cell's own name is the fold's to choose)
    except Exception as e:
        return ["EXC %s" % e]
# what each wrapper holds (S1362 / S1410 pages, S1406's reading step): the cell each closure reads
rec("cells_page", repr(_cells(vf["s634_page"])))
for _w in ("s634_page",):
    _f = vf[_w]
    for _d in range(4):
        inner = [c.cell_contents for c in (_f.__closure__ or ()) if callable(getattr(c, "cell_contents", None))]
        rec("cells_%s_%d" % (_w, _d), repr([_cells(x) for x in inner])); 
        if not inner: break
        _f = inner[0]
rec("cells_bg", repr((getattr(A._bg_extract, "__qualname__", ""), _cells(A._bg_extract), getattr(A, "_s1406_bg", None))))
from werkzeug.local import LocalProxy as _LP
rec("jinja_globals", "\n".join("%s %s" % (k, "proxy" if isinstance(v, _LP) else "%s.%s" % (getattr(v, "__module__", ""), getattr(v, "__qualname__", type(v).__name__))) for k, v in sorted(A.app.jinja_env.globals.items(), key=lambda kv: kv[0])))
import types as _ty, flask as _fl
class _AR2(_ty.SimpleNamespace):
    def __getattr__(s, k):                                   # the real app's helpers; never its reading step or the marks
        if k in ("_s1406_bg", "_s1410_page", "_bg_extract"):
            raise AttributeError(k)
        return getattr(A, k)
def _second_mount(with_bg, with_s1236=True):
    ar2 = _AR2(); app2 = _fl.Flask("walk_second_mount"); app2.secret_key = "walk"
    calls = []
    ar2.app, ar2.DB_PATH, ar2.get_db, ar2.page = app2, db_path, A.get_db, A.page
    ar2.owner_required = lambda f: f; ar2.checker_required = lambda f: f
    if with_bg:
        def stub(bid, path, _reading=None):
            calls.append(("stub", bid, path, _reading)); return "stub-result-%s" % bid
        ar2._bg_extract = stub
    out = []
    try:
        if not with_s1236:
            app2.add_url_rule("/x/s634", "s634_page", lambda: "x")
        v = PR.init(ar2); out.append("init -> %r" % (v,))
    except Exception as e:
        out.append("init EXC %s: %s" % (type(e).__name__, e))
    out.append("rules " + " | ".join(sorted("%s %s" % (r.rule, r.endpoint) for r in app2.url_map.iter_rules())))
    out.append("views " + " | ".join("%s=%s" % (k, getattr(f, "__qualname__", "")) for k, f in sorted(app2.view_functions.items())))
    out.append("globals " + " | ".join("%s=%s" % (k, getattr(f, "__qualname__", "")) for k, f in sorted(app2.jinja_env.globals.items(), key=lambda kv: kv[0]) if k.startswith("s1")))
    out.append("flags %r %r" % (getattr(ar2, "_s1406_bg", None), getattr(ar2, "_s1410_page", None)))
    if with_bg:
        try:
            r_ = ar2._bg_extract(999999, "/nonexistent/walk.jpg")
        except Exception as e:
            r_ = "EXC %s: %s" % (type(e).__name__, e)
        out.append("bg -> %r calls %r cells %r" % (r_, calls, _cells(ar2._bg_extract)))
    try:
        out.append("page cells %r" % (_cells(app2.view_functions["s634_page"]),))
        with app2.test_request_context("/procroom?ym=" + YM):
            out.append("page ym -> %s" % h(str(app2.view_functions["s634_page"]())))
    except Exception as e:
        out.append("page EXC %s: %s" % (type(e).__name__, e))
    return "\n".join(out)
for _wb in (True, False):
    rec("second_mount bg=%s" % _wb, _second_mount(_wb))
rec("schema", "\n".join(sorted("%s|%s" % r for r in sqlite3.connect(db_path).execute("SELECT name, sql FROM sqlite_master"))))
rec("db0", dbdump())
names = sorted(n for n in dir(PR) if not n.startswith("__"))
rec("st_names", "\n".join("%s %s" % (n, type(getattr(PR, n)).__name__) for n in names))
for n in ("VERSION", "MOUNTED", "PAGE_TPL", "MORNING_TPL", "S1362_CHECK_TPL", "S1362_STOCK_TPL", "S1362_ORDER_TPL", "S1362_DEF_TPL", "DDL", "S1362_DDL",
          "S1137_DDL", "S1238_DDL", "ADD_COLS"):
    rec("const_" + n, repr(getattr(PR, n, "<absent>")))
try:
    _sw = sys.modules.get("switches"); rec("switch_reg", repr(sorted(str(x) for x in getattr(_sw, "REG", getattr(_sw, "_REG", {})))))
except Exception as e:
    rec("switch_reg", "EXC %s" % e)
ARGS = {"pid": [1, 2], "oid": [1, 2], "bid": [1, 2, 3], "id": [1]}
def fill(rule):
    ps = re.findall(r"<(?:[a-z]+:)?([a-z_]+)>", rule)
    outs = [rule]
    for p in ps:
        new = []
        for u in outs:
            for v in ARGS.get(p, [1]):
                new.append(re.sub(r"<(?:[a-z]+:)?%s>" % p, str(v), u, count=1))
        outs = new
    return outs
PRR = [r for r in rules if r[0].startswith("/procroom")]
GETS = [r for r in PRR if "GET" in r[2].split(",")]
POSTS = [r for r in PRR if "POST" in r[2].split(",")]
OTHER = ["/", "/desk", "/papers", "/scanapp/", "/bills/1", "/bills/2", "/bills/3"]
def call(login, meth, u, data=None):
    WHO["u"] = U.get(login) if login in U else None
    hdr = {"X-Walk-Staff": "reception"} if login == "reception" else {}
    if login == "reception":
        c.set_cookie("clinic_who", "shivani")
    else:
        try: c.delete_cookie("clinic_who")
        except Exception: pass
    return c.get(u, headers=hdr) if meth == "GET" else c.post(u, data=data or {}, headers=hdr)
QS = ("", "?view=old", "?day=" + D1, "?day=" + D0, "?day=" + dd(2), "?slip=1", "?slip=2&day=" + D1 + "&back=/desk", "?ym=" + YM, "?fy=2026", "?all=1")
def probe_gets(tag):
    for login in ("owner", "manager", "reception", None):
        for rule, ep, _m in GETS:
            for u in fill(rule):
                for q in QS:
                    try:
                        r = call(login, "GET", u + q)
                        rec("%s %s %s%s" % (tag, login, u, q), b"%d|%s|" % (r.status_code, (r.headers.get("Location") or "").encode()) + r.data)
                    except Exception as e:
                        rec("%s %s %s%s" % (tag, login, u, q), "EXC %s: %s" % (type(e).__name__, e))
        for u in OTHER:
            try:
                r = call(login, "GET", u)
                rec("%s %s %s" % (tag, login, u), b"%d|%s|" % (r.status_code, (r.headers.get("Location") or "").encode()) + r.data)
            except Exception as e:
                rec("%s %s %s" % (tag, login, u), "EXC %s: %s" % (type(e).__name__, e))
probe_gets("GET")
from werkzeug.datastructures import MultiDict as _MD
def _fn(nm_, f, path="/", login="owner"):
    with A.app.test_request_context(path):
        from flask import g as _g
        WHO["u"] = U[login]; _g.user = U[login]
        db = A.get_db()
        try:
            v = f(db)
            try: db.commit()
            except Exception: pass
            rec("FN " + nm_, repr(v))
        except Exception as e:
            rec("FN " + nm_, "EXC %s: %s" % (type(e).__name__, e))
    rec("DB after FN " + nm_, dbdump())
for d_ in (dd(2), D1, D0):
    _fn("fin_day " + d_, lambda db, d_=d_: PR.fin_day(d_, [i for i in PR.item_rows(db) if i["state"] in ("active", "rare")]))
    _fn("fin_day0 " + d_, lambda db, d_=d_: PR.fin_day(d_, []))
    _fn("mview " + d_, lambda db, d_=d_: PR.morning_view(db, d_))
    _fn("day_arg " + d_, lambda db, d_=d_: PR._day_arg(d_))
_fn("day_arg x", lambda db: (PR._day_arg(""), PR._day_arg("2099-01-01"), PR._day_arg("bad")))
_fn("waiting", lambda db: PR.waiting_papers(db))
_fn("in_unit", lambda db: [PR._in_unit(db, {"unit": u1}, q, u2) for u1, q, u2 in (("box", 4, "pair"), ("piece", 3, "piece"), ("box", None, "pair"), ("roll", 2, "pair"))])
_fn("month_view", lambda db: PR.month_view(db, YM)); _fn("taken", lambda db: PR.taken_scans(db))
_fn("menu", lambda db: (PR.menu_items("owner"), PR.menu_items("manager"), PR.menu_items("reception")))
_fn("last_counts", lambda db: PR.last_counts(db))
def _save(db, day):
    v = PR.morning_view(db, day)
    f = _MD([("day", day)])
    for s in (v.get("todo") or []):
        for k in ("ref", "no"):
            if k in s: f.add("slip", str(s[k]))
    try:
        return PR.save_morning(db, day, f, "shavez")
    except TypeError:
        return PR.save_morning(db, day, f)
_fn("save_morning " + D1, lambda db: _save(db, D1)); _fn("mview after " + D1, lambda db: PR.morning_view(db, D1))
_fn("remove_photo", lambda db: PR.remove_photo(db, 2, "manoj")); _fn("month_view2", lambda db: PR.month_view(db, YM))
# the pages' own forms, filled the same way in every run, posted once each (owner, then manager)
from html.parser import HTMLParser as _HP
class _Forms(_HP):
    def __init__(s): super().__init__(); s.forms = []; s.cur = None; s.sel = None
    def handle_starttag(s, t, a):
        a = dict(a)
        if t == "form" and (a.get("method") or "").lower() == "post":
            s.cur = {"action": a.get("action") or "", "f": []}; s.forms.append(s.cur)
        elif s.cur is not None and t == "input" and a.get("name"):
            ty = (a.get("type") or "text").lower()
            if ty in ("submit", "button", "file", "image"):
                if ty == "submit" and a.get("value") is not None: s.cur["f"].append((a["name"], a.get("value"), "submit"))
                return
            s.cur["f"].append((a["name"], a.get("value"), ty))
        elif s.cur is not None and t == "textarea" and a.get("name"):
            s.cur["f"].append((a["name"], None, "text"))
        elif s.cur is not None and t == "select" and a.get("name"):
            s.sel = [a["name"], None]; s.cur["f"].append(s.sel)
        elif s.sel is not None and t == "option" and s.sel[1] is None and (a.get("value") or "") != "":
            s.sel[1] = a.get("value")
        elif s.cur is not None and t == "button" and a.get("name") and a.get("value") is not None and not a.get("formaction"):
            s.cur["f"].append((a["name"], a.get("value"), "submit"))
    def handle_endtag(s, t):
        if t == "form": s.cur = None
        if t == "select": s.sel = None
def _val(name, v, ty):
    n = name.lower()
    if v not in (None, ""): return v
    if "date" in n or n in ("day", "on", "when", "from", "to"): return D1
    if any(w in n for w in ("amount", "rate", "rs", "cost", "price")): return "15"
    if any(w in n for w in ("qty", "count", "n_", "reorder")) or ty == "number": return "3"
    return "walk"
_seen = set(); _done = 0
for login in ("owner", "manager"):
    for rule, ep, _m in GETS:
        for u in fill(rule)[:2]:
            for q in ("", "?day=" + D1, "?view=old"):
                try:
                    r = call(login, "GET", u + q)
                except Exception:
                    continue
                if r.status_code != 200: continue
                P = _Forms(); P.feed(r.get_data(as_text=True))
                for fm in P.forms:
                    key = (login, fm["action"], tuple(sorted(x[0] for x in fm["f"])))
                    if key in _seen or not fm["action"].startswith("/") or _done >= 90: continue
                    _seen.add(key); _done += 1
                    data = _MD()
                    have = set()
                    for x in fm["f"]:
                        nm2, v, ty = (x[0], x[1], x[2]) if len(x) == 3 else (x[0], x[1], "select")
                        if ty == "radio" and nm2 in have: continue
                        if ty == "submit" and nm2 in have: continue
                        have.add(nm2)
                        data.add(nm2, (v or "1") if ty == "checkbox" else (v if ty == "submit" else (_val(nm2, v, ty) if ty != "select" else (v or ""))))
                    try:
                        rr = call(login, "POST", fm["action"], data)
                        rec("FORM %s %s %s" % (login, fm["action"], ",".join(sorted(set(data.keys())))), b"%d|%s|" % (rr.status_code, (rr.headers.get("Location") or "").encode()) + rr.data)
                    except Exception as e:
                        rec("FORM %s %s" % (login, fm["action"]), "EXC %s: %s" % (type(e).__name__, e))
                    rec("DB after FORM %s %s %d" % (login, fm["action"], _done), dbdump())
rec("forms_posted", str(_done))
probe_gets("GET-forms")
FORMS = [{}, {"day": D1, "item": "1", "item_id": "1", "id": "1", "pid": "1", "bid": "2", "oid": "1", "qty": "4", "count": "4", "rate": "15", "name": "Walk new thing",
              "unit": "piece", "reorder": "5", "text": "walk order", "how": "copied", "ym": YM, "back": "/procroom", "to": "on", "on": "1", "slip": "1",
              "only": "1", "r1_name": "Syringe 5ml walk", "r1_item": "1", "r1_qty": "2", "go": "save", "copy_from": "1", "proc": "1"}]
for rule, ep, _m in POSTS:
    for u in fill(rule):
        for i, f in enumerate(FORMS):
            for login in ("owner", "manager", "reception"):
                try:
                    r = call(login, "POST", u, f)
                    rec("POST %s %s #%d" % (login, u, i), b"%d|%s|" % (r.status_code, (r.headers.get("Location") or "").encode()) + r.data)
                except Exception as e:
                    rec("POST %s %s #%d" % (login, u, i), "EXC %s: %s" % (type(e).__name__, e))
                rec("DB after POST %s %s #%d" % (login, u, i), dbdump())
probe_gets("GET-after")
_fn("waiting2", lambda db: PR.waiting_papers(db)); _fn("month_view3", lambda db: PR.month_view(db, YM))
json.dump(H, open(OUT, "w"), indent=0, sort_keys=True)
print("probes", len(H), "->", OUT)
shutil.rmtree(work, ignore_errors=True)
