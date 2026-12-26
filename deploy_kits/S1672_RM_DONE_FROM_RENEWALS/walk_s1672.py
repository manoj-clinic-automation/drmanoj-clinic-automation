#!/usr/bin/env python3
"""walk_s1672.py -- S1672_RM_DONE_FROM_RENEWALS (F-1956 second half), on a made-up root:
    python3 -B walk_s1671.py --live <the app folder> --files <folder holding the rm.py (+ rm_pay.py) to test>
The real app (every module of the live folder; rm.py and rm_pay.py from --files) on a made-up database and a frozen clock. A
person's Done / Mark renewed / mail Apply on an R&M upkeep row of the Renewals page makes the 'Done again' job by itself, at once:
dated the day marked, copied as 'Done again' copies, the Paid amount as its final, Paid? left; their new expiry stands; one job
per renewal, never twice; R&M's own 'Done again' still renews as before; a row that is not R&M's makes no job. No live data.
Prints 'FAILS <n> of <m>' and 'RESULT GREEN|RED'. The control (S1671's rm.py) must go red."""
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
import os, re, shutil, sqlite3, sys, tempfile


def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
NO_ENV = "--no-env" in sys.argv
KIT_FILES = ("rm.py", "rm_pay.py")
work = tempfile.mkdtemp(prefix="walk_s1672p_")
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
    R.append((bool(cond), name)); print(("PASS " if cond else "FAIL ") + name + ((" -- " + str(extra)[:300]) if (extra and not cond) else ""))


def trial(name, fn):
    try:
        return fn()
    except Exception as e:                                   # noqa: BLE001  (a red, never a crash: the control must report)
        ok(name, False, "%s: %s" % (type(e).__name__, e)); return None


U = {"owner": {"id": 1, "username": "manoj", "display_name": "Dr Manoj", "role": "owner", "active": 1},
     "manager": {"id": 2, "username": "shavez", "display_name": "Shavez", "role": "manager", "active": 1}}
WHO = {"u": U["owner"]}
A.current_user = lambda: WHO["u"]
cl = A.app.test_client()
RM = sys.modules.get("rm"); SD = sys.modules.get("sorting_desk")
con = sqlite3.connect(db_path); con.row_factory = sqlite3.Row
now0 = "%s 09:00:00" % dd(0)
con.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('rm.on', 'on')"); con.commit()
for _c, _ty in (("page_of", "INTEGER"), ("dup_of", "INTEGER"), ("challan_state", "TEXT"), ("challan_of", "INTEGER"), ("lane", "TEXT"), ("mixed", "INTEGER"),
                ("subgroup", "TEXT"), ("doc_kind", "TEXT"), ("stamp_no", "TEXT"), ("bill_no", "TEXT"), ("bill_date", "TEXT"), ("vendor", "TEXT")):
    if _c not in {r[1] for r in con.execute("PRAGMA table_info(bills)")}:
        con.execute("ALTER TABLE bills ADD COLUMN %s %s" % (_c, _ty))
con.commit()


class Ctx:
    def __enter__(s):
        s.c = A.app.test_request_context(); s.c.__enter__(); g.user = WHO["u"]; return A.get_db()

    def __exit__(s, *a):
        s.c.__exit__(*a)


NB = [0]


def bill(vendor, total, kind="bill", lane="clinic", sg="rm", day=None):
    NB[0] += 1
    cols = {r[1] for r in con.execute("PRAGMA table_info(bills)")}
    v = {"vendor": vendor, "total_amount": total, "doc_kind": kind, "lane": lane, "subgroup": sg, "status": "approved",
         "stamp_no": "B-9%03d" % NB[0], "bill_no": str(900 + NB[0]), "bill_date": day or dd(28), "created_at": "%s 10:%02d:00" % (dd(28), NB[0]),
         "kind": "Consumable"}
    v = {k: x for k, x in v.items() if k in cols}
    cur = con.execute("INSERT INTO bills(%s) VALUES(%s)" % (",".join(v), ",".join("?" * len(v))), list(v.values()))
    con.commit()
    return cur.lastrowid


