#!/usr/bin/env python3
"""walk_s1252.py <dir holding clinic_health_report.py + docterz_missing_alert.py> <scratch>. Made-up data only, no network,
no mail: the health report's sends are never called; the alert runs dry on a made-up finance.db. Prints RESULT S1252 n/m."""
import datetime as dt, importlib.util, json, os, sqlite3, sys, time
D, SCR = sys.argv[1], sys.argv[2]
os.makedirs(SCR, exist_ok=True)
ok = []


def chk(name, cond):
    ok.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


# --- the health mail ---
def fresh(mode):
    legs = [{"name": "Marg purchase feed", "verdict": "STALE" if mode == "stale" else "OK", "age_words": "2 days ago"},
            {"name": "leg two", "verdict": "OK"}]
    gen = time.time() - (40 * 3600 if mode == "old" else 3600)
    json.dump({"generated_iso": "2026-12-13T03:00:00", "generated_epoch": gen, "counts": {"total": 2}, "legs": legs},
              open(os.path.join(SCR, "f.json"), "w"))
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d")
    json.dump({"shouted": {"Marg purchase feed|" + today: "STALE"} if mode in ("stale", "shout") else {}},
              open(os.path.join(SCR, "s.json"), "w"))


os.environ["S1252_FRESH_JSON"] = os.path.join(SCR, "f.json")
os.environ["S1252_FRESH_STATE"] = os.path.join(SCR, "s.json")
H = load("chr", os.path.join(D, "clinic_health_report.py"))
H.svc_is_active = lambda n: True
H.disk_percent_used = lambda: 40
H.read_heartbeat = lambda f: (True, "2026-12-13T00:00:00Z", 1.0)
H.watchdog_actions_last_24h = lambda: []
def body(mode):
    fresh(mode); s, b, n, okk = H.build_report(); return b
b = body("clean"); chk("H1 the mail has a DATA FEEDS line", "DATA FEEDS" in b)
chk("H2 all fresh says so", "all 2 fresh" in b)
b = body("stale"); chk("H3 a stale leg is named in the line", "1 of 2 stale" in b and "Marg purchase feed: STALE" in b)
chk("H4 a stale leg goes to ANYTHING NEEDING YOU", "Data feeds: 1 stale -- Marg purchase feed" in b.split("ANYTHING NEEDING YOU:")[1])
b = body("old"); chk("H5 a record 40 h old is flagged", "has not run for 40 h" in b)
b = body("shout"); chk("H6 a leg shouted today but fine now is named, not flagged",
                       "shouted stale today/yesterday: Marg purchase feed" in b and "Data feeds" not in b.split("ANYTHING NEEDING YOU:")[1])
os.remove(os.path.join(SCR, "f.json")); s_, b, n_, o_ = H.build_report()
chk("H7 an unreadable record is flagged, the mail still builds", "freshness record could not be read" in b)

# --- the missing-report alert ---
db = os.path.join(SCR, "fin.db")
if os.path.exists(db):
    os.remove(db)
c = sqlite3.connect(db)
c.executescript("""CREATE TABLE docterz_export (id INTEGER PRIMARY KEY AUTOINCREMENT, drive_id TEXT NOT NULL, drive_name TEXT NOT NULL DEFAULT '',
 drive_mtime TEXT NOT NULL DEFAULT '', md5 TEXT NOT NULL, kind TEXT NOT NULL, business_date TEXT NOT NULL DEFAULT '', rows INTEGER NOT NULL DEFAULT 0,
 stored TEXT NOT NULL DEFAULT '', status TEXT NOT NULL, note TEXT NOT NULL DEFAULT '', taken_at TEXT NOT NULL, due_from TEXT NOT NULL DEFAULT '',
 due_to TEXT NOT NULL DEFAULT '');
CREATE TABLE slip (id INTEGER PRIMARY KEY AUTOINCREMENT, day TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'ok', logged_at TEXT NOT NULL DEFAULT '');""")
def exp(kind, day, taken, due_to=""):
    c.execute("INSERT INTO docterz_export (drive_id, md5, kind, business_date, status, taken_at, due_to) VALUES (?,?,?,?,?,?,?)",
              ("d%s%s" % (kind, day), "m", kind, day, "current", taken, due_to))
exp("consultation", "2026-12-01", "2026-12-01 21:00:00")                          # the first export ever
exp("followup", "2026-12-10", "2026-12-10 20:42:04", "2026-12-12")                # 10-Dec: a follow-up log only, no slip (his off day)
exp("followup", "2026-12-09", "2026-12-09 21:00:00", "2026-12-12")                # 09-Dec: follow-up + slips, consultation missing
c.execute("INSERT INTO slip (day, logged_at) VALUES ('2026-12-09','2026-12-09 11:00:00')")
c.execute("INSERT INTO slip (day, logged_at) VALUES ('2026-12-08','2026-12-08 11:00:00')")  # 08-Dec: slips, no export at all
c.commit(); c.close()
A = load("dma", os.path.join(D, "docterz_missing_alert.py"))
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
def run(day, h=21, m=45):
    d = dt.datetime.fromisoformat(day).replace(hour=h, minute=m, tzinfo=IST)
    return A.run("evening", now=d, db=db, state=os.path.join(SCR, "st.json"), dry=True, off_dir=os.path.join(SCR, "nooff"))
r = run("2026-12-10"); chk("A1 10-Dec (a follow-up log only, no slip): nothing sent, taken as a closed day", r.get("why") == "no_work")
r = run("2026-12-09"); chk("A2 09-Dec (slips logged, consultation missing): still alerts", r.get("why") not in ("no_work", "both", "unreadable") and "consultation" in r.get("missing", []))
r = run("2026-12-08"); chk("A3 08-Dec (slips, no export at all): still alerts both", set(r.get("missing", [])) == {"consultation", "followup"} and r.get("why") != "no_work")
st = A.read_day(db, dt.date(2026, 12, 10)); st["slips"] = None
chk("A4 slip table unreadable: a follow-up log still counts as a sign", A.judge(st)[1] is True)
print("RESULT S1252 %d/%d" % (sum(ok), len(ok)))
