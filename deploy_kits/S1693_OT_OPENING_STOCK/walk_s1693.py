#!/usr/bin/env python3
"""walk_s1693.py -- S1693_OT_OPENING_STOCK on a made-up root (the Scan App, S805, 27-Dec-2026).
    python3 -B walk_s1693.py --live <the app folder> --files <folder with ot_store.py + ot_count.py> [--data <data_s1693.py>]
The real app (every module of the live folder) on one made-up root and frozen clock, run twice as it is and once with the files under
test, the store in the live shape (the July sheet's lines, the 13 named lines under their live names, sutures in the suture box, iron
almirah cells, an OT almirah line in the old form, moves of every kind; made-up names only). GREEN when: every OT door but his page
answers byte for byte as before for his login, Shavez, a listed staff login and no login, with the count switch off and on; his page
is the FINAL (checks N01-N21); the new history door (D01-D04); the count page writes one row per settled value (C01-C07); his edit
form keeps the suture box and takes the OT almirah's cells (E01-E04); the opening stock and the count page (O01-O04); with --data,
the data step on a copy and on the made-up app (S01-S07).
Prints 'FAILS <n> of <m>', 'RESULT ...'. The control (the live ot_store.py + ot_count.py) must go red."""
import sys as _sys0
if "--probe" not in _sys0.argv:
    import json as _j, os as _o, subprocess as _sp, tempfile as _tf, concurrent.futures as _cf
    def _opt(k, d=None):
        return _sys0.argv[_sys0.argv.index(k) + 1] if k in _sys0.argv else d
    LIVE0, FILES0, DATA0 = _opt("--live", "/root/assetapp"), _opt("--files"), _opt("--data")
    W = _tf.mkdtemp(prefix="walk_s1693_"); R0 = []
    def _run(files, out, data):
        a = [_sys0.executable, "-B", "-W", "ignore", _o.path.abspath(__file__), "--probe", "--live", LIVE0, "--out", out] + (["--files", files] if files else []) + (["--data", data] if data else [])
        p = _sp.run(a, capture_output=True, text=True, timeout=600)
        return p.returncode == 0 and _o.path.exists(out), (p.stdout + p.stderr)
    V = {"old": (None, None), "old2": (None, None), "new": (FILES0, DATA0)}
    with _cf.ThreadPoolExecutor(3) as ex:
        F = {k: ex.submit(_run, f, "%s/%s.json" % (W, k), d) for k, (f, d) in V.items()}
        RES = {k: f.result() for k, f in F.items()}
    if not all(v[0] for v in RES.values()):
        print("FAIL a run failed -- %s" % [v[1][-900:] for v in RES.values() if not v[0]][0]); print("FAILS 1 of 1"); print("RESULT RED"); _sys0.exit(0)
    D = {k: _j.load(open("%s/%s.json" % (W, k))) for k in V}
    old, new = D["old"]["H"], D["new"]["H"]
    NOISE = {k for k in old if old[k] != D["old2"]["H"].get(k)}
    R0.append((True, "noise between two live runs: %s" % (sorted(NOISE)[:6] or "none")))
    old = {k: v for k, v in old.items() if k not in NOISE}
    R0.append((set(D["old"]["H"]) == set(new), "the same %d probes in both" % len(new)))
    import re as _re
    keep = [k for k in old if not _re.match(r"GET (on \S+|off owner) /ot/store/count", k)]     # the count page itself: checked by O04
    bad = [k for k in keep if old[k] != new.get(k)]
    R0.append((not bad, "%d answers of every OT door but his page and the count page, for every login, switch off and on, byte for byte as before%s"
               % (len(keep), (" -- NOT: %s" % bad[:4]) if bad else "")))
    for ok_, name in D["new"]["N"]:
        R0.append((ok_, name))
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
KIT_FILES = ("ot_store.py", "ot_count.py")
work = tempfile.mkdtemp(prefix="walk_s1693p_")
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


# ================================================================ S805: the probes for S1693_OT_OPENING_STOCK
import hashlib, json
from flask import request as _rq
OUT = opt("--out"); DUMP = OUT + ".d"; os.makedirs(DUMP, exist_ok=True)
H = {}
NEWCHK = []


