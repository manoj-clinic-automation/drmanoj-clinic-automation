#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1265_app.py -- S1265_LICENCES_UPLOAD_BOX on the REAL scan app: the live app folder copied into a scratch folder with the given
licences.py (TO -- or the live one for the control), on a fresh database the app makes itself. Made-up logins and made-up licences only
(dated 2099); no patient, no row of his. Nothing leaves the process; the scratch is removed.
    python3 -B walk_s1265_app.py --live <the app folder> --shared <the shared folder> --files <folder holding licences.py> [--expect-red]
"""
import os, re, shutil, subprocess, sys, tempfile

ARGS = sys.argv[1:]
ONE = ("licences.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("A0", "L0")                                            # the app loads; the list still opens as before

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1265app_")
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
        if r.returncode not in (0, 1) or os.environ.get("S1265_WALK_DEBUG"):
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
LI = sys.modules.get("licences")
RN = sys.modules.get("renewals_one")
ck("A0 the real app loads; licences mounted", lambda: LI is not None and LI.MOUNTED)
db = sqlite3.connect(os.environ["ASSETS_DB"], timeout=20)
db.row_factory = sqlite3.Row
for u, n, r in (("walk_own_s1265", "Walk owner", "owner"), ("walk_mgr_s1265", "Walk manager", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, n, r))
db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('lic.on', 'on')")       # Shavez's switch ON, so he sees the page
A = RN.add_item(db, "Walk licence Alpha", "Clinic", "2099-01-01", remind_days=45, every_months=12, source="licences", who="walk")
P = RN.add_item(db, "Walk licence Papered", "Clinic", "2099-02-01", remind_days=45, every_months=12, source="licences", who="walk")
RN.add_paper(db, P, file="walk_made_up.pdf", who="walk")
db.execute("INSERT INTO lic_pending(what, grp, note, created_at) VALUES('Walk pending Beta', 'Clinic', 'made up', '2099-01-01 00:00:00')")
PB = db.execute("SELECT id FROM lic_pending WHERE what='Walk pending Beta'").fetchone()[0]
db.commit()


def client(uname):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
        ss["epoch"] = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
    return c


O, M = client("walk_own_s1265"), client("walk_mgr_s1265")


def page(c, path="/licences"):
    r = c.get(path)
    return r.status_code, r.get_data(as_text=True)


def upbox(h):
    """The box's own text, up to its 'kept so' fold."""
    i = h.find("id=s1265up")
    if i < 0:
        return ""
    j = h.find("No paper — kept so", i)
    k = h.find("<details class=grp", i)
    end = min(x for x in (j, k, len(h)) if x >= 0)
    return h[i:end]


def kept(h):
    i = h.find("No paper — kept so")
    return h[i:h.find("</details>", i)] if i >= 0 else ""


s0, h0 = page(O)
ck("L0 the list opens for you", lambda: s0 == 200 and "Licences &amp; agreements" in h0)
ck("B1 the box: 'Papers to upload' with Alpha (no paper) and Beta (still to add); not the papered one; your No paper buttons",
   lambda: "Papers to upload (2)" in h0 and "Walk licence Alpha" in upbox(h0) and "Walk pending Beta" in upbox(h0)
   and "Walk licence Papered" not in upbox(h0) and upbox(h0).count(">No paper</button>") == 2, lambda: upbox(h0)[:600])
r1 = O.post("/licences/nopaper/item/%d" % A, data={"on": "1"})
s1, h1 = page(O)
ck("B2 No paper on Alpha: out of the box, in 'No paper — kept so', and its Paper column says so",
   lambda: r1.status_code == 302 and "Walk licence Alpha" not in upbox(h1) and "Walk licence Alpha" in kept(h1)
   and "no paper · kept so" in h1 and "Papers to upload (1)" in h1, lambda: (r1.status_code, upbox(h1)[:300], kept(h1)[:300]))
r2 = O.post("/licences/nopaper/item/%d" % A, data={"on": "0"})
s2, h2 = page(O)
ck("B3 Undo: Alpha back in the box; the mark kept as undone (nothing deleted)",
   lambda: r2.status_code == 302 and "Walk licence Alpha" in upbox(h2) and db.execute(
       "SELECT COUNT(*) FROM lic_nopaper WHERE kind='item' AND ref=? AND undone_at IS NOT NULL", (A,)).fetchone()[0] == 1)
