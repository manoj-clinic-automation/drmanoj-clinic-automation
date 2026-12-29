#!/usr/bin/env python3
"""walk_s1719_app.py -- S1719: the whole app with the kit's claude_reader.py (S1717's app walk, its kit file swapped) (the Scan App, S806, 29-Dec-2026).
    python3 -B walk_s1719_app.py --live <app folder> [--shared <shared folder>] --files <folder with the three files> [--fix]
The real app (every module of the live folder, the live shared readers) on one made-up root and a frozen clock, run TWICE as it is and
once with the kit's files: renewals of every group and cadence (yearly, 6-monthly, monthly, once, a paper kept), bills on each lane for
the sorting desk; then the route table, every view's name and the schema made at mount; every GET of /renewals and /desk for his login,
Shavez, reception and no login; the renewals and desk doors with fields, the store after each; the functions the folded names carry
(the renewals list, its top, the 08:42 list, the state file, the desk's list, each paper, covers, the hint, a save; the after-the-fact
checks' pass, settle and answer); the three files' command lines. GREEN when every answer and the store are byte for byte as the live
files' (less what moves between the two live runs, said). With --fix: the only answers allowed to differ are those where the live
text said '1 months' and the kit's says '1 month' (F-2106(b)), and at least one must. Prints 'FAILS <n> of <m>', 'RESULT ...'."""
import sys as _sys0
if "--probe" not in _sys0.argv:
    import json as _j, os as _o, subprocess as _sp, tempfile as _tf, concurrent.futures as _cf
    def _opt(k, d=None):
        return _sys0.argv[_sys0.argv.index(k) + 1] if k in _sys0.argv else d
    LIVE0, FILES0, SH0 = _opt("--live", "/root/assetapp"), _opt("--files"), _opt("--shared")
    FIXED = "--fix" in _sys0.argv
    W = _tf.mkdtemp(prefix="walk_s1717_"); R0 = []
    def _run(files, out):
        a = [_sys0.executable, "-B", "-W", "ignore", _o.path.abspath(__file__), "--probe", "--live", LIVE0, "--out", out] + \
            (["--files", files] if files else []) + (["--shared", SH0] if SH0 else [])
        p = _sp.run(a, capture_output=True, text=True, timeout=600)
        return p.returncode == 0 and _o.path.exists(out), (p.stdout + p.stderr)
    V = {"old": None, "old2": None, "new": FILES0}
    with _cf.ThreadPoolExecutor(3) as ex:
        F = {k: ex.submit(_run, f, "%s/%s.json" % (W, k)) for k, f in V.items()}
        RES = {k: f.result() for k, f in F.items()}
    if not all(v[0] for v in RES.values()):
        print("FAIL a run failed -- %s" % [v[1][-900:] for v in RES.values() if not v[0]][0]); print("FAILS 1 of 1"); print("RESULT RED"); _sys0.exit(0)
    D = {k: _j.load(open("%s/%s.json" % (W, k))) for k in V}
    old, new = D["old"], D["new"]
    NOISE = {k for k in old if old[k] != D["old2"].get(k)}
    R0.append((True, "noise between two live runs: %s" % (sorted(NOISE)[:6] or "none")))
    R0.append((set(old) == set(new) and len(new) > 50, "the same %d probes in both" % len(new)))
    FIXOK = set()
    if FIXED:
        import re as _re
        def _fn(k): return _o.path.join(W, "%s.json.d" % "%s", _re.sub(r"[^A-Za-z0-9_.-]+", "_", k)[:150])
        for k in old:
            if k in NOISE or old[k] == new.get(k):
                continue
            try:
                a = open(_fn(k) % "old", "rb").read(); b = open(_fn(k) % "new", "rb").read()
            except OSError:
                continue
            if b"1 months" in a and a.replace(b"1 months", b"1 month") == b:
                FIXOK.add(k)
        R0.append((bool(FIXOK), "F-2106(b): %d answers say '1 month' where the live file said '1 months' (and nothing else in them moved)" % len(FIXOK)))
    for grp, pre in (("the route table, every view's name, the before-request hooks, the schema made at mount", ("route_table", "views", "before_funcs", "schema", "versions")),
                     ("every GET of /renewals and /desk, 4 logins", ("GET ",)), ("the renewals and desk doors, with fields", ("POST ",)),
                     ("the store after each step", ("db ",)), ("the renewals functions (list, top, 08:42 list, state, words)", ("rn ",)),
                     ("the desk functions (list, paper, covers, hint, save)", ("sd ",)), ("the after-the-fact checks (pass, settle, answer)", ("s441 ",)),
                     ("the three files' command lines", ("cli ",))):
        ks = [k for k in old if k.startswith(pre) and k not in NOISE]
        bad = [k for k in ks if old[k] != new.get(k) and k not in FIXOK]
        R0.append((bool(ks) and not bad, "%s: %d, as before%s" % (grp, len(ks), (" -- NOT: %s" % bad[:3]) if bad else "")))
    for ok_, name in R0:
        print(("PASS " if ok_ else "FAIL ") + name)
    nf = sum(1 for x in R0 if not x[0])
    print("FAILS %d of %d" % (nf, len(R0))); print("RESULT " + ("GREEN" if nf == 0 else "RED"))
    import shutil as _sh
    if "--keep" not in _sys0.argv: _sh.rmtree(W, ignore_errors=True)
    else: print("kept", W)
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
LIVE_SH = opt("--shared", os.path.join(os.path.dirname(os.path.abspath(LIVE)), "shared"))
NO_ENV = "--no-env" in sys.argv
KIT_FILES = ("claude_reader.py",)
work = tempfile.mkdtemp(prefix="walk_s1717p_")
APP = os.path.join(work, "app"); os.makedirs(APP)
for f in os.listdir(LIVE):
    p = os.path.join(LIVE, f)
    if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
        shutil.copy2(p, os.path.join(APP, f))      # S1680: the files' own times (widget.js?v=)
