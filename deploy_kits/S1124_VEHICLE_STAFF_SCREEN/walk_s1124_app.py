#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1124_app.py -- S1124_VEHICLE_STAFF_SCREEN on the REAL scan app: the live app folder copied into a scratch folder with the given rm.py
(TO -- or the live one for the control), on a fresh database the app makes itself. Made-up rows only (dated 2031, made-up registration
endings). Nothing leaves the process; the scratch is removed.

    python3 -B walk_s1124_app.py --live <the app folder> --shared <the shared folder> --files <folder holding rm.py> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("A0", "R1")   # the app loads; the Vehicles page itself answers (S1120) -- the same on the live file too

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1124app_")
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
            if "NOT mounted" in l or "S1124" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1124_WALK_DEBUG"):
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
ck("A1 rm.py is S1124", lambda: getattr(RM, "K6", "") == "S1124")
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
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('walk_own_s1124','Walk owner','owner','x',1)")
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('walk_mgr_s1124','Walk manager','manager','x',1)")
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('rm.on','on')")
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(uname):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


own, mgr = client("walk_own_s1124"), client("walk_mgr_s1124")
rec = ar.app.test_client()
RH = {"X-Walk-Reception": "1"}


def html(r):
    return r.get_data(as_text=True)


seed = RM.seed_vehicles(dbp) if hasattr(RM, "seed_vehicles") else ""
V = {r["vkey"]: r for r in db.execute("SELECT * FROM rm_vehicle")} if seed.startswith("vehicles: 5 made") else {}
ck("R1 the Vehicles page answers the owner (S1120)", lambda: len(V) == 5 and own.get("/rm/vehicles").status_code == 200, lambda: seed)
L = "/rm/vehicles/log"
r1, r2 = mgr.get(L), own.get(L)
o = html(r2)
ck("O1 installed OFF: Shavez is refused; the owner opens the screen in English with the OFF line", lambda: r1.status_code == 403 and r2.status_code == 200
   and "Bike reading and petrol" in o and "Staff screen OFF" in o and "Bike — morning meter" in o and "Save, then scan the slip" in o
   and "Kitne rupaye" not in o, lambda: (r1.status_code, r2.status_code))
vp = html(own.get("/rm/vehicles"))
mp = html(mgr.get("/rm/vehicles"))
ck("O2 the owner's Vehicles page: the staff screen line, OFF, a Switch on button and the screen's address; Shavez's page has no switch",
   lambda: "Staff phone screen" in vp and "OFF — Shavez cannot open it yet" in vp and ">Switch on</button>" in vp
   and "https://followup.dr-manoj.in/scanapp/rm/vehicles/log" in vp and "Staff phone screen" not in mp and "Switch on" not in mp)
rs = mgr.post("/rm/vehicles/staffswitch", data={"on": "1"})
rr = own.post("/rm/vehicles/staffswitch", data={"on": "1"})
st = (db.execute("SELECT value FROM settings WHERE key='rm.vehicles_staff_on'").fetchone() or [""])[0]
m = html(mgr.get(L))
with ar.app.test_request_context():
    menu = [x[0] for x in RM.menu_items("manager")]
ck("O3 only the owner switches it ON; then Shavez's screen opens in Roman Hinglish, the scooty and bike only, and his bar shows it",
   lambda: rs.status_code == 403 and rr.status_code == 302 and st == "on" and "Bike — subah ka meter" in m and "Kitne rupaye" in m
   and "Save karke slip scan karein" in m and "Abhi OFF" not in m and ">Scooty</option>" in m and ">Bike</option>" in m and "Wagon R" not in m
   and "s1124_log" in menu, lambda: (rs.status_code, rr.status_code, st, menu))
n_r = lambda: db.execute("SELECT COUNT(*) FROM rm_vreading WHERE source='meter' AND voided_at=''").fetchone()[0]
n_f = lambda: db.execute("SELECT COUNT(*) FROM rm_vfuel WHERE voided_at=''").fetchone()[0]
bid = V["bike"]["id"] if V else 0
if V:
    db.execute("INSERT INTO rm_vreading(vehicle_id, day, meter, source, by_whom, by_role, at) VALUES(?, '2031-03-09', 5000, 'meter', 'Walk staff', 'manager', 'x')", (bid,))
    db.commit()
r = mgr.post(L, data={"meter": "5,040", "go": "save"})
a = db.execute("SELECT * FROM rm_vreading WHERE source='meter' AND voided_at='' ORDER BY id DESC LIMIT 1").fetchone()
ck("M1 Shavez writes the bike's morning meter 5,040: saved for today, by him", lambda: "Bike reading 5040 save ho gayi." in html(r) and a["day"] == "2031-03-10"
   and a["meter"] == 5040 and a["by_role"] == "manager" and n_r() == 2, lambda: html(r)[html(r).find("note"):][:200])
r = mgr.post(L, data={"meter": "5045", "go": "save"})
ck("M2 a second reading the same day replaces it (the old one kept, voided)", lambda: "badal di" in html(r) and n_r() == 2
   and db.execute("SELECT COUNT(*) FROM rm_vreading WHERE source='meter' AND voided_at<>''").fetchone()[0] == 1)
b1 = mgr.post(L, data={"meter": "4990"})
b2 = mgr.post(L, data={"meter": "7200"})
b3 = mgr.post(L, data={"meter": "abc"})
b4 = mgr.post(L, data={})
ck("M3 refused, nothing saved: lower than yesterday's 5000, 2,000 km past it, not a number, nothing typed", lambda: n_r() == 2
   and "pichhli 5000 (09-03-2031) se kam hai" in html(b1) and "2,000 km se zyada" in html(b2) and "number mein" in html(b3) and "Kuch likha nahi" in html(b4))
