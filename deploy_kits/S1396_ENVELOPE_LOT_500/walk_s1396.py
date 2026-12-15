#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1396.py -- kit S1396 (from S1364's walk) on the REAL scan app: the live app folder copied into a scratch folder, a fresh database the app makes
itself, a made-up slip book (no patient), made-up X-ray envelope items. The envelopes' use, the demand order, the envelopes door and
the console are read through the app. Nothing leaves the process; the scratch is removed.

    python3 -B walk_s1396.py --live <the app folder> --shared <the shared folder> --files <folder with stationery.py + xray_order.py> --mode kit|control
      kit     = every check green
      control = the live files (5747310e, c45b88b2): E2-E4, E7-E9 red
The verdict is the LAST line: 'FAILS <n> WALK <green>/<all>'.
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, MODE, FILES = opt("--live", "/root/assetapp"), opt("--mode", "kit"), opt("--files")

if FILES and "--inner" not in ARGS:
    FILES = os.path.abspath(FILES)
    ARGS[ARGS.index("--files") + 1] = FILES
if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1396app_")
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
        if "FAILS " not in r.stdout or os.environ.get("S1396_WALK_DEBUG"):
            print(r.stderr[-3000:])
            print("FAILS 99 WALK 0/0")
        sys.exit(0)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import datetime                                                       # noqa: E402
F = sqlite3.connect(os.environ["FINANCE_DB_FOR_STOCK"])            # a made-up slip book and film sizes
F.executescript("CREATE TABLE slip(id INTEGER PRIMARY KEY, series TEXT, slip_no INTEGER, day TEXT, clinic_id TEXT DEFAULT '', state TEXT DEFAULT 'ok');"
                "CREATE TABLE slip_item(id INTEGER PRIMARY KEY, slip_id INTEGER, kind TEXT, service_id INTEGER, name TEXT DEFAULT '');"
                "CREATE TABLE xf_study(id INTEGER PRIMARY KEY, service_id INTEGER, size TEXT, films INTEGER DEFAULT 1);"
                "CREATE TABLE physio_session(id INTEGER PRIMARY KEY, course_id INTEGER, day TEXT, slip_no INTEGER, amount_p INTEGER DEFAULT 0, voided_at TEXT DEFAULT '');")
F.executemany("INSERT INTO xf_study(service_id, size) VALUES(?,?)", ((1, "8x10"), (2, "11x14"), (3, "")))
no = 30000


def slip(day, svcs):
    global no
    no += 1
    sid = F.execute("INSERT INTO slip(series, slip_no, day) VALUES('xp', ?, ?)", (no, day)).lastrowid
    for s in svcs:
        F.execute("INSERT INTO slip_item(slip_id, kind, service_id) VALUES(?, 'xray', ?)", (sid, s))


for k in range(60):
    slip("2026-12-%02d" % (1 + k % 14), (1, 1) if k % 3 == 0 else (1,))   # 60 patients, all 8x10 (20 with two 8x10 studies)
for k in range(10):
    slip("2026-12-%02d" % (1 + k), (1, 2))                            # 10 patients with both sizes -> large
for k in range(5):
    slip("2026-12-%02d" % (2 + k), (2,))                              # 5 patients 11x14 only
for k in range(3):
    slip("2026-12-%02d" % (3 + k), (3,))                              # 3 with the size not set
