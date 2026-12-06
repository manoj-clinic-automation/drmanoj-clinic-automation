#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1131_app.py -- S1131_VEHICLE_PAPERS on the REAL scan app: the live app folder copied into a scratch folder with the given rm.py + renewals_one.py
(TO -- or the live one for the control), on a fresh database the app makes itself. Made-up rows only (dated 2031, made-up endings,
a made-up scanned paper and made-up files). Nothing leaves the process; the scratch is removed.

    python3 -B walk_s1131_app.py --live <the app folder> --shared <the shared folder> --files <folder holding rm.py + renewals_one.py> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py", "renewals_one.py")


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("A0", "V2", "V4")   # the app loads; a kept paper opens; the Vehicles list -- the same on the live files

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1131app_")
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
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"), FINANCE_RENEWALS_TOKEN="PUT-THE-TOKEN-HERE")
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        for l in r.stderr.splitlines():                              # notes first: the verdict stays the LAST line (the installer reads it)
            if "NOT mounted" in l or "S1131" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1131_WALK_DEBUG"):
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
import json                                                          # noqa: E402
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

RM, RO = sys.modules.get("rm"), sys.modules.get("renewals_one")
ck("A0 the real app loads; rm.py and renewals_one.py mounted", lambda: RM is not None and RM.MOUNTED and RO is not None and RO.MOUNTED)
RO.TODAY = "2031-03-12"
RM.TODAY = datetime.date(2031, 3, 12)
T = datetime.date(2031, 3, 12)
D = lambda n: (T + datetime.timedelta(days=n)).isoformat()
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('walk_own_s1131','Walk owner','owner','x',1)")
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('rm.on','on')")
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
own = ar.app.test_client()
with own.session_transaction() as ss:
    ss["uid"] = db.execute("SELECT id FROM users WHERE username='walk_own_s1131'").fetchone()[0]
    ss["epoch"] = epoch
html = lambda r: r.get_data(as_text=True)
seed = RM.seed_vehicles(dbp) if hasattr(RM, "seed_vehicles") else ""
RO.ensure(db)
ins = RO.add_item(db, "WALK Honda Aviator insurance", "Vehicle", D(44), every_months=12, who="walk")
puc = RO.add_item(db, "WALK Aviator PUC", "Vehicle", D(5), every_months=6, who="walk")
db.commit()
PDF = b"%PDF-1.4\n% made-up walk paper\n%%EOF\n"
r = own.post("/renewals/one/done/%d" % ins, data={"how": "renewed", "new_expiry": D(44 + 365), "paper": "file",
                                                  "file": (io.BytesIO(PDF), "policy.pdf")}, content_type="multipart/form-data")
new = db.execute("SELECT id FROM renewal_item WHERE what='WALK Honda Aviator insurance' AND closed=0").fetchone()
pap = db.execute("SELECT id FROM renewal_paper WHERE item_id=?", (new[0] if new else 0,)).fetchone()
sc = html(own.get("/rm/vehicles/scooty"))
row = lambda word: (re.search(r"<td>%s</td>.*?</tr>" % word, sc, re.S) or re.search("x^", "")) and re.search(r"<td>%s</td>.*?</tr>" % word, sc, re.S).group(0)
ri, rp, rr = row("Insurance") or "", row("PUC certificate") or "", row("RC") or ""
ck("V1 the scooty's page: Insurance 'Open' (its kept paper) and Done ✓ opening its row; PUC 'not on file' and Done ✓ to its row; "
   "RC (no row) 'Renewals ›'; the note says so", lambda: r.status_code == 302 and new is not None and pap is not None
   and ("/renewals/one/paperfile/%d" % pap[0]) in ri and ">Open</a>" in ri and ri.count("Done ✓") == 1 and ri.endswith("#s1130x%d\" style=\"font-weight:600\">Done ✓</a></td></tr>" % new[0])
   and "not on file" in rp and ("#s1130x%d" % puc) in rp and "Renewals ›" in rr and "not on file yet" not in sc
   and "“Done ✓” opens that row on the Renewals list" in sc, lambda: (r.status_code, ri[-260:], rp[-160:], rr[-120:]))
ck("V2 the kept paper opens for the owner", lambda: pap is not None and own.get("/renewals/one/paperfile/%d" % pap[0]).data == PDF)
rn = html(own.get("/renewals?all=1"))
ck("V3 the Renewals page unfolds the row a link names (#s1130x<id>) and holds that row", lambda: "document.addEventListener('DOMContentLoaded',function(){var h=location.hash||'';if(!/^#s1130x\\d+$/.test(h)){return;}var e=document.getElementById(h.slice(1));if(e){e.hidden=false;e.scrollIntoView({block:'center'});}});" in rn
   and ('id="s1130x%d"' % new[0]) in rn, lambda: ("location.hash" in rn))
ck("V4 the Vehicles list still answers with the five", lambda: seed.startswith("vehicles: 5 made") and own.get("/rm/vehicles").status_code == 200, lambda: seed)
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
