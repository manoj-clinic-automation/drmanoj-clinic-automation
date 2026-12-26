#!/usr/bin/env python3
"""walk_s1656.py -- S1656_STATIONERY_WRITTEN_ONCE: the fold's proof on a made-up root.
    python3 -B walk_s1656.py --live <the app folder> --files <folder holding the stationery.py to test>
The real app (every module of the live folder) is run three times on one made-up root and one frozen clock -- the live stationery.py
twice (what moves between two equal runs is noise) and the tested one once -- with the switches off, all on, and all on but the one
page: every route's page for the owner, for Shavez and for no login, every POST door of the page with the same forms, the functions
each re-bound chain ends in, the database after each, the route table, the view names, the schema and the module's constants.
GREEN only when the tested file answers byte for byte as the live one. Setup copied from walk_s1651. No live data read or written.
Prints 'FAILS <n> of <m>' and 'RESULT GREEN|RED'. The control (a file with one layer dropped) must go red."""
import sys as _sys0
if "--probe" not in _sys0.argv:
    import json as _j, os as _o, re as _r, subprocess as _sp, tempfile as _tf
    def _opt(k, d=None):
        return _sys0.argv[_sys0.argv.index(k) + 1] if k in _sys0.argv else d
    LIVE0, FILES0 = _opt("--live", "/root/assetapp"), _opt("--files")
    W = _tf.mkdtemp(prefix="walk_s1656_"); R0 = []
    def _run(sw, files, out):
        p = _sp.run([_sys0.executable, "-B", "-W", "ignore", _o.path.abspath(__file__), "--probe", "--live", LIVE0, "--files", files, "--out", out],
                    env=dict(_o.environ, EQ_SWITCHES=sw), capture_output=True, text=True, timeout=600)
        return p.returncode == 0 and _o.path.exists(out), (p.stdout + p.stderr)[-600:]
    def _rd(p, k):
        return open(p + ".d/" + _r.sub(r"[^A-Za-z0-9_.-]+", "_", k)[:150], "rb").read().decode("utf-8", "replace").split("\n")
    total = 0
    for sw in ("off", "on", "mid"):
        a, b, c = ["%s/%s_%s.json" % (W, n, sw) for n in ("old", "old2", "new")]
        oks = [_run(sw, LIVE0, a), _run(sw, LIVE0, b), _run(sw, FILES0 or LIVE0, c)]
        if not all(x[0] for x in oks):
            R0.append((False, "switches %s: a run failed -- %s" % (sw, [x[1] for x in oks if not x[0]][0][-300:]))); continue
        A, B, C = (_j.load(open(x)) for x in (a, b, c)); bad = []
        total += len(A)
        for k in sorted(set(A) | set(C)):
            if k == "st_names" or A.get(k) == C.get(k):
                continue
            if k not in A or k not in C:
                bad.append(k); continue
            if k.startswith("DB") or k == "db0":
                la, lb, lc = _rd(a, k), _rd(b, k), _rd(c, k)
                if len(la) != len(lc) or any(x == y and x != z for x, y, z in zip(la, lb, lc)):
                    bad.append(k)
            else:
                bad.append(k)
        R0.append((not bad, "switches %s: %d probes; the tested file answers as the live one%s" % (sw, len(A), (" -- NOT: %s" % bad[:4]) if bad else "")))
        nm = (_rd(a, "st_names"), _rd(c, "st_names"))
        gone = sorted(set(nm[0]) - set(nm[1]))
        R0.append((all(g.split()[0] in ("S1371_CHECK_ADD", "_C_NEW_S1215", "_C_OLD_S1215", "_S1371_CARD", "_i1371", "_j1371", "_s1214_stock_tpl",
                                        "_s1260_cut", "_s1260_sets_tpl", "_s1260_top_tpl") for g in gone) or not FILES0,
                   "switches %s: no name other modules read is gone (gone: %d, the template cutters only)" % (sw, len(gone))))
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
KIT_FILES = ("stationery.py",)
work = tempfile.mkdtemp(prefix="walk_s1656p_")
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




# ================================================================ S789: the probes
import hashlib, json
OUT = opt("--out"); DUMP = OUT + ".d"; os.makedirs(DUMP, exist_ok=True)
H = {}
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
_SW = os.environ.get("EQ_SWITCHES", "off")
if _SW in ("on", "mid"):
    for _k in ("stationery.one_page", "stationery.one_page_staff", "stationery.order_on", "stationery.page_on", "stationery.many",
               "stationery.issue_on", "stationery.give_books"):
        if _SW == "on" or "one_page" not in _k:
            setv(_k, "on")
