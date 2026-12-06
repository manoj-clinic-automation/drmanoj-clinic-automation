#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1126.py -- S1126_TRACKER_DOOR on the LIVE SHAPE: a copy of the live assets.db (sqlite backup API) under TMPW, the real app run on it
with the kit's rm.py and a made-up token; the tracker vehicle found by its own ending (read from the copy, never typed here); one made-up
row for today posted through the door ON THE COPY, then the same again (nothing new); the pages opened as the owner. Counts and the
vehicle's plate ending only. The live database is opened read-only for the copy and never written; the scratch is removed. Last line "LIVE: ..." (green) or
"LIVE RED: ..." (the installer stops).

    python3 -B live_s1126.py --live <the app folder> --shared <shared> --files <folder with rm.py> --db <assets.db>
"""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SHARED, DB = opt("--live"), opt("--files"), opt("--shared"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1126live_", dir=os.environ.get("TMPW") or None)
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
        ok = (o["n"] == 5 and o["tracked"] == 1 and o["ending"] and all(v == 200 for v in o["pages"].values()) and o["first"] == [200, 1]
              and o["again"] == [200, 1] and o["bad"] == 401)
        line = ("vehicles %d . on the tracker %d (the scooty, ending ..%s) . a made-up row for today through the door: saved %s, again same %s"
                " . no token 401: %s . pages %d/%d 200 . tracker days already %d"
                % (o["n"], o["tracked"], o["ending"] or "NONE", o["first"][1], o["again"][1], "yes" if o["bad"] == 401 else "NO",
                   sum(1 for v in o["pages"].values() if v == 200), len(o["pages"]), o["had"]))
        print(("LIVE: " if ok else "LIVE RED: ") + line)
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
T = [v for v in db.execute("SELECT * FROM rm_vehicle WHERE km_source='tracker'").fetchall()]
end = ((T[0]["tracker_dev"] or T[0]["last4"] or "") if T else "")
had = db.execute("SELECT COUNT(*) FROM rm_vreading WHERE source='tracker' AND voided_at=''").fetchone()[0]
u = db.execute("SELECT id FROM users WHERE role='owner' AND active=1 ORDER BY id LIMIT 1").fetchone()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
c = ar.app.test_client()
with c.session_transaction() as ss:
    ss["uid"] = u[0]
    ss["epoch"] = epoch
TOK = {"X-Finance-Renewals": "PUT-THE-TOKEN-HERE"}
day = RM._today().isoformat()
d = ar.app.test_client()
r1 = d.post("/rm/vehicles/api/tracker", json={"rows": [{"dev": end, "day": day, "km": 0.1}]}, headers=TOK)
r2 = d.post("/rm/vehicles/api/tracker", json={"rows": [{"dev": end, "day": day, "km": 0.1}]}, headers=TOK)
r3 = d.post("/rm/vehicles/api/tracker", json={"rows": []})
j1, j2 = r1.get_json(silent=True) or {}, r2.get_json(silent=True) or {}
pages = {"/rm/vehicles": 0, "/rm/vehicles/scooty": 0, "/rm/vehicles/bike": 0}
for p in list(pages):
    pages[p] = c.get(p).status_code
print(json.dumps({"n": n, "tracked": len(T), "ending": end, "had": had, "first": [r1.status_code, j1.get("saved")],
                  "again": [r2.status_code, j2.get("same")], "bad": r3.status_code, "pages": pages}))
