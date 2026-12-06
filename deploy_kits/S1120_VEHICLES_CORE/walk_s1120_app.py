#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1120_app.py -- S1120_VEHICLES_CORE on the REAL scan app: the live app folder copied into a scratch folder with the given rm.py
(TO -- or the live one for the control), on a fresh database the app makes itself. Made-up rows only (dated 2031, made-up registration
endings). Nothing leaves the process; the scratch is removed.

    python3 -B walk_s1120_app.py --live <the app folder> --shared <the shared folder> --files <folder holding rm.py> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("A0", "R1")   # the app loads; the R&M page itself answers -- the same on the live file too

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1120app_")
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
            if "NOT mounted" in l or "S1120" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1120_WALK_DEBUG"):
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
BM = sys.modules.get("batteries")
ck("A0 the real app loads; rm.py mounted", lambda: RM is not None and RM.MOUNTED)
ck("A1 rm.py is S1120", lambda: getattr(RM, "K5", "") == "S1120")
if RM is not None:
    RM.TODAY = datetime.date(2031, 3, 10)
_sso0 = ar._sso_user


def _walk_sso():
    if request.headers.get("X-Walk-Reception"):
        return {"id": None, "username": "walkrecep", "display_name": "Walkrecep", "role": "reception", "active": 1}
    return _sso0()


ar._sso_user = _walk_sso
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('walk_own_s1120','Walk owner','owner','x',1)")
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('walk_mgr_s1120','Walk manager','manager','x',1)")
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('rm.on','on')")
# the Batteries page's vehicle places, as on the box (four seeded, the bike's typed) -- made only if the app did not make them
try:
    for sk, nm, sub in (("vehicles.carnival", "Carnival", "Car"), ("vehicles.wagon_r", "Wagon R", "Car"), ("vehicles.vento", "Vento", "Car"),
                        ("vehicles.scooty", "Scooty", "Two-wheeler")):
        db.execute("INSERT OR IGNORE INTO battery_place(seed_key, grp, name, sub, owner_only) VALUES(?,?,?,?,1)", (sk, "vehicles", nm, sub))
    if not db.execute("SELECT 1 FROM battery_place WHERE grp='vehicles' AND name='Bike'").fetchone():
        db.execute("INSERT INTO battery_place(grp, name, sub, owner_only) VALUES('vehicles','Bike','Two-wheeler',1)")
    sp = db.execute("SELECT id FROM battery_place WHERE seed_key='vehicles.scooty'").fetchone()[0]
    db.execute("INSERT INTO battery_fit(place_id, fitted_on, supplier, brand, ah, warranty_months, by_whom, at) "
               "VALUES(?, '2026-03-25', 'Walk Battery Shop', 'Walkbrand', '5', 24, 'walk', '2031-03-01')", (sp,))
except sqlite3.Error as e:
    print("walk note: battery places: %s" % e)
for what, exp in (("Honda Aviator …4321 insurance renewal", "2031-04-01"), ("TVS Star City …8765 insurance renewal", "2032-01-05"),
                  ("VW Vento registration (RC) renewal", "2031-02-01"), ("KIA Carnival insurance", "2031-09-01")):
    db.execute("INSERT INTO renewal_item(what, grp, expires_on, remind_days, every_months, source, created_by) VALUES(?,?,?,30,12,'typed','walk')",
               (what, "Vehicle", exp))
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(uname):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


own, mgr = client("walk_own_s1120"), client("walk_mgr_s1120")
rec = ar.app.test_client()
RH = {"X-Walk-Reception": "1"}


def html(r):
    return r.get_data(as_text=True)


ck("R1 the R&M page answers the owner", lambda: own.get("/rm").status_code == 200)
nplaces0 = db.execute("SELECT COUNT(*) FROM battery_place").fetchone()[0]
nassets0 = db.execute("SELECT COUNT(*) FROM assets").fetchone()[0]
s0 = RM.seed_vehicles(dbp, dry=True) if hasattr(RM, "seed_vehicles") else ""
ck("S0 the dry run writes nothing and names the five", lambda: s0.startswith("vehicles: DRY (nothing written) 5 made")
   and db.execute("SELECT COUNT(*) FROM assets").fetchone()[0] == nassets0, lambda: s0)
s1 = RM.seed_vehicles(dbp) if hasattr(RM, "seed_vehicles") else ""
ck("S1 the first entries: 5 vehicles, 5 battery places linked, 2 last fours (from their own Renewals rows)", lambda: s1.startswith(
   "vehicles: 5 made (Scooty, Bike, Wagon R, VW Vento, Kia Carnival) . already there 0 . battery places linked 5 . last four found 2"), lambda: s1)
s2 = RM.seed_vehicles(dbp) if hasattr(RM, "seed_vehicles") else ""
ck("S2 a second run makes nothing", lambda: s2.startswith("vehicles: 0 made . already there 5")
   and db.execute("SELECT COUNT(*) FROM assets").fetchone()[0] == nassets0 + 5, lambda: s2)
