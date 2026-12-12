#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1221_app.py -- S1221_RM_PAGE_BATCH on the REAL scan app: the live app folder copied into a scratch folder with the given
rm.py (TO -- or the live one for the control), on a fresh database the app makes itself. Made-up rows only (dated 2031). Nothing leaves
the process; the scratch is removed.

    python3 -B walk_s1221_app.py --live <the app folder> --shared <the shared folder> --files <folder holding rm.py> [--expect-red]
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
    work = tempfile.mkdtemp(prefix="s1221app_")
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
            if "NOT mounted" in l or "NOT opened" in l or "S1221" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1221_WALK_DEBUG"):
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


ck("A1 rm.py is S1221 on S1220; the quick log's 'back' anchor placed", lambda: getattr(RM, "K13", "") == "S1221" and getattr(RM, "K12", "") == "S1220"
   and RM.S1221_Q_PLACED)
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
for u, n, r in (("walk_own_s1221", "Walk owner", "owner"), ("walk_mgr_s1221", "Walk manager", "manager")):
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


own, mgr = client("walk_own_s1221"), client("walk_mgr_s1221")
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




def Q(h):
    m = re.search(r"var Q = (\{.*?\});\n", h, re.S)
    return json.loads(m.group(1)) if m else {}


def mblock(h, k):
    i = h.find('data-k="%s"' % k)
    return h[i:h.find("</details>", i)] if i >= 0 else ""


def qfiles():
    d = os.path.join(os.environ["ASSETS_UPLOADS"], "rm_quick")
    return len(os.listdir(d)) if os.path.isdir(d) else 0


def _path(loc):
    return "/" + loc.split("://", 1)[-1].split("/", 1)[-1] if "://" in loc else loc


def save(cl, data):
    return cl.post("/rm/log", data=data, content_type="multipart/form-data")


PK, UK, AK = "a%d" % PRN, "a%d" % UPS, "a%d" % ACU
r1 = save(own, {"item": PK, "work": ["Refill", "Drum"], "who": "new", "new_name": "Walkman Rakesh 2031", "new_mobile": MOB, "parts": "450",
                "service": "150", "mode": "cash", "fw": "clinic", "go": "save", "back": "rm"})
ck("P0 a save from this page (the quick log's own, back=rm) comes back to the R&M page with that machine open and the green line",
   lambda: r1.status_code == 302 and "/rm?" in r1.headers["Location"] and ("open=" + PK) in r1.headers["Location"] and "saved=" in r1.headers["Location"]
   and "Saved — " in html(own.get(_path(r1.headers["Location"]))),
   lambda: (r1.status_code, r1.headers.get("Location")))
save(own, {"item": UK, "work": ["Battery"], "who": "new", "new_name": "Walk Amit 2031", "new_mobile": MOB2, "parts": "1800", "service": "",
           "mode": "upi", "fw": "nk", "day": "2031-03-08", "go": "save"})
db.execute("INSERT INTO rm_job(title, trade, place, work_date, asset_id, asset_created_at, for_whom, final_amount, paid_mode, made_by, made_at) "
           "VALUES('Walk compressor 2031', 'ac', 'OPD', '2031-03-05', ?, '2031-01-01 10:00:00', 'clinic', 5200, '', 'walk', '2031-03-05 10:00:00')", (ACU,))
db.execute("INSERT INTO rm_job(title, trade, place, work_date, for_whom, final_amount, paid_mode, paid_on, repeat_months, made_by, made_at) "
           "VALUES('Walk water tank 2031', 'plumbing', 'Clinic', '2031-02-20', 'clinic', 900, 'cash', '2031-02-20', 1, 'walk', '2031-02-20 10:00:00')")
db.execute("INSERT INTO rm_job(title, trade, place, work_date, for_whom, final_amount, paid_mode, paid_on, made_by, made_at) "
           "VALUES('Walk home wiring 2031', 'electrical', 'Home', '2031-03-02', 'mk', 700, 'cash', '2031-03-02', 'walk', '2031-03-02 10:00:00')")
