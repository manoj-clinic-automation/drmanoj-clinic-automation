#!/usr/bin/env python3
"""walk_s1627.py -- S1627_DOCTOR_WIDE's walk on a made-up root (never the server's pages, never a real site: a local made-up server and
stand-in fetchers). Usage: walk_s1627.py <dir holding doctor_core.py, doctor_probe.py, job_marks.py> [a real staff_ledger.py to run its
selftest on the fixed clock]. Proves: 'health' (today's 22 rows read as they are -> no finding; his own rows never; each system row amber /
red -> the right severity and project; an unknown row S3; the lab PC row; Blind without the token or the door); the door (no token 403,
a wrong one 403, the right one the rows, a broken health reader said not raised); 'phones' (silent 60 min in the lab's hours S2, 30 min
nothing, the lab shut nothing, minutes counted from 08:30, no table / no db Blind); 'sites' (the probe: ok, 200 without its word, a bad
certificate, no answer; one bad hour S2 for an S1 site, two hours S1, recovery resets; stale probe Blind); 'selftests' (the fixed clock
reaches the ledger; every path it could touch is a temporary one; a failure S2; job_pulse's own); the card's names. Prints PASS/FAIL and
RESULT S1627 n/m. The control: the live files go red."""
import datetime as dt
import http.server
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import threading
import types

D = os.path.abspath(sys.argv[1])
REAL_LEDGER = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else ""
W = tempfile.mkdtemp(prefix="walk1627_")
N, OK = [0], [0]


def t(name, cond, why=""):
    N[0] += 1
    OK[0] += 1 if cond else 0
    print("%s %02d %s%s" % ("PASS" if cond else "FAIL", N[0], name, "" if cond else ("  -- " + str(why)[:240])))


def fin():
    print("RESULT S1627 %d/%d" % (OK[0], N[0]))
    shutil.rmtree(W, ignore_errors=True)
    sys.exit(0)


os.environ.update(DOCTOR_DB=os.path.join(W, "finance.db"), DOCTOR_PROBE=os.path.join(W, "logs", "doctor_probe.json"),
                  PROBE_OUT=os.path.join(W, "logs", "doctor_probe.json"), DOCTOR_LAB_DB=os.path.join(W, "lab.db"),
                  DOCTOR_RING_OFF=os.path.join(W, "RING_OFF"), TZ="Asia/Kolkata", PULSE_DIR=os.path.join(W, "pulse"))
open(os.environ["DOCTOR_RING_OFF"], "w").close()
sys.path.insert(0, D)
try:
    import doctor_core as dc
    import doctor_probe as pr
except Exception as ex:                                              # noqa: BLE001
    t("doctor_core.py and doctor_probe.py import", False, ex)
    fin()
t("doctor_core.py and doctor_probe.py import", True)
if not hasattr(dc, "check_health"):
    t("doctor_core.py carries the four new checks", False, "no check_health")
    fin()
names = [n for n, _f in dc.CHECKS]
t("doctor_core.py carries the four new checks, and keeps every older one", all(k in names for k in ("health", "phones", "sites", "selftests")) and
  all(k in names for k in ("errors", "freshness", "services", "watchman", "certs", "attendance", "phone", "pharmacy-data", "crawl", "jobs")), names)
T = dt.datetime(2026, 12, 26, 11, 0, 0)
LONG = "98765" + "43210"                                             # a phone-shaped number, made here (the publish gate)
WALK_TOK = "-".join(("walk", "tok", "s1627"))                          # a stand-in cron token, made here (the publish gate)

# ------------------------------------------------------------------------------------------------ 1. health: today's rows as read live
TODAY = [("days", "warn"), ("drawer", "warn"), ("renewals", "warn"), ("push", "ok"), ("upisplit", "info"), ("corrlist", "info"), ("upi", "ok"),
         ("margmonth", "ok"), ("flags", "info"), ("backup", "ok"), ("pipeline", "ok"), ("outbox", "ok"), ("watcher", "ok"), ("medical", "ok"),
         ("link", "ok"), ("tailscale", "ok"), ("margbackup", "ok"), ("gasdrift", "info"), ("reception", "info"), ("stmtroad", "ok"),
         ("mounts", "ok"), ("nevfired", "info")]


