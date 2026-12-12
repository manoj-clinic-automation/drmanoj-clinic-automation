#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1228_app.py -- S1228_RM_UPKEEP_LOGS on the REAL scan app: the live app folder copied into a scratch folder with the given
rm.py (TO -- or the live one for the control), on a fresh database the app makes itself. Made-up rows only (dated 2031). Nothing leaves
the process; the scratch is removed.

    python3 -B walk_s1228_app.py --live <the app folder> --shared <the shared folder> --files <folder holding rm.py> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
# green on the live file too: the real app loads
GREEN_BOTH = ("A0", "U1", "U7", "U8")

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1228app_")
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
            if "NOT mounted" in l or "NOT opened" in l or "S1228" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1228_WALK_DEBUG"):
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


ck("A1 rm.py is S1228 on S1227; the list view's two anchors placed", lambda: getattr(RM, "K19", "") == "S1228" and getattr(RM, "K18", "") == "S1227" and RM.S1228_PLACED)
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
for u, n, r in (("walk_own_s1228", "Walk owner", "owner"), ("walk_mgr_s1228", "Walk manager", "manager")):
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


own, mgr = client("walk_own_s1228"), client("walk_mgr_s1228")
seed = RM.seed_vehicles(dbp) if hasattr(RM, "seed_vehicles") else ""
loc = db.execute("SELECT id FROM locations WHERE visibility='general' ORDER BY id LIMIT 1").fetchone()[0]
ent = {r["name"]: r["id"] for r in db.execute("SELECT id, name FROM entities")}
if "Sanjeevni Medicos" not in ent:
    ent["Sanjeevni Medicos"] = db.execute("INSERT INTO entities(name, visibility, sort) VALUES('Sanjeevni Medicos','general',9)").lastrowid


def asset(name, cat, entname):
    return db.execute("INSERT INTO assets(name, location_id, category, entity_id, created_at) VALUES(?,?,?,?, '2031-01-01 10:00:00')",
                      (name, loc, cat, ent[entname])).lastrowid


db.commit()
SCO = db.execute("INSERT INTO assets(name, location_id, category, entity_id, created_at) VALUES('Walk Scooty 2031 — Activa',?,'Vehicle',?, '2031-01-01 10:00:00')",
                 (loc, ent["Dr Manoj Clinic"])).lastrowid
OWN_LOC = db.execute("INSERT INTO locations(name, visibility) VALUES('Walk home 2031', 'owner_only')").lastrowid
CAR = db.execute("INSERT INTO assets(name, location_id, category, entity_id, created_at) VALUES('Walk Zeta car 2031',?,'Vehicle',?, '2031-01-01 10:00:00')",
                 (OWN_LOC, ent["Dr Manoj Clinic"])).lastrowid
GEN = asset("Walk Genset 2031", "Electrical (Battery/Inverter/Stabilizer)", "Dr Manoj Clinic")
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('rm.quick_on','on')")
db.commit()


def log(aid, day, due, work="Service", by="Walk mech 2031"):
    db.execute("INSERT INTO service_logs(asset_id, log_date, work, cost, done_by, next_due) VALUES(?,?,?,?,?,?)", (aid, day, work, 400, by, due))
    db.commit()


def section(h):
    i = h.find("<section id=rmupkeep>")
    return h[i:h.find("</section>", i)] if i >= 0 else ""


def txt(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))


L0 = html(own.get("/rm?view=list"))
ck("U1 no service logs: Recurring upkeep as before ('None yet', no second table)", lambda: "None yet." in section(L0) and "service logs (" not in section(L0),
   lambda: txt(section(L0))[:300])
