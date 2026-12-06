#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1130_app.py -- S1130_RENEWAL_DONE on the REAL scan app: the live app folder copied into a scratch folder with the given renewals_one.py
(TO -- or the live one for the control), on a fresh database the app makes itself. Made-up rows only (dated 2031, made-up endings,
a made-up scanned paper and made-up files). Nothing leaves the process; the scratch is removed.

    python3 -B walk_s1130_app.py --live <the app folder> --shared <the shared folder> --files <folder holding renewals_one.py> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("renewals_one.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("A0", "D13", "D14")   # the app loads; a scanned paper untouched; the old Mark renewed door -- the same on the live file

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1130app_")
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
            if "NOT mounted" in l or "S1130" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1130_WALK_DEBUG"):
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
from flask import request                                            # noqa: E402

RO = sys.modules.get("renewals_one")
ck("A0 the real app loads; renewals_one.py mounted", lambda: RO is not None and RO.MOUNTED)
ck("A1 renewals_one.py carries S1130", lambda: getattr(RO, "K_DONE", "") == "S1130")
RO.TODAY = "2031-03-12"
T = datetime.date(2031, 3, 12)
D = lambda n: (T + datetime.timedelta(days=n)).isoformat()
_sso0 = ar._sso_user


def _walk_sso():
    if request.headers.get("X-Walk-Reception"):
        return {"id": None, "username": "walkrecep", "display_name": "Walkrecep", "role": "reception", "active": 1}
    return _sso0()


ar._sso_user = _walk_sso
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('walk_own_s1130','Walk owner','owner','x',1)")
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('walk_mgr_s1130','Walk manager','manager','x',1)")
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(uname):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


own, mgr, rec = client("walk_own_s1130"), client("walk_mgr_s1130"), ar.app.test_client()
RH = {"X-Walk-Reception": "1"}
TOK = {"X-Finance-Renewals": "PUT-THE-TOKEN-HERE"}
html = lambda r: r.get_data(as_text=True)
RO.ensure(db)
ids = {}
for k, what, grp, exp, every, src in (("X1", "WALK Star City insurance UP25AB0997", "Vehicle", D(-1), 12, "typed"),
                                      ("X2", "WALK Clinic trade licence", "Clinic", D(20), 12, "typed"),
                                      ("X3", "WALK Arms licence renewal - Owner", "Personal", D(30), 12, "typed"),
                                      ("X4", "WALK Genset service", "Clinic", D(10), 6, "rm"),
                                      ("X5", "WALK old software subscription", "Clinic", D(15), 12, "typed"),
                                      ("X6", "WALK one-time certificate", "Clinic", D(5), 0, "typed")):
    ids[k] = RO.add_item(db, what, grp, exp, every_months=every, source=src, who="walk")
db.execute("INSERT INTO bills(kind, vendor, stamp_no, status, created_at) VALUES('Consumable','WALK DEALER','B-7001','captured','2031-03-10 10:00:00')")
BILL = db.execute("SELECT id FROM bills WHERE stamp_no='B-7001'").fetchone()[0]
db.commit()
it = lambda i: db.execute("SELECT * FROM renewal_item WHERE id=?", (i,)).fetchone()
n_done = lambda: db.execute("SELECT COUNT(*) FROM renewal_done").fetchone()[0] if db.execute(
    "SELECT 1 FROM sqlite_master WHERE name='renewal_done'").fetchone() else -1
up = os.environ["ASSETS_UPLOADS"]
files_in = lambda: len(os.listdir(os.path.join(up, "renewals"))) if os.path.isdir(os.path.join(up, "renewals")) else 0
PDF = b"%PDF-1.4\n% made-up walk paper\n%%EOF\n"
DONE = lambda i: "/renewals/one/done/%d" % i

p1 = html(own.get("/renewals"))
ck("P1 the owner's page: a Done ✓ on each of the six rows, each with its folded form; 'Mark renewed' gone; the pick list carries B-7001",
   lambda: p1.count('class="btn small s1130b') == 6 and p1.count("class=s1130x") == 6 and "Mark renewed" not in p1
   and "B-7001 · WALK DEALER" in p1 and "s1130hot" in p1, lambda: (p1.count("s1130b"), "Mark renewed" in p1))
p2 = html(mgr.get("/renewals"))
ck("P2 the manager's page: Done ✓ on the four Clinic rows only; the Vehicle and Personal rows not shown to him",
   lambda: p2.count('class="btn small s1130b') == 4 and "WALK Star City" not in p2 and "WALK Arms licence" not in p2, lambda: p2.count("s1130b"))
ck("P3 the one-time row's form leaves the new expiry blank; the rm row's 'Not renewing' is disabled with its word",
   lambda: re.search(r'WALK one-time certificate — done.*?name=new_expiry value=""', p1, re.S) is not None
   and re.search(r'WALK Genset service — done.*?value="not_renewing" disabled', p1, re.S) is not None and "take the repeat off the job card" in p1)

o2 = it(ids["X2"])
r = own.post(DONE(ids["X2"]), data={"how": "renewed", "new_expiry": D(20 + 365), "paid": "1,500", "paper": "file",
                                     "file": (io.BytesIO(PDF), "licence.pdf")}, content_type="multipart/form-data")
n2 = db.execute("SELECT * FROM renewal_item WHERE replaced_by IS NULL AND what='WALK Clinic trade licence' AND closed=0").fetchone()
dn = db.execute("SELECT * FROM renewal_done WHERE item_id=?", (ids["X2"],)).fetchone() if n_done() >= 0 else None
pp = db.execute("SELECT * FROM renewal_paper WHERE item_id=?", (n2["id"] if n2 else 0,)).fetchone() if n_done() >= 0 else None
ck("D1 Renewed with a file and Paid: the old row closed (history), ONE new open row with the new date, the Done kept (Rs 1500), "
   "the paper kept with the new row and served back", lambda: r.status_code == 302 and it(ids["X2"])["closed"] == 1
   and n2 is not None and n2["expires_on"] == D(385) and dn["how"] == "renewed" and dn["paid"] == 1500 and dn["new_item_id"] == n2["id"]
   and pp is not None and pp["file"].startswith("renewals/") and own.get("/renewals/one/paperfile/%d" % pp["id"]).data == PDF,
   lambda: (r.status_code, html(r)[:200]))
p = html(own.get("/renewals?all=1"))
ck("D1b the new row (beyond 60 days: 'show all') shows its paper link", lambda: n2 is not None and re.search(r"WALK Clinic trade licence.{0,120}>paper</a>", p, re.S) is not None)

r = own.post(DONE(ids["X1"]), data={"how": "paper_to_come", "new_expiry": D(364), "paper": "later"})
n1 = db.execute("SELECT * FROM renewal_item WHERE what LIKE 'WALK Star City%' AND closed=0").fetchone()
p = html(own.get("/renewals"))
due = rec.get("/renewals/one/api/due", headers=TOK).get_json(silent=True) or {}
ck("D2 Renewed, paper to come: the next row opens; one quiet 'Paper to come (1)' line names it; the 08:42 list no longer carries it",
   lambda: r.status_code == 302 and n1 is not None and n1["id"] != ids["X1"] and "Paper to come (1)" in p
   and re.search(r"s1130come.*WALK Star City insurance", p, re.S) is not None
   and not any("Star City" in x["what"] for x in due.get("items", [])), lambda: (r.status_code, due.get("items")))
r = own.post("/renewals/one/paper/%d/add" % (n1["id"] if n1 else 0), data={"pick": "B-7001 · WALK DEALER · 10-03-2031"})
pk = db.execute("SELECT * FROM renewal_paper WHERE item_id=?", (n1["id"] if n1 else 0,)).fetchone() if n_done() >= 0 else None
p = html(own.get("/renewals"))
g = own.get("/renewals/one/paperfile/%d" % (pk["id"] if pk else 0))
ck("D3 the paper picked by its stamp from the quiet line: kept (the scanned paper's id + created_at), the line gone, the link opens the scan",
   lambda: r.status_code == 302 and pk is not None and pk["bill_id"] == BILL and pk["bill_created_at"] == "2031-03-10 10:00:00"
   and "id=s1130come" not in p and g.status_code == 302 and g.headers["Location"].endswith("/bills/%d" % BILL),
   lambda: (r.status_code, dict(pk) if pk else None, "Paper to come" in p, g.status_code, g.headers.get("Location")))

r = own.post(DONE(ids["X6"]), data={"how": "renewed", "new_expiry": D(5 + 730), "paper": "scan"})
n6 = db.execute("SELECT * FROM renewal_item WHERE what='WALK one-time certificate' AND closed=0").fetchone()
loc = r.headers.get("Location", "")
s = own.get(loc) if loc else None
r2 = own.post("/renewals/one/paper/%d/add" % (n6["id"] if n6 else 0), data={"file": (io.BytesIO(PDF), "scan.pdf")}, content_type="multipart/form-data")
ck("D4 'Scan it now': Save opens the scan app's own scanner for the new row; its upload is kept with the row",
   lambda: n6 is not None and loc.endswith("/renewals/one/paper/%d/scan" % n6["id"]) and s.status_code == 200 and "SCANNER_CONFIG" in html(s)
   and "/renewals/one/paper/%d/add" % n6["id"] in html(s) and r2.status_code == 302 and RO.paper_of(db, n6["id"]) is not None, lambda: (loc, r2.status_code))

r = own.post(DONE(ids["X5"]), data={"how": "not_renewing", "paper": "later"})
d5 = db.execute("SELECT * FROM renewal_done WHERE item_id=?", (ids["X5"],)).fetchone() if n_done() >= 0 else None
p = html(own.get("/renewals"))
ck("D5 Not renewing: the row closed, nothing after it, gone from the page and from the papers to come", lambda: r.status_code == 302
   and it(ids["X5"])["closed"] == 1 and it(ids["X5"])["replaced_by"] is None and d5["new_item_id"] is None and d5["paper_wanted"] == 0
   and "WALK old software" not in p and db.execute("SELECT COUNT(*) FROM renewal_item WHERE what='WALK old software subscription'").fetchone()[0] == 1)
r = own.post(DONE(ids["X4"]), data={"how": "not_renewing"})
ck("D6 Not renewing on a row a repeating R&M job keeps: refused, the row stays open", lambda: r.status_code == 400 and it(ids["X4"])["closed"] == 0
   and "repeat off its job card" in html(r), lambda: (r.status_code, html(r)[:160]))
b = n_done()
r = mgr.post(DONE(ids["X3"]), data={"how": "renewed", "new_expiry": D(400)})
r2 = mgr.post(DONE(ids["X4"]), data={"how": "renewed", "new_expiry": D(10 + 183)})
ck("D7 the manager: a Personal row refused (403, open); a Clinic row done", lambda: r.status_code == 403 and it(ids["X3"])["closed"] == 0
   and r2.status_code == 302 and it(ids["X4"])["closed"] == 1 and n_done() == b + 1, lambda: (r.status_code, r2.status_code))
b, f0 = n_done(), files_in()
r = own.post(DONE(ids["X3"]), data={"how": "renewed", "new_expiry": D(30)})
r2 = own.post(DONE(ids["X3"]), data={"how": "renewed", "new_expiry": D(395), "paper": "file", "file": (io.BytesIO(b"MZ"), "x.exe")},
              content_type="multipart/form-data")
r3 = own.post(DONE(ids["X3"]), data={"how": "renewed", "new_expiry": D(395), "paper": "pick", "pick": "B-9999"})
r4 = own.post(DONE(ids["X3"]), data={"how": "renewed", "new_expiry": D(395), "paid": "lots"})
ck("D8 refused, nothing written: a new expiry not after the old one; a file that is not a PDF or a photo; a stamp no paper carries; "
   "a Paid that is not an amount", lambda: [x.status_code for x in (r, r2, r3, r4)] == [400] * 4 and it(ids["X3"])["closed"] == 0
   and n_done() == b and files_in() == f0, lambda: [x.status_code for x in (r, r2, r3, r4)])
ck("D9 a second Done on a row already done: 404", lambda: own.post(DONE(ids["X2"]), data={"how": "renewed", "new_expiry": D(800)}).status_code == 404
   and it(ids["X2"])["closed"] == 1)
r = rec.post(DONE(ids["X3"]), data={"how": "not_renewing"}, headers=RH)
ck("D10 a reception login cannot do a row", lambda: r.status_code == 403 and it(ids["X3"])["closed"] == 0, lambda: r.status_code)
due = rec.get("/renewals/one/api/due", headers=TOK).get_json(silent=True) or {}
st = json.load(open(os.environ["FINANCE_RENEWALS_STATE"])) if os.path.isfile(os.environ["FINANCE_RENEWALS_STATE"]) else {}
ck("D11 the morning mail's words say Done ✓; the health page's file is written from the list after a Done",
   lambda: "tap Done ✓ on the row" in (due.get("text") or "") and "Mark renewed" not in (due.get("text") or "")
   and "S890" in (st.get("source") or "") and any(x.get("vendor") == "WALK Arms licence renewal - Owner" for x in st.get("items", []))
   and not any(x.get("vendor") == "WALK old software subscription" for x in st.get("items", [])), lambda: ((due.get("text") or "")[-120:], st))
g = rec.get("/renewals/one/paperfile/%d" % (pp["id"] if pp else 0), headers=RH)
ck("D12 a paper of a row its group may not see: refused", lambda: own.get("/renewals/one/paperfile/%d" % (pk["id"] if pk else 0)).status_code == 302
   and mgr.get("/renewals/one/paperfile/%d" % (pk["id"] if pk else 0)).status_code == 403, lambda: g.status_code)
ck("D13 no new table touched outside renewals: the scanned paper B-7001 unchanged", lambda: tuple(db.execute(
   "SELECT status, kind, vendor, created_at FROM bills WHERE id=?", (BILL,)).fetchone()) == ("captured", "Consumable", "WALK DEALER", "2031-03-10 10:00:00"))
r = own.post("/renewals/one/renewed/%d" % ids["X3"], data={"new_expiry": D(30 + 365)})
ck("D14 the old 'Mark renewed' door still works (S1068's road)", lambda: r.status_code == 302 and it(ids["X3"])["closed"] == 1)
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
