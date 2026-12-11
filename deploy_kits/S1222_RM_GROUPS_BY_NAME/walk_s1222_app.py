#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1222_app.py -- S1222_RM_GROUPS_BY_NAME on the REAL scan app: the live app folder copied into a scratch folder with the given
rm.py (TO -- or the live one for the control), on a fresh database the app makes itself. Made-up rows only (dated 2031). Nothing leaves
the process; the scratch is removed.

    python3 -B walk_s1222_app.py --live <the app folder> --shared <the shared folder> --files <folder holding rm.py> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
# green on the live file too: the real app loads
GREEN_BOTH = ("A0",)

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1222app_")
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
            if "NOT mounted" in l or "NOT opened" in l or "S1222" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1222_WALK_DEBUG"):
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


ck("A1 rm.py is S1222 on S1220", lambda: getattr(RM, "K14", "") == "S1222" and getattr(RM, "K12", "") == "S1220")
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
for u, n, r in (("walk_own_s1222", "Walk owner", "owner"), ("walk_mgr_s1222", "Walk manager", "manager")):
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


own, mgr = client("walk_own_s1222"), client("walk_mgr_s1222")
seed = RM.seed_vehicles(dbp) if hasattr(RM, "seed_vehicles") else ""
loc = db.execute("SELECT id FROM locations WHERE visibility='general' ORDER BY id LIMIT 1").fetchone()[0]
ent = {r["name"]: r["id"] for r in db.execute("SELECT id, name FROM entities")}
if "Sanjeevni Medicos" not in ent:
    ent["Sanjeevni Medicos"] = db.execute("INSERT INTO entities(name, visibility, sort) VALUES('Sanjeevni Medicos','general',9)").lastrowid


def asset(name, cat, entname):
    return db.execute("INSERT INTO assets(name, location_id, category, entity_id, created_at) VALUES(?,?,?,?, '2031-01-01 10:00:00')",
                      (name, loc, cat, ent[entname])).lastrowid


PRN = asset("Walk HP LaserJet 2031", "IT / Electronics", "Dr Manoj Clinic")
UPS = asset("Walk Lab UPS 2031", "Electrical (Battery/Inverter/Stabilizer)", "NK Pathology")
MPC = asset("Walk Medical PC 2031", "IT / Electronics", "Sanjeevni Medicos")
ACU = asset("Walk AC OPD 2031", "Appliance", "Dr Manoj Clinic")
db.commit()
MOB = "9" + "7" * 5 + "0" * 3 + "1"                                   # made-up, built at run time (F-185: no number in the repository)
MOB2 = "8" + "6" * 5 + "0" * 3 + "2"
JOBS = lambda: db.execute("SELECT COUNT(*) FROM rm_job").fetchone()[0]   # noqa: E731


def D(h):
    m = re.search(r"var D = (\{.*?\});\n", h, re.S)
    return json.loads(m.group(1)) if m else {}


def item_of(d, k):
    return next((i for i in d.get("items", []) if i["k"] == k), None)




NAMES = (("Walk Beetel telephone 2031", "IT / Electronics", "ac"), ("Walk Panasonic AC 2031", "Other", "ac"), ("Walk TCL LED TV 32 2031", "IT / Electronics", "ac"),
         ("Walk Door lock controller 2031", "IT / Electronics", "building"), ("Walk Dura slim led 2031", "IT / Electronics", "building"),
         ("Walk Hexastyle smart wifi 2031", "IT / Electronics", "building"), ("Walk Traction 2031", "Other", "building"),
         ("Walk Scooty battery 2031", "Electrical (Battery/Inverter/Stabilizer)", "vehicles"), ("Walk Generator battery 2031", "Electrical (Battery/Inverter/Stabilizer)", "power"),
         ("Walk Reception laptop 2031", "IT / Electronics", "printers"), ("Walk Dell monitor 2031", "IT / Electronics", "printers"),
         ("Walk Gaurav scientific 2031", "Lab Equipment", "lab"), ("Walk FDR AMC 2031", "Dr MK Clinic Equipment", "clinic"))
IDS = {n: asset(n, c, "Dr Manoj Clinic") for n, c, _g in NAMES}
M1, M2 = asset("Walk Mobile 2031", "IT / Electronics", "Dr Manoj Clinic"), asset("Walk Mobile 2031", "IT / Electronics", "Dr Manoj Clinic")
db.commit()
d = D(html(own.get("/rm/log")))
grp = {i["k"]: i for i in d.get("items", [])}
wrong = [(n, (grp.get("a%d" % IDS[n]) or {}).get("g"), g) for n, _c, g in NAMES if (grp.get("a%d" % IDS[n]) or {}).get("g") != g]
ck("G1 the NAME decides the group: phones / AC / TV -> AC & appliance; door lock / LED lights / smart wifi / traction -> Building; a scooty's "
   "battery -> Vehicle; a generator battery -> Genset; laptop / monitor -> Printer & computer; the lab and clinic categories kept",
   lambda: d and not wrong, lambda: wrong)
pr = [i["name"] for i in d.get("items", []) if i["g"] == "printers"]
ck("G2 in Printer / computer the printer comes first, then the rest by name",
   lambda: pr[:1] == ["Walk HP LaserJet 2031"] and pr[1:] == sorted(pr[1:], key=str.lower) and "Walk Beetel telephone 2031" not in pr, lambda: pr)
ck("G3 two machines of the same name read 'Walk Mobile 2031 (1)' and '(2)' (by their age), in AC & appliance",
   lambda: grp["a%d" % M1]["name"] == "Walk Mobile 2031 (1)" and grp["a%d" % M2]["name"] == "Walk Mobile 2031 (2)" and grp["a%d" % M2]["g"] == "ac",
   lambda: (grp.get("a%d" % M1), grp.get("a%d" % M2)))
order = [i["g"] for i in d.get("items", []) if i["id"]]
ck("G4 the machines arrive group by group in the screen's order, the four places last",
   lambda: order == sorted(order, key=lambda g: [k for k, _l, _w in RM.QGROUPS].index(g)) and [i["k"] for i in d["items"]][-4:] == ["pclinic", "pnk", "psanj", "pmk"])
n0 = JOBS()
r = own.post("/rm/log", data={"item": "a%d" % M2, "work": ["Service"], "who": "new", "new_name": "Walk Phone repair 2031", "new_mobile": MOB,
                              "parts": "", "service": "150", "mode": "cash", "fw": "clinic", "go": "save"})
J = db.execute("SELECT * FROM rm_job ORDER BY id DESC LIMIT 1").fetchone()
ck("G5 a save on the second 'Walk Mobile 2031' lands on that very machine (the numbering is the screen's only), trade AC & cooling from its new group",
   lambda: r.status_code == 302 and JOBS() == n0 + 1 and J["asset_id"] == M2 and J["trade"] == "ac" and J["title"] == "Service",
   lambda: (r.status_code, dict(J) if J else None))
ck("G6 the R&M main page and the job card still open", lambda: own.get("/rm").status_code == 200 and own.get("/rm/job/%d" % J["id"]).status_code == 200)
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH + ("G6",)]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
