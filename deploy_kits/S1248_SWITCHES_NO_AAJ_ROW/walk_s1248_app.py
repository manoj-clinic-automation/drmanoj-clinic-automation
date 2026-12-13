#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1248_app.py -- S1248_SWITCHES_NO_AAJ_ROW (S1247's walk; A1 and K2 as S1248 has them) on the REAL scan app: the live app folder copied into a scratch folder with the given
scanapp_home.py + switches.py (TO -- or the live scanapp_home.py and no switches.py for the control), on a fresh database the app makes
itself, plus ONE made-up module naming a made-up switch (walkmade.on) to prove the net. A made-up finance.db holds only mj_setting.
Made-up logins; no patient, no row of his. Nothing leaves the process; the scratch is removed.
    python3 -B walk_s1247_app.py --live <the app folder> --shared <the shared folder> --files <folder holding the TO files> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
TWO = ("switches.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("A0", "K1", "K3", "K4", "K5", "K6", "K7", "K8", "K9", "K10")                                # the app; an old switch still taps; a manager refused; a bad key refused

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1248app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        for f in TWO:
            if os.path.exists(os.path.join(FILES, f)):
                shutil.copy(os.path.join(FILES, f), os.path.join(app, f))
            elif os.path.exists(os.path.join(app, f)):
                os.remove(os.path.join(app, f))                      # the control: the file absent, as on the box today
        open(os.path.join(app, "walkmade_s1247.py"), "w").write('WALKMADE = "walkmade.on"   # a made-up later kit that forgot to register\n')
        SHARED = opt("--shared")
        if SHARED:
            shutil.copytree(SHARED, os.path.join(work, "shared"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__"))
        for d in ("uploads", "key", "fin"):
            os.makedirs(os.path.join(work, d))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        f = sqlite3.connect(os.path.join(work, "fin", "finance.db"))
        f.executescript("CREATE TABLE purchase_scan_link(id INTEGER PRIMARY KEY, asset_bill_id INTEGER, bill_id INTEGER);"
                        "CREATE TABLE mj_setting(id INTEGER PRIMARY KEY, key TEXT NOT NULL, value TEXT NOT NULL, set_at TEXT NOT NULL, set_by TEXT NOT NULL);"
                        "INSERT INTO mj_setting(key, value, set_at, set_by) VALUES('gaadiyan.on', '1', '2030-01-01 09:00:00', 'walk');")
        f.commit()
        f.close()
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
            if "NOT mounted" in l or "S1247" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1247_WALK_DEBUG"):
            print(r.stderr[-3000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
RES = {}
BODY_NAMES = []


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:300]) if (d and not ok) else ""))


import asset_register as ar                                          # noqa: E402
SW = sys.modules.get("switches")
ck("A0 the real app loads", lambda: sys.modules.get("scanapp_home") is not None and sys.modules.get("sorting_desk") is not None)
db = sqlite3.connect(os.environ["ASSETS_DB"], timeout=20)
db.row_factory = sqlite3.Row
for u, n, r in (("walk_own_s1247", "Walk owner", "owner"), ("walk_mgr_s1247", "Walk manager", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, n, r))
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


def val(k):
    r = db.execute("SELECT value FROM settings WHERE key=?", (k,)).fetchone()
    return r[0] if r else None


own, mgr = client("walk_own_s1247"), client("walk_mgr_s1247")
LABELS = ("Smart scanner", "Reception buttons", "Recent scans on the home page", "Message me when reading stops", "Sorting desk for Shavez",
          "Yuvika slips on the desk", "Credit notes on the desk", "Go to menu for Shavez", "Stationery diya for managers",
          "Stationery: many items on one screen", "Kal ke procedures for Shavez", "Machine pages for Shavez", "Batteries for Shavez",
          "Repair & maintenance for Shavez", "Quick service log for Shavez", "Genset diesel for Shavez", "Vehicle readings for staff",
          "Computers & statements for Shavez", "Licences & agreements for Shavez", "Sukhveer's jobs")
BODY_NAMES = ["A1", "K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8", "K9", "K10"]


def card_of(h):
    i = h.find('id=s551switches')
    return T(h[i:i + 40000]) if i >= 0 else ""


def body():
    ck("A1 switches.py S1247 mounted from scanapp_home.py; the net found the made-up module's switch",
       lambda: SW is not None and SW.MOUNTED and SW.VERSION == "S1247" and getattr(SW, "FIX", "") == "S1248" and SW.NET.get("walkmade.on") == "walkmade_s1247.py")
    m = card_of(own.get("/desk/month").get_data(as_text=True))
    ck("K1 The month page's card: every switch of the scan app, by area, each with what it does",
       lambda: "Switches — every on / off in one place" in m and all(l in m for l in LABELS)
       and all(a in m.upper() for a in ("SCANNING & PAPERS", "SORTING DESK", "STOCK & PROCEDURE ROOM", "MACHINES, VEHICLES & REPAIRS", "LICENCES & STAFF JOBS"))
       and "Shavez sees the Licences page" in m, lambda: m[:500])
    ck("K2 the finance app's two, read only with their page: Darpan's card ON (the made-up finance copy), Sukhveer's list line",
       lambda: "Darpan's vehicles card" in m and "IN THE FINANCE APP" in m.upper() and "Sukhveer's morning-list line" not in m and "aaj?as=sukhveer" not in own.get("/desk/month").get_data(as_text=True)
       and "/finance/monthjobs/gaadiyan" in own.get("/desk/month").get_data(as_text=True)
       and re.search(r"Darpan's vehicles card.{0,160}ON", m) is not None, lambda: m[-600:])
    ck("K3 the net: a switch a later kit forgot to register is listed under 'Found, not yet described', with its file",
       lambda: "FOUND, NOT YET DESCRIBED" in m.upper() and "walkmade.on" in m and "walkmade_s1247.py" in m)
    r = own.post("/desk/switch", data={"key": "desk.on", "on": "1", "back": "/desk/month"})
    ck("K4 an old switch still taps (Sorting desk for Shavez ON)", lambda: r.status_code in (301, 302) and val("desk.on") == "on")
    r = own.post("/desk/switch", data={"key": "sj.on", "on": "1", "back": "/desk/month"})
    ck("K5 a new one taps from here: Sukhveer's jobs ON, and its start line written (sj.since), as on its own page",
       lambda: r.status_code in (301, 302) and val("sj.on") == "on" and re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d", val("sj.since") or "")
       and "On for Sukhveer" in T(own.get("/staff-jobs").get_data(as_text=True)))
    ck("K6 a manager: no card on The month, and the tap refused", lambda: "s551switches" not in mgr.get("/desk/month").get_data(as_text=True)
       and mgr.post("/desk/switch", data={"key": "lic.on", "on": "1"}).status_code == 403 and val("lic.on") != "on")
    ck("K7 a key that is not a switch: refused, nothing written", lambda: own.post("/desk/switch", data={"key": "stamp_seq", "on": "1"}).status_code == 400
       and own.post("/desk/switch", data={"key": "read.sarvam", "on": "1"}).status_code == 400)
    own.post("/desk/switch", data={"key": "lic.on", "on": "1", "back": "/desk/month"})
    own.post("/desk/switch", data={"key": "walkmade.on", "on": "1", "back": "/desk/month"})
    m2 = card_of(own.get("/desk/month").get_data(as_text=True))
    ck("K8 Licences for Shavez and the found switch tap from here; the card shows them ON",
       lambda: val("lic.on") == "on" and val("walkmade.on") == "on" and re.search(r"Licences & agreements for Shavez.{0,140}ON", m2) is not None)
    ck("K9 'Message me when reading stops' shows ON while unset (its own default is on)",
       lambda: val("reader_watch.on") is None and re.search(r"Message me when reading stops.{0,120}ON", m2) is not None)
    h = own.get("/").get_data(as_text=True)
    ck("K10 the front page carries the same card", lambda: "Switches — every on / off in one place" in card_of(h) and "Sukhveer's jobs" in card_of(h))


try:
    body()
except Exception as _ex:                                             # noqa: BLE001
    print("  body stopped: %r" % _ex)
    for _n in BODY_NAMES:
        if _n not in RES:
            RES[_n] = False
            print("RED   %s (not reached)" % _n)
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
