#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1368.py (S1376 edition: strip() leaves out counts.to_ok / to_ok_url) -- S1368_LAB_STAFF_FAST (NK Pathology, session 709, 15-Dec-2026) through the real Flask mount
(lab_door.init) on a MADE-UP lab.db and finance.db (S1348's harness). No server file, no real data.
  F1 the fast answer equals S1338's, key for key (ranjit; the owner previewing sukhveer) . F2 the second call is served
  from the kept copy . F3 the cron's build: the file 600 in a 700 folder, counts only on screen . F4 a stale or
  yesterday's copy is rebuilt . F5 the OFF switch -> S1338's road, same answer . F6 the off-time box is live under a kept
  copy . F7 a fault in the fast road -> S1338's answer . F8 who may open it is unchanged . F9 the earlier pages mounted .
  F10 a new sample reaches the card within one cron build.
  python3 -B walk_s1368.py <the kit's to/ folder> <the folder with the other live lab_*.py>  -> 'WALK n/m' last."""
import datetime as dt
import json
import os
import sqlite3
import stat
import subprocess
import sys
import tempfile
import time

TO = os.path.abspath(sys.argv[1])
LIVE = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else TO
TMP = tempfile.mkdtemp(prefix="w1368_")
os.environ["LAB_HOME"] = TMP
os.environ["LAB_DB"] = os.path.join(TMP, "lab.db")
os.environ["LAB_KEYS"] = os.path.join(TMP, "none.txt")
os.environ["FIN_DB"] = os.path.join(TMP, "finance.db")
os.environ["LAB_MASTERS_SRC"] = os.path.join(TMP, "masters_sources.json")
os.environ["LAB_PUSH_STUB"] = os.path.join(TMP, "pushes.jsonl")
os.makedirs(os.path.join(TMP, "dth"), exist_ok=True)
os.environ["LAB_DTH_DB"] = os.path.join(TMP, "dth", "lab.db")
os.environ["LAB_BEAT_DTH"] = os.path.join(TMP, "lab_heartbeat_dth.json")
sys.path.insert(0, LIVE)
sys.path.insert(0, TO)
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


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
NOW = dt.datetime.now(IST)
TODAY = NOW.date().isoformat()

f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [
    ("darpan.owners", "manoj"), ("lab.masters.logins", "bhawna"), ("lab.desk.logins", "bhawna"), ("lab.journey.on", "1"),
    ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer"), ("lab.reception.logins", "shivani,shavez"),
    ("lab.journey.since", (NOW.date() - dt.timedelta(days=5)).isoformat())])
f.commit()
WHO = {"user": ""}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
sys.modules["finance_app"] = fa

L = sqlite3.connect(os.environ["LAB_DB"])
L.executescript("""
CREATE TABLE bills (source TEXT, refno TEXT, bill_date TEXT, fy TEXT, srlno TEXT, name TEXT, age TEXT, sex TEXT,
 company TEXT, refby TEXT, p_charge REAL, disc REAL, net REAL, receipt REAL, bal REAL, oth_refno TEXT, ipd_no TEXT,
 cancelled INTEGER, type TEXT, raw TEXT, asof TEXT, copy TEXT, first_copy TEXT, req_no TEXT, clinic_id TEXT,
 PRIMARY KEY (source, refno));
CREATE TABLE bill_tests (source TEXT, refno TEXT, code TEXT, reported TEXT, asof TEXT, PRIMARY KEY (source, refno, code));
CREATE TABLE lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));
CREATE TABLE lm_master_meta (k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE lm_report (source TEXT, refno TEXT, printed TEXT, first_print TEXT, last_reprint TEXT, reporting TEXT,
 promised TEXT, login TEXT, pc TEXT, asof TEXT, copy TEXT, PRIMARY KEY (source, refno));
""")
for i, (g, s, t, d) in enumerate([("G01", "S01", "T02", "HAEMOGLOBIN"), ("G03", "S01", "T11", "URINE CULTURE")]):
    L.execute("INSERT INTO lm_master VALUES ('TEST', ?, ?)", (i, json.dumps(
        {"Group": g, "subgroup": s, "Tgrpcod": t, "Desc": d, "Charge": "100", "Reptday": "3" if g == "G03" else "0",
         "TestNotInUse": "False"})))