db.execute("INSERT INTO service_logs(asset_id, log_date, work, cost, done_by) VALUES(?, '2031-03-09', 'Walk roller cleaned', 250, 'Walk Bahadur')", (PRN,))
try:
    db.execute("INSERT INTO bills(kind, vendor, total_amount, lane, subgroup, status, stamp_no, doc_kind, created_at) "
               "VALUES('Consumable', 'Walk Sharma Cooling', 2300, 'clinic', 'rm', 'draft', 'W-0451', 'bill', '2031-03-07 10:00:00')")
except sqlite3.OperationalError as _e:
    print("  (loose paper set-up: %r)" % _e)
db.commit()
H = html(own.get("/rm"))
G = lambda k: H[H.find('data-g="%s"' % k):H.find("</details>\n</details>", H.find('data-g="%s"' % k))]      # noqa: E731
ck("P1 the reworked page: one totals line (March Rs 8,550 . last 12 months Rs 9,450: the jobs and the service log), + Log a service / + Batch entry / + Job with a bill / search, "
   "the seven groups collapsed in the quick log's order, the four tiles; the old tables gone from it",
   lambda: "March <b style=\"color:#1C1C1C\">Rs 8,550</b> · last 12 months <b style=\"color:#1C1C1C\">Rs 9,450</b>" in H
   and 0 < H.find("+ Log a service") < H.find("+ Batch entry") < H.find("+ Job with a bill / estimate") < H.find("Search a machine")
   and [H.find('data-g="%s"' % k) for k in ("printers", "vehicles", "power", "lab", "clinic", "ac", "building")] == sorted(H.find('data-g="%s"' % k) for k in ("printers", "vehicles", "power", "lab", "clinic", "ac", "building"))
   and H.find('data-g="printers"') > 0 and "By month" in H and "Recurring upkeep" in H and "Technicians" in H and "Vehicles — fuel &amp; km" in H
   and "id=rmopen" not in H and "Open — waiting on something" not in H,
   lambda: re.sub(r"<[^>]+>", " ", H[H.find("id=rm1221"):][:900]))
N = H[H.find("id=need"):H.find("</details>", H.find("id=need"))]
ck("P2 'Needs attention' collapsed: 1 unpaid (Walk compressor 2031, Rs 5,200 — mark paid) . 1 paper without a job (W-0451 — make its entry) . "
   "upkeep due 20-03 (Walk water tank, every 1 month — done, log it); 'Rs 5,200 unpaid' on its line",
   lambda: "<details class=need id=need>" in H and "· 1 unpaid · 1 paper without a job · upkeep due 20-03" in N and "Rs 5,200 unpaid" in N
   and "Unpaid · Walk compressor 2031 · Rs 5,200 · <a" in N and "W-0451" in N and "make its entry" in N
   and "Upkeep due 20-03 · Walk water tank 2031 (every 1 month)" in N and "done — log it" in N, lambda: re.sub(r"<[^>]+>", " ", N)[:700])
PB = mblock(H, PK)
ck("P3 the printer inline: its history newest first — the service log 09-03 (Walk roller cleaned, Walk Bahadur, Rs 250) under the job 10-03 "
   "(Refill + Drum, Walkman Rakesh, Rs 600, Clinic · cash); last 'Refill + Drum · 10-03', 12 months Rs 850; '+ Log a service' there",
   lambda: 0 < PB.find("Refill + Drum") < PB.find("Walk roller cleaned") and "Walkman Rakesh 2031" in PB and "Clinic · cash" in PB
   and "Refill + Drum · 10-03" in PB and "Rs 850" in PB and "lfopen" in PB and "Walk Bahadur" in PB, lambda: re.sub(r"<[^>]+>", " ", PB)[:600])
