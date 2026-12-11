#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1220_app.py -- S1220_RM_QUICK_LOG on the REAL scan app: the live app folder copied into a scratch folder with the given
rm.py (TO -- or the live one for the control), on a fresh database the app makes itself. Made-up rows only (dated 2031). Nothing leaves
the process; the scratch is removed.

    python3 -B walk_s1220_app.py --live <the app folder> --shared <the shared folder> --files <folder holding rm.py> [--expect-red]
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
    work = tempfile.mkdtemp(prefix="s1220app_")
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
            if "NOT mounted" in l or "NOT opened" in l or "S1220" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1220_WALK_DEBUG"):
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


ck("A1 rm.py is S1220; '+ Log a service' and the job card's line placed; rm_job has the five new columns",
   lambda: getattr(RM, "K12", "") == "S1220" and RM.S1220_M_PLACED and RM.S1220_J_PLACED
   and {"works", "parts_rs", "service_rs", "slip_file", "quick"} <= {r[1] for r in sqlite3.connect(os.environ["ASSETS_DB"]).execute("PRAGMA table_info(rm_job)")})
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
for u, n, r in (("walk_own_s1220", "Walk owner", "owner"), ("walk_mgr_s1220", "Walk manager", "manager")):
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


own, mgr = client("walk_own_s1220"), client("walk_mgr_s1220")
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


r = mgr.get("/rm/log")
ck("Q1 Shavez with the switch OFF: the screen refuses with the plain line; his bar has no 'Log a service'",
   lambda: r.status_code == 403 and "opens for you when Dr Manoj switches it on" in html(r)
   and "Log a service" not in html(mgr.get("/rm")), lambda: (r.status_code, html(r)[:200]))
r = own.get("/rm/log")
d0 = D(html(r))
ck("Q2 the owner's screen: seven groups; the printer under Printer / computer paid by Clinic, the lab UPS under Genset / UPS / inverter "
   "paid by NK Pathology, the medical PC paid by Sanjeevni, the AC under AC / appliance, the vehicles under Vehicle; four building places with Home",
   lambda: r.status_code == 200 and [g[0] for g in d0["groups"]] == ["printers", "vehicles", "power", "lab", "clinic", "ac", "building"]
   and item_of(d0, "a%d" % PRN)["g"] == "printers" and item_of(d0, "a%d" % PRN)["where"] == "Clinic"
   and item_of(d0, "a%d" % UPS)["g"] == "power" and item_of(d0, "a%d" % UPS)["fw"] == "nk"
   and item_of(d0, "a%d" % MPC)["fw"] == "sanj" and item_of(d0, "a%d" % ACU)["g"] == "ac"
   and len([i for i in d0["items"] if i["g"] == "vehicles"]) == 5
   and [i["name"] for i in d0["items"] if i["k"].startswith("p")] == ["Clinic building", "NK Pathology building", "Sanjeevni shop", "Home"]
   and "Shavez: <b>OFF" in html(r), lambda: (r.status_code, [(i["k"], i["g"], i["fw"]) for i in d0.get("items", [])]))
n0 = JOBS()
r = own.post("/rm/log", data={"item": "a%d" % PRN, "work": ["Drum", "Refill"], "who": "new", "new_name": "Walkman Rakesh 2031",
                              "new_mobile": MOB, "parts": "450", "service": "150", "mode": "cash", "fw": "clinic", "day": "", "go": "save"})
J1 = last_job()
P1 = db.execute("SELECT * FROM rm_person WHERE name='Walkman Rakesh 2031'").fetchone() or _NoRow()
ck("Q3 one save = one R&M job with no paper: 'Refill + Drum' (the screen's order), parts 450 + service 150 = final 600, paid cash on "
   "10-03-2031, Clinic, the printer, trade Machines, place Clinic; the new person with the mobile saved (database only)",
   lambda: r.status_code == 302 and "/rm/log?saved=%d" % J1["id"] in r.headers["Location"] and JOBS() == n0 + 1
   and J1["title"] == "Refill + Drum" and J1["works"] == "Refill, Drum" and J1["parts_rs"] == 450 and J1["service_rs"] == 150
   and J1["final_amount"] == 600 and J1["paid_mode"] == "cash" and J1["paid_on"] == "2031-03-10" and J1["work_date"] == "2031-03-10"
   and J1["for_whom"] == "clinic" and J1["asset_id"] == PRN and J1["trade"] == "machine" and J1["place"] == "Clinic" and J1["quick"] == 1
   and P1["id"] and J1["person_id"] == P1["id"]
   and [c["phone"] for c in db.execute("SELECT phone FROM rm_contact WHERE person_id=?", (P1["id"],))] == [MOB],
   lambda: (r.status_code, r.headers.get("Location"), dict(J1) if J1 else None))
