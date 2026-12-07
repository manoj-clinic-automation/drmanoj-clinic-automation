#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1150_app.py -- S1150_RECEPTION_FUEL_DOORS on the REAL scan app: the live app folder copied into a scratch folder with the given
rm.py (TO -- or the live one for the control), on a fresh database the app makes itself. Made-up rows only (dated 2031). Nothing leaves
the process; the scratch is removed.

    python3 -B walk_s1150_app.py --live <the app folder> --shared <the shared folder> --files <folder holding rm.py> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
# green on the live file too: the app loads, the picker library, the genset, the switches-OFF refusals, the owner's screens,
# reception kept out of every other R&M page, Shavez unchanged, no picker for owner/manager, OFF again
GREEN_BOTH = ("A0", "A2", "F0", "O1", "O2", "D4", "D5", "P1", "X1")

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1150app_")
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
            if "NOT mounted" in l or "S1150" in l or "NOT opened" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1150_WALK_DEBUG"):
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
ck("A1 rm.py is S1150; its six doors re-opened", lambda: getattr(RM, "K8", "") == "S1150" and len(getattr(RM, "S1150_OPENED", [])) == 6,
   lambda: (getattr(RM, "K8", ""), getattr(RM, "S1150_OPENED", None)))
ck("A2 the shared library's 'Kaun kaam kar raha hai?' picker is loaded", lambda: getattr(ar, "S441", None) is not None
   and "__whoS441" in ar.S441.who_script("reception"))
if RM is not None:
    RM.TODAY = datetime.date(2031, 3, 10)
_sso0 = ar._sso_user


def _walk_sso():
    k = request.headers.get("X-Walk-Staff")
    if k:                                                             # the portal's staff SSO: role 'reception', the portal username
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
for u, n, r in (("walk_own_s1150", "Walk owner", "owner"), ("walk_mgr_s1150", "Walk manager", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, n, r))
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('desk.floor','2031-01-01')")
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


own, mgr = client("walk_own_s1150"), client("walk_mgr_s1150")
rec = ar.app.test_client()                                            # the SHARED Reception login, Shivani picked on its picker
rec.set_cookie("clinic_who", "shivani")
RH = {"X-Walk-Staff": "reception"}
per = ar.app.test_client()                                            # a personal staff login (no picker)
PH = {"X-Walk-Staff": "alisha"}


def sw(key, on):
    db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (key, "on" if on else "off"))
    db.commit()


db.execute("INSERT INTO bills(kind, vendor, bill_no, bill_date, total_amount, status, lane, subgroup, doc_kind, challan_state, created_at, stamp_no) "
           "VALUES('Other document','Agarwal Associates','W1','2031-02-28',5593,'captured','other_doc',NULL,'challan','awaiting','2031-03-02 07:01:00','B-0368')")
db.commit()
first = RM.first_entries(dbp) if hasattr(RM, "first_entries") else ""
RM.setup_genset(db)
db.commit()
seed = RM.seed_vehicles(dbp) if hasattr(RM, "seed_vehicles") else ""
V = {r["vkey"]: r for r in db.execute("SELECT * FROM rm_vehicle")}
ck("F0 the genset and the five vehicles are set up (made-up)", lambda: first.startswith("first entries made: RM-0001") and len(V) == 5
   and str((db.execute("SELECT value FROM settings WHERE key='rm.genset_asset'").fetchone() or [""])[0]).strip() != "", lambda: (first, seed))
FU, LG = "/rm/fuel", "/rm/vehicles/log"
sw("rm.diesel_on", False)
sw("rm.vehicles_staff_on", False)
o1 = [rec.get(FU, headers=RH).status_code, rec.get(LG, headers=RH).status_code, per.get(FU, headers=PH).status_code, per.get(LG, headers=PH).status_code]
ck("O1 both switches OFF: reception (shared or personal) is refused both screens", lambda: o1 == [403, 403, 403, 403], lambda: o1)
a, b = own.get(FU), own.get(LG)
ck("O2 the owner opens both screens in English, as before", lambda: a.status_code == 200 and b.status_code == 200 and "Genset diesel" in html(a)
   and "Kitna litre" not in html(a) and "Bike reading and petrol" in html(b), lambda: (a.status_code, b.status_code))

n_f = lambda: db.execute("SELECT COUNT(*) FROM rm_fuel WHERE voided_at=''").fetchone()[0]
sw("rm.diesel_on", True)
d = rec.get(FU, headers=RH)
dh = html(d)
ck("D1 diesel switch ON: the shared Reception login opens the genset screen in Roman Hinglish, with the picker, no owner link",
   lambda: d.status_code == 200 and "Kitna litre" in dh and "__whoS441" in dh and "Kaun kaam kar raha hai?" in dh
   and "/asset/" not in dh, lambda: (d.status_code, dh[:200]))
