#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1215.py -- S1215_STATIONERY_SETS_ORDER on the LIVE SHAPE: the live app folder with the kit's stationery.py, on a COPY of the live
assets.db (sqlite backup, in a scratch folder on the box; removed after), the slip book read from the live finance.db READ ONLY.
No data step: the sets page and the demand order are drawn from the COPY. Prints item names and counts only -- no patient detail.

    python3 -B live_s1214.py --live <the app folder> --shared <the shared folder> --files <folder holding stationery.py> --db <assets.db> [--fin <finance.db>]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SRC = opt("--live", "/root/assetapp"), opt("--files"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1215live_")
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
if ST is None or not getattr(ST, "S1215_ON", False):
    print("LIVE FAILED: stationery.py S1215 did not mount on the copy")
    sys.exit(1)
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('live_own_s1215','Live check','owner','x',1)")
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
c = ar.app.test_client()
with c.session_transaction() as ss:
    ss["uid"] = db.execute("SELECT id FROM users WHERE username='live_own_s1215'").fetchone()[0]
    ss["epoch"] = epoch
out = {}
for path, word in (("/stationery", "<h1>Stationery</h1>"), ("/stationery/sets", "The monthly sets"), ("/stationery/order", "Demand order — Variety Stationers")):
    r = c.get(path)
    P = r.get_data(as_text=True)
    if r.status_code != 200 or word not in P:
        print("LIVE FAILED: %s on the copy: %s" % (path, r.status_code))
        sys.exit(1)
    out[path] = P
with ar.app.test_request_context("/stationery/order"):
    rows = ST.s1215_order_rows(db)
    sets = ST.s1215_sets(db)
print("  order: %d item(s) at or below 'Order at' (%s)" % (len([r for r in rows if r["is_low"]]), " . ".join(r["name"] for r in rows if r["is_low"]) or "none set yet"))
print("  sets: " + " . ".join("%s %d item(s)" % (s["word"], len(s["lines"])) for s in sets["sets"]))
print("LIVE: the Stationery page, the sets and the demand order drawn on a copy of the live database -- %d item(s) on the order list, %d to order now; "
      "the counts card reads 'used since the count before': %s" % (len(rows), len([r for r in rows if r["is_low"]]),
                                                                 "yes" if "used since the count before" in out["/stationery"] else "no count this month"))
