#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s988_app.py -- S988_XRAY_INCOME_COSTS on the REAL scan app: the app folder copied into a scratch folder with the given
xray_costs.py (TO -- or the live file for the control), on a fresh database the app makes itself (made-up rows only), or with --db on a
COPY of a real assets.db (read only: nothing is added). Checks the new read-only feed /xray/api/fy against the page's own sums
(fy_rows, film_ledger), its gate, and that it writes nothing; /xray itself answers as before. The scratch is removed.

    python3 -B walk_s988_app.py --live <the app folder> --shared <the shared folder> --files <folder with xray_costs.py> [--db <assets.db>] [--expect-red]
Prints GREEN/RED lines and one 'WALK S988 APP: n/m, k FAIL' line. Counts and sums only -- never a name.
"""
import hashlib, json, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SHARED, REAL = opt("--live", "/root/assetapp"), opt("--files"), opt("--shared"), opt("--db")
    work = tempfile.mkdtemp(prefix="s988app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        if FILES and os.path.isfile(os.path.join(FILES, "xray_costs.py")):
            shutil.copy(os.path.join(FILES, "xray_costs.py"), os.path.join(app, "xray_costs.py"))
        if SHARED:
            shutil.copytree(SHARED, os.path.join(work, "shared"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__"))
        for d in ("uploads", "key"):
            os.makedirs(os.path.join(work, d))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        adb = os.path.join(work, "assets.db")
        if REAL:
            s, d = sqlite3.connect("file:%s?mode=ro" % REAL, uri=True), sqlite3.connect(adb)
            s.backup(d); d.close(); s.close()
        fin, spn = os.path.join(work, "finance.db"), os.path.join(work, "spine.db")
        for p_ in (fin, spn):
            sqlite3.connect(p_).close()
        env = dict(os.environ, ASSETS_DB=adb, ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=os.path.join(work, "shared" if SHARED else "noshared"),
                   SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_DB_FOR_SCANS=fin, SPINE_DB_FOR_SCANS=spn,
                   READER_WATCH_STATE=os.path.join(work, "rw_state.json"), READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"),
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + (["--real"] if REAL else [])
                           + (["--expect-red"] if "--expect-red" in ARGS else []), env=env, cwd=work, capture_output=True, text=True, timeout=600)
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S988_WALK_DEBUG"):
            print(r.stderr[-3000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

# ------------------------------------------------------------------------------------------------ inside the scratch process
APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]   # never the kit's own copies (F-1415)
sys.path.insert(0, APPD)
REALDB = "--real" in ARGS
RED = "--expect-red" in ARGS
RES = []


def ck(name, fn):
    try:
        ok = bool(fn())
    except Exception as e:                                           # noqa: BLE001
        ok = False
        name += " -- " + type(e).__name__
    RES.append(ok)
    print(("GREEN " if ok else "RED   ") + name)


import datetime                                                       # noqa: E402
import asset_register as ar                                          # noqa: E402

xc = sys.modules.get("xray_costs")
ck("A0 the real app loads with the X-ray costs part mounted", lambda: xc is not None and xc.MOUNTED)
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
THIS = datetime.date.today().strftime("%Y-%m") if REALDB else "2026-11"
if not REALDB:
    xc.TODAY = datetime.date(2026, 11, 29)


def ins(table, **kw):
    cols = {r[1] for r in db.execute("PRAGMA table_info(%s)" % table)}
    kw = {k: v for k, v in kw.items() if k in cols}
    return db.execute("INSERT INTO %s(%s) VALUES(%s)" % (table, ",".join(kw), ",".join("?" * len(kw))), list(kw.values())).lastrowid


for u, role in (("walk_own_s988", "owner"), ("walk_mgr_s988", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, u, role))
if not REALDB:                                                       # made-up rows only, in this fresh database
    loc = (db.execute("SELECT id FROM locations ORDER BY id LIMIT 1").fetchone() or [None])[0]
    if loc is None:
        loc = ins("locations", name="Walk room S988")
    m = ins("assets", name="Walk X-ray machine S988", location_id=loc, created_at="2026-04-02 10:00:00")
    ins("service_logs", asset_id=m, log_date="2026-11-10", work="walk service", cost=1500.0, done_by="walk")
    ins("asset_cover", asset_id=m, kind="amc", provider="walk", from_day="2026-07-01", till_day="2027-06-30", cost=12000.0, at="2026-07-01 10:00:00",
        asset_created_at="2026-04-02 10:00:00", voided_at="")
    xc.mark(db, "machine", m, who="walk")
    f = ins("assets", name="Walk film box S988", location_id=loc, created_at="2026-10-05 10:00:00", purchase_date="2026-10-05", vendor="Walk films", price=7000.0)
    ins("xray_film_line", asset_id=f, asset_created_at="2026-10-05 10:00:00", size="8×10", boxes=2, amount=4000.0, by_whom="walk", at="2026-10-05 10:00:00")
    ins("xray_film_line", asset_id=f, asset_created_at="2026-10-05 10:00:00", size="11×14", boxes=None, amount=3000.0, by_whom="walk", at="2026-10-05 10:00:00")
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(user):
    c = ar.app.test_client()
    if user:
        with c.session_transaction() as ss:
            ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (user,)).fetchone()[0]
            ss["epoch"] = epoch
    return c


own, mgr, anon = client("walk_own_s988"), client("walk_mgr_s988"), client(None)


def state():
    h = hashlib.md5()
    for t in ("xray_mark", "xray_film_line", "desk_audit", "bills", "assets", "service_logs", "asset_cover", "battery_fit"):
        try:
            h.update(repr(db.execute("SELECT COUNT(*), MAX(rowid) FROM %s" % t).fetchone()[:]).encode())
        except sqlite3.Error:
            pass
    return h.hexdigest()


s0 = state()
r1 = own.get("/xray/api/fy?ym=%s" % THIS)
J = r1.get_json(silent=True) or {}
ck("F1 the feed answers the owner 200 with JSON, kit S988", lambda: r1.status_code == 200 and J.get("ok") is True and J.get("kit") == "S988")
with ar.app.test_request_context("/xray"):
    from flask import g
    g.user = db.execute("SELECT * FROM users WHERE username='walk_own_s988'").fetchone()
    cache = {}
    dbx = ar.get_db()
    FY = xc.fy_rows(dbx, cache, THIS, THIS) if xc else None
    LED = xc.film_ledger(dbx, cache, FY["from"], FY["to"]) if FY else None
ck("F2 its months = the page's own fy_rows(), month by month, figure by figure", lambda: [
    (x["ym"], round(x["films"], 2), round(x["papers"], 2), round(x["machines"], 2), round(x["batteries"], 2), round(x["total"], 2)) for x in FY["rows"]]
   == [(x["ym"], x["films"], x["papers"], x["machines"], x["batteries"], x["total"]) for x in J["rows"]] and abs(J["total"] - FY["total"]) < 0.01)
ck("F3 its year = April to this month", lambda: J["from"] == FY["from"] and J["to"] == FY["to"] and J["rows"][0]["ym"].endswith("-04"))


def sizes_ok():
    want = {}
    for x in LED["rows"]:
        want.setdefault(x["month"], {}).setdefault(x["size"], 0.0)
        want[x["month"]][x["size"]] += float(x["amount"] or 0)
    got = J["films_by_size"]
    return set(want) == set(got) and all(abs(got[m][s]["rs"] - want[m][s]) < 0.01 for m in want for s in want[m])


ck("F4 its film sizes = the page's own film_ledger(), month and size", sizes_ok)
if not REALDB:
    nov = {x["ym"]: x for x in (J.get("rows") or [])}
    ck("F5 the made-up rows land: Nov service 1,500 + the AMC's month 1,000; Oct films 7,000; 8x10 2 boxes; 11x14 boxes not read",
       lambda: abs(nov["2026-11"]["machines"] - 2500) < 0.01 and abs(nov["2026-10"]["films"] - 7000) < 0.01
       and J["films_by_size"]["2026-10"]["8×10"]["boxes"] == 2 and J["films_by_size"]["2026-10"]["11×14"]["nobox"] == 1)
rb = own.get("/xray/api/fy?ym=2099-01").get_json(silent=True) or {}
rc = own.get("/xray/api/fy?ym=abc").get_json(silent=True) or {}
ck("F6 a month ahead or a bad ym gives this month's year", lambda: rb.get("to") == J["to"] and rc.get("to") == J["to"])
rm, ra = mgr.get("/xray/api/fy"), anon.get("/xray/api/fy")
ck("F7 a manager is refused 403; nobody signed in is sent to sign in (no JSON)", lambda: rm.status_code == 403 and ra.status_code in (302, 401) and ra.get_json(silent=True) is None)
ck("F8 the feed is never cached", lambda: "no-store" in (r1.headers.get("Cache-Control") or ""))
ck("F9 the feed wrote nothing", lambda: state() == s0)
rp = own.get("/xray?ym=%s" % THIS)
ck("F10 the X-ray costs page itself still answers 200", lambda: rp.status_code == 200 and b"Traceback" not in rp.get_data())
n = sum(RES)
print("WALK S988 APP: %d/%d, %d FAIL" % (n, len(RES), len(RES) - n))
sys.exit((0 if n < len(RES) else 1) if RED else (0 if n == len(RES) else 1))
