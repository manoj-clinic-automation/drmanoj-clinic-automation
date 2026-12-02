#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1068.py -- S1068_RM_UPKEEP on the LIVE SHAPE: a copy of the live assets.db (sqlite backup API) under TMPW, the real app run on it
with the kit's rm.py; the Renewals list brought level once; COUNTS ONLY printed. The live database is opened read-only for the copy and
never written; the scratch is removed. Last line "LIVE: ..." (green) or "LIVE RED: ..." (the installer stops).

    python3 -B live_s1068.py --live <the app folder> --shared <shared> --files <folder with rm.py> --db <assets.db>
"""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SHARED, DB = opt("--live"), opt("--files"), opt("--shared"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1068live_", dir=os.environ.get("TMPW") or None)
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
        shutil.copy(os.path.join(FILES, "rm.py"), os.path.join(app, "rm.py"))
        os.makedirs(os.path.join(work, "uploads"))
        os.makedirs(os.path.join(work, "fin"))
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
        line = ("repeating jobs %d . R&M items open %d (one per repeating job: %s) . other renewal rows unchanged %s . pages %d/%d 200"
                % (o["want"], o["open_rm"], "yes" if o["open_rm"] == o["want"] else "NO", "yes" if o["others_same"] else "NO",
                   sum(1 for v in o["pages"].values() if v == 200), len(o["pages"])))
        ok = o["open_rm"] == o["want"] and o["others_same"] and all(v == 200 for v in o["pages"].values()) and o["second"] == 0
        print(("LIVE: " if ok else "LIVE RED: ") + line + ("" if o["second"] == 0 else " . a second sync made %d" % o["second"]))
        sys.exit(0 if ok else 1)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
db0 = sqlite3.connect(os.environ["ASSETS_DB"], timeout=30)
try:
    others_before = db0.execute("SELECT COUNT(*), COALESCE(SUM(closed),0) FROM renewal_item WHERE COALESCE(source,'')<>'rm'").fetchone()
except sqlite3.OperationalError:
    others_before = (0, 0)
db0.close()
import asset_register as ar                                          # noqa: E402  (the start sync runs here, as at a restart)
from flask import url_for                                            # noqa: E402

rm = sys.modules["rm"]
db = sqlite3.connect(os.environ["ASSETS_DB"], timeout=30)
db.row_factory = sqlite3.Row
second = rm.sync_safe(db)
db.commit()
want = db.execute("SELECT COUNT(*) FROM rm_job j WHERE j.voided_at='' AND j.repeat_months>0 AND j.work_date IS NOT NULL "
                  "AND NOT EXISTS (SELECT 1 FROM rm_job k WHERE k.voided_at='' AND k.again_of=j.id)").fetchone()[0]
open_rm = db.execute("SELECT COUNT(*) FROM rm_renewal r JOIN renewal_item i ON i.id=r.item_id WHERE r.voided_at='' AND i.closed=0").fetchone()[0]
others_after = db.execute("SELECT COUNT(*), COALESCE(SUM(closed),0) FROM renewal_item WHERE COALESCE(source,'')<>'rm'").fetchone()
own = db.execute("SELECT * FROM users WHERE role='owner' AND active=1 ORDER BY id LIMIT 1").fetchone()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
c = ar.app.test_client()
with c.session_transaction() as ss:
    ss["uid"] = own["id"]
    ss["epoch"] = epoch
with ar.app.test_request_context():
    urls = {"rm": url_for("s1059_rm"), "renewals": url_for("renewals") + "?all=1", "new": url_for("s1059_job_new"), "desk": url_for("s551_desk")}
    j1 = db.execute("SELECT MIN(id) FROM rm_job WHERE voided_at=''").fetchone()[0]
    if j1:
        urls["job"] = url_for("s1059_job", jid=j1)
pages = {k: c.get(u).status_code for k, u in urls.items()}
print(json.dumps({"want": want, "open_rm": open_rm, "others_same": tuple(others_before) == tuple(others_after), "pages": pages, "second": second}))
