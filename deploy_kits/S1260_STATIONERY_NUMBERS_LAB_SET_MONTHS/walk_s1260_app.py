#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1260_app.py -- kit S1260 on the REAL scan app: the live app folder copied into a scratch folder, a fresh database the app makes
itself, MADE-UP rows only (items named 'WALK ...', no patient). The step is run as a program on that database, then the owner's pages
are read through the app. Nothing leaves the process; the scratch is removed.

    python3 -B walk_s1259_app.py --live <the app folder> --shared <the shared folder> --step <step_s1259.py> --mode kit|none|m1|m2
      kit  = the step (every check green)        none = no step (the control: C1 C3 C4 C5 C6 must go red)
      m1   = the sets issued the ordinary way (stock moved: C2 red)    m2 = a 0 count with the old counts left in place (C3 C5 red)
The verdict is the LAST line: 'FAILS <n> WALK <green>/<all>'.
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, STEP, MODE = opt("--live", "/root/assetapp"), os.path.abspath(opt("--step", "")), opt("--mode", "kit")
FILES = opt("--files")

if "--inner" not in ARGS:
    if "--step" in ARGS:
        ARGS[ARGS.index("--step") + 1] = STEP
    work = tempfile.mkdtemp(prefix="s1260app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        if FILES:
            shutil.copy(os.path.join(FILES, "stationery.py"), os.path.join(app, "stationery.py"))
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
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"), FINANCE_DB_FOR_STOCK=os.path.join(work, "fin", "finance.db"),
                   FINANCE_DB_FOR_SCANS=os.path.join(work, "fin", "none.db"), SPINE_DB_FOR_SCANS=os.path.join(work, "fin", "none2.db"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        sys.stdout.write(r.stdout)
        if "FAILS " not in r.stdout or os.environ.get("S1260_WALK_DEBUG"):
            print(r.stderr[-3000:])
            print("FAILS 99 WALK 0/0")
        sys.exit(0)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import datetime, json                                                # noqa: E402
F = sqlite3.connect(os.environ["FINANCE_DB_FOR_STOCK"])            # an empty slip book (the stationery page reads it)
F.executescript("CREATE TABLE slip(id INTEGER PRIMARY KEY, series TEXT, slip_no INTEGER, day TEXT, clinic_id TEXT DEFAULT '', state TEXT DEFAULT 'ok');"
                "CREATE TABLE slip_item(id INTEGER PRIMARY KEY, slip_id INTEGER, kind TEXT, service_id INTEGER, name TEXT DEFAULT '');"
                "CREATE TABLE xf_study(id INTEGER PRIMARY KEY, service_id INTEGER, size TEXT, films INTEGER DEFAULT 1);")
for k in list(range(20001, 20384)) + list(range(18402, 18411)):
    F.execute("INSERT INTO slip(series, slip_no, day) VALUES('opd', ?, ?)", (k, "2026-12-%02d" % (1 + k % 12)))
for k in range(1401, 1721):
    F.execute("INSERT INTO slip(series, slip_no, day) VALUES('xp', ?, ?)", (k, "2026-12-%02d" % (1 + k % 12)))
F.commit(); F.close()
RES = {}


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:300]) if (d and not ok) else ""))


import asset_register as ar                                          # noqa: E402
ST = sys.modules.get("stationery")
SJ = sys.modules.get("staff_jobs")
if SJ is None:
    try:
        import staff_jobs as SJ                                      # noqa: E402
    except Exception:                                                # noqa: BLE001
        SJ = None
ck("A0 the real app loads; stationery.py with the sets (S1215)", lambda: ST is not None and getattr(ST, "S1215_ON", False))
ST.TODAY = datetime.date(2026, 12, 13)
if SJ is not None:
    SJ.TODAY = "2026-12-13"
YM, DAY = "2026-12", "2026-12-13"
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('walk_own_s1260','Walk owner','owner','x',1)")
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('stationery.issue_on','on')")
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
c = ar.app.test_client()
with c.session_transaction() as ss:
    ss["uid"] = db.execute("SELECT id FROM users WHERE username='walk_own_s1260'").fetchone()[0]
    ss["epoch"] = epoch

# made-up items as the live list names them, each with its kind, where and reader
ids = {}
for n, w, srcs in (("OPD slip", "clinic", "opd"), ("X-ray / procedure slip", "clinic", "xp"), ("Booking slip", "lab", "lab_booking"),
                   ("Receipt book — NK", "lab", "nk_receipt"), ("Receipt book — Clinic", "clinic", "")):
    ids[n] = ST.add_item(db, n, "book", None, None, who="walk")[0]
    ST._s1214_set_meta(db, ids[n], "numbered", w, src=srcs, who="walk")
for n, q in (("WALK Register 72", 10), ("WALK Copy 72", 10)):
    ids[n] = ST.add_item(db, n, "piece", None, None, who="walk")[0]
    ST.count(db, {ids[n]: q}, who="walk")
db.execute("INSERT INTO stk_set(place, item_id, qty, by_whom, at) VALUES('reception', ?, 1, 'walk', '')", (ids["WALK Register 72"],))
db.commit()


def step(*a):
    r = subprocess.run([sys.executable, "-B", STEP, dbp] + list(a), capture_output=True, text=True, timeout=120)
    return r.stdout + r.stderr


out = step("apply")
print("  step: " + " | ".join(l for l in out.splitlines() if l.strip())[:300])
ck("N1 the data step: 12 ranges entered, a 'Physio slip' numbered item made", lambda: out.startswith("APPLIED prints=12 physio_item=new"), lambda: out)


def numrows():
    with ar.app.test_request_context("/stationery"):
        return {r["name"]: r for r in ST.s1214_model(db)["num"]}