def rec(k, b):
    if isinstance(b, str): b = b.encode("utf-8", "surrogatepass")
    H[k] = hashlib.sha256(b).hexdigest()[:16]; open(os.path.join(DUMP, re.sub(r"[^A-Za-z0-9_.-]+", "_", k)[:150]), "wb").write(b)


def chk(name, cond, extra=""):
    NEWCHK.append([bool(cond), name + ((" -- " + str(extra)[:300]) if (extra and not cond) else "")])


OS = sys.modules.get("ot_store"); OC = sys.modules.get("ot_count")
rec("mounted", repr([(m, getattr(sys.modules.get(m), "MOUNTED", None)) for m in ("ot_store", "ot_drums", "ot_library_link", "ot_cases", "ot_count")]))
U["staff"] = {"id": 4, "username": "awdhesh", "display_name": "Awdhesh", "role": "staff", "active": 1}
con = sqlite3.connect(db_path); con.row_factory = sqlite3.Row


def setv(k, v):
    con.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (k, v)); con.commit()


# ---- the made-up store in the live shape: the July sheet's lines (the app's own seed), the 13 named lines under their live names,
#      sutures in the suture box, a few iron-almirah cells, an OT-almirah line in the old form, moves of every kind (made-up names)
LIVE_NAMES = {"THEMICAINE AD 30ML": "Themicaine ADR 30 ml", "VIMVECTUM DS 1.5GM": "Vinbactum DS 1.5 g", "ZOLE IV 40MG": "Zole IV (pantoprazole) 40 mg",
              "MEDZOLE": "Medzole (midazolam) 5 ml", "NICKCIN 500MG": "Nickcin (amikacin) 500 mg", "MIKAROL 5MG": "Mikarol (midazolam) 5 ml",
              "VOMIKIND INJ": "Vomikind injection", "DYNAPAR INJ": "Dynapar injection", "TRAMAZAK INJ": "Tramazac injection",
              "BUTRUM INJ": "Butrum 2 mg injection", "TROPIN": "Tropin"}
for a, b in LIVE_NAMES.items():
    con.execute("UPDATE ots_item SET name=? WHERE name=?", (b, a))
IDS = {r["name"]: r["id"] for r in con.execute("SELECT id, name FROM ots_item")}
T0 = "2026-12-26 10:00:00"
con.execute("UPDATE ots_item SET place='sbox', cell=NULL, counted_at=? WHERE cat='टाँके' AND id%2=0", ("2026-12-26 18:00:00",))
con.execute("UPDATE ots_item SET place='main', cell='M-M' WHERE name IN ('CRX 1GM', 'QBACT 1.5 GM')")
con.execute("UPDATE ots_item SET place='main', cell='S1' WHERE name='PERINORM'")
con.execute("UPDATE ots_item SET place='rack', cell='T' WHERE name='STERILIUM'")
con.execute("UPDATE ots_item SET minq=5 WHERE name IN ('CRX 1GM', 'DNS 500 ML')")
setv("ots.on", "on"); setv("ots.count1", "off"); setv("ots.count1_since", "2026-12-24 07:00:00")
ch = IDS["Chromic 4259 (1)"]
con.execute("UPDATE ots_item SET qty=18 WHERE id=?", (ch,))
rid_ph = con.execute("INSERT INTO ots_receipt(at, who, photo, note, lines_n) VALUES(?, 'Walk', 'paper_walk.jpg', 'walk', 1)", (T0,)).lastrowid
rid_np = con.execute("INSERT INTO ots_receipt(at, who, photo, note, lines_n) VALUES(?, 'Walk', NULL, 'walk', 1)", (T0,)).lastrowid
crx = IDS["CRX 1GM"]
for i, (kind, d, after, ref) in enumerate((("count", 0, 5, "first count"), ("in", 4, 9, "paper %d" % rid_ph), ("in", 1, 10, "paper %d" % rid_np),
                                            ("kit", -1, 9, "kit 1"), ("out", -2, 7, "केस #3: Walk Patient (TPA) · C-1234567"),
                                            ("count", -2, 5, "main M-M"), ("out", -1, 4, "walk note"))):
    con.execute("INSERT INTO ots_move(item_id, at, who, kind, delta, qty_after, ref) VALUES(?,?,?,?,?,?,?)",
                (crx, "2026-12-2%d 1%d:00:00" % (1 + i % 5, i), "Walk", kind, d, after, ref))
