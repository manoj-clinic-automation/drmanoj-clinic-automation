#!/usr/bin/env python3
"""walk_s1620.py <dir with lab_msg.py, lab_journey_web.py, home_frame.py, error_watch.py> <a copy of /root/finance (the live modules)> --
S1620_LAB_BUSY_ANSWER on a MADE-UP lab.db that another connection really holds (BEGIN IMMEDIATE, as a long writer does):
  M  the mobile's msg/next: with lab.db free, it answers as before; held, it answers {} (nothing now) within its short wait, says BUSY in the
     log, never a 500; any other database error still rises (nothing else is hidden).
  J  j/api: a tap while lab.db is held is answered 503 in the staff's words, nothing saved; released, the same tap works; any other error rises.
  H  home_frame: a 5xx answered with the app's own words is written 'refused' with them; a bare 5xx stays 'failed'.
  E  error_watch: such a 5xx is DESIGNED on his page; one with a traceback stays a cause.
The control (the live files) goes red for the reasons named (M02, J01, H01, E01). Prints PASS/FAIL and 'RESULT S1620 k/N'."""
import datetime as dt, io, json, os, shutil, sqlite3, subprocess, sys, tempfile, threading, time
from contextlib import redirect_stderr
D = os.path.abspath(sys.argv[1]); LIVE = os.path.abspath(sys.argv[2]); R = []
def ck(n, c, why=""):
    R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:260]))
T = tempfile.mkdtemp(); F = os.path.join(T, "finance"); LH = os.path.join(T, "labdata")
os.makedirs(F)                                                      # the live folder's own top-level code and small files only (no data, no scans)
for f in os.listdir(LIVE):
    p = os.path.join(LIVE, f)
    if os.path.isfile(p) and not f.endswith((".db", ".log", ".gz", ".bak", ".tmp")) and ".db-" not in f and ".bak_" not in f and os.path.getsize(p) < 5000000:
        shutil.copy(p, os.path.join(F, f))
for f in ("lab_msg.py", "lab_journey_web.py", "home_frame.py", "error_watch.py"):
    shutil.copy(os.path.join(D, f), os.path.join(F, f))
os.makedirs(LH); LDB = os.path.join(LH, "lab.db"); sqlite3.connect(LDB).close()
os.environ.update(LAB_HOME=LH, LAB_DB=LDB, FIN_DB=os.path.join(F, "finance.db"), HOME_FRAME_REFUSED=os.path.join(T, "refused.log"),
                  S1618_OFF=os.path.join(T, "no_switch"))
sqlite3.connect(os.path.join(F, "finance.db")).close()
sys.path.insert(0, F); os.chdir(T)
from flask import Flask, request
app = Flask("w")
try:
    import lab_journey as J, lab_msg as M, lab_journey_web as W, lab_staff as LS
    ok_imp = True
except Exception as ex:                                              # noqa: BLE001
    ok_imp = False
    print("     the lab modules do not load here: %r" % (ex,))
ck("A00 the live lab modules load with the kit's two files over them", ok_imp)
class Hold:
    """Another writer holding lab.db: BEGIN IMMEDIATE and a write, kept open until released."""
    def __enter__(self):
        self.c = sqlite3.connect(LDB, timeout=1, isolation_level=None)
        self.c.execute("BEGIN IMMEDIATE"); self.c.execute("CREATE TABLE IF NOT EXISTS zz_hold (a)"); self.c.execute("INSERT INTO zz_hold VALUES (1)")
        return self
    def __exit__(self, *a):
        self.c.execute("ROLLBACK"); self.c.close()
def call(fn, path, method="GET", js=None):
    err = io.StringIO(); t0 = time.time()
    with app.test_request_context(path, method=method, json=js):
        with redirect_stderr(err):
            try:
                rv = fn()
                rv = app.make_response(rv)
                return rv.status_code, rv.get_json(silent=True), time.time() - t0, err.getvalue(), None
            except Exception as ex:                                  # noqa: BLE001
                return None, None, time.time() - t0, err.getvalue(), ex
