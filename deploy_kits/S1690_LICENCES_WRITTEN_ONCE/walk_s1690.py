#!/usr/bin/env python3
"""walk_s1690.py -- S1690_LICENCES_WRITTEN_ONCE on a made-up root (the Scan App, S805, 27-Dec-2026).
    python3 -B walk_s1690.py --live <the app folder> --files <folder with licences.py>
The real app (every module of the live folder) on one made-up root and frozen clock, run TWICE as it is and once with the folded file:
made-up licences of every kind the layers added (a CMO registration with its paper set, a fire refill on its pattern, the Nagar Nigam
tax with a property and a receipt, an agreement with a follow-up, a licence kept without paper), the kits' own data steps; then every
GET of /licences and /renewals for his login, Shavez (his switch off and on), reception and no login; every POST door with fields for
Shavez and him, the whole store compared after each; renewals_one.renew_item on a licence with every mark (the chain), the 08:42 list,
the /renewals top, the hourly run's check, the receipt reader on made-up texts. GREEN when every answer and the store are byte for
byte as the live file's (less what moves between the two live runs, said). Prints 'FAILS <n> of <m>', 'RESULT ...'.
The control (a copy of the live licences.py) is GREEN by construction; the mutants must go red."""
import sys as _sys0
if "--fallback" in _sys0.argv:
    import os as _o, io as _io, contextlib as _cl, types as _ty, tempfile as _tf, importlib.util as _iu, sqlite3 as _sq
    def _opt(k, d=None):
        return _sys0.argv[_sys0.argv.index(k) + 1] if k in _sys0.argv else d
    from flask import Flask as _Flask
    LIVE1, FILES1 = _opt("--live"), _opt("--files")
    def _one(path, setting):
        w = _tf.mkdtemp(prefix="fb_s1690_"); dbp = _o.path.join(w, "a.db"); _sq.connect(dbp).close()
        calls = []
        rn = _ty.ModuleType("renewals_one")
        rn.GROUPS = ("Clinic",)
        def _renew(db, item_id, new_expiry, *a, **k):
            calls.append("base"); return item_id + 1
        rn.renew_item = _renew; rn.section_top = lambda show_all=False: "TOP"; rn.due_list = lambda db, on=None: ([], False)
        rn._wrap = lambda f: f
        sd = _ty.ModuleType("sorting_desk"); sd._s838_parts = lambda u: ("p", "t", [])
        sw = _ty.ModuleType("switches"); sw.register = lambda *a, **k: calls.append("register")
        _sys0.modules.update(renewals_one=rn, sorting_desk=sd, switches=sw)
        s = _iu.spec_from_file_location("licences_fb", path); m = _iu.module_from_spec(s); s.loader.exec_module(m)
        app = _Flask("fb"); ar = _ty.SimpleNamespace(app=app, DB_PATH=dbp, checker_required=lambda f: f)
        if setting == "tpl":
            m.LIST_TPL = m.LIST_TPL.replace(m.S1265_PEND_FROM, "")
        err = _io.StringIO()
        with _cl.redirect_stderr(err):
            m.init(ar)
            if setting == "twice":
                m._s1265_mount(ar, ar.checker_required)
        class _DB:
            def execute(self, *a, **k):
                raise _sq.Error("walk: no table")
        try:
            got = rn.renew_item(_DB(), 1, "2030-01-01")
        except Exception as e:                                           # noqa: BLE001
            got = "EXC %s" % type(e).__name__
        return {"stderr": err.getvalue(), "rules": sorted((r.rule, r.endpoint) for r in app.url_map.iter_rules()),
                "views": sorted((k, getattr(v, "__qualname__", "")) for k, v in app.view_functions.items()),
                "renew": getattr(rn.renew_item, "__qualname__", ""), "due": getattr(rn.due_list, "__qualname__", ""),
                "flags": [getattr(m, k, None) for k in ("MOUNTED", "S1265_MOUNTED", "S1273_MOUNTED", "S1279_MOUNTED", "S1285_MOUNTED")],
                "chain": [got, calls], "before": len(app.before_request_funcs.get(None, []))}
    newp = _o.path.join(FILES1, "licences.py") if FILES1 else _o.path.join(LIVE1, "licences.py")
    for st, word in (("all", "every part mounts"), ("tpl", "the S1265 template refused: every later part says NOT mounted, as before"),
                     ("twice", "the mount called a second time: nothing doubled, the same words")):
        a, b = _one(_o.path.join(LIVE1, "licences.py"), st), _one(newp, st)
        print(("FB-PASS " if a == b else "FB-FAIL ") + "fallback, %s (%d rules, renew_item %s)%s" % (word, len(b["rules"]), b["renew"],
              "" if a == b else " -- NOT: %s" % [k for k in a if a[k] != b[k]]))
    _sys0.exit(0)
