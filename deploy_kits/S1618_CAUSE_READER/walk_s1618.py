#!/usr/bin/env python3
"""walk_s1618.py <dir with error_watch.py and home_frame.py> -- S1618_CAUSE_READER on MADE-UP logs and a made-up journal built from REAL Python
tracebacks (raised by a made-up clinic file and printed by Python itself, F-2430):
  B  the cause reader: a 5xx line shows its error's kind and the last frame in the clinic's own code (a library frame named apart); a chained
     traceback gives the last error; another worker's line in the middle does not break it; a journal written in UTC is read in IST; a traceback
     with no page is listed apart; a patient's name or number in an error's words, a request body and a key after '?' appear nowhere.
  C  designed or crash: a 400 whose answer carried the app's words is designed (its words shown, the number cut to the last 4); the framework's
     bare page, or no line after the app's log began, is a crash; before it began, or on an app with no refusal log, not known; the
     notification says which; his page shows the Why column and the services' errors.
  H  home_frame.refusal(): the right line for each answer, nothing for an ordinary one, the answer never changed, the bar still drawn, the switch,
     a log that cannot be written.
The control (S1616's error_watch.py, S1546's home_frame.py) goes red for the reasons named. Prints PASS/FAIL and 'RESULT S1618 k/N'."""
import datetime as dt, importlib, json, os, shutil, subprocess, sys, tempfile
D = os.path.abspath(sys.argv[1]); R = []
def ck(n, c, why=""):
    R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:260]))
T = tempfile.mkdtemp(); KEY = "zzMADEUPKEYzz"; NAME = "Ramesh Kumar"; BODY = "BODYSECRETzz"
MOB = "98765" + "43210"                                             # built, so no 10-digit number sits in the kit (F-185)
os.makedirs(os.path.join(T, "home", "site", "logs")); os.makedirs(os.path.join(T, "root", "finance", "logs"))
CODE = os.path.join(T, "root", "finance", "lab_fake.py")
with open(CODE, "w") as fh:
    fh.write("import json\n\n\ndef subah_api(raw):\n    return json.loads(raw)\n\n\n"
             "def msg_next(rows):\n    try:\n        return rows[0]\n    except IndexError:\n        raise LookupError('no message waiting')\n\n\n"
             "def book(v):\n    return int(v)\n")
RUN = os.path.join(T, "raise.py")
with open(RUN, "w") as fh:
    fh.write("import sys, traceback\nsys.path.insert(0, %r)\nimport lab_fake\n"
             "for f, a in ((lab_fake.subah_api, 'x{'), (lab_fake.msg_next, []), (lab_fake.book, %r)):\n"
             "    try:\n        f(a)\n    except Exception:\n        traceback.print_exc(file=sys.stdout)\n    print('=====')\n" % (os.path.dirname(CODE), NAME + " " + MOB))
tb = subprocess.run([sys.executable, RUN], stdout=subprocess.PIPE, universal_newlines=True).stdout.split("=====\n")
ck("B00 three real tracebacks printed by Python", len(tb) >= 3 and all("Traceback (most recent call last)" in x for x in tb[:3]), tb[:1])

def J(t, pid, line, off="+0530", ident="gunicorn"):
    return "%s%s srv1746119 %s[%s]: %s\n" % (t.strftime("%Y-%m-%dT%H:%M:%S"), off, ident, pid, line)
jf = {u: [] for u in ("clinic-finance", "clinic-portal", "assetapp", "staff-register")}
for i in range(5):                                                  # POST /finance/lab/subah/api x5, a worker's noise in the middle
    t = dt.datetime(2026, 12, 15 + i, 19, 6, 1)
    jf["clinic-finance"].append(J(t, 4101, "[%s,123] ERROR in app: Exception on /finance/lab/subah/api [POST]" % t.strftime("%Y-%m-%d %H:%M:%S")))
    for k, ln in enumerate(tb[0].splitlines()):
        jf["clinic-finance"].append(J(t, 4101, ln))
        if k == 2:
            jf["clinic-finance"].append(J(t, 4102, "body={'tests': '%s'}" % BODY))
