#!/usr/bin/env python3
"""walk_s1671.py -- S1671_RM_PAID_DESK_PAYMENT (F-1956 first half), on a made-up root:
    python3 -B walk_s1671.py --live <the app folder> --files <folder holding the rm.py (+ rm_pay.py) to test>
The real app (every module of the live folder; rm.py and rm_pay.py from --files) on a made-up database and a frozen clock. An R&M job
marked Paid writes the desk's own payment (one record, the papers' fingerprints, ref RM-000n, the amount paid capped at what each
paper owes; bills first, else the estimate); a re-save never makes a second; a change moves it in place; 'Not yet' voids only the
one R&M wrote; a paper paid on the desk already is left alone; a person's desk void holds until Paid? changes; the job card says it;
a GET writes nothing; a fault in rm_pay never stops the R&M save. No live data read or written.
Prints 'FAILS <n> of <m>' and 'RESULT GREEN|RED'. The control (S1662's rm.py, no rm_pay.py) must go red."""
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
work = tempfile.mkdtemp(prefix="walk_s1671p_")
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


# ---------------------------------------------------------------- 1 a job made from the desk's estimate, Paid cash, final settled lower
b1 = bill("AGARWAL WALK", 5593, kind="estimate")
with Ctx() as db:
    msg, j1 = trial("W01a from_desk runs", lambda: RM.from_desk(db, SD._row(db, b1), {"trade": "machine", "place": "Generator room", "fw": "clinic",
                                                                                    "final": "5200", "paid": "cash"}, "estimate", True)) or ("", None)
    db.commit()
con.execute("UPDATE rm_job SET paid_on=? WHERE id=?", (dd(28), j1 or 0)); con.commit()
with Ctx() as db:
    if hasattr(RM, "_s1671"):
        RM._s1671(db); db.commit()
P = live_pays()
ok("W01 a job marked Paid writes ONE desk payment: Rs 5,200 cash, ref its job number, the estimate's fingerprint",
   len(P) == 1 and abs(P[0]["amount"] - 5200) < .01 and P[0]["mode"] == "cash" and P[0]["ref"] == ("RM-%04d" % (j1 or 0))
   and allocs_of(P[0]["id"]) == {b1: (5200.0, "%s 10:01:00" % dd(28))} and not P[0]["proof_bill_id"], [dict(x) for x in P])
st = state(b1)
ok("W02 the desk reads the paper part-paid, Rs 5,200 of Rs 5,593", st["state"] == "part" and abs(st["paid"] - 5200) < .01, st)
before = dump()
f1, h1 = form_of(j1 or 0)
ok("W03 the job card says what was written (paper, amount, mode, day)", "Written to the paper's payment: B-9001 · Rs 5,200 · cash · %s" %
   ("-".join(reversed(dd(28).split("-")))) in h1, re.findall(r"id=s1671[^<]*", h1)[:1])
ok("W04 opening the job card writes nothing", dump() == before)
# ---------------------------------------------------------------- 2 re-saves and changes
post(j1 or 0)
P = live_pays()
ok("W05 a re-save (nothing changed) never makes a second payment", len(P) == 1 and con.execute("SELECT COUNT(*) FROM paper_payment").fetchone()[0] == 1)
pid0 = P[0]["id"] if P else None
post(j1 or 0, paid="bank")
P = live_pays()
ok("W06 Paid? cash -> bank changes the same payment in place", len(P) == 1 and P[0]["id"] == pid0 and P[0]["mode"] == "bank", [dict(x) for x in P])
post(j1 or 0, final="5593")
P = live_pays()
ok("W07 the final amount raised to the paper's: the payment follows, the desk reads it paid", len(P) == 1 and P[0]["id"] == pid0
   and abs(P[0]["amount"] - 5593) < .01 and state(b1)["state"] == "paid", [dict(x) for x in P])
# ---------------------------------------------------------------- 3 the bill joins: the payment moves from the estimate to the bill
b2 = bill("AGARWAL WALK", 6000, kind="bill")
with Ctx() as db:
    trial("W08a link_paper", lambda: RM.link_paper(db, j1 or 0, SD._row(db, b2), "bill")); db.commit()
P = live_pays()
ok("W08 the bill joined: the one payment now pays the bill (the job's spend Rs 5,593), the estimate no longer",
   len(P) == 1 and P[0]["id"] == pid0 and set(allocs_of(pid0)) == {b2} and abs(allocs_of(pid0)[b2][0] - 5593) < .01 and state(b1)["state"] == "unpaid",
   (allocs_of(pid0) if pid0 else None))
