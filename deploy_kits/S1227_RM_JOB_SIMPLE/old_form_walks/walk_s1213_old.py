#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1213_app.py -- S1213_RM_TOP_BLOCK on the REAL scan app: the live app folder copied into a scratch folder with the given
rm.py (TO -- or the live one for the control), on a fresh database the app makes itself. Made-up rows only (dated 2031). Nothing leaves
the process; the scratch is removed.

    python3 -B walk_s1213_app.py --live <the app folder> --shared <the shared folder> --files <folder holding rm.py> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
# green on the live file too: the app loads, the vehicles, the same meter reading accepted (as today)
GREEN_BOTH = ("A0", "F0", "M2")

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1213app_")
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
            if "NOT mounted" in l or "S1213" in l or "NOT opened" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1213_WALK_DEBUG"):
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
from flask import request                                            # noqa: E402

RM = sys.modules.get("rm")
ck("A0 the real app loads; rm.py mounted", lambda: RM is not None and RM.MOUNTED)
ck("A1 rm.py is S1213; the vehicle page and the machine fold re-bound", lambda: getattr(RM, "K11", "") == "S1213" and RM.S1213_V_PLACED and RM.S1213_F_PLACED)
if RM is not None:
    RM.TODAY = datetime.date(2031, 3, 10)
_sso0 = ar._sso_user


def _walk_sso():
    k = request.headers.get("X-Walk-Staff")
    if k:
        return {"id": None, "username": k, "display_name": k.title(), "role": "reception", "active": 1}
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
for u, n, r in (("walk_own_s1213", "Walk owner", "owner"), ("walk_mgr_s1213", "Walk manager", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, n, r))
for k in ("rm.on", "rm.vehicles_staff_on"):
    db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,'on')", (k,))
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(uname):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


def html(r):
    return r.get_data(as_text=True)


own, mgr = client("walk_own_s1213"), client("walk_mgr_s1213")
seed = RM.seed_vehicles(dbp) if hasattr(RM, "seed_vehicles") else ""
V = {r["vkey"]: r for r in db.execute("SELECT * FROM rm_vehicle")}
ck("F0 the five vehicles are set up (made-up)", lambda: len(V) == 5, lambda: seed)
SC = V["scooty"]
AID = SC["asset_id"]
VP = "/rm/vehicles/scooty?ym=2031-03"
MP = "/assets/%d" % AID


def blk(h):
    i = h.find("id=s1213top")
    return h[i:h.find("</section>", i)] if i >= 0 else ""


P = html(own.get(VP))
ck("T1 the scooty page: 'Repairs & upkeep' under the title, above the month and the running table; the old bottom section and 'every 6 months' gone",
   lambda: 0 < P.find("id=s1213top") < P.find("<span>Month:</span>") < P.find("Running &amp; fuel") and "<h3>Service &amp; repairs</h3>" not in P
   and "every 6 months" not in P and "No repair or service recorded yet." in blk(P), lambda: re.sub(r"<[^>]+>", " ", P[:3000])[-900:])
# his way of 09-Dec: the machine page's Service log, with a next due date (the real route)
r = own.post(MP + "/service", data={"log_date": "2031-03-09", "work": "Engine seize", "svc_type": "Repair", "cost": "500", "done_by": "Bahadur",
                                     "part_replaced": "Engine oil", "next_due": "2031-04-09"})
it = lambda: db.execute("SELECT * FROM renewal_item WHERE source='rm_log' AND closed=0").fetchall()
ck("T2 the Service-log save (the machine page's own form) makes ONE Renewals item: group Vehicle, 09-04-2031, every 1 month",
   lambda: r.status_code in (200, 302) and len(it()) == 1 and it()[0]["grp"] == "Vehicle" and it()[0]["expires_on"] == "2031-04-09"
   and int(it()[0]["every_months"]) == 1 and "Engine seize" in it()[0]["what"], lambda: (r.status_code, [dict(x) for x in it()]))
B = blk(html(own.get(VP)))
ck("T3 the block shows it: Engine seize — repair · part: engine oil, Bahadur, Rs 500, next due 09-04-2031 every 1 month, on Renewals; amber (30 days)",
   lambda: "Engine seize — repair · part: engine oil" in B and "Bahadur" in B and "Rs 500" in B and "09-04-2031" in B and "every 1 month" in B
   and "on Renewals" in B and "#FFF4E5" in B and "service log" in B, lambda: re.sub(r"<[^>]+>", " ", B)[:900])
db.execute("INSERT INTO rm_job(title, trade, place, work_date, asset_id, asset_created_at, for_whom, final_amount, paid_mode, repeat_months, made_by, made_at) "
           "VALUES('Walk service 2031', 'machine', 'Vehicle', '2031-03-01', ?, ?, 'clinic', 300, 'cash', 2, 'walk', '2031-03-01 10:00:00')",
           (AID, SC["asset_created_at"]))
db.commit()
RM.sync_safe(db)
db.commit()
r = own.post(MP + "/service", data={"log_date": "2031-03-10", "work": "Brake shoe", "svc_type": "Repair", "cost": "250", "done_by": "Bahadur",
                                     "next_due": "2031-05-20"})