def payload(over=None, lab=("labpc", "ok")):
    rows = [dict(key=k, state=(over or {}).get(k, s), label=k.title(), detail="detail of %s %s" % (k, LONG)) for k, s in TODAY]
    for k, s in (over or {}).items():
        if k not in dict(TODAY):
            rows.append(dict(key=k, state=s, label="New row", detail="x"))
    return dict(ok=True, health=dict(checks=rows, worst="warn"), labpc=dict(key=lab[0], state=lab[1], detail="heard 3 min ago") if lab else None)


it = dc.health_items(payload(), "2026-12-26 11:00:00")
t("today's 22 rows as read live: no finding (his own amber rows -- days, drawer, renewals -- are his work)", it == [], it)
it = {i["key"]: i for i in dc.health_items(payload({"backup": "bad", "reception": "warn", "push": "bad", "margbackup": "bad", "tailscale": "bad",
                                                         "mounts": "warn", "days": "bad", "newrow": "bad", "upisplit": "bad"}, ("labpc", "bad")), "2026-12-26 11:00:00")}
t("a red backup S1 (parent); a red Marg backup S1 (Sanjeevni)", it.get("backup", {}).get("severity") == "S1" and it["backup"]["project"] == "parent" and
  it.get("margbackup", {}).get("severity") == "S1" and it["margbackup"]["project"] == "sanj", (it.get("backup"), it.get("margbackup")))
t("an amber reception PC S2; a red Marg report S2 (Sanjeevni); amber 'parts not loaded' S2 (not S1)", it.get("reception", {}).get("severity") == "S2" and
  it.get("push", {}).get("severity") == "S2" and it["push"]["project"] == "sanj" and it.get("mounts", {}).get("severity") == "S2", it)
t("the lab PC's red row S2, NK Pathology", it.get("labpc", {}).get("severity") == "S2" and it["labpc"]["project"] == "nk", it.get("labpc"))
t("a red Tailscale S3; an unknown red row S3 'does not know'", it.get("tailscale", {}).get("severity") == "S3" and it.get("newrow", {}).get("severity") == "S3" and
  "does not know" in it["newrow"]["what"])
t("his own rows are never findings, even red", "days" not in it and "upisplit" not in it and "drawer" not in it)
t("no long number reaches the evidence", all(LONG not in i["evidence"] for i in it.values()), [i["evidence"] for i in it.values()][:2])
t("ok and info rows are never findings", not any(k in it for k in ("upi", "pipeline", "gasdrift", "watcher")))

# ------------------------------------------------------------------------------------------------ 2. the door, in a made-up finance app
try:
    from flask import Flask, jsonify
    HAVE_FLASK = True
except ImportError:
    HAVE_FLASK = False