if "--probe" not in _sys0.argv:
    import json as _j, os as _o, subprocess as _sp, tempfile as _tf, concurrent.futures as _cf
    def _opt(k, d=None):
        return _sys0.argv[_sys0.argv.index(k) + 1] if k in _sys0.argv else d
    LIVE0, FILES0 = _opt("--live", "/root/assetapp"), _opt("--files")
    W = _tf.mkdtemp(prefix="walk_s1690_"); R0 = []
    def _run(files, out):
        a = [_sys0.executable, "-B", "-W", "ignore", _o.path.abspath(__file__), "--probe", "--live", LIVE0, "--out", out] + (["--files", files] if files else [])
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
    R0.append((set(old) == set(new), "the same %d probes in both" % len(new)))
    for grp, pre in (("the mounts and the chain's names", ("mounted", "chain names", "route_table", "before_funcs")),
                     ("the kits' data steps", ("heal ",)), ("every GET of /licences and /renewals, 4 logins x his switch off/on", ("GET ",)),
                     ("every POST door, with fields, Shavez then him", ("POST ",)), ("the whole store after each step", ("db ",)),
                     ("renew_item's chain, the 08:42 list, the /renewals top, the hourly check", ("renew chain", "due_list", "section_top", "wa_check")),
                     ("the receipt reader", ("parse ",))):
        ks = [k for k in old if k.startswith(pre) and k not in NOISE]
        bad = [k for k in ks if old[k] != new.get(k)]
        R0.append((bool(ks) and not bad, "%s: %d, as before%s" % (grp, len(ks), (" -- NOT: %s" % bad[:3]) if bad else "")))
    # ---- the mount's other paths, old file beside new on a bare app: the S1265 template refused, and _s1265_mount called twice
    FB = _sp.run([_sys0.executable, "-B", "-W", "ignore", _o.path.abspath(__file__), "--fallback", "--live", LIVE0] + (["--files", FILES0] if FILES0 else []),
                 capture_output=True, text=True, timeout=300)
    fb = [ln for ln in FB.stdout.splitlines() if ln.startswith(("FB-PASS", "FB-FAIL"))]
    for ln in fb:
        R0.append((ln.startswith("FB-PASS"), ln.split(" ", 1)[1]))
    if not fb:
        R0.append((False, "the fallback check gave no answer -- %s" % (FB.stdout + FB.stderr)[-400:]))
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
NO_ENV = "--no-env" in sys.argv
KIT_FILES = ("licences.py",)
work = tempfile.mkdtemp(prefix="walk_s1690p_")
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


LI = sys.modules.get("licences"); RN = sys.modules.get("renewals_one")
rec("mounted", repr([getattr(LI, k, None) for k in ("MOUNTED", "S1265_MOUNTED", "S1273_MOUNTED", "S1279_MOUNTED", "S1285_MOUNTED", "VERSION")]))
rec("chain names", repr([getattr(getattr(RN, "renew_item", None), "__qualname__", None), getattr(RN.due_list, "__qualname__", None),
                         getattr(RN.section_top, "__qualname__", None), getattr(A.app.view_functions.get("s1229_item"), "__qualname__", None),
                         getattr(sys.modules.get("sorting_desk")._s838_parts, "__qualname__", None) if sys.modules.get("sorting_desk") else None]))
U["reception"] = {"id": 3, "username": "shivani", "display_name": "Shivani", "role": "reception", "active": 1}
con = sqlite3.connect(db_path); con.row_factory = sqlite3.Row


def setv(k, v):
    con.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (k, v)); con.commit()


# ---- the made-up licences (made-up names and numbers only), then the kits' own data steps, then marks of every kind
ITEMS = [("Clinic registration CMO walk", "Clinic", "2027-04-30"), ("NK Pathology registration CMO walk", "NK Pathology", "2027-04-30"),
         ("Fire extinguisher cylinder refill walk", "Clinic", "2027-01-20"), ("Nagar Nigam house tax walk", "Civic", "2027-06-30"),
         ("Envirad agreement walk", "NK Pathology", "2026-12-31"), ("Marg ERP licence walk", "Sanjeevni", "2027-12-03"),
         ("Professional indemnity Dr Bhawna walk", "Personal", "2027-02-10"), ("Webuzo panel walk", "Clinic", "2027-03-01")]