for f in KIT_FILES:
    src = os.path.join(FILES, f) if FILES else ""
    if src and os.path.exists(src) and not (NO_ENV and f == "stk_env.py"):
        shutil.copy(src, os.path.join(APP, f))
if NO_ENV and os.path.exists(os.path.join(APP, "stk_env.py")):
    os.remove(os.path.join(APP, "stk_env.py"))
for d in ("uploads", "key", "fin", "shared"):
    os.makedirs(os.path.join(work, d))
for f in os.listdir(LIVE_SH):                                     # the shared readers: live, then the kit's scan_checks_s441.py
    if re.fullmatch(r"[A-Za-z0-9_]+\.py", f):
        shutil.copy2(os.path.join(LIVE_SH, f), os.path.join(work, "shared", f))
if FILES and os.path.exists(os.path.join(FILES, "scan_checks_s441.py")):
    shutil.copy(os.path.join(FILES, "scan_checks_s441.py"), os.path.join(work, "shared", "scan_checks_s441.py"))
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


class Ctx:
    def __init__(s, k): s.k = k

    def __enter__(s):
        s.c = A.app.test_request_context(); s.c.__enter__(); WHO["u"] = U[s.k]; g.user = U[s.k]; return A.get_db()

    def __exit__(s, *a):
        s.c.__exit__(*a)


# ================================================================ S805: the probes for S1690_LICENCES_WRITTEN_ONCE
import hashlib, json
OUT = opt("--out"); DUMP = OUT + ".d"; os.makedirs(DUMP, exist_ok=True)
H = {}


def rec(k, b):
    if isinstance(b, str): b = b.encode("utf-8", "surrogatepass")
    H[k] = hashlib.sha256(b).hexdigest()[:16]; open(os.path.join(DUMP, re.sub(r"[^A-Za-z0-9_.-]+", "_", k)[:150]), "wb").write(b)


_REAL_DAYS = sorted({_RSF("%Y-%m-%d", _RGM(_RT())), _RSF("%Y-%m-%d", _RLT(_RT())), _RSF("%Y-%m-%d", _RGM(_RT() + 60))})
RN = sys.modules.get("renewals_one"); SD = sys.modules.get("sorting_desk"); S441 = getattr(A, "S441", None) or sys.modules.get("scan_checks_s441")
rec("versions", repr([getattr(RN, "VERSION", None), getattr(SD, "VERSION", None), getattr(S441, "VERSION", None), RN is not None, SD is not None, S441 is not None]))
U["reception"] = {"id": 3, "username": "shivani", "display_name": "Shivani", "role": "reception", "active": 1}
con = sqlite3.connect(db_path); con.row_factory = sqlite3.Row
rules = sorted((r.rule, r.endpoint, ",".join(sorted(m for m in r.methods if m not in ("HEAD", "OPTIONS")))) for r in A.app.url_map.iter_rules())
rec("route_table", "\n".join("%s %s %s" % x for x in rules))
rec("views", "\n".join("%s %s.%s" % (k, getattr(v, "__module__", ""), getattr(v, "__qualname__", "")) for k, v in sorted(A.app.view_functions.items())))
rec("before_funcs", "\n".join("%s.%s" % (getattr(f, "__module__", ""), getattr(f, "__qualname__", "")) for f in A.app.before_request_funcs.get(None, [])))
rec("schema", "\n".join("%s %s %s" % tuple(r) for r in con.execute("SELECT type, name, sql FROM sqlite_master ORDER BY type, name")))


