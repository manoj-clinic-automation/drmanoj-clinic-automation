#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1228.py -- S1228_RM_UPKEEP_LOGS on the LIVE SHAPE: a copy of the live assets.db (sqlite backup API) under TMPW, the real app
run on it with the kit's rm.py; the R&M list view's Recurring upkeep and the
R&M page opened as the owner and as Shavez: the machines' service-log next-due rows counted; nothing written. COUNTS ONLY printed (no name, no number).
"""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SHARED, DB = opt("--live"), opt("--files"), opt("--shared"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1228live_", dir=os.environ.get("TMPW") or None)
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
        ok = o["k"] and o["own"] == 200 and o["page"] == 200 and o["mgr"] in (200, 403, -1) and o["still"] and o["shown"] == o["lu"]
        line = ("Recurring upkeep for Dr Manoj: %s from the R&M repeat jobs + %s from the machines' service logs (earliest next due %s%s) . "
                "Needs attention: %s service-log line%s . Shavez %s . nothing written %s"
                % (o["up"], o["lu"], o["first"] or "none", (" · " + o["first_name"]) if o["first_name"] else "", o["need"], "" if o["need"] == 1 else "s",
                   {200: "opens it", 403: "not open to him (rm.on off)", -1: "no manager login"}.get(o["mgr"], "WRONG %s" % o["mgr"]), "yes" if o["still"] else "NO"))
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
T = ("rm_fuel", "rm_vfuel", "rm_vreading", "service_logs", "bills", "assets", "renewal_item", "rm_job_paper", "rm_contact")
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


own, _ = login("owner")
mgr, has_mgr = login("manager")
T = ("rm_job", "bills", "service_logs", "renewal_item", "rm_person", "rm_contact")
cnt = lambda: [db.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0] for t in T]   # noqa: E731
c0 = cnt()
r = own.get("/rm?view=list")
h = r.get_data(as_text=True)
i = h.find("<section id=rmupkeep>")
sec = h[i:h.find("</section>", i)] if i >= 0 else ""
m1 = re.search(r"Recurring upkeep \((\d+)\)", sec)
m2 = re.search(r"service logs \((\d+)\)", sec)
with ar.app.test_request_context("/"):
    from flask import g
    g.user = {"role": "owner", "display_name": "live"}
    lu = RM.s1228_log_upkeep(db, True)
    up = RM.upkeep(db, True, RM.jobs(db, True))
pg = own.get("/rm")
ph = pg.get_data(as_text=True)
mg = mgr.get("/rm?view=list").status_code if has_mgr else -1
print(json.dumps({"k": getattr(RM, "K19", "") == "S1228" and getattr(RM, "K18", "") == "S1227" and RM.S1228_PLACED, "own": r.status_code, "page": pg.status_code,
                  "mgr": mg, "up": len(up), "lu": len(lu), "shown": int(m2.group(1)) if m2 else 0, "first": lu[0]["due"] if lu else "",
                  "first_name": (lu[0]["name"].split(" \u2014 ")[0] if lu else ""), "need": ph.count("(service log)"), "still": cnt() == c0}))
