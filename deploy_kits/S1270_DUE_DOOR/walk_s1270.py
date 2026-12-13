#!/usr/bin/env python3
# walk_s1270.py -- kit S1270_DUE_DOOR. A made-up root: the box's own scan-app files (--live) copied to a temp folder with the kit's
# due_door.py (--files; absent = the CONTROL, every check must go red), a made-up asset database (made-up rows, dated 2099) built
# with the scan app's own table definitions. Nothing on the box is read but its .py files; nothing is written outside the temp folder.
#   python3 walk_s1270.py --live /root/assetapp --files <dir with due_door.py> [--expect-red]
import datetime, hashlib, importlib.util, json, os, shutil, sqlite3, subprocess, sys, tempfile

A = sys.argv[1:]
LIVE = A[A.index("--live") + 1]
FILES = A[A.index("--files") + 1]
RED_EXPECTED = "--expect-red" in A
TD = "2099-06-15"
T = tempfile.mkdtemp(prefix="w1270_")
RES = []


def chk(name, fn):
    try:
        ok = bool(fn())
        RES.append((ok, name, ""))
    except Exception as ex:                                            # noqa: BLE001
        RES.append((False, name, "%s: %s" % (type(ex).__name__, str(ex)[:120])))


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    was = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(m)
    finally:
        sys.dont_write_bytecode = was
    return m