V = {r["vkey"]: r for r in db.execute("SELECT * FROM rm_vehicle")} if s1 else {}
A = {k: db.execute("SELECT * FROM assets WHERE id=?", (v["asset_id"],)).fetchone() for k, v in V.items()}
ck("S3 the records: category Other (never 'Vehicle'); the cars hidden on Personal; the two-wheelers on the clinic", lambda: len(A) == 5
   and all(a["category"] == "Other" for a in A.values()) and all(A[k]["hidden"] == 1 for k in ("wagonr", "vento", "carnival"))
   and all(A[k]["hidden"] == 0 for k in ("scooty", "bike")) and A["scooty"]["name"] == "Scooty — Honda Aviator …4321"
   and V["scooty"]["tracker_dev"] == "4321" and V["bike"]["km_source"] == "meter", lambda: [(k, tuple(a)[:4]) for k, a in A.items()])
ck("S4 the Batteries page makes no second place for them", lambda: len(V) == 5 and BM is not None and (db.execute("INSERT OR REPLACE INTO settings(key,value) "
   "VALUES(?, '2000-01-01')", (BM.SINCE,)) is not None) and (db.commit() is None) and (BM.auto_places(db) >= 0)
   and db.execute("SELECT COUNT(*) FROM battery_place").fetchone()[0] == nplaces0)
o = html(own.get("/rm/vehicles"))
ck("P1 the owner's Vehicles page: the five, the chips from Renewals, the battery, Add for a car, side by side", lambda: all(x in o for x in (
   "Scooty — Honda Aviator …4321", "Bike — TVS Star City …8765", "Wagon R", "VW Vento", "Kia Carnival", "Insurance · 01-04-2031",
   "RC · 01-02-2031", "PUC · not on the list", "Walkbrand · 5 Ah · fitted 25-03-2026 · warranty 24 months · Walk Battery Shop",
   "Add for a car (yours only)", "side by side", "you, at refuels", "tracker km · staff fuel")), lambda: o[o.find("id=rm1059"):][:600])
m = html(mgr.get("/rm/vehicles"))
r2, r3 = mgr.get("/rm/vehicles/wagonr"), mgr.post("/rm/vehicles/add", data={"vkey": "wagonr"})
ck("P2 Shavez: the scooty and the bike only -- no car, no papers, no battery, no Add; a car's page 404; Add refused", lambda: "Scooty" in m
   and "Bike" in m and "Wagon R" not in m and "Carnival" not in m and "Insurance ·" not in m and "Add for a car" not in m and "Battery:" not in m
   and r2.status_code == 404 and r3.status_code == 403, lambda: (r2.status_code, r3.status_code))
r4 = rec.get("/rm/vehicles", headers=RH)
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('rm.on','off')")
db.commit()
r5 = mgr.get("/rm/vehicles")
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('rm.on','on')")
db.commit()
ck("P3 reception never; Shavez only while R&M is switched on", lambda: r4.status_code in (302, 403) and r5.status_code == 403,
   lambda: (r4.status_code, r5.status_code))
fuel = {"vkey": "wagonr", "what": "fuel", "day": "2031-03-01", "rupees": "2,000", "odometer": "10000"}
r = own.post("/rm/vehicles/add", data=dict(fuel))
own.post("/rm/vehicles/add", data=dict(fuel, day="2031-03-08", rupees="1500", odometer="10400",
                                     slip=(io.BytesIO(b"%PDF-1.4 made-up"), "s.pdf")), content_type="multipart/form-data")
n0 = db.execute("SELECT COUNT(*) FROM rm_vfuel").fetchone()[0] if s1 else -1
w = html(own.get("/rm/vehicles/wagonr?ym=2031-03"))
ck("F1 two refuels of the Wagon R: 400 km between the odometers, Rs 3,500, Rs 8.75 a km; the slip kept", lambda: r.status_code == 302 and n0 == 2
   and "400 km" in w and "Rs 3,500" in w and "Rs 8.75" in w and "odometer 10400" in w and ">slip</a>" in w, lambda: (r.status_code, n0, w[w.find("Running"):][:500]))
bad = [own.post("/rm/vehicles/add", data=dict(fuel, day="2031-03-09", odometer="9000")), own.post("/rm/vehicles/add", data=dict(fuel, day="2026-11-30")),
       own.post("/rm/vehicles/add", data=dict(fuel, day="2031-03-11")), own.post("/rm/vehicles/add", data=dict(fuel, vkey="scooty")),
       own.post("/rm/vehicles/add", data=dict(fuel, rupees="abc"))]
f2 = html(own.get("/rm/vehicles"))
ck("F2 refused, nothing saved: a lower odometer, a day before 01-12-2026, a day ahead, a two-wheeler, a wrong amount", lambda:
   db.execute("SELECT COUNT(*) FROM rm_vfuel").fetchone()[0] == 2 and all(b.status_code == 302 for b in bad))
