#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1259_app.py -- kit S1259 on the REAL scan app: the live app folder copied into a scratch folder, a fresh database the app makes
itself, MADE-UP rows only (items named 'WALK ...', no patient). The step is run as a program on that database, then the owner's pages
are read through the app. Nothing leaves the process; the scratch is removed.

    python3 -B walk_s1259_app.py --live <the app folder> --shared <the shared folder> --step <step_s1259.py> --mode kit|none|m1|m2
      kit  = the step (every check green)        none = no step (the control: C1 C3 C4 C5 C6 must go red)
      m1   = the sets issued the ordinary way (stock moved: C2 red)    m2 = a 0 count with the old counts left in place (C3 C5 red)
The verdict is the LAST line: 'FAILS <n> WALK <green>/<all>'.
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, STEP, MODE = opt("--live", "/root/assetapp"), os.path.abspath(opt("--step", "")), opt("--mode", "kit")

if "--inner" not in ARGS:
    if "--step" in ARGS:
        ARGS[ARGS.index("--step") + 1] = STEP
    work = tempfile.mkdtemp(prefix="s1259app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        SHARED = opt("--shared")
        if SHARED:
            shutil.copytree(SHARED, os.path.join(work, "shared"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__"))
        for d in ("uploads", "key", "fin"):
            os.makedirs(os.path.join(work, d))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=os.path.join(work, "shared" if SHARED else "noshared"),
                   SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "renewals_state.json"),
                   READER_WATCH_STATE=os.path.join(work, "rw_state.json"), READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"),
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"), FINANCE_DB_FOR_STOCK=os.path.join(work, "fin", "finance.db"),
                   FINANCE_DB_FOR_SCANS=os.path.join(work, "fin", "none.db"), SPINE_DB_FOR_SCANS=os.path.join(work, "fin", "none2.db"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        sys.stdout.write(r.stdout)
        if "FAILS " not in r.stdout or os.environ.get("S1259_WALK_DEBUG"):
            print(r.stderr[-3000:])
            print("FAILS 99 WALK 0/0")
        sys.exit(0)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import datetime, json                                                # noqa: E402
F = sqlite3.connect(os.environ["FINANCE_DB_FOR_STOCK"])            # an empty slip book (the stationery page reads it)
F.executescript("CREATE TABLE slip(id INTEGER PRIMARY KEY, series TEXT, slip_no INTEGER, day TEXT, clinic_id TEXT DEFAULT '', state TEXT DEFAULT 'ok');"
                "CREATE TABLE slip_item(id INTEGER PRIMARY KEY, slip_id INTEGER, kind TEXT, service_id INTEGER, name TEXT DEFAULT '');"
                "CREATE TABLE xf_study(id INTEGER PRIMARY KEY, service_id INTEGER, size TEXT, films INTEGER DEFAULT 1);")
F.commit(); F.close()
RES = {}


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:300]) if (d and not ok) else ""))


import asset_register as ar                                          # noqa: E402
ST = sys.modules.get("stationery")
SJ = sys.modules.get("staff_jobs")
if SJ is None:
    try:
        import staff_jobs as SJ                                      # noqa: E402
    except Exception:                                                # noqa: BLE001
        SJ = None
ck("A0 the real app loads; stationery.py with the sets (S1215)", lambda: ST is not None and getattr(ST, "S1215_ON", False))
ST.TODAY = datetime.date(2026, 12, 13)
if SJ is not None:
    SJ.TODAY = "2026-12-13"
YM, DAY = "2026-12", "2026-12-13"
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('walk_own_s1259','Walk owner','owner','x',1)")
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('stationery.issue_on','on')")
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
c = ar.app.test_client()
with c.session_transaction() as ss:
    ss["uid"] = db.execute("SELECT id FROM users WHERE username='walk_own_s1259'").fetchone()[0]
    ss["epoch"] = epoch