R = numrows()
o = R.get("OPD slip", {})
ck("N2 OPD Remaining 4,391 = 17 left in the book in use + 390 of the spare 18402-18800 (9 used) + 3,984 above",
   lambda: o.get("rem") == 4391, lambda: (o.get("rem"), o.get("books")))
ck("N3 OPD's books line: the book in use, the spare, the stock above",
   lambda: o.get("books") == "20001–20400 (in use, 17 left) · 20401–24384 · 18402–18800 (spare, below the one in use, 390 left)", lambda: o.get("books"))
x = R.get("X-ray / procedure slip", {})
ck("N4 X-ray Remaining 2,080 (80 in the book in use + 2,000)", lambda: x.get("rem") == 2080 and "1401–1800 (in use, 80 left)" in (x.get("books") or ""), lambda: x)
nk, ph = R.get("Receipt book — NK", {}), R.get("Physio slip", {})
ck("N5 NK receipts: the finished books not shown, the one in use and the stock shown; Physio slip listed with its two books",
   lambda: nk.get("books") == "10201–10300 · 10301–10500" and nk.get("rem") is None and ph.get("books") == "4201–4600 · 4601–4972", lambda: (nk.get("books"), ph))
P = c.get("/stationery").get_data(as_text=True)
ck("N6 the Stationery page shows OPD's 4,391 and the books lines", lambda: ">4,391<" in P and P.count("data-books") >= 5 and "a spare, numbered below" in P)
r = c.post("/stationery/print", data={"item": ids["OPD slip"], "from_no": "15001", "to_no": "15400", "day": "2026-12-13"})
st15 = db.execute("SELECT state FROM stk_print WHERE item_id=? AND from_no=15001", (ids["OPD slip"],)).fetchone()
ck("N7 a print entered below the number in use is kept as a spare by itself; OPD Remaining +400",
   lambda: st15 is not None and st15[0] == "spare" and numrows()["OPD slip"]["rem"] == 4791, lambda: (st15 and st15[0], numrows()["OPD slip"]["rem"]))
S = c.get("/stationery/sets").get_data(as_text=True)
ck("N8 the sets page: a 'Lab (NK)' set box; the old 'no fixed set' box gone", lambda: 'id="s1215set_lab"' in S and "no fixed set" not in S)
c.post("/stationery/sets/add", data={"place": "lab", "item": ids["WALK Copy 72"], "qty": "2"})
ck("N9 the owner adds an item to the Lab's set", lambda: db.execute("SELECT qty FROM stk_set WHERE place='lab' AND removed_at=''").fetchone()[0] == 2)
c.post("/stationery/sets/issue", data={"place": "lab", "months": "3", "start": "2026-12"})
iss = db.execute("SELECT ym, moves FROM stk_set_issue WHERE place='lab' AND voided_at='' ORDER BY ym").fetchall()
ck("N10 the Lab's set for 3 months in one tap: December, January, February -- each its own row and its own issue; stock 10 -> 4",
   lambda: [i[0] for i in iss] == ["2026-12", "2027-01", "2027-02"] and all(len(json.loads(i[1])) == 1 for i in iss)
   and ST.stock_of(db, ids["WALK Copy 72"]) == 4, lambda: (iss, ST.stock_of(db, ids["WALK Copy 72"])))
S = c.get("/stationery/sets").get_data(as_text=True)
lb = S[S.find('id="s1215set_lab"'):S.find('id="s1215shelf"')]
ck("N11 the Lab box: 'December · issued 13-12-2026 · ahead to February', the ahead months listed, the next button for March",
   lambda: "December · issued 13-12-2026 · ahead to February" in lb and "Issued ahead: January" in lb and "Issue March's set (ahead)" in lb, lambda: lb[:500])
jan = (db.execute("SELECT id FROM stk_set_issue WHERE place='lab' AND ym='2027-01'").fetchone() or [0])[0]
c.post("/stationery/sets/void", data={"sid": jan})
c.post("/stationery/sets/issue", data={"place": "lab", "months": "2", "start": "2027-01"})
ck("N12 January voided on its own (stock back to 6); then 2 months from January refused whole (February is issued) -- nothing issued",
   lambda: ST.stock_of(db, ids["WALK Copy 72"]) == 6 and db.execute("SELECT COUNT(*) FROM stk_set_issue WHERE place='lab' AND voided_at=''").fetchone()[0] == 2,
   lambda: ST.stock_of(db, ids["WALK Copy 72"]))
c.post("/stationery/sets/issue", data={"place": "reception"})
c.post("/stationery/sets/issue", data={"place": "reception", "start": "2026-12"})              # a second tap from the same page
ck("N13 Reception's one tap with no months chosen: December only, as before; a second tap from the same page refused (no January ahead)",
   lambda: [r[0] for r in db.execute("SELECT ym FROM stk_set_issue WHERE place='reception' AND voided_at=''")] == ["2026-12"]
   and ST.stock_of(db, ids["WALK Register 72"]) == 9)
if MODE == "kit":
    a2, u = step("apply"), step("undo")
    ck("N14 the step again: ALREADY; undo: its 12 ranges and the Physio item gone, the spare entered by hand kept",
       lambda: a2.startswith("ALREADY") and u.startswith("UNDONE") and db.execute("SELECT COUNT(*) FROM stk_print").fetchone()[0] == 1
       and db.execute("SELECT COUNT(*) FROM stationery_item WHERE name='Physio slip'").fetchone()[0] == 0, lambda: (a2, u))
    a3 = step("apply")
    ck("N15 apply after undo works again", lambda: a3.startswith("APPLIED prints=12"), lambda: a3)
red = [k for k, ok in RES.items() if not ok]
print("REDS " + (",".join(red) or "-"))
print("FAILS %d WALK %d/%d" % (len(red), len(RES) - len(red), len(RES)))