# ---------------------------------------------------------------- 4 Not yet voids only its own; Paid again writes a new one
post(j1 or 0, paid="")
ok("W09 Paid? -> Not yet: R&M's payment voided (kept), its allocations too; the desk reads the bill unpaid",
   not live_pays() and con.execute("SELECT COUNT(*) FROM paper_payment WHERE voided_at<>''").fetchone()[0] == 1
   and state(b2)["state"] == "unpaid" and con.execute("SELECT COUNT(*) FROM paper_payment_bill WHERE voided_at=''").fetchone()[0] == 0)
_f, h9 = form_of(j1 or 0)
ok("W10 an unpaid job's card carries no payment line", "id=s1671" not in h9)
post(j1 or 0, paid="cash", paid_on="-".join(reversed(dd(27).split("-"))))
P = live_pays()
ok("W11 Paid again: one new payment (the old one stays voided)", len(P) == 1 and P[0]["id"] != pid0 and P[0]["paid_on"] == dd(27), [dict(x) for x in P])
# ---------------------------------------------------------------- 5 a paper already paid on the desk is never paid twice
b3 = bill("PLUMBER WALK", 1500)
with Ctx() as db:
    SD.record_payment(db, None, [(SD._row(db, b3), 1500.0)], (dd(20), 1500.0, "cash", ""), "marked paid on the desk"); db.commit()
n0 = con.execute("SELECT COUNT(*) FROM paper_payment").fetchone()[0]
with Ctx() as db:
    _m, j2 = trial("W12a from_desk 2", lambda: RM.from_desk(db, SD._row(db, b3), {"trade": "plumbing", "place": "OPD", "fw": "clinic", "paid": "cash"},
                                                         "bill", True)) or ("", None)
    db.commit()
ok("W12 a paper already paid on the desk: marking its job Paid writes nothing more", con.execute("SELECT COUNT(*) FROM paper_payment").fetchone()[0] == n0
   and abs(state(b3)["paid"] - 1500) < .01)
_f, h12 = form_of(j2 or 0)
ok("W13 its card says it is paid on the desk already", "B-9003 already paid on the desk" in h12, re.findall(r"id=s1671[^<]*", h12)[:1])
# ---------------------------------------------------------------- 6 a person's desk void holds until Paid? changes
pv = live_pays()
mine = [p for p in pv if p["ref"] == ("RM-%04d" % (j1 or 0))]
if mine:
    con.execute("UPDATE paper_payment SET voided_at=?, voided_by='Dr Manoj' WHERE id=?", (dd(0) + " 09:00:00", mine[0]["id"]))
    con.execute("UPDATE paper_payment_bill SET voided_at=?, voided_by='Dr Manoj' WHERE payment_id=?", (dd(0) + " 09:00:00", mine[0]["id"])); con.commit()
post(j1 or 0, note="walk note")
ok("W14 a payment R&M wrote and a person voided on the desk is NOT written again by the next save",
   not [p for p in live_pays() if p["ref"] == ("RM-%04d" % (j1 or 0))])
_f, h14 = form_of(j1 or 0)
ok("W15 the card says it was voided on the desk", "voided on the desk" in h14)
post(j1 or 0, paid_on="-".join(reversed(dd(26).split("-"))))
ok("W16 Paid? changed (a new day): written again", len([p for p in live_pays() if p["ref"] == ("RM-%04d" % (j1 or 0))]) == 1)
# ---------------------------------------------------------------- 7 a voided job; a job with no paper; a fault inside rm_pay
cl.post("/rm/job/%d/void" % (j1 or 0))
ok("W17 the job voided: its payment voided too", not [p for p in live_pays() if p["ref"] == ("RM-%04d" % (j1 or 0))])
with Ctx() as db:
    j3 = trial("W18a make_job", lambda: RM.make_job(db, RM._clean(db, {"trade": "electrical", "place": "OPD", "for_whom": "clinic", "paid": "cash", "final": "300"}, True), True))
    db.commit()
n1 = con.execute("SELECT COUNT(*) FROM paper_payment").fetchone()[0]
_f, h18 = form_of(j3 or 0)
ok("W18 a Paid job with no paper: nothing written; the card says the payment comes with its bill", "No bill on this job yet" in h18
   and n1 == con.execute("SELECT COUNT(*) FROM paper_payment").fetchone()[0])
b4 = bill("FIXER WALK", 800)
if SD is not None:
    _rp = SD._audit_desk                                     # fails AFTER the payment's rows are written: they must be undone
    def _boom(*a, **k):
        raise RuntimeError("walk: the desk's audit fails")
    SD._audit_desk = _boom
    with Ctx() as db:
        trial("W19a link with a fault", lambda: RM.link_paper(db, j3 or 0, SD._row(db, b4), "bill")); db.commit()
    SD._audit_desk = _rp