S = html(own.get("/rm/log?saved=%d" % J1["id"]))
ck("Q4 the green line: 'Saved — RM-… · Refill + Drum · Walk HP LaserJet 2031 · Rs 600 · paid by Clinic, cash · scan the slip'; the printer is "
   "first under Recent; the person's mobile shown masked, never whole",
   lambda: ("Saved — %s</b> · Refill + Drum · Walk HP LaserJet 2031 · Rs 600 · paid by Clinic, cash" % RM.job_no(J1["id"])) in S
   and "scan the slip" in S and D(S)["recent"][0] == "a%d" % PRN and MOB not in S
   and any(p["name"] == "Walkman Rakesh 2031" and p["mob"] == MOB[:2] + "•••• " + MOB[-4:] for p in D(S)["people"]), lambda: S[S.find("note ok"):][:400])
C = html(own.get("/rm/job/%d" % J1["id"]))
M = html(own.get("/rm"))
ck("Q5 the job card: 'From the quick log · ticked: Refill, Drum · parts Rs 450 · service Rs 150 · no slip — scan it'; the R&M page has "
   "'+ Log a service' before '+ New job' and counts the job (paid, Rs 600)",
   lambda: "From the quick log · ticked: Refill, Drum · parts Rs 450 · service Rs 150 · no slip — <a" in C
   and 0 < M.find("+ Log a service") < M.find("+ New job") and "Refill + Drum" in M
   and [v for v in RM.jobs(db, True) if v["j"]["id"] == J1["id"]][0]["spend"] == 600 and [v for v in RM.jobs(db, True) if v["j"]["id"] == J1["id"]][0]["paid"],
   lambda: (C[C.find("From the quick"):][:300], M.find("+ Log a service"), M.find("+ New job")))
PNG = b"\x89PNG\r\n\x1a\n" + b"walk-slip-2031" * 20
r = own.post("/rm/log", data={"item": "a%d" % UPS, "work": ["Battery", "Other"], "other": "Terminal cleaned", "who": str(P1["id"]),
                              "parts": "1,800", "service": "", "mode": "upi", "fw": "nk", "day": "2031-03-08", "go": "save",
                              "slip": (io.BytesIO(PNG), "slip.png")}, content_type="multipart/form-data")
J2 = last_job()
ck("Q6 a known person, UPI, NK Pathology, 08-03-2031, 'Other' in his words, with an uploaded slip: 'Battery + Terminal cleaned', final 1,800 "
   "(service empty), paid bank / UPI, the slip kept under rm_quick and opened by its link; no second contact for the same mobile",
   lambda: r.status_code == 302 and J2["id"] == J1["id"] + 1 and J2["title"] == "Battery + Terminal cleaned" and J2["works"] == "Battery, Other"
   and J2["final_amount"] == 1800 and J2["service_rs"] is None and J2["paid_mode"] == "bank" and J2["for_whom"] == "nk"
   and J2["work_date"] == "2031-03-08" and J2["slip_file"].startswith("rm_quick/") and J2["slip_file"].endswith(".png")
   and own.get("/rm/log/%d/slip/view" % J2["id"]).get_data() == PNG
   and db.execute("SELECT COUNT(*) FROM rm_contact WHERE person_id=?", (P1["id"],)).fetchone()[0] == 1,
   lambda: (r.status_code, dict(J2)))
r = own.post("/rm/log", data={"item": "a%d" % MPC, "work": ["Service"], "who": str(P1["id"]), "parts": "0", "service": "300",
                              "mode": "cash", "fw": "sanj", "go": "save"})
J3 = last_job()
C3 = html(own.get("/rm/job/%d" % J3["id"]))
ck("Q7 Sanjeevni pays: the job is 'sanj', shown 'Sanjeevni'; its card offers and keeps Sanjeevni; the desk's own list is unchanged (3 places)",
   lambda: J3["for_whom"] == "sanj" and [v for v in RM.jobs(db, True) if v["j"]["id"] == J3["id"]][0]["fw"] == "Sanjeevni"
   and '<option value="sanj" selected>Sanjeevni</option>' in C3 and len(RM.FOR_WHOM) == 3, lambda: (dict(J3), C3.count("sanj")))
fake = {"id": 0, "status": "draft", "doc_kind": "bill", "stamp_no": "W-1", "created_at": ""}
ck("Q8 a Sanjeevni job never takes a paper through the scan app's lanes: _place_paper and the desk's For whom both refuse",
   lambda: _refuses(lambda: RM._place_paper(db, fake, "sanj"), "Sanjeevni papers go on the pharmacy side")
   and _refuses(lambda: RM.desk_for_whom(db, {"id": -5, "created_at": ""}, {"join": str(J3["id"])}, True), "paid by Sanjeevni"))
