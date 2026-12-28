#!/usr/bin/env python3
"""walk_s1702.py -- S1702_SPEED_REACH_PAGES (the parent, S804, 28-Dec-2026). Walks the five changed files and the new probe on made-up files.
    walk_s1702.py <dir holding home_frame.py login_walk.py ring_common.py doctor_core.py clinic_health_report.py speed_probe.py>
Run on the live files (speed_probe.py from the kit) it goes red.     Last line: RESULT walk_s1702 n/m"""
import datetime as dt, importlib.util, json, os, shutil, sqlite3, sys, tempfile
D = os.path.abspath(sys.argv[1]); W = tempfile.mkdtemp(prefix="w1702_"); res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  -- " + str(w)[:240]))
def fin():
    shutil.rmtree(W, ignore_errors=True); print("RESULT walk_s1702 %d/%d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)
def mod(name, f):
    s = importlib.util.spec_from_file_location(name, os.path.join(D, f)); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
def wj(p, d):
    with open(p, "w", encoding="utf-8") as fh: json.dump(d, fh)
    return p

# ---------------------------------------------------------------- 1 home_frame: a page sent from a file gets its strip
os.environ["S1694_OFF"] = os.path.join(W, "OFF_S1694"); os.environ["HOME_FRAME_REFUSED"] = os.path.join(W, "refused.log")
for k in ("S1618", "S1403", "S1421", "S1353", "S1476", "S1332", "S1321", "S1533", "S1661", "S1369_BAR"):
    os.environ[k + "_OFF"] = os.path.join(W, "never_" + k)
H = mod("hf1702", "home_frame.py")
ok("H01 the file-page reader is there", hasattr(H, "_html_file"))
from flask import Flask, request, send_file
WHO = {"u": ""}
PAGE = os.path.join(W, "review.html"); open(PAGE, "w").write("<html><head><title>Review</title></head><body><h1>Review</h1></body></html>")
JS = os.path.join(W, "x.js"); open(JS, "w").write("var a=1;")
BIG = os.path.join(W, "big.html"); open(BIG, "w").write("<html><body>" + "x" * 2100000 + "</body></html>")
a = Flask("w1702")
a.add_url_rule("/finance/review", "rv", lambda: send_file(PAGE))
a.add_url_rule("/finance/darpan/kal", "dk", lambda: send_file(PAGE))
a.add_url_rule("/finance/x.js", "js", lambda: send_file(JS))
a.add_url_rule("/finance/big", "big", lambda: send_file(BIG))
a.add_url_rule("/finance/inm", "inm", lambda: request.headers.get("If-None-Match") or "none")
a.before_request(lambda: (lambda r: r if isinstance(r, dict) else None)(H.before(request, lambda: WHO["u"], "finance")))
a.after_request(lambda resp: H.after(resp, request, lambda: WHO["u"], "finance"))
c = a.test_client()
def get(u, p, **kw):
    WHO["u"] = u; r = c.get(p, **kw); return r, r.get_data(as_text=True)
r, t = get("manoj", "/finance/review")
ok("H02 the owner: his pill on a page sent from a file", 'id="s1694nav"' in t and "<h1>Review</h1>" in t, t[:200])
ok("H03 ... and no browser copy kept (no ETag, no-store)", "ETag" not in r.headers and "no-store" in (r.headers.get("Cache-Control") or ""), dict(r.headers))
r, t = get("bhawna", "/finance/darpan/kal")
ok("H04 a staff login (bhawna): her bar on a page from a file", "s1321bar" in t and "<h1>Review</h1>" in t, t[:300])
r, t = get("manoj", "/finance/x.js")
ok("H05 a script file is left alone", t == "var a=1;" and "s1694" not in t, t[:80])
r, t = get("manoj", "/finance/big")
ok("H06 an HTML file over 2 MB is left alone", 's1694nav"' not in t and len(t) > 2000000)
r, t = get("manoj", "/finance/inm", headers={"Accept": "text/html", "If-None-Match": '"abc"'})
ok("H07 the owner's page: never 'not modified' (the old copy had no pill)", t.startswith("none"), t[:40])
r, t = get("", "/finance/inm", headers={"Accept": "text/html", "If-None-Match": '"abc"'})
ok("H08 nobody signed in: the browser's copy as before", t.startswith('"abc"'), t[:40])
r, t = get("manoj", "/finance/inm", headers={"Accept": "application/json", "If-None-Match": '"abc"'})
ok("H09 a data call: as before", t.startswith('"abc"'), t[:40])
open(os.environ["S1694_OFF"], "w").close()
r, t = get("manoj", "/finance/review")
ok("H10 switched off: the file page as before", "s1694" not in t)
os.remove(os.environ["S1694_OFF"])

# ---------------------------------------------------------------- 2 login_walk: only a page is judged for its way back
LW = mod("lw1702", "login_walk.py")
ok("L01 the app's manifest is not a page (no finding)", LW.has_way_back('{"name":"Clinic","start_url":"/portal/"}'))
ok("L02 a page with no way back still found", not LW.has_way_back("<html><body><h1>x</h1></body></html>"))
ok("L03 a page with the strip passes", LW.has_way_back('<html><body><div id="s1694nav"></div>' + "".join(LW.WAY_BACK[:1]) + "</body></html>"))

# ---------------------------------------------------------------- 3 ring_common: each login's pushes, tried and reached
os.environ["PUSH_OUTCOMES_FILE"] = os.path.join(W, "push_outcomes.json")
RC = mod("rc1702", "ring_common.py")
ok("R01 the outcome note is there", hasattr(RC, "_note_outcome"))
if not hasattr(RC, "_note_outcome"):
    fin()
RC.OUTCOMES = os.environ["PUSH_OUTCOMES_FILE"]
subs = wj(os.path.join(W, "subs.json"), {"users": {"alisha": [{"endpoint": "https://push.example/1", "keys": {}}], "shavez": []}})
class _R: status_code = 201
RC.push_user("shivani", {"title": "t"}, env={"VAPID_PRIVATE_PEM_FILE": "x"}, pusher=lambda **k: _R(),
             subs_path=wj(os.path.join(W, "s2.json"), {"users": {"shivani": [{"endpoint": "https://push.example/2", "keys": {}}]}}))
RC._note_outcome("alisha", 0, 1); RC._note_outcome("alisha", 0, 1)
po = json.load(open(RC.OUTCOMES))
ok("R02 alisha: 2 tried, 0 reached, 2 refused", po["logins"]["alisha"]["sends"] == 2 and po["logins"]["alisha"]["reached"] == 0 and po["logins"]["alisha"]["devices_failed"] == 2, po)
ok("R03 shivani: 1 reached", po["logins"]["shivani"]["reached"] == 1 and po["logins"]["shivani"].get("last_reached"))
ok("R04 counts and times only (no message, no phone)", "endpoint" not in json.dumps(po) and "title" not in json.dumps(po))
os.environ["PUSH_OUTCOMES_FILE"] = os.path.join(W, "no", "such", "dir", "p.json"); RC.OUTCOMES = os.environ["PUSH_OUTCOMES_FILE"]
try:
    RC._note_outcome("alisha", 1, 0); ok("R05 a fault in the note never stops a push", True)
except Exception as ex:
    ok("R05 a fault in the note never stops a push", False, ex)

# ---------------------------------------------------------------- 4 doctor: 'speed' and staff-push reach
T = dt.datetime.now().replace(hour=11, minute=0, second=0, microsecond=0)
def run(at, rows):
    return dict(at=at.isoformat(sep=" "), rows=rows)
sp = os.path.join(W, "speed.json")
os.environ.update(DOCTOR_SPEED=sp, DOCTOR_PUSH_OUT=os.path.join(W, "po.json"), DOCTOR_PUSH_SUBS=subs,
                  DOCTOR_USERS=wj(os.path.join(W, "users.json"), {"users": {"alisha": {"active": True}, "shavez": {"active": True}, "reception": {"active": True}}}),
                  DOCTOR_PRESENCE=wj(os.path.join(W, "pres.json"), {"ok": True, "people": {"alisha": {"in": True}}}),
                  DOCTOR_DB=os.path.join(W, "f.db"))
DC = mod("dc1702", "doctor_core.py")
ok("D01 the speed check is on the card", "speed" in dict(DC.CHECKS) and hasattr(DC, "check_speed"))
if not hasattr(DC, "check_speed"):
    fin()
DC.SRC["users"] = os.environ["DOCTOR_USERS"]
runs = [run(T - dt.timedelta(minutes=m), [["/portal/console", s, 200], ["/finance/aaj", 0.2, 200]]) for m, s in ((5, 6.1), (10, 5.5), (15, 1.0), (70, 9.0))]
wj(sp, dict(at=(T - dt.timedelta(minutes=5)).isoformat(sep=" "), runs={T.date().isoformat(): runs}))
out, _src = DC.check_speed(T)
ok("D02 a page over 5 s twice in the hour: S2", any(f["severity"] == "S2" and "/portal/console" in f["key"] for f in out), out)
ok("D03 a fast page: nothing", not any("/finance/aaj" in f["key"] for f in out))
runs = [run(T - dt.timedelta(minutes=m), [["/finance/lab/b/you", 2.6, 200]]) for m in (5, 10, 20)]
wj(sp, dict(at=(T - dt.timedelta(minutes=5)).isoformat(sep=" "), runs={T.date().isoformat(): runs}))
out, _src = DC.check_speed(T)
ok("D04 over 2 s three times: S3, the lab's page to NK", any(f["severity"] == "S3" and f["project"] == "nk" for f in out), out)
wj(sp, dict(at=(T - dt.timedelta(minutes=50)).isoformat(sep=" "), runs={}))
out, _src = DC.check_speed(T)
ok("D05 the probe silent 50 min in its hours: S3", any(f["key"] == "probe silent" for f in out), out)
out, _src = DC.check_speed(T.replace(hour=23))
ok("D06 at night: nothing", out == [], out)
os.remove(sp)
try:
    out, _src = DC.check_speed(T.replace(hour=8, minute=10)); ok("D07 before the first run of the day: no file is no fault", out == [], out)
except DC.Blind as ex:
    ok("D07 before the first run of the day: no file is no fault", False, ex)
try:
    DC.check_speed(T); ok("D08 no file at 11:00: the check says it is blind", False)
except DC.Blind:
    ok("D08 no file at 11:00: the check says it is blind", True)
con = sqlite3.connect(":memory:"); DC.ensure(con)
out, _src = DC.check_staff_push(con, T)
ok("D09 no outcomes file yet: staff-push as before (not blind)", not any("unreached" in f["key"] for f in out), out)
wj(os.environ["DOCTOR_PUSH_OUT"], {"day": T.date().isoformat(), "logins": {"alisha": {"sends": 3, "reached": 0, "devices_failed": 3, "last": "10:30"},
                                                                          "shavez": {"sends": 2, "reached": 0, "last": "10:40"}}})
out, _src = DC.check_staff_push(con, T)
ok("D10 alisha's messages reached no phone: S2 with the step", any(f["key"] == "unreached: alisha" and f["severity"] == "S2" and "Allow" in f["need"] for f in out), out)
ok("D11 shavez (no phone at all) is the old finding's, not this one", not any(f["key"] == "unreached: shavez" for f in out))
wj(os.environ["DOCTOR_PUSH_OUT"], {"day": T.date().isoformat(), "logins": {"alisha": {"sends": 1, "reached": 0, "last": "10:55"}}})
out, _src = DC.check_staff_push(con, T)
ok("D12 a message under 15 minutes old: not yet", not any(f["key"] == "unreached: alisha" for f in out), out)
wj(os.environ["DOCTOR_PUSH_OUT"], {"day": (T.date() - dt.timedelta(days=1)).isoformat(), "logins": {"alisha": {"sends": 4, "reached": 0, "last": "10:00"}}})
out, _src = DC.check_staff_push(con, T)
ok("D13 yesterday's file: nothing today", not any(f["key"] == "unreached: alisha" for f in out), out)

# ---------------------------------------------------------------- 5 the health mail's speed line
os.environ.setdefault("HEALTH_REPORT_NO_SEND", "1")
try:
    HR = mod("hr1702", "clinic_health_report.py")
except SystemExit:
    HR = None
ok("M01 the mail has the speed line", HR is not None and hasattr(HR, "_s1702_speed_line"))
if HR is not None and hasattr(HR, "_s1702_speed_line"):
    HR.SPEED_FILE = os.path.join(W, "sp2.json")
    y = (T.date() - dt.timedelta(days=1)).isoformat()
    wj(HR.SPEED_FILE, {"days": {y: dict(n=1092, median=0.4, slow=6, vslow=0, worst=["/portal/console", 3.1], runs=156)}})
    s = HR._s1702_speed_line(T)
    ok("M02 yesterday: typical, slow, very slow, slowest", "0.4 s" in s and "6 of 1092" in s and "/portal/console 3.1 s" in s, s)
    HR.SPEED_FILE = os.path.join(W, "nothing.json")
    ok("M03 no file: a dash, never a failed mail", HR._s1702_speed_line(T).startswith(u"\u2014"))

# ---------------------------------------------------------------- 6 the probe itself
os.environ.update(SPEED_OUT=os.path.join(W, "probe.json"), SPEED_OFF=os.path.join(W, "SPEED_OFF"))
SP = mod("sp1702", "speed_probe.py")
SP.OUT = os.environ["SPEED_OUT"]
seen = []
def fake(p, c):
    seen.append(p); return 200, "", "<html></html>"
rows = SP.run(T, getter=fake, cookie="x")
d = json.load(open(SP.OUT))
ok("P01 a run opens the seven pages and keeps the seconds", len(rows) == 7 and seen == list(SP.PAGES) and d["days"][T.date().isoformat()]["n"] == 7, d)
ok("P02 GET only, as the owner, pages that do not write on open", "/portal/console/staff" not in SP.PAGES and "/finance/lab/statement" not in SP.PAGES)
SP.run(T.replace(hour=7), getter=fake, cookie="x")
ok("P03 outside 08:00-21:00 it does not run", len(json.load(open(SP.OUT))["runs"][T.date().isoformat()]) == 1)
old = (T - dt.timedelta(days=3)); d["runs"][old.date().isoformat()] = [run(old, [["/portal/", 0.1, 200]])]; wj(SP.OUT, d)
SP.run(T + dt.timedelta(minutes=5), getter=fake, cookie="x")
d = json.load(open(SP.OUT))
ok("P04 runs older than yesterday are dropped; the day's summary stays", old.date().isoformat() not in d["runs"] and len(d["runs"][T.date().isoformat()]) == 2)
def boom(p, c):
    raise OSError("refused")
rows = SP.run(T + dt.timedelta(minutes=10), getter=boom, cookie="x")
ok("P05 a page that does not answer is kept as code 0, never a crash", all(r[2] == 0 for r in rows))
fin()
