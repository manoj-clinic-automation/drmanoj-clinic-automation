#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1151_app.py -- S1151_FUEL_DAY_TABLE on the REAL scan app: the live app folder copied into a scratch folder with the given
rm.py (TO -- or the live one for the control), on a fresh database the app makes itself. Made-up rows only (dated 2031). Nothing leaves
the process; the scratch is removed.

    python3 -B walk_s1151_app.py --live <the app folder> --shared <the shared folder> --files <folder holding rm.py> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
# green on the live file too: the app loads, Shavez's page has no table, the rest of his page unchanged
GREEN_BOTH = ("A0", "F0", "T7", "T8")

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1151app_")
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
            if "NOT mounted" in l or "S1151" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1151_WALK_DEBUG"):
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

RM = sys.modules.get("rm")
ck("A0 the real app loads; rm.py mounted", lambda: RM is not None and RM.MOUNTED)
ck("A1 rm.py is S1151; the table placed on the Vehicles page", lambda: getattr(RM, "K9", "") == "S1151" and getattr(RM, "S1151_PLACED", False))
if RM is not None:
    RM.TODAY = datetime.date(2031, 3, 10)
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
for c, t in (("page_of", "INTEGER"), ("mixed", "INTEGER NOT NULL DEFAULT 0")):
    try:
        db.execute("ALTER TABLE bills ADD COLUMN %s %s" % (c, t))
    except sqlite3.OperationalError:
        pass
for u, n, r in (("walk_own_s1151", "Walk owner", "owner"), ("walk_mgr_s1151", "Walk manager", "manager")):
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


own, mgr = client("walk_own_s1151"), client("walk_mgr_s1151")
db.execute("INSERT INTO bills(kind, vendor, bill_no, bill_date, total_amount, status, lane, subgroup, doc_kind, challan_state, created_at, stamp_no) "
           "VALUES('Other document','Agarwal Associates','W1','2031-02-28',5593,'captured','other_doc',NULL,'challan','awaiting','2031-03-02 07:01:00','B-0368')")
db.commit()
first = RM.first_entries(dbp) if hasattr(RM, "first_entries") else ""
RM.setup_genset(db)
db.commit()
seed = RM.seed_vehicles(dbp) if hasattr(RM, "seed_vehicles") else ""
V = {r["vkey"]: r for r in db.execute("SELECT * FROM rm_vehicle")}
GA = db.execute("SELECT id, created_at FROM assets WHERE id=?", (int((db.execute("SELECT value FROM settings WHERE key='rm.genset_asset'").fetchone() or ["0"])[0] or 0),)).fetchone()
ck("F0 the genset and the five vehicles are set up (made-up)", lambda: len(V) == 5 and GA is not None, lambda: (first, seed))
SC, BK = V["scooty"]["id"], V["bike"]["id"]
for day, km in (("2031-03-02", 48), ("2031-03-03", 61), ("2031-03-05", 55)):
    db.execute("INSERT INTO rm_vreading(vehicle_id, day, km, source, by_whom, by_role, at) VALUES(?,?,?,'tracker','tracker','system','x')", (SC, day, km))
for day, mt in (("2031-02-28", 4990), ("2031-03-01", 5000), ("2031-03-02", 5034), ("2031-03-03", 5071), ("2031-03-05", 5140)):
    db.execute("INSERT INTO rm_vreading(vehicle_id, day, meter, source, by_whom, by_role, at) VALUES(?,?,?,'meter','Alisha','reception','x')", (BK, day, mt))
F1 = db.execute("INSERT INTO rm_vfuel(vehicle_id, day, rupees, slip_file, by_whom, by_role, at) VALUES(?, '2031-03-01', 200, 'p1.pdf', 'Shivani (Reception)', 'reception', 'x')", (SC,)).lastrowid
db.execute("INSERT INTO rm_vfuel(vehicle_id, day, rupees, slip_file, by_whom, by_role, at, voided_at, voided_by) VALUES(?, '2031-03-02', 999, '', 'X', 'owner', 'x', 'x', 'x')", (SC,))
db.execute("INSERT INTO rm_vfuel(vehicle_id, day, rupees, slip_file, by_whom, by_role, at) VALUES(?, '2031-03-02', 150, '', 'Shavez', 'manager', 'x')", (BK,))
G1 = db.execute("INSERT INTO rm_fuel(asset_id, asset_created_at, day, litres, rupees, tank_before, tank_after, source, slip_file, by_whom, by_role, at) "
                "VALUES(?, ?, '2031-03-02', 20, 1860, 25, 100, 'pump', 'd1.pdf', 'Shavez', 'manager', 'x')", (GA["id"], GA["created_at"] or "")).lastrowid