# a little more made-up data: a set, an order line, a print for the OPD slip
try:
    oid = item("OPD slip walk", "numbered", "reception", "opd", unit="book")
    xpid = item("X-ray slip walk", "numbered", "xray", "xp", unit="book")
    con.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, note, by_whom, at, state) VALUES(?, 1801, 2200, ?, 'walk', 'manoj', ?, '')", (xpid, dd(40), now))
    con.execute("UPDATE stationery_item SET low_level=1000 WHERE id IN (?, ?)", (small, large))
    con.execute("INSERT INTO stk_use(place, item_id, word, by_whom, at) VALUES('reception', ?, 'Walk word', 'manoj', ?)", (reg, now))
    _ret = item("Walk word2", "regular", "clinic", "")
    con.execute("UPDATE stationery_item SET active=0 WHERE id=?", (_ret,))
    con.execute("INSERT INTO stk_use(place, item_id, word, by_whom, at) VALUES('clinic', ?, 'walk word2', 'manoj', ?)", (reg, now))
    con.execute("INSERT OR REPLACE INTO stk_shelf(item_id, place, label, from_day, by_whom, at) VALUES(?, 'lab', '', ?, 'manoj', ?)", (reg, dd(20), now))
    con.execute("INSERT INTO stk_shelf_count(item_id, place, counted, day, ts, by_whom, at) VALUES(?, 'lab', 9, ?, ?, 'manoj', ?)", (reg, dd(12), at(12, 12), now))
    con.execute("INSERT INTO stationery_move(item_id, qty, place, day, ts, by_whom, at) VALUES(?, 4, 'lab', ?, ?, 'shavez', ?)", (reg, dd(8), at(8, 12), now))
    con.execute("INSERT INTO stk_shelf_count(item_id, place, counted, day, ts, by_whom, at) VALUES(?, 'lab', 6, ?, ?, 'manoj', ?)", (reg, dd(3), at(3, 12), now))
    _F = sqlite3.connect(fin_db)
    for _i, _n in enumerate((5101, 5102, 5103, 5104, 5106, 5110)):
        _F.execute("INSERT INTO physio_session(slip_no, day, voided_at) VALUES(?, ?, '')", (_n, dd(20 - 3 * _i)))
    _F.commit(); _F.close()
    con.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, note, by_whom, at, state) VALUES(?, 18401, 18800, ?, 'walk', 'manoj', ?, '')", (oid, dd(40), now))
    con.commit()
except Exception as e:
    print("seed extra:", e)
rules = sorted((r.rule, r.endpoint, ",".join(sorted(m for m in r.methods if m not in ("HEAD", "OPTIONS")))) for r in A.app.url_map.iter_rules())
rec("route_table", "\n".join("%s %s %s" % x for x in rules))
vf = A.app.view_functions
rec("view_names", "\n".join("%s %s.%s" % (k, getattr(v, "__module__", ""), getattr(v, "__name__", "")) for k, v in sorted(vf.items())))
rec("schema", "\n".join(sorted("%s|%s" % r for r in sqlite3.connect(db_path).execute("SELECT name, sql FROM sqlite_master"))))
rec("db0", dbdump())
_cp = sys.modules.get("clinic_papers")
rec("mount_marks", repr((getattr(getattr(_cp, "_page_ok", None), "_s1649", None), getattr(ST, "MOUNTED", None),
                         sorted(k for k in sys.modules if k.startswith(("stk_", "scanapp_home"))))))
# module-level names of stationery and the stk modules that re-bind them
names = sorted(n for n in dir(ST) if not n.startswith("__"))
rec("st_names", "\n".join("%s %s" % (n, type(getattr(ST, n)).__name__) for n in names if not n.startswith("_s1") or not n.endswith("_old")))
for n in ("VERSION", "PLACES", "PLACE_WORD", "ONE_PLACES", "SETS_S1215", "SET_WORD_S1215", "ENV_PRINT_S1364", "S1214_ON", "S1215_ON", "S1260_ON",
          "S1214_STOCK_TPL", "S1214_TOP_TPL", "SETS_TPL_S1215", "S1371_CHECK_TPL", "S1260_TPL_OK", "MOUNTED", "PARTS_S1356", "PARTS_S1371"):
    rec("const_" + n, repr(getattr(ST, n, "<absent>")))
ids = [r[0] for r in con.execute("SELECT id FROM stationery_item ORDER BY id")]
ARGS = {"sid": [1, 2], "oid": [1, 2], "bid": [1, 2], "iid": ids[:8], "item_id": ids[:8], "id": ids[:8]}
def fill(rule):
    ps = re.findall(r"<(?:[a-z]+:)?([a-z_]+)>", rule)
    if not ps: return [rule]
    outs = [rule]
    for p in ps:
        new = []
        for u in outs:
            for v in ARGS.get(p, [1]):
                new.append(re.sub(r"<(?:[a-z]+:)?%s>" % p, str(v), u, count=1))
        outs = new
    return outs
GETS = [r for r in rules if "GET" in r[2].split(",") and (r[0].startswith("/stationery") or r[0] in ("/", "/scanapp", "/home"))]
def client_as(k):
    WHO["u"] = U[k] if k else None
    return c
for login in ("owner", "manager", None):
    for rule, ep, _m in GETS:
        for u in fill(rule):
            for q in ("", "?lang=en", "?one=1", "?all=1"):
                cl = client_as(login)
                try:
                    r = cl.get(u + q)
                    rec("GET %s %s%s" % (login, u, q), b"%d|%s|" % (r.status_code, (r.headers.get("Location") or "").encode()) + r.data)
                except Exception as e:
                    rec("GET %s %s%s" % (login, u, q), "EXC %s: %s" % (type(e).__name__, e))
