#!/usr/bin/env python3
"""walk_s1621.py -- S1621_DOCTOR_CARD's walk on a made-up root (never the server's files). Usage: walk_s1621.py <dir holding the finance
files to walk> [<finance.db copy>]. Every source is a made-up file in the live shape (the error watch's rows as /finance/packs/errors/api
gave them at 18:2x 25-Dec, freshness.json's legs, the doctor's status and log, the watchman's, the cert doctor's and the silence
watch's state files). The database: a copy of the nightly (D656: in the device VM only), or a made-up one. Prints one line per test and
RESULT S1621 n/m. The control: the live files (no doctor_core.py) go red."""
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

D = os.path.abspath(sys.argv[1])
DBSRC = sys.argv[2] if len(sys.argv) > 2 else ""
W = tempfile.mkdtemp(prefix="walk1621_")
N, OK = [0], [0]


def t(name, cond, why=""):
    N[0] += 1
    OK[0] += 1 if cond else 0
    print("%s %02d %s%s" % ("PASS" if cond else "FAIL", N[0], name, "" if cond else ("  -- " + str(why)[:200])))


def fin():
    print("RESULT S1621 %d/%d" % (OK[0], N[0]))
    shutil.rmtree(W, ignore_errors=True)
    sys.exit(0)


def wj(p, o):
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(o, fh)


src = {k: os.path.join(W, k) for k in ("ew.json", "fr.json", "dlog", "dstat.json", "wstate.json", "cert.json", "att.json")}
os.environ.update(DOCTOR_ERRORS=src["ew.json"], DOCTOR_FRESH=src["fr.json"], DOCTOR_DLOG=src["dlog"], DOCTOR_DSTAT=src["dstat.json"],
                  DOCTOR_WSTATE=src["wstate.json"], DOCTOR_CERT=src["cert.json"], DOCTOR_ATT=src["att.json"], DOCTOR_OFF=os.path.join(W, "OFF"),
                  DOCTOR_DB=os.path.join(W, "finance.db"), TZ="Asia/Kolkata")
DB = os.environ["DOCTOR_DB"]
if DBSRC:
    shutil.copy(DBSRC, DB)
else:
    c = sqlite3.connect(DB)
    c.executescript("CREATE TABLE doctor_run (id INTEGER PRIMARY KEY, at TEXT NOT NULL, version TEXT, took_s REAL, n_red INTEGER, n_amber INTEGER, cap_as_on TEXT, summary TEXT);"
                    "CREATE TABLE doctor_finding (run_id INTEGER NOT NULL, code TEXT NOT NULL, sev TEXT NOT NULL, item TEXT, detail TEXT);"
                    "INSERT INTO doctor_run (at) VALUES ('2026-12-25T00:20:05');"
                    "CREATE TABLE phone_check_run (id INTEGER PRIMARY KEY, day TEXT NOT NULL, manual INTEGER NOT NULL DEFAULT 0, started_at TEXT NOT NULL, started_by TEXT, result TEXT, step TEXT, text TEXT, decided_at TEXT, doctor TEXT);"
                    "INSERT INTO phone_check_run (day, started_at, result, step, decided_at) VALUES ('2026-12-24','2026-12-24T10:00:00','fail','not_in_inbox','2026-12-24T10:45:44');")
    c.commit()
    c.close()

sys.path.insert(0, D)
try:
    import doctor_core as dc
except Exception as ex:                                              # noqa: BLE001 -- the control lands here
    t("doctor_core.py imports from the walked folder", False, ex)
    fin()
t("doctor_core.py imports from the walked folder", True)

con = sqlite3.connect(DB)
dd_before = con.execute("SELECT COUNT(*), COALESCE(SUM(LENGTH(detail)),0) FROM doctor_finding").fetchone()
NOW = "2026-12-25 18:40:00"
os.environ["DOCTOR_NOW"] = NOW


def row(m, page, st, n, verdict, why, first, last, crash=0, designed=0, unknown=0):
    return dict(method=m, page=page, status=st, count=n, verdict=verdict, why=why, first=first, last=last, crash=crash, designed=designed,
                unknown=unknown, kind=st, logs=["followup"], words="")