if ok_imp:
    M._key_ok = lambda: True
    J.con().close()                                                  # the tables made while lab.db is free
    s, j, secs, log, ex = call(M.api_next, "/finance/api/lab/msg/next?b=77")
    ck("M01 msg/next with lab.db free: 200, as before", s == 200 and ex is None, (s, j, ex, log[-200:]))
    with Hold():
        s, j, secs, log, ex = call(M.api_next, "/finance/api/lab/msg/next")
    ck("M02 msg/next with lab.db HELD: 200 {} (nothing now) within its short wait, never a 500", s == 200 and j == {} and ex is None and secs < 9,
       ("raised %r" % ex) if ex else (s, j, round(secs, 1)))
    ck("M03 ... and the log says BUSY (S1620)", "BUSY lab.db on msg/next (S1620)" in log, log[-200:])
    keep = M.V.ensure
    M.V.ensure = lambda c: (_ for _ in ()).throw(sqlite3.OperationalError("no such table: lab_msg_kv"))
    s, j, secs, log, ex = call(M.api_next, "/finance/api/lab/msg/next")
    M.V.ensure = keep
    ck("M04 any other database error still rises (nothing else is hidden)", isinstance(ex, sqlite3.OperationalError) and "no such table" in str(ex), (s, ex))
    c = sqlite3.connect(LDB); c.execute("INSERT INTO lab_alert (akey, to_whom, text, at) VALUES ('w1', 'reception', 'made up', '2026-12-25 13:40')"); c.commit()
    aid = c.execute("SELECT id FROM lab_alert WHERE akey='w1'").fetchone()[0]; c.close()
    LS.user = lambda: "shivani"
    W.may_rec = W.may_lab = W.may_desk = lambda u: True
    LS.is_owner = lambda u=None: True
    with Hold():
        s, j, secs, log, ex = call(W._api_s1282, "/finance/lab/j/api", "POST", {"a": "seen", "id": aid})
    ck("J01 a tap while lab.db is HELD: 503 in the staff's words, not a crash", s == 503 and isinstance(j, dict) and j.get("ok") is False
       and "व्यस्त" in str(j.get("error")) and ex is None, ("raised %r" % ex) if ex else (s, j))
    ck("J02 ... the log says BUSY, nothing was saved (seen_at still empty)", "BUSY lab.db on j/api seen (S1620)" in log
       and sqlite3.connect(LDB).execute("SELECT seen_at FROM lab_alert WHERE id=?", (aid,)).fetchone()[0] is None, log[-200:])
    s, j, secs, log, ex = call(W._api_s1282, "/finance/lab/j/api", "POST", {"a": "seen", "id": aid})
    ck("J03 the same tap with lab.db free: ok, marked seen", s == 200 and (j or {}).get("ok") is True
       and sqlite3.connect(LDB).execute("SELECT seen_by FROM lab_alert WHERE id=?", (aid,)).fetchone()[0] == "shivani", (s, j, ex))
    keep = J.alert_seen
    J.alert_seen = lambda *a: (_ for _ in ()).throw(RuntimeError("made-up fault"))
    s, j, secs, log, ex = call(W._api_s1282, "/finance/lab/j/api", "POST", {"a": "seen", "id": aid})
    J.alert_seen = keep
    ck("J04 any other error still rises (the crash stays visible to the doctor)", isinstance(ex, RuntimeError), (s, j, ex))
# ---------------------------------------------------------------- H and E
sys.modules.pop("home_frame", None)
import home_frame as H
from flask import jsonify
fa = Flask("hf"); fa.config["PROPAGATE_EXCEPTIONS"] = False
@fa.route("/finance/lab/j/api", methods=["POST"])
def _busy():
    return jsonify({"ok": False, "error": "अभी सर्वर व्यस्त है — कुछ सेकंड रुककर फिर दबाएँ"}), 503
@fa.route("/finance/x/bare5", methods=["POST"])
def _b5():
    return jsonify({"ok": False}), 500
fa.after_request(lambda resp: H.after(resp, request, lambda: "", "finance"))
cl = fa.test_client(); cl.post("/finance/lab/j/api"); cl.post("/finance/x/bare5")
ln = open(os.environ["HOME_FRAME_REFUSED"], encoding="utf-8").read().splitlines() if os.path.isfile(os.environ["HOME_FRAME_REFUSED"]) else []
ck("H01 a 503 answered in the app's words: 'refused ... 503 <its words>'", any(x.startswith("refused ") and " /finance/lab/j/api 503 अभी सर्वर व्यस्त" in x for x in ln), ln)
ck("H02 a bare 500 (no words): still 'failed'", any(x.startswith("failed ") and "/finance/x/bare5 500 -" in x for x in ln), ln)
os.makedirs(os.path.join(T, "site", "logs"))
with open(os.path.join(T, "site", "logs", "a-access.log"), "w") as fh:
    for m in (0, 1):
        fh.write('49.36.1.2 - - [25/Dec/2026:13:42:%02d +0530] "POST /finance/lab/j/api HTTP/1.1" 503 90 "-" "x"\n' % (10 + m))
    fh.write('49.36.1.2 - - [25/Dec/2026:13:43:00 +0530] "POST /finance/lab/j/api HTTP/1.1" 500 90 "-" "x"\n')
RF = os.path.join(T, "ref2.log")
with open(RF, "w", encoding="utf-8") as fh:
    fh.write("started 2026-12-25 09:00:00 finance 1\n")
    for m in (0, 1):
        fh.write("refused 2026-12-25 13:42:%02d finance POST /finance/lab/j/api 503 अभी सर्वर व्यस्त है\n" % (10 + m))
os.environ.update(ERROR_WATCH_GLOBS=os.path.join(T, "site", "logs", "*access*"), ERROR_WATCH_STATE=os.path.join(T, "st.json"), ERROR_WATCH_NOW="2026-12-25T18:00:00",
                  ERROR_WATCH_REFUSED=RF, ERROR_WATCH_JOURNAL_CMD="true")
sys.modules.pop("error_watch", None)
import error_watch as E
r = E.scan(30); by = {(x["method"], x["page"], x["status"]): x for x in r["rows"]}
x5 = by.get(("POST", "/finance/lab/j/api", "503"), {}); x0 = by.get(("POST", "/finance/lab/j/api", "500"), {})
ck("E01 the busy 503 x2 on his page: DESIGNED, with its words", x5.get("verdict") == "designed" and "designed x2" in x5.get("why", "") and "व्यस्त" in x5.get("why", ""), x5)
ck("E02 a 500 on the same page with no words: not designed (no trace here)", x0.get("verdict") == "no trace", x0)
for py in sorted(set([sys.executable, "/usr/bin/python3", "/root/wa/venv/bin/python3"])):
    if os.path.exists(py):
        okc = all(subprocess.run([py, "-c", "import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)", os.path.join(D, f), os.path.join(T, "c.pyc")],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0 for f in ("lab_msg.py", "lab_journey_web.py", "home_frame.py", "error_watch.py"))
        ck("C01 the four files compile under %s" % py, okc)
os.chdir("/"); shutil.rmtree(T, ignore_errors=True)
print("RESULT S1620 %d/%d" % (sum(R), len(R)))