if HAVE_FLASK:
    fa = types.ModuleType("finance_app")
    fa.CRON_TOKEN = WALK_TOK
    STATE = {"boom": False}

    def _hs(con):
        if STATE["boom"]:
            raise RuntimeError("boom")
        return payload()["health"]
    fa._health_state = _hs
    sys.modules["finance_app"] = fa
    pk = types.ModuleType("pc_kits")
    pk._lab_row = lambda: dict(key="labpc", state="ok", detail="heard 2 min ago")
    sys.modules["pc_kits"] = pk
    app = Flask("walk1627")
    dc.init(app, lambda: None, lambda *a, **k: ({"user": "manoj"}, None))
    cl = app.test_client()
    r0 = cl.get("/finance/console/api/doctor/rows")
    r1 = cl.get("/finance/console/api/doctor/rows", headers={"X-Finance-Cron": "wrong"})
    r2 = cl.get("/finance/console/api/doctor/rows", headers={"X-Finance-Cron": WALK_TOK})
    j2 = r2.get_json() or {}
    t("the door: no token 403, a wrong token 403", r0.status_code == 403 and r1.status_code == 403, (r0.status_code, r1.status_code))
    t("the door: the box's token -> the health rows and the lab PC row", r2.status_code == 200 and len((j2.get("health") or {}).get("checks") or []) == 22 and
      (j2.get("labpc") or {}).get("key") == "labpc", (r2.status_code, list(j2)))
    STATE["boom"] = True
    j3 = cl.get("/finance/console/api/doctor/rows", headers={"X-Finance-Cron": WALK_TOK}).get_json() or {}
    STATE["boom"] = False
    t("the door: a broken health reader is said, not raised", j3.get("health") is None and j3.get("health_error") == "RuntimeError", j3)
    fa.CRON_TOKEN = ""
    os.environ.pop("FINANCE_CRON_TOKEN", None)
    r4 = cl.get("/finance/console/api/doctor/rows", headers={"X-Finance-Cron": ""})
    t("the door: with no token set on the box it opens to nobody", r4.status_code == 403)
    fa.CRON_TOKEN = WALK_TOK
else:
    t("flask is here for the door's walk", False, "no flask")

# ------------------------------------------------------------------------------------------------ 3. check_health through a made-up server
BODY = {"v": payload({"backup": "bad"})}


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get("X-Finance-Cron") != WALK_TOK:
            self.send_response(403)
            self.end_headers()
            self.wfile.write(b'{"ok":false}')
            return
        b = json.dumps(BODY["v"]).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b)

    def log_message(self, *a):
        pass


srv = http.server.HTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
dc.SRC["rows_url"] = "http://127.0.0.1:%d/finance/console/api/doctor/rows" % srv.server_port
dc._cron_token = lambda: WALK_TOK
items, _src = dc.check_health(T)
t("check_health reads the rows through the door: a red backup -> S1", [i["key"] for i in items] == ["backup"] and items[0]["severity"] == "S1", items)
dc._cron_token = lambda: "wrong"
try:
    dc.check_health(T)
    t("a refused door makes the check Blind (no finding opened, none closed)", False, "no Blind")
except dc.Blind as b:
    t("a refused door makes the check Blind (no finding opened, none closed)", "could not be read" in str(b), b)
dc._cron_token = lambda: ""
try:
    dc.check_health(T)
    t("no token on the box: Blind, said in words", False, "no Blind")
except dc.Blind as b:
    t("no token on the box: Blind, said in words", "cron token" in str(b), b)
BODY["v"] = dict(ok=True, health=None, health_error="RuntimeError")
dc._cron_token = lambda: WALK_TOK
try:
    dc.check_health(T)
    t("an empty health part: Blind", False, "no Blind")
except dc.Blind:
    t("an empty health part: Blind", True)
srv.shutdown()

# ------------------------------------------------------------------------------------------------ 4. phones: the lab mobile
LDB = os.environ["DOCTOR_LAB_DB"]
dc.SRC["lab_db"] = LDB
try:
    dc.check_phones(T)
    t("no lab.db: Blind", False, "no Blind")
except dc.Blind:
    t("no lab.db: Blind", True)
c = sqlite3.connect(LDB)
c.execute("CREATE TABLE x (a)")
c.commit()
try:
    dc.check_phones(T)
    t("lab.db without lab_msg_kv: Blind", False, "no Blind")
except dc.Blind:
    t("lab.db without lab_msg_kv: Blind", True)
c.execute("CREATE TABLE lab_msg_kv (k TEXT PRIMARY KEY, v TEXT)")
c.commit()
items, _ = dc.check_phones(T)
t("a mobile never set up: nothing to judge", items == [])


def seen(s):
    c.execute("INSERT OR REPLACE INTO lab_msg_kv (k, v) VALUES ('seen', ?)", (s,))
    c.commit()


