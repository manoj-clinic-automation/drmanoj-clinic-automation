#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1130.py -- S1130_RENEWAL_DONE on the LIVE SHAPE: a copy of the live assets.db (sqlite backup API) under TMPW, the real app run on it
with the kit's renewals_one.py; the owner's Renewals page drawn ('show all') -- one Done ✓ per open row he may edit, 'Mark renewed' gone, the
pick list built; then ONE Done (renewed one cycle on, paper to come) on the first open typed row ON THE COPY: the row closed, the next one
open, the 'Paper to come' line naming it; the 08:42 list read through its door. Counts only. The live database is opened read-only for the
copy and never written; the scratch is removed. Last line "LIVE: ..." (green) or "LIVE RED: ..." (the installer stops).

    python3 -B live_s1130.py --live <the app folder> --shared <shared> --files <folder with renewals_one.py> --db <assets.db>
"""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("renewals_one.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SHARED, DB = opt("--live"), opt("--files"), opt("--shared"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1130live_", dir=os.environ.get("TMPW") or None)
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
        ok = (o["page"] == 200 and o["buttons"] == o["open"] and not o["mark"] and o["picks"] == o["want_picks"] and o["due"] == 200
              and (o["open"] == 0 or (o["done"] == 302 and o["closed"] == 1 and o["next"] == 1 and o["come"])))
        line = ("open rows %d . Done buttons %d . 'Mark renewed' %s . scanned papers in the pick list %d of %d . a Done on the copy: %s . the 08:42 door %d"
                % (o["open"], o["buttons"], "still there" if o["mark"] else "gone", o["picks"], o["want_picks"],
                   ("renewed, the next row open, 'Paper to come' shown" if (o["done"] == 302 and o["next"] == 1 and o["come"]) else "FAILED %s" % o["done"]),
                   o["due"]))
        print(("LIVE: " if ok else "LIVE RED: ") + line)
        sys.exit(0 if ok else 1)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import asset_register as ar                                          # noqa: E402

RO = sys.modules.get("renewals_one")
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=30)
db.row_factory = sqlite3.Row
RO.ensure(db)
u = db.execute("SELECT id FROM users WHERE role='owner' AND active=1 ORDER BY id LIMIT 1").fetchone()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
c = ar.app.test_client()
with c.session_transaction() as ss:
    ss["uid"] = u[0]
    ss["epoch"] = epoch
n_open = db.execute("SELECT COUNT(*) FROM renewal_item WHERE closed=0").fetchone()[0]
r = c.get("/renewals?all=1")
h = r.get_data(as_text=True)
_pa = h.find("<datalist id=s1130bills>")
picks = h[_pa:h.find("</datalist>", _pa)].count("<option value=") if _pa >= 0 else 0
nb = db.execute("SELECT COUNT(*) FROM bills WHERE status<>'rejected' AND COALESCE(stamp_no,'')<>''").fetchone()[0]
o = {"want_picks": min(nb, RO.PICK_N), "open": n_open, "page": r.status_code, "buttons": h.count('class="btn small s1130b'), "mark": "Mark renewed" in h, "picks": picks,
     "done": 0, "closed": 0, "next": 0, "come": False}
x = db.execute("SELECT * FROM renewal_item WHERE closed=0 AND source<>'rm' ORDER BY expires_on, id LIMIT 1").fetchone()
if x is not None:
    nx = RO.next_expiry(x)
    if nx <= x["expires_on"] or nx <= RO.today().isoformat():
        nx = RO.add_months(max(RO.today(), RO.datetime.date.fromisoformat(x["expires_on"])), 12).isoformat()
    d = c.post("/renewals/one/done/%d" % x["id"], data={"how": "paper_to_come", "new_expiry": nx, "paper": "later"})
    o["done"] = d.status_code
    o["closed"] = db.execute("SELECT closed FROM renewal_item WHERE id=?", (x["id"],)).fetchone()[0]
    o["next"] = db.execute("SELECT COUNT(*) FROM renewal_item WHERE closed=0 AND what=? AND expires_on=?", (x["what"], nx)).fetchone()[0]
    o["come"] = "id=s1130come" in c.get("/renewals").get_data(as_text=True)
o["due"] = ar.app.test_client().get("/renewals/one/api/due", headers={"X-Finance-Renewals": "PUT-THE-TOKEN-HERE"}).status_code
print(json.dumps(o))