slip("2026-10-01", (2,))                                              # out of the 30 days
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
ck("A0 the real app loads; stationery.py mounted", lambda: ST is not None and getattr(ST, "S1260_ON", False))
ST.TODAY = datetime.date(2026, 12, 15)
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
for u, role in (("walk_own_s1396", "owner"), ("walk_mgr_s1396", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, u, role))
for k, v in (("stationery.issue_on", "on"), ("stationery.many", "on"), ("stationery.page_on", "on"), ("stationery.order_on", "on"),
             ("stationery.one_page", "on"), ("stationery.one_page_staff", "on")):
    db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (k, v))
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(u):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (u,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


C, M = client("walk_own_s1396"), client("walk_mgr_s1396")
ids = {}
for n, src, q in (("X-ray envelope small (8x10)", "env_small", 40), ("X-ray envelope large (11x14)", "env_large", 100)):
    ids[n] = ST.add_item(db, n, "piece", None, None, who="walk")[0]
    ST._s1214_set_meta(db, ids[n], "counted", "xray", src=src, who="walk")
    ST.count(db, {ids[n]: q}, who="walk")
db.commit()
SM, LG = ids["X-ray envelope small (8x10)"], ids["X-ray envelope large (11x14)"]
xs = ST.s1214_xrays("2026-11-15")
ck("E1 the X-ray records: one envelope per patient -- small 60, large 15 (10 of them with both sizes), size not set 3",
   lambda: xs == {"8x10": 60, "11x14": 15, "": 3}, lambda: xs)
r = M.get("/stationery/api/envelopes")
j = r.get_json(silent=True) or {}
e = j.get("envelopes") or {}
ck("E2 the envelopes door (Shavez): small 40 left, 60 in 30 days, about 20 days -> low; large 100 left, 15 in 30 days -> not low; a lot = 500",
   lambda: r.status_code == 200 and e["small"]["left"] == 40 and e["small"]["per30"] == 60 and e["small"]["days"] == 20 and e["small"]["low"]
   and e["large"]["left"] == 100 and e["large"]["per30"] == 15 and not e["large"]["low"]
   and e["small"]["print"] == 500 and e["large"]["print"] == 500, lambda: (r.status_code, j))
so, O = (lambda rr: (rr.status_code, rr.get_data(as_text=True)))(C.get("/stationery/order"))
ck("E3 the demand order: the small envelope ticked with 500 (a lot); the large one not suggested",
   lambda: so == 200 and ('name="q%d" value="500"' % SM) in O and ('name="q%d" value=""' % LG) in O, lambda: (so, re.findall(r'name="q(\d+)" value="([^"]*)"', O)))
cl = [x["text"] for x in (C.get("/stationery/api/console").get_json(silent=True) or {}).get("lines", [])]
ck("E4 his console: 'X-ray envelopes small: 40 left, about 20 days — 500 to print on the stationery order'; none for large",
   lambda: any("X-ray envelopes small: 40 left, about 20 days" in x and "500 to print" in x for x in cl) and not any("envelopes large" in x for x in cl), lambda: cl)
sp, P = (lambda rr: (rr.status_code, rr.get_data(as_text=True)))(C.get("/stationery"))
ck("E5 the stationery page opens (200) and the old page too", lambda: sp == 200 and C.get("/stationery?view=old").status_code == 200)
S2, Q = (lambda rr: (rr.status_code, rr.get_data(as_text=True)))(M.get("/stationery/diya"))
ck("E7 his page: 'printed 500 at a time' for both envelopes, the + step 500, no 250 of them left", lambda: "id=s1371" in P and P.count("printed 500 at a time") == 2
   and len(re.findall(r'"step": ?500', P)) == 2 and "printed 250" not in P, lambda: (P.count("printed 500 at a time"), re.findall(r'"step": ?\d+', P)))
ck("E8 Shavez's page: 'ek baar mein 500 chhapte hain', the + step 500", lambda: S2 == 200 and "id=s1371" in Q and Q.count("ek baar mein 500 chhapte hain") == 2
   and len(re.findall(r'"step": ?500', Q)) == 2, lambda: (S2, Q.count("ek baar mein 500"), re.findall(r'"step": ?\d+', Q)))
XO = open(os.path.join(FILES, "xray_order.py"), encoding="utf-8").read()
ck("E9 xray_order.py parses; its sentence says 500, the film order itself untouched (1 box)", lambda: compile(XO, "xray_order.py", "exec") and "Envelopes: 500 of a size" in XO
   and "250 of a size" not in XO and "<b>1 box</b> per size" in XO)
swm = sys.modules.get("switches")
ck("E6 his Switches card lists 'Automatic X-ray film orders' (OFF by default)", lambda: swm is not None and any(x[0] == "xray.auto_order" and x[4] == "off" for x in swm.REGISTRY))
red = [k for k, ok in RES.items() if not ok]
print("REDS " + (",".join(red) or "-"))
print("FAILS %d WALK %d/%d" % (len(red), len(RES) - len(red), len(RES)))
