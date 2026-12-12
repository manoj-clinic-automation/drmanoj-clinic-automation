#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1226_app.py -- S1226_RM_BATCH_PICKERS on the REAL scan app: the live app folder copied into a scratch folder with the given
rm.py (TO -- or the live one for the control), on a fresh database the app makes itself. Made-up rows only (dated 2031). Nothing leaves
the process; the scratch is removed.

    python3 -B walk_s1226_app.py --live <the app folder> --shared <the shared folder> --files <folder holding rm.py> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
# green on the live file too: the real app loads
GREEN_BOTH = ("A0", "B2", "B3", "B4")

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1226app_")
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
            if "NOT mounted" in l or "NOT opened" in l or "S1226" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1226_WALK_DEBUG"):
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


ck("A1 rm.py is S1226 on S1225; the batch's three anchors placed", lambda: getattr(RM, "K17", "") == "S1226" and getattr(RM, "K16", "") == "S1225" and RM.S1226_PLACED)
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
for u, n, r in (("walk_own_s1226", "Walk owner", "owner"), ("walk_mgr_s1226", "Walk manager", "manager")):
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


own, mgr = client("walk_own_s1226"), client("walk_mgr_s1226")
seed = RM.seed_vehicles(dbp) if hasattr(RM, "seed_vehicles") else ""
loc = db.execute("SELECT id FROM locations WHERE visibility='general' ORDER BY id LIMIT 1").fetchone()[0]
ent = {r["name"]: r["id"] for r in db.execute("SELECT id, name FROM entities")}
if "Sanjeevni Medicos" not in ent:
    ent["Sanjeevni Medicos"] = db.execute("INSERT INTO entities(name, visibility, sort) VALUES('Sanjeevni Medicos','general',9)").lastrowid


def asset(name, cat, entname):
    return db.execute("INSERT INTO assets(name, location_id, category, entity_id, created_at) VALUES(?,?,?,?, '2031-01-01 10:00:00')",
                      (name, loc, cat, ent[entname])).lastrowid


db.commit()
MOB = "9" + "7" * 5 + "0" * 3 + "1"                                   # made-up, built at run time (F-185)
JOBS = lambda: db.execute("SELECT COUNT(*) FROM rm_job").fetchone()[0]   # noqa: E731
GEN = asset("Walk Genset 2031", "Electrical (Battery/Inverter/Stabilizer)", "Dr Manoj Clinic")
SCO = db.execute("INSERT INTO assets(name, location_id, category, entity_id, created_at) VALUES('Walk Scooty 2031 — Activa',?,'Vehicle',?, '2031-01-01 10:00:00')",
                 (loc, ent["Dr Manoj Clinic"])).lastrowid
OWN_LOC = db.execute("INSERT INTO locations(name, visibility) VALUES('Walk home 2031', 'owner_only')").lastrowid
CAR = db.execute("INSERT INTO assets(name, location_id, category, entity_id, created_at) VALUES('Walk Home car 2031',?,'Vehicle',?, '2031-01-01 10:00:00')",
                 (OWN_LOC, ent["Dr Manoj Clinic"])).lastrowid
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('rm.quick_on','on')")
db.commit()


def job(title, fw, final, paid="", wd="2031-03-01", rep=None, aid=None):
    jid = db.execute("INSERT INTO rm_job(title, trade, place, work_date, for_whom, final_amount, paid_mode, paid_on, repeat_months, asset_id, made_by, made_at) "
                     "VALUES(?,?,?,?,?,?,?,?,?,?,'walk','2031-03-01 10:00:00')",
                     (title, "Electrician", "Walk place 2031", wd, fw, final, paid, wd if paid else None, rep, aid)).lastrowid
    db.commit()
    return jid


def log(aid, day, due, work="Service"):
    db.execute("INSERT INTO service_logs(asset_id, log_date, work, cost, done_by, next_due) VALUES(?,?,?,?,?,?)", (aid, day, work, 400, "Walk mech 2031", due))
    db.commit()


def T(c):
    r = c.get("/rm/api/tile")
    try:
        return r.status_code, json.loads(r.get_data(as_text=True))
    except ValueError:
        return r.status_code, None