for i in range(30):                                                   # a line with more than 20 rows of history
    con.execute("INSERT INTO ots_move(item_id, at, who, kind, delta, qty_after, ref) VALUES(?,?,?,?,?,?,?)",
                (IDS["IV SET"], "2026-12-1%d 0%d:%02d:00" % (i % 10, i % 10, i), "Walk", "count", 1, i, "first count"))
for i, q in enumerate((4, 402, 40229, 9)):                            # the 26-Dec re-types, as the old page wrote them
    con.execute("INSERT INTO ots_move(item_id, at, who, kind, delta, qty_after, ref) VALUES(?,?,?,?,?,?,?)",
                (IDS["Ethilon 3336 (2)"], "2026-12-26 18:12:%02d" % (i * 5), "Shavez", "count", 1, q, "first count"))
con.commit()

rules = sorted((r.rule, r.endpoint, ",".join(sorted(m for m in r.methods if m not in ("HEAD", "OPTIONS")))) for r in A.app.url_map.iter_rules())
rec("route_table", "\n".join("%s %s %s" % x for x in rules if x[1] != "ots_item_history"))


def call(login, meth, u, data=None, js=None):
    WHO["u"] = U.get(login) if login in U else None
    if meth == "GET":
        return c.get(u)
    if js is not None:
        return c.post(u, json=js)
    return c.post(u, data=data or {})


def resp(r):
    return b"%d|%s|%s|" % (r.status_code, (r.headers.get("Location") or "").encode(), (r.mimetype or "").encode()) + r.data


# ---- P1: every OT GET door except his page and the new one, for every login, with the count switch off and on: byte for byte
EXTRA = ["/ot/store/find?view=cat", "/ot/store/find?view=shelf&place=rack", "/ot/store/find?view=shelf&place=rack&cell=T",
         "/ot/store/find?view=shelf&place=main&cell=M-M", "/ot/store/find?view=shelf&place=none", "/ot/store/count?step=2",
         "/ot/store/count?i=9", "/ot/store/count?i=10", "/ot/store/count?i=12"]
OTGETS = [re.sub(r"<(?:[a-z]+:)?[a-z_]+>", "1", r[0]) for r in rules if "GET" in r[2].split(",") and r[0].startswith("/ot/")
          and r[1] not in ("ots_admin", "ots_item_history")] + EXTRA
for sw in ("off", "on"):
    setv("ots.count1", sw)
    for login in ("owner", "manager", "staff", None):
        for u in OTGETS:
            try:
                rec("GET %s %s %s" % (sw, login, u), resp(call(login, "GET", u)))
            except Exception as e:                                    # noqa: BLE001
                rec("GET %s %s %s" % (sw, login, u), "EXC %s: %s" % (type(e).__name__, e))
setv("ots.count1", "off")
for login in ("manager", "staff", None):
    rec("GET admin %s" % login, resp(call(login, "GET", "/ot/store/admin")))

# ---- P2: his page (new only)
r = call("owner", "GET", "/ot/store/admin"); html = r.data.decode("utf-8")
open(os.path.join(DUMP, "admin_owner.html"), "w").write(html)
chk("N01 his page answers 200", r.status_code == 200, r.status_code)
chk("N02 the mark the two splicing cards look for is not on it (they pass the page through)", "<b>Kits — one of each kept ready</b>" not in html)
html_ns = re.sub(r"<script.*?</script>", "", html, flags=re.S)
chk("N03 no store-line form on load (no name=iid outside the script that draws the one opened); one '+ Add a store line' form only",
    'name=iid' not in html_ns and len(re.findall(r'<form[^>]*action="[^"]*/ot/store/admin/item"[^>]*>', html_ns)) == 1,
    (html_ns.count('name=iid'), re.findall(r'<form[^>]*action="[^"]*/ot/store/admin/item"[^>]*>', html_ns)[:3]))
