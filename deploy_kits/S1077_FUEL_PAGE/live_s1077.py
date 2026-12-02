#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1077.py -- S1077_FUEL_PAGE on the LIVE SHAPE: a copy of the live assets.db (sqlite backup API) under TMPW, the real app run on it
with the kit's rm.py; the genset set from the first entries' record (the data step); the pages opened as the owner. COUNTS ONLY
printed. The live database is opened read-only for the copy and never written; the scratch is removed. Last line "LIVE: ..." (green) or
"LIVE RED: ..." (the installer stops).

    python3 -B live_s1077.py --live <the app folder> --shared <shared> --files <folder with rm.py> --db <assets.db>
"""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SHARED, DB = opt("--live"), opt("--files"), opt("--shared"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1077live_", dir=os.environ.get("TMPW") or None)
    try:
        os.chmod(work, 0o700)
        src = sqlite3.connect("file:%s?mode=ro" % DB, uri=True, timeout=30)
        dst = sqlite3.connect(os.path.join(work, "assets.db"))
        src.backup(dst)
        src.close()
        dst.close()
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        for f in FOUR:
            shutil.copy(os.path.join(FILES, f), os.path.join(app, f))
        for d in ("uploads", "fin"):
            os.makedirs(os.path.join(work, d))
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=SHARED or os.path.join(work, "noshared"), SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "nokey"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "renewals_state.json"),
                   READER_WATCH_STATE=os.path.join(work, "rw.json"), READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"),
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app], env=env, cwd=work, capture_output=True,
                           text=True, timeout=900)
        last = (r.stdout.strip().splitlines() or [""])[-1]
        if not last.startswith("{"):
            print("LIVE RED: the run did not finish (%s)" % (r.stderr.strip().splitlines() or ["no output"])[-1][:160])
            sys.exit(1)
        o = json.loads(last)
        line = ("genset %s . refills %d (kept) . R&M jobs %d, their total the same %s . pages %d/%d 200 . the folds + the English screen %s"
                % (o["genset"], o["refills"], o["jobs"], "yes" if o["same"] else "NO",
                   sum(1 for v in o["pages"].values() if v == 200), len(o["pages"]), "yes" if o["folds"] else "NO"))
        ok = (o["gset"] and o["same"] and all(v == 200 for v in o["pages"].values()) and o["folds"]
              and o["recep"] == 403)
        print(("LIVE: " if ok else "LIVE RED: ") + line + ("" if o["recep"] == 403 else " . the reception's refill screen %s" % o["recep"]))
        sys.exit(0 if ok else 1)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import asset_register as ar                                          # noqa: E402
from flask import request, url_for                                   # noqa: E402

rm = sys.modules["rm"]
db = sqlite3.connect(os.environ["ASSETS_DB"], timeout=30)
db.row_factory = sqlite3.Row
before = sum(v["spend"] for v in rm.jobs(db, True))
gs = rm.setup_genset(db)
db.commit()
g0 = rm.genset(db)
after = sum(v["spend"] for v in rm.jobs(db, True))
own = db.execute("SELECT * FROM users WHERE role='owner' AND active=1 ORDER BY id LIMIT 1").fetchone()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
c = ar.app.test_client()
with c.session_transaction() as ss:
    ss["uid"] = own["id"]
    ss["epoch"] = epoch
_s0 = ar._sso_user
ar._sso_user = lambda: ({"id": None, "username": "livecheck", "display_name": "Livecheck", "role": "reception", "active": 1}
                        if request.headers.get("X-Live-Reception") else _s0())
with ar.app.test_request_context():
    urls = {"rm": url_for("s1059_rm"), "view": url_for("s1059_view"), "fuel": url_for("s1072_fuel"), "front": url_for("dashboard"),
            "intake": url_for("intake")}
    if g0 is not None:
        urls["genset"] = url_for("asset_view", aid=g0["id"])
    _f1 = db.execute("SELECT MIN(id) FROM rm_fuel WHERE voided_at='' AND slip_file=''").fetchone()[0]
    if _f1:
        urls["scan"] = url_for("s1077_scan", fid=_f1)
pages = {k: c.get(u).status_code for k, u in urls.items()}
gp = c.get(urls["genset"]).get_data(as_text=True) if g0 is not None else ""
recep = ar.app.test_client().get(urls["fuel"], headers={"X-Live-Reception": "1"}).status_code
print(json.dumps({"genset": ("machine %d" % g0["id"]) if g0 is not None else "NOT SET (%s)" % gs[:60], "gset": g0 is not None,
                  "refills": db.execute("SELECT COUNT(*) FROM rm_fuel").fetchone()[0], "jobs": len(rm.jobs(db, True)),
                  "same": before == after, "off": not rm.diesel_on(db), "pages": pages, "recep": recep,
                  "folds": ("s1072fuel" in gp and "s1072service" in gp and "Tank before the refill (%)" in c.get(urls["fuel"]).get_data(as_text=True))}))
