#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1318.py <dir: lab_agent.py S655.8 + lab_delta.py> <S1317 to/ dir> <live dir> [mutant]
Kit S1318_DTH_AGENT_DELTA: the S1313 walk on S655.8, run for BOTH sites (WALK_SITE=lab | dth; default dth), plus
B4: a DTH update read by the S1317 reader into dth/lab.db only.
Kit S1313_LAB_AGENT_DELTA on made-up data only (no Labmate file, no patient): lab_delta.py builds a small update from a
fake access_parser; the update goes through S1312's reader; agent S655.5 builds and sends updates on its own rules.
Mutants (the control): nosettle, nogap, nominute, keepall, nolog, notests."""
import datetime as dt
import importlib.util
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import zipfile

PC, TO, LIVE = [os.path.abspath(x) for x in sys.argv[1:4]]
MUT = sys.argv[4] if len(sys.argv) > 4 else ""
TMP = tempfile.mkdtemp(prefix="w1318_")
SITE = os.environ.get("WALK_SITE", "dth")
PRE = "dthpc" if SITE == "dth" else "labpc"
RES = []


def check(name, ok, why=""):
    RES.append(bool(ok))
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:300]))


def safe(name, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    check(name, ok, why)


def sub(src, a, b):
    assert src.count(a) == 1, "mutant anchor %r" % a[:60]
    return src.replace(a, b)


# ---------------------------------------------------------------- the files under test (a mutant edits a copy)
W = os.path.join(TMP, "pc")
os.makedirs(W)
agent_src = open(os.path.join(PC, "lab_agent.py"), encoding="utf-8").read()
delta_src = open(os.path.join(PC, "lab_delta.py"), encoding="utf-8").read()
if MUT == "nosettle":
    agent_src = sub(agent_src, '''    if t - d.get("look_since", t) < cfg["delta_settle_seconds"]:
        return False
''', "")
if MUT == "nogap":
    agent_src = sub(agent_src, '''    if t - (d.get("last_ok_ts") or 0) < cfg["delta_min_gap_seconds"]:
        return False
''', "")
if MUT == "nominute":
    agent_src = sub(agent_src, '''    if delta_minute_taken(st):                          # S1313: a small update already has this minute's name
        return
''', "")
if MUT == "keepall":
    delta_src = sub(delta_src, "            if any(x and x >= d0 for x in dd):", "            if True:")
if MUT == "nolog":
    delta_src = sub(delta_src, "                if (after_log_id and aid > after_log_id) or", "                if True or")
if MUT == "notests":
    delta_src = sub(delta_src, '        if tests and "resultvalue1" in real:', '        if False:')
open(os.path.join(W, "lab_agent.py"), "w", encoding="utf-8").write(agent_src)
open(os.path.join(W, "lab_delta.py"), "w", encoding="utf-8").write(delta_src)

# ---------------------------------------------------------------- a fake access_parser with made-up tables
TODAY = dt.date.today()
D = TODAY.isoformat()
OLD = (TODAY - dt.timedelta(days=9)).isoformat()
LIBS = os.path.join(TMP, "libs")
os.makedirs(os.path.join(LIBS, "access_parser"))
FAKE = {
    "Patient": {"RefNo": ["W001", "W002", "W003"], "Date": [D + " 00:00:00", OLD + " 00:00:00", OLD + " 00:00:00"],
                "SrlNo": ["1", "2", "3"], "Name": ["MADE UP A", "MADE UP B", "MADE UP C"], "Company": ["1 NKP"] * 3,
                "RefBy": ["SELF"] * 3, "Net": [300, 200, 100], "Receipt": [300, 200, 100], "Bal": [0, 0, 0],
                "Req_No": ["No"] * 3, "Cancel_Patient": [False] * 3, "Type": ["Type1"] * 3, "Oth_RefNo": [""] * 3,
                "ReportPrintDateTime": [None, D + " 09:10:00", OLD + " 10:00:00"],
                "ReportReprintDateTime": [None, None, None], "ReportingDateTime": [None, None, None],
                "Photo": [b"\x00\x01", b"\x00\x02", b"\x00\x03"]},
    "Receipt": {"RefNo": ["W001", "W003"], "Amount": [300, 100], "Rdate": [D + " 00:00:00", OLD + " 00:00:00"]},
    "ResultValue1": {"RefNo": ["W001", "W001", "W002", "W003"], "Code": ["G01S01T02", "G00S01T09", "G02S01T10", "G09"],
                     "ID": ["a", "b", "c", "d"]},
    "Lab_Moniter": {"ID": [7, 8, 9], "M_Date": [OLD + " 00:00:00", D + " 00:00:00", D + " 00:00:00"],
                    "M_Time": ["1899-12-30 08:00:00", "1899-12-30 09:00:00", "1899-12-30 09:05:00"],
                    "Act_Flag": ["A", "A", "M"], "RefNo": ["W003", "W001", "W001"], "Use_ID": ["MADEUP"] * 3},
}
open(os.path.join(LIBS, "access_parser", "fake_tables.json"), "w").write(json.dumps(
    FAKE, default=lambda b: {"__bytes__": b.hex()}))
open(os.path.join(LIBS, "access_parser", "__init__.py"), "w").write('''import json, os
from . import access_parser
def _b(o):
    return bytes.fromhex(o["__bytes__"]) if isinstance(o, dict) and "__bytes__" in o else o
class AccessParser(object):
    def __init__(self, path):
        assert open(path, "rb").read(9) == b"MADEUP-DB", "not the copy"
        self._t = json.load(open(os.path.join(os.path.dirname(__file__), "fake_tables.json")))
        self.catalog = dict((k, 1) for k in self._t)
    def parse_table(self, name):
        return dict((k, [_b(x) for x in v]) for k, v in self._t[name].items())
''')
open(os.path.join(LIBS, "access_parser", "access_parser.py"), "w").write('''class AccessTable(object):
    def _parse_memo(self, *a, **k):
        return ""
''')
LM = os.path.join(TMP, "Labmate")
os.makedirs(LM)
MDB = os.path.join(LM, "lab.mdb")
open(MDB, "wb").write(b"MADEUP-DB" + b"0" * 4000)


def build(out, after=0, tests=True):
    cmd = [sys.executable, "-B", os.path.join(W, "lab_delta.py"), "--src", MDB, "--out", out, "--libs", LIBS,
           "--source", "labpc", "--days", "2", "--after-log-id", str(after), "--agent", "walk"]
    if not tests:
        cmd.append("--no-tests")
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    return p


def doc_of(zp):
    with zipfile.ZipFile(zp) as z:
        return json.loads(z.read("DELTA.json"))


# ---- B1 the update holds the right rows: today's bill + the old bill printed today; not the untouched old one
def b1():
    out = os.path.join(TMP, "o1", "labpc_%s_0911" % TODAY.strftime("%Y%m%d"))
    os.makedirs(os.path.dirname(out))
    p = build(out)
    j = doc_of(out + ".zip")
    t = j["tables"]
    refs = t["patient"]["refno"]
    ok = (p.returncode == 0 and j["format"] == 1 and j["source"] == "labpc" and sorted(refs) == ["W001", "W002"]
          and t["receipt"]["refno"] == ["W001"] and sorted(t["resultvalue1"]["refno"]) == ["W001", "W001", "W002"]
          and "photo" not in t["patient"] and sorted(t["lab_moniter"]["id"]) == [8, 9] and j["max_log_id"] == 9
          and os.path.isfile(out + ".json") and not os.path.exists(out + ".work"))
    return ok, "%s %s %s" % (p.returncode, p.stdout.strip(), json.dumps({k: list(v) for k, v in t.items()})[:200])


safe("B1", b1)


# ---- B2 after a log id only the newer lines; --no-tests leaves the tests out; a bad source file -> .err, exit 1
def b2():
    out = os.path.join(TMP, "o2", "labpc_x")
    os.makedirs(os.path.dirname(out))
    build(out, after=8, tests=False)
    j = doc_of(out + ".zip")
    a = j["tables"]["lab_moniter"]["id"] == [9] and "resultvalue1" not in j["tables"]
    bad = os.path.join(TMP, "o2", "labpc_bad")
    p = subprocess.run([sys.executable, "-B", os.path.join(W, "lab_delta.py"), "--src", MDB + ".none", "--out", bad,
                        "--libs", LIBS], capture_output=True, text=True, timeout=60)
    b = p.returncode == 1 and os.path.isfile(bad + ".err") and not os.path.exists(bad + ".zip")
    return a and b, "%s %s %s" % (j["tables"]["lab_moniter"]["id"], list(j["tables"]), p.returncode)


safe("B2", b2)

# ---- B3 the update goes through S1312's reader: 2 bills, 3 tests, 2 log lines, status delta
os.environ["LAB_HOME"] = os.path.join(TMP, "srv")
os.environ["LAB_DB"] = os.path.join(TMP, "srv", "lab.db")
os.makedirs(os.path.join(TMP, "srv", "incoming"))
sqlite3.connect(os.environ["LAB_DB"]).close()
sys.path.insert(0, LIVE)
sys.path.insert(0, TO)


def b3():
    import hashlib
    import lab_reader as R
    R.SETTLE_SECONDS = 0
    src = os.path.join(TMP, "o1", "labpc_%s_0911.zip" % TODAY.strftime("%Y%m%d"))
    name = os.path.basename(src)
    data = open(src, "rb").read()
    open(os.path.join(TMP, "srv", "incoming", name), "wb").write(data)
    json.dump({name: {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), "received_ist": D + "T09:12:00",
                      "delta": True}}, open(os.path.join(TMP, "srv", "incoming", "snapshots.json"), "w"))
    R.run(now_flag=True)
    c = sqlite3.connect(os.environ["LAB_DB"])
    try:
        b = c.execute("SELECT COUNT(*) FROM bills WHERE source='labpc'").fetchone()[0]
        t = c.execute("SELECT COUNT(*) FROM bill_tests WHERE source='labpc'").fetchone()[0]
        a = c.execute("SELECT COUNT(*) FROM lm_activity WHERE source='labpc'").fetchone()[0]
        st = c.execute("SELECT status, kind FROM copies WHERE name=?", (name,)).fetchone()
    finally:
        c.close()
    return (b == 2 and t == 3 and a == 2 and st == ("delta", "delta")), "%s %s %s %s" % (b, t, a, st)


safe("B3", b3)

# ---------------------------------------------------------------- agent S655.5 on a made-up folder
os.environ.pop("LAB_HOME", None)
spec = importlib.util.spec_from_file_location("agent_w1313", os.path.join(W, "lab_agent.py"))
A = importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)
os.makedirs(os.path.dirname(A.DELTA_LIBS), exist_ok=True)
open(A.DELTA_LIBS, "wb").write(b"zip")
FAKE_BUILDER = '''import json, os, sys, zipfile
a = sys.argv; out = a[a.index("--out") + 1]
open(%r, "a").write(" ".join(a[1:]) + "\\n")
if os.path.exists(%r):
    open(out + ".err", "w").write("made-up failure"); sys.exit(1)
with zipfile.ZipFile(out + ".zip", "w") as z:
    z.writestr("DELTA.json", json.dumps({"format": 1, "source": "labpc", "asof": "x", "tables": {}}))
json.dump({"zip": out + ".zip", "sha256": "ab" * 32, "bytes": 99, "bills": 4, "receipts": 1, "tests": 6,
           "log_lines": 2, "max_log_id": 40 + len(open(%r).read().splitlines()), "asof": "x", "seconds": 1.0},
          open(out + ".json", "w"))
'''
CALLS = os.path.join(TMP, "builder_calls.txt")
FAILFLAG = os.path.join(TMP, "fail_now")
open(A.DELTA_PY, "w").write(FAKE_BUILDER % (CALLS, FAILFLAG, CALLS))
json.dump({"labmate_dir": LM, "direct_upload": True, "site": SITE}, open(A.CONFIG_FILE, "w"))
CFG = A.load_config()
SENT = []
SEND_ERR = [None]


def fake_send(cfg, zpath, name, sha, size, files):
    SENT.append(name)
    return SEND_ERR[0]


A.send_snapshot = fake_send
CLOCK = [time.time()]
A.time.time = lambda: CLOCK[0]
ST = A.new_state()
ST["started_ts"] = CLOCK[0] - 3600


def look(n=1, step=5):
    for _ in range(n):
        CLOCK[0] += step
        A.delta_look(ST, CFG)
        p = ST["delta"].get("proc")
        if p is not None:
            p["popen"].wait(30)


def change():
    with open(MDB, "ab") as fh:
        fh.write(b"1")


# ---- A1 defaults: on, settle 20 s, gap 110 s, 2 days, tests on; S655.5; the heartbeat line
def a1():
    f = A.delta_facts(ST, CFG)
    ok = (A.AGENT_VERSION == "S655.8" and CFG["delta_source"] == PRE and CFG["delta_enabled"] and CFG["delta_settle_seconds"] == 20
          and CFG["delta_min_gap_seconds"] == 110 and CFG["delta_days"] == 2 and CFG["delta_tests"] and f["enabled"])
    return ok, "%s %s" % (A.AGENT_VERSION, f)


safe("A1", a1)


# ---- A2 a change: nothing while it keeps changing / before settling; once still 20 s, one update built and sent
def a2():
    look(1)                                     # first stamp seen
    change(); look(1)
    change(); look(1)
    look(2)                                     # still only 10 s: not yet
    early = list(SENT)
    look(3)                                     # still for 25 s -> build, then send on the next look
    ok = (early == [] and len(SENT) == 1 and SENT[0].startswith(PRE + "_") and ST["delta"]["max_log_id"] == 41 and
          ("--source %s" % PRE) in open(CALLS).read())
    st = json.load(open(A.DELTA_STATE))
    return ok and st["max_log_id"] == 41, "%s %s %s" % (early, SENT, ST["delta"].get("last_error"))


safe("A2", a2)


# ---- A3 no change -> nothing; a change inside 110 s of the last -> waits for the gap; then the next carries the id
def a3():
    n0 = len(SENT)
    look(4)
    same = len(SENT) == n0
    change()
    look(6)                                     # 30 s after: settled but inside the gap
    held = len(SENT) == n0
    look(18)                                    # past 110 s
    calls = open(CALLS).read().splitlines()
    ok = same and held and len(SENT) == n0 + 1 and "--after-log-id 41" in calls[-1]
    return ok, "%s %s %s %s" % (same, held, SENT, calls[-1][-60:])


safe("A3", a3)


# ---- A4 a full copy took this minute's name -> no update this minute; an update took it -> the full copy waits
def a4():
    CLOCK[0] += 200
    change(); look(1); look(5)
    n0 = len(SENT)
    nm = A.delta_name(CFG, CLOCK[0] + 5)
    ST["snapshot"]["last_name"] = nm
    look(1)
    a = len(SENT) == n0
    ST["snapshot"]["last_name"] = None
    ST["delta"]["last_name"] = A.delta_name(CFG, CLOCK[0])
    b = A.delta_minute_taken(ST, CLOCK[0])
    seen = []
    keep = A.snapshot_once
    A.snapshot_once = lambda st, cfg: seen.append(1) or ("x", None)
    s = ST["snapshot"]
    CFG["snapshot_enabled"] = True
    stamp = A.labmate_stamp(CFG)
    try:
        s.update({"pending": False, "due_at": 0, "fail_streak": 0, "last_ok_ts": None, "last_stamp": None})
        A.snapshot_pass(ST, CFG)
        s.update({"look_stamp": stamp, "look_since": CLOCK[0] - 999, "last_stamp": None, "last_ok_ts": 0})
        A.snapshot_look(ST, CFG)
        c = not seen
        ST["delta"]["last_name"] = None
        A.snapshot_pass(ST, CFG)
        d = len(seen) == 1                      # the minute free again -> the full copy goes
    finally:
        A.snapshot_once = keep
    return a and b and c and d, "%s %s %s %s" % (a, b, c, d)


safe("A4", a4)


# ---- A5 a failed build or a refused send -> retry after 5 minutes, the error shown; off -> nothing
def a5():
    open(FAILFLAG, "w").write("1")
    CLOCK[0] += 400
    change(); look(1); look(6)
    e1 = ST["delta"]["fail_streak"] == 1 and "made-up failure" in (ST["delta"]["last_error"] or "")
    os.remove(FAILFLAG)
    n0 = len(SENT)
    look(10)
    held = len(SENT) == n0
    CLOCK[0] += 300
    look(3)
    back = len(SENT) == n0 + 1 and ST["delta"]["fail_streak"] == 0
    CFG["delta_enabled"] = False
    CLOCK[0] += 400
    change(); look(10)
    off = len(SENT) == n0 + 1
    CFG["delta_enabled"] = True
    hb = "UPDATES : on" in A.human(A.build_beat(ST, CFG)[0])
    return e1 and held and back and off and hb, "%s %s %s %s %s" % (e1, held, back, off, ST["delta"].get("last_error"))


safe("A5", a5)


# ---- A6 the main loop calls delta_look (the source says so); the install job refuses anything but S655.4
def a6():
    s = agent_src
    ok = "delta_look(st, cfg)" in s and 'if not off and time.time() - last_delta >= cfg["delta_look_seconds"]' in s
    return ok, "main loop"


safe("A6", a6)



# ---- B4 a DTH update (built with --source dthpc) read by the S1317 reader's DTH pass into dth/lab.db only
def b4():
    out = os.path.join(TMP, "o4", "dthpc_%s_0950" % TODAY.strftime("%Y%m%d"))
    os.makedirs(os.path.dirname(out))
    p = subprocess.run([sys.executable, "-B", os.path.join(PC, "lab_delta.py"), "--src", MDB, "--out", out, "--libs", LIBS,
                        "--source", "dthpc", "--days", "2"], capture_output=True, text=True, timeout=60)
    home = os.path.join(TMP, "srv4")
    os.makedirs(os.path.join(home, "incoming"))
    import hashlib
    name = os.path.basename(out) + ".zip"
    data = open(out + ".zip", "rb").read()
    open(os.path.join(home, "incoming", name), "wb").write(data)
    json.dump({name: {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), "received_ist": D + "T09:50:00",
                      "delta": True}}, open(os.path.join(home, "incoming", "snapshots.json"), "w"))
    env = dict(os.environ, LAB_HOME=home, LAB_SOURCES="dthpc", PYTHONPATH=TO + os.pathsep + LIVE, TZ="Asia/Kolkata")
    for k in ("LAB_DB", "LAB_DTH_DB"):
        env.pop(k, None)
    q = subprocess.run([sys.executable, "-B", "-c", "import lab_reader as R; R.SETTLE_SECONDS = 0; R.run(now_flag=True)"],
                       env=env, capture_output=True, text=True, timeout=120)
    dth = os.path.join(home, "dth", "lab.db")
    rows = sqlite3.connect(dth).execute("SELECT source, COUNT(*) FROM bills GROUP BY source").fetchall() \
        if os.path.exists(dth) else None
    nk = os.path.exists(os.path.join(home, "lab.db")) and sqlite3.connect(os.path.join(home, "lab.db")).execute(
        "SELECT name FROM sqlite_master WHERE name='bills'").fetchone()
    st = sqlite3.connect(dth).execute("SELECT name, status, note FROM copies").fetchall() if os.path.exists(dth) else None
    return p.returncode == 0 and rows == [("dthpc", 2)] and not nk, "%s %s %s %s %s %s" % (p.returncode, rows, nk, st, q.stdout[-200:], q.stderr[-200:])


safe("B4", b4)

print("WALK %d/%d %s" % (sum(RES), len(RES), "GREEN" if all(RES) else "RED"))
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(0 if all(RES) else 1)