base = {"day": "09-03-2031", "litres": "20", "rupees": "1860", "before_pct": "25", "after_pct": "100", "source": "pump", "go": "save"}
r = rec.post(FU, data=base, headers=RH)
f1 = db.execute("SELECT * FROM rm_fuel ORDER BY id DESC LIMIT 1").fetchone()
ck("D2 reception saves yesterday's refill: kept as Shivani (Reception), role reception", lambda: n_f() == 1 and f1["day"] == "2031-03-09"
   and f1["litres"] == 20 and f1["by_whom"] == "Shivani (Reception)" and f1["by_role"] == "reception" and "save" in html(r).lower(),
   lambda: dict(f1) if f1 else html(r)[:300])
r = rec.post(FU, data=dict(base, day="10-03-2031", litres="10", rupees="930", before_pct="50", go="scan"), headers=RH)
f2 = db.execute("SELECT * FROM rm_fuel ORDER BY id DESC LIMIT 1").fetchone()
F2 = f2["id"] if f2 is not None else 0
s = rec.get("/rm/fuel/%d/scan" % F2, headers=RH)
u = rec.post("/rm/fuel/%d/slip" % F2, data={"file": (io.BytesIO(b"%PDF-1.4 made-up slip"), "d.pdf")}, content_type="multipart/form-data", headers=RH)
k2 = db.execute("SELECT slip_file FROM rm_fuel WHERE id=?", (F2,)).fetchone()[0] if F2 else ""
ck("D3 'save, then scan': the scanner opens for reception (with the picker) and its slip is kept on its own refill",
   lambda: r.status_code == 302 and r.headers.get("Location", "").endswith("/rm/fuel/%d/scan" % F2) and s.status_code == 200
   and "id=scanroot" in html(s) and "__whoS441" in html(s) and u.status_code == 302 and str(k2).endswith(".pdf"),
   lambda: (r.status_code, r.headers.get("Location"), s.status_code, u.status_code, k2))
GA = db.execute("SELECT id, created_at FROM assets WHERE id=?", (int((db.execute("SELECT value FROM settings WHERE key='rm.genset_asset'").fetchone() or ["0"])[0] or 0),)).fetchone()
OWNF = db.execute("INSERT INTO rm_fuel(asset_id, asset_created_at, day, litres, rupees, tank_before, tank_after, source, slip_file, by_whom, by_role, at) "
                  "VALUES(?, ?, '2031-03-08', 5, 470, 50, 75, '', '', 'Walk owner', 'owner', 'x')", (GA["id"], GA["created_at"] or "")).lastrowid
db.commit()
rec.post("/rm/fuel/%d/slip" % OWNF, data={"file": (io.BytesIO(b"%PDF-1.4 x"), "x.pdf")}, content_type="multipart/form-data", headers=RH)
d4 = [rec.get(p, headers=RH).status_code for p in ("/rm", "/rm/vehicles", "/rm/view", "/rm/vehicles/bike", "/rm/fuel/slip/%d" % (F2 or 1),
                                                    "/rm/people", "/rm/job/new")]
d4.append(rec.post("/rm/fuel/%d/void" % (F2 or 1), headers=RH).status_code)
d4.append(rec.post("/rm/vehicles/staffswitch", data={"on": "1"}, headers=RH).status_code)
ck("D4 reception reaches nothing else of R&M (section, Vehicles, his view, a vehicle, a slip, people, a job, void, the switch); "
   "nor a slip on another person's refill", lambda: d4 == [403] * 9 and
   db.execute("SELECT slip_file FROM rm_fuel WHERE id=?", (OWNF,)).fetchone()[0] == "", lambda: d4)
m1 = mgr.get(FU)
m2 = rec.get(LG, headers=RH)
ck("D5 Shavez opens the genset screen as before; the vehicle screen (its switch OFF) still refuses reception",
   lambda: m1.status_code == 200 and m2.status_code == 403, lambda: (m1.status_code, m2.status_code))

n_r = lambda: db.execute("SELECT COUNT(*) FROM rm_vreading WHERE source='meter' AND voided_at=''").fetchone()[0]
n_v = lambda: db.execute("SELECT COUNT(*) FROM rm_vfuel WHERE voided_at=''").fetchone()[0]
sw("rm.vehicles_staff_on", True)
v = rec.get(LG, headers=RH)
vh = html(v)
ck("V1 vehicle switch ON: the shared Reception login opens the bike / scooty screen in Roman Hinglish, with the picker",
   lambda: v.status_code == 200 and "Bike — subah ka meter" in vh and "Kitne rupaye" in vh and "__whoS441" in vh and "Abhi OFF" not in vh
   and ">Scooty</option>" in vh and "Wagon R" not in vh, lambda: (v.status_code, vh[:200]))
