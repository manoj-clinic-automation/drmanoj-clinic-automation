#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1072_app.py -- S1072_RM_DIESEL on the REAL scan app: the live app folder copied into a scratch folder with the given four
files (TO -- or the live ones for the control), on a fresh database the app makes itself. Made-up rows only (dated 2031, made-up
names; a made-up slip of a few bytes). Nothing leaves the process; the scratch is removed.

    python3 -B walk_s1072_app.py --live <the app folder> --shared <the shared folder> --files <folder holding the three files> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py", "asset_machine.py", "sorting_desk.py")


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("A0", "F0", "P1", "P2", "M1", "G6", "V2", "V4")   # the app loads; RM-0001 made; Shavez never voids; a reception login stays
# out of R&M and is never served a slip; a plain machine shows no fold; the repairs total and the jobs -- the same with or without this
# kit (a refill never enters them): these must be green on the live files too

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1072app_")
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
            if "NOT mounted" in l or "S1072" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1072_WALK_DEBUG"):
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
from flask import request, url_for                                   # noqa: E402

RM = sys.modules.get("rm")
AM = sys.modules.get("asset_machine")
SD = sys.modules.get("sorting_desk")
ck("A0 the real app loads; rm.py mounted", lambda: RM is not None and RM.MOUNTED)
ck("A1 rm.py is S1072 (its refill table exists); the machine page's hook and the two switches are in", lambda: getattr(RM, "K3", "") == "S1072"
   and sqlite3.connect(os.environ["ASSETS_DB"]).execute("SELECT 1 FROM sqlite_master WHERE name='rm_fuel'").fetchone()
   and hasattr(AM, "_s1072_folds") and "rm.diesel_on" in dict(SD.SWITCHES))
if RM is not None:
    RM.TODAY = datetime.date(2031, 3, 10)                             # the walk's made-up day
_sso0 = ar._sso_user                                                  # a portal staff login (a synthetic reception user), as _sso_user makes it


def _walk_sso():
    if request.headers.get("X-Walk-Reception"):
        return {"id": None, "username": "walkrecep", "display_name": "Walkrecep", "role": "reception", "active": 1}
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
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('walk_own_s1072','Walk owner','owner','x',1)")
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('walk_mgr_s1072','Walk manager','manager','x',1)")
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('desk.floor','2031-01-01')")
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(uname):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


own, mgr = client("walk_own_s1072"), client("walk_mgr_s1072")
rec = ar.app.test_client()
RH = {"X-Walk-Reception": "1"}
with ar.app.test_request_context():
    U = {"rm": url_for("s1059_rm"), "view": url_for("s1059_view"), "intake": url_for("intake"), "desk": url_for("s551_desk"),
         "switch": url_for("s551_switch"), "front": url_for("dashboard")}
    U["fuel"] = "/rm/fuel"
db.execute("INSERT INTO bills(kind, vendor, bill_no, bill_date, total_amount, status, lane, subgroup, doc_kind, challan_state, created_at, stamp_no) "
           "VALUES('Other document','Agarwal Associates','W1','2031-02-28',5593,'captured','other_doc',NULL,'challan','awaiting','2031-03-02 07:01:00','B-0368')")
db.commit()
first = RM.first_entries(dbp) if hasattr(RM, "first_entries") else ""
ck("F0 the first entries make RM-0001 (the genset machine)", lambda: first.startswith("first entries made: RM-0001"), lambda: first)
gs = RM.setup_genset(db) if hasattr(RM, "setup_genset") else ""
db.commit()
GID = int((db.execute("SELECT value FROM settings WHERE key='rm.genset_asset'").fetchone() or ["0"])[0] or 0)
ck("G1 the data step sets the genset from the first entries' record", lambda: gs.startswith("genset set: machine") and GID and
   "genset" in db.execute("SELECT name FROM assets WHERE id=?", (GID,)).fetchone()[0].lower(), lambda: gs)
gs2 = RM.setup_genset(db) if hasattr(RM, "setup_genset") else ""
ck("G2 a second run writes nothing (already set)", lambda: gs2.startswith("genset already set"), lambda: gs2)
OTHER = db.execute("INSERT INTO assets(name, location_id, category, created_at) SELECT 'Walk fridge 1072', location_id, 'Equipment', "
                   "'2031-01-05 10:00:00' FROM assets WHERE id=?", (GID,)).lastrowid
db.commit()


def gen_page(c, aid=None):
    return c.get("/assets/%d" % (aid or GID))


def html(r):
    return r.get_data(as_text=True)


def rep_total():
    m = re.search(r"<b>([^<]*)</b>Repairs &amp; upkeep", html(own.get(U["view"])))
    return m.group(1) if m else None


def fuel_n(where=""):
    try:
        return db.execute("SELECT COUNT(*) FROM rm_fuel WHERE 1=1 " + where).fetchone()[0]
    except sqlite3.Error:
        return -1


