#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1150.py -- S1150_RECEPTION_FUEL_DOORS on the LIVE SHAPE: a copy of the live assets.db (sqlite backup API) under TMPW, the real app
run on it with the kit's rm.py; both switches set ON IN THE COPY ONLY; the two screens opened as the shared Reception login and as the
owner; the rest of R&M asked as reception (must be refused). COUNTS ONLY printed (no name, no number). The live database is opened
read-only for the copy and never written; the scratch is removed. Last line "LIVE: ..." (green) or "LIVE RED: ..." (the installer stops).

    python3 -B live_s1150.py --live <the app folder> --shared <shared> --files <folder with rm.py> --db <assets.db>
"""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SHARED, DB = opt("--live"), opt("--files"), opt("--shared"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1150live_", dir=os.environ.get("TMPW") or None)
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
        ok = (o["doors"] == 6 and o["two"] == 2 and all(v == 200 for v in o["owner"].values()) and o["recep_off"] == [403, 403]
              and o["recep_on"] == [200, 200] and o["picker"] and all(v == 403 for v in o["recep_rest"].values()) and o["same"])
        line = ("doors %d . two-wheelers %d . genset %s . switches today: diesel %s, vehicle screen %s . his pages %d/%d 200 . reception with "
                "the switches OFF %s . ON %s (picker %s) . the rest of R&M refused to reception %d/%d . nothing written %s"
                % (o["doors"], o["two"], "set" if o["genset"] else "NOT SET", o["was_d"] or "off", o["was_v"] or "off",
                   sum(1 for v in o["owner"].values() if v == 200), len(o["owner"]), "/".join(map(str, o["recep_off"])),
                   "/".join(map(str, o["recep_on"])), "yes" if o["picker"] else "NO",
                   sum(1 for v in o["recep_rest"].values() if v == 403), len(o["recep_rest"]), "yes" if o["same"] else "NO"))
        print(("LIVE: " if ok else "LIVE RED: ") + line)
        sys.exit(0 if ok else 1)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import asset_register as ar                                          # noqa: E402
from flask import request                                            # noqa: E402

RM = sys.modules.get("rm")
_sso0 = ar._sso_user


def _sso():
    if request.headers.get("X-Live-Reception"):                       # the portal's shared Reception login, as its SSO hands it over
        return {"id": None, "username": "reception", "display_name": "Reception", "role": "reception", "active": 1}
    return _sso0()


ar._sso_user = _sso
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=30)
db.row_factory = sqlite3.Row
setting = lambda k: (db.execute("SELECT value FROM settings WHERE key=?", (k,)).fetchone() or [""])[0]
was_d, was_v = setting("rm.diesel_on"), setting("rm.vehicles_staff_on")
cnt = lambda: [db.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0] for t in ("rm_fuel", "rm_vfuel", "rm_vreading", "rm_job")]
c0 = cnt()
u = db.execute("SELECT id FROM users WHERE role='owner' AND active=1 ORDER BY id LIMIT 1").fetchone()
epoch = setting("auth_epoch")
own = ar.app.test_client()
with own.session_transaction() as ss:
    ss["uid"] = u[0]
    ss["epoch"] = epoch
rec = ar.app.test_client()
H = {"X-Live-Reception": "1"}


def sw(v):
    for k in ("rm.diesel_on", "rm.vehicles_staff_on"):
        db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (k, v))
    db.commit()


sw("off")
off = [rec.get("/rm/fuel", headers=H).status_code, rec.get("/rm/vehicles/log", headers=H).status_code]
sw("on")
a, b = rec.get("/rm/fuel", headers=H), rec.get("/rm/vehicles/log", headers=H)
rest = {p: rec.get(p, headers=H).status_code for p in ("/rm", "/rm/vehicles", "/rm/view", "/rm/vehicles/bike", "/rm/people")}
owner = {p: own.get(p).status_code for p in ("/rm", "/rm/vehicles", "/rm/fuel", "/rm/vehicles/log")}
with ar.app.test_request_context():
    two, gs = len(RM._two(db)), RM.genset(db) is not None
print(json.dumps({"doors": len(getattr(RM, "S1150_OPENED", [])), "two": two, "genset": gs,
                  "was_d": was_d, "was_v": was_v, "recep_off": off, "recep_on": [a.status_code, b.status_code],
                  "picker": "__whoS441" in a.get_data(as_text=True) and "__whoS441" in b.get_data(as_text=True),
                  "recep_rest": rest, "owner": owner, "same": cnt() == c0}))