def setv(k, v):
    con.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (k, v)); con.commit()


def trycall(key, fn):
    try:
        v = fn()
    except Exception as e:                                            # noqa: BLE001
        v = "EXC %s: %s" % (type(e).__name__, e)
    rec(key, re.sub(r" at 0x[0-9a-f]+", " at 0x", repr(_plain(v))) if not isinstance(v, (str, bytes)) else v)
    return v


def _plain(v):
    if isinstance(v, sqlite3.Row):
        return {k: _plain(v[k]) for k in v.keys()}
    if isinstance(v, dict):
        return {k: _plain(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return type(v)(_plain(x) for x in v) if not hasattr(v, "_fields") else tuple(_plain(x) for x in v)
    return v


ITEMS = [("Car insurance walk", "Vehicle", "2027-01-05", 12), ("Clinic AMC walk", "Clinic", "2027-01-10", 6), ("Lab monthly walk", "NK Pathology", "2027-01-02", 1),
         ("Domain walk", "Clinic", "2027-03-01", 12), ("Once walk", "Civic", "2027-02-01", 0), ("Personal policy walk", "Personal", "2026-12-28", 24),
         ("Three month walk", "Clinic", "2027-01-15", 3)]
IDS = {}
with Ctx("owner") as db:
    for w, gname, till, ev in ITEMS:
        IDS[w] = trycall("rn add %s" % w, lambda: RN.add_item(db, w, gname, till, remind_days=30, every_months=ev, note="walk", source="typed", who="walk"))
    db.commit()
bcols = [r[1] for r in con.execute("PRAGMA table_info(bills)")]
bnn = {r[1]: r for r in con.execute("PRAGMA table_info(bills)")}
BILLS = [dict(vendor="Walk Traders", bill_no="WT-1", bill_date="2026-12-20", total_amount=1180.0, lane="clinic", kind="Consumable", status="draft"),
         dict(vendor="Walk Lab Supplies", bill_no="LS-9", bill_date="2026-12-21", total_amount=5400.0, lane="lab_purchase", kind="Lab", status="captured"),
         dict(vendor="Walk Insurance Co", bill_no="", bill_date="", total_amount=None, lane="other_doc", kind="Document", status="captured",
              ocr_text="Policy renewal premium insurance valid till 05-01-2028 Car insurance walk"),
         dict(vendor="", bill_no="", bill_date="", total_amount=250.0, lane="clinic", kind="Consumable", status="draft"),
         dict(vendor="Walk Traders", bill_no="WT-1", bill_date="2026-12-20", total_amount=1180.0, lane="clinic", kind="Consumable", status="draft")]
BIDS = []
for i, bd in enumerate(BILLS):
    row = {}
    for cname, r in bnn.items():
        if cname == "id":
            continue
        if cname in bd:
            row[cname] = bd[cname]
        elif cname in ("created_at", "captured_at", "uploaded_at"):
            row[cname] = "2026-12-2%d 10:0%d:00" % (2 + i, i)
        elif r[3] and r[4] is None:                                   # NOT NULL without a default
            row[cname] = 0 if "INT" in (r[2] or "").upper() or "REAL" in (r[2] or "").upper() else "walk"
    ks = sorted(row)
    try:
        BIDS.append(con.execute("INSERT INTO bills(%s) VALUES(%s)" % (",".join(ks), ",".join("?" * len(ks))), [row[k] for k in ks]).lastrowid)
    except sqlite3.Error as e:
        rec("seed bill %d" % i, "EXC %s" % e)
con.commit()
rec("seed bills", repr(BIDS))
iid_all = sorted(set(v for v in IDS.values() if isinstance(v, int)))


def fills(rule):
    out = [rule]
    for nm in ("item_id", "bid", "pid", "mail_id", "id"):
        if "<int:%s>" % nm in rule:
            vals = iid_all if nm == "item_id" else (BIDS if nm == "bid" else [1])
            out = [u.replace("<int:%s>" % nm, str(v)) for u in out for v in vals]
    return [re.sub(r"<(?:[a-z]+:)?[a-z_]+>", "1", u) for u in out]


def call(login, meth, u, data=None):
    WHO["u"] = U.get(login) if login in U else None
    return c.get(u) if meth == "GET" else c.post(u, data=data or {})


def resp(r):
    return b"%d|%s|%s|" % (r.status_code, (r.headers.get("Location") or "").encode(), (r.mimetype or "").encode()) + r.data


def dump(tag):
    out = []
    for t in ("renewal_item", "renewal_done", "renewal_nag", "renewal_mail", "renewal_paper", "renewal_desk_no", "renewal_fix", "bills", "scan_question",
              "desk_audit", "paper_payment", "credit_note", "settings"):
        try:
            rows = [tuple(r) for r in con.execute("SELECT * FROM %s ORDER BY 1" % t)]
            if t == "settings":                                       # the app's own random secrets: masked, never printed
                rows = [(r[0], "(masked)") + tuple(r[2:]) if re.search(r"token|secret", str(r[0])) else r for r in rows]
            out.append("%s %r" % (t, rows))
        except sqlite3.Error as e:
            out.append("%s %s" % (t, e))
    txt = "\n".join(out)
    for day in _REAL_DAYS:                                            # a column's SQL default CURRENT_TIMESTAMP (renewal_item.created_at): the real clock
        txt = re.sub(r"'%s \d\d:\d\d:\d\d'" % day, "'(the SQL clock)'", txt)
    rec("db " + tag, txt)


dump("seeded")
URLS = [r[0] for r in rules if "GET" in r[2].split(",") and (r[0].startswith("/renewals") or r[0].startswith("/desk"))]
for login in ("owner", "manager", "reception", None):
    for rule in URLS:
        for u in fills(rule)[:14]:
            for q in ("", "?all=1"):
                try:
                    rec("GET %s %s%s" % (login, u, q), resp(call(login, "GET", u + q)))
                except Exception as e:                                # noqa: BLE001
                    rec("GET %s %s%s" % (login, u, q), "EXC %s: %s" % (type(e).__name__, e))
it = IDS.get("Clinic AMC walk") or 1; iv = IDS.get("Car insurance walk") or 1; b3 = BIDS[2] if len(BIDS) > 2 else 1
POSTS = [("/renewals/one/add", {"what": "Walk added", "grp": "Clinic", "expires_on": "2027-06-01", "remind_days": "30", "every_months": "1"}),
         ("/renewals/one/add", {"what": "", "grp": "Nope"}),
         ("/renewals/one/keep/%d" % it, {"how": "date", "valid_till": "2027-02-10", "back": "/renewals"}),
         ("/renewals/one/keep/%d" % it, {"how": "pick", "pick": "B-9999", "valid_till": "2027-02-10", "back": "/renewals"}),
         ("/renewals/one/renewed/%d" % it, {"new_expiry": "2027-08-10"}),
         ("/renewals/one/done/%d" % iv, {"new_expiry": "2028-01-05", "paper": "later"}),
         ("/renewals/one/desk/no", {"bill_id": str(b3), "item_id": str(iv)}),
         ("/renewals/one/vrow/v1", {"kind": "puc", "valid_till": "2027-05-05", "how": "later", "remind_days": ""}),
         ("/renewals/one/api/due/sent", {}), ("/desk/switch", {"key": "desk.cn", "on": "1"}), ("/desk/awaited/mode", {"supplier_key": "walk", "mode": "monthly"})]
for login in ("manager", "owner"):
    for u, d in POSTS:
        try:
            rec("POST %s %s %s" % (login, u, sorted(d.items())), resp(call(login, "POST", u, d)))
        except Exception as e:                                        # noqa: BLE001
            rec("POST %s %s" % (login, u), "EXC %s: %s" % (type(e).__name__, e))
    dump("after posts %s" % login)
for rule in URLS:
    for u in fills(rule)[:6]:
        rec("GET after owner %s" % u, resp(call("owner", "GET", u)))
with Ctx("owner") as db:
    trycall("rn due_list", lambda: RN.due_list(db))
    trycall("rn section_top all", lambda: RN.section_top(True)); trycall("rn section_top", lambda: RN.section_top(False))
    trycall("rn state_items", lambda: RN.state_items(db))
    trycall("rn every_word", lambda: [RN.every_word(m) for m in (0, 1, 2, 3, 6, 12, 18, 24, None)])
    trycall("rn write_state", lambda: RN.write_state(db, os.path.join(work, "state_walk.json")))
    trycall("rn state file", lambda: open(os.path.join(work, "state_walk.json")).read() if os.path.exists(os.path.join(work, "state_walk.json")) else "none")
    for b in BIDS:
        brow = db.execute("SELECT * FROM bills WHERE id=?", (b,)).fetchone()
        trycall("sd paper_json owner %d" % b, lambda: SD.paper_json(db, brow, True))
        trycall("sd paper_json shavez %d" % b, lambda: SD.paper_json(db, brow, False))
        for mode in ("bill", "estimate", "challan"):
            trycall("sd covers %d %s" % (b, mode), lambda: SD.covers(db, brow, mode))
        trycall("sd hint %d" % b, lambda: SD._hint(db, brow, "walk"))
    trycall("sd waiting owner", lambda: SD.waiting(db, True)); trycall("sd waiting shavez", lambda: SD.waiting(db, False))
    if BIDS:
        trycall("sd save", lambda: SD.save(db, BIDS[0], {"kind": "Consumable", "group": "", "lines": []}))
        db.rollback()
dump("after functions")
if S441 is not None:
    trycall("s441 run_pass", lambda: S441.run_pass(con, upload_dir=os.path.join(work, "uploads")))
    con.commit(); dump("after pass")
    trycall("s441 settle_826", lambda: S441.settle_differing_s826(con)); con.commit()
    trycall("s441 settle_1091", lambda: S441.s1091_settle(con)); con.commit()
    trycall("s441 s1101_pass check", lambda: S441.s1101_pass(con, apply=False)); con.commit()
    if len(BIDS) > 4:
        trycall("s441 refused_pair", lambda: S441._s1091_refused_pair_before(con, BIDS[0], BIDS[4]))
        trycall("s441 apart", lambda: S441.s1091_apart(con, BIDS[0], BIDS[4]))
    for q in [r[0] for r in con.execute("SELECT id FROM scan_question ORDER BY id")][:4] if "scan_question" in [r[0] for r in con.execute("SELECT name FROM sqlite_master")] else []:
        trycall("s441 answer %d" % q, lambda: S441.answer(con, q, "same", "walk"))
    trycall("s441 answer none", lambda: S441.answer(con, 99999, "different", "walk"))
    con.commit(); dump("after checks")
import subprocess as _spw
fresh = os.path.join(work, "fresh.db"); fresh2 = os.path.join(work, "copy.db"); shutil.copy(db_path, fresh2)
for tag, a in (("renewals ensure", [os.path.join(APP, "renewals_one.py"), "--ensure", fresh]), ("renewals selfcheck", [os.path.join(APP, "renewals_one.py"), "--selfcheck"]),
               ("renewals state", [os.path.join(APP, "renewals_one.py"), "--state", fresh, os.path.join(work, "st2.json")]),
               ("renewals wa-check", [os.path.join(APP, "renewals_one.py"), "--wa-check", fresh2]),
               ("checks pass", [os.path.join(work, "shared", "scan_checks_s441.py"), "pass", fresh2, os.path.join(work, "uploads")]),
               ("checks s1101", [os.path.join(work, "shared", "scan_checks_s441.py"), "s1101", "check", fresh2]),
               ("checks usage", [os.path.join(work, "shared", "scan_checks_s441.py")])):
    p = _spw.run([sys.executable, "-B", "-W", "ignore"] + a, capture_output=True, text=True, timeout=120, cwd=APP,
                 env=dict(os.environ, PYTHONPATH=os.path.join(work, "shared") + os.pathsep + APP))
    rec("cli %s" % tag, "%d|%s|%s" % (p.returncode, p.stdout, re.sub(r"0x[0-9a-f]+", "0x", p.stderr[-600:])))
rec("cli fresh schema", "\n".join("%s %s" % tuple(r) for r in sqlite3.connect(fresh).execute("SELECT name, sql FROM sqlite_master ORDER BY name")))
json.dump(H, open(OUT, "w"), indent=0, sort_keys=True)
print("probes", len(H), "->", OUT)
shutil.rmtree(work, ignore_errors=True)
