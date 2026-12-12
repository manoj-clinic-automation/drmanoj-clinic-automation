#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1068_app.py -- S1068_RM_UPKEEP on the REAL scan app: the live app folder (S1059 live: rm.py and its three files) copied into a
scratch folder with the given rm.py (TO -- or S1059's live rm.py for the control), on a fresh database the app makes itself. Made-up
rows only (dated 2031, made-up names). Nothing leaves the process; the scratch is removed.

    python3 -B walk_s1068_app.py --live <the app folder> --shared <the shared folder> --files <folder holding rm.py> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("A0", "F0", "R5")      # the app loads; RM-0001 is made; the card offers its own machine (S1059 never narrowed the list)

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1068app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        shutil.copy(os.path.join(FILES, "rm.py"), os.path.join(app, "rm.py"))
        SHARED = opt("--shared")
        if SHARED:
            shutil.copytree(SHARED, os.path.join(work, "shared"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__"))
        for d in ("uploads", "key"):
            os.makedirs(os.path.join(work, d))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=os.path.join(work, "shared" if SHARED else "noshared"),
                   SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "renewals_state.json"),
                   READER_WATCH_STATE=os.path.join(work, "rw_state.json"), READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"),
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"))
        os.makedirs(os.path.join(work, "fin"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        for l in r.stderr.splitlines():                              # notes first: the verdict stays the LAST line (the installer reads it)
            if "NOT mounted" in l or "S1068" in l:
                print("  stderr: " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1068_WALK_DEBUG"):
            print(r.stderr[-4000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
WORK = ARGS[ARGS.index("--inner") + 2]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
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
from flask import url_for                                            # noqa: E402

RM, RO = sys.modules.get("rm"), sys.modules.get("renewals_one")
ck("A0 the real app loads; rm.py and renewals_one.py mounted", lambda: RM is not None and RM.MOUNTED and RO is not None and RO.MOUNTED)
ck("A1 rm.py is S1068 (its link table exists)", lambda: getattr(RM, "K2", "") == "S1068" and sqlite3.connect(os.environ["ASSETS_DB"]).execute(
    "SELECT 1 FROM sqlite_master WHERE name='rm_renewal'").fetchone())
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
for c, t in (("page_of", "INTEGER"), ("mixed", "INTEGER NOT NULL DEFAULT 0")):
    try:
        db.execute("ALTER TABLE bills ADD COLUMN %s %s" % (c, t))
    except sqlite3.OperationalError:
        pass
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('walk_own_s1068','Walk owner','owner','x',1)")
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('desk.floor','2031-01-01')")
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
own = ar.app.test_client()
with own.session_transaction() as ss:
    ss["uid"] = db.execute("SELECT id FROM users WHERE username='walk_own_s1068'").fetchone()[0]
    ss["epoch"] = epoch
with ar.app.test_request_context():
    U = {"rm": url_for("s1059_rm"), "new": url_for("s1059_job_new"), "job": url_for("s1059_job", jid=0)[:-1], "save": url_for("s551_api_save"),
         "renewals": url_for("renewals"), "renewed": url_for("s890_renewed", item_id=0)[:-1]}
N = [0]


def mk(vendor, total, dk="challan", stamp=None, date="2031-03-01"):
    N[0] += 1
    cur = db.execute("INSERT INTO bills(kind, vendor, bill_no, bill_date, total_amount, status, lane, subgroup, doc_kind, challan_state, created_at, stamp_no) "
                     "VALUES('Other document',?,?,?,?,'captured','other_doc',NULL,?,?,?,?)",
                     (vendor, "W%d" % N[0], date, total, dk, "awaiting" if dk == "challan" else None, "2031-03-02 07:%02d:00" % N[0],
                      stamp or "B-%04d" % (10680 + N[0])))
    db.commit()
    return cur.lastrowid


def q(sql, a=()):
    try:
        return db.execute(sql, a).fetchall()
    except sqlite3.OperationalError:
        return []


def items():
    return q("SELECT * FROM renewal_item WHERE source='rm' ORDER BY id")


def open_rm():
    return [r for r in items() if not r["closed"]]


def form(**k):
    d = {"title": "", "trade": "machine", "place": "Generator room", "what": "", "work_date": "", "person": "", "machine": "", "for_whom": "clinic",
         "final": "", "paid": "", "paid_on": "", "repeat": "", "note": ""}
    d.update(k)
    return d


def jid_new(before):
    r = db.execute("SELECT MAX(id) FROM rm_job").fetchone()[0]
    return r if r and r > before else None


F1 = mk("Agarwal Associates", 5593, stamp="B-0368", date="2031-02-28")
first = RM.first_entries(dbp) if hasattr(RM, "first_entries") else ""
ck("F0 the first entries make RM-0001", lambda: first.startswith("first entries made: RM-0001"), lambda: first)
ck("F1 Genset service on the Renewals list: Clinic, due 28-08-2031, every 6 months, R&M's", lambda: [(r["what"], r["grp"], r["expires_on"], r["every_months"])
   for r in open_rm()] == [("Genset service", "Clinic", "2031-08-28", 6)], lambda: [tuple(r) for r in items()])
n2 = RM.sync_safe(db) if hasattr(RM, "sync_safe") else -1
db.commit()
ck("F2 a second sync makes nothing (one item)", lambda: n2 == 0 and len(open_rm()) == 1, lambda: (n2, len(open_rm())))
before_rows = len(q("SELECT id FROM renewal_item"))
m0 = db.execute("SELECT MAX(id) FROM rm_job").fetchone()[0] or 0
r = own.post(U["new"] + "?old=1&again=1", data=form(again="1", title="Genset service", work_date="01-09-2031", repeat="6"))
J2 = jid_new(m0)
old = q("SELECT * FROM renewal_item WHERE source='rm' ORDER BY id LIMIT 1")
ck("D1 'Done again': the old item renewed (closed, replaced) -- one open item, due 01-03-2032", lambda: r.status_code == 302 and J2 and len(open_rm()) == 1
   and open_rm()[0]["expires_on"] == "2032-03-01" and old[0]["closed"] == 1 and old[0]["replaced_by"] == open_rm()[0]["id"]
   and old[0]["renewed_on"] == "2031-09-01", lambda: [tuple(x) for x in items()])      # renewals_one's own Mark renewed (it records the day)
cnt_d1 = len(q("SELECT id FROM renewal_item"))
own.post(U["job"] + str(J2), data=form(title="Genset service", work_date="01-09-2031", repeat="12"))
ck("D2 the card's repeat changed to 12: the same item moves to 01-09-2032, no new row", lambda: len(q("SELECT id FROM renewal_item")) == cnt_d1
   and [(x["expires_on"], x["every_months"]) for x in open_rm()] == [("2032-09-01", 12)], lambda: [tuple(x) for x in open_rm()])
m0 = db.execute("SELECT MAX(id) FROM rm_job").fetchone()[0]
own.post(U["new"] + "?old=1", data=form(title="Fan fix", trade="electrical", place="OPD", work_date="02-03-2031"))
ck("D3 CONTROL: a job without repeat makes no item", lambda: jid_new(m0) and len(open_rm()) == 1)
m0 = db.execute("SELECT MAX(id) FROM rm_job").fetchone()[0]
own.post(U["new"] + "?old=1", data=form(title="Home AC service", trade="ac", place="Residence (Dr MK personal)", for_whom="mk", work_date="03-03-2031", repeat="6"))
JMK = jid_new(m0)
m0 = JMK or m0
own.post(U["new"] + "?old=1", data=form(title="Lab AC service", trade="ac", place="Lab (NK Pathology)", for_whom="nk", work_date="04-03-2031", repeat="3"))
JNK = jid_new(m0)
ck("D4 Dr MK's upkeep goes to Personal; NK's to NK Pathology", lambda: sorted((x["what"], x["grp"], x["expires_on"]) for x in open_rm()) ==
   [("Genset service", "Clinic", "2032-09-01"), ("Home AC service", "Personal", "2031-09-03"), ("Lab AC service", "NK Pathology", "2031-06-04")],
   lambda: [tuple(x) for x in open_rm()])
had = [x for x in open_rm() if x["what"] == "Home AC service"]
own.post(U["job"] + str(JMK), data=form(title="Home AC service", trade="ac", place="Residence (Dr MK personal)", for_whom="mk", work_date="03-03-2031", repeat=""))
ck("D5 repeat removed: its item closed", lambda: had and not [x for x in open_rm() if x["what"] == "Home AC service"])
nk_item = [x for x in open_rm() if x["what"] == "Lab AC service"]
r = own.post(U["renewed"] + str(nk_item[0]["id"]), data={"new_expiry": "2033-01-15"}) if nk_item else None
n6 = RM.sync_safe(db) if hasattr(RM, "sync_safe") else -1
db.commit()
lab = q("SELECT * FROM renewal_item WHERE closed=0 AND what='Lab AC service'")      # the renewed row is the person's own now
ck("D6 a person's Mark renewed on the Renewals page is followed: its date stands, nothing added", lambda: r.status_code in (200, 302) and n6 == 0
   and [x["expires_on"] for x in lab] == ["2033-01-15"] and RM.renewal_of(db, JNK)["id"] == lab[0]["id"], lambda: (n6, [tuple(x) for x in lab]))
own.post(U["job"] + "%d/void" % JNK)
ck("D7 a voided job: the item R&M made is closed; the one a person renewed is theirs and stays", lambda: not [x for x in open_rm() if x["what"] == "Lab AC service"]
   and len(q("SELECT id FROM renewal_item WHERE closed=0 AND what='Lab AC service'")) == 1 and RM.renewal_of(db, JNK) is None)
P = mk("Walk Fixers 1068", 900)
rr = own.post(U["save"], json={"id": P, "kind": "estimate", "dest": "rm", "rm": {"trade": "plumbing", "fw": "clinic"}})
ck("D8 the desk's Save still saves (no repeat: no item)", lambda: rr.status_code == 200 and (rr.get_json() or {}).get("ok") and len(open_rm()) == 1,
   lambda: (rr.status_code, rr.get_json()))
# ---- the cold review's fixes
m0 = db.execute("SELECT MAX(id) FROM rm_job").fetchone()[0]
own.post(U["new"] + "?old=1", data=form(title="Water tank cleaning", trade="plumbing", place="Terrace / outside", work_date="05-03-2031", repeat="4"))
JW = jid_new(m0)
own.post(U["new"] + "?old=1&again=%d" % JW, data=form(again=str(JW), title="Water tank cleaning", trade="plumbing", place="Terrace / outside", work_date="", repeat="4"))
ck("R1 a 'Done again' job not yet dated keeps the upkeep on Renewals (due 05-07-2031)", lambda: [x["expires_on"] for x in open_rm() if x["what"] == "Water tank cleaning"] == ["2031-07-05"],
   lambda: [tuple(x) for x in open_rm()])
m0 = db.execute("SELECT MAX(id) FROM rm_job").fetchone()[0]
own.post(U["new"] + "?old=1", data=form(title="Fire extinguisher refill", trade="misc", place="Reception", work_date="06-03-2031", repeat="12"))
JF = jid_new(m0)
for d in ("01-06-2031", "02-06-2031"):
    own.post(U["new"] + "?old=1&again=%d" % JF, data=form(again=str(JF), title="Fire extinguisher refill", trade="misc", place="Reception", work_date=d, repeat="12"))
fire = [x for x in open_rm() if x["what"] == "Fire extinguisher refill"]
links = q("SELECT item_id FROM rm_renewal WHERE voided_at='' AND job_id IN (SELECT id FROM rm_job WHERE again_of=?)", (JF,))
ck("R2 a double-tapped 'Done again': each job its own item, never one shared", lambda: len(fire) == 2 and len({l[0] for l in links}) == 2,
   lambda: ([tuple(x) for x in fire], [tuple(l) for l in links]))
m0 = db.execute("SELECT MAX(id) FROM rm_job").fetchone()[0]
own.post(U["new"] + "?old=1", data=form(title="Bad date job", trade="misc", place="OPD", work_date="07-03-2031", repeat="6"))
JB = jid_new(m0)
db.execute("UPDATE rm_job SET work_date='2031-02-31' WHERE id=?", (JB,))
db.commit()
own.post(U["job"] + str(J2), data=form(title="Genset service (Eicher)", work_date="01-09-2031", repeat="12"))
ck("R3 one job's unreadable date never stops the others; R7 a renamed job renames its item", lambda: [x["what"] for x in open_rm() if x["expires_on"] == "2032-09-01"]
   == ["Genset service (Eicher)"], lambda: [tuple(x) for x in open_rm()])
db.execute("UPDATE assets SET status='Sold' WHERE name='Genset — Eicher 15 kVA'")
db.commit()
hj = own.get(U["job"] + "1").get_data(as_text=True)
ck("R5 the job card still offers its own machine after it left the list (sold)", lambda: "Genset — Eicher 15 kVA</option>" in hj and ' selected>Genset — Eicher 15 kVA' in hj)
db.execute("UPDATE assets SET status='Active' WHERE name='Genset — Eicher 15 kVA'")
db.commit()
s = own.get(U["renewals"] + "?all=1")
ck("V1 the Renewals page renders and lists Genset service", lambda: s.status_code == 200 and "Genset service" in s.get_data(as_text=True), lambda: s.status_code)
h = own.get(U["rm"]).get_data(as_text=True)
ck("V2 the section's upkeep line says 'on Renewals'", lambda: "on Renewals" in h.split("id=rmupkeep")[1])
loc = db.execute("SELECT id FROM locations ORDER BY id LIMIT 1").fetchone()[0]
db.execute("INSERT INTO assets(name, location_id, category, status, contract_type, kind) VALUES('Walk licence 1068', ?, 'Document / Licence', 'Active', 'None', 'Asset')", (loc,))
db.commit()
with ar.app.test_request_context():
    from flask import g as _g
    _g.user = {"role": "owner", "display_name": "w", "username": "w"}
    ml = [n for _a, n in RM.machines(db, True)]
ck("M1 the machine list: real machines only -- the genset yes, a licence record no", lambda: "Genset — Eicher 15 kVA" in ml and "Walk licence 1068" not in ml, lambda: ml)

reds = [k for k, v in RES.items() if not v]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    bad_green = [k for k in must if RES[k]]
    bad_red = [k for k in GREEN_BOTH if not RES.get(k)]
    if bad_green or bad_red:
        print("CONTROL FAILED: green on the live files %s ; red that must stay green %s" % (bad_green, bad_red))
        sys.exit(1)
    print("CONTROL: %d went red as they must" % len(must))
    sys.exit(0)
print("WALK: %d green, %d red" % (len(RES) - len(reds), len(reds)))
sys.exit(1 if reds else 0)