seen("2026-12-26 09:50:00")
a, _ = dc.check_phones(T)
seen("2026-12-26 10:30:00")
b2, _ = dc.check_phones(T)
t("silent 70 minutes in the lab's hours: S2 for NK; 30 minutes: nothing", len(a) == 1 and a[0]["severity"] == "S2" and a[0]["project"] == "nk" and b2 == [], (a, b2))
seen("2026-12-25 19:00:00")
x1, _ = dc.check_phones(dt.datetime(2026, 12, 26, 9, 0, 0))
x2, _ = dc.check_phones(dt.datetime(2026, 12, 26, 9, 40, 0))
x3, _ = dc.check_phones(dt.datetime(2026, 12, 26, 21, 0, 0))
t("quiet overnight counts from 08:30: at 09:00 nothing, at 09:40 S2; after 20:30 nothing", x1 == [] and len(x2) == 1 and x3 == [], (x1, x2, x3))
t("its evidence names the time and the minutes, no number", "09:40" not in x2[0]["evidence"] and "70 minutes" in x2[0]["evidence"], x2[0]["evidence"] if x2 else "")
c.close()

# ------------------------------------------------------------------------------------------------ 5. sites: the probe and the check
FAKE = {}


def getter(url):
    return FAKE.get(url, (200, "<title>%s</title>" % {s[1]: s[2] for s in pr.SITES}[url], ""))


os.environ["DOCTOR_NOW"] = "2026-12-26T11:12:00"
rows = pr.sites(getter=getter)
t("the probe: every site ok when each answers 200 with its own word", len(rows) == len(pr.SITES) and all(r["ok"] for r in rows), [r for r in rows if not r["ok"]])
t("the probe covers the portal, the register, the finance app, the scan app, attendance, the website and its www", {r["name"] for r in rows} >= {
    "clinic portal", "staff register", "finance app", "scan app and assets", "attendance", "the website", "the website (www)"})
items, _ = dc.check_sites(dc.now())
t("all ok: no finding", items == [])
FAKE["https://followup.dr-manoj.in/portal/login"] = (200, "<html>LiteSpeed default page</html>", "")
FAKE["https://www.drmanojagarwal.com/"] = (0, "", "its certificate is not right (Hostname mismatch)")
FAKE["https://health.dr-manoj.in/"] = (502, "", "it answered 502")
pr.sites(getter=getter)
it1 = {i["key"]: i for i in dc.check_sites(dc.now())[0]}
t("one bad hour: the portal (an S1 site) reads S2 -- one blip never rings his phone", it1.get("clinic portal", {}).get("severity") == "S2" and
  "not with its own page" in it1["clinic portal"]["evidence"], it1.get("clinic portal"))
t("a certificate for another name: S2, said in words (the www site)", it1.get("the website (www)", {}).get("severity") == "S2" and
  "certificate" in it1["the website (www)"]["evidence"], it1.get("the website (www)"))
t("GutLog wrong: S3 (his own diary)", it1.get("GutLog", {}).get("severity") == "S3")
os.environ["DOCTOR_NOW"] = "2026-12-26T12:12:00"
pr.sites(getter=getter)
it2 = {i["key"]: i for i in dc.check_sites(dc.now())[0]}
t("two hours running: the portal S1", it2.get("clinic portal", {}).get("severity") == "S1" and "2 hours running" in it2["clinic portal"]["evidence"], it2.get("clinic portal"))
del FAKE["https://followup.dr-manoj.in/portal/login"]
os.environ["DOCTOR_NOW"] = "2026-12-26T13:12:00"
pr.sites(getter=getter)
it3 = {i["key"]: i for i in dc.check_sites(dc.now())[0]}
t("the portal answers again: no finding; its count starts again", "clinic portal" not in it3 and
  [r for r in pr._load()["sites"]["rows"] if r["name"] == "clinic portal"][0]["bad_n"] == 0)
os.environ["DOCTOR_NOW"] = "2026-12-26T17:30:00"
try:
    dc.check_sites(dc.now())
    t("a probe older than 3 hours: Blind", False, "no Blind")
except dc.Blind:
    t("a probe older than 3 hours: Blind", True)
