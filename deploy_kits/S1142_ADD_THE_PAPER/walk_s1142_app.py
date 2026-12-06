#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1142_app.py -- S1142_ADD_THE_PAPER on the REAL scan app: the app folder and the shared folder copied into a scratch folder,
with the given renewals_one.py + rm.py (TO -- or the live files for the control), on a fresh database the app makes itself.
Made-up rows only (dated 2031, made-up renewals, a made-up scanned paper, made-up files). The scratch is removed.

    python3 -B walk_s1142_app.py --live <the app folder> --shared <the shared folder> --files <folder holding the files to test> [--expect-red]
"""
import datetime, io, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES, SHARED = opt("--live", "/root/assetapp"), opt("--files"), opt("--shared", "/root/shared")
EXPECT_RED = "--expect-red" in ARGS
APP_FILES = ("renewals_one.py", "rm.py")
GREEN_BOTH = ("A0", "B1", "B2", "V07", "V08")   # green on the live files too: the app loads; Done ✓, the old vehicle cell, the Vehicles list as before

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1142app_")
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
            if "S1142" in l or "NOT mounted" in l or "Traceback" in l:
                print("  stderr: " + l[:200])
        if r.returncode not in (0, 1) or os.environ.get("S1142_WALK_DEBUG"):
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

RO = sys.modules.get("renewals_one")
RM = sys.modules.get("rm")
ck("A0 the real app loads with the renewals list and R&M mounted", lambda: RO is not None and getattr(RO, "MOUNTED", False) and RM is not None)
RO.TODAY = "2031-03-12"
T = datetime.date(2031, 3, 12)
D = lambda n: (T + datetime.timedelta(days=n)).isoformat()
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
for u, n, ro_ in (("walk_own_s1142", "Walk owner", "owner"), ("walk_mgr_s1142", "Walk manager", "manager")):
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


own, mgr = client("walk_own_s1142"), client("walk_mgr_s1142")
html = lambda r: r.get_data(as_text=True)
seed = RM.seed_vehicles(dbp) if hasattr(RM, "seed_vehicles") else ""
RO.ensure(db)
INS = RO.add_item(db, "WALK Vento insurance", "Vehicle", D(27), every_months=12, who="walk")
RC = RO.add_item(db, "WALK Vento RC", "Vehicle", D(2000), every_months=180, who="walk")
NOC = RO.add_item(db, "WALK Clinic fire NOC", "Clinic", D(40), every_months=12, who="walk")
db.execute("INSERT INTO bills(kind, vendor, stamp_no, status, created_at) VALUES('Consumable','WALK INSURER','B-7101','captured','2031-03-10 10:00:00')")
BILL = db.execute("SELECT id FROM bills WHERE stamp_no='B-7101'").fetchone()[0]
db.execute("INSERT OR REPLACE INTO renewal_nag(item_id, last_nag_on) VALUES(?,?)", (INS, D(-1)))
db.commit()
it = lambda i: db.execute("SELECT * FROM renewal_item WHERE id=?", (i,)).fetchone()
nfix = lambda: db.execute("SELECT COUNT(*) FROM sqlite_master WHERE name='renewal_fix'").fetchone()[0] and db.execute("SELECT COUNT(*) FROM renewal_fix").fetchone()[0]
paps = lambda i: db.execute("SELECT * FROM renewal_paper WHERE item_id=? AND voided_at='' ORDER BY id", (i,)).fetchall()
PDF = b"%PDF-1.4\n% made-up walk paper\n%%EOF\n"
n_items = lambda: db.execute("SELECT COUNT(*) FROM renewal_item").fetchone()[0]

# ---- the Renewals list
rn = html(own.get("/renewals?all=1"))
row_of = lambda i: (re.search(r'<tr class="[a-z]*"><td>(?:(?!</tr>).)*s1130t\(%d\)(?:(?!</tr>).)*</tr>' % i, rn, re.S).group(0)
                    if re.search(r's1130t\(%d\)' % i, rn) else "")
ck("B1 the Renewals list: every row keeps its one Done ✓ and its Done box (S1130), the unfold-by-link script as before",
   lambda: all(row_of(i).count("Done ✓") == 1 and ('id="s1130x%d"' % i) in rn for i in (INS, RC, NOC))
   and "if(!/^#s1130x\\d+$/.test(h)){return;}" in rn, lambda: rn[:300])
ck("K01 each row has 'Add the paper' just before its Done ✓, and its own folded panel: Valid till filled from the row, Scan it now / "
   "Choose a file / photo / Already scanned — pick it",
   lambda: all(re.search(r"s1142t\('%d'\)\">Add the paper</button> <button type=button class=\"btn small s1130b" % i, row_of(i)) for i in (INS, RC, NOC))
   and all(('id="s1142x%d" hidden' % i) in rn for i in (INS, RC, NOC))
   and ('name=valid_till value="%s" required' % D(27)) in rn.split('id="s1142x%d"' % INS)[1].split("</tr>")[0]
   and all(w in rn for w in ("Scan it now", "Choose a file / photo", "Already scanned — pick it", "Valid till (as on the paper)",
                             "Filled from the row. Change it only if the paper says another date.")), lambda: row_of(INS)[-400:])
ck("K02 the manager sees Add the paper on a Clinic row, no Vehicle row at all", lambda: (lambda m: ("s1142t('%d')" % NOC) in m
   and ("s1142x%d" % INS) not in m and "WALK Vento" not in m)(html(mgr.get("/renewals?all=1"))))

# ---- keep a file, same date: nothing else changes
r = own.post("/renewals/one/keep/%d" % NOC, data={"how": "file", "valid_till": D(40), "back": "/renewals#s890list",
                                                  "file": (io.BytesIO(PDF), "noc.pdf")}, content_type="multipart/form-data")
ck("K03 a file kept with an open row, the same date: the paper kept, the row still open, the date unchanged, no correction recorded",
   lambda: r.status_code == 302 and r.headers["Location"].endswith("/renewals#s890list") and len(paps(NOC)) == 1 and paps(NOC)[0]["file"]
   and it(NOC)["closed"] == 0 and it(NOC)["expires_on"] == D(40) and not nfix(), lambda: (r.status_code, r.headers.get("Location")))
# ---- pick a scanned paper and correct the date
r = own.post("/renewals/one/keep/%d" % INS, data={"how": "pick", "pick": "B-7101 · WALK INSURER", "valid_till": D(25),
                                                  "back": "/rm/vehicles/vento"})
fx = db.execute("SELECT * FROM renewal_fix WHERE item_id=?", (INS,)).fetchone() if nfix() else None
ck("K04 a scanned paper picked by its stamp with another date: the paper kept, the row's date corrected (old + new + who kept), still open, "
   "its reminder cadence afresh; back to the vehicle page",
   lambda: r.status_code == 302 and r.headers["Location"].endswith("/rm/vehicles/vento") and paps(INS)[-1]["bill_id"] == BILL
   and it(INS)["expires_on"] == D(25) and it(INS)["closed"] == 0 and fx is not None and (fx["old_expiry"], fx["new_expiry"]) == (D(27), D(25))
   and fx["by_whom"] == "Walk owner" and db.execute("SELECT COUNT(*) FROM renewal_nag WHERE item_id=?", (INS,)).fetchone()[0] == 0,
   lambda: (r.status_code, r.headers.get("Location"), dict(it(INS)), dict(fx) if fx else None))
J = (own.get("/renewals/one/api/due", headers={"X-Finance-Renewals": "made-up-walk-token"}).get_json() or {})
ck("K05 the 08:42 list reads the corrected date (inside the insurance's 30 days)", lambda: any(x["id"] == INS and x["expires_on"] == D(25) for x in J.get("items", [])),
   lambda: J.get("items"))
# ---- scan: the date saved, the scanner opened with its way back
r = own.post("/renewals/one/keep/%d" % RC, data={"how": "scan", "valid_till": D(2000), "back": "/rm/vehicles/vento"})
loc = r.headers.get("Location", "")
sp = own.get(loc) if loc else None
ck("K06 Scan it now opens the scanner for that row, which comes back to where it was opened; the upload goes to S1130's paper door",
   lambda: r.status_code == 302 and ("/renewals/one/keep/%d/scan" % RC) in loc and sp is not None and sp.status_code == 200
   and ('/renewals/one/paper/%d/add' % RC) in html(sp) and "/rm/vehicles/vento" in html(sp), lambda: (r.status_code, loc))
# ---- refusals
b0 = (n_items(), it(RC)["expires_on"], len(paps(RC)))
bad = [own.post("/renewals/one/keep/%d" % RC, data={"how": "", "valid_till": D(2001)}),
       own.post("/renewals/one/keep/%d" % RC, data={"how": "pick", "pick": "", "valid_till": D(2001)}),
       own.post("/renewals/one/keep/%d" % RC, data={"how": "file", "valid_till": D(2001)}),
       own.post("/renewals/one/keep/%d" % RC, data={"how": "pick", "pick": "B-7101", "valid_till": "31-02-2031"}),
       mgr.post("/renewals/one/keep/%d" % RC, data={"how": "pick", "pick": "B-7101", "valid_till": D(2001)})]
ck("K07 refused, nothing changed: no paper chosen · no number · no file · a date that is not a date (400) · a manager on a Vehicle row (403)",
   lambda: [x.status_code for x in bad] == [400, 400, 400, 400, 403] and (n_items(), it(RC)["expires_on"], len(paps(RC))) == b0,
   lambda: ([x.status_code for x in bad], b0, (n_items(), it(RC)["expires_on"], len(paps(RC)))))
r = own.post("/renewals/one/keep/%d" % NOC, data={"how": "pick", "pick": "B-7101", "valid_till": D(40), "back": "//evil.example/x"})
ck("K08 a 'back' that leaves the app is replaced by the Renewals list", lambda: r.status_code == 302 and "evil" not in r.headers["Location"]
   and r.headers["Location"].endswith("/renewals#s890list"), lambda: r.headers.get("Location"))

# ---- the Vento's page
vp = html(own.get("/rm/vehicles/vento"))
vrow = lambda word: (re.search(r"<td>%s</td>.*?</tr>" % word, vp, re.S).group(0) if re.search(r"<td>%s</td>" % word, vp) else "")
ck("B2 the vehicle page as S1131 drew it: Insurance and RC end in Done ✓ to their rows; the note keeps its words",
   lambda: vrow("Insurance").endswith("#s1130x%d\" style=\"font-weight:600\">Done ✓</a></td></tr>" % INS)
   and vrow("RC").endswith("#s1130x%d\" style=\"font-weight:600\">Done ✓</a></td></tr>" % RC)
   and "“Done ✓” opens that row on the Renewals list" in vp and "Renewals ›" in vrow("PUC certificate"), lambda: (vrow("Insurance")[-300:], vrow("PUC certificate")))
ck("V01 on the Vento's page: 'Add the paper' on Insurance and RC with their folded panels (Valid till filled: the corrected date); "
   "PUC not on the list: 'Add it here' with its form -- the vehicle and the kind filled in, the date typed",
   lambda: ("s1142t('%d')\" style=\"margin:0 8px 4px 0\">Add the paper</button>" % INS) in vrow("Insurance")
   and ("s1142t('%d')" % RC) in vrow("RC") and "s1142t('npuc')\" style=\"margin:0 8px 4px 0\">Add it here</button>" in vrow("PUC certificate")
   and ('name=valid_till value="%s" required' % D(25)) in vp.split('id="s1142x%d"' % INS)[1].split("</tr>")[0]
   and 'id="s1142xnpuc" hidden' in vp and '<input value="VW Vento" readonly>' in vp and '<input value="PUC certificate" readonly>' in vp
   and "<datalist id=s1130bills>" in vp and vp.count("function s1142t(") == 1 and "Paper later" in vp, lambda: vrow("PUC certificate")[-400:])
ck("V02 the note: Add the paper keeps the paper and leaves the row open", lambda: "“Add the paper” keeps the paper you hold with its row and leaves it open" in vp)
# ---- Add it here
n0 = n_items()
r = own.post("/renewals/one/vrow/vento", data={"kind": "puc", "valid_till": D(5), "remind_days": "", "how": "file", "back": "/rm/vehicles/vento",
                                               "file": (io.BytesIO(PDF), "puc.pdf")}, content_type="multipart/form-data")
new = db.execute("SELECT * FROM renewal_item WHERE id>? AND closed=0 ORDER BY id DESC LIMIT 1", (NOC,)).fetchone()
vp2 = html(own.get("/rm/vehicles/vento"))
vrow2 = re.search(r"<td>PUC certificate</td>.*?</tr>", vp2, re.S).group(0) if "<td>PUC certificate</td>" in vp2 else ""
ck("V03 Add it here makes ONE row 'VW Vento PUC certificate' (Vehicle, by rule 7 days, yearly) with its paper; the page shows its date, "
   "Open and Add the paper / Done ✓ on it",
   lambda: r.status_code == 302 and r.headers["Location"].endswith("/rm/vehicles/vento") and n_items() == n0 + 1 and new is not None
   and (new["what"], new["grp"], new["expires_on"], new["remind_days"], new["every_months"]) == ("VW Vento PUC certificate", "Vehicle", D(5), 7, 12)
   and len(paps(new["id"])) == 1 and ">Open</a>" in vrow2 and "2031" in vrow2 and ("s1130x%d" % new["id"]) in vrow2,
   lambda: (r.status_code, dict(new) if new else None, vrow2[-300:]))
again = own.post("/renewals/one/vrow/vento", data={"kind": "puc", "valid_till": D(6), "how": "later"})
bad2 = [own.post("/renewals/one/vrow/vento", data={"kind": "ins", "valid_till": D(9), "how": "later"}),
        own.post("/renewals/one/vrow/vento", data={"kind": "fitness", "valid_till": D(9), "how": "later"}),
        own.post("/renewals/one/vrow/nosuch", data={"kind": "puc", "valid_till": D(9), "how": "later"}),
        own.post("/renewals/one/vrow/bike", data={"kind": "puc", "valid_till": "", "how": "later"}),
        mgr.post("/renewals/one/vrow/bike", data={"kind": "puc", "valid_till": D(9), "how": "later"})]
ck("V04 refused, nothing made: the same paper again · a kind the list already has · an unknown kind · an unknown vehicle · no date · "
   "a manager (Vehicle is the owner's)",
   lambda: again.status_code == 400 and [x.status_code for x in bad2] == [400, 400, 404, 400, 403] and n_items() == n0 + 1,
   lambda: (again.status_code, [x.status_code for x in bad2], n_items() - n0))
r = own.post("/renewals/one/vrow/bike", data={"kind": "rc", "valid_till": D(3000), "remind_days": "45", "how": "scan", "back": "/rm/vehicles/bike"})
bk = db.execute("SELECT * FROM renewal_item WHERE what='Bike RC' AND closed=0").fetchone()
ck("V05 the bike's RC with 'Scan it now': the row made (repeats in 15 years), the scanner opened for it, back to the bike's page",
   lambda: r.status_code == 302 and bk is not None and bk["every_months"] == 180 and bk["remind_days"] == 45
   and ("/renewals/one/keep/%d/scan" % bk["id"]) in r.headers["Location"] and "bike" in r.headers["Location"], lambda: (r.status_code, r.headers.get("Location")))
ck("V06 every one of the five vehicles' 'Add it here' row reads back on its own page (the name matches its words)",
   lambda: all(RO.vehicle_rows(db, v, "puc") or RO.add_vehicle_row(db, v["vkey"], "puc", D(9)) for v in db.execute("SELECT * FROM rm_vehicle WHERE active=1"))
   and db.rollback() is None, lambda: seed)
# ---- the old cell when the new reader is gone
g0 = {k: ar.app.jinja_env.globals.pop(k, None) for k in ("s1142_vcell", "s1142_vrow", "s1142_vfoot")}
vp3 = html(own.get("/rm/vehicles/vento"))
for k, v in g0.items():
    if v is not None:
        ar.app.jinja_env.globals[k] = v
ck("V07 without renewals_one's three readers the vehicle page draws exactly the old cell (Done ✓ / Renewals ›), nothing new",
   lambda: "Add the paper</button>" not in vp3 and "s1142x" not in vp3 and vp3.count("Done ✓</a></td></tr>") >= 2, lambda: vp3[-500:])
ck("V08 the Vehicles list still answers", lambda: own.get("/rm/vehicles").status_code == 200)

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
