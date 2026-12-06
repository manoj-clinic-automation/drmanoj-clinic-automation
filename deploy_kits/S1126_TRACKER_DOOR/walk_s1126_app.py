#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1126_app.py -- S1126_TRACKER_DOOR on the REAL scan app: the live app folder copied into a scratch folder with the given rm.py
(TO -- or the live one for the control), on a fresh database the app makes itself. Made-up rows only (dated 2031, made-up registration
endings). Nothing leaves the process; the scratch is removed.

    python3 -B walk_s1126_app.py --live <the app folder> --shared <the shared folder> --files <folder holding rm.py> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("A0", "R1", "V3")   # the app loads; the Vehicles page answers (S1120); the renewals door -- the same on the live file

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1126app_")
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
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"), FINANCE_RENEWALS_TOKEN="PUT-THE-TOKEN-HERE")
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        for l in r.stderr.splitlines():                              # notes first: the verdict stays the LAST line (the installer reads it)
            if "NOT mounted" in l or "S1126" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1126_WALK_DEBUG"):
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
ck("A1 rm.py is S1126", lambda: getattr(RM, "K7", "") == "S1126")
if RM is not None:
    RM.TODAY = datetime.date(2031, 3, 12)
_sso0 = ar._sso_user


def _walk_sso():
    if request.headers.get("X-Walk-Reception"):
        return {"id": None, "username": "walkrecep", "display_name": "Walkrecep", "role": "reception", "active": 1}
    return _sso0()


ar._sso_user = _walk_sso
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('walk_own_s1126','Walk owner','owner','x',1)")
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('walk_mgr_s1126','Walk manager','manager','x',1)")
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('rm.on','on')")
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(uname):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


own, mgr = client("walk_own_s1126"), client("walk_mgr_s1126")
rec = ar.app.test_client()
RH = {"X-Walk-Reception": "1"}


def html(r):
    return r.get_data(as_text=True)


seed = RM.seed_vehicles(dbp) if hasattr(RM, "seed_vehicles") else ""
V = {r["vkey"]: r for r in db.execute("SELECT * FROM rm_vehicle")} if seed.startswith("vehicles: 5 made") else {}
ck("R1 the Vehicles page answers the owner (S1120)", lambda: len(V) == 5 and own.get("/rm/vehicles").status_code == 200, lambda: seed)
if V:                                                                # made-up endings: the scooty's tracker, the bike's own plate
    db.execute("UPDATE rm_vehicle SET tracker_dev='4321' WHERE vkey='scooty'")
    db.execute("UPDATE rm_vehicle SET last4='9876' WHERE vkey='bike'")
    db.commit()
D = "/rm/vehicles/api/tracker"
TOK = {"X-Finance-Renewals": "PUT-THE-TOKEN-HERE"}
door = ar.app.test_client()                                          # no login at all: the token is the gate
live = lambda: db.execute("SELECT COUNT(*) FROM rm_vreading WHERE source='tracker' AND voided_at=''").fetchone()[0]
dead = lambda: db.execute("SELECT COUNT(*) FROM rm_vreading WHERE source='tracker' AND voided_at<>''").fetchone()[0]
ROWS = [{"dev": "AB4321", "day": "2031-03-08", "km": 14.6}, {"dev": "4321", "day": "2031-03-09", "km": "0.0"},
        {"dev": "XQ9876", "day": "2031-03-09", "km": 0}, {"dev": "ZZ1111", "day": "2031-03-09", "km": 3},
        {"dev": "4321", "day": "2031-03-13", "km": 5}, {"dev": "4321", "day": "2026-11-30", "km": 5},
        {"dev": "4321", "day": "2031-03-07", "km": 5000}, {"dev": "4321", "day": "nonsense", "km": 2}]
a1, a2 = door.post(D, json={"rows": ROWS}), door.post(D, json={"rows": ROWS}, headers={"X-Finance-Renewals": "wrong"})
a3 = door.get(D, headers=TOK)
ck("T1 no token or a wrong one: 401, nothing saved; a GET is not a door", lambda: a1.status_code == 401 and a2.status_code == 401
   and a3.status_code == 405 and live() == 0, lambda: (a1.status_code, a2.status_code, a3.status_code))
r = door.post(D, json={"rows": ROWS}, headers=TOK)
j = r.get_json(silent=True) or {}
ck("T2 the right token: the scooty's two days saved; the bike's tracker 'not tracked' (its km are the meter's); an unknown device; "
   "a future day, a day before 01-12-2026, 5,000 km and a broken row refused", lambda: r.status_code == 200 and j.get("ok") and j.get("saved") == 2
   and j.get("not_tracked") == 1 and j.get("unknown") == 1 and j.get("refused") == 4 and live() == 2, lambda: (r.status_code, j))
r = door.post(D, json={"rows": ROWS}, headers={"X-Renewals-Token": "PUT-THE-TOKEN-HERE"})
j = r.get_json(silent=True) or {}
ck("T3 the same post again (the other header): nothing new -- same 2", lambda: j.get("same") == 2 and j.get("saved") == 0 and live() == 2 and dead() == 0, lambda: j)
r = door.post(D, json={"rows": [{"dev": "4321", "day": "2031-03-08", "km": 15.2}]}, headers=TOK)
j = r.get_json(silent=True) or {}
k8 = db.execute("SELECT km FROM rm_vreading WHERE source='tracker' AND voided_at='' AND day='2031-03-08'").fetchone()
ck("T4 a different km for a day replaces it, the old kept voided", lambda: j.get("replaced") == 1 and live() == 2 and dead() == 1 and k8[0] == 15.2, lambda: j)
if V:
    db.execute("UPDATE rm_vehicle SET tracker_dev='', last4='4321' WHERE vkey='scooty'")
    db.commit()
r = door.post(D, json={"rows": [{"dev": "4321", "day": "2031-03-10", "km": 7}]}, headers=TOK)
j = r.get_json(silent=True) or {}
ck("T5 with no tracker device noted, the scooty's own last four finds it", lambda: j.get("saved") == 1 and live() == 3, lambda: j)
r = door.post(D, json={"nope": 1}, headers=TOK)
ck("T6 a body with no rows: 400, nothing saved", lambda: r.status_code == 400 and live() == 3)
sc = html(own.get("/rm/vehicles/scooty?ym=2031-03"))
ck("V1 the scooty's page: 22 km in March (15.2 + 0 + 7), the 11th 'no tracker mail that day', the 8th-10th not", lambda: "<b>22 km</b>" in sc
   and sc.count("no tracker mail that day") == 1 and "(its door is the next step)" not in sc and "Apps Script reads each day" in sc,
   lambda: (sc[sc.find("Km this month") - 60:][:80], sc.count("no tracker mail that day")))
last = (db.execute("SELECT value FROM settings WHERE key='rm.tracker_last'").fetchone() or [""])[0]
ck("V2 the last call is kept for the record", lambda: "rows 1 . saved 1 . same 0" in last and "refused 0" in last, lambda: last)
rr = door.get("/renewals/one/api/due", headers=TOK)
ck("V3 the renewals door answers the same token as before", lambda: rr.status_code == 200, lambda: rr.status_code)
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