IDS = {}
with Ctx("owner") as db:
    for w, gname, till in ITEMS:
        IDS[w] = RN.add_item(db, w, gname, till, remind_days=30, every_months=12, source="licences", who="walk")
        LI.put_meta(db, IDS[w], kind="licence", issuer="Walk Issuer", updated_by="walk")
    db.commit()
    for fn in ("heal_s1229", "heal_s1265", "heal_s1273", "heal_s1279"):
        try:
            rec("heal %s" % fn, repr(getattr(LI, fn)(db)))
        except Exception as e:                                        # noqa: BLE001
            rec("heal %s" % fn, "EXC %s: %s" % (type(e).__name__, e))
    db.commit()
    LI.set_nopaper(db, "item", IDS["Webuzo panel walk"], True, "walk reason", "walk")
    db.execute("INSERT INTO lic_followup(item_id, text, at, by_whom) VALUES(?, 'walk follow-up', '2026-12-20 10:00:00', 'walk')", (IDS["Envirad agreement walk"],))
    nn = IDS["Nagar Nigam house tax walk"]
    LI.keep_receipt(db, nn, {"prop_no": "1234567890123A", "ward": "12/WALK WARD", "address": "Walk Road", "period": "2026-27", "receipt_no": "9999999999999",
                             "paid": "100.00", "demand": "110.00", "rebate": "10.00", "paid_on": "15-06-2026", "mode": "UPI"}, "", "walk")
    LI.put_plan(db, IDS["Fire extinguisher cylinder refill walk"], who="walk", plan="fire")
    db.commit()
setv("renewal_wa.on", "off")
rules = sorted((r.rule, r.endpoint, ",".join(sorted(m for m in r.methods if m not in ("HEAD", "OPTIONS")))) for r in A.app.url_map.iter_rules())
rec("route_table", "\n".join("%s %s %s" % x for x in rules))
rec("before_funcs", "\n".join("%s.%s" % (getattr(f, "__module__", ""), getattr(f, "__qualname__", "")) for f in A.app.before_request_funcs.get(None, [])))


def call(login, meth, u, data=None):
    WHO["u"] = U.get(login) if login in U else None
    return c.get(u) if meth == "GET" else c.post(u, data=data or {})


def resp(r):
    return b"%d|%s|%s|" % (r.status_code, (r.headers.get("Location") or "").encode(), (r.mimetype or "").encode()) + r.data


def dump(tag):
    out = []
    for t in ("renewal_item", "renewal_done", "renewal_nag", "lic_meta", "lic_event", "lic_pending", "lic_nopaper", "lic_followup", "lic_set",
              "lic_set_paper", "lic_plan", "lic_prop", "lic_prop_rcpt", "vendors"):
        try:
            out.append("%s %r" % (t, [tuple(r) for r in con.execute("SELECT * FROM %s ORDER BY 1" % t)]))
        except sqlite3.Error as e:
            out.append("%s %s" % (t, e))
    rec("db " + tag, "\n".join(out))


LIC_URLS = [r[0] for r in rules if "GET" in r[2].split(",") and (r[0].startswith("/licences") or r[0].startswith("/renewals"))]
iid_all = sorted(set(IDS.values()) | {r[0] for r in con.execute("SELECT id FROM renewal_item")})


def fills(rule):
    if "<int:item_id>" in rule:
        return [rule.replace("<int:item_id>", str(i)) for i in iid_all] + [rule.replace("<int:item_id>", str(i)) + "?paper=1&set=1" for i in iid_all[:3]]
    return [re.sub(r"<(?:[a-z]+:)?[a-z_]+>", "1", rule)]


for sw in ("off", "on"):
    setv("lic.on", sw)
    for login in ("owner", "manager", "reception", None):
        for rule in LIC_URLS:
            for u in fills(rule):
                try:
                    rec("GET %s %s %s" % (sw, login, u), resp(call(login, "GET", u)))
                except Exception as e:                                # noqa: BLE001
                    rec("GET %s %s %s" % (sw, login, u), "EXC %s: %s" % (type(e).__name__, e))
for u in ("/", "/scanapp"):
    rec("GET home owner %s" % u, resp(call("owner", "GET", u)))