r = mgr.post(L, data={"vkey": "scooty", "rupees": "200", "go": "save"})
f1 = db.execute("SELECT * FROM rm_vfuel ORDER BY id DESC LIMIT 1").fetchone()
ck("P1 scooty petrol Rs 200: saved for today, by Shavez, no slip", lambda: "Scooty petrol Rs 200 save ho gaya." in html(r) and f1 is not None
   and f1["vehicle_id"] == V["scooty"]["id"] and f1["day"] == "2031-03-10" and f1["by_role"] == "manager" and f1["slip_file"] == "")
c1 = mgr.post(L, data={"rupees": "200"})
c2 = mgr.post(L, data={"vkey": "bike", "rupees": "abc"})
c3 = mgr.post(L, data={"vkey": "wagonr", "rupees": "500"})
ck("P2 refused, nothing saved: no vehicle, a wrong amount, a car from the staff screen", lambda: n_f() == 1 and "kis gaadi" in html(c1)
   and "rupaye likhein" in html(c2) and "kis gaadi" in html(c3))
r = mgr.post(L, data={"vkey": "bike", "rupees": "150", "meter": "5060", "go": "scan"})
f2 = db.execute("SELECT * FROM rm_vfuel ORDER BY id DESC LIMIT 1").fetchone()
SID = f2["id"] if f2 is not None else 0
ck("S1 'Save karke slip scan karein': the meter and the petrol saved, then the scanner opens for the slip", lambda: r.status_code == 302
   and r.headers.get("Location", "").endswith("/rm/vehicles/fuel/%d/scan" % SID) and f2["rupees"] == 150 and n_r() == 2
   and db.execute("SELECT meter FROM rm_vreading WHERE source='meter' AND voided_at='' AND day='2031-03-10'").fetchone()[0] == 5060)
s = html(mgr.get("/rm/vehicles/fuel/%d/scan" % SID))
ck("S2 the scan page is the scan app's own scanner, uploading to this petrol entry and back to the screen", lambda: "id=scanroot" in s
   and '<script src="/scan/widget.js?v=' in s and ('"/rm/vehicles/fuel/%d/slipadd"' % SID) in s and ('"/rm/vehicles/log?saved=%d"' % SID) in s
   and "Petrol slip scan karein" in s, lambda: s[:300])
r = mgr.post("/rm/vehicles/fuel/%d/slipadd" % SID, data={"file": (io.BytesIO(b"%PDF-1.4 made-up slip"), "p.pdf")}, content_type="multipart/form-data")
k = db.execute("SELECT slip_file FROM rm_vfuel WHERE id=?", (SID,)).fetchone()[0] if SID else ""
mgr.post("/rm/vehicles/fuel/%d/slipadd" % SID, data={"file": (io.BytesIO(b"%PDF-1.4 other"), "q.pdf")}, content_type="multipart/form-data")
OID = 0
if V:
    OID = db.execute("INSERT INTO rm_vfuel(vehicle_id, day, rupees, slip_file, by_whom, by_role, at) VALUES(?, '2031-03-10', 300, '', 'Walk owner', 'owner', 'x')",
                     (V["scooty"]["id"],)).lastrowid
    db.commit()
mgr.post("/rm/vehicles/fuel/%d/slipadd" % OID, data={"file": (io.BytesIO(b"%PDF-1.4 x"), "x.pdf")}, content_type="multipart/form-data")
g = html(mgr.get(L + "?saved=%d" % SID))
ck("S3 the upload is the entry's slip (kept, never replaced); Shavez cannot put one on another person's entry; back on the screen it says so",
   lambda: r.status_code == 302 and k.endswith(".pdf") and os.path.isfile(os.path.join(os.environ["ASSETS_UPLOADS"], k))
   and db.execute("SELECT slip_file FROM rm_vfuel WHERE id=?", (SID,)).fetchone()[0] == k
   and db.execute("SELECT slip_file FROM rm_vfuel WHERE id=?", (OID,)).fetchone()[0] == "" and "Slip lag gayi." in g)
b = html(own.get("/rm/vehicles/bike?ym=2031-03"))
sc = html(own.get("/rm/vehicles/scooty?ym=2031-03"))
ck("V1 his pages read them: the bike 60 km in March (5060 less 5000), Rs 150, its slip; the scooty Rs 500 of petrol", lambda: "<b>60 km</b>Km this month" in b
   and "<b>Rs 150</b>Fuel" in b and ">slip</a>" in b and "<b>Rs 500</b>Fuel" in sc, lambda: (b[b.find("Km this month") - 40:][:60], sc[sc.find("Fuel ·") - 40:][:60]))
ro = own.post(L, data={"meter": "5070", "vkey": "bike", "rupees": "100"})
ck("E1 the owner may use the screen too (English words)", lambda: "Bike reading 5070 saved." in html(ro) and "Bike petrol Rs 100 saved." in html(ro))
r4 = rec.get(L, headers=RH)
own.post("/rm/vehicles/staffswitch", data={"on": "0"})
r5 = mgr.get(L)
with ar.app.test_request_context():
    menu2 = [x[0] for x in RM.menu_items("manager")]
ck("X1 reception never; switched OFF again, Shavez is refused and the bar item goes", lambda: r4.status_code in (302, 403) and r5.status_code == 403
   and "s1124_log" not in menu2, lambda: (r4.status_code, r5.status_code))
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