chk("N04 neither splicing card was inserted (s1577card / s1581card)", "s1577card" not in html and "s1581card" not in html)
m = re.search(r'<script id=o2data type="application/json">(.*?)</script>', html, re.S)
D = json.loads(m.group(1)) if m else {"items": [], "order": []}
chk("N05 the page's data carries every active line", m and len(D["items"]) == con.execute("SELECT COUNT(*) FROM ots_item WHERE active=1").fetchone()[0])
with Ctx("owner") as db:
    SUM = OS.summary(db); ITS = OS.all_items(db); TO = OS.to_order(ITS)
fcs = dict(re.findall(r'data-f=(\w+)>[^<]*<i>(\d+)</i>', html))
want = {"all": SUM["items"], "order": SUM["out"] + SUM["below_min"] + SUM["expired"], "exp": SUM["expired"] + SUM["expiring"], "np": SUM["unplaced"]}
chk("N06 the filter counts equal summary(): %s" % want, all(int(fcs.get(k, -1)) == v for k, v in want.items()), fcs)
since = "2026-12-24 07:00:00"
nc = con.execute("SELECT COUNT(*) FROM ots_item WHERE active=1 AND COALESCE(cat,'')<>'इम्प्लांट और K-wire' AND (counted_at IS NULL OR counted_at<?)",
                 (since,)).fetchone()[0]
chk("N07 'not counted' = no count since the one-time count began, implants left out (%d)" % nc, int(fcs.get("nc", -1)) == nc, fcs)
chk("N08 the to-order blocks equal to_order() (supplier by supplier)", D.get("order") == [[s or "No supplier set", [i["id"] for i in g]] for s, g in TO])
it = {x["id"]: x for x in D["items"]}
crxh = it.get(crx, {}).get("hist", [])
chk("N09 a line's history: newest first, every kind, the paper linked only where its photo is kept", len(crxh) == 7
    and [h[2] for h in crxh] == ["case", "kit", "in", "out", "in", "count", "count"] and any(h[6] == rid_ph for h in crxh) and not any(h[6] == rid_np for h in crxh), crxh)
chk("N10 a case's clinic ID shows its last 4 only ('…4567'), the kind reads 'case'",
    any(h[2] == "case" and "…4567" in h[5] for h in crxh) and "1234567" not in html, [h for h in crxh if "case" in h[5]])
chk("N11 a kit made reads its kit's name; an old shelf-count ref reads the shelf in words",
    any(h[5].startswith("kit: ") for h in crxh) and any(h[5] == "Iron almirah · shelf 2 · middle" for h in crxh))
ivh = it.get(IDS["IV SET"], {})
chk("N12 the first 20 rows inline, the count of all given (30)", len(ivh.get("hist", [])) == 20 and ivh.get("hn") == 30, (len(ivh.get("hist", [])), ivh.get("hn")))
chk("N13 places in his words: suture box, iron almirah shelf 2 middle, shelf 1 from the count page, OT almirah shelf 1 (old form)",
    it.get(IDS["CRX 1GM"], {}).get("pw") == "Iron almirah · shelf 2 · middle" and it.get(IDS["PERINORM"], {}).get("pw") == "Iron almirah · shelf 1"
    and it.get(IDS["STERILIUM"], {}).get("pw") == "OT almirah · shelf 1" and it.get(IDS["STERILIUM"], {}).get("pk") == "rack|S1"
    and any(x["pw"] == "Suture box" for x in D["items"]))
gp = [g[0] for g in D.get("gplace", [])]
chk("N14 By place groups in the FINAL's order, the OT almirah's three shelves always shown",
    gp[:5] == ["sbox", "box", "main|S1", "main|S2", "main|S3"] and gp[6:9] == ["rack|S1", "rack|S2", "rack|S3"] and gp[-1] == ""
    and all(g[3] for g in D["gplace"] if g[0].startswith("rack|S")), gp)
gc = [g[1] for g in D.get("gcat", [])]
chk("N15 By category in the FINAL's order with the English names", gc[:3] == ["Sutures", "Antibiotic injections", "Medicines & injections"]
    and gc[10] == "Implants & K-wire", gc)
fm = re.search(r'<h2>The last 40 changes</h2><span class=r>last: ([^<]*)</span>', html)
chk("N16 the last-40 line names the newest change; the 26-Dec re-types show as one row ('3 re-types folded (4 → 402 → 40229 → 9)')",
    fm and "3 re-types folded (4 → 402 → 40229 → 9)" in html, fm and fm.group(1))
