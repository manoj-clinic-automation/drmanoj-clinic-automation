#!/usr/bin/env python3
"""walk_s1692.py -- S1692_SCANAPP_ARCHIVE_FOLDER on a made-up root (the Scan App, S805, 27-Dec-2026).
    python3 -B walk_s1692.py --live <the app folder>
The real app (every module of the live folder) on one made-up root and frozen clock, run twice as it is and once WITHOUT the seven files
the kit moves away. GREEN when the route table, the views, the before/after hooks and every GET page of the app for the owner, Shavez,
reception and no login answer byte for byte as before (less what moves between the two live runs, said), and none of the seven was
imported. Prints 'FAILS <n> of <m>', 'RESULT ...'. The control (--without-also asset_machine.py, a file the app does mount) must go red."""
import sys as _sys0
if "--probe" not in _sys0.argv:
    import json as _j, os as _o, subprocess as _sp, tempfile as _tf, concurrent.futures as _cf
    def _opt(k, d=None):
        return _sys0.argv[_sys0.argv.index(k) + 1] if k in _sys0.argv else d
    LIVE0 = _opt("--live", "/root/assetapp"); EXTRA = _opt("--without-also")
    W = _tf.mkdtemp(prefix="walk_s1692_"); R0 = []
    def _run(flags, out):
        a = [_sys0.executable, "-B", "-W", "ignore", _o.path.abspath(__file__), "--probe", "--live", LIVE0, "--out", out] + flags
        p = _sp.run(a, capture_output=True, text=True, timeout=600)
        return p.returncode == 0 and _o.path.exists(out), (p.stdout + p.stderr)
    V = {"old": [], "old2": [], "new": ["--without"] + (["--without-also", EXTRA] if EXTRA else [])}
    with _cf.ThreadPoolExecutor(3) as ex:
        F = {k: ex.submit(_run, f, "%s/%s.json" % (W, k)) for k, f in V.items()}
        RES = {k: f.result() for k, f in F.items()}
    if not all(v[0] for v in RES.values()):
        print("FAIL a run failed -- %s" % [v[1][-600:] for v in RES.values() if not v[0]][0]); print("FAILS 1 of 1"); print("RESULT RED"); _sys0.exit(0)
    D = {k: _j.load(open("%s/%s.json" % (W, k))) for k in V}
    old, new = D["old"], D["new"]
    NOISE = {k for k in old if old[k] != D["old2"].get(k)}
    R0.append((True, "noise between two live runs: %s" % (sorted(NOISE)[:6] or "none")))
    R0.append((set(old) == set(new), "the same %d probes in both" % len(new)))
    for grp, pre in (("the route table, views and hooks", ("route_table", "view_names", "hooks")), ("the modules loaded", ("modules",)),
                     ("every GET page, owner / Shavez / reception / no login", ("GET ",))):
        ks = [k for k in old if k.startswith(pre) and k not in NOISE]
        bad = [k for k in ks if old[k] != new.get(k)]
        R0.append((bool(ks) and not bad, "%s: %d, as before%s" % (grp, len(ks), (" -- NOT: %s" % bad[:3]) if bad else "")))
    R0.append((new.get("seven imported") == old.get("seven imported") == "[]", "none of the seven files is imported by the app"))
    for ok_, name in R0:
        print(("PASS " if ok_ else "FAIL ") + name)
    nf = sum(1 for x in R0 if not x[0])
    print("FAILS %d of %d" % (nf, len(R0))); print("RESULT " + ("GREEN" if nf == 0 else "RED"))
    import shutil as _sh
    _sh.rmtree(W, ignore_errors=True)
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
KIT_FILES = ()
work = tempfile.mkdtemp(prefix="walk_s1692p_")
APP = os.path.join(work, "app"); os.makedirs(APP)
for f in os.listdir(LIVE):
    p = os.path.join(LIVE, f)
    if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
        shutil.copy2(p, os.path.join(APP, f))      # S1680: the files' own times (widget.js?v=)
GONE = ("asset_register_BACKUP_S158_pre_sso.py", "patch_assetapp_prefix_s222.py", "patch_pharma_lane_s219.py", "patch_lane_sizeprior_s219.py",
        "delete_test_assets.py", "diag_sarvam.py", "inspect_assets.py")
if "--without-also" in sys.argv and os.path.exists(os.path.join(APP, sys.argv[sys.argv.index("--without-also") + 1])):
    os.remove(os.path.join(APP, sys.argv[sys.argv.index("--without-also") + 1]))
if "--without" in sys.argv:
    for f in GONE:
        if os.path.exists(os.path.join(APP, f)):
            os.remove(os.path.join(APP, f))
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
import hashlib, json
OUT = opt("--out"); H = {}


def rec(k, b):
    if isinstance(b, str): b = b.encode("utf-8", "surrogatepass")
    H[k] = hashlib.sha256(b).hexdigest()[:16]


_ex = opt("--without-also")
if _ex and os.path.exists(os.path.join(APP, _ex)):
    pass                                                          # (the control removes it before the import: see below)
U["reception"] = {"id": 3, "username": "shivani", "display_name": "Shivani", "role": "reception", "active": 1}
rules = sorted((r.rule, r.endpoint, ",".join(sorted(m for m in r.methods if m not in ("HEAD", "OPTIONS")))) for r in A.app.url_map.iter_rules())
rec("route_table", "\n".join("%s %s %s" % x for x in rules))
rec("view_names", "\n".join("%s %s.%s" % (k, getattr(v, "__module__", ""), getattr(v, "__qualname__", "")) for k, v in sorted(A.app.view_functions.items())))
rec("hooks", repr([("%s.%s" % (getattr(f, "__module__", ""), getattr(f, "__qualname__", ""))) for f in A.app.before_request_funcs.get(None, []) + A.app.after_request_funcs.get(None, [])]))
mods = sorted(n for n, m in sys.modules.items() if getattr(m, "__file__", "") and os.path.dirname(os.path.abspath(m.__file__)) == os.path.abspath(APP))
rec("modules", "\n".join(mods))
H["seven imported"] = repr([n for n in mods if n + ".py" in GONE])
GETS = [r for r in rules if "GET" in r[2].split(",") and not r[0].startswith("/static") and "logout" not in r[0]]
for login in ("owner", "manager", "reception", None):
    WHO["u"] = U.get(login) if login in U else None
    for rule, ep, _m in GETS:
        u = re.sub(r"<(?:[a-z]+:)?[a-z_]+>", "1", rule)
        try:
            r = c.get(u)
            rec("GET %s %s" % (login, u), b"%d|%s|%s|" % (r.status_code, (r.headers.get("Location") or "").encode(), (r.mimetype or "").encode()) + r.data)
        except Exception as e:                                       # noqa: BLE001
            rec("GET %s %s" % (login, u), "EXC %s: %s" % (type(e).__name__, e))
json.dump(H, open(OUT, "w"), indent=0, sort_keys=True)
print("probes", len(H), "->", OUT)
shutil.rmtree(work, ignore_errors=True)