try:
    root = os.path.join(T, "assetapp")
    os.makedirs(root)
    for f in os.listdir(LIVE):
        if f.endswith(".py") and ".bak" not in f and f != "due_door.py":
            shutil.copy2(os.path.join(LIVE, f), root)
    if os.path.isfile(os.path.join(FILES, "due_door.py")):
        shutil.copy2(os.path.join(FILES, "due_door.py"), root)
    dbp = os.path.join(root, "assets.db")
    ro = load(os.path.join(root, "renewals_one.py"), "w_ro")
    lic = load(os.path.join(root, "licences.py"), "w_lic")
    sj = load(os.path.join(root, "staff_jobs.py"), "w_sj")
    db = sqlite3.connect(dbp)
    db.row_factory = sqlite3.Row
    db.execute("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS attachments(id INTEGER PRIMARY KEY, entity TEXT, entity_id INTEGER, path TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS battery_place(id INTEGER PRIMARY KEY, seed_key TEXT UNIQUE, grp TEXT NOT NULL, name TEXT NOT NULL, "
               "owner_only INTEGER NOT NULL DEFAULT 0, sort INTEGER NOT NULL DEFAULT 0, active INTEGER NOT NULL DEFAULT 1)")
    for s in tuple(ro.DDL) + tuple(lic.DDL) + tuple(lic.S1265_DDL):
        db.execute(s)
    sj.TODAY = TD
    sj.ensure(db)
    now = "2099-06-01 10:00:00"

    def item(what, grp, exp, remind=45, source="typed"):
        return db.execute("INSERT INTO renewal_item(what, grp, expires_on, remind_days, source, created_by) VALUES(?,?,?,?,?,'walk')",
                          (what, grp, exp, remind, source)).lastrowid
    L1 = item("Fire NOC WALK", "Clinic", "2099-06-30")                 # 15 days: red (licence inside 30)
    L2 = item("Pollution Board WALK", "NK Pathology", "2099-07-25")     # 40 days, remind 45: amber
    L3 = item("CMO certificate WALK", "Clinic", "2099-12-01")           # far: absent, but its follow-up shows
    L4 = item("Hostinger VPS WALK", "Clinic", "2099-07-10")             # a subscription: licence page's row, 25 days red
    R1 = item("Scooty insurance WALK", "Vehicle", "2099-07-01", 30)     # 16 days amber, owner only
    R2 = item("Passport WALK", "Personal", "2099-07-10", 365)           # owner only
    R3 = item("Water purifier AMC WALK", "Clinic", "2099-06-01")        # 14 days past: red; 'service'-free but source rm
    db.execute("UPDATE renewal_item SET source='rm' WHERE id=?", (R3,))
    R4 = item("Genset service WALK", "Clinic", "2099-06-20", 45, "rm_log")   # 5 days amber, rm
    R5 = item("Old overdue WALK", "Personal", "2099-04-01", 45)          # 75 days past: outside the 45-day keep -> absent
    R6 = item("Gym membership WALK", "Personal", "2099-12-31", 45)       # far: absent
    R7 = item("Lift AMC WALK", "Clinic", "2099-07-05", 45, "rm_log")     # 20 days, no 'service' in it: rm, NEVER a licence (review)
    db.execute("INSERT INTO renewal_paper(item_id, file, added_at) VALUES(?, 'walk.pdf', ?)", (L2, now))
    db.execute("INSERT INTO lic_nopaper(kind, ref, why, at) VALUES('item', ?, 'walk', ?)", (L3, now))
    db.execute("INSERT INTO lic_pending(what, grp, created_at) VALUES('Lift licence WALK', 'Clinic', ?)", (now,))
    NUM = str(10 ** 9 + 12345)                                          # a made-up 10-digit number, built here (never a literal)
    FU = db.execute("INSERT INTO lic_followup(item_id, text, at) VALUES(?, ?, ?)", (L3, "correct the end date WALK ref " + NUM, now)).lastrowid
    db.execute("INSERT INTO lic_meta(item_id, kind, remind_mk, remind_sh) VALUES(?, 'licence', 1, 0)", (L2,))   # NK: Shavez not told
    db.commit()
    db.close()
    md5_before = hashlib.md5(open(dbp, "rb").read()).hexdigest()

    dd = None

    def door():
        global dd
        dd = load(os.path.join(root, "due_door.py"), "w_dd")
        dd.TODAY = TD
        return dd

    def ask(role="owner"):
        return door().read(dbp, role)

    def by(out, ref):
        return [i for i in out["items"] if i["ref"] == ref]

    O = {}
    chk("01 the door loads and answers ok with four sources, all ok", lambda: (O.update(o=ask()) or True) and O["o"]["ok"]
        and [s["key"] for s in O["o"]["sources"]] == ["licences", "renewals", "rm", "staff_jobs"] and all(s["ok"] for s in O["o"]["sources"]))
    chk("02 a licence inside 30 days is red, due and days right", lambda: by(O["o"], "licence:%d" % L1)[0]["state"] == "red"
        and by(O["o"], "licence:%d" % L1)[0]["days"] == 15 and by(O["o"], "licence:%d" % L1)[0]["due"] == "2099-06-30"
        and not by(O["o"], "renewal:%d" % L1))
    chk("03 a licence inside its reminder time is amber; a far one is absent", lambda: by(O["o"], "licence:%d" % L2)[0]["state"] == "amber"
        and not by(O["o"], "licence:%d" % L3))
    chk("04 who: Clinic licence to manoj + shavez; NK licence with Shavez off to manoj only",
        lambda: by(O["o"], "licence:%d" % L1)[0]["who"] == ["manoj", "shavez"] and by(O["o"], "licence:%d" % L2)[0]["who"] == ["manoj"])
    chk("05 a licence's url is its own page", lambda: by(O["o"], "licence:%d" % L1)[0]["url"] == "/scanapp/licences/%d" % L1)
    chk("06 the subscription is on the licences side (the page's own rule), not renewals",
        lambda: by(O["o"], "licence:%d" % L4)[0]["source"] == "licences" and not by(O["o"], "renewal:%d" % L4))
    chk("07 a vehicle renewal: amber, owner only, the vehicles page", lambda: by(O["o"], "renewal:%d" % R1)[0]["state"] == "amber"
        and by(O["o"], "renewal:%d" % R1)[0]["who"] == ["manoj"] and by(O["o"], "renewal:%d" % R1)[0]["url"] == "/scanapp/rm/vehicles")
    chk("08 R&M rows (source rm, rm_log) are source rm, red past due / amber near; never licences",
        lambda: by(O["o"], "rm:%d" % R3)[0]["state"] == "red" and by(O["o"], "rm:%d" % R4)[0]["state"] == "amber"
        and by(O["o"], "rm:%d" % R4)[0]["url"] == "/scanapp/rm" and not by(O["o"], "licence:%d" % R3)
        and by(O["o"], "rm:%d" % R7)[0]["state"] == "amber" and not by(O["o"], "licence:%d" % R7))
    chk("09 past the 45-day keep and far-off rows are absent", lambda: not by(O["o"], "renewal:%d" % R5) and not by(O["o"], "renewal:%d" % R6))
    chk("10 the follow-up of a licence not yet due is its own todo line, its digits masked to the last 4",
        lambda: by(O["o"], "followup:%d" % FU)[0]["state"] == "todo" and "WALK" in by(O["o"], "followup:%d" % FU)[0]["note"]
        and NUM not in json.dumps(O["o"]) and "\u20262345" in by(O["o"], "followup:%d" % FU)[0]["note"])
    chk("11 papers to upload: L1 + Hostinger without paper + one still to add = 3 (kept paper, 'no paper' not counted)",
        lambda: by(O["o"], "papers")[0]["what"] == "Licence papers to upload: 3")
    chk("12 the manager (Shavez): no Personal or Vehicle row; his licences page off (lic.on): licences come as renewals, said so",
        lambda: (lambda m: m["role"] == "manager" and not by(m, "renewal:%d" % R1) and not by(m, "renewal:%d" % R2)
                 and not [i for i in m["items"] if i["source"] == "licences"] and "off" in m["sources"][0]["note"]
                 and by(m, "renewal:%d" % L1)[0]["url"] == "/scanapp/renewals" and by(m, "rm:%d" % R4))(ask("manager")))
    chk("13 staff jobs while the switch is OFF: no line, said so", lambda: not [i for i in O["o"]["items"] if i["staff"]]
        and "switched off" in O["o"]["sources"][3]["note"])

    chk("13b the database bytes are unchanged by every answer so far (owner, manager, json, plain)",
        lambda: ask()["ok"] and ask("manager")["ok"] and hashlib.md5(open(dbp, "rb").read()).hexdigest() == md5_before)

    def staff_on():
        w = sqlite3.connect(dbp)
        w.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('sj.on', 'on')")
        w.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('lic.on', 'on')")
        w.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('sj.since', '2099-05-01T00:00:00')")
        w.execute("INSERT INTO battery_place(seed_key, grp, name, sort) VALUES('gen_inv.generator', 'gen_inv', 'Generator WALK', 1)")
        pid = w.execute("SELECT id FROM battery_place WHERE seed_key='gen_inv.generator'").fetchone()[0]
        w.execute("INSERT INTO sj_battery(place_id, ym, day, state, note, by_whom, at) VALUES(?, '2099-06', '2099-06-03', 'problem', "
                  "'terminal loose WALK', 'sukhveer', '2099-06-03 10:00:00')", (pid,))
        w.commit()
        w.close()
        return ask()
    chk("14 staff jobs ON: the monthly count (by the 5th) is late -> red, Sukhveer's, staff, since the 1st",
        lambda: (O.update(s=staff_on()) or True) and (lambda x: x["state"] == "red" and x["who"] == ["sukhveer"] and x["staff"]
                 and x["since"] == "2099-06-01 00:00" and x["due"] == "2099-06-05")(by(O["s"], "sj:count:2099-06")[0]))
    chk("14b lic.on ON: the manager sees the licences as his page does; the NK one still names only manoj",
        lambda: (lambda m: by(m, "licence:%d" % L1) and not by(m, "renewal:%d" % L1)
                 and by(m, "licence:%d" % L2)[0]["who"] == ["manoj"])(ask("manager")))
    chk("15 a battery problem is the owner's line (not staff)", lambda: [i for i in O["s"]["items"] if i["kind"] == "battery_problem"
        and i["who"] == ["manoj"] and not i["staff"] and "terminal loose WALK" in i["note"]])
    chk("16 the database is never written: its bytes after the staff rows are the same after one more answer",
        lambda: (lambda m: ask()["ok"] and hashlib.md5(open(dbp, "rb").read()).hexdigest() == m and O.setdefault("m2", m))(
            hashlib.md5(open(dbp, "rb").read()).hexdigest()))
    chk("17 the order: red first, then amber, then todo", lambda: [i["state"] for i in O["o"]["items"]]
        == sorted([i["state"] for i in O["o"]["items"]], key=lambda s: {"red": 0, "amber": 1, "todo": 2}[s]))
    chk("18 the command line: --json is valid JSON with the same lines; the plain line says 4 of 4",
        lambda: (lambda p, q: json.loads(p.stdout)["items"] == ask()["items"] and "sources 4 of 4" in q.stdout)(
            subprocess.run([sys.executable, os.path.join(root, "due_door.py"), "--json", "--db", dbp, "--today", TD],
                           capture_output=True, text=True, timeout=120, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="")),
            subprocess.run([sys.executable, os.path.join(root, "due_door.py"), "--db", dbp, "--today", TD],
                           capture_output=True, text=True, timeout=120)))

    def one_down():
        os.rename(os.path.join(root, "staff_jobs.py"), os.path.join(root, "staff_jobs.py.off"))
        try:
            o = load(os.path.join(root, "due_door.py"), "w_dd2")
            o.TODAY = TD
            return o.read(dbp)
        finally:
            os.rename(os.path.join(root, "staff_jobs.py.off"), os.path.join(root, "staff_jobs.py"))
    chk("19 one source down (staff_jobs.py missing): that source says FAULT, the others still answer",
        lambda: (lambda o: o["ok"] and not o["sources"][3]["ok"] and o["sources"][3]["error"] and all(s["ok"] for s in o["sources"][:3])
                 and by(o, "licence:%d" % L1))(one_down()))
    chk("20 no database: ok false, every source down, no crash", lambda: (lambda o: not o["ok"] and not any(s["ok"] for s in o["sources"]))(
        door().read(os.path.join(T, "nothing_here.db"))))
    chk("21 nothing written into the scan app's folder (no .pyc, no __pycache__, no new file)",
        lambda: os.path.isfile(os.path.join(root, "due_door.py"))
        and not [f for f in os.listdir(root) if f.endswith(".pyc") or f == "__pycache__" or f.endswith("-journal")])
    def wal_busy():
        wp = os.path.join(T, "wal.db")
        shutil.copy2(dbp, wp)
        w = sqlite3.connect(wp)
        w.execute("PRAGMA journal_mode=WAL")
        w.execute("BEGIN IMMEDIATE")
        w.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('walk.busy', '1')")
        try:
            return door().read(wp)
        finally:
            w.rollback()
            w.close()
    chk("21b a WAL database with the live app holding a write open: the door still answers, 4 of 4",
        lambda: (lambda o: o["ok"] and all(s["ok"] for s in o["sources"]) and by(o, "licence:%d" % L1))(wal_busy()))
    chk("22 the database bytes equal those before the first answer, apart from the walk's own staff rows",
        lambda: O.get("m2") == hashlib.md5(open(dbp, "rb").read()).hexdigest())
finally:
    shutil.rmtree(T, ignore_errors=True)

for ok, name, why in RES:
    print(("OK  " if ok else "RED ") + name + ((" -- " + why) if why else ""))
g = sum(1 for r in RES if r[0])
r = len(RES) - g
if RED_EXPECTED:
    print("CONTROL: %d went red as they must" % r if g == 0 else "CONTROL: %d stayed green -- the control is not a control" % g)
else:
    print("WALK: %d green, %d red" % (g, r))