REP0 = rep_total()
# ---- installed OFF
r = rec.get(U["fuel"], headers=RH)
ck("O1 switch OFF: a reception login is refused the refill screen", lambda: r.status_code == 403, lambda: r.status_code)
r = mgr.get(U["fuel"])
ck("O2 switch OFF: Shavez is refused it too", lambda: r.status_code == 403, lambda: r.status_code)
r = own.get(U["fuel"])
ck("O3 the owner opens it always: Genset diesel, the genset's name, Save", lambda: r.status_code == 200 and "Genset diesel" in html(r)
   and "Bharne se PEHLE" in html(r) and ">Save<" in html(r), lambda: (r.status_code, html(r)[:200]))
# ---- his tap on the switch card
r = own.post(U["switch"], data={"key": "rm.diesel_on", "on": "1", "back": U["desk"]})
ck("S1 his switch card turns rm.diesel_on ON", lambda: r.status_code == 302 and RM.diesel_on(db), lambda: r.status_code)
d = html(own.get(U["front"]))
ck("S2 the card shows 'Genset diesel for staff' as ON (its tap now offers OFF)", lambda: re.search(r'name=key value="rm\.diesel_on"><input type=hidden name=on value="0"', d))
own.post(U["switch"], data={"key": "rm.on", "on": "1", "back": U["desk"]})
d = html(own.get(U["front"]))
ck("S3 the R&M switch too reads its state (S1059's card always offered ON)", lambda: re.search(r'name=key value="rm\.on"><input type=hidden name=on value="0"', d))
own.post(U["switch"], data={"key": "rm.on", "on": "0", "back": U["desk"]})
# ---- switch ON: Shavez enters; the reception never (his word 10:51 IST 02-Dec: "leave diesel to me and shavez for now")
r = rec.get(U["fuel"], headers=RH)
r_i = rec.get(U["intake"], headers=RH)
ck("P0 switch ON: a reception login is STILL refused the refill screen; its scan page opens as before", lambda: r.status_code == 403
   and r_i.status_code == 200 and "/rm/fuel" not in html(r_i), lambda: (r.status_code, r_i.status_code))
r = mgr.get(U["fuel"])
ck("R2 Shavez opens the refill screen (Roman Hinglish)", lambda: r.status_code == 200 and "Kitna litre" in html(r) and "Kahan se" in html(r))
base = {"day": "2031-03-05", "litres": "20", "rupees": "1,860", "before": "25", "before_pct": "", "after": "100", "source": "pump"}
r = mgr.post(U["fuel"], data=dict(base))
row = db.execute("SELECT * FROM rm_fuel ORDER BY id DESC LIMIT 1").fetchone() if fuel_n() > 0 else None
ck("R3 a refill without a slip saves: 20 L, Rs 1,860, 1/4 -> Full, pump, 'no slip', entered by Shavez", lambda: r.status_code == 200
   and "Save ho gaya" in html(r) and row and (row["day"], row["litres"], row["rupees"], row["tank_before"], row["tank_after"], row["source"],
   row["slip_file"], row["by_role"], row["asset_id"]) == ("2031-03-05", 20.0, 1860.0, 25, 100, "pump", "", "manager", GID)
   and "no slip" in html(r) and "Pichhla: 05-03-2031" in html(r), lambda: (r.status_code, tuple(row) if row else None))
slip = (io.BytesIO(b"\xff\xd8\xff made-up slip bytes"), "slip.jpg")
r = mgr.post(U["fuel"], data=dict(base, day="2031-03-08", litres="25.5", rupees="2400", before="", before_pct="40", after="100",
             source="drum", slip=slip), content_type="multipart/form-data")
row2 = db.execute("SELECT * FROM rm_fuel ORDER BY id DESC LIMIT 1").fetchone() if fuel_n() > 1 else None
ck("R4 a refill WITH a slip saves; the slip kept in the uploads; tank 40% typed", lambda: row2 and row2["slip_file"].startswith("rm_fuel/")
   and row2["slip_file"].endswith(".jpg") and os.path.isfile(os.path.join(os.environ["ASSETS_UPLOADS"], row2["slip_file"]))
   and row2["tank_before"] == 40 and row2["litres"] == 25.5, lambda: tuple(row2) if row2 else html(r)[:300])
n0 = fuel_n()
bad = [("future date", dict(base, day="2031-03-11"), "Aage ki date"), ("no after", dict(base, after=""), "BAAD"),
       ("no before", dict(base, before=""), "PEHLE".lower()), ("litres abc", dict(base, litres="abc"), "Litre sahi"),
       ("rupees 0", dict(base, rupees="0"), "Rupaye sahi"), ("tank 150%", dict(base, before="", before_pct="150"), "0 se 100")]
outs = [(w, mgr.post(U["fuel"], data=d_), m) for w, d_, m in bad]
r = mgr.post(U["fuel"], data=dict(base, slip=(io.BytesIO(b"MZ made-up"), "x.exe")), content_type="multipart/form-data")
outs.append(("slip .exe", r, "photo ya PDF"))
ck("R5 a wrong entry saves nothing and says why in Hinglish (future date, tank missing, litres/rupees, 150%, a .exe slip)",
   lambda: fuel_n() == n0 and all(o.status_code == 200 and m.lower() in html(o).lower() for _w, o, m in outs),
   lambda: [(w, o.status_code, m.lower() in html(o).lower()) for w, o, m in outs])
