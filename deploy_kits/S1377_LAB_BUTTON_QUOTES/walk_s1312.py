#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1312.py -- S1312_LAB_DELTA_SERVER (NK Pathology, session 701, 14-Dec-2026). Walks the kit's lab_door.py
(through the real Flask mount, signed requests made with a key made here) and lab_reader.py (its own run() on a made-up
incoming folder) with MADE-UP Labmate rows. No server file, no real data.
  python3 walk_s1312.py <the kit's to/ folder> <the folder with the other live lab_*.py> <the lab agent .py>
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
TMP = tempfile.mkdtemp(prefix="w1312_")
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

spec = importlib.util.spec_from_file_location("agent_w1312", AGENT)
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

app = Flask("w1312")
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


# ---- D1 a delta through the door: kept, marked delta, logged; a full copy is not marked
def d1():
    a, b = send("labpc_%s_0701.zip" % TD, delta([("r1", "1", "MADE UP ONE", 300, ["G01S01T02"])], TODAY + " 07:01:00"),
                SEC_LAB)
    c_, e = send("labpc_%s_0702.zip" % TD, zbytes({"lab.mdb": b"not a database", "SNAPSHOT.txt": "{}"}), SEC_LAB)
    ix = idx()
    log = open(os.path.join(TMP, "incoming", "log.txt")).read()
    ok = (b[1].get("status") == "KEPT" and ix.get("labpc_%s_0701.zip" % TD, {}).get("delta") is True and
          e[1].get("status") == "KEPT" and not ix.get("labpc_%s_0702.zip" % TD, {}).get("delta") and "DELTA kept" in log)
    return ok, "%s %s %s" % (b, e, sorted(ix))


safe("D1", d1)


# ---- D2 the DTH laptop's door: its key sends dthpc_ names only; the lab PC's key labpc_ only
def d2():
    z = delta([], TODAY + " 07:03:00", source="dthpc")
    a = send("dthpc_%s_0703.zip" % TD, z, SEC_DTH)[1]
    b = send("dthpc_%s_0704.zip" % TD, z, SEC_LAB)[1]
    c_ = send("labpc_%s_0705.zip" % TD, z, SEC_DTH)[1]
    ok = a[1].get("status") == "KEPT" and b[0] == 403 and c_[0] == 403
    return ok, "%s %s %s" % (a, b, c_)


safe("D2", d2)


# ---- D3 thinning: a delta older than 6 h goes; the day's last FULL copy stays even with a later delta
def d3():
    now = time.time()
    ix = {"labpc_%s_0900.zip" % TD: {"received_ist": TODAY + "T09:00:00"},
          "labpc_%s_0915.zip" % TD: {"received_ist": TODAY + "T09:15:00"},
          "labpc_%s_0917.zip" % TD: {"received_ist": TODAY + "T09:17:00", "delta": True}}
    old = lambda n: now - 50 * 3600                                    # noqa: E731
    drop = D._thin_names(ix, now, old)
    young = lambda n: now - 3600                                       # noqa: E731
    drop2 = D._thin_names(ix, now, young)
    ok = drop == ["labpc_%s_0900.zip" % TD, "labpc_%s_0917.zip" % TD] and drop2 == []
    return ok, "%s %s" % (drop, drop2)


safe("D3", d3)


# ---- D4 the reader started at once (one waiting at a time), never when READER_OFF is there
def d4():
    mark = os.path.join(TMP, "spawned.txt")
    fake = os.path.join(TMP, "fake_reader.py")
    open(fake, "w").write("import sys, time\nopen(%r, 'a').write(' '.join(sys.argv[1:]) + '\\n')\ntime.sleep(2)\n" % mark)
    D.READER_PY, D.READER_PYTHON = fake, sys.executable
    os.environ["LAB_DELTA_SPAWN"] = "1"
    try:
        a = D._apply_now()
        b = D._apply_now()                                              # the first still waiting: flock -n refuses
        time.sleep(3)
        os.makedirs(os.path.join(TMP, "_off"), exist_ok=True)
        open(os.path.join(TMP, "_off", "READER_OFF"), "w").close()
        c_ = D._apply_now()
        os.remove(os.path.join(TMP, "_off", "READER_OFF"))
    finally:
        os.environ["LAB_DELTA_SPAWN"] = "0"
    lines = open(mark).read().split("\n") if os.path.exists(mark) else []
    ok = a and not c_ and len([x for x in lines if x]) == 1 and "run --now --wait" in lines[0]
    return ok, "%s %s %s %s" % (a, b, c_, lines)


safe("D4", d4)

# ------------------------------------------------------------------------------------------------ the reader
import lab_reader as R                                                    # noqa: E402

R.SETTLE_SECONDS = 0


