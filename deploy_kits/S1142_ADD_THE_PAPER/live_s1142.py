#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1142.py -- S1142_ADD_THE_PAPER on the LIVE SHAPE: a copy of the live assets.db (sqlite backup API) under TMPW, the real app
run on it with the kit's renewals_one.py + rm.py, signed in as the first active owner of the copy. The Renewals list drawn: one
"Add the paper" per open row beside its one Done ✓; each vehicle's page drawn: per paper either Add the paper (a row on the list) or
Add it here (none). Then, ON THE COPY ONLY: one Add the paper (the newest scanned paper picked, the row's own date kept) -- the paper
kept, the row still open, its date unchanged; and one Add it here where a vehicle lacks a paper (Paper later) -- it reads back on that
vehicle's page. Counts only, no names. The live database is opened read-only for the copy and never written; the scratch is removed.
Last line "LIVE: ..." or "LIVE RED: ...".

    python3 -B live_s1142.py --live <the app folder> --shared <shared> --files <folder with renewals_one.py + rm.py> --db <assets.db>
"""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
TWO = ("renewals_one.py", "rm.py")


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SHARED, DB = opt("--live"), opt("--files"), opt("--shared"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1142live_", dir=os.environ.get("TMPW") or None)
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
        ok = (o["owner"] and o["add"] == o["open"] and o["done"] == o["open"] and o["vok"] == o["veh"]
              and o["keep"] in ("kept", "no scanned paper", "no open row") and o["here"] in ("added", "every vehicle has its three"))
        line = ("open rows %d . Add the paper %d . Done %d . vehicle pages %d drawn right %d (Add the paper %d . Add it here %d) . "
                "on the copy: Add the paper -> %s ; Add it here -> %s"
                % (o["open"], o["add"], o["done"], o["veh"], o["vok"], o["vadd"], o["vhere"], o["keep"], o["here"]))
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
db = sqlite3.connect(os.environ["ASSETS_DB"], timeout=30)
db.row_factory = sqlite3.Row
o = {"owner": False, "open": 0, "add": 0, "done": 0, "veh": 0, "vok": 0, "vadd": 0, "vhere": 0, "keep": "-", "here": "-"}
u = db.execute("SELECT id FROM users WHERE role='owner' AND active=1 ORDER BY id LIMIT 1").fetchone()
if u is not None:
    o["owner"] = True
    epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"], ss["epoch"] = u[0], epoch
    rn = c.get("/renewals?all=1").get_data(as_text=True)
    opn = [r["id"] for r in db.execute("SELECT id FROM renewal_item WHERE closed=0")]
    o["open"] = len(opn)
    o["add"] = sum(1 for i in opn if ("onclick=\"s1142t('%d')\">Add the paper</button> <button type=button class=\"btn small s1130b" % i) in rn)
    o["done"] = sum(1 for i in opn if ("onclick=\"s1130t(%d)\">Done ✓</button>" % i) in rn)
    vs = db.execute("SELECT * FROM rm_vehicle WHERE active=1 ORDER BY sort").fetchall()
    o["veh"] = len(vs)
    for v in vs:
        vp = c.get("/rm/vehicles/%s" % v["vkey"]).get_data(as_text=True)
        a, h = vp.count("\">Add the paper</button>"), vp.count("\">Add it here</button>")
        o["vadd"] += a
        o["vhere"] += h
        o["vok"] += 1 if (a + h == 3 and vp.count("function s1142t(") == 1) else 0
    b = db.execute("SELECT stamp_no FROM bills WHERE status<>'rejected' AND stamp_no GLOB '[A-Za-z]-[0-9]*' ORDER BY id DESC LIMIT 1").fetchone()
    if not opn:
        o["keep"] = "no open row"
    elif b is None:
        o["keep"] = "no scanned paper"
    else:
        i = opn[0]
        r0 = db.execute("SELECT * FROM renewal_item WHERE id=?", (i,)).fetchone()
        n0 = db.execute("SELECT COUNT(*) FROM renewal_paper WHERE item_id=? AND voided_at=''", (i,)).fetchone()[0]
        rr = c.post("/renewals/one/keep/%d" % i, data={"how": "pick", "pick": b[0], "valid_till": r0["expires_on"]})
        r1 = db.execute("SELECT * FROM renewal_item WHERE id=?", (i,)).fetchone()
        n1 = db.execute("SELECT COUNT(*) FROM renewal_paper WHERE item_id=? AND voided_at=''", (i,)).fetchone()[0]
        already = n1 == n0 and db.execute("SELECT COUNT(*) FROM renewal_paper p JOIN bills b ON b.id=p.bill_id WHERE p.item_id=? AND b.stamp_no=?",
                                          (i, b[0])).fetchone()[0] > 0
        o["keep"] = ("kept" if (rr.status_code == 302 and (n1 == n0 + 1 or already) and r1["closed"] == 0 and r1["expires_on"] == r0["expires_on"]
                     and db.execute("SELECT COUNT(*) FROM renewal_fix").fetchone()[0] == 0) else "RED %d" % rr.status_code)
    o["here"] = "every vehicle has its three"
    for v in vs:
        miss = [k for k, _w, _x, _e in RO.VPAPER if not RO.vehicle_rows(db, v, k)]
        if miss:
            rr = c.post("/renewals/one/vrow/%s" % v["vkey"], data={"kind": miss[0], "valid_till": RO.add_months(RO.today(), 12).isoformat(), "how": "later"})
            vp = c.get("/rm/vehicles/%s" % v["vkey"]).get_data(as_text=True)
            o["here"] = "added" if (rr.status_code == 302 and RO.vehicle_rows(db, v, miss[0])
                                    and vp.count("\">Add it here</button>") == len(miss) - 1) else "RED %d" % rr.status_code
            break
print(json.dumps(o))
