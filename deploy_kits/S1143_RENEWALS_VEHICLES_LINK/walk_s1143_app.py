#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1143_app.py -- S1143_RENEWALS_VEHICLES_LINK on the REAL scan app: the app folder and the shared folder copied into a scratch folder,
with the given renewals_one.py (TO -- or the live file for the control), on a fresh database the app makes itself.
Made-up rows only (dated 2031, made-up renewals, a made-up scanned paper, made-up files). The scratch is removed.

    python3 -B walk_s1143_app.py --live <the app folder> --shared <the shared folder> --files <folder holding the files to test> [--expect-red]
"""
import datetime, io, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES, SHARED = opt("--live", "/root/assetapp"), opt("--files"), opt("--shared", "/root/shared")
EXPECT_RED = "--expect-red" in ARGS
APP_FILES = ("renewals_one.py",)
GREEN_BOTH = ("A0", "L02", "L03", "L04")   # green on the live file too: the app loads; the Vehicles page opens; a manager sees no vehicles; the list as before

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1143app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        for f in APP_FILES:
            p = os.path.join(FILES, f)
            if os.path.isfile(p):
                shutil.copy(p, os.path.join(app, f))
        shutil.copytree(SHARED, os.path.join(work, "shared"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__", "*.bak_*"))
        for d in ("uploads", "key"):
            os.makedirs(os.path.join(work, d))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        fin, spn = os.path.join(work, "finance.db"), os.path.join(work, "spine.db")
        for p_ in (fin, spn):
            sqlite3.connect(p_).close()
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=os.path.join(work, "shared"),
                   SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_DB_FOR_SCANS=fin, SPINE_DB_FOR_SCANS=spn,
                   FINANCE_RENEWALS_STATE=os.path.join(work, "renewals_state.json"),
                   READER_WATCH_STATE=os.path.join(work, "rw_state.json"), READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"),
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        env["FINANCE_RENEWALS_TOKEN"] = "made-up-walk-token"
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        sys.stdout.write(r.stdout)
        for l in r.stderr.splitlines():
            if "S1143" in l or "NOT mounted" in l or "Traceback" in l:
                print("  stderr: " + l[:200])
        if r.returncode not in (0, 1) or os.environ.get("S1143_WALK_DEBUG"):
            print(r.stderr[-3000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)
# ------------------------------------------------------------------------------------------------ inside the scratch process
APPD = ARGS[ARGS.index("--inner") + 1]
WORK = ARGS[ARGS.index("--inner") + 2]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]   # never the kit's own copies
sys.path.insert(0, APPD)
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
from flask import g                                                  # noqa: E402

RO = sys.modules.get("renewals_one")
RM = sys.modules.get("rm")
ck("A0 the real app loads with the renewals list and R&M mounted", lambda: RO is not None and getattr(RO, "MOUNTED", False) and RM is not None)
RO.TODAY = "2031-03-12"
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
for u, n, ro_ in (("walk_own_s1143", "Walk owner", "owner"), ("walk_mgr_s1143", "Walk manager", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, n, ro_))
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('rm.on','on')")
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(uname):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


own, mgr = client("walk_own_s1143"), client("walk_mgr_s1143")
html = lambda r: r.get_data(as_text=True)
seed = RM.seed_vehicles(dbp) if hasattr(RM, "seed_vehicles") else ""
RO.ensure(db)
A = RO.add_item(db, "WALK Vento insurance", "Vehicle", "2031-04-01", every_months=12, who="walk")
B = RO.add_item(db, "WALK Clinic fire NOC", "Clinic", "2031-04-20", every_months=12, who="walk")
db.commit()
ro = own.get("/renewals?all=1")
rn = html(ro)
ck("L01 the owner's Renewals list opens with ONE 'Vehicles ›' link to the Vehicles page, above the list",
   lambda: ro.status_code == 200 and rn.count("id=s1143v") == 1 and re.search(r'id=s1143v[^>]*><a class="btn small" href="[^"]*/rm/vehicles" style="font-weight:600">Vehicles ›</a>', rn)
   and rn.index("id=s1143v") < rn.index("id=s890list"), lambda: rn[:300])
ck("L02 the Vehicles page opens for the owner", lambda: own.get("/rm/vehicles").status_code == 200)
mr = mgr.get("/renewals?all=1")
ck("L03 a manager's Renewals list: no Vehicles link, no vehicle row", lambda: mr.status_code == 200 and "s1143v" not in html(mr) and "WALK Vento" not in html(mr))
ck("L04 the rest of the list as before: both rows, each with Add the paper and Done ✓ (S1142, S1130)",
   lambda: all(("s1130t(%d)" % i) in rn and ("s1142t('%d')" % i) in rn for i in (A, B)))
with ar.app.test_request_context("/renewals"):
    g.user = {"role": "owner", "display_name": "Walk owner", "username": "walk_own_s1143", "id": 0}
    _u = RO.AR.url_for

    def _no_rm(e, **k):
        if e == "s1120_vehicles":
            raise RuntimeError("R&M not mounted")
        return _u(e, **k)
    RO.AR.url_for = _no_rm
    try:
        no_rm = str(RO.section_top(True))
    finally:
        RO.AR.url_for = _u
ck("L05 with R&M absent the list is drawn without the link (never a broken page)",
   lambda: "s1143v" not in no_rm and "id=s890list" in no_rm and hasattr(RO, "_s1143_top_was"), lambda: no_rm[:200])

reds = [k for k, v in RES.items() if not v]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    red_must = [k for k in must if not RES[k]]
    both_bad = [k for k in GREEN_BOTH if k in RES and not RES[k]]
    if len(red_must) == len(must) and must and not both_bad:
        print("CONTROL: %d went red as they must" % len(red_must))
        sys.exit(0)
    print("CONTROL FAILED: red %s of %s, green-both red %s" % (red_must, must, both_bad))
    sys.exit(1)
print("WALK: %d green, %d red" % (len(RES) - len(reds), len(reds)))
sys.exit(0 if not reds else 1)