UB, BB = mblock(H, UK), G("building")
ck("P4 the lab UPS under Genset / UPS / inverter paid NK · UPI; the water tank under Building / wiring on 'Clinic building'; Home there for the owner",
   lambda: "NK Pathology · UPI" in UB and "Battery" in UB and UK in G("power") and "Walk water tank 2031" in mblock(H, "pclinic")
   and "Walk home wiring 2031" in mblock(H, "pmk"), lambda: (re.sub(r"<[^>]+>", " ", UB)[:300], re.sub(r"<[^>]+>", " ", BB)[:400]))
L1, L2 = html(own.get("/rm?view=list")), html(own.get("/rm?trade=machine"))
ck("P5 the page as it was stays one tap away: ?view=list and its own filters show the old page (Open, Papers not yet a job, By month)",
   lambda: "id=rmopen" in L1 and "id=rmmonths" in L1 and "id=rm1221" not in L1 and "id=rmopen" in L2 and "The list view" in H)
M = html(own.get("/rm?machine=%d" % PRN))
ck("P6 /rm?machine=<id> (the machine block's 'All repairs' link) opens that machine and its group on the new page",
   lambda: ('data-g="printers" open' in M) and ('data-k="%s" data-hay=' % PK) in M and re.search(r'data-k="%s" data-hay="[^"]*" open>' % PK, M) is not None)
n0 = JOBS()
rows = {"n": "5", "r0_day": "", "r0_item": PK, "r0_works": "refill, Drum", "r0_who": "Walkman Rakesh 2031", "r0_parts": "1,250", "r0_service": "350",
        "r0_fw": "clinic", "r0_mode": "cash", "r0_slip": (io.BytesIO(b"\x89PNG\r\n\x1a\nbatch"), "s.png"),
        "r1_day": "09-03", "r1_item": "a%d" % next(v["asset_id"] for v in db.execute("SELECT asset_id FROM rm_vehicle WHERE vkey='scooty'")),
        "r1_works": "Puncture", "r1_who": "Walk Local mechanic 2031", "r1_mobile": MOB2[:-1] + "9", "r1_parts": "0", "r1_service": "100", "r1_fw": "mk", "r1_mode": "cash",
        "r2_day": "15-12", "r2_item": AK, "r2_works": "Gas, compressor check", "r2_who": "Walk Amit 2031", "r2_parts": "1800", "r2_service": "500",
        "r2_fw": "clinic", "r2_mode": "upi", "r3_day": "", "r3_item": "", "r4_item": ""}
r = own.post("/rm/batch", data=rows, content_type="multipart/form-data")
B3 = db.execute("SELECT * FROM rm_job ORDER BY id DESC LIMIT 3").fetchall()[::-1]
ck("P7 a batch of three (and two empty rows ignored): three jobs at once — 'Refill + Drum' (typed 'refill, Drum') with its slip; the scooty "
   "'Puncture' for Dr MK by a new person (dd-mm = this year); the AC 'Gas + compressor check' ('15-12' ahead of today = last year, 15-12-2030); "
   "the green line 'Saved 3 entries — Rs 4,000 (Clinic Rs 3,900 · Dr MK Rs 100)'",
   lambda: r.status_code == 302 and JOBS() == n0 + 3 and [b["title"] for b in B3] == ["Refill + Drum", "Puncture", "Gas + compressor check"]
   and B3[0]["slip_file"].startswith("rm_quick/") and B3[0]["work_date"] == "2031-03-10" and B3[1]["work_date"] == "2031-03-09" and B3[1]["for_whom"] == "mk"
   and B3[2]["work_date"] == "2030-12-15" and B3[2]["paid_mode"] == "bank" and B3[2]["works"] == "Gas, Other"
   and "Saved 3 entries — Rs 4,000 (Clinic Rs 3,900 · Dr MK Rs 100)" in html(own.get(_path(r.headers["Location"]))),
   lambda: (r.status_code, r.headers.get("Location"), [dict(b) for b in B3]))