o = it()
ck("T4 a newer Service log moves the item on: one open item, 20-05-2031; the old row kept closed (history)",
   lambda: len(o) == 1 and o[0]["expires_on"] == "2031-05-20" and db.execute("SELECT COUNT(*) FROM renewal_item WHERE source='rm_log' AND closed=1").fetchone()[0] == 1,
   lambda: [dict(x) for x in db.execute("SELECT id, expires_on, closed, source FROM renewal_item WHERE source='rm_log'")])
B = blk(html(own.get(VP)))
TB = lambda: B[B.find("<table"):]                                    # noqa: E731
ck("T5 both kinds in one list, newest first (Brake shoe 10-03, Engine seize 09-03, the R&M job 01-03 with its link); next due the earliest = 01-05-2031 Walk service",
   lambda: 0 < TB().find("Brake shoe") < TB().find("Engine seize") < TB().find("Walk service 2031") and "/rm/job/" in TB() and "R&amp;M job" in B
   and "01-05-2031" in B and B.find("01-05-2031") < B.find("Last repair") and "#FFF4E5" not in B and "This year Rs 1,050" in B,
   lambda: (B.find("Brake shoe"), B.find("Engine seize"), B.find("Walk service 2031"), "/rm/job/" in B, "R&amp;M job" in B, B.find("01-05-2031"), B.find("Last repair"), "#FFF4E5" in B, "This year Rs 1,050" in B))
M = html(own.get(MP))
ck("T6 the machine page: the block at the top (before the cover line and the details); the R&M 'Service & repairs' fold gone",
   lambda: 0 < M.find("id=s1213top") < M.find("<div class=grid>") and "id=s1072service" not in M and "Brake shoe" in blk(M)
   and "All repairs of this machine" in M, lambda: re.sub(r"<[^>]+>", " ", M[:2500])[-700:])
L = html(own.get("/rm/vehicles?ym=2031-03"))
ck("T7 the Vehicles list card reads the logs: last 10-03-2031, next 01-05-2031",
   lambda: "Service: last 10-03-2031 · next <b>01-05-2031</b>" in L, lambda: L[L.find("Service: last"):][:300])
J = html(own.get("/rm/job/new?old=1&machine=%d" % AID))
ck("T8 '+ Repair / service' opens the job form with this machine chosen", lambda: ('<option value="%d" selected>' % AID) in J,
   lambda: J[J.find("name=machine"):][:300])
db.execute("INSERT INTO rm_vreading(vehicle_id, day, meter, source, by_whom, by_role, at) VALUES(?, '2031-03-09', 5040, 'meter', 'walk', 'manager', 'x')", (V["bike"]["id"],))
db.commit()
r = mgr.post("/rm/vehicles/log", data={"meter": "5000", "go": "save"})
ck("M1 a lower bike reading is refused, in Devanagari: 'रीडिंग 5000 पिछली 5040 (09-03-2031) से कम है — सही रीडिंग लिखें।'",
   lambda: "रीडिंग 5000 पिछली 5040 (09-03-2031) से कम है — सही रीडिंग लिखें।" in html(r)
   and db.execute("SELECT COUNT(*) FROM rm_vreading WHERE meter=5000").fetchone()[0] == 0, lambda: html(r)[html(r).find("note"):][:300])
r = mgr.post("/rm/vehicles/log", data={"meter": "5040", "go": "save"})
ck("M2 the same reading as yesterday is saved (0 km)", lambda: db.execute("SELECT COUNT(*) FROM rm_vreading WHERE meter=5040 AND day='2031-03-10' AND voided_at=''").fetchone()[0] == 1)
nid, o2 = None, []
try:                                                                 # on the live file (the control) there is no item and no link table
    o = it()[0]
    ro = sys.modules["renewals_one"]
    nid = ro.renew_item(db, o["id"], "2031-06-30", who="walk owner", source="done")
    db.commit()
    RM.sync_safe(db)
    db.commit()
    o2 = db.execute("SELECT i.* FROM rm_logrenewal l JOIN renewal_item i ON i.id=l.item_id WHERE l.voided_at='' AND i.closed=0").fetchall()
except Exception as _e:                                              # noqa: BLE001
    print("  (T9 set-up: %r)" % _e)
ck("T9 his Done on the Renewals page is followed, never overruled: the link moves to his row, 30-06-2031, nothing else open from the logs",
   lambda: len(o2) == 1 and o2[0]["id"] == nid and o2[0]["expires_on"] == "2031-06-30" and len(it()) == 0, lambda: [dict(x) for x in o2])
db.execute("UPDATE service_logs SET next_due=NULL WHERE asset_id=?", (AID,))
db.commit()
RM.sync_safe(db)
db.commit()
ck("T10 no log names a date any more: the link is ended; his own Done row stays his (only an 'rm_log' row is ever closed)",
   lambda: db.execute("SELECT COUNT(*) FROM rm_logrenewal WHERE voided_at=''").fetchone()[0] == 0 and len(it()) == 0
   and db.execute("SELECT closed FROM renewal_item WHERE id=?", (nid,)).fetchone()[0] == 0)
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
