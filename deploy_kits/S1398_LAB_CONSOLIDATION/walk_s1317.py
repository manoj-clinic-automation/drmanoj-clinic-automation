#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1317.py -- S1317_LAB_DTH_APART (NK Pathology, session 701, 14-Dec-2026). The DTH laptop kept apart, through
the real Flask mount (signed requests with keys made here) and lab_reader.py's own run() in a subprocess, on MADE-UP
rows: K1 its heartbeat in its own file . K2 no server jobs . K3 copies thinned per computer . K4 its copy starts its own
reader . K5 the NK pass never reads a DTH copy (same bill number) . K6 the DTH pass into dth/lab.db only, NK untouched .
K7 both at once -> NK only. No server file, no real data.
  python3 walk_s1317.py <the kit's to/ folder> <the folder with the other live lab_*.py> <the lab agent .py>
      -> 'WALK n/m' last."""
import datetime as dt
import hashlib
import importlib.util
import io
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import time
import zipfile

TO = os.path.abspath(sys.argv[1])
LIVE = os.path.abspath(sys.argv[2])
AGENT = os.path.abspath(sys.argv[3])
TMP = tempfile.mkdtemp(prefix="w1317_")
os.environ["LAB_HOME"] = TMP
os.environ["LAB_DB"] = os.path.join(TMP, "lab.db")
os.environ["LAB_KEYS"] = os.path.join(TMP, "lab_keys.txt")
os.environ["FIN_DB"] = os.path.join(TMP, "finance.db")
os.environ["LAB_DELTA_SPAWN"] = "0"
sys.path.insert(0, LIVE)
sys.path.insert(0, TO)
RES = []


def check(name, ok, why=""):
    RES.append(bool(ok))
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:400]))


def safe(name, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    check(name, ok, why)


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
NOW = dt.datetime.now(IST)
TODAY = NOW.date().isoformat()
TD = NOW.strftime("%Y%m%d")

spec = importlib.util.spec_from_file_location("agent_w1317", AGENT)
AG = importlib.util.module_from_spec(spec)
spec.loader.exec_module(AG)
SEC_LAB = hashlib.sha256(b"made up lab key").digest()
SEC_DTH = hashlib.sha256(b"made up dth key").digest()
with open(os.environ["LAB_KEYS"], "w") as fh:
    fh.write("%s labpc\n%s dthpc\n" % (AG.ed_public(SEC_LAB).hex(), AG.ed_public(SEC_DTH).hex()))
f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.commit()
fa = type(sys)("finance_app")
fa.current_user = lambda: {}
sys.modules["finance_app"] = fa
sqlite3.connect(os.environ["LAB_DB"]).close()

from flask import Flask                                                   # noqa: E402

import lab_door as D                                                      # noqa: E402

app = Flask("w1317")
D.init(app, lambda: f)
cl = app.test_client()


def post(path, kind, body, name, secret, mtime=""):
    ts = str(int(time.time()))
    sig = AG.ed_sign(secret, D.upload_message(kind, ts, name, mtime, body)).hex()
    r = cl.post(path, data=body, headers={"X-Rx-Time": ts, "X-Rx-Sig": sig, "X-Rx-Name": name, "X-Rx-Mtime": mtime},
                content_type="application/octet-stream")
    return r.status_code, (r.get_json(silent=True) or {})


def send(name, data, secret):
    sha = hashlib.sha256(data).hexdigest()
    a = post("/finance/api/lab/snap/part", "snap-part", data, "%s.part001of001" % name, secret)
    b = post("/finance/api/lab/snap/finish", "snap-finish", json.dumps(
        {"name": name, "parts": 1, "bytes": len(data), "sha256": sha, "files": [], "agent": "walk"}).encode(), name, secret)
    return a, b


def zbytes(members):
    bio = io.BytesIO()
    with zipfile.ZipFile(bio, "w", zipfile.ZIP_DEFLATED) as z:
        for k, v in members.items():
            z.writestr(k, v)
    return bio.getvalue()


def delta(rows, asof, lm=None, source="labpc", fmt=1):
    """A DELTA.json as the agent writes it: {table: {column: [values]}} -- made-up rows only."""
    pt = {k: [] for k in ("refno", "date", "srlno", "name", "company", "refby", "net", "receipt", "bal", "req_no",
                          "cancel_patient", "type", "oth_refno")}
    rv = {"refno": [], "code": [], "id": []}
    for ref, srl, nm, net, codes in rows:
        for k, v in (("refno", ref), ("date", TODAY + " 00:00:00"), ("srlno", srl), ("name", nm), ("company", "1 NKP"),
                     ("refby", "SELF"), ("net", net), ("receipt", net), ("bal", 0), ("req_no", "No"),
                     ("cancel_patient", False), ("type", "Type1"), ("oth_refno", "")):
            pt[k].append(v)
        for i, cd in enumerate(codes):
            rv["refno"].append(ref)
            rv["code"].append(cd)
            rv["id"].append("%s%d" % (ref, i))
    tables = {"patient": pt, "resultvalue1": rv}
    if lm:
        tables["lab_moniter"] = {"id": [x[0] for x in lm], "m_date": [TODAY + " 00:00:00"] * len(lm),
                                 "m_time": ["1899-12-30 %s" % x[1] for x in lm], "act_flag": ["A"] * len(lm),
                                 "refno": [x[2] for x in lm], "use_id": ["MADEUP"] * len(lm)}
    return zbytes({"DELTA.json": json.dumps({"format": fmt, "source": source, "asof": asof, "agent": "walk",
                                             "tables": tables})})


IDX = os.path.join(TMP, "incoming", "snapshots.json")


def idx():
    try:
        return json.load(open(IDX))
    except (OSError, ValueError):
        return {}


# ===================================================================================== S1317: the DTH laptop kept apart
import subprocess  # noqa: E402

LABH = os.path.join(TMP, "lab_heartbeat.json")
DTHH = os.path.join(TMP, "lab_heartbeat_dth.json")


# ---- K1 the DTH laptop's heartbeat goes to its own file; the lab PC's file is never overwritten by it
def k1():
    a = post("/finance/api/lab/heartbeat", "heartbeat", json.dumps({"who": "lab"}).encode(), "", SEC_LAB)
    b = post("/finance/api/lab/heartbeat", "heartbeat", json.dumps({"who": "dth"}).encode(), "", SEC_DTH)
    lab = json.load(open(LABH)) if os.path.exists(LABH) else {}
    dth = json.load(open(DTHH)) if os.path.exists(DTHH) else {}
    ok = (a[0] == 200 and b[0] == 200 and lab.get("beat", {}).get("who") == "lab" and
          dth.get("beat", {}).get("who") == "dth" and str(dth.get("from", "")).startswith("dth"))
    return ok, "%s %s lab=%s dth=%s" % (a, b, lab.get("beat"), dth.get("beat"))


safe("K1", k1)


# ---- K2 the DTH laptop takes no server jobs (403); the lab PC's key still reaches the jobs door
def k2():
    a = post("/finance/api/lab/jobs/next", "jobs-next", b"{}", "", SEC_DTH)
    b = post("/finance/api/lab/jobs/next", "jobs-next", b"{}", "", SEC_LAB)
    return a[0] == 403 and b[0] != 403, "dth %s . lab %s" % (a, b)


safe("K2", k2)


# ---- K3 a day's copies thinned per computer: each keeps its own last copy
def k3():
    now = time.time()
    ix = {n: {"received_ist": TODAY + "T%s:%s:00" % (n[-8:-6], n[-6:-4])} for n in (
        "labpc_%s_0900.zip" % TD, "labpc_%s_0915.zip" % TD, "dthpc_%s_0905.zip" % TD, "dthpc_%s_0920.zip" % TD)}
    drop = D._thin_names(ix, now, lambda n: now - 50 * 3600)
    want = sorted(["labpc_%s_0900.zip" % TD, "dthpc_%s_0905.zip" % TD])
    return drop == want, "%s" % drop


safe("K3", k3)


# ---- K4 a DTH copy kept starts ITS OWN reader (LAB_SOURCES=dthpc, own lock, own log); a lab PC update the NK reader
def k4():
    mark = os.path.join(TMP, "spawned_k4.txt")
    fake = os.path.join(TMP, "fake_reader_k4.py")
    open(fake, "w").write("import os, sys\nopen(%r, 'a').write('%%s|%%s\\n' %% (os.environ.get('LAB_SOURCES', '-'), "
                          "' '.join(sys.argv[1:])))\n" % mark)
    D.READER_PY, D.READER_PYTHON = fake, sys.executable
    os.environ["LAB_DELTA_SPAWN"] = "1"
    try:
        a = send("dthpc_%s_0931.zip" % TD, delta([("d1", "1", "MADE UP DTH", 200, ["G01S01T02"])], TODAY + " 09:31:00",
                                                 source="dthpc"), SEC_DTH)[1]
        time.sleep(1.5)
        b = send("labpc_%s_0932.zip" % TD, delta([("r9", "9", "MADE UP NK", 100, [])], TODAY + " 09:32:00"), SEC_LAB)[1]
        time.sleep(1.5)
    finally:
        os.environ["LAB_DELTA_SPAWN"] = "0"
    lines = [x for x in open(mark).read().split("\n") if x] if os.path.exists(mark) else []
    log = open(os.path.join(TMP, "incoming", "log.txt")).read()
    ok = (a[1].get("status") == "KEPT" and b[1].get("status") == "KEPT" and len(lines) == 2 and
          lines[0].startswith("dthpc|") and lines[1].startswith("-|") and "DTH update kept; its own reader started" in log
          and os.path.exists(os.path.join(TMP, "dth", "reader.log")))
    return ok, "%s %s %s" % (a, b, lines)


safe("K4", k4)

# ---------------------------------------------------------------- the reader: two databases, never mixed
SRV = os.path.join(TMP, "srv")
os.makedirs(os.path.join(SRV, "incoming"))


def place2(name, data):
    p = os.path.join(SRV, "incoming", name)
    open(p, "wb").write(data)
    ip = os.path.join(SRV, "incoming", "snapshots.json")
    ix = json.load(open(ip)) if os.path.exists(ip) else {}
    ix[name] = {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), "received_ist": TODAY + "T09:40:00",
                "delta": True}
    json.dump(ix, open(ip, "w"))


def reader_pass(sources):
    env = dict(os.environ, LAB_HOME=SRV, LAB_DB=os.path.join(SRV, "lab.db"), PYTHONPATH=TO + os.pathsep + LIVE,
               TZ="Asia/Kolkata")
    env.pop("LAB_DTH_DB", None)
    if sources is None:
        env.pop("LAB_SOURCES", None)
    else:
        env["LAB_SOURCES"] = sources
    p = subprocess.run([sys.executable, "-B", "-c", "import lab_reader as R; R.SETTLE_SECONDS = 0; R.run(now_flag=True); "
                        "print('PASS', R.SOURCES, R.DB)"], env=env, capture_output=True, text=True, timeout=120)
    return (p.stdout + p.stderr).strip().splitlines()[-1:] or ["(nothing)"]


def q(db, sql, args=()):
    if not os.path.exists(db):
        return None
    c = sqlite3.connect(db)
    try:
        return c.execute(sql, args).fetchall()
    except sqlite3.Error:
        return None
    finally:
        c.close()


NK_DB = os.path.join(SRV, "lab.db")
DTH_DB = os.path.join(SRV, "dth", "lab.db")


# ---- K5 the NK pass (no LAB_SOURCES): the lab PC's bill r50 only -- the DTH laptop's r50 (same number) never enters
def k5():
    place2("labpc_%s_0940.zip" % TD, delta([("r50", "5", "MADE UP NK FIFTY", 500, ["G01S01T02"])], TODAY + " 09:40:00"))
    place2("dthpc_%s_0941.zip" % TD, delta([("r50", "7", "MADE UP DTH FIFTY", 777, ["G09S01T01"])], TODAY + " 09:41:00",
                                           source="dthpc"))
    out = reader_pass(None)
    nk = q(NK_DB, "SELECT source, refno, net FROM bills ORDER BY source")
    cp = q(NK_DB, "SELECT name FROM copies ORDER BY name")
    ok = nk == [("labpc", "r50", 500.0)] and cp == [("labpc_%s_0940.zip" % TD,)] and not os.path.exists(DTH_DB)
    return ok, "%s %s %s" % (out, nk, cp)


safe("K5", k5)


# ---- K6 the DTH pass: its r50 into dth/lab.db only; the NK database, its health file and its lock untouched
def k6():
    hp = os.path.join(SRV, "reader_health.json")
    before = open(hp).read() if os.path.exists(hp) else None
    nk0 = q(NK_DB, "SELECT source, refno, net FROM bills ORDER BY source")
    out = reader_pass("dthpc")
    dth = q(DTH_DB, "SELECT source, refno, net FROM bills ORDER BY source")
    tests = q(DTH_DB, "SELECT source, refno, code FROM bill_tests")
    nk1 = q(NK_DB, "SELECT source, refno, net FROM bills ORDER BY source")
    after = open(hp).read() if os.path.exists(hp) else None
    ok = (dth == [("dthpc", "r50", 777.0)] and tests == [("dthpc", "r50", "G09S01T01")] and nk1 == nk0 and
          before == after and os.path.exists(os.path.join(SRV, "dth", "reader_health.json")))
    return ok, "%s dth=%s nk=%s health same %s" % (out, dth, nk1, before == after)


safe("K6", k6)


# ---- K7 both asked at once -> the NK pass only (never both into one database)
def k7():
    out = reader_pass("labpc,dthpc")
    nk = q(NK_DB, "SELECT source FROM bills")
    return ("('labpc',)" in out[0] and nk == [("labpc",)]), "%s %s" % (out, nk)


safe("K7", k7)

print("WALK %d/%d" % (sum(RES), len(RES)))
