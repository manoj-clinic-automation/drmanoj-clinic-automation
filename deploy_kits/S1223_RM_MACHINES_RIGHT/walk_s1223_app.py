#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1223_app.py -- S1223_RM_MACHINES_RIGHT on the REAL scan app: the live app folder copied into a scratch folder with the given
rm.py (TO -- or the live one for the control), on a fresh database the app makes itself. Made-up rows only (dated 2031). Nothing leaves
the process; the scratch is removed.

    python3 -B walk_s1223_app.py --live <the app folder> --shared <the shared folder> --files <folder holding rm.py> [--expect-red]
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
    work = tempfile.mkdtemp(prefix="s1223app_")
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
            if "NOT mounted" in l or "NOT opened" in l or "S1223" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1223_WALK_DEBUG"):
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


ck("A1 rm.py is S1223 on S1222; the quick log's Back / battery anchors placed", lambda: getattr(RM, "K15", "") == "S1223" and getattr(RM, "K14", "") == "S1222" and RM.S1223_T_PLACED)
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
for u, n, r in (("walk_own_s1223", "Walk owner", "owner"), ("walk_mgr_s1223", "Walk manager", "manager")):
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


own, mgr = client("walk_own_s1223"), client("walk_mgr_s1223")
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




B = sys.modules.get("batteries")
if B is not None:
    B.TODAY = RM.TODAY                                               # the walk's made-up day for both pages
ck("A2 the Batteries page is mounted (its save is the one the quick log calls)", lambda: B is not None and getattr(B, "MOUNTED", False))
clin, nk = ent["Dr Manoj Clinic"], ent["NK Pathology"]


def asset2(name, cat, e, pdate=None, serial=None):
    return db.execute("INSERT INTO assets(name, location_id, category, entity_id, purchase_date, serial_no, created_at) VALUES(?,?,?,?,?,?, '2031-01-01 10:00:00')",
                      (name, loc, cat, e, pdate, serial)).lastrowid


FDR = asset2("FDR AMC", "Dr MK Clinic Equipment", clin, "2030-07-19", "HF-walk")
XL = asset2("X RAY LAPTOP", "IT / Electronics", clin)
IFT = asset2("Ift", "Other", clin)
TRC = asset2("Traction", "Other", clin)
MO1 = asset2("Mobile", "IT / Electronics", clin, "2030-08-20", "Samsung m06 5g")
MO2 = asset2("Mobile", "IT / Electronics", clin, "2030-03-16", "Samsung galaxy fo5")
BT1 = asset2("Beetel telephone", "IT / Electronics", clin, "2029-05-06")
BT2 = asset2("Beetel telephone", "IT / Electronics", clin, "2030-02-28")
GEN = asset2("Walk Genset 2031", "Electrical (Battery/Inverter/Stabilizer)", clin)
SBAT = asset2("Walk Scooty battery 2031", "Electrical (Battery/Inverter/Stabilizer)", clin)
FBAT = asset2("FDR battery", "Electrical (Battery/Inverter/Stabilizer)", clin)
LUPS = asset2("Walk LAB UPS SMALL 2031", "IT / Electronics", nk)          # no purchase date: its statement line has it
NUPS = asset2("Walk Reception UPS 2031", "IT / Electronics", clin, "2031-01-15")
AAS = asset2("Aastha medical", "Lab Equipment", nk, "2030-04-15")
ACC = db.execute("INSERT INTO assets(name, location_id, category, entity_id, purchase_date, price, created_at) VALUES('Air conditioner', ?, 'Appliance', ?, '2026-06-01', 30000, '2031-01-01 10:00:00')", (loc, clin)).lastrowid
PA1 = asset2("Panasonic AC", "Other", clin, "2026-04-24", "Panasonic AC Eu24Bky3f")
PA2 = asset2("Panasonic AC", "Other", clin, "2026-04-24", "Panasonic AC Eu24Bky3f")
GA1 = asset2("Gaurav scientific", "Lab Equipment", nk, "2030-05-30")
GA2 = asset2("Gaurav scientific", "Lab Equipment", nk, "2030-04-29")
LPC = asset2("Lab PC (NK Pathology)", "IT / Electronics", nk)
DTL = asset2("DTH lab laptop", "IT / Electronics", nk)
LPC = asset2("Lab PC (NK Pathology)", "IT / Electronics", nk)
DLT = asset2("DTH lab laptop", "IT / Electronics", nk)
RG1 = asset2("Aastha medical", "Lab Equipment", nk, "2030-04-15")
RG2 = asset2("Gaurav scientific", "Lab Equipment", nk, "2030-05-30")
db.commit()


