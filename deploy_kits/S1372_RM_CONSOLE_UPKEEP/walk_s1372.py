#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1372.py -- kit S1372: the console's R&M line as the parent's console reads it (rm.py loaded by path under a private name, the database
opened read-only), on made-up machines, jobs, service logs and renewals. The database is made by the real app in a scratch folder.

    python3 -B walk_s1372.py --live <the app folder> --shared <the shared folder> [--files <folder with rm.py>] --mode kit|control
The verdict is the LAST line: 'FAILS <n> WALK <green>/<all>'.
"""
import datetime, importlib.util, os, re, shutil, sqlite3, subprocess, sys, tempfile
ARGS = sys.argv[1:]
opt = lambda n, d=None: ARGS[ARGS.index(n) + 1] if n in ARGS else d  # noqa: E731
LIVE, SHARED, FILES = opt("--live", "/root/assetapp"), opt("--shared", "/root/shared"), opt("--files")
work = tempfile.mkdtemp(prefix="s1372_")
RES = {}


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:300]) if (d and not ok) else ""))


try:
    app = os.path.join(work, "app")
    os.makedirs(app)
    for f in os.listdir(LIVE):
        p = os.path.join(LIVE, f)
        if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
            shutil.copy(p, os.path.join(app, f))
    if FILES:
        shutil.copy(os.path.join(FILES, "rm.py"), os.path.join(app, "rm.py"))
    shutil.copytree(SHARED, os.path.join(work, "shared"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__"))
    for d in ("uploads", "key", "fin"):
        os.makedirs(os.path.join(work, d))
    open(os.path.join(work, "key", "k"), "w").write("made-up\n")
    A = os.path.join(work, "assets.db")
    env = dict(os.environ, ASSETS_DB=A, ASSETS_UPLOADS=os.path.join(work, "uploads"), SHARED_LIB_DIR=os.path.join(work, "shared"), SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "k"),
               SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "no"), FINANCE_LOCAL_URL="http://127.0.0.1:9",
               FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "s.json"), READER_WATCH_STATE=os.path.join(work, "r.json"), READER_WATCH_STUB=os.path.join(work, "r.l"),
               READER_WATCH_ALL_OFF=os.path.join(work, "off"), FINANCE_DB_FOR_STOCK=os.path.join(work, "n1"), FINANCE_DB_FOR_SCANS=os.path.join(work, "n2"), SPINE_DB_FOR_SCANS=os.path.join(work, "n3"))
    r = subprocess.run([sys.executable, "-B", "-c", "import asset_register as a, sys; a.app.test_client().get('/healthz'); print('MOUNTED', 'rm' in sys.modules)"], cwd=app, env=env, capture_output=True, text=True, timeout=300)
    ck("A0 the real app makes the database and mounts rm.py", lambda: "MOUNTED True" in r.stdout, lambda: r.stderr[-300:])
    spec = importlib.util.spec_from_file_location("s1079_scanapp_rm", os.path.join(app, "rm.py"))
    sys.path.insert(0, app)
    M = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(M)
    M.TODAY = datetime.date(2026, 12, 15)
    w = sqlite3.connect(A)
    w.row_factory = sqlite3.Row


    def ins(t, **k):
        have = {c[1]: c for c in w.execute("PRAGMA table_info(%s)" % t)}
        for c in have.values():                                      # a NOT NULL column with no default: an empty value
            if c[3] and c[4] is None and not c[5] and c[1] not in k:
                k[c[1]] = 0 if "INT" in (c[2] or "").upper() or "REAL" in (c[2] or "").upper() else ""
        k = {a: b for a, b in k.items() if a in have}
        i = w.execute("INSERT INTO %s(%s) VALUES(%s)" % (t, ",".join(k), ",".join("?" * len(k))), tuple(k.values())).lastrowid
        w.commit()
        return i


    def line():
        c = sqlite3.connect("file:%s?mode=ro" % A, uri=True, timeout=5)
        c.row_factory = sqlite3.Row
        try:
            return M.console_line(c)
        finally:
            c.close()

    for t in ("service_logs", "rm_job", "renewal_item"):
        w.execute("DELETE FROM %s" % t)
    w.commit()
    ck("A1 nothing due: the line says only the jobs", lambda: line() == "R&M: 0 open · ₹0 unpaid" or line() == "R&M: 0 open · Rs 0 unpaid", line)
    a = ins("assets", name="WALK Scooty", status="Active", kind="Asset", category="Vehicle", hidden=0)
    ins("rm_job", title="Genset service", work_date="2026-05-28", repeat_months=12, for_whom="clinic", made_at="2026-05-28 10:00:00", paid_mode="cash", voided_at="")
    ck("B1 a repeating job alone: Genset service 28-05-2027, as before", lambda: "next upkeep Genset service 28-05-2027" in line(), line)
    s1 = ins("service_logs", asset_id=a, log_date="2026-12-09", work="Service", next_due="2027-01-09")
    ck("B2 the scooty's service log is earlier: next upkeep WALK Scooty service 09-01-2027", lambda: "next upkeep WALK Scooty service 09-01-2027" in line() and "Genset" not in line(), line)
    ins("renewal_item", what="WALK Service upkeep item", grp="Clinic", expires_on="2026-12-16", source="rm_log", closed=0)
    ins("renewal_item", what="WALK Closed one", grp="Clinic", expires_on="2026-12-17", source="typed", closed=1)
    ins("renewal_item", what="WALK Fire NOC", grp="Clinic", expires_on="2026-12-28", source="typed", closed=0)
    ins("renewal_item", what="WALK Passport", grp="Personal", expires_on="2027-03-01", source="typed", closed=0)
    ck("B3 the nearest renewal on the same line: WALK Fire NOC 28-12-2026 (R&M's own item and a closed one left out)", lambda: line().endswith("next renewal WALK Fire NOC 28-12-2026"), line)
    M.TODAY = datetime.date(2027, 1, 12)
    ck("B4 past dates say overdue", lambda: "upkeep overdue WALK Scooty service 09-01-2027" in line() and "renewal overdue WALK Fire NOC 28-12-2026" in line(), line)
    M.TODAY = datetime.date(2026, 12, 15)
    ck("B5 read only: the database untouched by the line", lambda: (lambda b: (line(), open(A, "rb").read() == b)[1])(open(A, "rb").read()) and "renewal" in line())
    w.execute("ALTER TABLE renewal_item RENAME TO renewal_item_x")
    w.commit()
    ck("B6 the renewals table missing: the upkeep half still there", lambda: line().endswith("WALK Scooty service 09-01-2027"), line)
finally:
    shutil.rmtree(work, ignore_errors=True)
red = [k for k, ok in RES.items() if not ok]
print("REDS " + (",".join(red) or "-"))
print("FAILS %d WALK %d/%d" % (len(red), len(RES) - len(red), len(RES)))
