#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1141.py -- S1141_RENEWAL_MAIL_TABLE on the LIVE SHAPE: a copy of the live assets.db (sqlite backup API) under TMPW, the real app
run on it with the kit's renewals_one.py. Today's due list read as the 08:42 door reads it (due_list, no cadence written) and drawn as the
mail's table (mail_html): one row per item, every Done ✓ link that row's, the vehicles' rows opening their own pages. Counts only. The
live database is opened read-only for the copy and never written; the scratch is removed. Last line "LIVE: ..." or "LIVE RED: ...".

    python3 -B live_s1141.py --live <the app folder> --shared <shared> --files <folder with renewals_one.py> --db <assets.db>
"""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
TWO = ("renewals_one.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SHARED, DB = opt("--live"), opt("--files"), opt("--shared"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1141live_", dir=os.environ.get("TMPW") or None)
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
        ok = o["n"] == o["rows"] and o["done"] == o["n"] and o["foot"] and o["empty_ok"]
        line = ("due today %d . table rows %d . Done links %d . rows opening a vehicle's page %d (%s) . the two addresses %s . nothing due -> no html %s"
                % (o["n"], o["rows"], o["done"], o["veh"], ", ".join(o["vnames"]) or "-", "yes" if o["foot"] else "NO", "yes" if o["empty_ok"] else "NO"))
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
items, _nag = RO.due_list(db)
h = RO.mail_html(db, items)
vn = re.findall(r'/scanapp/rm/vehicles/[a-z0-9_]+">([^<]+)</a>', h)
print(json.dumps({"n": len(items), "rows": h.count("<tr style="), "done": sum(1 for x in items if ("renewals?all=1#s1130x%d\">Done" % x["id"]) in h),
                  "veh": len(vn), "vnames": sorted(set(vn)), "foot": (not items) or ("All renewals: <a href=" in h and "Vehicles: <a href=" in h),
                  "empty_ok": RO.mail_html(db, []) == ""}))