# made-up stock: five regular items, an opening count each; two on the Lab shelf with three earlier shelf counts; three sets, DTH none
ids = {}
for n, q in (("WALK Register 72", 2), ("WALK Register 104", 8), ("WALK Copy 72", 3), ("WALK A4", 2), ("WALK Anmol 96", 2)):
    ids[n] = ST.add_item(db, n, "piece", None, None, who="walk")[0]
    ST.count(db, {ids[n]: q}, who="walk")
for n, lab in (("WALK Register 104", "WALK CA register"), ("WALK Copy 72", "")):
    db.execute("INSERT INTO stk_shelf(item_id, place, label, from_day, by_whom, at) VALUES(?, 'lab', ?, '2026-09-30', 'walk', '')", (ids[n], lab))
for day, a, b in (("2026-10-01", 7, 2), ("2026-11-01", 5, 1), ("2026-12-06", 4, 1)):
    for n, q in (("WALK Register 104", a), ("WALK Copy 72", b)):
        db.execute("INSERT INTO stk_shelf_count(item_id, place, counted, day, ts, by_whom, at) VALUES(?, 'lab', ?, ?, ?, 'walk', '')",
                   (ids[n], q, day, ST._s1214_ts(day)))
for place, n, q in (("reception", "WALK Register 72", 1), ("reception", "WALK Register 104", 1), ("sanjeevni", "WALK Copy 72", 1),
                    ("sanjeevni", "WALK A4", 1), ("xray", "WALK Anmol 96", 1)):
    db.execute("INSERT INTO stk_set(place, item_id, qty, by_whom, at) VALUES(?,?,?,'walk','')", (place, ids[n], q))
db.commit()
before = {k: v["stock"] for k, v in ST.stock_book(db).items()}


def step(*a):
    r = subprocess.run([sys.executable, "-B", STEP, dbp] + list(a), capture_output=True, text=True, timeout=120)
    return r.stdout + r.stderr


out = ""
if MODE == "kit":
    out = step("apply", "--ym", YM, "--day", DAY)
elif MODE == "m1":                                                   # the ordinary Issue: stock moves
    for place in ("reception", "sanjeevni", "xray"):
        mv = []
        for l in db.execute("SELECT item_id, qty FROM stk_set WHERE place=? AND removed_at=''", (place,)).fetchall():
            ST.issue(db, l["item_id"], l["qty"], place, who="walk")
            mv.append(db.execute("SELECT MAX(id) FROM stationery_move").fetchone()[0])
        db.execute("INSERT INTO stk_set_issue(place, ym, day, moves, by_whom, at) VALUES(?,?,?,?,'walk','')", (place, YM, DAY, json.dumps(mv)))
    db.execute("UPDATE stk_shelf_count SET place='lab_pre_s1259' WHERE place='lab'")
    for n in ("WALK Register 104", "WALK Copy 72"):
        db.execute("INSERT INTO stk_shelf_count(item_id, place, counted, day, ts, by_whom, at) VALUES(?, 'lab', 0, ?, ?, 'walk', '')", (ids[n], DAY, ST.time.time()))
    db.commit()
elif MODE == "m2":                                                   # a 0 count, the old counts left in place
    for n in ("WALK Register 104", "WALK Copy 72"):
        db.execute("INSERT INTO stk_shelf_count(item_id, place, counted, day, ts, by_whom, at) VALUES(?, 'lab', 0, ?, ?, 'walk', '')", (ids[n], DAY, ST.time.time()))
    for place in ("reception", "sanjeevni", "xray"):
        db.execute("INSERT INTO stk_set_issue(place, ym, day, moves, by_whom, at) VALUES(?,?,?,'[]','walk','')", (place, YM, DAY))
    db.commit()
if out:
    print("  step: " + " | ".join(l for l in out.splitlines() if l.strip())[:300])


def box(h, key):
    i = h.find('id="s1215set_%s"' % key)
    j = h.find('<div class=box id=', i + 10)
    return h[i:j] if i >= 0 else ""


