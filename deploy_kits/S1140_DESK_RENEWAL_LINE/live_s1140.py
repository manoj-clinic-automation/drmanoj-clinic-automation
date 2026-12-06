#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1140.py -- S1140_DESK_RENEWAL_LINE on the LIVE SHAPE: a copy of the live assets.db (sqlite backup API) under TMPW, the real app
run on it with the kit's sorting_desk.py and renewals_one.py. Every paper on the desk's waiting list is opened as the owner and as a manager
(the desk's own door); the lines are counted and named (stamp -> the row, numbers cut to their last 4); a Vehicle / Personal row never
named to a manager; the Renewals page drawn ('show all') with the pick reader; one Not this tapped ON THE COPY (when a line shows) and the
line gone. Nothing of a paper changes. The live database is opened read-only for the copy and never written; the scratch is removed.
Last line "LIVE: ..." (green) or "LIVE RED: ..." (the installer stops).

    python3 -B live_s1140.py --live <the app folder> --shared <shared> --files <folder with the two files> --db <assets.db>
"""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
TWO = ("sorting_desk.py", "renewals_one.py")


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SHARED, DB = opt("--live"), opt("--files"), opt("--shared"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1140live_", dir=os.environ.get("TMPW") or None)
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
        for f in TWO:
            shutil.copy(os.path.join(FILES, f), os.path.join(app, f))
        for d in ("uploads", "fin"):
            os.makedirs(os.path.join(work, d))
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=SHARED or os.path.join(work, "noshared"), SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "nokey"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "renewals_state.json"),
                   READER_WATCH_STATE=os.path.join(work, "rw.json"), READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"),
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY", "FINANCE_RENEWALS_TOKEN"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app], env=env, cwd=work, capture_output=True,
                           text=True, timeout=900)
        last = (r.stdout.strip().splitlines() or [""])[-1]
        if not last.startswith("{"):
            print("LIVE RED: the run did not finish (%s)" % (r.stderr.strip().splitlines() or ["no output"])[-1][:160])
            sys.exit(1)
        o = json.loads(last)
        ok = (o["page"] == 200 and o["pick_reader"] and o["errors"] == 0 and o["mgr_private"] == 0 and o["same"]
              and (not o["lines"] or (o["no"] == 200 and o["gone"])))
        line = ("desk papers %d (owner) / %d (manager) . with a renewal line %d%s . for the manager %d . a Vehicle/Personal row to the manager %d . "
                "open errors %d . papers unchanged %s . Renewals page %d, pick reader %s . Not this on the copy: %s"
                % (o["papers"], o["mpapers"], len(o["lines"]), (" (" + "; ".join(o["lines"][:6]) + ")") if o["lines"] else "", o["mlines"],
                   o["mgr_private"], o["errors"], "yes" if o["same"] else "NO", o["page"], "yes" if o["pick_reader"] else "NO",
                   ("line gone" if o["gone"] else "FAILED %s" % o["no"]) if o["lines"] else "no line to try"))
        print(("LIVE: " if ok else "LIVE RED: ") + line)
        sys.exit(0 if ok else 1)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import asset_register as ar                                          # noqa: E402

SD, RO = sys.modules.get("sorting_desk"), sys.modules.get("renewals_one")
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=30)
db.row_factory = sqlite3.Row
RO.ensure(db)
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(role):
    u = db.execute("SELECT id FROM users WHERE role=? AND active=1 ORDER BY id LIMIT 1", (role,)).fetchone()
    if u is None:
        return None
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = u[0]
        ss["epoch"] = epoch
    return c


snap = db.execute("SELECT COUNT(*), COALESCE(SUM(length(COALESCE(vendor,''))+length(COALESCE(subgroup,''))+length(COALESCE(status,''))+length(COALESCE(lane,''))),0) FROM bills").fetchone()
items = {r["id"]: r for r in db.execute("SELECT id, what, grp FROM renewal_item")}
o = {"papers": 0, "mpapers": 0, "lines": [], "mlines": 0, "mgr_private": 0, "errors": 0, "no": 0, "gone": False}
own, mgr = client("owner"), client("manager")
first = None
for who, c in (("owner", own), ("manager", mgr)):
    if c is None:
        continue
    lst = c.get("/desk/api/list").get_json() or {}
    ids = [p["id"] for p in (lst.get("papers") or [])]
    o["papers" if who == "owner" else "mpapers"] = len(ids)
    for i in ids:
        r = c.get("/desk/api/paper/%d" % i)
        j = r.get_json(silent=True) or {}
        if r.status_code != 200 or not j.get("ok"):
            o["errors"] += 1
            continue
        rn = j.get("ren")
        if not rn:
            continue
        it = items.get(rn.get("item"))
        if who == "owner":
            o["lines"].append("%s -> %s" % (j.get("stamp"), RO.mask(it["what"]) if it else "?"))
            first = first or (i, rn)
        else:
            o["mlines"] += 1
            if it is not None and it["grp"] in RO.OWNER_ONLY:
                o["mgr_private"] += 1
p = own.get("/renewals?all=1") if own else None
o["page"] = p.status_code if p is not None else 0
o["pick_reader"] = bool(p is not None and "function s1140pre(" in p.get_data(as_text=True))
if first:
    i, rn = first
    o["no"] = own.post("/renewals/one/desk/no", json={"paper": i, "item": rn["item"]}).status_code
    o["gone"] = "ren" not in (own.get("/desk/api/paper/%d" % i).get_json() or {"ren": 1})
o["same"] = tuple(db.execute("SELECT COUNT(*), COALESCE(SUM(length(COALESCE(vendor,''))+length(COALESCE(subgroup,''))+length(COALESCE(status,''))+length(COALESCE(lane,''))),0) FROM bills").fetchone()) == tuple(snap)
print(json.dumps(o))
