#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1225_app.py -- S1225_RM_TILE_LINE on the REAL scan app: the live app folder copied into a scratch folder with the given
rm.py (TO -- or the live one for the control), on a fresh database the app makes itself. Made-up rows only (dated 2031). Nothing leaves
the process; the scratch is removed.

    python3 -B walk_s1225_app.py --live <the app folder> --shared <the shared folder> --files <folder holding rm.py> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
# green on the live file too: the real app loads
GREEN_BOTH = ("A0", "T9", "T10")

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1225app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        for f in FOUR:
            shutil.copy(os.path.join(FILES, f), os.path.join(app, f))
        SHARED = opt("--shared")
        if SHARED:
            shutil.copytree(SHARED, os.path.join(work, "shared"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__"))
        for d in ("uploads", "key", "fin"):
            os.makedirs(os.path.join(work, d))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=os.path.join(work, "shared" if SHARED else "noshared"),
                   SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "renewals_state.json"),
                   READER_WATCH_STATE=os.path.join(work, "rw_state.json"), READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"),
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        for l in r.stderr.splitlines():                              # notes first: the verdict stays the LAST line (the installer reads it)
            if "NOT mounted" in l or "NOT opened" in l or "S1225" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1225_WALK_DEBUG"):
            print(r.stderr[-4000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
WORK = ARGS[ARGS.index("--inner") + 2]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import datetime                                                      # noqa: E402
import io                                                            # noqa: E402
RES = {}


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:400]) if (d and not ok) else ""))


import asset_register as ar                                          # noqa: E402
from flask import request                                            # noqa: E402

RM = sys.modules.get("rm")
ck("A0 the real app loads; rm.py mounted", lambda: RM is not None and RM.MOUNTED)
if RM is not None:
    RM.TODAY = datetime.date(2031, 3, 10)
import json                                                          # noqa: E402


def _refuses(fn, words):
    try:
        fn()
    except RM.Refused as e:
        return words in str(e)
    except Exception:                                                # noqa: BLE001
        return False
    return False


class _NoRow(dict):
    def __missing__(self, k):
        return 0 if k == "id" else None


def last_job():
    return db.execute("SELECT * FROM rm_job ORDER BY id DESC LIMIT 1").fetchone() or _NoRow()


ck("A1 rm.py is S1225 on S1221", lambda: getattr(RM, "K16", "") == "S1225" and getattr(RM, "K13", "") == "S1221")
_sso0 = ar._sso_user


def _walk_sso():
    k = request.headers.get("X-Walk-Staff")
    if k:
        return {"id": None, "username": k, "display_name": k.title(), "role": "reception", "active": 1}
    return _sso0()


ar._sso_user = _walk_sso
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
for c, t in (("page_of", "INTEGER"), ("mixed", "INTEGER NOT NULL DEFAULT 0")):
    try:
        db.execute("ALTER TABLE bills ADD COLUMN %s %s" % (c, t))
    except sqlite3.OperationalError:
        pass
for u, n, r in (("walk_own_s1225", "Walk owner", "owner"), ("walk_mgr_s1225", "Walk manager", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, n, r))
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('rm.on','on')")
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(uname):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


def html(r):
    return r.get_data(as_text=True)


own, mgr = client("walk_own_s1225"), client("walk_mgr_s1225")
seed = RM.seed_vehicles(dbp) if hasattr(RM, "seed_vehicles") else ""
loc = db.execute("SELECT id FROM locations WHERE visibility='general' ORDER BY id LIMIT 1").fetchone()[0]
ent = {r["name"]: r["id"] for r in db.execute("SELECT id, name FROM entities")}
if "Sanjeevni Medicos" not in ent:
    ent["Sanjeevni Medicos"] = db.execute("INSERT INTO entities(name, visibility, sort) VALUES('Sanjeevni Medicos','general',9)").lastrowid


def asset(name, cat, entname):
    return db.execute("INSERT INTO assets(name, location_id, category, entity_id, created_at) VALUES(?,?,?,?, '2031-01-01 10:00:00')",
                      (name, loc, cat, ent[entname])).lastrowid


db.commit()


def job(title, fw, final, paid="", wd="2031-03-01", rep=None):
    jid = db.execute("INSERT INTO rm_job(title, trade, place, work_date, for_whom, final_amount, paid_mode, paid_on, repeat_months, made_by, made_at) "
                     "VALUES(?,?,?,?,?,?,?,?,?,'walk','2031-03-01 10:00:00')",
                     (title, "Electrician", "Walk place 2031", wd, fw, final, paid, wd if paid else None, rep)).lastrowid
    db.commit()
    return jid