n1 = JOBS()
files0 = qfiles()
bad = {"n": "2", "r0_day": "", "r0_item": PK, "r0_works": "Refill", "r0_who": "Walkman Rakesh 2031", "r0_parts": "450", "r0_service": "",
       "r0_fw": "clinic", "r0_mode": "cash", "r0_slip": (io.BytesIO(b"\x89PNG\r\n\x1a\nbad"), "b.png"),
       "r1_day": "", "r1_item": AK, "r1_works": "Service", "r1_who": "Walk Nobody 2031", "r1_mobile": "", "r1_parts": "", "r1_service": "200", "r1_fw": "clinic", "r1_mode": "cash"}
r = own.post("/rm/batch", data=bad, content_type="multipart/form-data")
hb = html(r)
ck("P8 all or none: row 2's new person without a mobile refuses the batch -- 'Row 2: Type Walk Nobody 2031's mobile number. Nothing was saved'; "
   "row 1 NOT saved, its slip file removed; the rows kept on the page",
   lambda: r.status_code == 200 and "Row 2: Type Walk Nobody 2031" in hb and "Nothing was saved" in hb and JOBS() == n1
   and qfiles() == files0
   and [p["item"] for p in Q(hb).get("bpre", [])] == [PK, AK] and Q(hb)["bpre"][1]["who"] == "Walk Nobody 2031",
   lambda: (r.status_code, JOBS() - n1, qfiles(), files0, Q(hb).get("bpre")))
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('rm.on','on')")
db.commit()
HM = html(mgr.get("/rm"))
rb = mgr.post("/rm/batch", data={"n": "1", "r0_item": PK, "r0_works": "Refill", "r0_who": "Walkman Rakesh 2031", "r0_service": "1"}, content_type="multipart/form-data")
ck("P9 Shavez (R&M on, quick log OFF): the new page without '+ Log a service', the batch or the inline entry; no Dr MK entries (Home, the scooty's "
   "Puncture); no 'Your view'; his batch refused",
   lambda: "id=rm1221" in HM and "+ Log a service" not in HM and "id=batch" not in HM and "lfopen" not in HM and "Walk home wiring 2031" not in HM
   and "Puncture" not in HM and "Your view" not in HM and rb.status_code == 403, lambda: (rb.status_code, "+ Log a service" in HM, "Puncture" in HM))
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('rm.quick_on','on')")
db.commit()
HM2 = html(mgr.get("/rm"))
ck("P10 Shavez with the quick log ON: + Log a service, + Batch entry and the inline entry appear; Home is not offered to him",
   lambda: "+ Log a service" in HM2 and "id=batch" in HM2 and "lfopen" in HM2 and "pmk" not in [i["k"] for i in Q(HM2).get("items", [])])
PB0 = db.execute("INSERT INTO battery_place(grp, name, payer, supplier, made_at) VALUES('online_ups', 'Walk Digital X-ray 2031', 'clinic', 'B.L. Computers', 'x')").lastrowid
db.commit()
r = own.post("/rm/log", data={"item": "b%d" % PB0, "work": ["Service"], "who": "new", "new_name": "Walk BL tech 2031", "new_mobile": MOB2[:-1] + "7",
                              "parts": "", "service": "350", "mode": "cash", "fw": "clinic", "go": "save", "back": "rm"})
H11 = html(own.get("/rm"))
ck("P11 a service on a UPS from the Batteries page shows under that UPS on the page (Genset / UPS group), the inline entry's battery box there",
   lambda: r.status_code == 302 and ("open=b%d" % PB0) in r.headers["Location"] and "Online UPS — Walk Digital X-ray 2031" in mblock(H11, "b%d" % PB0)
   and "Rs 350" in mblock(H11, "b%d" % PB0) and ('data-k="b%d"' % PB0) in H11[H11.find('data-g="power"'):H11.find('data-g="lab"')]
   and "New battery fitted — record it on the Batteries page" in H11, lambda: (r.status_code, r.headers.get("Location"), re.sub(r"<[^>]+>", " ", mblock(H11, "b%d" % PB0))[:300]))
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