chk("N17 the folded lines: Drums, Kits, DTH pharmacy, master list, Settings, Who uses what, the last 40 -- each a closed <details>",
    all(('<details class="card one"><summary><h2>%s</h2>' % t) in html for t in ("Drums", "Kits", "Taken from DTH pharmacy", "OT master list",
                                                                                "Settings", "Who uses what", "The last 40 changes")))
chk("N18 autoclave with no date reads 'not entered' (amber), never 'overdue'", "autoclave dates not entered yet" in html and "overdue</em>" not in html
    and re.search(r'Autoclave<b class="warn">not entered</b>', html))
chk("N19 the band: Portal, the team's screen, the count page, Related pages (kits, master list, DTH, finder, switches, users, procroom)",
    all(x in html for x in ("&#8962; Portal", "The team's screen", "Count page", "Related pages", "/ot/store/admin/kits", "/ot/store/admin/library",
                            "/ot/store/admin/dth", "/ot/store/find", "#s551switches", "/portal/users", "/procroom")))
chk("N20 the master-list line from the module (to check: names), the DTH line from its module", re.search(r'<h2>OT master list</h2><span class=r>\d+ linked', html)
    and re.search(r'<h2>Taken from DTH pharmacy</h2><span class=r>', html))
chk("N21 no confirm() / alert() on his page", "confirm(" not in html and "alert(" not in html)

# ---- P3: the new door
r = call("owner", "GET", "/ot/store/admin/item/%d/history" % crx); j = r.get_json(silent=True) or {}
chk("D01 the history door answers his login: the whole list of the line, newest first", r.status_code == 200 and j.get("ok") and j.get("n") == 7
    and len(j.get("rows", [])) == 7 and j["rows"][0][0] >= j["rows"][-1][0], (r.status_code, j.get("n")))
r = call("owner", "GET", "/ot/store/admin/item/%d/history" % IDS["IV SET"]); j = r.get_json(silent=True) or {}
chk("D02 all 30 rows of a long line", j.get("n") == 30 and len(j.get("rows", [])) == 30)
chk("D03 Shavez and the staff are refused; no login is sent to sign in; a line that does not exist: 404",
    call("manager", "GET", "/ot/store/admin/item/%d/history" % crx).status_code == 403 and call("staff", "GET", "/ot/store/admin/item/%d/history" % crx).status_code == 403
    and call(None, "GET", "/ot/store/admin/item/%d/history" % crx).status_code == 302 and call("owner", "GET", "/ot/store/admin/item/987654/history").status_code == 404)
before = con.execute("SELECT COUNT(*), COALESCE(MAX(id),0) FROM ots_move").fetchone()
call("owner", "GET", "/ot/store/admin/item/%d/history" % crx); call("owner", "GET", "/ot/store/admin")
chk("D04 his page and the door write nothing", tuple(con.execute("SELECT COUNT(*), COALESCE(MAX(id),0) FROM ots_move").fetchone()) == tuple(before))

# ---- P4: the count page writes one row per settled value (F-2501)
setv("ots.count1", "on")


def nmoves(iid):
    return con.execute("SELECT COUNT(*) FROM ots_move WHERE item_id=?", (iid,)).fetchone()[0]


def lastmove(iid):
    return tuple(con.execute("SELECT kind, delta, qty_after, ref FROM ots_move WHERE item_id=? ORDER BY id DESC LIMIT 1", (iid,)).fetchone() or ())


m0 = nmoves(ch)
for q in ("4", "402", "40229", "9"):
    call("staff", "POST", "/ot/store/count/one", js={"id": ch, "q": q})
qn = con.execute("SELECT qty FROM ots_item WHERE id=?", (ch,)).fetchone()[0]
chk("C01 4 -> 402 -> 40229 -> 9 from 18: ONE count row, -9 -> 9; the line itself 9", nmoves(ch) == m0 + 1 and lastmove(ch) == ("count", -9, 9, "first count") and qn == 9,
    (nmoves(ch) - m0, lastmove(ch), qn))