ROWS = [row("POST", "/finance/api/lab/phone/put", "400", 18, "designed", "designed x1: 'not whole'; not known x17: before the refusal log began", "2026-12-23 13:56:07", "2026-12-25 17:06:06", designed=1, unknown=17),
        row("POST", "/finance/lab/j/api", "400", 36, "not known", "not known x36: before the refusal log began", "2026-12-17 13:09:49", "2026-12-25 16:48:14", unknown=36),
        row("GET", "/finance/api/lab/msg/next", "500", 3, "cause", "Cause: sqlite3.OperationalError: database is locked at finance/lab_msg_watch.py:43 in put_kv", "2026-12-23 12:32:59", "2026-12-25 13:42:59"),
        row("POST", "/finance/api/marg-file", "503", 8, "no trace", "No traceback in the services' logs", "2026-12-17 08:55:16", "2026-12-25 13:16:21"),
        row("POST", "/scanapp/rm/vehicles/%3CTemplateReference%20None%3E", "405", 41, "", "", "2026-12-19 11:22:15", "2026-12-25 11:40:37"),
        row("GET", "/finance/api/lab/jobs/result", "405", 1, "", "", "2026-12-24 20:22:04", "2026-12-24 20:22:04"),
        row("POST", "/finance/lab/subah/api", "500", 5, "no trace", "No traceback", "2026-12-15 17:46:02", "2026-12-21 19:06:28"),
        row("POST", "/finance/made/up/save", "405", 4, "", "", "2026-12-25 09:00:00", "2026-12-25 12:00:00"),
        row("POST", "/finance/made/up/crash", "400", 2, "crash", "crash x2 for patient " + "98765" + "43210", "2026-12-25 10:00:00", "2026-12-25 10:05:00", crash=2)]


def ew(rows, at="2026-12-25 06:40"):
    wj(src["ew.json"], dict(at=at, report=dict(rows=rows)))


ew(ROWS)
wj(src["fr.json"], dict(generated_iso="2026-12-25T18:35:01", legs=[
    dict(name="finance.db off-box copy", group="Backups", verdict="STALE", age_words="2 days ago", max_age_h=26.0),
    dict(name="Marg stock feed", group="Marg lane", verdict="OK", max_age_h=30.0),
    dict(name="Sale bills from Marg", group="Marg lane", verdict="NEVER", max_age_h=50.0)]))
open(src["dlog"], "w").write("25-Dec-2026 09:10:01 IST | auto | FIXED | restarted: clinic-finance | still bad: -\n"
                             "23-Dec-2026 09:10:01 IST | auto | FIXED | restarted: clinic-portal | still bad: -\n"
                             "25-Dec-2026 11:00:00 IST | repair | ALL GOOD | restarted: - | still bad: -\n")
wj(src["dstat.json"], dict(at="25-Dec-2026 18:35:01 IST", verdict="ALL GOOD", restarted=[], still_bad=[]))
wj(src["wstate.json"], dict(down_alerted=[], updated="2026-12-25 18:35:00"))
wj(src["cert.json"], dict(last_run_iso="2026-12-25T17:41:02", due=["rx.dr-manoj.in"], failed=[], waiting=["rx.dr-manoj.in"], fixed=[]))
wj(src["att.json"], dict(last_run_iso="2026-12-25 18:35:00", last_ok_iso="2026-12-25 18:35:00", last_failure_iso="2026-12-25 09:00:00"))

said = dc.run_all(con)
t("a first run reads all eight checks", all(("%s " % k) in said for k, _ in dc.CHECKS) and "BLIND" not in said, said)
t("the data doctor's own doctor_finding is untouched", con.execute("SELECT COUNT(*), COALESCE(SUM(LENGTH(detail)),0) FROM doctor_finding").fetchone() == dd_before)
cols = [r[1] for r in con.execute("PRAGMA table_info(clinic_finding)")]
t("clinic_finding has the protocol's §3 columns", all(c in cols for c in ("id", "check", "key", "first_seen", "last_seen", "count", "severity", "state",
                                                                          "evidence", "kit", "project")), cols)


def one(check, key):
    r = dc.rows(con, "\"check\"=? AND key=?", (check, key))
    return r[0] if len(r) == 1 else (r if r else None)