def live_pays():
    return con.execute("SELECT * FROM paper_payment WHERE voided_at='' ORDER BY id").fetchall()


def allocs_of(pid):
    return {r["bill_id"]: (r["amount"], r["bill_created_at"]) for r in con.execute("SELECT * FROM paper_payment_bill WHERE payment_id=? AND voided_at=''", (pid,))}


def state(bid):
    with Ctx() as db:
        return SD.paid_state(db, SD._row(db, bid))


def form_of(jid):
    """The job card's own form, read from the page and filled the same way (the page's own fields, as a person posts them)."""
    h = cl.get("/rm/job/%d" % jid).get_data(as_text=True)
    f = {}
    for m in re.finditer(r'<input name=(\w+)[^>]*?value="([^"]*)"', h):
        f[m.group(1)] = m.group(2)
    for m in re.finditer(r'<select name=(\w+)>(.*?)</select>', h, re.S):
        sel = re.search(r'<option value="([^"]*)" selected', m.group(2)) or re.search(r'<option selected>([^<]*)<', m.group(2))
        f[m.group(1)] = sel.group(1) if sel else ""
    t = re.search(r'<textarea name=note[^>]*>(.*?)</textarea>', h, re.S)
    f["note"] = t.group(1) if t else ""
    return f, h


def post(jid, **chg):
    f, _h = form_of(jid)
    f.update(chg)
    r = cl.post("/rm/job/%d" % jid, data=f)
    return r.status_code


def dump():
    d = sqlite3.connect(db_path); out = []
    for (t,) in d.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
        out.append("%s %r" % (t, sorted(map(repr, d.execute("SELECT * FROM [%s]" % t).fetchall()))))
    d.close(); return out


RO = sys.modules.get("renewals_one")
ok("V00 renewals_one and rm mounted in the made-up app", RO is not None and RM is not None and RM._ro() is not None)
with Ctx() as db:
    j1 = trial("V01a make the upkeep job", lambda: RM.make_job(db, RM._clean(db, {"title": "Genset service", "trade": "machine", "place": "Generator room",
                                                                              "for_whom": "clinic", "repeat": "6", "final": "5200", "paid": "cash"}, True), True))
    db.execute("UPDATE rm_job SET work_date=? WHERE id=?", (dd(28), j1 or 0))
    RM.sync_safe(db); db.commit()


def link(jid):
    r = con.execute("SELECT item_id FROM rm_renewal WHERE job_id=? AND voided_at=''", (jid,)).fetchone()
    return r[0] if r else None


def jobs():
    return con.execute("SELECT * FROM rm_job WHERE voided_at='' ORDER BY id").fetchall()


def open_items():
    return con.execute("SELECT * FROM renewal_item WHERE closed=0 AND what='Genset service' ORDER BY id").fetchall()


it1 = link(j1 or 0)
ok("V01 the upkeep job has its one open row on the Renewals list", it1 is not None and len(open_items()) == 1)
n0 = len(jobs())
exp1 = (_dt.date.today() + _dt.timedelta(days=330)).isoformat()
r = cl.post("/renewals/one/done/%d" % (it1 or 0), data={"how": "renewed", "new_expiry": exp1, "paid": "5400", "paper": "later"})
J = jobs()
j2 = J[-1] if len(J) > n0 else None
ok("V02 Done on the Renewals page makes ONE 'Done again' job in R&M at once", r.status_code in (302, 303) and len(J) == n0 + 1 and j2 is not None
   and j2["again_of"] == j1, (r.status_code, len(J), n0))
ok("V03 dated the day it was marked; name, trade, place, for whom, repeat copied; the Paid amount as its final; Paid? left",
   j2 is not None and j2["work_date"] == dd(0) and (j2["title"], j2["trade"], j2["place"], j2["for_whom"], j2["repeat_months"]) ==
   ("Genset service", "machine", "Generator room", "clinic", 6) and abs((j2["final_amount"] or 0) - 5400) < .01 and (j2["paid_mode"] or "") == "",
   dict(j2) if j2 is not None else None)