call("staff", "POST", "/ot/store/count/one", js={"id": ch, "q": "9", "exp": "02/29"})
chk("C02 the same number again (an expiry typed after it): still one row", nmoves(ch) == m0 + 1, nmoves(ch) - m0)
sy = IDS["SYRINGE 10ML"]
con.execute("UPDATE ots_item SET qty=5 WHERE id=?", (sy,)); con.commit(); s0 = nmoves(sy)
call("staff", "POST", "/ot/store/count/one", js={"id": sy, "q": "5"})
chk("C03 a count that leaves a line where it was writes no '+0' row (the line is still marked counted)", nmoves(sy) == s0
    and (con.execute("SELECT counted_at FROM ots_item WHERE id=?", (sy,)).fetchone()[0] or "") >= since, nmoves(sy) - s0)
cg = IDS["CATH 22"]; g0 = nmoves(cg)
call("staff", "POST", "/ot/store/count/one", js={"id": cg, "q": "3"}); call("staff", "POST", "/ot/store/count/one", js={"id": cg, "q": "2"})
chk("C04 typed away and back to where it was within the minute: no row left", nmoves(cg) == g0, nmoves(cg) - g0)
lt = IDS["Vicryl 2352 (1)"]; l0 = nmoves(lt)
call("staff", "POST", "/ot/store/count/one", js={"id": lt, "lots": [{"q": "4", "e": "03/27"}, {"q": "40", "e": "09/27"}]})
call("staff", "POST", "/ot/store/count/one", js={"id": lt, "lots": [{"q": "4", "e": "03/27"}, {"q": "4", "e": "09/27"}]})
chk("C05 a count split by expiry, re-typed: one row, its total 8", nmoves(lt) == l0 + 1 and lastmove(lt)[2] == 8, (nmoves(lt) - l0, lastmove(lt)))
_now0 = OS._now
OS._now = lambda: "2026-12-26 11:35"
call("staff", "POST", "/ot/store/count/one", js={"id": ch, "q": "11"})
chk("C06 a new value five minutes later is a new row (+2 -> 11)", nmoves(ch) == m0 + 2 and lastmove(ch) == ("count", 2, 11, "first count"), (nmoves(ch) - m0, lastmove(ch)))
OS._now = lambda: "2026-12-26 11:35"
call("owner", "POST", "/ot/store/count/one", js={"id": ch, "q": "12"})
chk("C07 another person's count within the minute is its own row", nmoves(ch) == m0 + 3 and lastmove(ch)[1:3] == (1, 12), (nmoves(ch) - m0, lastmove(ch)))
OS._now = _now0
setv("ots.count1", "off")

# ---- P5: his edit form's shelf
su = con.execute("SELECT id FROM ots_item WHERE place='sbox' LIMIT 1").fetchone()[0]
row = con.execute("SELECT name, cat, supplier, minq FROM ots_item WHERE id=?", (su,)).fetchone()
call("owner", "POST", "/ot/store/admin/item", data={"act": "edit", "iid": su, "name": row[0], "cat": row[1], "supplier": row[2] or "", "minq": "", "shelf": "sbox|"})
chk("E01 saving a suture line keeps it in the suture box (before: the save wiped its place)",
    tuple(con.execute("SELECT place, cell FROM ots_item WHERE id=?", (su,)).fetchone()) == ("sbox", None))
av = IDS["AVIL INJ"]
call("owner", "POST", "/ot/store/admin/item", data={"act": "edit", "iid": av, "name": "AVIL INJ", "cat": "दवा और इंजेक्शन", "supplier": "DTH", "minq": "", "shelf": "rack|R-M"})
chk("E02 the OT almirah's shelf 2 right is taken, stored as the iron almirah's form ('R-M')",
    tuple(con.execute("SELECT place, cell FROM ots_item WHERE id=?", (av,)).fetchone()) == ("rack", "R-M"))
fr = call("staff", "GET", "/ot/store/find?view=shelf&place=rack&cell=M").data.decode("utf-8").split("<script id=osdata")[0]   # the shelf rows, not the search data
chk("E03 the staff's finder shows it on the OT almirah's middle shelf, as before for its old form", "AVIL INJ" in fr)
call("owner", "POST", "/ot/store/admin/item", data={"act": "edit", "iid": av, "name": "AVIL INJ", "cat": "दवा और इंजेक्शन", "supplier": "DTH", "minq": "", "shelf": "rack|Q-Z"})
chk("E04 a made-up shelf is refused (no shelf), as before", tuple(con.execute("SELECT place, cell FROM ots_item WHERE id=?", (av,)).fetchone()) == (None, None))

