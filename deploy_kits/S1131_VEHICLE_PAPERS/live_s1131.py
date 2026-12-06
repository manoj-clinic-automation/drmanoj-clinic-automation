#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1131.py -- S1131_VEHICLE_PAPERS on the LIVE SHAPE: a copy of the live assets.db (sqlite backup API) under TMPW, the real app run on it
with the kit's rm.py + renewals_one.py; each vehicle's page opened as the owner: its papers table -- a Done ✓ for every paper the Renewals
list holds, an Open for every paper kept with its row, 'not on file yet' gone; the Renewals page carries the line that unfolds a named row.
Counts only; nothing is written. The live database is opened read-only for the copy; the scratch is removed. Last line "LIVE: ..." (green)
or "LIVE RED: ..." (the installer stops).

    python3 -B live_s1131.py --live <the app folder> --shared <shared> --files <folder with rm.py + renewals_one.py> --db <assets.db>
"""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py", "renewals_one.py")


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SHARED, DB = opt("--live"), opt("--files"), opt("--shared"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1131live_", dir=os.environ.get("TMPW") or None)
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
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"), FINANCE_RENEWALS_TOKEN="PUT-THE-TOKEN-HERE")
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app], env=env, cwd=work, capture_output=True,
                           text=True, timeout=900)
        last = (r.stdout.strip().splitlines() or [""])[-1]
        if not last.startswith("{"):
            print("LIVE RED: the run did not finish (%s)" % (r.stderr.strip().splitlines() or ["no output"])[-1][:160])
            sys.exit(1)
        o = json.loads(last)
        ok = (o["vehicles"] == 5 and all(c == 200 for c in o["codes"]) and o["done"] == o["rows"] and o["open"] == o["kept"]
              and not o["old"] and o["unfold"] and o["list"] == 200)
        print(("LIVE: " if ok else "LIVE RED: ") + "vehicle pages %d of %d open . papers on Renewals %d, Done ✓ links %d . papers kept %d, Open links %d . "
              "'not on file yet' %s . the Renewals page unfolds a named row: %s" % (sum(1 for c in o["codes"] if c == 200), o["vehicles"], o["rows"],
              o["done"], o["kept"], o["open"], "still there" if o["old"] else "gone", "yes" if o["unfold"] else "NO"))
        sys.exit(0 if ok else 1)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import asset_register as ar                                          # noqa: E402

RM = sys.modules.get("rm")
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=30)
db.row_factory = sqlite3.Row
u = db.execute("SELECT id FROM users WHERE role='owner' AND active=1 ORDER BY id LIMIT 1").fetchone()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
c = ar.app.test_client()
with c.session_transaction() as ss:
    ss["uid"] = u[0]
    ss["epoch"] = epoch
o = {"vehicles": 0, "codes": [], "rows": 0, "done": 0, "kept": 0, "open": 0, "old": False}
for v in db.execute("SELECT * FROM rm_vehicle WHERE active=1 ORDER BY sort, id").fetchall():
    o["vehicles"] += 1
    ps = RM.papers(db, v)
    o["rows"] += sum(1 for p in ps if p["row"] is not None)
    o["kept"] += sum(1 for p in ps if p.get("pid"))
    r = c.get("/rm/vehicles/%s" % v["vkey"])
    o["codes"].append(r.status_code)
    h = r.get_data(as_text=True)
    o["done"] += h.count('style="font-weight:600">Done ✓</a>')
    o["open"] += h.count('target=_blank rel=noopener>Open</a>')
    o["old"] = o["old"] or ("not on file yet" in h)
rn = c.get("/renewals?all=1").get_data(as_text=True)
o["unfold"] = "document.addEventListener('DOMContentLoaded',function(){var h=location.hash" in rn
o["list"] = c.get("/rm/vehicles").status_code
print(json.dumps(o))