L.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", TODAY + " 05:00:00"), ("copy", "labpc_made_up.zip")])


def day_ago(n):
    return (NOW.date() - dt.timedelta(days=n)).isoformat()


def bb(ref, day, srl, name, printed=False, code="G01S01T02"):
    L.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, net, receipt, bal, cancelled)"
              " VALUES ('labpc', ?, ?, ?, ?, '1 NKP', 900, 900, 0, 0)", (ref, day + " 08:%02d:00" % (int(srl) % 60),
                                                                           str(srl), name))
    L.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc', ?, ?)", (ref, code))
    if printed:
        L.execute("INSERT INTO lm_report (source, refno, printed, first_print) VALUES ('labpc', ?, 'Y', ?)",
                  (ref, day + " 09:00:00"))
    L.commit()


bb("y1", day_ago(1), 41, "YDAY UNPRINTED")
bb("y2", day_ago(2), 46, "CULTURE WAITING", code="G03S01T11")
bb("t1", TODAY, 42, "TODAY PENDING")
bb("t2", TODAY, 43, "TODAY PRINTED", printed=True)
L.close()

from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402

app = Flask("w1368")
lab_door.init(app, lambda: f)
cl = app.test_client()
SF = sys.modules.get("lab_staff_fast")
LB = sys.modules.get("lab_bhawna")
import lab_journey as _J                                                  # noqa: E402
_c = _J.con()
_k = list(_J.KINDS)[0]
_J.save_sample(_c, "shivani", day_ago(1), _k, "41", slip="5001", urgent=True, confirm=True)   # yesterday's, urgent, still open
_J.save_sample(_c, "shivani", TODAY, _k, "42", slip="5002", urgent=True, confirm=True)        # today's, urgent
_c.commit()
_c.close()


def sj(u, p):
    WHO["user"] = u
    r = cl.get(p)
    return r.status_code, (r.get_json(silent=True) or {})


def old_answer(login):
    import lab_journey as J
    c = J.con()
    try:
        return json.loads(json.dumps(SF._S1338["fn"](c, login), default=str))
    finally:
        c.close()


def strip(j):
    j = dict(j)
    j.pop("asof", None)
    j.pop("to_ok_url", None)                                   # S1376 edition: the new count is walked by walk_s1376
    j["counts"] = dict(j.get("counts") or {})
    j["counts"].pop("to_ok", None)
    return json.dumps(j, sort_keys=True, default=str)


def F1():
    s1, j1 = sj("ranjit", "/finance/lab/api/staff_home")
    s2, j2 = sj("manoj", "/finance/lab/api/staff_home?as=sukhveer")
    o1, o2 = old_answer("ranjit"), old_answer("sukhveer")
    same = strip(j1) == strip(o1) and strip(j2) == strip(o2)
    names = [r.get("name") for r in j1.get("carried", []) + j1.get("pending", []) + j1.get("urgent", [])]
    urg = [r.get("name") for r in j1.get("urgent", [])]
    car = [r.get("name") for r in j1.get("carried", [])]
    return (s1, s2) == (200, 200) and same and j1["counts"]["samples"] == 2 and "YDAY UNPRINTED" in car \
        and "TODAY PENDING" in urg and "YDAY UNPRINTED" not in urg and j2["offtime"]["on"] is True, \
        (s1, s2, same, j1.get("counts"), urg, car)


safe("F1", F1)


def F2():
    h0 = SF.STATS["hit"]
    s, _j = sj("ranjit", "/finance/lab/api/staff_home")
    return s == 200 and SF.STATS["hit"] == h0 + 1, dict(SF.STATS)


safe("F2", F2)


def F3():
    os.remove(SF.CACHE)
    env = dict(os.environ, PYTHONPATH=LIVE)
    p = subprocess.run([sys.executable, "-B", os.path.join(TO, "lab_staff_fast.py"), "build", "-v"], capture_output=True,
                       text=True, env=env, cwd=TMP)
    m = stat.S_IMODE(os.stat(SF.CACHE).st_mode)
    dm = stat.S_IMODE(os.stat(SF.CACHE_DIR).st_mode)
    ok = p.returncode == 0 and m == 0o600 and dm == 0o700 and "staff core built" in p.stdout and "YDAY" not in p.stdout \
        and "TODAY PENDING" not in p.stdout
    return ok, (p.returncode, oct(m), oct(dm), p.stdout[-200:], p.stderr[-300:])


