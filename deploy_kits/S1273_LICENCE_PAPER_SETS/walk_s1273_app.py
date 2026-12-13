#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1273_app.py -- S1273_LICENCE_PAPER_SETS on the REAL scan app: the live app folder copied into a scratch folder with the given
licences.py (TO -- or the live one for the control), on a fresh database the app makes itself. Made-up logins, made-up licences (dated
2099) and a made-up file only; no patient, no row of his. Nothing leaves the process; the scratch is removed.
    python3 -B walk_s1273_app.py --live <the app folder> --shared <the shared folder> --files <folder holding licences.py> [--expect-red]
"""
import os, re, shutil, subprocess, sys, tempfile

ARGS = sys.argv[1:]
ONE = ("licences.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("L0",)                                            # the app loads; the list still opens as before

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1273app_")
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
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1273_WALK_DEBUG"):
            print(r.stderr[-3000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import io, sqlite3                                                   # noqa: E402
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
LI = sys.modules.get("licences")
RN = sys.modules.get("renewals_one")
db = sqlite3.connect(os.environ["ASSETS_DB"], timeout=20)
db.row_factory = sqlite3.Row
for u, n, r in (("walk_own_s1273", "Walk owner", "owner"), ("walk_mgr_s1273", "Walk manager", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, n, r))
db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('lic.on', 'on')")
C = RN.add_item(db, "Clinic registration CMO/UPMC (5-yearly)", "Clinic", "2099-06-06", remind_days=90, every_months=60, source="licences", who="walk")
N = RN.add_item(db, "NK Pathology registration CMO (5-yearly)", "NK Pathology", "2099-06-06", remind_days=90, every_months=60, source="licences", who="walk")
X = RN.add_item(db, "Walk licence plain", "Clinic", "2099-03-01", remind_days=45, every_months=12, source="licences", who="walk")
RN.add_paper(db, C, file="walk_made_up_cert.pdf", who="walk")
db.commit()


def client(uname):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
        ss["epoch"] = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
    return c


O, M = client("walk_own_s1273"), client("walk_mgr_s1273")


def page(c, path):
    r = c.get(path)
    return r.status_code, r.get_data(as_text=True)


def n_sets():
    try:
        return db.execute("SELECT COUNT(*) FROM lic_set").fetchone()[0], db.execute("SELECT COUNT(*) FROM lic_set_paper").fetchone()[0]
    except sqlite3.Error:
        return None


s0, h0 = page(O, "/licences")
ck("L0 the licences list opens for you, its 'Papers to upload' box as before", lambda: s0 == 200 and "id=s1265up" in h0)
ck("A0 the real app loads; licences and the S1273 block mounted", lambda: LI is not None and LI.MOUNTED and getattr(LI, "S1273_MOUNTED", False))
try:
    d1 = LI.heal_s1273(db, dry=True)
    c1 = n_sets()
    w1 = LI.heal_s1273(db)
    w2 = LI.heal_s1273(db)
except Exception as ex:                                              # noqa: BLE001 -- the old file has no data step: red, not a crash
    d1, c1, w1, w2 = None, None, [repr(ex)], None
ck("D1 the data step: the two CMO sets (16 papers each; 8 and 9 marked fresh); the dry run the same and writes nothing; a second run nothing",
   lambda: len(w1) == 2 and d1 == w1 and w2 == [] and c1 in (None, (0, 0)) and n_sets() == (2, 32)
   and "8 marked fresh" in w1[0] and "9 marked fresh" in w1[1], lambda: (d1, c1, w1, w2, n_sets()))
sC, hC = page(O, "/licences/%d" % C)
box = hC[hC.find("<div id=s1273>"):] if "<div id=s1273>" in hC else ""
ck("P1 your clinic CMO page: 'Papers submitted in 2025 (16)', folded; 8 'fresh in 2099'; the line 'Nothing to do now'; 16 'file not added yet'",
   lambda: sC == 200 and "Papers submitted in 2025 (16)" in hC and box.count(">fresh in 2099</span>") == 8
   and "Nothing to do now." in hC and "At the next renewal (2099)" in hC and hC.count("file not added yet") == 16
   and 'id="s1273set' in hC and " open>" not in box.split("</summary>")[0], lambda: (sC, box[:400]))
ck("P2 the buttons: View the certificate (the kept paper) and Open the CMO portal (janhit.dgmhup.in, a new tab)",
   lambda: ">View the certificate</a>" in box and 'href="https://janhit.dgmhup.in/online" target=_blank' in box and ">Open the CMO portal</a>" in box)
ck("P3 placed under the licence's own box, before 'Who is reminded'; the S1265 follow-up line and the page as before",
   lambda: 0 < hC.find("<div id=s1273>") < hC.find("id=s1229set") and hC.find("Valid till") < hC.find("<div id=s1273>")
   and "Ask " in hC and "<b>History</b>" in hC, lambda: (hC.find("<div id=s1273>"), hC.find("id=s1229set")))
sN, hN = page(O, "/licences/%d" % N)
ck("P4 NK Pathology's page: its own 16 papers, 9 fresh, 'Fire extinguisher bill (missing)'; no certificate button (no paper kept)",
   lambda: sN == 200 and "Papers submitted in 2025 (16)" in hN and hN.count(">fresh in 2099</span>") == 9
   and "Fire extinguisher bill (missing)" in hN and "Paramedic Parvesh Kumari: 8 certificates" in hN and ">View the certificate</a>" not in hN)
sm, hm = page(M, "/licences/%d" % C)
ck("M1 Shavez sees the set and its papers, but no '+ Add papers', no 'add the file', no '+ Keep a set'",
   lambda: sm == 200 and "Papers submitted in 2025 (16)" in hm and "+ Add papers" not in hm and "add the file" not in hm
   and "+ Keep a set of papers" not in hm)
sX, hX = page(O, "/licences/%d" % X)
sXm, hXm = page(M, "/licences/%d" % X)
ck("P5 a licence with no set: you see '+ Keep a set of papers with this licence' only; Shavez sees nothing of it",
   lambda: sX == 200 and "+ Keep a set of papers with this licence" in hX and "Papers submitted in 2025 (" not in hX
   and sXm == 200 and "id=s1273" not in hXm, lambda: (sX, sXm, "Keep a set" in hX, "Papers submitted" in hX, "id=s1273" in hXm))
def one(q, a):
    try:
        x = db.execute(q, a).fetchone()
        return x[0] if x else 0
    except sqlite3.Error:                                            # the control: no such table -- red checks, not a crash
        return 0


P1 = one("SELECT p.id FROM lic_set_paper p JOIN lic_set s ON s.id=p.set_id WHERE s.item_id=? ORDER BY p.sort LIMIT 1", (C,))
S1 = one("SELECT id FROM lic_set WHERE item_id=?", (C,))
PDF = b"%PDF-1.4\n% made-up walk file S1273\n%%EOF\n"
ru = O.post("/licences/papers/%d/file" % P1, data={"file": (io.BytesIO(PDF), "walk.pdf")}, content_type="multipart/form-data")
sC2, hC2 = page(O, "/licences/%d?set=%d" % (C, S1))
rg = O.get("/licences/papers/%d" % P1)
ck("U1 'add the file' on the first paper: saved; its name becomes a link that opens the file; that set opens by itself after",
   lambda: ru.status_code == 302 and ("/licences/papers/%d\"" % P1) in hC2 and hC2.count("file not added yet") == 15
   and rg.status_code == 200 and rg.get_data() == PDF and ('id="s1273set%d" open' % S1) in hC2, lambda: (ru.status_code, rg.status_code))
rmg = M.get("/licences/papers/%d" % P1)
rmp = M.post("/licences/%d/papers/add" % C, data={"set_id": str(S1), "name": "Walk by manager"}, content_type="multipart/form-data")
ck("U2 Shavez opens the file; his add is refused (403) and nothing is written",
   lambda: rmg.status_code == 200 and rmp.status_code == 403 and n_sets() == (2, 32))
ra = O.post("/licences/%d/papers/add" % C, data={"set_id": str(S1), "name": "Walk fire NOC copy", "fresh": "1",
                                                   "file": (io.BytesIO(PDF), "walk2.pdf")}, content_type="multipart/form-data")
sC3, hC3 = page(O, "/licences/%d" % C)
ck("U3 '+ Add papers' with 'fresh' and a file: the set is 17, 9 fresh, the new one a link; the history says so",
   lambda: ra.status_code == 302 and "Papers submitted in 2025 (17)" in hC3 and hC3.count(">fresh in 2099</span>") == 9
   and "Walk fire NOC copy</a>" in hC3 and "kept with the licence: Walk fire NOC copy" in hC3)
rb1 = O.post("/licences/%d/papers/add" % C, data={"set_id": str(S1), "name": "  "}, content_type="multipart/form-data")
rb2 = O.post("/licences/%d/papers/add" % C, data={"set_id": str(S1), "name": "Walk bad file", "file": (io.BytesIO(b"MZ"), "x.exe")},
             content_type="multipart/form-data")
ck("U4 refused without a write: an empty name; a file that is not a PDF or a photo -- each says why on the page",
   lambda: rb1.status_code == 400 and "the paper needs a name" in rb1.get_data(as_text=True) and rb2.status_code == 400
   and "not a PDF or a photo" in rb2.get_data(as_text=True) and n_sets() == (2, 33))
SN = one("SELECT id FROM lic_set WHERE item_id=?", (N,))
rx = O.post("/licences/%d/papers/add" % C, data={"set_id": str(SN), "name": "Walk cross"}, content_type="multipart/form-data")
ck("U5 a set of another licence cannot be added to through this one (404)", lambda: SN and rx.status_code == 404 and n_sets() == (2, 33))
rn = O.post("/licences/%d/papers/add" % X, data={"title": "Walk set 2099", "name": "Walk first paper"}, content_type="multipart/form-data")
sX2, hX2 = page(O, "/licences/%d" % X)
ck("U6 '+ Keep a set' on the plain licence: the set with its first paper (no file yet); no 'Nothing to do now' line (nothing fresh)",
   lambda: rn.status_code == 302 and "Walk set 2099 (1)" in hX2 and "Walk first paper" in hX2 and "Nothing to do now." not in hX2
   and n_sets() == (3, 34))
try:
    nid = RN.renew_item(db, X, "2100-03-01", who="walk")
    db.commit()
except Exception as ex:                                              # noqa: BLE001
    nid = None
sX3, hX3 = page(O, "/licences/%s" % nid)
ck("R1 renewed: the set goes with the licence to its next period (shown on the new period's page; the old one leads there)",
   lambda: nid and nid != X and sX3 == 200 and "Walk set 2099 (1)" in hX3 and "At the next renewal" not in hX3
   and one("SELECT item_id FROM lic_set WHERE title=?", ("Walk set 2099",)) == nid
   and O.get("/licences/%d" % X).status_code == 302, lambda: (nid, sX3))
FU = LI.open_followups(db, N) if hasattr(LI, "open_followups") else []
db.execute("INSERT INTO lic_followup(item_id, text, at, by_whom) VALUES(?, 'Walk follow-up line', '2099-01-01 00:00:00', 'walk')", (N,))
db.commit()
sN2, hN2 = page(O, "/licences/%d" % N)
ck("F1 S1265's follow-up line still shows above, with the set below it",
   lambda: sN2 == 200 and "Walk follow-up line" in hN2 and hN2.find("Walk follow-up line") < hN2.find("<div id=s1273>"))
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