dump("before posts")
# ---- the saves: every POST door of the file, with fields, for his login (and Shavez where he may), then the whole store
POSTS = [("/licences/%d/settings" % IDS["Envirad agreement walk"], {"remind_mk": "1", "remind_sh": "1", "remind": "60", "issuer": "Walk Two", "vmode": "tap"}),
         ("/licences/%d/followup" % IDS["Clinic registration CMO walk"], {"text": "walk follow-up two"}),
         ("/licences/followup/1/done", {}),
         ("/licences/nopaper/item/%d" % IDS["Marg ERP licence walk"], {"on": "1", "why": "walk"}),
         ("/licences/nopaper/item/%d" % IDS["Webuzo panel walk"], {"on": "0"}),
         ("/licences/%d/papers/add" % IDS["Clinic registration CMO walk"], {"title": "Walk set", "name": "Walk paper", "fresh": "1"}),
         ("/licences/%d/reminders" % IDS["Envirad agreement walk"], {"plan": "weekly", "wa_stages": "1m", "wa_name": "Walk", "wa_label": "walk"}),
         ("/licences/%d/reminders" % IDS["Envirad agreement walk"], {"plan": "nonsense"}),
         ("/licences/%d/nn/save" % nn, {"prop_no": "1234567890123A", "period": "2027-28", "paid": "120.00", "paid_on": "20-06-2027", "receipt_no": "8888888888888"}),
         ("/licences/%d/nn/save" % nn, {"prop_no": "", "period": "x"}),
         ("/licences/%d/renewed" % IDS["Fire extinguisher cylinder refill walk"], {"renewed_on": "2026-12-20", "new_expiry": "2027-12-20", "paid": "500",
                                                                                   "account": "Clinic account", "paper": "later"}),
         ("/licences/%d/ask" % IDS["Envirad agreement walk"], {"channel": "wa"}),
         ("/licences/add", {"what": "Walk new licence", "grp": "Clinic", "expires_on": "2027-05-05", "remind": "30"}),
         ("/licences/nn/prop/1/remove", {})]
for login in ("manager", "owner"):
    setv("lic.on", "on")
    for u, d in POSTS:
        try:
            rec("POST %s %s %s" % (login, u, sorted(d.items())), resp(call(login, "POST", u, d)))
        except Exception as e:                                        # noqa: BLE001
            rec("POST %s %s" % (login, u), "EXC %s: %s" % (type(e).__name__, e))
    dump("after posts %s" % login)
for rule in LIC_URLS:
    for u in fills(rule)[:12]:
        rec("GET after owner %s" % u, resp(call("owner", "GET", u)))
# ---- the chain itself: renewals_one.renew_item on a licence with every mark, then the 08:42 list and the hourly run's check
with Ctx("owner") as db:
    w = IDS["Webuzo panel walk"]
    LI.set_nopaper(db, "item", w, True, "walk again", "walk")
    db.execute("INSERT INTO lic_followup(item_id, text, at, by_whom) VALUES(?, 'walk carry', '2026-12-21 10:00:00', 'walk')", (w,))
    LI.put_plan(db, w, who="walk", plan="weekly")
    db.commit()
    try:
        rec("renew chain", repr(RN.renew_item(db, w, "2028-03-01", who="walk", source="licences")))
        db.commit()
    except Exception as e:                                            # noqa: BLE001
        rec("renew chain", "EXC %s: %s" % (type(e).__name__, e))
    rec("due_list", repr(RN.due_list(db)))
    rec("section_top", str(RN.section_top(True)))
dump("after renew")
try:
    con.execute(RN.WA_DDL_S1262); con.commit()
    rec("wa_check", repr(LI.wa_check(db_path)))
except Exception as e:                                                # noqa: BLE001
    rec("wa_check", "EXC %s: %s" % (type(e).__name__, e))
txt = ("Nagar Nigam Bareilly\nProperty 1234567890123ARampur Bagh, Pin-2430012026-2027 1,100.00\nReceipt No: 1234567890123456\nPayment Date: 05/06/2026\n"
       "Rebate (10%) : 110.00\nTotal 990.00/- 10% : UPI\n12/RAMPUR BAGH\n")
txt2 = "e-NagarSewa\nProperty ID. 1234567890123A\nTransaction Date : 05-06-2026\nFees(Rs.) : 990\nNagarSewa Ref No : PT1232627A1\nTransaction Number : WALKTX123456\n"
for i, t in enumerate((txt, txt2, "", "nothing here")):
    d = LI.parse_receipt(t); d["note"] = LI.receipt_note(d)
    rec("parse %d" % i, repr(sorted(d.items())))
json.dump(H, open(OUT, "w"), indent=0, sort_keys=True)
print("probes", len(H), "->", OUT)
shutil.rmtree(work, ignore_errors=True)