f = one("errors", "GET /finance/api/lab/msg/next 500")
t("the lab 500 fixed by S1620 before the doctor looked: kept as history, fixed, kit S1620", f and f["state"] == "fixed" and f["kit"] == "S1620", f)
f = one("errors", "POST /scanapp/rm/vehicles/%3CTemplateReference%20None%3E 405")
t("the petrol 405: fixed by S1613, project scan", f and f["state"] == "fixed" and f["kit"] == "S1613" and f["project"] == "scan", f)
f = one("errors", "POST /finance/api/lab/phone/put 400")
t("a designed 400: S3, accepted by rule, project nk", f and f["severity"] == "S3" and f["state"] == "accepted" and f["note"].startswith(dc.BY_RULE) and f["project"] == "nk", f)
f = one("errors", "POST /finance/lab/j/api 400")
t("a 400 before the refusal log: S3 accepted by rule", f and f["state"] == "accepted" and f["severity"] == "S3", f)
f = one("errors", "POST /finance/api/marg-file 503")
t("a 503 with no trace: S3 open, Sanjeevni's", f and f["severity"] == "S3" and f["state"] == "open" and f["project"] == "sanj", f)
f = one("errors", "GET /finance/api/lab/jobs/result 405")
t("a GET on a save-only address: S3", f and f["severity"] == "S3", f)
t("a line older than 72 h is not a finding", one("errors", "POST /finance/lab/subah/api 500") is None)
f = one("errors", "POST /finance/made/up/save 405")
s405 = f
t("a staff save refused today (POST 405): S1 open", f and f["severity"] == "S1" and f["state"] == "open" and f["count"] == 4, f)
f = one("errors", "POST /finance/made/up/crash 400")
t("a crash: S1, and the long number never reaches the evidence", f and f["severity"] == "S1" and ("98765" + "43210") not in f["evidence"], f)
f = one("freshness", "finance.db off-box copy")
t("a STALE backup leg: S1", f and f["severity"] == "S1" and f["state"] == "open", f)
f = one("freshness", "Sale bills from Marg")
t("a NEVER Marg leg: S2, Sanjeevni's", f and f["severity"] == "S2" and f["project"] == "sanj", f)
t("an OK leg is no finding", one("freshness", "Marg stock feed") is None)
f = one("services", "restart clinic-finance")
t("a restart by itself in 24 h: treated", f and f["state"] == "treated" and "clinic-finance" in f["evidence"], f)
t("a restart older than 24 h is no finding; a hand run is not counted", one("services", "restart clinic-portal") is None)
f = one("certs", "rx.dr-manoj.in")
t("a certificate due: S3, treated (it renews itself)", f and f["state"] == "treated" and f["severity"] == "S3", f)
t("attendance OK now: no finding", one("attendance", "machine") is None)
f = one("phone", "reception")
ph = con.execute("SELECT result FROM phone_check_run ORDER BY id DESC LIMIT 1").fetchone()[0]
t("the phone check: FAILED -> S1 with what he can do; passed -> nothing", (f and f["severity"] == "S1" and f["need"]) if ph == "fail" else f is None, (ph, f))
rid = con.execute("SELECT MAX(id) FROM doctor_run").fetchone()[0]
reds = con.execute("SELECT COUNT(DISTINCT code) FROM doctor_finding WHERE run_id=? AND sev='red'", (rid,)).fetchone()[0]
t("pharmacy data: one finding per red rule of the newest run", len(dc.rows(con, "\"check\"='pharmacy-data'")) == reds, reds)

n1 = con.execute("SELECT COUNT(*) FROM clinic_finding").fetchone()[0]
dc.run_all(con)
t("a second run of the same: no new row", con.execute("SELECT COUNT(*) FROM clinic_finding").fetchone()[0] == n1)
t("the count is the source's, not the runs'", one("errors", "POST /finance/made/up/save 405")["count"] == 4)

os.environ["DOCTOR_NOW"] = "2026-12-26 07:00:00"
ew([r for r in ROWS if r["page"] != "/finance/made/up/save"], at="2026-12-26 06:40")
wj(src["fr.json"], dict(generated_iso="2026-12-26T06:50:00", legs=[]))
for k in ("dstat.json",):
    wj(src[k], dict(at="26-Dec-2026 06:55:01 IST", verdict="ALL GOOD", restarted=[], still_bad=["clinic-portal"]))
