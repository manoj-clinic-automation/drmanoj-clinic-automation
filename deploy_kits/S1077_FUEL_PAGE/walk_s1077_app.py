#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1077_app.py -- S1077_FUEL_PAGE on the REAL scan app: the live app folder copied into a scratch folder with the given rm.py
(TO -- or the live one for the control), on a fresh database the app makes itself. Made-up rows only (dated 2031, made-up
names; a made-up slip of a few bytes). Nothing leaves the process; the scratch is removed.

    python3 -B walk_s1077_app.py --live <the app folder> --shared <the shared folder> --files <folder holding rm.py> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("A0", "F0", "P1", "V2", "O1")   # the app loads; RM-0001 made; a reception login stays out; the repairs total; switch OFF refuses Shavez -- the same on the live file too

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1077app_")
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
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        for l in r.stderr.splitlines():                              # notes first: the verdict stays the LAST line (the installer reads it)
            if "NOT mounted" in l or "S1077" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1077_WALK_DEBUG"):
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
from flask import request, url_for                                   # noqa: E402

RM = sys.modules.get("rm")
ck("A0 the real app loads; rm.py mounted", lambda: RM is not None and RM.MOUNTED)
ck("A1 rm.py is S1077", lambda: getattr(RM, "K4", "") == "S1077")
if RM is not None:
    RM.TODAY = datetime.date(2031, 3, 10)
_sso0 = ar._sso_user


def _walk_sso():
    if request.headers.get("X-Walk-Reception"):
        return {"id": None, "username": "walkrecep", "display_name": "Walkrecep", "role": "reception", "active": 1}
    return _sso0()


ar._sso_user = _walk_sso
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
for c, t in (("page_of", "INTEGER"), ("mixed", "INTEGER NOT NULL DEFAULT 0")):
    try:
        db.execute("ALTER TABLE bills ADD COLUMN %s %s" % (c, t))
    except sqlite3.OperationalError:
        pass
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('walk_own_s1077','Walk owner','owner','x',1)")
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('walk_mgr_s1077','Walk manager','manager','x',1)")
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('desk.floor','2031-01-01')")
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(uname):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


own, mgr = client("walk_own_s1077"), client("walk_mgr_s1077")
rec = ar.app.test_client()
RH = {"X-Walk-Reception": "1"}
with ar.app.test_request_context():
    U = {"view": url_for("s1059_view")}
U["fuel"] = "/rm/fuel"
db.execute("INSERT INTO bills(kind, vendor, bill_no, bill_date, total_amount, status, lane, subgroup, doc_kind, challan_state, created_at, stamp_no) "
           "VALUES('Other document','Agarwal Associates','W1','2031-02-28',5593,'captured','other_doc',NULL,'challan','awaiting','2031-03-02 07:01:00','B-0368')")
db.commit()
first = RM.first_entries(dbp) if hasattr(RM, "first_entries") else ""
ck("F0 the first entries make RM-0001 (the genset machine)", lambda: first.startswith("first entries made: RM-0001"), lambda: first)
RM.setup_genset(db)
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('rm.diesel_on','on')")
db.commit()
GID = int((db.execute("SELECT value FROM settings WHERE key='rm.genset_asset'").fetchone() or ["0"])[0] or 0)


def html(r):
    return r.get_data(as_text=True)


def rep_total():
    m = re.search(r"<b>([^<]*)</b>Repairs &amp; upkeep", html(own.get(U["view"])))
    return m.group(1) if m else None


def n_fuel():
    return db.execute("SELECT COUNT(*) FROM rm_fuel").fetchone()[0]


def last_row():
    return db.execute("SELECT * FROM rm_fuel ORDER BY id DESC LIMIT 1").fetchone()


REP0 = rep_total()
o = html(own.get(U["fuel"]))
ck("W1 the owner's screen is in English: Litres, Amount (Rs), Tank before/after the refill (%), Save, then scan the slip", lambda: all(x in o for x in
   ("Date filled", "Litres", "Amount (Rs)", "Tank before the refill (%)", "Tank after the refill (%)", "Fuel slip — choose a file", "Save, then scan the slip"))
   and "Kitna litre" not in o)
m = html(mgr.get(U["fuel"]))
ck("W2 Shavez's screen stays Roman Hinglish (Kitna litre, PEHLE / BAAD %)", lambda: "Kitna litre" in m and "Bharne se PEHLE tank kitna tha (%)" in m
   and "Save karke slip scan karein" in m and "Date filled" not in m)
ck("W3 the tank is a % box only -- no Khali / quarter buttons", lambda: 'name=before_pct type=number min=0 max=100' in o and 'name=after_pct type=number' in o
   and "Khali" not in o and "Khali" not in m and 'type=radio' not in o)
base = {"day": "2031-03-05", "litres": "20", "rupees": "1,860", "before_pct": "25", "after_pct": "100", "source": "pump", "go": "save"}
r = own.post(U["fuel"], data=dict(base))
a = last_row() if n_fuel() else None
ck("E1 the owner saves 20 L, Rs 1,860, 25% -> 100%: 'Saved -- ...'", lambda: r.status_code == 200 and "Saved — 20 L, Rs 1,860, 05-03-2031." in html(r) and a
   and (a["tank_before"], a["tank_after"], a["slip_file"], a["by_role"]) == (25, 100, "", "owner") and "Last: 05-03-2031 · 20 L · Rs 1,860 · before 25% → after 100% · no slip" in html(r),
   lambda: (r.status_code, tuple(a) if a else None, html(r)[:200]))