for d in (23, 24):                                                  # GET /finance/api/lab/msg/next x2, the journal in UTC, a chained traceback
    t = dt.datetime(2026, 12, d, 6, 43, 0)
    jf["clinic-finance"].append(J(t, 4103, "[x] ERROR in app: Exception on /finance/api/lab/msg/next [GET]", "+0000"))
    jf["clinic-finance"] += [J(t, 4103, ln, "+0000") for ln in tb[1].splitlines()]
    jf["clinic-finance"].append(J(t, 4103, "[x] INFO a later ordinary line", "+0000"))
t = dt.datetime(2026, 12, 22, 2, 0, 0)                              # a traceback with no page, a patient's name and number in its words
jf["staff-register"] += [J(t, 777, ln, ident="python3") for ln in tb[2].splitlines()]
jf["staff-register"].append(J(t, 777, '127.0.0.1 - - [22/Dec/2026 02:00:01] "GET /register/me?key=%s HTTP/1.1" 200 -' % KEY, ident="python3"))
for u, ls in jf.items():
    with open(os.path.join(T, "j_" + u), "w") as fh:
        fh.write("".join(ls))
JS = os.path.join(T, "j.py")
with open(JS, "w") as fh:
    fh.write("import sys\nsys.stdout.write(open(%r + sys.argv[1]).read())\n" % os.path.join(T, "j_"))

def L(ip, t, m, p, s, off="+0530"):
    return '%s - - [%s %s] "%s %s HTTP/1.1" %d 512 "-" "Mozilla/5.0"\n' % (ip, t.strftime("%d/%b/%Y:%H:%M:%S"), off, m, p, s)
ng = os.path.join(T, "home", "site", "logs", "site-access.log")
SAVE = "/finance/slips/desk/api/save"
with open(ng, "w") as fh:
    for i in range(5):
        fh.write(L("49.36.1.2", dt.datetime(2026, 12, 15 + i, 19, 6, 2), "POST", "/finance/lab/subah/api", 500))
    for d in (23, 24):
        fh.write(L("49.36.1.2", dt.datetime(2026, 12, d, 12, 13, 1), "GET", "/finance/api/lab/msg/next", 500))
    fh.write(L("49.36.1.2", dt.datetime(2026, 12, 23, 4, 30, 5), "POST", SAVE + "?key=" + KEY, 400, "+0000"))   # = 10:00:05 IST: designed
    fh.write(L("49.36.1.2", dt.datetime(2026, 12, 23, 11, 0, 2), "POST", SAVE, 400))       # a bare page: crash
    fh.write(L("49.36.1.2", dt.datetime(2026, 12, 23, 12, 0, 0), "POST", SAVE, 400))       # no line after the log began: crash
    fh.write(L("49.36.1.2", dt.datetime(2026, 12, 21, 12, 0, 0), "POST", SAVE, 400))       # before the log began: not known
    fh.write(L("49.36.1.2", dt.datetime(2026, 12, 23, 9, 30, 0), "POST", "/scanapp/rm/vehicles/log", 400))   # no refusal log there
    fh.write(L("49.36.1.2", dt.datetime(2026, 12, 23, 9, 40, 0), "POST", "/portal/phone/api/save", 404))     # designed only
    fh.write(L("49.36.1.2", dt.datetime(2026, 12, 23, 9, 50, 0), "GET", "/finance/packs/tax", 502))          # a restart: no trace
RF = os.path.join(T, "root", "finance", "logs", "refused.log")
with open(RF, "w") as fh:
    fh.write("started 2026-12-22 09:00:00 finance 4101\nstarted 2026-12-22 09:00:01 portal 5101\nstarted 2026-12-22 09:00:02 finance 4102\n")
    fh.write("refused 2026-12-23 10:00:04 finance POST %s 400 Mobile number **3210 pehle se hai\n" % SAVE)
    fh.write("plain 2026-12-23 11:00:02 finance POST %s 400 -\n" % SAVE)
    fh.write("refused 2026-12-23 09:40:01 portal POST /portal/phone/api/save 404 not asked for\n")
    fh.write("garbage\n")
