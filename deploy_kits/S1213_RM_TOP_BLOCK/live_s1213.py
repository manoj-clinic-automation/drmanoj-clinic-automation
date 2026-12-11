#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1213.py -- S1213_RM_TOP_BLOCK on the LIVE SHAPE: a copy of the live assets.db (sqlite backup API) under TMPW, the real app
run on it with the kit's rm.py; the scooty's page and its machine page opened as the owner (the block at the top, the old section gone), the
Renewals list brought level on the COPY (how many service-log items it makes). COUNTS and DATES ONLY printed (no name, no number). The live database is opened
read-only for the copy and never written; the scratch is removed. Last line "LIVE: ..." (green) or "LIVE RED: ..." (the installer stops).

    python3 -B live_s1213.py --live <the app folder> --shared <shared> --files <folder with rm.py> --db <assets.db>
"""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SHARED, DB = opt("--live"), opt("--files"), opt("--shared"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1213live_", dir=os.environ.get("TMPW") or None)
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
        ok = (o["placed"] and o["vown"] == 200 and o["vblock"] and not o["vold"] and o["mown"] == 200 and o["mblock"] and not o["mold"]
              and o["others"])
        line = ("the scooty's page: the block at the top %s (%d entr%s, next due %s), the old bottom section %s . its machine page: the block %s, the old fold %s"
                " . the Renewals list on the copy: %d item(s) from service logs made . nothing else written %s"
                % ("yes" if o["vblock"] else "NO", o["vrows"], "y" if o["vrows"] == 1 else "ies", o["vdue"] or "none", "gone" if not o["vold"] else "STILL THERE",
                   "yes" if o["mblock"] else "NO", "gone" if not o["mold"] else "STILL THERE", o["made"], "yes" if o["others"] else "NO"))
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
cnt = lambda: [db.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0] for t in ("rm_fuel", "rm_vfuel", "rm_vreading", "rm_job", "service_logs", "bills")]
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
made = 0
if RM is not None and getattr(RM, "MOUNTED", False):
    made = RM.sync_safe(db) or 0
    db.commit()
sc = db.execute("SELECT * FROM rm_vehicle WHERE vkey='scooty'").fetchone()
v = own.get("/rm/vehicles/scooty")
vb = v.get_data(as_text=True)
i = vb.find("id=s1213top")
B = vb[i:vb.find("</section>", i)] if i >= 0 else ""
tb = B[B.find("<table"):] if B else ""
due = re.search(r"Next due</div>\s*<div[^>]*>(\d\d-\d\d-\d{4})<", B)
m = own.get("/assets/%d" % sc["asset_id"]) if sc is not None and sc["asset_id"] else None
mb = m.get_data(as_text=True) if m is not None else ""
made_n = db.execute("SELECT COUNT(*) FROM renewal_item WHERE source='rm_log' AND closed=0").fetchone()[0] if RM is not None else 0
print(json.dumps({"placed": bool(getattr(RM, "S1213_V_PLACED", False)) and bool(getattr(RM, "S1213_F_PLACED", False)), "vown": v.status_code,
                  "vblock": i > 0 and i < vb.find("<span>Month:</span>"), "vold": "<h3>Service &amp; repairs</h3>" in vb or "every 6 months" in vb,
                  "vrows": max(0, tb.count("<tr>") - 1) if "No repair or service" not in tb else 0, "vdue": due.group(1) if due else "",
                  "mown": m.status_code if m is not None else 0, "mblock": "id=s1213top" in mb, "mold": "id=s1072service" in mb,
                  "made": made_n, "others": cnt() == c0}))