OWNF = a["id"] if a else 0
n0 = n_fuel()
r1 = mgr.post(U["fuel"], data=dict(base, after_pct=""))
r2 = own.post(U["fuel"], data=dict(base, before_pct="150"))
r3 = own.post(U["fuel"], data=dict(base, litres="abc"))
ck("E2 a wrong entry saves nothing; the words in the reader's language", lambda: n_fuel() == n0 and "Bharne ke baad tank kitne % hai" in html(r1)
   and "Tank % must be between 0 and 100." in html(r2) and "Enter the litres" in html(r3))
r = mgr.post(U["fuel"], data=dict(base, day="2031-03-08", litres="25.5", rupees="2400", before_pct="40", go="scan"))
b = last_row()
SID = b["id"] if b is not None else 0
ck("S1 Shavez's 'Save karke slip scan karein': the refill saved, then the scanner opens for its slip", lambda: r.status_code == 302 and
   r.headers.get("Location", "").endswith("/rm/fuel/%d/scan" % SID) and b["by_role"] == "manager" and b["slip_file"] == "", lambda: (r.status_code, r.headers.get("Location")))
s = html(mgr.get("/rm/fuel/%d/scan" % SID))
ck("S2 the scan page is the scan app's own scanner: its widget, the upload to this refill, back to the screen", lambda: "id=scanroot" in s
   and '<script src="/scan/widget.js?v=' in s and ('"/rm/fuel/%d/slip"' % SID) in s and ('"/rm/fuel?saved=%d"' % SID) in s and "Fuel slip scan karein" in s, lambda: s[:300])
pdf = (io.BytesIO(b"%PDF-1.4 made-up slip"), "Diesel_slip_2031-03-08.pdf")
r = mgr.post("/rm/fuel/%d/slip" % SID, data={"file": pdf}, content_type="multipart/form-data")
b = db.execute("SELECT * FROM rm_fuel WHERE id=?", (SID,)).fetchone()
ck("S3 the scanner's upload becomes the refill's slip (kept in the uploads), then back to the screen", lambda: r.status_code == 302 and b["slip_file"].endswith(".pdf")
   and os.path.isfile(os.path.join(os.environ["ASSETS_UPLOADS"], b["slip_file"])) and r.headers.get("Location", "").endswith("?saved=%d" % SID), lambda: (r.status_code, tuple(b)))
g = html(mgr.get(U["fuel"] + "?saved=%d" % SID))
ck("S4 back on the screen: 'Save ho gaya -- 25.5 L ... Slip lag gayi.'", lambda: "Save ho gaya — 25.5 L, Rs 2,400, 08-03-2031. Slip lag gayi." in g)
keep = b["slip_file"] if b is not None else "?"
mgr.post("/rm/fuel/%d/slip" % SID, data={"file": (io.BytesIO(b"%PDF-1.4 other"), "x.pdf")}, content_type="multipart/form-data")
mgr.post("/rm/fuel/%d/slip" % OWNF, data={"file": (io.BytesIO(b"%PDF-1.4 other"), "x.pdf")}, content_type="multipart/form-data")
ck("S5 a slip is never replaced; Shavez cannot put one on the owner's refill", lambda: db.execute("SELECT slip_file FROM rm_fuel WHERE id=?", (SID,)).fetchone()[0] == keep
   and db.execute("SELECT slip_file FROM rm_fuel WHERE id=?", (OWNF,)).fetchone()[0] == "")
r = own.post(U["fuel"], data=dict(base, day="2031-03-09", go="scan", slip=(io.BytesIO(b"\xff\xd8\xff made-up"), "s.jpg")), content_type="multipart/form-data")
c = last_row()
ck("S6 a file chosen AND 'scan' tapped: the chosen file is the slip, no scanner", lambda: r.status_code == 200 and c["slip_file"].endswith(".jpg") and "Slip attached." in html(r),
   lambda: (r.status_code, tuple(c) if c is not None else None))
r1, r2 = rec.get("/rm/fuel/%d/scan" % OWNF, headers=RH), rec.post("/rm/fuel/%d/slip" % OWNF, headers=RH)
ck("P1 a reception login reaches neither the scanner nor the slip upload", lambda: r1.status_code in (403, 404) and r2.status_code in (403, 404),
   lambda: (r1.status_code, r2.status_code))
gp = html(own.get("/assets/%d" % GID))
ck("G1 the genset page reads the tank in %: '25% → 100%'", lambda: "25% → 100%" in gp and "40% → 100%" in gp and "¼" not in gp)
ck("V2 his view's repairs total is the same as before any refill", lambda: REP0 is not None and rep_total() == REP0, lambda: (REP0, rep_total()))
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('rm.diesel_on','off')")
db.commit()
r1, r2 = mgr.get(U["fuel"]), mgr.get("/rm/fuel/%d/scan" % OWNF)
ck("O1 switch OFF: Shavez is refused the screen and the scanner", lambda: r1.status_code == 403 and r2.status_code in (403, 404), lambda: (r1.status_code, r2.status_code))

red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