now = dt.datetime(2026, 12, 25, 6, 40)
os.environ.update(ERROR_WATCH_GLOBS=os.path.join(T, "home", "*", "logs", "*access*"), ERROR_WATCH_STATE=os.path.join(T, "state.json"),
                  ERROR_WATCH_NOW=now.isoformat(), ERROR_WATCH_REFUSED=RF, ERROR_WATCH_JOURNAL_CMD="%s %s" % (sys.executable, JS),
                  ERROR_WATCH_CODE_ROOT=os.path.join(T, "root") + os.sep)
sys.path.insert(0, D)
try:
    import error_watch as E
    has = hasattr(E, "causes") and hasattr(E, "refusals")
except Exception as ex:                                              # noqa: BLE001
    E, has = None, False
    print("     error_watch.py does not load: %s" % type(ex).__name__)
ck("B01 error_watch.py reads causes and the refusal log (causes(), refusals())", has, "no causes() / refusals() -- the S1616 file")
r, by = {}, {}
if has:
    try:
        r = E.scan(30)
        by = {(x["method"], x["page"], x["status"]): x for x in r["rows"]}
    except Exception as ex:                                          # noqa: BLE001
        ck("B02 scan runs", False, repr(ex))
s = by.get(("POST", "/finance/lab/subah/api", "500"), {})
ck("B03 subah/api x5: its cause -- the error's kind, the last frame in the clinic's code, the library frame named apart, 5 in the log",
   s.get("verdict") == "cause" and "JSONDecodeError" in s.get("why", "") and "finance/lab_fake.py:5 in subah_api" in s.get("why", "")
   and "(raised in decoder.py" in s.get("why", "") and "(5 in the service's log" in s.get("why", ""), s.get("why"))
m = by.get(("GET", "/finance/api/lab/msg/next", "500"), {})
mc = [c for c in (E.causes(30)["list"] if has else []) if c["page"] == "/finance/api/lab/msg/next"]
ck("B04 msg/next x2: the chained traceback's LAST error (LookupError in msg_next), the UTC journal read as IST (last 24-Dec 12:13)",
   m.get("verdict") == "cause" and "LookupError" in m.get("why", "") and "in msg_next" in m.get("why", "") and mc and mc[0]["last"] == "2026-12-24 12:13:00"
   and mc[0]["count"] == 2, (m.get("why"), mc[:1]))
oth = r.get("causes_other") or []
ck("B05 the traceback with no page: listed apart (staff-register, ValueError at lab_fake.py in book)",
   len(oth) == 1 and oth[0]["unit"] == "staff-register" and oth[0]["page"] == "-" and oth[0]["error"].startswith("ValueError") and "in book" in oth[0]["at"], oth)
p5 = by.get(("GET", "/finance/packs/tax", "502"), {})
ck("B06 a 502 with no traceback: 'no trace' (a restart)", p5.get("verdict") == "no trace", p5)
ck("B07 every journal read and counted", has and all("ok" in v for v in (r.get("journals") or {}).values()) and len(r.get("journals") or {}) == 4, r.get("journals"))
d = by.get(("POST", SAVE, "400"), {})
ck("C01 the save's 400 x4: 1 designed (its words, the number cut), 2 crash (a bare page, no line), 1 not known (before the log) -- verdict crash",
   d.get("designed") == 1 and d.get("crash") == 2 and d.get("unknown") == 1 and d.get("verdict") == "crash" and "CRASH x2" in d.get("why", "")
   and "Mobile number **3210 pehle se hai" in d.get("why", "") and "before the refusal log began" in d.get("why", ""), d)
