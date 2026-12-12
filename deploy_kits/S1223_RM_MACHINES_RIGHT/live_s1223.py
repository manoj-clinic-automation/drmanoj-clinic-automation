#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1223.py -- S1223_RM_MACHINES_RIGHT on the LIVE SHAPE: a copy of the live assets.db (sqlite backup API) under TMPW, the real app
run on it with the kit's rm.py; the quick-log screen opened as the owner (the real machines in their groups), Shavez refused while his switch
is absent, ONE made-up service (2031 names) saved on the COPY and read back on its job card and the R&M page. COUNTS ONLY printed (no name,
no number). The live database is opened
read-only for the copy and never written; the scratch is removed. Last line "LIVE: ..." (green) or "LIVE RED: ..." (the installer stops).

    python3 -B live_s1223.py --live <the app folder> --shared <shared> --files <folder with rm.py> --db <assets.db>
"""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SHARED, DB = opt("--live"), opt("--files"), opt("--shared"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1223live_", dir=os.environ.get("TMPW") or None)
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
        ok = (o["placed"] and o["own"] == 200 and o["groups"] == 7 and o["items"] >= 4 and o["mgr"] in (403, 200, -1) and o["save"] == 302
              and o["job"] and o["card"] and o["page"] and o["others"] and o["cols"])
        line = ("the data step on the copy: " + o.get("dstep", "?") + " . the screen for Dr Manoj: %d machines and places in 7 groups (%s) . %d saved names . Shavez %s . one made-up service saved on the copy: "
                "job card line %s, '+ Log a service' on the R&M page %s . nothing else written %s"
                % (o["items"], o["by"], o["people"], "refused (switch off)" if o["mgr"] == 403 else ("opens (switch on)" if o["mgr"] == 200 else ("no manager login" if o["mgr"] == -1 else "WRONG %s" % o["mgr"])),
                   "yes" if o["card"] else "NO", "yes" if o["page"] else "NO", "yes" if o["others"] else "NO"))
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
T = ("rm_fuel", "rm_vfuel", "rm_vreading", "service_logs", "bills", "assets", "renewal_item", "rm_job_paper")
cnt = lambda: [db.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0] for t in T]   # noqa: E731
c0 = cnt()
j0 = db.execute("SELECT COUNT(*) FROM rm_job").fetchone()[0]
setting = lambda k: (db.execute("SELECT value FROM settings WHERE key=?", (k,)).fetchone() or [""])[0]   # noqa: E731
epoch = setting("auth_epoch")


def login(role):
    u = db.execute("SELECT id FROM users WHERE role=? AND active=1 ORDER BY id LIMIT 1", (role,)).fetchone()
    c = ar.app.test_client()
    if u is not None:
        with c.session_transaction() as ss:
            ss["uid"] = u[0]
            ss["epoch"] = epoch
    return c, u is not None


RM.ensure(db)
_reg = RM.s1223_register(db)
_ups = RM._s1223_ups_safe(db)
db.commit()
DSTEP = "renamed %d . added %d . UPS batteries %d" % (len([x for x in _reg if x.startswith("renamed")]), len([x for x in _reg if x.startswith("added")]),
                                                    len([x for x in _ups if "battery fitted" in x]))
c0 = cnt()
j0 = db.execute("SELECT COUNT(*) FROM rm_job").fetchone()[0]
own, _ = login("owner")
mgr, has_mgr = login("manager")
r = own.get("/rm/log")
h = r.get_data(as_text=True)
m = re.search(r"var D = (\{.*?\});\n", h, re.S)
D = json.loads(m.group(1)) if m else {"groups": [], "items": [], "people": []}
by = {}
for it in D["items"]:
    by[it["g"]] = by.get(it["g"], 0) + 1
qon = setting("rm.quick_on") == "on"
mg = (mgr.get("/rm/log").status_code if has_mgr else -1)
mg = -1 if not has_mgr else (403 if (mg == 403 and not qon) else (200 if (mg == 200 and qon) else mg))
first = next((it for it in D["items"] if it["g"] == "printers"), D["items"][0] if D["items"] else None)
sv = own.post("/rm/log", data={"item": first["k"] if first else "", "work": [D["groups"][0][2][0] if first and first["g"] == "printers" else "Other"],
                               "other": "Live-shape check 2031", "who": "new", "new_name": "Live shape walk 2031", "new_mobile": "9" + "4" * 9,
                               "parts": "1", "service": "1", "mode": "cash", "fw": first["fw"] if first else "clinic", "go": "save"}) if first else None
j = db.execute("SELECT * FROM rm_job ORDER BY id DESC LIMIT 1").fetchone()
okjob = j is not None and db.execute("SELECT COUNT(*) FROM rm_job").fetchone()[0] == j0 + 1 and j["quick"] == 1 and j["final_amount"] == 2
card = okjob and "From the quick log" in own.get("/rm/job/%d" % j["id"]).get_data(as_text=True)
page = "+ Log a service" in own.get("/rm").get_data(as_text=True)
cols = {"works", "parts_rs", "service_rs", "slip_file", "quick"} <= {x[1] for x in db.execute("PRAGMA table_info(rm_job)")}
print(json.dumps({"placed": getattr(RM, "K15", "") == "S1223" and bool(getattr(RM, "S1223_T_PLACED", False)), "own": r.status_code,
                  "groups": len(D["groups"]), "items": len(D["items"]), "by": " . ".join("%s %d" % (k, by.get(k, 0)) for k, _l, _w in D["groups"]),
                  "people": len(D["people"]), "mgr": mg, "save": sv.status_code if sv is not None else 0, "job": okjob, "card": card, "page": page,
                  "others": cnt() == c0, "dstep": DSTEP, "cols": cols}))
