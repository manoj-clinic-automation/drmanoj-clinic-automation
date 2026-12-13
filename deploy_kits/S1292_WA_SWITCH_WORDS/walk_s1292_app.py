#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1292_app.py -- S1292_WA_SWITCH_WORDS on the REAL scan app: the live app folder copied into a scratch folder with the given
licences.py (TO -- or the live one for the control), on a fresh database the app makes itself. Made-up logins, made-up licences (dated
2099) and a made-up file only; no patient, no row of his. Nothing leaves the process; the scratch is removed.
    python3 -B walk_s1285_app.py --live <the app folder> --shared <the shared folder> --files <folder holding licences.py> [--expect-red]
"""
import os, re, shutil, subprocess, sys, tempfile, uuid

ARGS = sys.argv[1:]
ONE = ("licences.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
STUB = """import json, os
def queue(kind, vendor, to, text, caller, db_path=None, now=None):
    if not to:
        return {"ok": False, "error": "no_number"}
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rpq_sent.jsonl")
    n = sum(1 for _ in open(p)) + 1 if os.path.exists(p) else 1
    open(p, "a").write(json.dumps({"kind": kind, "vendor": vendor, "to": to, "text": text, "caller": caller}) + "\\n")
    return {"ok": True, "id": n, "status": "queued"}
"""
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("L0",)                                            # the app loads; the list still opens as before

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1292app_")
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
        open(os.path.join(work, "rpq_stub.py"), "w").write(STUB)
        for d in ("uploads", "key", "fin"):
            os.makedirs(os.path.join(work, d))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=os.path.join(work, "shared" if SHARED else "noshared"),
                   SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "renewals_state.json"),
                   READER_WATCH_STATE=os.path.join(work, "rw_state.json"), READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"),
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"), RECEPTION_PHONE_QUEUE=os.path.join(work, "rpq_stub.py"),
                   FINANCE_RENEWALS_TOKEN=uuid.uuid4().hex, FINANCE_DB_FOR_STOCK=os.path.join(work, "fin", "finance.db"),
                   FINANCE_DB_FOR_SCANS=os.path.join(work, "fin", "finance.db"), SPINE_DB_FOR_SCANS=os.path.join(work, "fin", "none2.db"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1292_WALK_DEBUG"):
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

for u, n, r in (("walk_own_s1292", "Walk owner", "owner"), ("walk_mgr_s1292", "Walk manager", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, n, r))
db.commit()


def client(uname):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
        ss["epoch"] = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
    return c


O = client("walk_own_s1292")
r1 = O.get("/desk/month")
h1 = r1.get_data(as_text=True)
SW = sys.modules.get("switches")
ck("L0 the month page (the Switches card) opens as before", lambda: r1.status_code == 200 and "Switches" in h1)
ck("W1 the card names the switch 'Insurance WhatsApp to the agents' and says Namit and Rajesh (HICL)",
   lambda: "Insurance WhatsApp to the agents" in h1 and "Rajesh (HICL)" in h1 and ("Dr Bhawna&#39;s indemnity" in h1 or "Dr Bhawna's indemnity" in h1))
ck("W2 the old words are gone from the card; the switch is still listed once", lambda: "Insurance WhatsApp to Namit" not in h1
   and sum(1 for x in SW.REGISTRY if x[0] == "renewal_wa.on") == 1)
SW.register("renewal_wa.on", "Insurance WhatsApp to Namit", "Machines, vehicles & repairs", "old words", "off")
if hasattr(LI, "S1292_DONE"):
    LI.S1292_DONE["n"] = 1
h2 = O.get("/desk/month").get_data(as_text=True)
ck("W3 if renewals_one puts the old words back after this mount, the next page shows the new words again",
   lambda: "Insurance WhatsApp to the agents" in h2 and "Insurance WhatsApp to Namit" not in h2)
ck("W4 the switch's state is untouched (not written by this kit)", lambda: db.execute("SELECT COUNT(*) FROM settings WHERE key='renewal_wa.on'").fetchone()[0] == 0)
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = ["W1", "W2", "W3"]
    wrong = [k for k in must if RES[k]] + [k for k in RES if k not in must and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