db.execute("INSERT INTO rm_fuel(asset_id, asset_created_at, day, litres, rupees, tank_before, tank_after, source, slip_file, by_whom, by_role, at) "
           "VALUES(?, ?, '2031-03-05', 25, 2330, 40, 100, 'pump', '', 'Alisha', 'reception', 'x')", (GA["id"], GA["created_at"] or ""))
db.commit()
P = html(own.get("/rm/vehicles?ym=2031-03"))
i0 = P.find("id=s1151")
T = P[i0:P.find("</section>", i0)] if i0 >= 0 else ""


def row(day):
    a = T.find(">%s</td>" % day)
    if a < 0:
        return ""
    s = T.rfind("<tr", 0, a)
    return T[s:T.find("</tr>", a)]


ck("T1 his Vehicles page: the table at the top, under the month, before the vehicle cards", lambda: i0 > 0 and "Fuel &amp; readings — March 2031" in T
   and i0 < P.find("Open →") and P.find("name=ym") < i0, lambda: (i0, P.find("Open →")))
r1, r2 = row("Sat 01-03"), row("Sun 02-03")
ck("T2 the day rows: 01-03 scooty Rs 200 with its slip, bike meter 5,000 (10 km); 02-03 scooty 48 km, bike Rs 150 / 5,034 / 34 km, genset 20 L Rs 1,860 25% → 100%, by Shavez",
   lambda: "Rs 200" in r1 and ("/rm/vehicles/fuel/slip/%d" % F1) in r1 and "5,000" in r1 and ">10<" in r1 and "Shivani (Reception)" in r1 and "Alisha" in r1
   and ">48<" in r2 and "Rs 150" in r2 and "5,034" in r2 and ">34<" in r2 and "20 L" in r2 and "Rs 1,860" in r2 and "25% → 100%" in r2
   and ("/rm/fuel/slip/%d" % G1) in r2 and "Shavez" in r2, lambda: (r1[:300], r2[:500]))
r4, r10 = row("Tue 04-03"), row("Mon 10-03")
ck("T3 a day with a reading missing is amber ('no mail', 'not noted'); today (10-03) is not", lambda: "#FFF4E5" in r4 and "no mail" in r4
   and "not noted" in r4 and r10 != "" and "#FFF4E5" not in r10 and "no mail" not in r10 and "not noted" not in r10, lambda: (r4[:200], r10[:200]))
ck("T4 a voided entry is left out; the month runs 01-03 to today (10 rows)", lambda: "999" not in T and T.count("<tr") == 2 + 10 + 2
   and row("Tue 11-03") == "", lambda: T.count("<tr"))
tot = T[T.find("March so far"):]
ck("T5 the totals: scooty Rs 200 . 164 km; bike Rs 150 . 150 km; genset 45 L . Rs 4,190 . 2 refills; Rs 93 per litre",
   lambda: "March so far" in T and "Rs 200" in tot and "164 km" in tot and "Rs 150" in tot and "150 km" in tot and "45 L" in tot
   and "Rs 4,190" in tot and "2 refills" in tot and "Rs 93 per litre" in tot, lambda: re.sub(r"<[^>]+>", " ", tot)[:400])
F = html(own.get("/rm/vehicles?ym=2031-02"))
ck("T6 another month: its own label ('February 2031 total') and its own days", lambda: "February 2031 total" in F and "Fuel &amp; readings — February 2031" in F
   and ">Fri 28-02</td>" in F)
M = html(mgr.get("/rm/vehicles?ym=2031-03"))
ck("T7 Shavez's Vehicles page carries no table", lambda: "Fuel &amp; readings" not in M and "Scooty" in M)
ck("T8 the rest of his page as before: the cards, the staff screen line, the side-by-side month", lambda: "Staff phone screen" in P and "— side by side" in P
   and P.count("Open →") == 5)
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