r = own.post("/rm/vehicles/add", data={"vkey": "wagonr", "what": "service", "day": "2031-03-05", "rupees": "4,200", "odometer": ""})
j1 = db.execute("SELECT * FROM rm_job ORDER BY id DESC LIMIT 1").fetchone()
ck("J1 a Wagon R service: an R&M job (the car its machine, Dr MK, every 6 months), its job card opened, one item on Renewals", lambda:
   r.status_code == 302 and "/rm/job/%d" % j1["id"] in r.headers.get("Location", "") and j1["title"] == "Wagon R service" and j1["repeat_months"] == 6
   and j1["asset_id"] == V["wagonr"]["asset_id"] and j1["for_whom"] == "mk" and j1["trade"] == "machine" and j1["place"] == "Vehicle"
   and db.execute("SELECT COUNT(*) FROM rm_renewal WHERE job_id=? AND voided_at=''", (j1["id"],)).fetchone()[0] == 1, lambda: tuple(j1) if j1 else None)
r = own.post("/rm/vehicles/add", data={"vkey": "wagonr", "what": "service", "day": "2031-03-09", "rupees": "500"})
j2 = db.execute("SELECT * FROM rm_job ORDER BY id DESC LIMIT 1").fetchone()
own.post("/rm/vehicles/add", data={"vkey": "wagonr", "what": "repair", "day": "2031-03-09", "rupees": "800"})
w = html(own.get("/rm/vehicles/wagonr?ym=2031-03"))
ck("J2 a second service is 'done again' of the first (next due moves to 09-09-2031); a repair has no repeat; the month's spend Rs 5,500", lambda:
   j2["again_of"] == j1["id"] and "Next service: <b>09-09-2031</b>" in w and "Wagon R repair" in w
   and re.search(r"<td><a href=\"[^\"]*wagonr\">Wagon R</a></td><td>400 km</td><td>Rs 3,500</td><td>Rs 8.75</td><td>Rs 5,500</td>",
                 html(own.get("/rm/vehicles?ym=2031-03"))), lambda: (tuple(j2) if j2 else None, w[w.find("Next service"):][:120]))
bid = V["bike"]["id"] if V else 0
sid = V["scooty"]["id"] if V else 0
if V:                                                                # the readings V2 / V3 will write -- made up here (the control has no table)
    for d, mt in (("2031-02-27", 5000), ("2031-03-02", 5040), ("2031-03-09", 5100)):
        db.execute("INSERT INTO rm_vreading(vehicle_id, day, meter, source, by_whom, by_role, at) VALUES(?,?,?,'meter','Walk staff','manager','x')", (bid, d, mt))
    for d, k in (("2031-03-05", 12), ("2031-03-07", 20)):
        db.execute("INSERT INTO rm_vreading(vehicle_id, day, km, source, by_whom, at) VALUES(?,?,?,'tracker','tracker','x')", (sid, d, k))
    db.commit()
b = html(own.get("/rm/vehicles/bike?ym=2031-03"))
s = html(mgr.get("/rm/vehicles/scooty?ym=2031-03"))
ck("K1 the bike's morning meter: 100 km in March (5100 less February's 5000); the scooty's tracker: 32 km, a day with no mail named quietly", lambda:
   "<b>100 km</b>Km this month" in b and "<b>32 km</b>Km this month" in s and "no tracker mail that day" in s and "Last tracker mail" in s,
   lambda: (b[b.find("Km this month") - 60:][:80], s[s.find("Km this month") - 60:][:80]))
ck("K2 Shavez's scooty page: no papers, no battery", lambda: "Papers" not in s and "Battery" not in s and "Running &amp; fuel" in s)
fid = db.execute("SELECT id FROM rm_vfuel ORDER BY id LIMIT 1").fetchone()[0] if V else 0
rv = mgr.post("/rm/vehicles/fuel/%d/void" % fid)
own.post("/rm/vehicles/fuel/%d/void" % fid)
w = html(own.get("/rm/vehicles/wagonr?ym=2031-03"))
ck("V1 a fuel entry voided by the owner (kept on record, out of the totals); Shavez cannot void", lambda: rv.status_code == 403
   and db.execute("SELECT voided_at FROM rm_vfuel WHERE id=?", (fid,)).fetchone()[0] != "" and "Rs 1,500" in w and "Rs 3,500" not in w)
mp = html(own.get("/rm"))
ck("R2 the R&M page carries the Vehicles button; the job list now holds the Wagon R's jobs", lambda: "/rm/vehicles\">Vehicles</a>" in mp
   and "Wagon R service" in mp)
vw = html(own.get("/rm/view"))
ck("R3 his view still opens; the vehicles' jobs counted under Machines & equipment and the place Vehicle", lambda: "Your view" in vw
   and "Machines &amp; equipment" in vw and "<td>Vehicle</td>" in vw)

red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
