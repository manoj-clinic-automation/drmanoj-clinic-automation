#!/usr/bin/env python3
"""walk_s1662.py -- S1662_RM_WRITTEN_ONCE: the fold's proof on a made-up root.
    python3 -B walk_s1662.py --live <the app folder> --files <folder holding the rm.py to test>
The real app (every module of the live folder) is run three times on one made-up root and one frozen clock -- the live rm.py twice
(what moves between two equal runs is noise) and the tested one once -- with R&M off, R&M on, and R&M with the vehicles, the quick
log and the diesel on: every R&M page (and every machine page) for the owner, Shavez, reception and no login, the pages' own forms
filled the same way and posted, every POST door with the same forms, the functions each re-bound chain ends in (a quick save of six
services among them), the database after each, the route table, the view names, the schema, the templates and the flags.
GREEN only when the tested file answers byte for byte as the live one. Setup copied from walk_s1651. No live data read or written.
Prints 'FAILS <n> of <m>' and 'RESULT GREEN|RED'. The control (a file with the S1150 doors' part of init dropped) must go red."""
import sys as _sys0
if "--probe" not in _sys0.argv:
    import json as _j, os as _o, re as _r, subprocess as _sp, tempfile as _tf
    def _opt(k, d=None):
        return _sys0.argv[_sys0.argv.index(k) + 1] if k in _sys0.argv else d
    LIVE0, FILES0 = _opt("--live", "/root/assetapp"), _opt("--files")
    W = _tf.mkdtemp(prefix="walk_s1662_"); R0 = []
    def _run(sw, files, out):
        p = _sp.run([_sys0.executable, "-B", "-W", "ignore", _o.path.abspath(__file__), "--probe", "--live", LIVE0, "--files", files, "--out", out],
                    env=dict(_o.environ, EQ_SWITCHES=sw), capture_output=True, text=True, timeout=600)
        return p.returncode == 0 and _o.path.exists(out), (p.stdout + p.stderr)[-600:]
    def _rd(p, k):
        return open(p + ".d/" + _r.sub(r"[^A-Za-z0-9_.-]+", "_", k)[:150], "rb").read().decode("utf-8", "replace").split("\n")
    total = 0
    import concurrent.futures as _cf
    _POOL = _cf.ThreadPoolExecutor(max_workers=3)                  # the three runs of one setting side by side
    for sw in ("off", "on", "mid"):
        a, b, c = ["%s/%s_%s.json" % (W, n, sw) for n in ("old", "old2", "new")]
        _fa, _fc = _POOL.submit(_run, sw, LIVE0, a), _POOL.submit(_run, sw, FILES0 or LIVE0, c)
        _ra = _fa.result()
        oks = [_ra, _run(sw, LIVE0, b), _fc.result()]        # the second live run AFTER the first: what the real clock moves shows as noise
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
        R0.append((all(_r.fullmatch(r"(S\d+_[A-Z0-9_]+|_c0|_a|_b|_init_\w+|_ensure_\w+) \w+", g) and not g.split()[0].endswith("_PLACED") for g in gone) or not FILES0,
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
KIT_FILES = ("rm.py",)
work = tempfile.mkdtemp(prefix="walk_s1662p_")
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




# ================================================================ S789: the probes for rm.py
import hashlib, json
from flask import request as _rq
OUT = opt("--out"); DUMP = OUT + ".d"; os.makedirs(DUMP, exist_ok=True)
H = {}
RM = sys.modules.get("rm")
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
keys = {"off": (), "on": ("rm.on", "rm.vehicles_staff_on", "rm.quick_on", "rm.diesel_on"), "mid": ("rm.on",)}[_SW]
for _k in keys:
    setv(_k, "on")
try:
    rec("seed_vehicles", repr(RM.seed_vehicles(db_path)))
except Exception as e:
    rec("seed_vehicles", "EXC %s" % e)
# made-up machines in the register (two printers, a genset, an AC) for the R&M lists
try:
    con.execute("INSERT OR IGNORE INTO locations(name) VALUES('Clinic walk')")
    _loc = con.execute("SELECT id FROM locations WHERE name='Clinic walk'").fetchone()[0]
    for nm_, cat in (("Printer walk one", "Printer"), ("Printer walk two", "Printer"), ("Genset walk", "Generator"), ("AC walk", "AC"),
                     ("X-ray machine walk", "Medical"), ("Analyser walk", "Lab Equipment"), ("UPS walk", "Power")):
        con.execute("INSERT INTO assets(name, location_id, category, status, created_at) VALUES(?, ?, ?, 'Active', ?)", (nm_, _loc, cat, now))
    con.commit()
except Exception as e:
    con.rollback(); print("assets seed:", e)

try:
    _ids = {r[0]: r[1] for r in con.execute("SELECT name, id FROM assets WHERE name LIKE '%walk%'")}
    con.execute("INSERT INTO service_logs(asset_id, log_date, work, cost, done_by, next_due, created_at) VALUES(?, ?, 'Service', 800, 'Walk fixer', ?, ?)",
                (_ids["Printer walk one"], dd(20), dd(-10), now))
    con.execute("INSERT INTO service_logs(asset_id, log_date, work, cost, done_by, next_due, created_at) VALUES(?, ?, 'Oil change', 1200, 'Walk fixer', ?, ?)",
                (_ids["Genset walk"], dd(40), dd(-25), now))
    con.commit()
    try:
        con.execute("INSERT INTO asset_cover(asset_id, kind, provider, from_day, till_day, cost, by_whom, at) VALUES(?, 'amc', 'Walk AMC', ?, ?, 5000, 'manoj', ?)",
                    (_ids["AC walk"], dd(300), dd(-12), now)); con.commit()
    except Exception as e:
        con.rollback(); print("cover seed:", e)
except Exception as e:
    con.rollback(); print("logs seed:", e)

rules = sorted((r.rule, r.endpoint, ",".join(sorted(m for m in r.methods if m not in ("HEAD", "OPTIONS")))) for r in A.app.url_map.iter_rules())
rec("route_table", "\n".join("%s %s %s" % x for x in rules))
vf = A.app.view_functions
rec("view_names", "\n".join("%s %s.%s" % (k, getattr(v, "__module__", ""), getattr(v, "__name__", "")) for k, v in sorted(vf.items())))
rec("schema", "\n".join(sorted("%s|%s" % r for r in sqlite3.connect(db_path).execute("SELECT name, sql FROM sqlite_master"))))
rec("db0", dbdump())
names = sorted(n for n in dir(RM) if not n.startswith("__"))
rec("st_names", "\n".join("%s %s" % (n, type(getattr(RM, n)).__name__) for n in names))
for n in ("VERSION", "TABLES", "MOUNTED", "FOLDS_TPL", "JOB_TPL", "MAIN_TPL", "QUICK_TPL", "S1151_TPL", "S1221_TPL", "VEH_TPL", "VONE_TPL",
          "S1150_OPENED", "S1150_DOORS"):
    rec("const_" + n, repr(getattr(RM, n, "<absent>")))
for n in sorted(x for x in names if x.endswith("_PLACED")):
    rec("flag_" + n, repr(getattr(RM, n)))
YM = dd(0)[:7]
ARGS = {"asset_id": [1, 2, 3], "jid": [1, 2], "fid": [1], "vkey": ["scooty", "bike", "wagonr"], "aid": [1, 2, 3], "pid": [1], "lid": [1], "id": [1, 2], "key": ["scooty"]}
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
RMR = [r for r in rules if r[0].startswith("/rm") or r[1].startswith(("s1059", "s1072", "s1077", "s1120", "s1124", "s1126", "s1150", "s1151", "s1213", "s1220", "s1221", "s1225", "s1227", "s1228"))]
GETS = [r for r in RMR if "GET" in r[2].split(",")] + [r for r in rules if r[0].startswith("/asset") and "GET" in r[2].split(",") and "<" in r[0] and r[0].count("<") == 1]
POSTS = [r for r in RMR if "POST" in r[2].split(",")]
def call(login, meth, u, data=None):
    WHO["u"] = U.get(login) if login in U else None
    hdr = {"X-Walk-Staff": "reception"} if login == "reception" else {}
    if login == "reception":
        c.set_cookie("clinic_who", "shivani")
    else:
        try: c.delete_cookie("clinic_who")
        except Exception: pass
    return c.get(u, headers=hdr) if meth == "GET" else c.post(u, data=data or {}, headers=hdr)
def probe_gets(tag):
    for login in ("owner", "manager", "reception", None):
        for rule, ep, _m in GETS:
            for u in fill(rule):
                for q in ("", "?old=1", "?view=list", "?m=" + YM, "?all=1"):
                    try:
                        r = call(login, "GET", u + q)
                        rec("%s %s %s%s" % (tag, login, u, q), b"%d|%s|" % (r.status_code, (r.headers.get("Location") or "").encode()) + r.data)
                    except Exception as e:
                        rec("%s %s %s%s" % (tag, login, u, q), "EXC %s: %s" % (type(e).__name__, e))
probe_gets("GET")

from werkzeug.datastructures import MultiDict as _MD
_B = sys.modules.get("batteries")
rec("mount_marks", repr((getattr(getattr(_B, "auto_places", None), "s1223", None), RM.MOUNTED, list(RM.S1150_OPENED))))
def _fn(nm_, f, path="/", login="owner", cookie=None):
    hdrs = {"Cookie": cookie} if cookie else {}
    with A.app.test_request_context(path, headers=hdrs):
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
_assets = [dict(r) for r in con.execute("SELECT * FROM assets ORDER BY id")]
_fn("sync_safe", lambda db: RM.sync_safe(db))
_fn("sync_safe2", lambda db: RM.sync_safe(db))
_fn("hist_q", lambda db: RM._hist_text({"action": "quick_logged", "detail": '{"works": ["Service", "Toner"]}'}))
_fn("hist_s", lambda db: RM._hist_text({"action": "slip_added", "detail": ""}))
_fn("place_sanj", lambda db: RM._place_paper(db, {"id": 0}, "sanj"))
_fn("desk_sanj", lambda db: RM.desk_for_whom(db, {"id": 0}, {"fw": "sanj", "for_whom": "sanj", "whom": "sanj"}, True))
for _a in _assets:
    _fn("folds_%d" % _a["id"], lambda db, _a=_a: str(RM.machine_folds(_a)))
    _fn("jobdef_%d" % _a["id"], lambda db: RM._job_form_defaults(db, True), path="/rm/job/new?machine=%d" % _a["id"])
_fn("qitems_o", lambda db: RM.quick_items(db, True)); _fn("qitems_s", lambda db: RM.quick_items(db, False))
_fn("model_o", lambda db: RM.s1221_model(db, True)); _fn("model_s", lambda db: RM.s1221_model(db, False))
_fn("next_renewal", lambda db: RM.s1372_next_renewal(db)); _fn("console1", lambda db: RM.console_line(db))
_fn("who_rec", lambda db: RM._who(), login="reception", cookie="clinic_who=shivani")
_fn("who_own", lambda db: RM._who())
def _qs(db):
    its = RM.quick_items(db, True)
    out = []
    for it in its[:6]:
        f = _MD([("item", it["k"]), ("work", "Service"), ("work", "Battery"), ("day", dd(1)), ("fw", "clinic"), ("who", "new"), ("new_name", "Walk fixer"), ("new_mobile", "98" + "7" * 8), ("mode", "cash"),
                 ("service", "300"), ("parts", "100"), ("newbat", "")])
        try:
            out.append(RM.quick_save(db, True, f, _MD()))
        except Exception as e:
            out.append("EXC %s: %s" % (type(e).__name__, e))
    return out
_fn("quick_save", _qs)
_fn("model_o2", lambda db: RM.s1221_model(db, True)); _fn("console2", lambda db: RM.console_line(db))

# the pages' own forms, filled the same way in every run, posted once each (owner, then reception)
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
    def handle_endtag(s, t):
        if t == "form": s.cur = None
        if t == "select": s.sel = None
def _val(name, v, ty):
    n = name.lower()
    if v not in (None, ""): return v
    if "date" in n or n in ("day", "on", "when", "from", "to", "next_due", "due"): return dd(1)
    if any(w in n for w in ("amount", "rs", "cost", "price", "paid_rs", "spend")): return "500"
    if any(w in n for w in ("km", "reading", "meter", "litre", "qty")): return "1234"
    if ty == "number": return "2"
    return "walk"
_seen = set(); _done = 0
for login in ("owner", "reception"):
    for rule, ep, _m in GETS:
        for u in fill(rule)[:2]:
            try:
                r = call(login, "GET", u)
            except Exception:
                continue
            if r.status_code != 200: continue
            P = _Forms(); P.feed(r.get_data(as_text=True))
            for fm in P.forms:
                key = (login, fm["action"], tuple(sorted(x[0] for x in fm["f"])))
                if key in _seen or not fm["action"].startswith("/") or _done >= 60: continue
                _seen.add(key); _done += 1
                data = {}
                for x in fm["f"]:
                    nm2, v, ty = (x[0], x[1], x[2]) if len(x) == 3 else (x[0], x[1], "select")
                    if ty == "checkbox": data.setdefault(nm2, v or "1"); continue
                    if ty == "radio" and nm2 in data: continue
                    if ty == "submit": data.setdefault(nm2, v); continue
                    data.setdefault(nm2, _val(nm2, v, ty) if ty != "select" else (v or ""))
                try:
                    rr = call(login, "POST", fm["action"], data)
                    rec("FORM %s %s %s" % (login, fm["action"], ",".join(sorted(data))), b"%d|%s|" % (rr.status_code, (rr.headers.get("Location") or "").encode()) + rr.data)
                except Exception as e:
                    rec("FORM %s %s" % (login, fm["action"]), "EXC %s: %s" % (type(e).__name__, e))
                rec("DB after FORM %s %s %d" % (login, fm["action"], _done), dbdump())
probe_gets("GET-forms")
FORMS = [{}, {"asset_id": "3", "aid": "3", "title": "Walk job", "what": "service", "kind": "service", "note": "walk", "amount": "1200",
              "paid": "1", "day": dd(1), "date": dd(1), "km": "12345", "litres": "2.5", "rs": "200", "vkey": "scooty", "who": "shavez",
              "person": "Walk fixer", "phone": "", "jid": "1", "id": "1", "item": "3", "items": "3", "back": "rm", "go": "save",
              "reading": "1500", "status": "open", "next_due": dd(-30), "q": "printer", "name": "Walk fixer", "role": "fixer"}]
for rule, ep, _m in POSTS:
    for u in fill(rule):
        for i, f in enumerate(FORMS):
            for login in ("owner", "reception"):
                try:
                    r = call(login, "POST", u, f)
                    rec("POST %s %s #%d" % (login, u, i), b"%d|%s|" % (r.status_code, (r.headers.get("Location") or "").encode()) + r.data)
                except Exception as e:
                    rec("POST %s %s #%d" % (login, u, i), "EXC %s: %s" % (type(e).__name__, e))
                rec("DB after POST %s %s #%d" % (login, u, i), dbdump())
probe_gets("GET-after")
with Ctx("owner") as db:
    for nm_, fn in (("tile_owner", lambda: RM.tile_line(db, True)), ("tile_staff", lambda: RM.tile_line(db, False)),
                    ("console", lambda: RM.console_line(db) if RM.console_line.__code__.co_argcount == 1 else RM.console_line(db, True)),
                    ("menu_o", lambda: RM.menu_items("owner")), ("menu_m", lambda: RM.menu_items("manager")),
                    ("quick_items", lambda: RM.quick_items(db)), ("machine_folds", lambda: RM.machine_folds(db, 3) if RM.machine_folds.__code__.co_argcount == 2 else None),
                    ("sync_safe", lambda: RM.sync_safe(db)), ("next_renewal", lambda: RM.s1372_next_renewal(db, 3) if RM.s1372_next_renewal.__code__.co_argcount == 2 else None),
                    ("vsummary", lambda: RM.vsummary(db, "scooty") if RM.vsummary.__code__.co_argcount == 2 else RM.vsummary(db)),
                    ("desk_for_whom", lambda: RM.desk_for_whom(db, 1) if RM.desk_for_whom.__code__.co_argcount == 2 else None)):
        try:
            rec("FN " + nm_, repr(fn()))
        except Exception as e:
            rec("FN " + nm_, "EXC %s: %s" % (type(e).__name__, e))
json.dump(H, open(OUT, "w"), indent=0, sort_keys=True)
print("probes", len(H), "->", OUT)
shutil.rmtree(work, ignore_errors=True)