r = rec.post(LG, data={"meter": "5040", "vkey": "scooty", "rupees": "200", "go": "save"}, headers=RH)
mr = db.execute("SELECT * FROM rm_vreading WHERE source='meter' AND voided_at='' ORDER BY id DESC LIMIT 1").fetchone()
vf = db.execute("SELECT * FROM rm_vfuel ORDER BY id DESC LIMIT 1").fetchone()
ck("V2 reception saves the bike's meter and the scooty's petrol: both kept as Shivani (Reception), role reception",
   lambda: n_r() == 1 and n_v() == 1 and mr["meter"] == 5040 and mr["by_whom"] == "Shivani (Reception)" and mr["by_role"] == "reception"
   and vf["rupees"] == 200 and vf["by_whom"] == "Shivani (Reception)" and vf["vehicle_id"] == V["scooty"]["id"]
   and "Bike reading 5040 save ho gayi." in html(r), lambda: html(r)[html(r).find("note"):][:200])
r = rec.post(LG, data={"vkey": "bike", "rupees": "150", "go": "scan"}, headers=RH)
vb = db.execute("SELECT * FROM rm_vfuel ORDER BY id DESC LIMIT 1").fetchone()
VB = vb["id"] if vb is not None else 0
s = rec.get("/rm/vehicles/fuel/%d/scan" % VB, headers=RH)
u = rec.post("/rm/vehicles/fuel/%d/slipadd" % VB, data={"file": (io.BytesIO(b"%PDF-1.4 p"), "p.pdf")}, content_type="multipart/form-data", headers=RH)
OV = db.execute("INSERT INTO rm_vfuel(vehicle_id, day, rupees, slip_file, by_whom, by_role, at) VALUES(?, '2031-03-10', 300, '', 'Walk owner', 'owner', 'x')",
                (V["scooty"]["id"],)).lastrowid
db.commit()
rec.post("/rm/vehicles/fuel/%d/slipadd" % OV, data={"file": (io.BytesIO(b"%PDF-1.4 q"), "q.pdf")}, content_type="multipart/form-data", headers=RH)
ck("V3 'save karke slip scan': the scanner opens for reception, the slip kept on its own entry; never on another person's",
   lambda: r.status_code == 302 and s.status_code == 200 and "__whoS441" in html(s)
   and str(db.execute("SELECT slip_file FROM rm_vfuel WHERE id=?", (VB,)).fetchone()[0]).endswith(".pdf")
   and db.execute("SELECT slip_file FROM rm_vfuel WHERE id=?", (OV,)).fetchone()[0] == "", lambda: (r.status_code, s.status_code, u.status_code))
vp = html(own.get("/rm/vehicles"))
sc = html(own.get("/rm/vehicles/bike?ym=2031-03"))
_v4 = lambda: ("ON — Shavez and reception can open it" in vp, "Shavez can open it" not in vp.replace("Shavez and reception can open it", ""),
               "Shivani (Reception)" in sc)
ck("V4 the owner's Vehicles page says 'Shavez and reception'; his bike page shows the day's entries by Shivani (Reception)",
   lambda: all(_v4()), lambda: _v4())
r = per.post(LG, data={"vkey": "bike", "rupees": "120"}, headers=PH)
pv = db.execute("SELECT * FROM rm_vfuel ORDER BY id DESC LIMIT 1").fetchone()
pg = html(per.get(LG, headers=PH))
ck("N1 a personal staff login is kept under its own name, with no picker", lambda: pv["rupees"] == 120 and pv["by_whom"] == "Alisha"
   and pv["by_role"] == "reception" and "__whoS441" not in pg, lambda: dict(pv) if pv else None)
ck("P1 the owner's and Shavez's screens carry no picker", lambda: "__whoS441" not in html(own.get(FU)) and "__whoS441" not in html(own.get(LG))
   and "__whoS441" not in html(mgr.get(FU)) and "__whoS441" not in html(mgr.get(LG)))
sw("rm.diesel_on", False)
sw("rm.vehicles_staff_on", False)
x1 = [rec.get(FU, headers=RH).status_code, rec.get(LG, headers=RH).status_code, rec.get("/rm/fuel/%d/scan" % (F2 or 1), headers=RH).status_code,
      rec.get("/rm/vehicles/fuel/%d/scan" % (VB or 1), headers=RH).status_code, mgr.get(LG).status_code]
ck("X1 switched OFF again, reception is refused the screens and their scanners, Shavez too (the app has no other role)",
   lambda: x1[:2] == [403, 403] and x1[2] in (403, 404) and x1[3] in (403, 404) and x1[4] == 403, lambda: x1)
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
