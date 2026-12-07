#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1153.py -- S1153_PETROL_AAJ_KAL on the LIVE SHAPE: a copy of the live assets.db (sqlite backup API) under TMPW, the real app
run on it with the kit's rm.py; the staff screen opened as the owner and as Shavez (the Aaj / Kal words), his Vehicles page (the per-unit line). COUNTS ONLY printed (no name, no number). The live database is opened
read-only for the copy and never written; the scratch is removed. Last line "LIVE: ..." (green) or "LIVE RED: ..." (the installer stops).

    python3 -B live_s1153.py --live <the app folder> --shared <shared> --files <folder with rm.py> --db <assets.db>
"""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SHARED, DB = opt("--live"), opt("--files"), opt("--shared"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1153live_", dir=os.environ.get("TMPW") or None)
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
        ok = (o["placed"] and o["own"] == 200 and o["own_words"] and o["staff_on"] in ("", "on", "off") and o["pk"] and o["same"]
              and (o["mgr"] in (200, 403)) and (o["mgr"] != 200 or o["mgr_words"]))
        line = ("his screen 'When filled? Today / Yesterday' %s . Shavez's screen %s%s . the staff screen switch %s . his table's per-unit line %s"
                " . nothing written %s" % ("yes" if o["own_words"] else "NO", o["mgr"], (" (Kab bhara? Aaj / Kal %s)" % ("yes" if o["mgr_words"] else "NO"))
                                            if o["mgr"] == 200 else "", o["staff_on"] or "off", "as the mock-up" if o["pk"] else "NOT as the mock-up",
                                            "yes" if o["same"] else "NO"))
        print(("LIVE: " if ok else "LIVE RED: ") + line)
        sys.exit(0 if ok else 1)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import datetime                                                      # noqa: E402
import asset_register as ar                                          # noqa: E402

RM = sys.modules.get("rm")
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=30)
db.row_factory = sqlite3.Row
cnt = lambda: [db.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0] for t in ("rm_fuel", "rm_vfuel", "rm_vreading", "rm_job")]
c0 = cnt()
setting = lambda k: (db.execute("SELECT value FROM settings WHERE key=?", (k,)).fetchone() or [""])[0]
epoch = setting("auth_epoch")


def login(role):
    u = db.execute("SELECT id FROM users WHERE role=? AND active=1 ORDER BY id LIMIT 1", (role,)).fetchone()
    c = ar.app.test_client()
    if u is not None:
        with c.session_transaction() as ss:
            ss["uid"] = u[0]
            ss["epoch"] = epoch
    return c, u is not None


own, _ = login("owner")
mgr, has_mgr = login("manager")
o = own.get("/rm/vehicles/log")
ob = o.get_data(as_text=True)
m = mgr.get("/rm/vehicles/log") if has_mgr else None
mb = m.get_data(as_text=True) if m is not None else ""
P = own.get("/rm/vehicles").get_data(as_text=True)
i0 = P.find("id=s1151")
T = P[i0:P.find("</section>", i0)] if i0 >= 0 else ""
print(json.dumps({"placed": bool(getattr(RM, "S1153_PLACED", False)) and bool(getattr(RM, "S1153_PK_PLACED", False)), "own": o.status_code,
                  "own_words": "When filled?" in ob and "Today · " in ob and "Yesterday · " in ob, "mgr": m.status_code if m is not None else 403,
                  "mgr_words": "Kab bhara?" in mb and "Aaj · " in mb and "Kal · " in mb, "staff_on": setting("rm.vehicles_staff_on"),
                  "pk": i0 > 0 and "Rs 0.00" not in T and ">Per unit</td>" in T, "same": cnt() == c0}))
