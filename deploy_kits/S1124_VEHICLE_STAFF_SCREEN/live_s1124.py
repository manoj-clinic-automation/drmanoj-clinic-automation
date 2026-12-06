#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1124.py -- S1124_VEHICLE_STAFF_SCREEN on the LIVE SHAPE: a copy of the live assets.db (sqlite backup API) under TMPW, the real app run on it
with the kit's rm.py; the vehicles (made by S1120) read; the pages and the staff screen opened as the owner. COUNTS ONLY printed (no name, no
number). The live database is opened read-only for the copy and never written; the scratch is removed. Last line "LIVE: ..." (green) or
"LIVE RED: ..." (the installer stops).

    python3 -B live_s1124.py --live <the app folder> --shared <shared> --files <folder with rm.py> --db <assets.db>
"""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SHARED, DB = opt("--live"), opt("--files"), opt("--shared"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1124live_", dir=os.environ.get("TMPW") or None)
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
        ok = (o["n"] == 5 and o["switch"] in ("", "off") and all(v == 200 for v in o["pages"].values()) and o["recep"] in (302, 403)
              and o["staffbox"] and o["fuel_same"] and o["read_same"])
        line = ("vehicles %d . the staff screen %s . pages %d/%d 200 (the screen in English for you) . the Vehicles page carries the switch %s"
                " . nothing written %s"
                % (o["n"], "OFF" if o["switch"] in ("", "off") else "ON", sum(1 for v in o["pages"].values() if v == 200), len(o["pages"]),
                   "yes" if o["staffbox"] else "NO", "yes" if (o["fuel_same"] and o["read_same"]) else "NO"))
        print(("LIVE: " if ok else "LIVE RED: ") + line + ("" if o["recep"] in (302, 403) else " . reception got %s" % o["recep"]))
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
n = db.execute("SELECT COUNT(*) FROM rm_vehicle").fetchone()[0]
sw = (db.execute("SELECT value FROM settings WHERE key='rm.vehicles_staff_on'").fetchone() or [""])[0]
f0 = db.execute("SELECT COUNT(*) FROM rm_vfuel").fetchone()[0]
r0 = db.execute("SELECT COUNT(*) FROM rm_vreading").fetchone()[0]
u = db.execute("SELECT id FROM users WHERE role='owner' AND active=1 ORDER BY id LIMIT 1").fetchone()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
c = ar.app.test_client()
with c.session_transaction() as ss:
    ss["uid"] = u[0]
    ss["epoch"] = epoch
pages = {"/rm": 0, "/rm/vehicles": 0, "/rm/vehicles/log": 0, "/rm/vehicles/bike": 0}
body = {}
for p in list(pages):
    r = c.get(p)
    pages[p] = r.status_code
    body[p] = r.get_data(as_text=True)
recep = ar.app.test_client().get("/rm/vehicles/log").status_code
print(json.dumps({"n": n, "switch": sw, "pages": pages, "recep": recep,
                  "staffbox": "Staff phone screen" in body["/rm/vehicles"] and "Bike reading and petrol" in body["/rm/vehicles/log"],
                  "fuel_same": db.execute("SELECT COUNT(*) FROM rm_vfuel").fetchone()[0] == f0,
                  "read_same": db.execute("SELECT COUNT(*) FROM rm_vreading").fetchone()[0] == r0}))