# ---- O: the opening stock on his page (S1693)
r = call("owner", "GET", "/ot/store/admin"); html = r.data.decode("utf-8")
D = json.loads(re.search(r'<script id=o2data type="application/json">(.*?)</script>', html, re.S).group(1)); it = {x["id"]: x for x in D["items"]}
eh = it.get(IDS["Ethilon 3336 (2)"], {}).get("hist", [])
chk("O01 a line counted in the one-time count: its settled count reads 'opening stock' (no plus or minus) and the re-types before it fold away",
    len(eh) == 4 and eh[0][2] == "opening stock" and eh[0][3] is None and eh[0][4] == 9 and eh[0][7] == "open" and all(h[7] == "old" for h in eh[1:]), eh)
chk("O02 the last 40 changes say 'opening stock' for it, with no change figure",
    re.search(r"<td class=k>opening stock</td><td>Ethilon 3336 \(2\)</td>\s*<td class=\"num \"></td>", html) is not None)
ch = it.get(crx, {}).get("hist", [])
chk("O03 a line not counted since the one-time count began: no opening, nothing folded", ch and all(h[7:8] == [""] for h in ch) and not any(h[2] == "opening stock" for h in ch))
setv("ots.count1", "on")
pg = call("staff", "GET", "/ot/store/count").data.decode("utf-8")
CD = json.loads(re.search(r'<script id=ocdata type="application/json">(.*?)</script>', pg, re.S).group(1))
order_ok = all([r["done"] for r in sec["rows"]] == sorted(r["done"] for r in sec["rows"]) for sec in CD["secs"])
chk("O04 the count page lists each section's lines still to count first, and the heading says how many are left ('बाकी')",
    order_ok and any(r["done"] for sec in CD["secs"] for r in sec["rows"]) and "हो गए · '+(rs.length-d)+' बाकी'" in pg, [[r["done"] for r in sec["rows"]][:8] for sec in CD["secs"]])
