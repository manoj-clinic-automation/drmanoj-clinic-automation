#!/usr/bin/env python3
"""walk_s1668.py -- S1668_GENSET_RM_TOTAL (F-2106a) on a made-up root (the real app, a fresh assets.db the app makes itself).
    python3 -B walk_s1668.py --live <the app folder> --files <folder holding asset_machine.py>
The machine page's totals line counts the machine's R&M jobs with its Service-log rows: the genset with one Rs 800 service log and
one Rs 5,200 R&M job reads 'Spent since Rs 6,000 on 2 repairs/services' for the owner; a voided job, another machine's job and a job
tied to an earlier machine of the same id are not counted; an 'MK' job is counted for the owner, not for Shavez; Shavez with R&M
switched off sees the service log alone. No live data. Prints 'FAILS <n> of <m>' and 'RESULT GREEN|RED'. The control must go red."""
import os, re, shutil, sqlite3, subprocess, sys, tempfile
A0 = sys.argv[1:]
def opt(k, d=None): return A0[A0.index(k) + 1] if k in A0 else d
LIVE, FILES, DATA = opt("--live", "/root/assetapp"), opt("--files"), opt("--data")
work = tempfile.mkdtemp(prefix="walk_s1668_")
try:
    app = os.path.join(work, "app"); os.makedirs(app)
    for f in os.listdir(LIVE):
        p = os.path.join(LIVE, f)
        if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
            shutil.copy(p, os.path.join(app, f))
    if FILES:
        shutil.copy(os.path.join(FILES, "asset_machine.py"), os.path.join(app, "asset_machine.py"))
    for d in ("uploads", "key", "fin", "shared"):
        os.makedirs(os.path.join(work, d))
    open(os.path.join(work, "key", "k"), "w").write("made-up\n")
    db = os.path.join(work, "assets.db")
    env = dict(os.environ, ASSETS_DB=db, ASSETS_UPLOADS=os.path.join(work, "uploads"), SHARED_LIB_DIR=os.path.join(work, "shared"),
               SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "k"), SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1",
               CLINIC_PORTAL_DIR=os.path.join(work, "no"), FINANCE_LOCAL_URL="http://127.0.0.1:9",
               FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "s.json"), READER_WATCH_STATE=os.path.join(work, "r.json"),
               READER_WATCH_STUB=os.path.join(work, "r.l"), READER_WATCH_ALL_OFF=os.path.join(work, "off"),
               FINANCE_DB_FOR_STOCK=os.path.join(work, "fin", "f.db"), OTHERDOC_ALL_OFF=os.path.join(work, "ALL_OFF"))
    inner = r'''
import os, sys, sqlite3, re
sys.path[:] = [os.environ["S1668_APP"]] + [p for p in sys.path if p and os.path.abspath(p) != os.path.abspath(".")]
import asset_register as A
R = []
def ok(n, c, x=""):
    R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ((" -- " + str(x)[:240]) if (x and not c) else ""))
OWN = {"id": 1, "username": "manoj", "display_name": "Dr Manoj", "role": "owner", "active": 1}
MGR = {"id": 2, "username": "shavez", "display_name": "Shavez", "role": "manager", "active": 1}
WHO = {"u": OWN}
A.current_user = lambda: WHO["u"]
RM = sys.modules.get("rm")
ok("M0 rm and asset_machine mounted", RM is not None and getattr(RM, "MOUNTED", False) and sys.modules.get("asset_machine") is not None)
db = sqlite3.connect(os.environ["ASSETS_DB"]); db.row_factory = sqlite3.Row
db.execute("INSERT OR IGNORE INTO locations(name) VALUES('Clinic walk')")
loc = db.execute("SELECT id FROM locations WHERE name='Clinic walk'").fetchone()[0]
ca = "2026-01-02 10:00:00"
g = db.execute("INSERT INTO assets(name, location_id, category, status, created_at) VALUES('Genset walk', ?, 'Generator', 'Active', ?)", (loc, ca)).lastrowid
o = db.execute("INSERT INTO assets(name, location_id, category, status, created_at) VALUES('Printer walk', ?, 'Printer', 'Active', ?)", (loc, ca)).lastrowid
db.execute("INSERT INTO service_logs(asset_id, log_date, work, cost, done_by, created_at) VALUES(?, '2026-11-01', 'Service', 800, 'walk', ?)", (g, ca))
def job(aid, amt, fw="clinic", voided="", aca=ca):
    db.execute("INSERT INTO rm_job(title, trade, asset_id, asset_created_at, for_whom, final_amount, work_date, made_by, made_at, voided_at) "
               "VALUES('walk job', 'machine', ?, ?, ?, ?, '2026-12-01', 'walk', '2026-12-01 10:00:00', ?)", (aid, aca, fw, amt, voided))
job(g, 5200); job(g, 999, voided="2026-12-02 10:00:00"); job(o, 700); job(g, 333, aca="2025-01-01 00:00:00")
db.commit()
c = A.app.test_client()
def tot():
    h = c.get("/assets/%d" % g).get_data(as_text=True)
    m = re.search(r"id=s557totals[^>]*>([^<]*)<", h)
    return m.group(1) if m else ("<no totals line> " + h[:120])
WHO["u"] = OWN
t1 = tot()
ok("T1 owner: the genset counts its Rs 5,200 R&M job with the Rs 800 log", "6,000" in t1 and "2 repairs/services" in t1, t1)
job(g, 100, fw="mk"); db.commit()
t2 = tot()
ok("T2 owner: an MK job counts for the owner", "6,100" in t2 and "3 repairs/services" in t2, t2)
WHO["u"] = MGR
db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('rm.on', 'on')")
db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?, 'on')", (sys.modules["asset_machine"].SWITCH,)); db.commit()
t3 = tot()
ok("T3 Shavez, R&M on: the MK job not counted for him", "2 repairs/services" in t3, t3)
db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('rm.on', 'off')"); db.commit()
t4 = tot()
ok("T4 Shavez, R&M off: the service log alone", "1 repair/service" in t4, t4)
WHO["u"] = OWN
ho = c.get("/assets/%d" % o).get_data(as_text=True)
mo = re.search(r"id=s557totals[^>]*>([^<]*)<", ho)
ok("T5 the printer: its own Rs 700 job only", mo is not None and "700" in mo.group(1) and "1 repair/service" in mo.group(1), mo and mo.group(1))
print("FAILS %d of %d" % (R.count(False), len(R)))
'''
    r = subprocess.run([sys.executable, "-B", "-W", "ignore", "-c", inner], env=dict(env, S1668_APP=app), cwd=work, capture_output=True, text=True, timeout=300)
    out = r.stdout
    n_fail = int(re.search(r"FAILS (\d+) of (\d+)", out).group(1)) if "FAILS" in out else 99
    print("\n".join(l for l in out.splitlines() if not l.startswith("FAILS")))
    for l in r.stderr.splitlines():
        if "S1668" in l:
            print("  stderr (walk note): " + l[:200])
    if r.returncode or "FAILS" not in out:
        print(r.stderr[-1500:])
    R2 = []
    nf = n_fail + R2.count(False)
    print("FAILS %d of %d" % (nf, len([l for l in out.splitlines() if l.startswith(("PASS", "FAIL")) and not l.startswith("FAILS")]) + len(R2)))
    print("RESULT " + ("GREEN" if nf == 0 else "RED"))
finally:
    shutil.rmtree(work, ignore_errors=True)