def reader_db():
    return sqlite3.connect(os.environ["LAB_DB"])


def place(name, data):
    p = os.path.join(TMP, "incoming", name)
    open(p, "wb").write(data)
    ix = idx()
    ix[name] = {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), "received_ist": TODAY + "T07:00:00"}
    json.dump(ix, open(IDX, "w"))


# ---- R1 the reader applies a delta: bills, tests, the log; status delta; last_read moves (the pages refresh)
def r1():
    for n in list(idx()):
        os.remove(os.path.join(TMP, "incoming", n))
    json.dump({}, open(IDX, "w"))
    place("labpc_%s_0711.zip" % TD, delta([("r11", "1", "MADE UP A", 300, ["G01S01T02", "G00S01T09"]),
                                           ("r12", "2", "MADE UP B", 450, ["G02S01T10"])], TODAY + " 07:11:00",
                                          lm=[(101, "07:05:00", "r11"), (102, "07:09:00", "r12")]))
    R.run(now_flag=True)
    c = reader_db()
    try:
        b = c.execute("SELECT COUNT(*) FROM bills WHERE source='labpc'").fetchone()[0]
        t = c.execute("SELECT COUNT(*) FROM bill_tests WHERE source='labpc'").fetchone()[0]
        a = c.execute("SELECT COUNT(*) FROM lm_activity WHERE source='labpc'").fetchone()[0]
        st = c.execute("SELECT status, kind FROM copies WHERE name=?", ("labpc_%s_0711.zip" % TD,)).fetchone()
        lr = c.execute("SELECT v FROM settings WHERE k='last_read'").fetchone()
    finally:
        c.close()
    ok = b == 2 and t == 3 and a == 2 and st == ("delta", "delta") and lr and "0711" in lr[0]
    return ok, "%s %s %s %s %s" % (b, t, a, st, lr)


safe("R1", r1)


# ---- R2 a newer delta changes a bill; an older one never overwrites it; a partial log marks nothing gone
def r2():
    place("labpc_%s_0715.zip" % TD, delta([("r11", "1", "MADE UP A", 350, ["G01S01T02"])], TODAY + " 07:15:00",
                                          lm=[(103, "07:14:00", "r11")]))
    place("labpc_%s_0713.zip" % TD, delta([("r11", "1", "MADE UP A", 999, ["G01S01T02"])], TODAY + " 07:12:00"))
    R.run(now_flag=True)
    c = reader_db()
    try:
        net = c.execute("SELECT net FROM bills WHERE refno='r11'").fetchone()[0]
        gone = c.execute("SELECT COUNT(*) FROM lm_activity WHERE gone_at IS NOT NULL").fetchone()[0]
        a = c.execute("SELECT COUNT(*) FROM lm_activity").fetchone()[0]
    finally:
        c.close()
    return net == 350 and gone == 0 and a == 3, "net %s gone %s log %s" % (net, gone, a)


safe("R2", r2)


# ---- R3 a bad delta: delta_error, the pass goes on, never tried again; a delta naming another source refused
def r3():
    place("labpc_%s_0720.zip" % TD, delta([], TODAY + " 07:20:00", fmt=2))
    place("labpc_%s_0721.zip" % TD, delta([("r13", "3", "MADE UP C", 100, [])], TODAY + " 07:21:00", source="dthpc"))
    place("labpc_%s_0722.zip" % TD, delta([("r14", "4", "MADE UP D", 120, [])], TODAY + " 07:22:00"))
    R.run(now_flag=True)
    R.run(now_flag=True)
    c = reader_db()
    try:
        st = dict(c.execute("SELECT name, status FROM copies WHERE name IN (?,?,?)", tuple(
            "labpc_%s_%s.zip" % (TD, x) for x in ("0720", "0721", "0722"))).fetchall())
        d = c.execute("SELECT COUNT(*) FROM bills WHERE refno IN ('r13','r14')").fetchone()[0]
    finally:
        c.close()
    ok = (st.get("labpc_%s_0720.zip" % TD) == "delta_error" and st.get("labpc_%s_0721.zip" % TD) == "delta_error" and
          st.get("labpc_%s_0722.zip" % TD) == "delta" and d == 1)
    return ok, "%s %s" % (st, d)


safe("R3", r3)


# ---- R4 a delta is never the 'newest live copy' (the full copies' rule stays theirs)
def r4():
    c = reader_db()
    try:
        n = c.execute("SELECT MAX(name) FROM copies WHERE source='labpc' AND kind='live' AND status='read'").fetchone()[0]
    finally:
        c.close()
    return n is None, str(n)


safe("R4", r4)

print("WALK %d/%d" % (sum(RES), len(RES)))
shutil.rmtree(TMP, ignore_errors=True)