# the functions every chain ends in, called directly
TODAY = dd(0); YM = TODAY[:7]
with Ctx("owner") as db:
    for nm, fn in (("stock_book", lambda: ST.stock_book(db)), ("inventory", lambda: ST.inventory(db, YM)), ("model", lambda: ST.s1214_model(db)),
                   ("sets", lambda: ST.s1215_sets(db)), ("sets_ym", lambda: ST.s1215_sets(db, YM)), ("order_rows", lambda: ST.s1215_order_rows(db)),
                   ("rows_m", lambda: ST.s1356_rows(db, YM)), ("console", lambda: ST.s1357_console_lines(db)), ("slips", lambda: ST.s1214_slips(_dt.date.fromisoformat(TODAY))),
                   ("may_sort_o", lambda: ST.may_sort(db)), ("may_sort_m", lambda: ST.may_sort(db, "manager")), ("xrays", lambda: ST.s1214_xrays(dd(30))),
                   ("back", lambda: ST._back({"back": "/stationery/sort"})), ("back2", lambda: ST._back({})),
                   ("back3", lambda: ST._back({"back": "view", "id": "3"})), ("back4", lambda: ST._back({"back": "order:2:5"})),
                   ("back5", lambda: ST._back({"back": "stock"})),
                   ("many_page", lambda: ST.many_page(db, "", "")), ("many_page2", lambda: ST.many_page(db, "saved", "issue"))):
        try:
            rec("FN " + nm, repr(fn()))
        except Exception as e:
            rec("FN " + nm, "EXC %s: %s" % (type(e).__name__, e))
    for nm, fn in (("add_item_word", lambda: ST.add_item(db, "Walk word", "piece", 5, 3, "manoj", None)),
                   ("resolve_word", lambda: ST.resolve_product(db, "walk  WORD", "piece", "manoj", None)),
                   ("add_item", lambda: ST.add_item(db, "Walk pad new", "piece", 5, 3, "manoj", None)),
                   ("resolve", lambda: ST.resolve_product(db, "Walk pad new", "piece", "manoj", None)),
                   ("resolve2", lambda: ST.resolve_product(db, "Brand new thing walk", "piece", "manoj", None)),
                   ("resolve_word2", lambda: ST.resolve_product(db, "Walk  word2", "piece", "manoj", None)),
                   ("issue", lambda: ST.issue(db, ids[2], 1, "reception", "manoj")),
                   ("issue_counted", lambda: ST.issue(db, ids[0], 1, "xray", "manoj"))):
        try:
            rec("FN " + nm, repr(fn())); db.commit()
        except Exception as e:
            rec("FN " + nm, "EXC %s: %s" % (type(e).__name__, e))
        rec("DB after FN " + nm, dbdump())
def _boom(*a, **k):
    raise RuntimeError("made-up failure of the S1357 screen")
with Ctx("owner") as db:
    _keep = ST.s1357_issue_rows; ST.s1357_issue_rows = _boom
    try:
        rec("FN many_fallback", repr(ST.many_page(db, "ok", None)))
    except Exception as e:
        rec("FN many_fallback", "EXC %s: %s" % (type(e).__name__, e))
    finally:
        ST.s1357_issue_rows = _keep
# every POST door of the page, as the owner, the same forms in the same order
POSTS = [r for r in rules if "POST" in r[2].split(",") and r[0].startswith("/stationery")]
FORMS = [{}, {"item": str(ids[2]), "qty": "2", "place": "reception", "back": "/stationery", "n": "5", "counted": "7", "name": "Walk thing",
              "unit": "piece", "rate": "3", "low": "2", "kind": "regular", "from_no": "18801", "to_no": "19200", "state": "", "sid": "1",
              "months": "1", "start": YM, "do": "edit", "id": str(ids[2]), "iid": str(ids[2]), "word": "walk", "day": TODAY, "one": "1"}]
for rule, ep, _m in POSTS:
    for u in fill(rule):
        for i, f in enumerate(FORMS):
            cl = client_as("owner")
            try:
                r = cl.post(u, data=f)
                rec("POST %s #%d" % (u, i), b"%d|%s|" % (r.status_code, (r.headers.get("Location") or "").encode()) + r.data)
            except Exception as e:
                rec("POST %s #%d" % (u, i), "EXC %s: %s" % (type(e).__name__, e))
            rec("DB after POST %s #%d" % (u, i), dbdump())
for rule, ep, _m in GETS:
    for u in fill(rule):
        for login in ("owner", "manager"):
            cl = client_as(login); r = cl.get(u)
            rec("GET-after %s %s" % (login, u), b"%d|" % r.status_code + r.data)
json.dump(H, open(OUT, "w"), indent=0, sort_keys=True)
print("probes", len(H), "->", OUT)
shutil.rmtree(work, ignore_errors=True)