ck("C02 the +0000 access line matched its refusal line (10:00:05 IST against 10:00:04)", d.get("designed") == 1, d.get("why"))
sc = by.get(("POST", "/scanapp/rm/vehicles/log", "400"), {})
ck("C03 the asset register's 400: not known -- that app keeps no refusal log", sc.get("verdict") == "not known" and "keeps no refusal log" in sc.get("why", ""), sc)
pp = by.get(("POST", "/portal/phone/api/save", "404"), {})
ck("C04 the portal's 404 save with its words: designed", pp.get("verdict") == "designed" and "not asked for" in pp.get("why", ""), pp)
ck("C05 the log began: finance 22-Dec 09:00:00 (the earlier of two workers), portal 09:00:01; 3 lines read, the garbage left",
   (r.get("refusal_since") or {}).get("finance") == "2026-12-22 09:00:00" and (r.get("refusal_since") or {}).get("portal") == "2026-12-22 09:00:01"
   and r.get("refusal_lines") == 3, (r.get("refusal_since"), r.get("refusal_lines")))
calls = []
st = E.nightly(ntfy=lambda t_, b: calls.append((t_, b)) or "ntfy sent (walk)", first=True) if has else {}
ck("C06 the first night: everything remembered, nothing told", has and not calls and st.get("told") == "none new" and len(st.get("causes_seen") or []) == 1, calls)
with open(ng, "a") as fh:
    fh.write(L("49.36.1.2", dt.datetime(2026, 12, 25, 5, 0, 0), "POST", "/finance/lab/new/api", 400))
with open(os.path.join(T, "j_assetapp"), "a") as fh:
    t = dt.datetime(2026, 12, 25, 5, 10)
    fh.write("".join(J(t, 901, ln) for ln in tb[1].splitlines()))
st = E.nightly(ntfy=lambda t_, b: calls.append((t_, b)) or "ntfy sent (walk)") if has else {}
ck("C07 the next night: told once -- the new page as CRASH, the new service error with its cause",
   len(calls) == 1 and "/finance/lab/new/api" in calls[0][1] and "CRASH" in calls[0][1] and "Service error (assetapp)" in calls[0][1]
   and "LookupError" in calls[0][1] and "2 new" in calls[0][0], calls)
st = E.nightly(ntfy=lambda t_, b: calls.append((t_, b)) or "ntfy sent (walk)") if has else {}
ck("C08 the night after: quiet", len(calls) == 1)
h = ""
if has:
    from flask import Flask
    app = Flask("w")
    E.init(app, None, lambda *a, **k: (dict(user="manoj"), None), None)
    h = app.test_client().get("/finance/packs/errors").get_data(as_text=True)
ck("C09 his page: the Why column, the crash underlined, the cause, the services' errors folded, when the log began",
   "<th>Why</th>" in h and "ycrash" in h and "Cause: json.decoder.JSONDecodeError" in h and "<details" in h and "Errors in the services" in h
   and "told by the apps since finance 2026-12-22 09:00" in h and "confirm(" not in h, h[-600:])
blob = (open(os.environ["ERROR_WATCH_STATE"]).read() if os.path.isfile(os.environ["ERROR_WATCH_STATE"]) else "") + json.dumps(r, default=str) + h + "".join(b for _t, b in calls)
ck("B08 never kept: the key after '?', the request body, the patient's name, the full number", has and KEY not in blob and BODY not in blob and "Ramesh" not in blob
   and MOB not in blob and MOB[:7] not in blob, [x for x in (KEY, BODY, "Ramesh", MOB) if x in blob])

# ---------------------------------------------------------------- H: home_frame.refusal()
HR = os.path.join(T, "hf", "refused.log")
os.environ["HOME_FRAME_REFUSED"] = HR
os.environ["S1618_OFF"] = os.path.join(T, "no_such_switch")
sys.modules.pop("home_frame", None)
try:
    import home_frame as H
    hh = hasattr(H, "refusal")
except Exception as ex:                                              # noqa: BLE001
    H, hh = None, False
    print("     home_frame.py does not load: %s" % type(ex).__name__)
ck("H01 home_frame.py has refusal() and after() calls it", hh and "resp = refusal(resp, req, app)" in open(os.path.join(D, "home_frame.py"), encoding="utf-8").read(),
   "no refusal() -- the S1546 file")
