#!/usr/bin/env python3
"""walk_s1729_app.py -- S1729: the whole app with the kit's asset_register.py (S1719's app walk, its probes the reading step's) (the Scan App, S820, 30-Dec-2026).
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
    W = _tf.mkdtemp(prefix="walk_s1729_"); R0 = []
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
    R0.append((len(NOISE) < 40, "noise between two live runs: %d -- %s" % (len(NOISE), sorted(NOISE)[:8] or "none")))
    R0.append((set(old) == set(new) and len(new) > 50, "the same %d probes in both" % len(new)))
    FIXOK = {k for k in old if k.startswith(("rd10 ", "db rd10"))}
    if FIXED:
        moved = sorted(k for k in FIXOK if old[k] != new.get(k))
        R0.append((bool(moved), "F-2011: the placeholder paper's answers moved (%s) -- and nothing else may" % (moved or "none")))
        try:
            it = open(_o.path.join(W, "new.json.d", "rd10_items")).read()
            R0.append(("unreadable" not in it and "Illegible" not in it and "???" not in it and "Gloves walk" in it, "F-2011: its placeholder lines are not items; the real line is -- %s" % it[:160]))
        except OSError:
            R0.append((False, "F-2011: the placeholder paper's items not found"))
    else:
        FIXOK = set()
    for grp, pre in (("the route table, every view's name, the request hooks, the schema made at mount, procroom's hook", ("route_table", "views", "before_funcs", "after_funcs", "schema", "proc hook")),
                     ("the nine papers through intake and the reading step (result, every request, the rows after)", ("rd0", "db rd0")),
                     ("the folded names called straight", ("fn ",)), ("the store after the nine, the calls, the pages", ("db after",)),
                     ("every GET of /, /bills, /intake, /desk, /papers, /admin, /procroom, 4 logins", ("GET ",)),
                     ("the placeholder paper (F-2011)", ("rd10 ", "db rd10"))):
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
KIT_FILES = ("asset_register.py",)
work = tempfile.mkdtemp(prefix="walk_s1729p_")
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


# ================================================================ S820: the probes for S1729_APP_READING_ONCE
import hashlib, json, io as _io, urllib.request as _ur, threading as _th, secrets as _secrets
OUT = opt("--out"); DUMP = OUT + ".d"; os.makedirs(DUMP, exist_ok=True)
H = {}


def rec(k, b):
    if isinstance(b, str): b = b.encode("utf-8", "surrogatepass")
    H[k] = hashlib.sha256(b).hexdigest()[:16]; open(os.path.join(DUMP, re.sub(r"[^A-Za-z0-9_.-]+", "_", k)[:150]), "wb").write(b)


_REAL_DAYS = sorted({_RSF("%Y-%m-%d", _RGM(_RT())), _RSF("%Y-%m-%d", _RLT(_RT())), _RSF("%Y-%m-%d", _RGM(_RT() + 60))})
U["reception"] = {"id": 3, "username": "shivani", "display_name": "Shivani", "role": "reception", "active": 1}
con = sqlite3.connect(db_path); con.row_factory = sqlite3.Row
rules = sorted((r.rule, r.endpoint, ",".join(sorted(m for m in r.methods if m not in ("HEAD", "OPTIONS")))) for r in A.app.url_map.iter_rules())
rec("route_table", "\n".join("%s %s %s" % x for x in rules))
rec("views", "\n".join("%s %s.%s" % (k, getattr(v, "__module__", ""), getattr(v, "__qualname__", "")) for k, v in sorted(A.app.view_functions.items())))
rec("before_funcs", "\n".join("%s.%s" % (getattr(f, "__module__", ""), getattr(f, "__qualname__", "")) for f in A.app.before_request_funcs.get(None, [])))
rec("after_funcs", "\n".join("%s.%s" % (getattr(f, "__module__", ""), getattr(f, "__qualname__", "")) for f in A.app.after_request_funcs.get(None, [])))
rec("schema", "\n".join("%s %s %s" % tuple(r) for r in con.execute("SELECT type, name, sql FROM sqlite_master ORDER BY type, name")))
rec("proc hook", repr([bool(getattr(A, "_s1406_bg", False)), getattr(A._bg_extract_before_s754, "__module__", ""), getattr(A._bg_extract_before_s754, "__qualname__", ""),
                       [getattr(A, n).__module__ for n in ("_bg_extract", "_s550_claude", "_dup_by_triple", "_dup_after_ocr", "_pass_s441", "_s973_heal", "_s601_asked")]]))
# ---- no thread, no timer, no random name: every reading runs in line, the same in every run
class _SyncThread:
    def __init__(s, group=None, target=None, name=None, args=(), kwargs=None, daemon=None):
        s.t, s.a, s.k = target, args, kwargs or {}
    def start(s):
        try:
            s.t(*s.a, **s.k)
        except Exception as e:                                        # noqa: BLE001
            TIMERS.append("thread raised %s" % type(e).__name__)
    def join(s, *a): pass
    def is_alive(s): return False
TIMERS = []
class _NoTimer:
    def __init__(s, interval, function, args=None, kwargs=None):
        TIMERS.append("timer %s %s %r" % (interval, getattr(function, "__name__", "?"), args))
    def start(s): pass
    def cancel(s): pass
    daemon = True
_th.Thread, _th.Timer = _SyncThread, _NoTimer
_NAMES = [0]
def _tok(n=16):
    _NAMES[0] += 1; return ("%0*d" % (2 * (n or 16), _NAMES[0]))
_secrets.token_hex = _tok
# ---- the made-up reader: the paper's answer for every reading prompt; '{}' for any other question; nothing leaves the machine
SENT = []; CUR = {"ans": {}}
class _Resp(_io.BytesIO):
    def __init__(s, code, obj): super().__init__(json.dumps(obj).encode()); s.status = code
    def __enter__(s): return s
    def __exit__(s, *a): return False
def _fake(req, timeout=None):
    body = json.loads(req.data.decode())
    txt = " ".join(c.get("text", "") for m in body.get("messages", []) for c in m.get("content", []) if isinstance(c, dict) and c.get("type") == "text")
    reading = "You are reading ONE scanned paper" in txt
    SENT.append([body.get("model"), body.get("max_tokens"), hashlib.sha256(txt.encode()).hexdigest()[:10], reading])
    d = CUR["ans"] if reading else {}
    return _Resp(200, {"content": [{"type": "text", "text": "```json\n" + json.dumps(d) + "\n```"}], "stop_reason": "end_turn"})
_ur.urlopen = _fake
import zlib as _zl, struct as _st, random as _rnd                       # S1729: no PIL on the box -- a PNG drawn by hand (F-2490's lesson)
def _png(w, h, rows):
    def chunk(t, d): return _st.pack(">I", len(d)) + t + d + _st.pack(">I", _zl.crc32(t + d) & 0xffffffff)
    raw = b"".join(b"\x00" + bytes(r) for r in rows)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", _st.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0)) + chunk(b"IDAT", _zl.compress(raw, 9)) + chunk(b"IEND", b"")
def scanfile(i, ext="png"):
    p = os.path.join(work, "scan%02d.%s" % (i, ext))
    rg = _rnd.Random(1729 + i); W_, H_ = 320, 440
    px = [[245] * W_ for _ in range(H_)]
    for _k in range(40):                                              # each paper its own look: never 'the same capture'
        x, y = rg.randrange(0, 300), rg.randrange(0, 420); w_, h_ = rg.randrange(8, 90), rg.randrange(4, 30); v = rg.randrange(0, 200)
        for yy in range(y, min(H_, y + h_)):
            row = px[yy]
            for xx in range(x, min(W_, x + w_)):
                row[xx] = v
    open(p, "wb").write(_png(W_, H_, px))
    return p
from werkzeug.datastructures import FileStorage                       # noqa: E402
IT = {"name": "PARA 500 TAB", "qty": 10, "free": 2, "rate": 1.5, "amount": 15, "mrp": 2.2, "gst": 12, "batch": "B1", "expiry": "06/27", "hsn": "3004"}
CON = {"name": "Gloves walk No 7", "qty": 4, "rate": 120, "amount": 480, "hsn": "4015"}
BASE = {"doc_kind": "tax_invoice", "bill_no": "W-101", "bill_date": "20-12-2026", "supplier": "Walk Pharma Distributors", "gstin": "09AAAAA0000A1Z5",
        "total_amount": "1,234.50", "items": [IT, dict(IT, name="DOLO 650", free=0, qty="5")], "made_out_to": "clinic", "is_summary": False}
SCANS = [  # (lane, challan, the reader's answer) -- every road the reading step takes
    ("clinic", False, dict(BASE, supplier="Walk Surgicals", bill_no="WS-7", total_amount=1180, items=[CON, dict(CON, name="Cotton walk 500g", qty=2, amount=300)])),
    ("pharmacy", False, BASE),
    ("pharmacy", False, dict(BASE, doc_kind="credit_note", bill_no="CN-7", against_no="W-090", total_amount=300)),
    ("pharmacy", False, dict(BASE, doc_kind="stock_voucher", voucher_type="ISSUE", bill_no="L-55", supplier=None, total_amount=None)),
    ("pharmacy", False, dict(BASE, doc_kind="stock_voucher", voucher_type="RETURN", bill_no="R-12", supplier=None, total_amount=640)),
    ("clinic", False, dict(BASE, doc_kind="statement", supplier="Walk Surgicals", bill_no="", total_amount=8200, items=[], statement_month="11-2026")),
    ("pharmacy", False, dict(BASE, is_summary=True, doc_kind="summary", bill_no="", total_amount=15400)),
    ("lab_purchase", False, dict(BASE, supplier="Walk Lab Supplies", bill_no="LS-9", total_amount=5400, items=[dict(CON, name="Reagent walk kit", amount=5400)])),
    ("clinic", True, dict(BASE, supplier="Walk Surgicals", bill_no="WS-7", total_amount=1180,
                          items=[CON, {"name": "7731 0042", "qty": 1, "amount": 10}, {"name": "12-34", "qty": 1}])),   # the same triple as 1; number lines
]
PLACEHOLDER = ("clinic", False, dict(BASE, supplier="Walk Ortho Mart", bill_no="OM-3", total_amount=900,
                                     items=[CON, {"name": "unreadable", "qty": 1, "amount": 50}, {"name": "[Illegible]", "qty": 2},
                                            {"name": "???", "qty": 1}, {"name": "Unknown item", "qty": 1}, {"name": "N/A"}]))   # F-2011
TABLES = ("bills", "bill_items", "bill_audit", "claude_reading", "scan_question", "settings")
def rows_of(t, bid=None):
    try:
        cols = [r[1] for r in con.execute("PRAGMA table_info(%s)" % t)]
        if bid is not None and "bill_id" not in cols and t != "bills":
            return None
        q = "SELECT * FROM %s" % t + ((" WHERE %s=?" % ("id" if t == "bills" else "bill_id")) if bid is not None else "") + " ORDER BY 1"
        rows = [tuple(r) for r in con.execute(q, (bid,) if bid is not None else ())]
        if t == "settings":
            rows = [(r[0], "(masked)") + tuple(r[2:]) if re.search(r"token|secret|key", str(r[0]), re.I) else r for r in rows]
        return rows
    except sqlite3.Error as e:
        return "ERR %s" % e
def clean_txt(txt):
    for day in _REAL_DAYS:
        txt = re.sub(r"'%s[ T]\d\d:\d\d:\d\d(\.\d+)?'" % day, "'(the SQL clock)'", txt)
    return txt
def dump(tag, bid=None):
    rec("db " + tag, clean_txt("\n".join("%s %r" % (t, rows_of(t, bid)) for t in TABLES if rows_of(t, bid) is not None)))
def intake(i, lane, challan, ans):
    CUR["ans"] = ans; n0 = len(SENT); TIMERS.clear()
    p = scanfile(i)
    try:
        with Ctx("owner") as db:
            fs = FileStorage(stream=open(p, "rb"), filename="scan%02d.png" % i, content_type="image/png")
            bid = A._create_intake_bill(fs, "walk %d" % i, lane, {}, challan=challan)
    except Exception as e:                                            # noqa: BLE001
        bid = "EXC %s: %s" % (type(e).__name__, e)
    rec("rd%02d result" % i, repr([bid, SENT[n0:], list(TIMERS)]))
    if isinstance(bid, int):
        dump("rd%02d" % i, bid)
    return bid
BIDS = []
for i, (lane, ch, ans) in enumerate(SCANS, 1):
    BIDS.append(intake(i, lane, ch, ans))
con.commit()
dump("after the nine")
IB = [b for b in BIDS if isinstance(b, int)]
# ---- the folded names called straight, on what the nine left
for b in IB:
    with Ctx("owner") as db:
        for nm, fn in (("dup_by_triple", lambda: A._dup_by_triple(db, b)), ("dup_by_triple approved", lambda: A._dup_by_triple(db, b, approved_only=True)),
                       ("s601_asked", lambda: A._s601_asked(b)), ("s550_claude", lambda: A._s550_claude(b, os.path.join(work, "scan01.png")))):
            CUR["ans"] = SCANS[(b - IB[0]) % len(SCANS)][2]; n0 = len(SENT)
            try:
                v = fn(); v = [tuple(r) if isinstance(r, sqlite3.Row) else r for r in (v if isinstance(v, (tuple, list)) else [v])]
            except Exception as e:                                    # noqa: BLE001
                v = "EXC %s: %s" % (type(e).__name__, e)
            rec("fn %s %d" % (nm, b), clean_txt(repr([v, SENT[n0:]])))
with Ctx("owner") as db:
    for nm, fn in (("pass_s441", lambda: A._pass_s441(db)), ("s973_heal", lambda: A._s973_heal()), ("dup_after_ocr", lambda: [A._dup_after_ocr(db, b) for b in IB]),
                   ("bg_extract again", lambda: [A._bg_extract(b, os.path.join(work, "scan01.png")) for b in IB[:3]]),
                   ("bg_extract with a reading", lambda: A._bg_extract(IB[0], os.path.join(work, "scan01.png"), _reading=({"vendor": "Walk Surgicals", "total_amount": 1180},
                                                                                                                  [dict(CON), {"name": "9988"}])))):
        CUR["ans"] = SCANS[0][2]; n0 = len(SENT)
        try:
            v = fn()
        except Exception as e:                                        # noqa: BLE001
            v = "EXC %s: %s" % (type(e).__name__, e)
        try:
            db.commit()
        except Exception:                                             # noqa: BLE001
            pass
        rec("fn " + nm, clean_txt(repr([v, SENT[n0:], list(TIMERS)])))
con.commit()
dump("after the calls")
# ---- the pages: his login, Shavez, reception, no login
def fills(rule):
    out = [rule]
    for nm in ("bid", "id", "item_id", "aid", "pid"):
        if "<int:%s>" % nm in rule:
            out = [u.replace("<int:%s>" % nm, str(v)) for u in out for v in (IB[:4] if nm in ("bid", "id") else [1])]
    return [re.sub(r"<(?:[a-z]+:)?[a-z_]+>", "1", u) for u in out]
PFX = ("/bills", "/intake", "/desk", "/papers", "/admin", "/procroom")
URLS = [r[0] for r in rules if "GET" in r[2].split(",") and (r[0] == "/" or r[0].startswith(PFX))]
for login in ("owner", "manager", "reception", None):
    for rule in URLS:
        for u in fills(rule)[:4]:
            WHO["u"] = U.get(login) if login in U else None
            try:
                r = c.get(u)
                b_ = re.sub(rb"(csrf_token\" value=\")[^\"]+", rb"\1x", r.data)
                b_ = re.sub(rb"(token=)[A-Za-z0-9_\-]+", rb"\1(masked)", b_)               # a random token made at the page: masked, never printed
                if u.endswith("/thumb"):                                       # a picture ImageMagick makes on the call (its own date inside): its kind
                    b_ = b"%s png=%d" % ((r.mimetype or "").encode(), int(r.data[:4] == b"\x89PNG"))
                rec("GET %s %s" % (login, u), b"%d|%s|" % (r.status_code, (r.headers.get("Location") or "").encode()) + b_)
            except Exception as e:                                    # noqa: BLE001
                rec("GET %s %s" % (login, u), "EXC %s: %s" % (type(e).__name__, e))
dump("after the pages")
# ---- the placeholder paper, last (F-2011: the only answers allowed to move)
b10 = intake(10, *PLACEHOLDER)
rec("rd10 items", repr([tuple(r) for r in con.execute("SELECT item_name FROM bill_items WHERE bill_id=? ORDER BY id", (b10 if isinstance(b10, int) else -1,))]))
json.dump(H, open(OUT, "w"), indent=0, sort_keys=True)
print("probes", len(H), "->", OUT)
