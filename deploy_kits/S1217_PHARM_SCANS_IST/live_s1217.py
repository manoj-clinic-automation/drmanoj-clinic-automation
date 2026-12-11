#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1217.py -- S1217_PHARM_SCANS_IST on the LIVE SHAPE: the live app folder with the kit's stationery.py, on a COPY of the live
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
    work = tempfile.mkdtemp(prefix="s1217live_")
    try:
        os.chmod(work, 0o700)
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        for f in ("scanapp_home.py",):
            shutil.copy(os.path.join(FILES, f), os.path.join(app, f))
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
                   FINANCE_DB_FOR_STOCK=opt("--fin", "/root/finance/finance.db"), FINANCE_DB_FOR_SCANS=opt("--fin", "/root/finance/finance.db"))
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
SH = sys.modules.get("scanapp_home")
if SH is None or not SH.MOUNTED:
    print("LIVE FAILED: scanapp_home.py S1216 did not mount on the copy")
    sys.exit(1)
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('live_own_s1217','Live check','owner','x',1)")
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
c = ar.app.test_client()
with c.session_transaction() as ss:
    ss["uid"] = db.execute("SELECT id FROM users WHERE username='live_own_s1217'").fetchone()[0]
    ss["epoch"] = epoch
out = {}
for path, word in (("/", "id=s1216tiles"), ("/stationery", "Go to — every page"), ("/pharmacy-scans", "Sanjeevni — pharmacy scans")):
    r = c.get(path)
    P = r.get_data(as_text=True)
    if r.status_code != 200 or word not in P:
        print("LIVE FAILED: %s on the copy: %s%s" % (path, r.status_code, "" if word in P else ", '%s' not drawn" % word))
        sys.exit(1)
    out[path] = P
tiles = re.findall(r'data-tile="(\w+)"', out["/"])
heads = re.findall(r"<div class=s838h>([^<]+)</div>", out["/stationery"])
with ar.app.test_request_context("/pharmacy-scans"):
    v = SH.pharm_view(db, "this", "")
print("  home: tiles " + " . ".join(tiles))
print("  goto: " + " . ".join(h.replace("&amp;", "&") for h in heads))
print("  pharm: this month %d paper(s) . not matched to Marg %d . duplicates & set aside %d . Marg %s" % (sum(len(d["rows"]) for d in v["days"]), v["unmatched"], v["asides"],
                                                                                                    "read" if v["marg_ok"] else "NOT read"))
print("  pharm: the newest scan's time (IST): %s" % next((x["hm"] + " " + x["stamp"] for d in v["days"] for x in d["rows"]), "none"))
print("LIVE: the home (%d tiles), Go to (%d groups) and the Sanjeevni scans page (%d this month) drawn on a copy of the live database" % (len(tiles), len(heads), sum(len(d["rows"]) for d in v["days"])))