from flask import Flask, jsonify, abort, request
fa = Flask("hf"); fa.config["PROPAGATE_EXCEPTIONS"] = False
who = {"u": ""}
@fa.route("/finance/x/save", methods=["POST"])
def _s():
    return jsonify(ok=False, error="Mobile %s galat" % MOB), 400
@fa.route("/finance/x/bare", methods=["POST"])
def _b():
    abort(400)
@fa.route("/finance/x/page", methods=["POST"])
def _p():
    return "<html><body>" + "Aapka parcha nahin mila. " * 80 + "</body></html>", 400
@fa.route("/finance/x/get")
def _g():
    return "<html><body><p>ok</p></body></html>"
@fa.route("/finance/x/boom", methods=["POST"])
def _x():
    raise RuntimeError("boom")
if hh:
    fa.after_request(lambda resp: H.after(resp, request, lambda: who["u"], "finance"))
c = fa.test_client()
def lines():
    return open(HR, encoding="utf-8").read().splitlines() if os.path.isfile(HR) else []
r1 = c.post("/finance/x/save?key=" + KEY, data="tests=" + BODY)
l1 = lines()
ck("H02 a JSON 400 with the app's words: 'refused ... finance POST /finance/x/save 400 Mobile **3210 galat'; the answer unchanged",
   len(l1) == 2 and l1[0].startswith("started ") and " finance " in l1[0] and l1[1].startswith("refused ") and l1[1].endswith(" finance POST /finance/x/save 400 Mobile **3210 galat")
   and r1.status_code == 400 and r1.get_json().get("error") == "Mobile %s galat" % MOB, l1)
c.post("/finance/x/bare"); c.post("/finance/x/get"); c.post("/finance/x/page"); c.post("/finance/x/boom")
l2 = lines()[2:]
ck("H03 the bare 400 page and a 405: 'plain'; the app's own 400 page: 'refused (a page of its own)'; a raised error: 'failed 500'",
   len(l2) == 4 and l2[0].startswith("plain ") and l2[0].endswith("/finance/x/bare 400 -") and l2[1].startswith("plain ") and " 405 " in l2[1]
   and l2[2].startswith("refused ") and l2[2].endswith("(a page of its own)") and l2[3].startswith("failed ") and " 500 " in l2[3], l2)
n0 = len(lines())
g = c.get("/finance/x/get"); c.get("/finance/nothing")
ck("H04 an ordinary page and a GET 404: no line; 'started' written once", len(lines()) == n0 and g.status_code == 200 and sum(1 for x in lines() if x.startswith("started")) == (1 if hh else 0), lines()[n0:])
who["u"] = "shavez"
gb = c.get("/finance/x/get").get_data(as_text=True)
ck("H05 the way-back bar still drawn on Shavez's page (after() whole)", 's1353bar' in gb, gb[:200])
whole = open(HR, encoding="utf-8").read() if os.path.isfile(HR) else ""
ck("H06 never in the log: the key after '?', the request body, the full number", hh and KEY not in whole and BODY not in whole and MOB not in whole, whole[-300:])
open(os.path.join(T, "sw"), "w").close(); os.environ["S1618_OFF"] = os.path.join(T, "sw")
n1 = len(lines()); c.post("/finance/x/bare")
ck("H07 the switch S1618 off: nothing written", hh and len(lines()) == n1)
os.environ["S1618_OFF"] = os.path.join(T, "no_such_switch")
if hh:
    H.REFUSED = os.path.join(T, "hf")                                # a folder: cannot be written
r9 = c.post("/finance/x/save")
ck("H08 a log that cannot be written: the answer exactly as the app gave it", hh and r9.status_code == 400 and r9.get_json().get("ok") is False)
for py in sorted(set([sys.executable, "/usr/bin/python3", "/root/wa/venv/bin/python3"])):
    if os.path.exists(py):
        ok = all(subprocess.run([py, "-c", "import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)", os.path.join(D, f), os.path.join(T, "c.pyc")],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0 for f in ("error_watch.py", "home_frame.py"))
        ck("H09 both files compile under %s" % py, ok)
shutil.rmtree(T, ignore_errors=True)
print("RESULT S1618 %d/%d" % (sum(R), len(R)))