setv("ots.count1", "off")
DS = opt("--data")
if DS:
    import subprocess
    cp = os.path.join(work, "copy.db"); bk = sqlite3.connect(cp); con.backup(bk); bk.close()
    uf = os.path.join(work, "undo.json")

    def dump(path=cp):
        x = sqlite3.connect(path)
        try:
            return [x.execute("SELECT * FROM ots_item ORDER BY id").fetchall(), x.execute("SELECT * FROM ots_move ORDER BY id").fetchall(),
                    x.execute("SELECT item_id, qty, expiry, at, by_whom FROM ots_lot ORDER BY item_id, qty, expiry").fetchall(),
                    x.execute("SELECT * FROM settings ORDER BY key").fetchall()]
        finally:
            x.close()
    x = sqlite3.connect(cp)
    x.execute("INSERT INTO ots_lot(item_id, qty, expiry, at, by_whom) VALUES(?, 4, '2027-08', ?, 'walk')", (IDS["DNS 500 ML"], T0)); x.commit()
    NC = x.execute("SELECT id FROM ots_item WHERE active=1 AND COALESCE(cat,'')<>'इम्प्लांट और K-wire' AND (counted_at IS NULL OR counted_at<?)", (since,)).fetchall()
    NCV = x.execute("SELECT COUNT(*) FROM ots_item WHERE active=1 AND COALESCE(cat,'')<>'इम्प्लांट और K-wire' AND (counted_at IS NULL OR counted_at<?) "
                    "AND (qty IS NOT NULL OR expiry IS NOT NULL)", (since,)).fetchone()[0]
    CA0 = dict(x.execute("SELECT id, counted_at FROM ots_item").fetchall()); IMPL0 = x.execute("SELECT id, qty FROM ots_item WHERE cat='इम्प्लांट और K-wire' ORDER BY id").fetchall()
    x.close()
    D0 = dump()

    def run(*a, db=cp):
        p = subprocess.run([sys.executable, "-B", DS, "--db", db, "--undo-file", uf] + list(a), capture_output=True, text=True, timeout=120)
        return p.returncode, p.stdout + p.stderr
    rc, o = run("--dry")
    chk("S01 the dry run finds every line not counted since the one-time count began (implants left out): %d, %d to blank" % (len(NC), NCV),
        rc == 0 and ("DRY: %d lines not counted" % len(NC)) in o and ("%d would be set to blank" % NCV) in o, o[-300:])
    chk("S02 the dry run writes nothing", dump() == D0)
    rc, o = run("--apply", "--now", "2026-12-27 12:50")
    x = sqlite3.connect(cp)
    still = x.execute("SELECT COUNT(*) FROM ots_item WHERE active=1 AND COALESCE(cat,'')<>'इम्प्लांट और K-wire' AND (counted_at IS NULL OR counted_at<?) "
                      "AND (qty IS NOT NULL OR expiry IS NOT NULL)", (since,)).fetchone()[0]
    mv = x.execute("SELECT COUNT(*) FROM ots_move WHERE kind='out' AND ref='set to blank for the one-time count — his word 27-Dec' AND qty_after IS NULL").fetchone()[0]
    ca1 = dict(x.execute("SELECT id, counted_at FROM ots_item").fetchall()); impl1 = x.execute("SELECT id, qty FROM ots_item WHERE cat='इम्प्लांट और K-wire' ORDER BY id").fetchall()
    lots_left = x.execute("SELECT COUNT(*) FROM ots_lot WHERE item_id=?", (IDS["DNS 500 ML"],)).fetchone()[0]
    counted_kept = x.execute("SELECT COUNT(*) FROM ots_item WHERE counted_at>=? AND qty IS NOT NULL", (since,)).fetchone()[0]
    x.close()
    chk("S03 applied: every not-counted line blank with no expiry, one move each, its split cleared; 'counted' untouched; implants untouched",
        rc == 0 and still == 0 and mv == NCV and ca1 == CA0 and impl1 == IMPL0 and lots_left == 0 and counted_kept > 0 and "DATA DONE: %d of %d" % (NCV, len(NC)) in o,
        (rc, still, mv, NCV, ca1 == CA0, impl1 == IMPL0, lots_left, o[-200:]))
    D1 = dump()
    rc, o = run("--apply")
    chk("S04 a second run says ALREADY DONE and changes nothing", rc == 0 and "ALREADY DONE" in o and dump() == D1, o[-200:])
    rc, o = run("--undo")
    chk("S05 the undo puts every line, move, split and setting back as it was", rc == 0 and dump() == D0 and "DATA UNDONE" in o, o[-200:])
    # on the made-up app itself: blank, then the team counts one -- its count is the opening stock, the blank row folded before it
    rc, o = run("--apply", "--now", "2026-12-26 05:30", db=db_path)     # before the made-up app's own clock (it reads 06:00)
    dn = IDS["DNS 500 ML"]
    s1 = call("owner", "GET", "/ot/store/api/summary").get_json()
    chk("S06 the blank lines read 'not counted' on every page: not 'out', not on the order list",
        rc == 0 and con.execute("SELECT qty FROM ots_item WHERE id=?", (dn,)).fetchone()[0] is None
        and all(x_["id"] != dn for _s, g_ in OS.to_order(OS.all_items(con)) for x_ in g_) if hasattr(OS, "to_order") else False, (rc, o[-150:]))
    setv("ots.count1", "on")
    call("staff", "POST", "/ot/store/count/one", js={"id": dn, "q": "6", "exp": "05/28"})
    setv("ots.count1", "off")
    j = call("owner", "GET", "/ot/store/admin/item/%d/history" % dn).get_json() or {}
    rows = j.get("rows", [])
    chk("S07 then the team counts it (6): that count is its opening stock; the blank-setting row and the old rows fold before it",
        rows and rows[0][2] == "opening stock" and rows[0][4] == 6 and rows[0][3] is None and all(r_[7] == "old" for r_ in rows[1:])
        and any("set to blank" in r_[5] for r_ in rows[1:]), rows[:3])

json.dump({"H": H, "N": NEWCHK}, open(OUT, "w"), indent=0, sort_keys=True)
print("probes", len(H), "checks", len(NEWCHK), "->", OUT)
shutil.rmtree(work, ignore_errors=True)
