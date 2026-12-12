#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1221.py -- S1221_RM_PAGE_BATCH on the LIVE SHAPE: a copy of the live assets.db (sqlite backup API) under TMPW, the real app
run on it with the kit's rm.py; the reworked R&M page opened as the owner (its groups, its 'Needs attention'), the list view, Shavez's view,
ONE made-up batch row (2031 names) saved on the COPY. COUNTS ONLY printed (no name, no number).
"""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SHARED, DB = opt("--live"), opt("--files"), opt("--shared"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1221live_", dir=os.environ.get("TMPW") or None)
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
        ok = (o["k"] and o["own"] == 200 and o["groups"] == 7 and o["list"] == 200 and o["mgr"] in (200, 403, -1) and o["batch"] == 302
              and o["job"] and o["others"])
        line = ("the reworked page for Dr Manoj: 7 groups (%s machines and places) . Needs attention %s . the list view %s . Shavez %s . one made-up "
                "batch row saved on the copy %s . nothing else written %s"
                % (o["items"], o["need"] or "none", "opens" if o["list"] == 200 else "NO %s" % o["list"],
                   {200: "sees it", 403: "not open to him (rm.on off)", -1: "no manager login"}.get(o["mgr"], "WRONG %s" % o["mgr"]),
                   "yes" if o["job"] else "NO", "yes" if o["others"] else "NO"))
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
r = own.get("/rm")
h = r.get_data(as_text=True)
m = re.search(r'id=need><summary class=sum><span><b class=ar>Needs attention</b> <span[^>]*>· ([^<]*)</span>', h)
need = re.sub(r"\d{4,}", "#", m.group(1)) if m else ""
mq = re.search(r"var Q = (\{.*?\});\n", h, re.S)
Q = json.loads(mq.group(1)) if mq else {"items": []}
lst = own.get("/rm?view=list").status_code
mg = mgr.get("/rm").status_code if has_mgr else -1
it = next((i for i in Q["items"] if i["g"] == "printers"), Q["items"][0] if Q["items"] else None)
b = own.post("/rm/batch", data={"n": "2", "r0_day": "", "r0_item": it["k"] if it else "", "r0_works": "Live-shape check 2031", "r0_who": "Live shape walk 2031",
                                "r0_mobile": "9" + "4" * 9, "r0_parts": "1", "r0_service": "1", "r0_fw": it["fw"] if it else "clinic", "r0_mode": "cash", "r1_day": "01-01"},
             content_type="multipart/form-data") if it else None
j = db.execute("SELECT * FROM rm_job ORDER BY id DESC LIMIT 1").fetchone()
okjob = j is not None and db.execute("SELECT COUNT(*) FROM rm_job").fetchone()[0] == j0 + 1 and j["final_amount"] == 2 and j["quick"] == 1
c1 = cnt()
print(json.dumps({"k": getattr(RM, "K13", "") == "S1221" and getattr(RM, "K14", "") == "S1222", "own": r.status_code, "groups": h.count("<details class=card data-g="),
                  "items": len(Q["items"]), "need": need, "list": lst, "mgr": mg, "batch": b.status_code if b is not None else 0, "job": okjob,
                  "others": c1[:-1] == c0[:-1] and c1[-1] - c0[-1] in (0, 1)}))