log(SCO, "2031-03-09", "2031-04-09")
L1 = html(own.get("/rm?view=list"))
S1 = txt(section(L1))
ck("U2 the scooty's log (done 09-03, next 09-04): the list view's Recurring upkeep (1), a table 'From the machines' service logs (1)' with "
   "Service . Walk Scooty . 09-03-2031 . 09-04-2031 . Walk mech 2031 . 'Log the next one' opening that machine",
   lambda: "Recurring upkeep (1)" in S1 and "service logs (1)" in S1 and "Walk Scooty 2031 — Activa" in S1 and "09-03-2031" in S1 and "09-04-2031" in S1
   and "Walk mech 2031" in S1 and ("?machine=%d" % SCO) in section(L1) and "None yet." not in S1, lambda: S1[:600])
M1 = txt(html(own.get("/rm")))
ck("U3 the R&M page: Needs attention 'Upkeep due 09-04 . Walk Scooty ... (service log)'; the Recurring upkeep tile '1 item . next 09-04'",
   lambda: "Upkeep due 09-04 · Walk Scooty 2031" in M1 and "(service log)" in M1 and "upkeep due 09-04" in M1 and "1 item · next 09-04" in M1,
   lambda: M1[M1.find("Needs attention"):][:400] + " ||| " + M1[M1.find("Recurring upkeep"):][:120])
log(CAR, "2030-12-01", "2031-03-01")
L2 = txt(section(html(own.get("/rm?view=list"))))
LM = txt(section(html(mgr.get("/rm?view=list"))))
M2 = txt(html(own.get("/rm")))
ck("U4 the home (Zeta) car's log, past due: Dr Manoj sees it first, marked overdue, and 'Upkeep overdue since 01-03' in Needs attention; Shavez never "
   "sees the home (Zeta) car", lambda: "Walk Zeta car 2031" in L2 and "overdue" in L2 and L2.find("Walk Zeta car") < L2.find("Walk Scooty")
   and "Upkeep overdue since 01-03 · Walk Zeta car 2031" in M2 and "Walk Zeta car" not in LM and "Walk Scooty" in LM, lambda: (L2[:500], LM[:300]))
JC = db.execute("INSERT INTO rm_job(title, trade, place, work_date, for_whom, final_amount, paid_mode, paid_on, repeat_months, asset_id, made_by, made_at) "
                "VALUES('Walk genset service 2031','machine','Generator room','2030-09-20','clinic',3000,'cash','2030-09-20',6,?,'walk','x')", (GEN,)).lastrowid
db.commit()
L3 = txt(section(html(own.get("/rm?view=list"))))
M3 = txt(html(own.get("/rm")))
ck("U5 an R&M repeat job too (genset, due 20-03): both tables; the heading counts 3; the tile '3 items . next 01-03' (the earliest)",
   lambda: "Recurring upkeep (3)" in L3 and "Walk genset service 2031" in L3 and "service logs (2)" in L3 and "3 items · next 01-03" in M3,
   lambda: (L3[:200], M3[M3.find("Recurring upkeep"):][:120]))
log(SCO, "2031-03-10", "2031-09-10")
M4 = txt(html(own.get("/rm")))
L4 = txt(section(html(own.get("/rm?view=list"))))
ck("U6 a newer scooty log moves its next due to September: still listed (10-09-2031), no longer in Needs attention",
   lambda: "10-09-2031" in L4 and "Upkeep due 09-04 · Walk Scooty" not in M4 and M4.count("(service log)") == 1,
   lambda: M4[M4.find("Needs attention"):][:500])
db.execute("INSERT INTO service_logs(asset_id, log_date, work, next_due) VALUES(?, '2031-03-10', 'Walk oil 2031', 'not a date')", (GEN,))
db.commit()
r5 = own.get("/rm?view=list")
ck("U7 a log whose next due is not a date is passed over; the pages open (200)", lambda: r5.status_code == 200 and own.get("/rm").status_code == 200)
C0 = [db.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0] for t in ("rm_job", "service_logs", "renewal_item", "bills")]
for _ in range(2):
    own.get("/rm"); own.get("/rm?view=list"); mgr.get("/rm")
ck("U8 read only: the pages write nothing", lambda: C0 == [db.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0] for t in ("rm_job", "service_logs", "renewal_item", "bills")])
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