def bplace(grp, name, payer, seed=None, asset=None, owner_only=0, wm=12):
    return db.execute("INSERT INTO battery_place(seed_key, grp, name, payer, supplier, warranty_months, owner_only, asset_id, asset_created_at, sort, made_at) "
                      "VALUES(?,?,?,?,?,?,?,?,?,?, 'x')", (seed, grp, name, payer, "B.L. Computers", wm, owner_only, asset,
                                                          "2031-01-01 10:00:00" if asset else None, 500)).lastrowid


for t in ("battery_place", "battery_fit"):
    db.execute("DELETE FROM %s" % t)
P_X = bplace("online_ups", "Walk Digital X-ray 2031", "clinic")
P_G = bplace("gen_inv", "Generator", "clinic", seed="gen_inv.generator", wm=None)
P_I = bplace("gen_inv", "Walk Clinic inverter 2031", "clinic", wm=None)
P_H = bplace("gen_inv", "Walk Home inverter 2031", "owner", owner_only=1, wm=None)
P_L = bplace("small_ups", "Walk LAB UPS SMALL 2031", "nk", asset=LUPS)
P_N = bplace("small_ups", "Walk Reception UPS 2031", "clinic", asset=NUPS)
P_F = bplace("machine", "Walk X-ray detector (FDR) battery 2031", "clinic", wm=None)
db.execute("INSERT INTO battery_fit(place_id, fitted_on, supplier, brand, by_whom, at) VALUES(?, '2030-06-28', 'Jasoria', 'Old walk battery', 'walk', 'x')", (P_G,))
try:
    db.execute("CREATE TABLE IF NOT EXISTS stmt_line(id INTEGER PRIMARY KEY, stmt_id INTEGER, n INTEGER, kind TEXT, day TEXT, vch TEXT, item TEXT, qty REAL, amount REAL, part_kind TEXT, warranty_months INTEGER)")
    db.execute("CREATE TABLE IF NOT EXISTS stmt_allot(id INTEGER PRIMARY KEY, line_id INTEGER, target TEXT, target_id INTEGER, target_created_at TEXT, mode TEXT, day TEXT, new_row INTEGER, old_row INTEGER, old_made INTEGER, place_made INTEGER, by_whom TEXT, at TEXT, undone_at TEXT NOT NULL DEFAULT '')")
except sqlite3.OperationalError:
    pass
lid = db.execute("INSERT INTO stmt_line(stmt_id, n, kind, day, item, amount, warranty_months) VALUES(1, 1, 'bill', '2031-02-04', 'Walk UPS 600VA', 2500, 12)").lastrowid
db.execute("INSERT INTO stmt_allot(line_id, target, target_id, target_created_at, mode, day) VALUES(?, 'asset', ?, '2031-01-01 10:00:00', 'added', '2031-02-04')", (lid, LUPS))
db.commit()
RM.ensure(db)
reg = RM.s1223_register(db) if hasattr(RM, "s1223_register") else ["(no S1223)"]
db.commit()
nm = lambda i: db.execute("SELECT name, notes, entity_id, location_id FROM assets WHERE id=?", (i,)).fetchone()   # noqa: E731
adds = {r["name"]: r for r in db.execute("SELECT * FROM assets WHERE name LIKE 'X-ray — %'")}
ck("R1 the register's names, once: FDR AMC -> the FDR detector panel; X RAY LAPTOP -> X-ray — laptop; Ift / Traction -> Physiotherapy; the two "
   "Mobiles by model; the two Beetels by purchase date; each old name kept in its notes; the X-ray machine, DPX printer and router added at "
   "the FDR's place; a second run changes nothing",
   lambda: nm(FDR)[0] == "X-ray — FDR detector panel (Fujifilm FDR SE Lite C35)" and "was 'FDR AMC'" in nm(FDR)[1] and nm(XL)[0] == "X-ray — laptop"
   and nm(IFT)[0] == "Physiotherapy — IFT machine" and nm(TRC)[0] == "Physiotherapy — traction unit"
   and nm(MO1)[0] == "Mobile — Samsung M06 5G" and nm(MO2)[0] == "Mobile — Samsung Galaxy F05"
   and nm(BT1)[0] == "Beetel telephone (bought 06-05-2029)" and nm(BT2)[0] == "Beetel telephone (bought 28-02-2030)"
   and {"X-ray — machine", "X-ray — DPX Smart printer (Fujifilm)", "X-ray — router"} <= set(adds)
   and all(a["entity_id"] == clin and a["location_id"] == nm(FDR)[3] for a in adds.values())
   and RM.s1223_register(db) == [], lambda: reg)
