#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1227_app.py -- S1227_RM_JOB_SIMPLE on the REAL scan app: the live app folder copied into a scratch folder with the given
rm.py (TO -- or the live one for the control), on a fresh database the app makes itself. Made-up rows only (dated 2031). Nothing leaves
the process; the scratch is removed.

    python3 -B walk_s1227_app.py --live <the app folder> --shared <the shared folder> --files <folder holding rm.py> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
# green on the live file too: the real app loads
GREEN_BOTH = ("A0", "J2")

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1227app_")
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
            if "NOT mounted" in l or "NOT opened" in l or "S1227" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1227_WALK_DEBUG"):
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


ck("A1 rm.py is S1227 on S1226", lambda: getattr(RM, "K18", "") == "S1227" and getattr(RM, "K17", "") == "S1226")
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
for u, n, r in (("walk_own_s1227", "Walk owner", "owner"), ("walk_mgr_s1227", "Walk manager", "manager")):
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


own, mgr = client("walk_own_s1227"), client("walk_mgr_s1227")
seed = RM.seed_vehicles(dbp) if hasattr(RM, "seed_vehicles") else ""
loc = db.execute("SELECT id FROM locations WHERE visibility='general' ORDER BY id LIMIT 1").fetchone()[0]
ent = {r["name"]: r["id"] for r in db.execute("SELECT id, name FROM entities")}
if "Sanjeevni Medicos" not in ent:
    ent["Sanjeevni Medicos"] = db.execute("INSERT INTO entities(name, visibility, sort) VALUES('Sanjeevni Medicos','general',9)").lastrowid


def asset(name, cat, entname):
    return db.execute("INSERT INTO assets(name, location_id, category, entity_id, created_at) VALUES(?,?,?,?, '2031-01-01 10:00:00')",
                      (name, loc, cat, ent[entname])).lastrowid


db.commit()
import io as _io                                                     # noqa: E402
MOB = "9" + "7" * 5 + "0" * 3 + "1"                                   # made-up, built at run time (F-185: no number in the repository)
JOBS = lambda: db.execute("SELECT COUNT(*) FROM rm_job").fetchone()[0]   # noqa: E731
BILLS = lambda: db.execute("SELECT COUNT(*) FROM bills").fetchone()[0]   # noqa: E731
GEN = asset("Walk Genset 2031", "Electrical (Battery/Inverter/Stabilizer)", "Dr Manoj Clinic")
ANA = asset("Walk Analyser 2031", "Lab Equipment", "NK Pathology")
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('rm.quick_on','on')")
PID = RM.add_person(db, "Walk Agarwal Associates 2031", ["machine"])
db.execute("INSERT INTO rm_contact(person_id, name, role, phone, sort, added_by, added_at) VALUES(?,?,?,?,0,'walk','x')", (PID, "", "", MOB))
B1 = db.execute("INSERT INTO bills(created_at, lane, subgroup, status, vendor, total_amount, bill_date, doc_kind, stamp_no) "
                "VALUES('2031-03-05 10:00:00','clinic','rm','draft','Walk Agarwal Associates 2031',5200,'2031-03-04','estimate','B-9001')").lastrowid
db.commit()
DATA = lambda h: json.loads(re.search(r"var D = (\{.*?\}), P = D.pre;", h, re.S).group(1)) if re.search(r"var D = (\{.*?\}), P = D.pre;", h, re.S) else {"pre": {}, "items": []}   # noqa: E731
r0 = own.get("/rm/job/new")
H0 = html(r0)
D0 = DATA(H0)
ck("J1 the owner opens 'Job with a bill or estimate': the six steps, the waiting paper listed, the machines to type in",
   lambda: r0.status_code == 200 and "id=rm1227" in H0 and all(x in H0 for x in ("1 · Which machine or place?", "2 · The paper", "3 · What was done?",
   "4 · Done by", "5 · Amount", "6 · Paid?")) and "B-9001" in H0 and "Already scanned (1 waiting)" in H0
   and any(i["k"] == "a%d" % GEN for i in D0.get("items", [])), lambda: (r0.status_code, H0[:300]))
r1 = own.get("/rm/job/new?old=1")
ck("J2 the full form as it was stays at ?old=1", lambda: r1.status_code == 200 and 'name=trade' in html(r1) and "id=rm1227" not in html(r1))
n0, b0 = JOBS(), BILLS()
r = own.post("/rm/job/new", data={"item": "a%d" % GEN, "work": ["Service", "Oil"], "who": "new", "new_name": "Walk New Mech 2031",
                                  "new_mobile": MOB[:-1] + "5", "final": "3,200", "pay": "", "kind": "bill"})