wj(src["wstate.json"], dict(down_alerted=["clinic-portal.service"], updated="2026-12-26 06:55:00"))
wj(src["cert.json"], dict(last_run_iso="2026-12-26T06:41:02", due=[], failed=[], fixed=["rx.dr-manoj.in"]))
wj(src["att.json"], dict(last_run_iso="2026-12-26 06:55:00", last_ok_iso="2026-12-26 06:00:00", last_failure_iso="2026-12-26 06:55:00"))
dc.run_all(con)
f = one("errors", "POST /finance/made/up/save 405")
t("a thing no longer seen closes itself: fixed, kit '' (cleared by itself)", f and f["state"] == "fixed" and f["kit"] == "" and f["closed_at"], f)
t("the stale leg cleared: closed", one("freshness", "finance.db off-box copy")["state"] == "fixed")
t("the restart is still treated within 24 h", one("services", "restart clinic-finance")["state"] == "treated")
f = one("services", "down clinic-portal")
t("a part the self-repair could not bring back: S1", f and f["severity"] == "S1", f)
f = one("watchman", "down clinic-portal.service")
t("a service the watchman holds DOWN: S1", f and f["severity"] == "S1", f)
t("the certificate renewed: closed", one("certs", "rx.dr-manoj.in")["state"] == "fixed")
f = one("attendance", "machine")
t("the attendance machine silent before 14:00: S2, with what he can do", f and f["severity"] == "S2" and f["need"], f)

os.environ["DOCTOR_NOW"] = "2026-12-26 19:30:00"
again = dict(ROWS[7], first="2026-12-26 19:00:00", last="2026-12-26 19:10:00", count=1)
back = dict(ROWS[2], last="2026-12-26 19:05:00", count=4)
ew([r for r in ROWS if r["page"] not in ("/finance/made/up/save", "/finance/api/lab/msg/next")] + [again, back], at="2026-12-26 19:20")
for k, v in (("fr.json", dict(generated_iso="2026-12-26T19:25:00", legs=[])), ("dstat.json", dict(at="26-Dec-2026 19:25:01 IST", still_bad=[])),
             ("wstate.json", dict(down_alerted=[], updated="2026-12-26 19:25:00")), ("cert.json", dict(last_run_iso="2026-12-26T18:41:02")),
             ("att.json", dict(last_run_iso="2026-12-26 19:25:00", last_ok_iso="2026-12-26 19:25:00", last_failure_iso="2026-12-26 06:55:00"))):
    wj(src[k], v)
dc.run_all(con)
f = one("errors", "POST /finance/made/up/save 405")
t("a thing that comes back re-opens the SAME row (count +1, open)", f and f["id"] == s405["id"] and f["state"] == "open", f)
f = one("errors", "GET /finance/api/lab/msg/next 500")
t("a fixed thing seen after its kit re-opens, saying so", f and f["state"] == "open" and "after S1620" in f["evidence"], f)
t("the restart older than 24 h now: closed", one("services", "restart clinic-finance")["state"] == "fixed")

fid = one("errors", "POST /finance/made/up/crash 400")["id"]
try:
    dc.change(con, dict(act="accept", id=fid, text=""), "manoj")
    t("'It stays' with no reason is refused", False)
except ValueError:
    t("'It stays' with no reason is refused", True)
dc.change(con, dict(act="accept", id=fid, text="a made-up page"), "manoj")
dc.run_all(con)
f = one("errors", "POST /finance/made/up/crash 400")
t("his 'It stays' holds against the check's next run", f["state"] == "accepted" and f["note"].startswith("a made-up page"), f)
dc.change(con, dict(act="reopen", id=fid), "manoj")
t("'Watch it again' re-opens it", one("errors", "POST /finance/made/up/crash 400")["state"] == "open")

os.remove(src["fr.json"])
before = dc.rows(con, "\"check\"='freshness'")
dc.run_all(con)
t("a source not there: the check changes none of its rows", dc.rows(con, "\"check\"='freshness'") == before)
f = one("doctor", "freshness")
t("... and the doctor says why, S2, naming the source", f and f["severity"] == "S2" and "not there" in f["evidence"], f)
wj(src["fr.json"], dict(generated_iso="2026-12-26T05:00:00", legs=[]))
dc.run_all(con)
f = one("doctor", "freshness")
t("a source too old is blind too, with its age", f and f["state"] == "open" and "ago" in f["evidence"], f)
wj(src["fr.json"], dict(generated_iso="2026-12-26T19:25:00", legs=[]))
dc.run_all(con)
t("the source back: the doctor's own finding closes", one("doctor", "freshness")["state"] == "fixed")

c = dc.card(con)
s = json.dumps(c, ensure_ascii=False)
t("the card: counts, needs first, open by severity", c["ok"] and all(k in c for k in ("counts", "needs", "open", "treated", "accepted", "fixed", "checks", "line"))
  and [x["severity"] for x in c["open"]] == sorted([x["severity"] for x in c["open"]]), [x["severity"] for x in c["open"]])