FID = row2["id"] if row2 else 0
r1, r2, r3 = rec.get(U["rm"], headers=RH), rec.get("/rm/fuel/slip/%d" % FID, headers=RH), rec.post("/rm/fuel/%d/void" % FID, headers=RH)
ck("P1 a reception login stays out of the R&M section", lambda: r1.status_code == 403, lambda: r1.status_code)
ck("P2 ... and is not served a slip, nor may it void", lambda: r2.status_code in (403, 404) and r3.status_code in (403, 404) and
   (fuel_n("AND voided_at=''") == fuel_n()), lambda: (r2.status_code, r3.status_code))
own.post(U["switch"], data={"key": "rm.on", "on": "1", "back": U["desk"]})          # even with R&M on for him
r = mgr.post("/rm/fuel/%d/void" % FID)
own.post(U["switch"], data={"key": "rm.on", "on": "0", "back": U["desk"]})
ck("M1 Shavez may not void a refill (even with R&M on for him)", lambda: r.status_code in (403, 404) and fuel_n("AND voided_at=''") == fuel_n(), lambda: r.status_code)
r = mgr.get("/assets/%d" % GID)
ck("M2 with rm.on OFF Shavez's machine page shows no R&M folds", lambda: r.status_code == 200 and "s1072fuel" not in html(r), lambda: r.status_code)
# ---- the genset's page (the owner)
r = gen_page(own)
g = html(r)
ck("G3 the genset page: Fuel by month -- March 2031, 2 refills, 45.5 L, Rs 4,260, Rs 94/L, 1/4 -> Full, 40% -> Full, 1 slip", lambda: r.status_code == 200
   and "s1072fuel" in g and re.search(r"<td>March 2031</td><td>2</td><td>45\.5</td><td>Rs 4,260</td><td>Rs 94</td><td>40% → Full, ¼ → Full</td><td>1</td>", g),
   lambda: re.findall(r"<td>March 2031</td>.{0,200}", g)[:1] or g[:300])
ck("G4 every refill listed: the slip link, 'no slip', who entered, a void button for the owner", lambda: g.count('href="/rm/fuel/slip/') == 1 and "no slip" in g
   and "Walk manager" in g and g.count("/void\"") >= 2 and "tank now Full" in g)
ck("G5 Service & repairs fold: RM-0001 Genset service, its paper B-0368, Rs 5,200 -- diesel not in it", lambda: "s1072service" in g
   and re.search(r"1 job · Rs 5,200", g) and "B-0368" in g)
r = gen_page(own, OTHER)
ck("G6 another machine with no job and no refill: no R&M folds", lambda: r.status_code == 200 and "s1072fuel" not in html(r) and "s1072service" not in html(r),
   lambda: r.status_code)
r = own.get(U["fuel"] + "/slip/%d" % FID)
ck("G7 the owner opens the slip", lambda: r.status_code == 200 and r.data.startswith(b"\xff\xd8\xff"), lambda: r.status_code)
# ---- apart from repairs (the plan's control: a refill never enters the R&M job total)
v = html(own.get(U["view"]))
ck("V1 his view: a 'Genset diesel' tile of its own, Rs 4,260 · 45.5 L", lambda: re.search(r"<b>Rs 4,260</b>Genset diesel, [^<]*<div class=sub>45\.5 L", v))
ck("V2 his view's repairs total is the same as before any refill", lambda: REP0 is not None and rep_total() == REP0, lambda: (REP0, rep_total()))
m = html(own.get(U["rm"]))
ck("V3 the R&M page: the month's diesel tile, apart (Rs 4,260, 'fuel by month' to the genset page)", lambda: re.search(r"<b>Rs 4,260</b>Genset diesel \(Mar\) · 45\.5 L", m)
   and ('href="/assets/%d">fuel by month' % GID) in m)
ck("V4 no R&M job, paper or job total counted a refill", lambda: sum(x["spend"] for x in RM.jobs(db, True)) == 5200 and
   db.execute("SELECT COUNT(*) FROM rm_job WHERE voided_at=''").fetchone()[0] == 1)
r = own.post("/rm/fuel/%d/void" % FID)
g = html(gen_page(own))
ck("V5 the owner's void: kept on record, out of every total (March 2031 now 1 refill, 20 L)", lambda: r.status_code == 302
   and db.execute("SELECT voided_at FROM rm_fuel WHERE id=?", (FID,)).fetchone()[0] and re.search(r"<td>March 2031</td><td>1</td><td>20</td>", g)
   and "Rs 1,860" in html(own.get(U["view"])))
own.post(U["switch"], data={"key": "rm.diesel_on", "on": "0", "back": U["desk"]})
r = mgr.get(U["fuel"])
ck("O5 switched OFF again: Shavez is refused at once", lambda: r.status_code == 403 and not RM.diesel_on(db), lambda: r.status_code)

red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