safe("F3", F3)


def F4():
    d = json.load(open(SF.CACHE))
    d["built"] = time.time() - SF.FRESH - 5
    json.dump(d, open(SF.CACHE, "w"))
    m0 = SF.STATS["miss"]
    sj("ranjit", "/finance/lab/api/staff_home")
    d = json.load(open(SF.CACHE))
    d["day"] = day_ago(1)
    json.dump(d, open(SF.CACHE, "w"))
    sj("ranjit", "/finance/lab/api/staff_home")
    return SF.STATS["miss"] == m0 + 2 and json.load(open(SF.CACHE))["day"] == TODAY, dict(SF.STATS)


safe("F4", F4)


def F5():
    os.makedirs(os.path.join(TMP, "_off"), exist_ok=True)
    open(SF.OFF, "w").close()
    st = dict(SF.STATS)
    s, j = sj("ranjit", "/finance/lab/api/staff_home")
    os.remove(SF.OFF)
    return s == 200 and SF.STATS == st and strip(j) == strip(old_answer("ranjit")), (s, SF.STATS, st)


safe("F5", F5)


def F6():
    sj("ranjit", "/finance/lab/api/staff_home")                      # a fresh kept copy
    WHO["user"] = "sukhveer"
    r = cl.post("/finance/lab/api/offtime", data=json.dumps({"ipd": "4321"}), content_type="application/json")
    s, j = sj("sukhveer", "/finance/lab/api/staff_home")
    rows = (j.get("offtime") or {}).get("rows") or []
    return r.status_code == 200 and s == 200 and any(x.get("ipd") == "4321" for x in rows), (r.status_code, s, rows)


safe("F6", F6)


def F7():
    keep = SF.core
    os.remove(SF.CACHE)
    SF.core = lambda c: (_ for _ in ()).throw(RuntimeError("made-up fault"))
    fb = SF.STATS["fallback"]
    try:
        s, j = sj("ranjit", "/finance/lab/api/staff_home")
    finally:
        SF.core = keep
    return s == 200 and SF.STATS["fallback"] == fb + 1 and strip(j) == strip(old_answer("ranjit")), (s, dict(SF.STATS))


safe("F7", F7)


def F8():
    a, _ = sj("shivani", "/finance/lab/api/staff_home")
    b, _ = sj("", "/finance/lab/api/staff_home")
    c_, _ = sj("sukhveer", "/finance/lab/api/staff_home")
    return (a, b, c_) == (403, 403, 200), (a, b, c_)


safe("F8", F8)


def F9():
    rules = set(str(r) for r in app.url_map.iter_rules())
    need = ["/finance/lab/activity", "/finance/lab/alerts", "/finance/lab/api/bhawna_home", "/finance/lab/api/offtime",
            "/finance/lab/subah", "/finance/api/lab/heartbeat"]
    miss = [x for x in need if not any(r.startswith(x) for r in rules)]
    return not miss and getattr(lab_door, "S1368_FAILED", "absent") is None and getattr(LB.staff_data, "_s1368", False), miss


safe("F9", F9)


def F10():
    sj("ranjit", "/finance/lab/api/staff_home")
    L2 = sqlite3.connect(os.environ["LAB_DB"])
    L2.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, net, receipt, bal, cancelled) VALUES"
               " ('labpc', 't3', ?, '47', 'TODAY NEW ONE', '1 NKP', 900, 900, 0, 0)", (TODAY + " 10:00:00",))
    L2.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc', 't3', 'G01S01T02')")
    L2.commit()
    L2.close()
    _s, j1 = sj("ranjit", "/finance/lab/api/staff_home")               # the kept copy: not yet
    env = dict(os.environ, PYTHONPATH=LIVE)
    subprocess.run([sys.executable, "-B", os.path.join(TO, "lab_staff_fast.py"), "build"], env=env, cwd=TMP)
    _s, j2 = sj("ranjit", "/finance/lab/api/staff_home")
    return j1["counts"]["samples"] == 2 and j2["counts"]["samples"] == 3, (j1["counts"], j2["counts"])


safe("F10", F10)
print("WALK %d/%d" % (sum(RES), len(RES)))
