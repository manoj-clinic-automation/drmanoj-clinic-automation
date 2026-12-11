#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1214.py -- S1214_STATIONERY_STOCK on the LIVE SHAPE: the live app folder with the kit's stationery.py, on a COPY of the live
assets.db (sqlite backup, in a scratch folder on the box; removed after), the slip book read from the live finance.db READ ONLY.
The data step runs on the COPY; the owner's page is drawn from it. Prints item names and counts only -- no patient detail.

    python3 -B live_s1214.py --live <the app folder> --shared <the shared folder> --files <folder holding stationery.py> --db <assets.db> [--fin <finance.db>]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SRC = opt("--live", "/root/assetapp"), opt("--files"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1214live_")
    try:
        os.chmod(work, 0o700)
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        shutil.copy(os.path.join(FILES, "stationery.py"), os.path.join(app, "stationery.py"))
        SHARED = opt("--shared")
        if SHARED:
            shutil.copytree(SHARED, os.path.join(work, "shared"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__"))
        for d in ("uploads", "key", "fin"):
            os.makedirs(os.path.join(work, d))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        s = sqlite3.connect("file:%s?mode=ro" % SRC, uri=True, timeout=30)
        d = sqlite3.connect(os.path.join(work, "assets.db"))
        s.backup(d)
        d.close()
        s.close()
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=os.path.join(work, "shared" if SHARED else "noshared"),
                   SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "renewals_state.json"),
                   READER_WATCH_STATE=os.path.join(work, "rw_state.json"), READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"),
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"),
                   FINANCE_DB_FOR_STOCK=opt("--fin", "/root/finance/finance.db"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        sys.stdout.write(r.stdout)
        if r.returncode != 0:
            print("LIVE FAILED: " + (r.stderr.strip().splitlines() or ["(no message)"])[-1][:200])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import asset_register as ar                                          # noqa: E402
ST = sys.modules.get("stationery")
if ST is None or not getattr(ST, "S1214_ON", False):
    print("LIVE FAILED: stationery.py S1214 did not mount on the copy")
    sys.exit(1)
dbp = os.environ["ASSETS_DB"]
OUT = []
rc = ST.s1214_seed(dbp, out=OUT.append)
for o in OUT:
    print("  " + o)
if rc != 0:
    print("LIVE FAILED: the data step on the copy: %s" % (OUT[-1] if OUT else "?"))
    sys.exit(1)
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('live_own_s1214','Live check','owner','x',1)")
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
c = ar.app.test_client()
with c.session_transaction() as ss:
    ss["uid"] = db.execute("SELECT id FROM users WHERE username='live_own_s1214'").fetchone()[0]
    ss["epoch"] = epoch
r = c.get("/stationery")
P = r.get_data(as_text=True)
if r.status_code != 200 or "<h1>Stationery</h1>" not in P:
    print("LIVE FAILED: the page on the copy: %s%s" % (r.status_code, "" if "<h1>Stationery</h1>" in P else ", the K1 page not drawn"))
    sys.exit(1)
with ar.app.test_request_context("/stationery"):
    m = ST.s1214_model(db)
opd = next((x for x in m["num"] if x["name"] == "OPD slip"), None)
xp = next((x for x in m["num"] if x["name"] == "X-ray / procedure slip"), None)
print("  numbered: " + " . ".join("%s %s" % (x["name"], x["now"] if x["now"] is not None else "(" + x["note"] + ")") for x in m["num"]))
print("  counted: " + " . ".join("%s %s" % (x["name"], ST._s1214_n(x["now"]) if x["now"] is not None else "-") for x in m["cnt"]))
print("  regular: " + " . ".join("%s %s" % (x["name"], ST._s1214_n(x["stock"]) if x["stock"] is not None else "-") for x in m["reg"]))
print("  Lab shelf: " + " . ".join("%s %s" % (x["name"], ST._s1214_n(x["count"]) if x["count"] is not None else "-") for x in m["shelf"]))
print("LIVE: the data step and the page on a copy of the live database -- numbered %d (OPD in use %s, X-ray/procedure %s) . counted %d . regular %d . "
      "Lab shelf %d . to order %d" % (len(m["num"]), opd["now"] if opd else "-", xp["now"] if xp else "-", len(m["cnt"]), len(m["reg"]), len(m["shelf"]), m["low_n"]))