r3 = O.post("/licences/nopaper/pending/%d" % PB, data={"on": "1"})
s3, h3 = page(O)
ck("B4 No paper on a 'still to add' row: out of the box, in the fold", lambda: r3.status_code == 302 and "Walk pending Beta" not in upbox(h3)
   and "Walk pending Beta" in kept(h3))
sm, hm = page(M)
rm_ = M.post("/licences/nopaper/item/%d" % A, data={"on": "1"})
ck("B5 Shavez: sees the box with Add the paper, no 'No paper' button; his tap is refused",
   lambda: sm == 200 and "Walk licence Alpha" in upbox(hm) and ">No paper</button>" not in hm and rm_.status_code == 403)
r4 = O.post("/licences/%d/followup" % A, data={"text": "Walk follow-up note"})
si, hi = page(O, "/licences/%d" % A)
sl, hl = page(O)
ck("F1 a follow-up: the orange line with Done on its page, 'Follow up' beside its name on the list",
   lambda: r4.status_code == 302 and "Follow up:</b> Walk follow-up note" in hi and "Done ✓" in hi and ">Follow up</span>" in hl)
try:
    fid = db.execute("SELECT id FROM lic_followup WHERE item_id=? AND done_at IS NULL", (A,)).fetchone()
except sqlite3.Error:                                                # the old file has no follow-ups: F2 red, not a crash
    fid = None
r5 = O.post("/licences/followup/%d/done" % (fid[0] if fid else 0))
si2, hi2 = page(O, "/licences/%d" % A)
ck("F2 Done: the line is gone from the page; the note kept as done", lambda: r5.status_code == 302 and "Walk follow-up note" not in hi2.split("History")[0]
   and db.execute("SELECT COUNT(*) FROM lic_followup WHERE item_id=? AND done_at IS NOT NULL", (A,)).fetchone()[0] == 1)
O.post("/licences/nopaper/item/%d" % A, data={"on": "1"})
nid = RN.renew_item(db, A, "2100-01-01", who="walk")
db.commit()
ck("R1 renewed: 'No paper' goes with the licence to its next period", lambda: nid in LI.nopaper_map(db, "item"))
ck("M1 the S1265 block mounted (the box, the follow-up line, the three doors)", lambda: getattr(LI, "S1265_MOUNTED", False) is True)
for what, grp in (("Fire extinguisher cylinder refill", "Clinic"), ("Marg ERP licence walk", "Sanjeevni"),
                  ("Webuzo walk licence", "Clinic"), ("NK Pathology registration CMO/UPMC (5-yearly)", "NK Pathology")):
    i = RN.add_item(db, what, grp, "2099-03-01", remind_days=45, every_months=12, source="licences", who="walk")
    if what.startswith("NK"):
        LI.put_meta(db, i, kind="licence", issuer="CMO Bareilly — FOLLOW UP: walk", updated_by="walk")
db.execute("INSERT INTO lic_pending(what, grp, note, created_at) VALUES('Labmate ERP licence — DTH laptop', 'NK Pathology', '', '2099-01-01 00:00:00')")
db.commit()
try:
    d1 = LI.heal_s1265(db, dry=True)
    w1 = LI.heal_s1265(db)
    w2 = LI.heal_s1265(db)
except Exception as ex:                                              # noqa: BLE001 -- the old file has no data step: D1 red, not a crash
    d1, w1, w2 = None, [repr(ex)], None
nkr = db.execute("SELECT id FROM renewal_item WHERE closed=0 AND what LIKE 'NK Pathology registration%'").fetchone()[0]
ck("D1 the data step: 6 lines (NK fire row, 3 kept without paper, the follow-up, the issuer); the dry run says the same; a second run nothing",
   lambda: len(w1) == 6 and d1 == w1 and w2 == []
   and db.execute("SELECT COUNT(*) FROM renewal_item WHERE closed=0 AND grp='NK Pathology' AND what LIKE 'Fire extinguisher%'").fetchone()[0] == 1
   and LI.meta(db, db.execute("SELECT * FROM renewal_item WHERE id=?", (nkr,)).fetchone())["issuer"] == "CMO Bareilly"
   and len(LI.open_followups(db, nkr)) == 1, lambda: (d1, w1, w2))
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
