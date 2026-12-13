#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1246_app.py -- S1246_GOTO_YOURS_ONLY on the REAL scan app: the live app folder copied into a scratch folder with the given
licences.py + staff_jobs.py (TO -- or the live ones for the control), on a fresh database the app makes itself. Made-up logins only; no
patient, no row of his. Nothing leaves the process; the scratch is removed.
    python3 -B walk_s1246_app.py --live <the app folder> --shared <the shared folder> --files <folder holding the two files> [--expect-red]
"""
import os, re, shutil, subprocess, sys, tempfile

ARGS = sys.argv[1:]
TWO = ("licences.py", "staff_jobs.py")


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("A0", "G0", "G3", "G4")                                # the app loads; every other link as before; Shavez's as today

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1246app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        for f in TWO:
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
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1246_WALK_DEBUG"):
            print(r.stderr[-3000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import sqlite3                                                       # noqa: E402
RES = {}


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:300]) if (d and not ok) else ""))


F = sqlite3.connect(os.environ["FINANCE_DB_FOR_SCANS"])
F.executescript("CREATE TABLE purchase_scan_link(id INTEGER PRIMARY KEY, asset_bill_id INTEGER, bill_id INTEGER);")
F.commit()
F.close()
import asset_register as ar                                          # noqa: E402
sd = sys.modules.get("sorting_desk")
LI, SJ = sys.modules.get("licences"), sys.modules.get("staff_jobs")
ck("A0 the real app loads; licences and staff_jobs mounted", lambda: LI is not None and LI.MOUNTED and SJ is not None and SJ.MOUNTED)
db = sqlite3.connect(os.environ["ASSETS_DB"], timeout=20)
db.row_factory = sqlite3.Row
for u, n, r in (("walk_own_s1246", "Walk owner", "owner"), ("walk_mgr_s1246", "Walk manager", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, n, r))
db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('lic.on', 'on')")       # Shavez's switch ON, so his link is drawn
db.commit()


def groups(uname):
    with ar.app.test_request_context("/"):
        u = db.execute("SELECT * FROM users WHERE username=?", (uname,)).fetchone()
        _p, _t, gs = sd._s838_parts(u)
    return [(t.strip(), [x[1] for x in rs]) for t, rs in gs]


def where(gs, label):
    return [t for t, xs in gs for x in xs if x == label]


try:
    O, M = groups("walk_own_s1246"), groups("walk_mgr_s1246")
except Exception as ex:                                              # noqa: BLE001
    O, M = [], []
    print("  groups not drawn: %r" % ex)
ck("G1 yours: 'Licences & agreements' once, in 5 · Yours only", lambda: where(O, "Licences & agreements") == ["5 · Yours only"], lambda: O)
ck("G2 yours: 'Sukhveer's jobs' once, in 5 · Yours only", lambda: where(O, "Sukhveer's jobs") == ["5 · Yours only"], lambda: O)
MOVED = ("Licences & agreements", "Sukhveer's jobs")
ck("G0 every other link where it was: group 4's own links, and 5 · Yours only opening with its own (Admin, Switches)",
   lambda: [x for x in dict(O).get("4 · Dealers & staff", []) if x not in MOVED]
   and [x for x in dict(O).get("5 · Yours only", []) if x not in MOVED][:1] == dict(O).get("5 · Yours only", [])[:1]
   and dict(O).get("5 · Yours only", [])[:1] and dict(O)["5 · Yours only"][0] not in MOVED, lambda: O)
ck("G3 Shavez (switch ON): his 'Licences & agreements' where it was, in group 4 -- never under 'Yours only'; no 'Sukhveer's jobs'",
   lambda: where(M, "Licences & agreements") and all(not t.startswith("5") for t in where(M, "Licences & agreements")) and not where(M, "Sukhveer's jobs"),
   lambda: M)
c = ar.app.test_client()
with c.session_transaction() as ss:
    ss["uid"] = db.execute("SELECT id FROM users WHERE username='walk_own_s1246'").fetchone()[0]
    ss["epoch"] = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
h = c.get("/").get_data(as_text=True)
ck("G4 your home draws with the panel; both pages still open", lambda: c.get("/").status_code == 200 and c.get("/licences").status_code == 200
   and c.get("/staff-jobs").status_code == 200)
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