kind = lambda i: db.execute("SELECT kind, notes FROM assets WHERE id=?", (i,)).fetchone()   # noqa: E731
labs = {r["name"]: r for r in db.execute("SELECT * FROM assets WHERE name LIKE 'Lab (NK) — %' OR name LIKE 'DTH lab — %'")}
ck("R1b his 05:45: the three supplier-named lab rows marked a reagent purchase (Consumable, noted, kept); the NK lab's ten and the DTH lab's "
   "eight machines (the electrolyte analyser with its bill); the two split ACs at their rooms (05:48) added beside 'Lab PC (NK Pathology)' / 'DTH lab laptop' as Lab Equipment; a second run adds nothing",
   lambda: all(kind(x)[0] == "Consumable" and "reagent" in kind(x)[1] for x in (AAS, GA1, GA2)) and len(labs) == 18 and "B-0191" in labs["DTH lab — Electrolyte analyser ST-200 (PSR)"]["notes"]
   and "Lab (NK) — Centrifuge 2" in labs and "DTH lab — Labmate ERP licence (lab laptop)" in labs and "Lab (NK) — Labmate ERP licence (lab PC, under AMC)" in labs
   and all(r["category"] == "Lab Equipment" and r["entity_id"] == nk for r in labs.values()) and RM.s1223_register(db) == []
   and db.execute("SELECT entity_id FROM assets WHERE name='AC — Mitsubishi split 1 ton (NK lab)'").fetchone()[0] == nk
   and db.execute("SELECT entity_id FROM assets WHERE name='AC — Voltas split 1 ton (X-ray room)'").fetchone()[0] == clin
   and nm(ACC)[0] == "AC — Panasonic split 1 ton (Dr Manoj's chamber)" and nm(PA1)[0] == "AC — Panasonic split 2 ton (reception)"
   and db.execute("SELECT status FROM assets WHERE id=?", (PA2,)).fetchone()[0] == "Retired" and "second entry of the reception AC" in (nm(PA2)[1] or ""),
   lambda: (sorted(labs), [kind(x) for x in (AAS, GA1, GA2)]))
d = D(html(own.get("/rm/log")))
it = {i["name"]: i for i in d.get("items", [])}
lab = [i["name"] for i in d.get("items", []) if i["g"] == "lab"]
ck("R2b the Lab machine group: the 18 lab machines (the fridges and the Labmate licences there too, not under appliance / computer); the reagent rows gone",
   lambda: len([n for n in lab if n.startswith(("Lab (NK) — ", "DTH lab — "))]) == 18 and "Lab (NK) — Fridge" in lab and "DTH lab — Labmate ERP licence (lab laptop)" in lab
   and not [n for n in it if n.startswith(("Aastha", "Gaurav"))], lambda: (lab, [n for n in it if n.startswith(("Aastha", "Gaurav"))]))