j = last_job()
ck("J3 no paper: the job made from the ticks (title 'Service + Oil', trade machine, the genset, Clinic, Rs 3,200, unpaid, today), "
   "the new person saved, the job card next", lambda: r.status_code == 302 and "/rm/job/" in r.headers["Location"] and JOBS() == n0 + 1 and BILLS() == b0
   and j["title"] == "Service + Oil" and j["trade"] == "machine" and j["asset_id"] == GEN and j["for_whom"] == "clinic" and j["final_amount"] == 3200
   and j["paid_mode"] == "" and j["work_date"] == "2031-03-10" and RM.person_by_name(db, "Walk New Mech 2031"), lambda: (r.status_code, dict(j)))
r = own.post("/rm/job/new", data={"item": "a%d" % GEN, "work": ["Filter"], "src": "old", "paper": str(B1), "kind": "estimate", "who": str(PID),
                                  "final": "5200", "pay": "", "repeat": "6"})
j = last_job()
lk = db.execute("SELECT * FROM rm_job_paper WHERE job_id=? AND voided_at=''", (j["id"],)).fetchall()
ck("J4 the waiting paper chosen as the Estimate: joined to the job (role estimate), date of work = the paper's date, repeat 6 months, the "
   "paper no longer waiting", lambda: r.status_code == 302 and len(lk) == 1 and lk[0]["bill_id"] == B1 and lk[0]["role"] == "estimate"
   and j["work_date"] == "2031-03-04" and j["repeat_months"] == 6 and j["person_id"] == PID and not RM.loose_papers(db, True), lambda: (r.status_code, re.findall(r"class=bad>([^<]*)", html(r)), [dict(x) for x in lk]))
b0 = BILLS()
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
r = own.post("/rm/job/new", data={"item": "a%d" % ANA, "work": ["Repair"], "src": "new", "paper_file": (_io.BytesIO(PNG), "walk_bill.png"), "kind": "bill",
                                  "who": str(PID), "final": "1180", "pay": "upi"}, content_type="multipart/form-data")
j = last_job()
lk = db.execute("SELECT * FROM rm_job_paper WHERE job_id=? AND voided_at=''", (j["id"],)).fetchall()
nb = db.execute("SELECT * FROM bills WHERE id=?", (lk[0]["bill_id"],)).fetchone() if lk else None
ck("J5 'Scan / upload it now' for the lab's analyser: a new stamped paper, on NK's R&M place (lab lane), joined as the Bill; paid UPI (Bank / "
   "UPI) on the day; payer NK", lambda: r.status_code == 302 and BILLS() == b0 + 1 and nb is not None and nb["stamp_no"] and RM.on_rm_place(nb, "nk")
   and lk[0]["role"] == "bill" and j["for_whom"] == "nk" and j["paid_mode"] == "bank" and j["paid_on"] == j["work_date"],
   lambda: (r.status_code, BILLS() - b0, dict(nb) if nb else None, dict(j)))
n0, b0 = JOBS(), BILLS()
bad = []
for nm, data, words in (("no machine", {"work": ["Service"]}, "1 · Pick the machine"),
                        ("no work", {"item": "a%d" % GEN}, "3 · Tick what was done"),
                        ("scan chosen, no file", {"item": "a%d" % GEN, "work": ["Service"], "src": "new"}, "2 · Take the photo"),
                        ("a paper paid by Sanjeevni", {"item": "a%d" % GEN, "work": ["Service"], "src": "old", "paper": "999999", "fw": "sanj"}, "2 · Choose the paper"),
                        ("new person, no mobile", {"item": "a%d" % GEN, "work": ["Service"], "who": "new", "new_name": "Walk X 2031"}, "mobile"),
                        ("a name not saved", {"item": "a%d" % GEN, "work": ["Service"], "who": "find", "find_name": "Walk Nobody 2031"}, "not a saved name"),
                        ("a date ahead", {"item": "a%d" % GEN, "work": ["Service"], "work_date": "2031-04-01"}, "cannot be after today")):
    rr = own.post("/rm/job/new", data=dict(data, kind="bill", pay=""), content_type="multipart/form-data")
    hh = html(rr)
    if not (rr.status_code == 200 and words in hh and "id=rm1227" in hh):
        bad.append(nm)