st, _txt, why = pr.fetch("http://127.0.0.1:9/", timeout=3)
t("a site that does not answer: status 0, 'no answer'", st == 0 and "no answer" in why, (st, why))

# ------------------------------------------------------------------------------------------------ 6. selftests
SL = os.path.join(W, "fake_ledger.py")
with open(SL, "w") as fh:
    fh.write("import os, datetime, json\n"
             "def selftest():\n"
             "    d = datetime.date.today().isoformat()\n"
             "    paths = [os.environ.get(k, '') for k in ('LEDGER_DIR', 'ATT_BASE', 'STAFF_REGISTER_DB', 'LEDGER_POLICY_SETTINGS')]\n"
             "    open(os.path.join(os.environ['TMPDIR'], '..', 'walk1627_seen.json'), 'w').write(json.dumps([d, paths]))\n"
             "    if os.environ.get('WALK_FAIL'): raise AssertionError('selftest check 134 FAILED: x')\n"
             "    print('SELFTEST PASSED \\u2014 342 maker-checker checks OK')\n")
JP = os.path.join(W, "fake_pulse.py")
with open(JP, "w") as fh:
    fh.write("import sys\nprint('job_pulse selftest: 12/12')\nsys.exit(0)\n")
pr.LEDGER, pr.JOB_PULSE = SL, JP
os.environ["DOCTOR_NOW"] = "2026-12-26T03:55:00"
seenf = os.path.join(tempfile.gettempdir(), "walk1627_seen.json")
if os.path.exists(seenf):
    os.remove(seenf)
rows = {r["name"]: r for r in pr.selftests()}
sv = json.load(open(seenf)) if os.path.exists(seenf) else ["", []]
t("the staff ledger's selftest runs on the fixed clock (15-Nov-2026) and passes, its count read", rows.get("staff_ledger", {}).get("ok") and
  sv[0] == "2026-11-15" and rows["staff_ledger"]["checks"] == 342, (rows.get("staff_ledger"), sv))
t("every path it could touch is a temporary one (never /root)", sv[1] and all(p and not p.startswith("/root") for p in sv[1]), sv[1])
t("the job pulse's selftest runs", rows.get("job_pulse", {}).get("ok"))
items, _ = dc.check_selftests(dc.now())
t("all pass: no finding", items == [])
os.environ["WALK_FAIL"] = "1"
pr.selftests()
os.environ.pop("WALK_FAIL")
items, _ = dc.check_selftests(dc.now())
t("a failing selftest: S2, with its own line", len(items) == 1 and items[0]["severity"] == "S2" and "134 FAILED" in items[0]["evidence"], items)
if REAL_LEDGER and os.path.exists(REAL_LEDGER):
    pr.LEDGER = REAL_LEDGER
    r = {x["name"]: x for x in pr.selftests()}["staff_ledger"]
    t("the REAL staff ledger passes on the fixed clock (F-2340)", r["ok"] and (r["checks"] or 0) >= 300, r)
os.environ["DOCTOR_NOW"] = "2026-12-27T08:00:00"
try:
    dc.check_selftests(dc.now())
    t("a selftest record older than 26 h: Blind", False, "no Blind")
except dc.Blind:
    t("a selftest record older than 26 h: Blind", True)

# ------------------------------------------------------------------------------------------------ 7. the run and the card
os.environ["DOCTOR_NOW"] = "2026-12-26T03:56:00"
con = sqlite3.connect(os.environ["DOCTOR_DB"])
said = dc.run_all(con, only=["selftests", "phones"])
t("the doctor's run takes the new checks (selftests, phones) without a crash", "selftests 0/0/0" in said or "selftests" in said and "FAILED" not in said, said)
t("the card names them", all(x in dc.JS for x in ("health:'The health page'", "phones:'The lab mobile'", "sites:'The sites answer'", "selftests:")))
t("the older names kept", "jobs:'Scheduled jobs'" in dc.JS and "crawl:'Pages and their addresses'" in dc.JS)
con.close()
fin()
