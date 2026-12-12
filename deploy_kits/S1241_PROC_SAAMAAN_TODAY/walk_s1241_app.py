#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1241_app.py -- S1241_PROC_SAAMAAN_TODAY on the REAL scan app: the live app folder copied into a scratch folder with the given
procroom.py (TO -- or the live one for the control), on a fresh database the app makes itself and a MADE-UP slip book (finance.db: Docterz's
day report arrived for today and yesterday; slips with and without a Docterz procedure line; made-up IDs, no patient). Nothing leaves the
process; the scratch is removed.

    python3 -B walk_s1241_app.py --live <the app folder> --shared <the shared folder> --files <folder holding procroom.py> [--expect-red] [--js]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
ONE = ("procroom.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("A0", "Y1")                                            # green on the live file too: the app; an earlier day keeps the Docterz rule

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1241app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        for f in ONE:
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
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"), FINANCE_DB_FOR_STOCK=os.path.join(work, "fin", "finance.db"),
                   FINANCE_DB_FOR_SCANS=os.path.join(work, "fin", "finance.db"), SPINE_DB_FOR_SCANS=os.path.join(work, "fin", "none2.db"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        for l in r.stderr.splitlines():
            if "NOT mounted" in l or "S1241" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1241_WALK_DEBUG"):
            print(r.stderr[-4000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
WORK = ARGS[ARGS.index("--inner") + 2]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import datetime, json, urllib.parse                                  # noqa: E401,E402
RES = {}


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:400]) if (d and not ok) else ""))


TODAY = datetime.date.today().isoformat()
YDAY = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
F = sqlite3.connect(os.environ["FINANCE_DB_FOR_SCANS"])
F.executescript("""CREATE TABLE purchase_scan_link(id INTEGER PRIMARY KEY, asset_bill_id INTEGER, bill_id INTEGER);
CREATE TABLE clinic_day_revenue(business_date TEXT);
CREATE TABLE clinic_day_line(business_date TEXT, section TEXT, clinic_id TEXT, patient TEXT);
CREATE TABLE slip(id INTEGER PRIMARY KEY, series TEXT, day TEXT, state TEXT, slip_no INTEGER, clinic_id TEXT, no_id_name TEXT);
CREATE TABLE slip_item(id INTEGER PRIMARY KEY, slip_id INTEGER, kind TEXT, service_id INTEGER, name TEXT, side TEXT, sort INTEGER);
CREATE TABLE owner_service(id INTEGER PRIMARY KEY, name TEXT, grp TEXT);
CREATE TABLE owner_service_item(id INTEGER PRIMARY KEY, service_id INTEGER, item TEXT, qty REAL, unit TEXT, ask TEXT, sizes TEXT);
INSERT INTO owner_service(id, name, grp) VALUES(7, 'Made-up fibre slab', 'cast');""")
for d in (TODAY, YDAY):
    F.execute("INSERT INTO clinic_day_revenue(business_date) VALUES(?)", (d,))
for sid, no, day, cid, docterz in ((911, 71, TODAY, "WALKID71", False), (912, 72, TODAY, "WALKID72", True),
                                   (913, 65, YDAY, "WALKID65", False), (914, 66, YDAY, "WALKID66", False)):
    F.execute("INSERT INTO slip(id, series, day, state, slip_no, clinic_id, no_id_name) VALUES(?, 'xp', ?, 'ok', ?, ?, 'Made-up')", (sid, day, no, cid))
    F.execute("INSERT INTO slip_item(slip_id, kind, service_id, name, side, sort) VALUES(?, 'proc', 7, 'Made-up fibre slab', 'R', 1)", (sid,))
    if docterz:
        F.execute("INSERT INTO clinic_day_line(business_date, section, clinic_id, patient) VALUES(?, 'proc', ?, 'Made-up')", (day, cid))
F.commit()
F.close()
import asset_register as ar                                          # noqa: E402
PR = sys.modules.get("procroom")
ck("A0 the real app loads; procroom.py mounted", lambda: PR is not None and PR.MOUNTED)
db = sqlite3.connect(os.environ["ASSETS_DB"], timeout=20)
db.row_factory = sqlite3.Row
for u, n, r in (("walk_own_s1241", "Walk owner", "owner"), ("walk_mgr_s1241", "Walk manager", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, n, r))
db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('proc.morning', 'on')")
db.execute("INSERT INTO proc_use_slip(slip_ref, slip_no, day, procs, grp, by_whom, at) VALUES('xp:914', 66, ?, 'Made-up fibre slab', 'cast', 'walk', ?)", (YDAY, YDAY + " 19:00:00"))
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(uname):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


def T(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)).replace("&amp;", "&").replace("&#39;", "'")


own, mgr = client("walk_own_s1241"), client("walk_mgr_s1241")
J = mgr.get("/procroom/morning/api/day?day=%s" % TODAY).get_json(silent=True) or {}
ck("D1 the desk's door TODAY: slip 71 (Docterz has no procedure line) is 'todo' beside 72 -- todo_n 2", lambda: J.get("slips") == {"911": "todo", "912": "todo"} and J.get("todo_n") == 2, lambda: J)
H = mgr.get("/procroom/morning?day=%s&slip=911&back=%s" % (TODAY, urllib.parse.quote("/finance/slips/desk?day=" + TODAY))).get_data(as_text=True)
ck("S1 'Saamaan' opens slip 71 alone today (not 'nahi mili')", lambda: "Saamaan — slip 71" in H and 'value="xp:911"' in H, lambda: T(H)[:400])
r = mgr.post("/procroom/morning/save", data={"day": TODAY, "refs": "xp:911", "only": "71", "back": "/finance/slips/desk?day=" + TODAY})
J2 = mgr.get("/procroom/morning/api/day?day=%s" % TODAY).get_json(silent=True) or {}
ck("S2 its Save writes slip 71; the door then says 'filled'", lambda: db.execute("SELECT COUNT(*) FROM proc_use_slip WHERE slip_ref='xp:911' AND voided_at=''").fetchone()[0] == 1
   and J2.get("slips", {}).get("911") == "filled", lambda: J2)
Y = T(own.get("/procroom/morning?day=%s" % YDAY).get_data(as_text=True))
i65 = Y.find("Slip 65")
ck("Y1 an EARLIER day keeps the Docterz rule: yesterday's slip 65, not saved and not in Docterz, stays 'nahi hua'", lambda: i65 >= 0 and "nahi hua" in Y[i65:i65 + 160], lambda: Y[:600])
i66 = Y.find("Slip 66")
ck("Y2 a slip whose saamaan is SAVED is never hidden: yesterday's 66 shows as saved", lambda: i66 >= 0 and "nahi hua" not in Y[i66:i66 + 160] and "Save ho chuka" in Y[i66:i66 + 300], lambda: Y[i66:i66 + 300] if i66 >= 0 else Y[:600])
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