ck("J6 seven refusals (no machine, no work, a scan with no file, a paper not waiting, a new person without mobile, a name not saved, a date ahead): "
   "the form again with the reason, nothing written", lambda: not bad and JOBS() == n0 and BILLS() == b0, lambda: (bad, JOBS() - n0, BILLS() - b0))
rr = own.post("/rm/job/new", data={"item": "a%d" % GEN, "work": ["Service"], "src": "new", "kind": "bill", "pay": "", "fw": "sanj",
                                   "paper_file": (_io.BytesIO(PNG), "walk.png")}, content_type="multipart/form-data")
ck("J7 a scanned paper paid by Sanjeevni: refused before anything is written", lambda: "Sanjeevni papers go on the pharmacy side" in html(rr) and JOBS() == n0 and BILLS() == b0)
hm = mgr.get("/rm/job/new")
rm2 = mgr.post("/rm/job/new", data={"item": "a%d" % GEN, "work": ["Service"], "who": str(PID), "final": "800", "pay": "cash", "kind": "bill"})
jm = last_job()
ck("J8 Shavez (R&M on) opens it and saves a clinic job; Dr MK's own items are not offered to him", lambda: hm.status_code == 200 and rm2.status_code == 302
   and jm["for_whom"] == "clinic" and jm["paid_mode"] == "cash" and not any(i["fw"] == "mk" and not i.get("id") for i in DATA(html(hm)).get("items", [])),
   lambda: (hm.status_code, rm2.status_code))
JR = (db.execute("SELECT id FROM rm_job WHERE repeat_months=6 ORDER BY id DESC LIMIT 1").fetchone() or [0])[0]
DA = DATA(html(own.get("/rm/job/new?again=%d" % JR)))
DP = DATA(html(own.get("/rm/job/new?machine=%d" % ANA)))
ck("J9 'done again' opens with its machine, work, person and repeat; ?machine= opens with that machine", lambda: DA["pre"]["item"] == "a%d" % GEN
   and DA["pre"]["repeat"] == "6" and DA["pre"]["who"] == str(PID) and DP["pre"]["item"] == "a%d" % ANA, lambda: (DA.get("pre"), DP.get("pre")))
B2 = db.execute("INSERT INTO bills(created_at, lane, subgroup, status, vendor, total_amount, bill_date, doc_kind, stamp_no) "
                "VALUES('2031-03-06 10:00:00','clinic','rm','draft','Walk Cool Point 2031',3450,'2031-03-06','bill','B-9002')").lastrowid
db.commit()
DQ = DATA(html(own.get("/rm/job/new?paper=%d" % B2)))
rr = own.post("/rm/job/new?again=%d" % JR, data={"item": "a%d" % GEN, "work": ["Service"], "who": str(PID), "pay": "", "kind": "bill", "again": str(JR)})
ja = last_job()
ck("J10 ?paper= (the desk's 'make its entry') opens with that paper chosen; a 'done again' save records its earlier job",
   lambda: DQ["pre"]["paper"] == B2 and DQ["pre"]["src"] == "old" and rr.status_code == 302 and ja["again_of"] == JR, lambda: (DQ.get("pre"), rr.status_code, ja["again_of"]))
b0 = BILLS()
rr = own.post("/rm/job/new", data={"item": "a%d" % GEN, "work": ["Service"], "src": "new", "paper_file": (_io.BytesIO(PNG), "walk_clinic.png"), "kind": "estimate",
                                   "who": str(PID), "final": "2500", "pay": ""}, content_type="multipart/form-data")
jc = last_job()
lc = db.execute("SELECT * FROM rm_job_paper WHERE job_id=? AND voided_at=''", (jc["id"],)).fetchall()
bc = db.execute("SELECT * FROM bills WHERE id=?", (lc[0]["bill_id"],)).fetchone() if lc else None
ck("J11 'Scan / upload it now' for the clinic's genset: the new paper on the clinic lane's R&M group, joined as the Estimate, not left waiting",
   lambda: rr.status_code == 302 and BILLS() == b0 + 1 and bc is not None and RM.on_rm_place(bc, "clinic") and lc[0]["role"] == "estimate"
   and jc["for_whom"] == "clinic" and not any(x["id"] == bc["id"] for x in RM.loose_papers(db, True)), lambda: (rr.status_code, dict(bc) if bc else None))
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