ok("W19 a fault inside the payment never stops the R&M save (the paper joined) and leaves nothing half-written",
   con.execute("SELECT COUNT(*) FROM rm_job_paper WHERE job_id=? AND bill_id=? AND voided_at=''", (j3 or 0, b4)).fetchone()[0] == 1
   and n1 == con.execute("SELECT COUNT(*) FROM paper_payment").fetchone()[0]
   and con.execute("SELECT COUNT(*) FROM paper_payment_bill WHERE bill_id=?", (b4,)).fetchone()[0] == 0)
post(j3 or 0, note="after the fault")
ok("W20 the next save writes it (Rs 300 on Rs 800: what was paid)", [(round(p["amount"]), allocs_of(p["id"]).keys() == {b4}) for p in live_pays()
                                                                       if p["ref"] == ("RM-%04d" % (j3 or 0))] == [(300, True)])
# ---------------------------------------------------------------- 8 Shavez saves too; the owner-only Dr MK job keeps its lane
WHO["u"] = U["manager"]
st_m = post(j3 or 0, paid="bank")
WHO["u"] = U["owner"]
ok("W21 Shavez's save of Paid? moves the payment the same way", [p["mode"] for p in live_pays() if p["ref"] == ("RM-%04d" % (j3 or 0))] == ["bank"], st_m)
with Ctx() as db:
    w = RM._s1671(db) if hasattr(RM, "_s1671") else None
    db.commit()
ok("W22 a sweep with nothing to change changes nothing", w == {"made": 0, "changed": 0, "voided": 0, "failed": 0}, w)
r = cl.get("/rm")
ok("W23 the R&M page answers", r.status_code == 200 and "Traceback" not in r.get_data(as_text=True))
# ---------------------------------------------------------------- 9 the data step (a job Paid before the kit, as RM-0001 is live)
import subprocess                                            # noqa: E402
DATA = opt("--data") or os.path.join(FILES or "", "data_s1671.py")
b5 = bill("GENSET WALK", 1200)
j4 = con.execute("INSERT INTO rm_job(title, trade, place, for_whom, final_amount, paid_mode, paid_on, made_by, made_at) "
                 "VALUES('Old paid job', 'machine', 'Generator room', 'clinic', 1000, 'cash', ?, 'walk', ?)", (dd(28), now0)).lastrowid
con.execute("INSERT INTO rm_job_paper(job_id, bill_id, bill_created_at, role, added_by, added_at) VALUES(?,?,?,?,?,?)",
            (j4, b5, con.execute("SELECT created_at FROM bills WHERE id=?", (b5,)).fetchone()[0], "estimate", "walk", now0)); con.commit()


def data(*extra):
    if not os.path.exists(DATA):
        return "no data step"
    p = subprocess.run([sys.executable, "-B", "-W", "ignore", DATA, db_path, "--app", APP] + list(extra), capture_output=True, text=True, timeout=120)
    return (p.stdout + p.stderr).strip().splitlines()[-1:] and (p.stdout + p.stderr).strip()


def j4pays():
    return [p for p in live_pays() if p["ref"] == "RM-%04d" % j4]


o = data("--dry")
ok("W24 the data step's dry run works it out and writes nothing", "(dry: nothing written)" in o and not j4pays(), o[-300:])
o = data()
ok("W25 the data step: the job Paid before the kit gets its ONE payment (Rs 1,000 cash on its estimate)",
   "1 payment(s) written" in o and [(round(p["amount"]), p["mode"], list(allocs_of(p["id"]))) for p in j4pays()] == [(1000, "cash", [b5])], o[-300:])
o = data()
ok("W26 the data step again writes nothing", "0 payment(s) written, 0 changed" in o and len(j4pays()) == 1, o[-300:])
o = data("--undo")
ok("W27 --undo voids every payment R&M wrote (kept on record); the desk reads the papers unpaid again",
   "UNDONE" in o and not [p for p in live_pays() if (p["ref"] or "").startswith("RM-")] and state(b5)["state"] == "unpaid"
   and con.execute("SELECT COUNT(*) FROM paper_payment WHERE ref=?", ("RM-%04d" % j4,)).fetchone()[0] == 1, o[-300:])
nf = sum(1 for x in R if not x[0])
print("FAILS %d of %d" % (nf, len(R))); print("RESULT " + ("GREEN" if nf == 0 else "RED"))
shutil.rmtree(work, ignore_errors=True)
