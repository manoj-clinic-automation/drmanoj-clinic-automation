#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1147_app.py -- S1147_SAVE_THE_DATE on the REAL scan app: the app folder and the shared folder copied into a scratch folder,
with the given renewals_one.py (TO -- or the live file for the control), on a fresh database the app makes itself.
Made-up rows only (dated 2031, made-up renewals, a made-up scanned paper, made-up files). The scratch is removed.

    python3 -B walk_s1147_app.py --live <the app folder> --shared <the shared folder> --files <folder holding the files to test> [--expect-red]
"""
import datetime, io, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES, SHARED = opt("--live", "/root/assetapp"), opt("--files"), opt("--shared", "/root/shared")
EXPECT_RED = "--expect-red" in ARGS
APP_FILES = ("renewals_one.py",)
GREEN_BOTH = ("A0", "D04", "D05", "D07")   # green on the live file too: the app loads; a bad date and a manager refused; Done and Add the paper as before

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1147app_")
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
            if "S1147" in l or "NOT mounted" in l or "Traceback" in l:
                print("  stderr: " + l[:200])
        if r.returncode not in (0, 1) or os.environ.get("S1147_WALK_DEBUG"):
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
from flask import g                                                  # noqa: E402,F401

RO = sys.modules.get("renewals_one")
RM = sys.modules.get("rm")
ck("A0 the real app loads with the renewals list and R&M mounted", lambda: RO is not None and getattr(RO, "MOUNTED", False) and RM is not None)
RO.TODAY = "2031-03-12"
T = datetime.date(2031, 3, 12)
D = lambda n: (T + datetime.timedelta(days=n)).isoformat()
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
for u, n, ro_ in (("walk_own_s1147", "Walk owner", "owner"), ("walk_mgr_s1147", "Walk manager", "manager")):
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


own, mgr = client("walk_own_s1147"), client("walk_mgr_s1147")
html = lambda r: r.get_data(as_text=True)
seed = RM.seed_vehicles(dbp) if hasattr(RM, "seed_vehicles") else ""
RO.ensure(db)
INS = RO.add_item(db, "WALK Vento insurance", "Vehicle", D(27), every_months=12, who="walk")
NOC = RO.add_item(db, "WALK Clinic fire NOC", "Clinic", D(40), every_months=12, who="walk")
db.execute("INSERT OR REPLACE INTO renewal_nag(item_id, last_nag_on) VALUES(?,?)", (INS, D(-1)))
db.commit()
it = lambda i: db.execute("SELECT * FROM renewal_item WHERE id=?", (i,)).fetchone()
nfix = lambda: db.execute("SELECT COUNT(*) FROM renewal_fix").fetchone()[0]
npap = lambda: db.execute("SELECT COUNT(*) FROM renewal_paper").fetchone()[0]
rn = html(own.get("/renewals?all=1"))
pan = lambda h, i: h.split('id="s1142x%d"' % i)[1].split("</tr>")[0] if ('id="s1142x%d"' % i) in h else ""
ck("D01 the Renewals list: each Add the paper panel has the date box highlighted and 'Save the date' beside it, the rest as before",
   lambda: all("<label class=\"s1142d s1147d\">Valid till (as on the paper)" in pan(rn, i) and "onclick=\"s1142go(this,'date')\">Save the date</button>" in pan(rn, i)
               and "Filled from the row. Change it only if the paper says another date." in pan(rn, i) and "Scan it now" in pan(rn, i) for i in (INS, NOC))
   and ('name=valid_till value="%s" required' % D(27)) in pan(rn, INS) and ".s1147d input[type=date]" in rn, lambda: pan(rn, INS)[:400])
f0, p0 = nfix(), npap()
r = own.post("/renewals/one/keep/%d" % INS, data={"how": "date", "valid_till": D(300), "back": "/rm/vehicles/vento"})
fx = db.execute("SELECT * FROM renewal_fix ORDER BY id DESC LIMIT 1").fetchone()
ck("D02 Save the date: the row's date corrected alone (kept in renewal_fix, old + new), no paper added, the row still open, its "
   "reminder cadence afresh; back to where it was opened",
   lambda: r.status_code == 302 and r.headers["Location"].endswith("/rm/vehicles/vento") and it(INS)["expires_on"] == D(300)
   and it(INS)["closed"] == 0 and nfix() == f0 + 1 and (fx["item_id"], fx["old_expiry"], fx["new_expiry"]) == (INS, D(27), D(300)) and npap() == p0
   and db.execute("SELECT COUNT(*) FROM renewal_nag WHERE item_id=?", (INS,)).fetchone()[0] == 0, lambda: (r.status_code, r.headers.get("Location"), dict(it(INS))))
r = own.post("/renewals/one/keep/%d" % NOC, data={"how": "date", "valid_till": D(40)})
ck("D03 Save the date with the same date: nothing changes, back to the list", lambda: r.status_code == 302 and it(NOC)["expires_on"] == D(40)
   and nfix() == f0 + 1 and npap() == p0, lambda: r.status_code)
b4 = (it(INS)["expires_on"], nfix(), npap())
bad = [own.post("/renewals/one/keep/%d" % INS, data={"how": "date", "valid_till": "31-02-2031"}),
       own.post("/renewals/one/keep/%d" % INS, data={"how": "date", "valid_till": "2031-02-31"})]
ck("D04 a date that is not a date is refused, nothing changes", lambda: [x.status_code for x in bad] == [400, 400] and (it(INS)["expires_on"], nfix(), npap()) == b4)
r = mgr.post("/renewals/one/keep/%d" % INS, data={"how": "date", "valid_till": D(301)})
ck("D05 a manager on a Vehicle row is refused (403), nothing changes", lambda: r.status_code == 403 and it(INS)["expires_on"] == b4[0])
vp = html(own.get("/rm/vehicles/vento"))
ck("D06 the Vento's page: the Insurance panel has the highlighted date (the corrected one) and Save the date",
   lambda: ('name=valid_till value="%s" required' % D(300)) in pan(vp, INS) and "Save the date</button>" in pan(vp, INS)
   and "s1147d" in pan(vp, INS) and ".s1147d input[type=date]" in vp, lambda: pan(vp, INS)[:300])
ck("D07 every row still has one Add the paper and one Done ✓", lambda: all(("s1142t('%d')\">Add the paper</button>" % i) in rn and ("s1130t(%d)\">Done ✓</button>" % i) in rn for i in (INS, NOC)))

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