clinic = [i["name"] for i in d.get("items", []) if i["g"] == "clinic"]
power = [i["name"] for i in d.get("items", []) if i["g"] == "power"]
ck("R2 the list: the X-ray family and physiotherapy under Clinic machine; no battery record listed; the UPS / inverter places under Genset / UPS "
   "(Online UPS — Walk Digital X-ray 2031, Walk Clinic inverter 2031, Walk Home inverter 2031); the genset and the LAB UPS once each (no 'Generator' line)",
   lambda: {"X-ray — FDR detector panel (Fujifilm FDR SE Lite C35)", "X-ray — laptop", "X-ray — machine", "X-ray — DPX Smart printer (Fujifilm)",
            "X-ray — router", "Physiotherapy — IFT machine", "Physiotherapy — traction unit"} <= set(clinic)
   and not [n for n in it if "battery" in n.lower()] and "Online UPS — Walk Digital X-ray 2031" in power and "Walk Clinic inverter 2031" in power
   and "Walk Home inverter 2031" in power and power.count("Walk Genset 2031") == 1 and power.count("Walk LAB UPS SMALL 2031") == 1
   and "Generator" not in power and "Small UPS — Walk LAB UPS SMALL 2031" not in power
   and "Aastha medical" not in it and "Gaurav scientific" not in it and len([i for i in d.get("items", []) if i["g"] == "lab"]) == 18
   and "DTH lab — Labmate ERP licence (lab laptop)" in [i["name"] for i in d.get("items", []) if i["g"] == "lab"]
   and it["AC — Mitsubishi split 1 ton (NK lab)"]["g"] == "ac" and it["AC — Mitsubishi split 1 ton (NK lab)"]["fw"] == "nk"
   and it["AC — Voltas split 1 ton (X-ray room)"]["g"] == "ac" and it["AC — Voltas split 1 ton (X-ray room)"]["fw"] == "clinic"
   and it["AC — Panasonic split 1 ton (Dr Manoj's chamber)"]["g"] == "ac" and it["AC — Panasonic split 2 ton (reception)"]["g"] == "ac"
   and not [n for n in it if n.startswith(("Panasonic AC", "Air conditioner"))],
   lambda: (clinic, power, [n for n in it if "battery" in n.lower()], [i["name"] for i in d.get("items", []) if i["g"] == "lab"]))
ck("R3 each item knows its battery place: the genset -> 'Generator', the FDR panel -> the FDR battery place, the LAB UPS -> its own, an inverter -> itself",
   lambda: it["Walk Genset 2031"]["bp"] == P_G and it["X-ray — FDR detector panel (Fujifilm FDR SE Lite C35)"]["bp"] == P_F
   and it["Walk LAB UPS SMALL 2031"]["bp"] == P_L and it["Walk Clinic inverter 2031"]["bp"] == P_I and it["Walk Clinic inverter 2031"]["k"] == "b%d" % P_I,
   lambda: {k: (v.get("k"), v.get("bp")) for k, v in it.items() if v.get("bp")})
n0 = JOBS()
r = own.post("/rm/log", data={"item": "b%d" % P_X, "work": ["Service"], "who": "new", "new_name": "Walk BL tech 2031", "new_mobile": MOB,
                              "parts": "", "service": "300", "mode": "cash", "fw": "clinic", "go": "save"})
J = last_job()
ck("R4 a service on the Online UPS (a Batteries-page place): one job, no machine, its place kept (bplace_id) and named 'Online UPS — Walk Digital X-ray 2031'",
   lambda: r.status_code == 302 and JOBS() == n0 + 1 and J["asset_id"] is None and J["bplace_id"] == P_X and J["place"] == "Online UPS — Walk Digital X-ray 2031",
   lambda: (r.status_code, dict(J) if J else None))
pid = J["person_id"] or 0
r = own.post("/rm/log", data={"item": "a%d" % GEN, "work": ["Battery"], "who": str(pid), "parts": "4,500", "service": "200", "mode": "cash",
                              "fw": "clinic", "day": "2031-03-09", "newbat": "1", "bat_brand": "Walk Amaron 90Ah", "bat_wm": "24", "go": "save"})