JA = job("Walk wiring OPD 2031", "clinic", 1200)
JC = job("Walk genset service 2031", "clinic", 3000, paid="cash", wd="2031-02-20", rep=1)
s1, j1 = T(own)
ck("L1 no service logs: the line as S1225 gave it, the job named: '1 unpaid . upkeep due 20-Mar . Walk genset service 2031'",
   lambda: s1 == 200 and j1["line"] == "1 unpaid · upkeep due 20-Mar · Walk genset service 2031", lambda: j1)
log(SCO, "2031-02-15", "2031-03-15")
s2, j2 = T(own)
ck("L2 the scooty's service log, next due 15-Mar (earlier): 'upkeep due 15-Mar . Walk Scooty 2031' -- the name up to its dash",
   lambda: j2["line"] == "1 unpaid · upkeep due 15-Mar · Walk Scooty 2031" and j2["due"] == "2031-03-15", lambda: j2)
log(SCO, "2031-03-09", "2031-06-09")
s3, j3 = T(own)
ck("L3 a newer log moves the scooty's next due to June: the genset's job is the earliest again",
   lambda: j3["line"] == "1 unpaid · upkeep due 20-Mar · Walk genset service 2031", lambda: j3)
log(CAR, "2030-12-01", "2031-03-01")
s4, j4 = T(own)
s5, j5 = T(mgr)
ck("L4 the home car's log, past due: Dr Manoj 'upkeep overdue . Walk Home car 2031'; Shavez never sees the home car (his line: the genset)",
   lambda: j4["line"] == "1 unpaid · upkeep overdue · Walk Home car 2031" and s5 == 200
   and j5["line"] == "1 unpaid · upkeep due 20-Mar · Walk genset service 2031", lambda: (j4, s5, j5))
db.execute("INSERT INTO service_logs(asset_id, log_date, work, next_due) VALUES(?, '2031-03-09', 'Walk oil 2031', 'not a date')", (GEN,))
db.commit()
s6, j6 = T(own)
ck("L5 a log whose next due is not a date is passed over (no error)", lambda: s6 == 200 and j6["ok"] and "overdue" in j6["line"], lambda: (s6, j6))
H = html(own.get("/rm"))
ck("B1 the batch on the page: the date a date picker (today the latest), the machine a type-to-find box with suggestions; the old pick-list gone",
   lambda: 'd.type = "date"' in H and "d.max = S1226_TODAY" in H and 'mn.setAttribute("list", "bitems")' in H and "S1226_DL.id = \"bitems\"" in H
   and 'opt(m, "", "pick…")' not in H and "Machine (type to find)" in H, lambda: H.count("S1226"))
n0 = JOBS()
r = own.post("/rm/batch", data={"n": "2", "r0_day": "2031-03-08", "r0_item": "a%d" % SCO, "r0_works": "Service", "r0_who": "Walk mech 2031",
                                "r0_mobile": MOB, "r0_parts": "100", "r0_service": "300", "r0_fw": "clinic", "r0_mode": "cash", "r1_day": "2031-03-08"},
             content_type="multipart/form-data")
jj = last_job()
ck("B2 a row with a picked date (yyyy-mm-dd) saves on that day; a row with only a date is ignored", lambda: r.status_code == 302 and JOBS() == n0 + 1
   and jj["work_date"] == "2031-03-08" and jj["asset_id"] == SCO, lambda: (r.status_code, JOBS() - n0, jj["work_date"]))
r = own.post("/rm/batch", data={"n": "1", "r0_day": "", "r0_item": "a%d" % SCO, "r0_works": "Puncture", "r0_who": "Walk mech 2031",
                                "r0_service": "50", "r0_fw": "clinic", "r0_mode": "cash"}, content_type="multipart/form-data")
ck("B3 no date picked: today, as before", lambda: r.status_code == 302 and last_job()["work_date"] == "2031-03-10", lambda: (r.status_code, last_job()["work_date"]))
r = own.post("/rm/batch", data={"n": "1", "r0_day": "2031-03-08", "r0_item": "", "r0_works": "Service", "r0_who": "Walk mech 2031", "r0_service": "50"},
             content_type="multipart/form-data")
ck("B4 a row whose machine name matched nothing (no key sent) saves nothing, as before", lambda: JOBS() == n0 + 2, lambda: JOBS() - n0)
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