P = c.get("/stationery/sets").get_data(as_text=True)
ck("C1 the sets page: Reception, Sanjeevni and the X-ray room read 'December · issued'; no 'Issue December's set' on them; DTH (no items) unchanged",
   lambda: all("December · issued" in box(P, k) and "Issue December" not in box(P, k) for k in ("reception", "sanjeevni", "xray"))
   and "December · not issued" in box(P, "dth"), lambda: [box(P, k)[:160] for k in ("reception", "xray")])
ck("C2 no stock moved: every item's main stock is what it was",
   lambda: {k: v["stock"] for k, v in ST.stock_book(db).items()} == before, lambda: ST.stock_book(db))
sh = ST.s1215_lab_shelf(db)
ck("C3 the sets page's Lab table: each shelf item counted 0 today, 'Used last month' blank, nothing issued since",
   lambda: len(sh["rows"]) == 2 and all(r["count"] == 0 and r["used"] is None and r["since"] == 0 for r in sh["rows"]) and sh["days"] == ["13-12"],
   lambda: sh)
with ar.app.test_request_context("/stationery"):
    m = ST.s1214_model(db)
ck("C4 the Stationery page's section 4: each shelf item 0, 'Used last month' blank",
   lambda: len(m["shelf"]) == 2 and all(r["count"] == 0 and r["used"] is None for r in m["shelf"]), lambda: m["shelf"])
ck("C5 the earlier counts kept, set aside (6 rows), not deleted; the Lab now has one count per item",
   lambda: db.execute("SELECT COUNT(*) FROM stk_shelf_count WHERE place='lab_pre_s1259'").fetchone()[0] == 6
   and db.execute("SELECT COUNT(*) FROM stk_shelf_count WHERE place='lab'").fetchone()[0] == 2)
gr = SJ.ginti_rows(db) if SJ is not None else []
ck("C6 Sukhveer's count screen: the two Lab items say 'pichhla stock 0'",
   lambda: len([r for r in gr if r["name"].endswith(" · Lab") and r["hint"] == "pichhla stock 0"]) == 2, lambda: gr)
pg = c.get("/stationery")
ck("C7 the Stationery page and the sets page open (200)", lambda: pg.status_code == 200 and "4 · The Lab" in pg.get_data(as_text=True))
if MODE == "kit":
    a2 = step("apply", "--ym", YM, "--day", DAY)
    ck("C8 run again: ALREADY, nothing written twice",
       lambda: a2.startswith("ALREADY") and db.execute("SELECT COUNT(*) FROM stk_set_issue").fetchone()[0] == 3
       and db.execute("SELECT COUNT(*) FROM stk_shelf_count").fetchone()[0] == 8, lambda: a2)
    ST.issue(db, ids["WALK Copy 72"], 1, "lab", who="walk"); db.commit()
    ck("C9 a fresh issue to the Lab after the step shows as 'Issued since' 1 on the Lab table",
       lambda: [r["since"] for r in ST.s1215_lab_shelf(db)["rows"] if r["id"] == ids["WALK Copy 72"]] == [1])
    u = step("undo")
    P2 = c.get("/stationery/sets").get_data(as_text=True)
    ck("C10 undo: the three sets 'not issued' again, the old counts back as the Lab's (6), the 0 counts gone",
       lambda: u.startswith("UNDONE") and all("December · not issued" in box(P2, k) for k in ("reception", "sanjeevni", "xray"))
       and db.execute("SELECT COUNT(*) FROM stk_shelf_count WHERE place='lab'").fetchone()[0] == 6
       and db.execute("SELECT COUNT(*) FROM stk_shelf_count WHERE place='lab_pre_s1259'").fetchone()[0] == 0, lambda: u)
    r2 = step("apply", "--ym", YM, "--day", DAY)
    ck("C11 apply after undo works again", lambda: r2.startswith("APPLIED"), lambda: r2)
red = [k for k, ok in RES.items() if not ok]
print("REDS " + (",".join(red) or "-"))
print("FAILS %d WALK %d/%d" % (len(red), len(RES) - len(red), len(RES)))