n1 = JOBS()
c1 = db.execute("SELECT COUNT(*) FROM rm_contact").fetchone()[0]
p1 = db.execute("SELECT COUNT(*) FROM rm_person").fetchone()[0]
BASE = {"item": "a%d" % PRN, "work": ["Refill"], "who": str(P1["id"]), "parts": "450", "service": "150", "mode": "cash", "fw": "clinic", "go": "save"}
BAD = (("nothing ticked", {"work": []}, "Tick what was done."),
       ("new person, no mobile", {"who": "new", "new_name": "Walk Nomobile 2031", "new_mobile": ""}, "mobile number."),
       ("no amount", {"parts": "", "service": ""}, "Type the parts or the service amount"),
       ("a date ahead", {"day": "2031-03-11"}, "The date can be today or up to a year back."),
       ("Other with no words", {"work": ["Other"], "other": ""}, "Other — type in a few words"),
       ("no machine", {"item": "a999999"}, "Pick the machine."),
       ("a payer not on the list", {"fw": "xyz"}, "Paid by: Clinic, NK Pathology, Sanjeevni or Dr MK."),
       ("a wrong file", {"slip": (io.BytesIO(b"MZ-walk"), "virus.exe")}, "The slip must be a photo"))
outs = []
for nm, ch, want in BAD:
    dd = dict(BASE, **ch)
    rr = own.post("/rm/log", data=dd, content_type="multipart/form-data")
    hh = html(rr)
    outs.append((nm, rr.status_code == 200 and want in hh and D(hh).get("pre", {}).get("item") == dd["item"]))
ck("Q9 eight refusals, each in plain words with the form kept (the machine and what was typed), and NOTHING written: no job, person, contact, file",
   lambda: all(o for _n, o in outs) and JOBS() == n1 and db.execute("SELECT COUNT(*) FROM rm_contact").fetchone()[0] == c1
   and db.execute("SELECT COUNT(*) FROM rm_person").fetchone()[0] == p1
   and len(os.listdir(os.path.join(os.environ["ASSETS_UPLOADS"], "rm_quick"))) == 1, lambda: [n for n, o in outs if not o])
r = own.post("/rm/log/switch", data={"on": "1"})
rm_ = html(mgr.get("/rm/log"))
dm = D(rm_)
r2 = mgr.post("/rm/log", data={"item": "a%d" % ACU, "work": ["Gas", "Service"], "who": "new", "new_name": "Walk Sharma Cooling 2031",
                               "new_mobile": MOB2, "parts": "1800", "service": "500", "mode": "cash", "fw": "clinic", "go": "save"})
J4 = last_job()
ck("Q10 the owner switches Shavez ON (one tap): his screen opens with no 'Home' and no switch; his save is made by him; his bar shows 'Log a service'",
   lambda: r.status_code == 302 and RM.quick_on(db) and "Home" not in [i["name"] for i in dm.get("items", [])] and "Switch on" not in rm_
   and "Switch off" not in rm_ and r2.status_code == 302 and J4["title"] == "Gas + Service" and J4["made_by"] == "Walk manager"
   and J4["final_amount"] == 2300 and "Log a service" in html(mgr.get("/rm")),
   lambda: (r.status_code, r2.status_code, dict(J4) if J4 else None))
r = mgr.post("/rm/log", data={"item": "a%d" % ACU, "work": ["Cleaning"], "who": str(J4["person_id"]), "parts": "", "service": "200",
                              "mode": "upi", "fw": "clinic", "go": "scan"})
J5 = last_job()
sc = mgr.get("/rm/log/%d/scan" % J5["id"])
up = mgr.post("/rm/log/%d/slip" % J5["id"], data={"file": (io.BytesIO(PNG), "scan.png")}, content_type="multipart/form-data")
J5b = db.execute("SELECT * FROM rm_job WHERE id=?", (J5["id"],)).fetchone() or _NoRow()
sc2 = mgr.get("/rm/log/%d/scan" % J5["id"])
ck("Q11 'Scan slip': Save opens the app's own scanner for this job; its upload is kept as the job's slip; the scanner then steps back to the screen",
   lambda: r.status_code == 302 and ("/rm/log/%d/scan" % J5["id"]) in r.headers["Location"] and sc.status_code == 200
   and ("/rm/log/%d/slip" % J5["id"]) in html(sc) and "SCANNER_CONFIG" in html(sc) and up.status_code == 302
   and J5b["slip_file"].startswith("rm_quick/") and sc2.status_code == 302 and "saved=%d" % J5["id"] in sc2.headers["Location"],
   lambda: (r.status_code, r.headers.get("Location"), sc.status_code, up.status_code, dict(J5b)))
o_scan = mgr.get("/rm/log/%d/scan" % J1["id"])
rcp = ar.app.test_client().get("/rm/log", headers={"X-Walk-Staff": "walk_reception"})
ck("Q12 Shavez cannot open the slip scanner of the owner's job; reception never reaches the screen",
   lambda: o_scan.status_code == 404 and rcp.status_code in (302, 403), lambda: (o_scan.status_code, rcp.status_code))
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