F = db.execute("SELECT * FROM battery_fit WHERE place_id=? AND voided_at='' ORDER BY id DESC LIMIT 1", (P_G,)).fetchone() or _NoRow()
OLD = db.execute("SELECT * FROM battery_fit WHERE place_id=? AND brand='Old walk battery'", (P_G,)).fetchone() or _NoRow()
ck("R5 'Battery' on the genset with 'New battery fitted': the job AND the Batteries page's own record -- fitted 09-03-2031, Walk Amaron 90Ah, "
   "24 months, Rs 4,500 (the parts), by Walk BL tech; the old battery to history (removed 09-03-2031)",
   lambda: r.status_code == 302 and F["fitted_on"] == "2031-03-09" and F["brand"] == "Walk Amaron 90Ah" and F["warranty_months"] == 24
   and F["price"] == 4500 and F["supplier"] == "Walk BL tech 2031" and OLD["removed_on"] == "2031-03-09", lambda: (r.status_code, dict(F) if F else None))
nf = db.execute("SELECT COUNT(*) FROM battery_fit").fetchone()[0]
r = own.post("/rm/log", data={"item": "b%d" % P_I, "work": ["Battery"], "who": str(pid), "parts": "", "service": "100", "mode": "cash",
                              "fw": "clinic", "go": "save"})
ck("R6 'Battery' with 'New battery fitted' unticked: the job only, no battery record", lambda: r.status_code == 302 and db.execute("SELECT COUNT(*) FROM battery_fit").fetchone()[0] == nf)
n1 = JOBS()
r = own.post("/rm/log", data={"item": "a%d" % GEN, "work": ["Battery"], "who": str(pid), "parts": "100", "service": "", "mode": "cash",
                              "fw": "clinic", "day": "2031-03-01", "newbat": "1", "go": "save"})
ck("R7 a battery older than the one on record is refused by the Batteries page's own rule -- and the job is NOT saved either (one transaction)",
   lambda: r.status_code == 200 and "Battery: A battery fitted on 09-03-2031 is already recorded here" in html(r) and JOBS() == n1
   and db.execute("SELECT COUNT(*) FROM battery_fit").fetchone()[0] == nf, lambda: (r.status_code, html(r)[html(r).find("note bad"):][:200], JOBS() - n1))
db.execute("INSERT INTO battery_fit(place_id, fitted_on, by_whom, at) VALUES(?, '2031-01-20', 'walk', 'x')", (P_X,))
db.commit()
u1 = RM.s1223_ups_fits(db) if hasattr(RM, "s1223_ups_fits") else ["(no S1223)"]
db.commit()
fl = db.execute("SELECT * FROM battery_fit WHERE place_id=? AND voided_at=''", (P_L,)).fetchone()
fn = db.execute("SELECT * FROM battery_fit WHERE place_id=? AND voided_at=''", (P_N,)).fetchone()
ck("R8 a UPS comes with its battery: the Reception UPS fitted on its purchase date 15-01-2031; the LAB UPS (no purchase date) on its B.L. "
   "statement line's date 04-02-2031 with that line's 12 months; a place that has a battery untouched; a second run records nothing",
   lambda: fn is not None and fn["fitted_on"] == "2031-01-15" and fl is not None and fl["fitted_on"] == "2031-02-04" and fl["warranty_months"] == 12
   and fl["brand"] == "came with the UPS" and db.execute("SELECT COUNT(*) FROM battery_fit WHERE place_id=?", (P_X,)).fetchone()[0] == 1
   and RM.s1223_ups_fits(db) == [], lambda: u1)
Q = html(own.get("/rm/log"))
ck("R9 the screen has '‹ Back' (the machine list -> the R&M page), the battery box, and the phone's back gesture wired",
   lambda: "id=bk class=hb>‹ Back</button>" in Q and '"home": "/rm"' in Q.replace("/scanapp", "") and "id=batbox" in Q and "popstate" in Q and "pushState" in Q)
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('rm.quick_on','on')")
db.commit()
dm = D(html(mgr.get("/rm/log")))
ck("R10 Shavez: no 'yours only' place (the home inverter), the clinic ones there", lambda: "Walk Home inverter 2031" not in [i["name"] for i in dm.get("items", [])]
   and "Walk Clinic inverter 2031" in [i["name"] for i in dm.get("items", [])])
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH + ("A2",)]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