ok("V04 its note says where it came from", j2 is not None and "marked done on the Renewals page" in (j2["note"] or "") and "Rs 5,400" in (j2["note"] or ""))
oi = open_items()
ok("V05 the person's new expiry stands: one open row, theirs, the link on the new job",
   len(oi) == 1 and oi[0]["expires_on"] == exp1 and link(j2["id"] if j2 is not None else 0) == oi[0]["id"] and link(j1 or 0) is None, [dict(x) for x in oi])
h = cl.get("/rm").get_data(as_text=True)
ok("V06 the R&M page lists it (Open, unpaid)", "Genset service" in h and "Traceback" not in h)
with Ctx() as db:
    RM.sync_safe(db); db.commit()
post(j1 or 0, note="a later save")
ok("V07 later syncs and saves make no second job and leave the person's date", len(jobs()) == n0 + 1 and open_items()[0]["expires_on"] == exp1)
it2 = link(j2["id"] if j2 is not None else 0)
exp2 = (_dt.date.today() + _dt.timedelta(days=500)).isoformat()
r = cl.post("/renewals/one/renewed/%d" % (it2 or 0), data={"new_expiry": exp2})
J = jobs()
ok("V08 'Mark renewed' on the Renewals page: one more 'Done again' job, of the last one", len(J) == n0 + 2 and J[-1]["again_of"] == (j2["id"] if j2 is not None else -1)
   and J[-1]["final_amount"] is None and "scan its bill" in (J[-1]["note"] or ""), (r.status_code, len(J)))
j3 = J[-1]["id"]
with Ctx() as db:
    j4 = trial("V09a R&M's own Done again", lambda: RM.make_job(db, dict(RM._clean(db, {"title": "Genset service", "trade": "machine", "place": "Generator room",
                                                                                     "for_whom": "clinic", "repeat": "6"}, True), work_date=dd(0)), True, again_of=j3))
    RM.sync_safe(db); db.commit()
oi = open_items()
ok("V09 R&M's own 'Done again' still renews the row as before (no extra job made, one open row, source rm)",
   len(jobs()) == n0 + 3 and len(oi) == 1 and oi[0]["source"] == "rm" and link(j4 or 0) == oi[0]["id"], [dict(x) for x in oi])
with Ctx() as db:
    oth = RO.add_item(db, "Fire licence walk", "Clinic", (_dt.date.today() + _dt.timedelta(days=20)).isoformat(), every_months=12, note="walk", source="typed", who="walk")
    db.commit()
nj = len(jobs())
cl.post("/renewals/one/renewed/%d" % oth, data={"new_expiry": (_dt.date.today() + _dt.timedelta(days=400)).isoformat()})
ok("V10 a row that is not R&M's: renewed, no job made", len(jobs()) == nj)
la = link(j4 or 0)
with Ctx() as db:                                            # two renewals marked before R&M looks (its sync not run between them)
    x1 = RO.renew_item(db, la, (_dt.date.today() + _dt.timedelta(days=600)).isoformat(), who="walk", source="typed")
    RO.renew_item(db, x1, (_dt.date.today() + _dt.timedelta(days=700)).isoformat(), who="walk", source="typed")
    db.commit()
nb = len(jobs())
with Ctx() as db:
    RM.sync_safe(db); db.commit()
J = jobs()
ok("V11 two renewals marked before R&M looked: two 'Done again' jobs, the second of the first", len(J) == nb + 2 and J[-2]["again_of"] == j4
   and J[-1]["again_of"] == J[-2]["id"] and link(J[-1]["id"]) == open_items()[0]["id"], [(x["id"], x["again_of"]) for x in J[-3:]])
nf = sum(1 for x in R if not x[0])
print("FAILS %d of %d" % (nf, len(R))); print("RESULT " + ("GREEN" if nf == 0 else "RED"))
shutil.rmtree(work, ignore_errors=True)