t("no long number anywhere in the card", not re.search(r"\d{10}", s))
t("the card for one project holds only that project", all(x["project"] == "nk" for x in dc.card(con, project="nk")["open"]))
ln = dc.line(con)
t("the morning line: one sentence", ln.startswith("Doctor: ") and ln.endswith(".") and len(ln) <= 300, ln)
print("     line: " + ln)

try:
    from flask import Flask
    app = Flask("w")
    state = {"deny": False}

    def req(level, unit=None):
        return ({"user": "manoj"}, None) if not state["deny"] else (None, ("no", 403))
    dc.init(app, lambda: con, req, "packs")
    cl = app.test_client()
    r = cl.get("/finance/console/api/doctor")
    t("GET the card's door: 200 JSON", r.status_code == 200 and r.get_json()["ok"], r.status_code)
    r = cl.get("/finance/console/doctor.js")
    t("GET doctor.js: 200 javascript", r.status_code == 200 and "javascript" in r.content_type and b"doctorPut" in r.data, r.status_code)
    open(os.path.join(W, "d.js"), "wb").write(r.data)
    r = cl.post("/finance/console/api/doctor", data="x", content_type="text/plain")
    t("POST without JSON: 400", r.status_code == 400)
    r = cl.post("/finance/console/api/doctor", json=dict(act="accept", id=fid, text="no"))
    t("POST a too-short reason: 400 in words", r.status_code == 400 and r.get_json()["error"], r.status_code)
    r = cl.post("/finance/console/api/doctor", json=dict(act="accept", id=fid, text="seen, a made-up page"))
    t("POST 'It stays': 200, the card back", r.status_code == 200 and r.get_json()["note"], r.status_code)
    state["deny"] = True
    t("another login: the console's own gate answers", cl.get("/finance/console/api/doctor").status_code == 403)
    try:
        j = subprocess.run(["node", "--check", os.path.join(W, "d.js")], capture_output=True, text=True, timeout=30)
        t("doctor.js parses (node --check)", j.returncode == 0, j.stderr[:200])
    except FileNotFoundError:
        print("SKIP    doctor.js parse: no node on this machine (proved by node --check in the build VM)")
except ImportError as ex:
    t("flask is here for the doors", False, ex)

h = open(os.path.join(D, "owner_console.html"), encoding="utf-8").read()
t("the console hands the Doctor card a place above the plan, and loads doctor.js",
  h.find("window.doctorHost=dh") != -1 and h.find("window.doctorHost=dh") < h.find("window.planHost=ph") and '<script src="/finance/console/doctor.js" defer>' in h
  and "window.doctorHost=null" in h)
p = open(os.path.join(D, "owner_console.py"), encoding="utf-8").read()
t("owner_console.py mounts doctor_core beside cleanup_plan, guarded", "import doctor_core as _s1621_dc" in p and p.find("_s1404_cp.init") < p.find("_s1621_dc.init"))
hp = os.path.join(D, "clinic_health_report.py")
if os.path.exists(hp):
    hr = open(hp, encoding="utf-8").read()
    t("the health mail's first line is the doctor's (read-only, guarded)", "_s1621_dc.line(_c)" in hr and "mode=ro" in hr and "lines.insert(0" in hr)
else:
    t("the health mail's file is in the walked folder", False, hp)
ro = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
t("the line reads from a read-only connection", dc.line(ro).startswith("Doctor: "))
ro.close()
r = subprocess.run([sys.executable, "-B", os.path.join(D, "doctor_core.py"), "--fixed", "errors", "POST /x 405", "--kit", "S9999", "--since", "2026-12-26 10:00"],
                   capture_output=True, text=True, env=os.environ)
t("--fixed records a kit's fix", "recorded" in r.stdout and con.execute("SELECT kit FROM clinic_fix WHERE key='POST /x 405'").fetchone() == ("S9999",), r.stdout + r.stderr)
open(os.environ["DOCTOR_OFF"], "w").close()
r = subprocess.run([sys.executable, "-B", os.path.join(D, "doctor_core.py"), "--run"], capture_output=True, text=True, env=os.environ)
t("the off switch: --run does nothing and says so", "off" in r.stdout, r.stdout + r.stderr)
con.close()
fin()
