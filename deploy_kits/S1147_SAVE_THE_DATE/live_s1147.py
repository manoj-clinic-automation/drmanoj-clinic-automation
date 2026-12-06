#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1147.py -- S1147_SAVE_THE_DATE on the LIVE SHAPE: a copy of the live assets.db (sqlite backup API) under TMPW, the real app
run on it with the kit's renewals_one.py. The Renewals list drawn for the first active owner of the copy: every open row's Add the paper
panel with the highlighted date and "Save the date"; then, ON THE COPY ONLY, one row's date saved a day later -- corrected, kept in
renewal_fix, no paper added, the row still open. Counts only, no names. The live database is opened read-only for the copy and never written; the scratch is removed.
Last line "LIVE: ..." or "LIVE RED: ...".

    python3 -B live_s1147.py --live <the app folder> --shared <shared> --files <folder with renewals_one.py> --db <assets.db>
"""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
TWO = ("renewals_one.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SHARED, DB = opt("--live"), opt("--files"), opt("--shared"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1147live_", dir=os.environ.get("TMPW") or None)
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
        ok = o["owner"] and o["date"] == o["open"] and o["add"] == o["open"] and o["save"] in ("corrected", "no open row")
        line = ("open rows %d . Add the paper %d . Save the date %d . on the copy: a date saved -> %s" % (o["open"], o["add"], o["date"], o["save"]))
        print(("LIVE: " if ok else "LIVE RED: ") + line)
        sys.exit(0 if ok else 1)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import asset_register as ar                                          # noqa: E402
import datetime                                                      # noqa: E402

db = sqlite3.connect(os.environ["ASSETS_DB"], timeout=30)
db.row_factory = sqlite3.Row
o = {"owner": False, "open": 0, "add": 0, "date": 0, "save": "-"}
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
u = db.execute("SELECT id FROM users WHERE role='owner' AND active=1 ORDER BY id LIMIT 1").fetchone()
if u is not None:
    o["owner"] = True
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"], ss["epoch"] = u[0], epoch
    rn = c.get("/renewals?all=1").get_data(as_text=True)
    opn = [r["id"] for r in db.execute("SELECT id FROM renewal_item WHERE closed=0")]
    o["open"] = len(opn)
    o["add"] = sum(1 for i in opn if ("s1142t('%d')" % i) in rn)
    pan = lambda i: rn.split('id="s1142x%d"' % i)[1].split("</tr>")[0] if ('id="s1142x%d"' % i) in rn else ""
    o["date"] = sum(1 for i in opn if "s1147d" in pan(i) and "Save the date</button>" in pan(i))
    if not opn:
        o["save"] = "no open row"
    else:
        i = opn[0]
        r0 = db.execute("SELECT * FROM renewal_item WHERE id=?", (i,)).fetchone()
        nd = (datetime.date.fromisoformat(r0["expires_on"][:10]) + datetime.timedelta(days=1)).isoformat()
        f0 = db.execute("SELECT COUNT(*) FROM renewal_fix").fetchone()[0]
        p0 = db.execute("SELECT COUNT(*) FROM renewal_paper").fetchone()[0]
        rr = c.post("/renewals/one/keep/%d" % i, data={"how": "date", "valid_till": nd})
        r1 = db.execute("SELECT * FROM renewal_item WHERE id=?", (i,)).fetchone()
        ok = (rr.status_code == 302 and r1["expires_on"] == nd and r1["closed"] == 0
              and db.execute("SELECT COUNT(*) FROM renewal_fix").fetchone()[0] == f0 + 1
              and db.execute("SELECT COUNT(*) FROM renewal_paper").fetchone()[0] == p0)
        o["save"] = "corrected" if ok else "RED %d" % rr.status_code
print(json.dumps(o))