def T(c, h=None):
    r = c.get("/rm/api/tile", headers=h or {})
    try:
        j = json.loads(r.get_data(as_text=True))
    except ValueError:
        j = None
    return r.status_code, j


def counts():
    return tuple(db.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0] for (t,) in
                 db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name").fetchall())


s1, j1 = T(own)
ck("T1 the owner, nothing in R&M: 200, ok, an empty line", lambda: s1 == 200 and j1 and j1["ok"] and j1["line"] == "" and j1["unpaid"] == 0,
   lambda: (s1, j1))
JA = job("Walk wiring OPD 2031", "clinic", 1200)
JB = job("Walk home geyser 2031", "mk", 900)
JC = job("Walk genset service 2031", "clinic", 3000, paid="cash", wd="2031-02-20", rep=1)
JD = job("Walk AC service 2031", "clinic", 500, paid="cash", wd="2030-09-01", rep=12)
JE = job("Walk plumber OPD 2031", "clinic", 700)
BE = db.execute("INSERT INTO bills(created_at, lane, subgroup) VALUES('2031-03-02 10:00:00', 'clinic', 'rm')").lastrowid
db.execute("INSERT INTO rm_job_paper(job_id, bill_id, bill_created_at, role, added_by, added_at) VALUES(?,?,'2031-03-02 10:00:00','receipt','walk','x')",
           (JE, BE))
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('rm.quick_on','off')")
db.commit()
C0 = counts()
s2, j2 = T(own)
ck("T2 the owner: '2 unpaid . upkeep due 20-Mar' (his own Dr MK job counted; a job paid by its receipt paper not; the AC's upkeep, months away, not)",
   lambda: s2 == 200 and j2["line"] == "2 unpaid · upkeep due 20-Mar" and j2["unpaid"] == 2 and j2["due"] == "2031-03-20", lambda: (s2, j2))
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('rm.quick_on','off')")
db.commit()
s3, j3 = T(mgr)
ck("T3 Shavez while the quick log is OFF: refused (403), no line", lambda: s3 == 403 and j3 is None, lambda: (s3, j3))
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('rm.quick_on','on')")
db.commit()
s4, j4 = T(mgr)
ck("T4 Shavez with the quick log ON: '1 unpaid . upkeep due 20-Mar' -- the Dr MK job is not his to count",
   lambda: s4 == 200 and j4["line"] == "1 unpaid · upkeep due 20-Mar" and j4["unpaid"] == 1, lambda: (s4, j4))
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('rm.on','off')")
db.commit()
s5, j5 = T(mgr)
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('rm.on','on')")
db.commit()
ck("T5 Shavez with R&M itself OFF: an empty line (nothing of R&M shown)", lambda: s5 == 200 and j5["line"] == "" and j5["unpaid"] == 0,
   lambda: (s5, j5))
db.execute("UPDATE rm_job SET work_date='2031-01-01', paid_on='2031-01-01' WHERE id=?", (JC,))
db.execute("UPDATE rm_job SET paid_mode='upi', paid_on='2031-03-02' WHERE id IN (?,?)", (JA, JB))
db.commit()
s6, j6 = T(own)
ck("T6 all paid and the genset's month past: 'upkeep overdue' alone", lambda: s6 == 200 and j6["line"] == "upkeep overdue" and j6["unpaid"] == 0,
   lambda: (s6, j6))
db.execute("UPDATE rm_job SET voided_at='2031-03-05 10:00:00', voided_by='walk' WHERE id=?", (JC,))
db.commit()
s7, j7 = T(own)
ck("T7 a voided job counts nowhere: the line empty again (the AC's upkeep is months away)", lambda: s7 == 200 and j7["line"] == "",
   lambda: (s7, j7))
s8, j8 = T(ar.app.test_client(), {"X-Walk-Staff": "reception"})
s9, j9 = T(ar.app.test_client())
ck("T8 reception: refused (403); nobody signed in: sent to the sign-in (302); neither gets a line",
   lambda: s8 == 403 and j8 is None and s9 == 302 and j9 is None, lambda: (s8, s9))
ck("T9 read only: every table's row count unchanged by the calls (the walk's own edits aside)", lambda: counts() == C0, lambda: (C0, counts()))
p1, p2 = own.get("/rm"), own.get("/rm/log")
ck("T10 the R&M page and the quick log open as before (200, the new page and its log)", lambda: p1.status_code == 200 and "id=rm1221" in html(p1)
   and p2.status_code == 200 and "Log a service" in html(p2), lambda: (p1.status_code, p2.status_code))
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
