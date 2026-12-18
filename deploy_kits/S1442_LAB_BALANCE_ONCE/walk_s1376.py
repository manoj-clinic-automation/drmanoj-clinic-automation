#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1376.py (S1408 edition: the new screens' words) -- S1376_LAB_STAFF_PUSH (+ S1368_LAB_STAFF_FAST v2) (NK Pathology, session 709, 15-Dec-2026) through the real Flask mount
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
TMP = tempfile.mkdtemp(prefix="w1376_")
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

app = Flask("w1376")
lab_door.init(app, lambda: f)
cl = app.test_client()
SF = sys.modules.get("lab_staff_fast")
LB = sys.modules.get("lab_bhawna")
import lab_journey as _J                                                  # noqa: E402
_c = _J.con()
_k = list(_J.KINDS)[0]
_J.save_sample(_c, "shivani", day_ago(1), _k, "41", slip="5001", urgent=True, confirm=True)   # yesterday's, urgent, still open
_J.save_sample(_c, "shivani", TODAY, _k, "42", slip="5002", urgent=True, confirm=True)        # today's, urgent
_J.save_sample(_c, "shivani", TODAY, _k, "43", slip="5003", confirm=True)                     # today's printed one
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
    return json.dumps(j, sort_keys=True, default=str)


SP = sys.modules.get("lab_staff_push")
if SP is None:
    sys.path.insert(0, TO)
    try:
        import lab_staff_push as SP                                       # noqa: E402
    except Exception:                                                     # noqa: BLE001
        SP = None
STUB = os.environ["LAB_PUSH_STUB"]


def strip2(j):
    j = dict(j)
    j.pop("asof", None)
    j.pop("to_ok_url", None)
    j["counts"] = dict(j.get("counts") or {})
    j["counts"].pop("to_ok", None)
    return json.dumps(j, sort_keys=True, default=str)


_L = sqlite3.connect(os.environ["LAB_DB"])
_L.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, net, receipt, bal, cancelled) VALUES"
           " ('labpc', 't5', ?, '45', 'TODAY OKAYED', '1 NKP', 900, 900, 0, 0)", (TODAY + " 08:45:00",))
_L.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc', 't5', 'G01S01T02')")
_L.execute("INSERT INTO lm_report (source, refno, printed, first_print) VALUES ('labpc', 't5', 'Y', ?)", (TODAY + " 09:00:00",))
_L.commit()
_L.close()
_c = _J.con()
_sid, _w = _J.save_sample(_c, "shivani", TODAY, _k, "45", slip="5005", confirm=True)
_J.lab_tap(_c, "sukhveer", "lab_ok", sid=_sid)                 # printed AND already OK'd by the lab: not 'to OK'
_c.close()


def P1():
    s1, j1 = sj("ranjit", "/finance/lab/api/staff_home")
    o1 = old_answer("ranjit")
    WHO["user"] = "ranjit"
    h = cl.get("/finance/lab/pending").get_data(as_text=True)
    chips = h.count("k:&#39;lab_ok&#39;")          # the rows (the legend has no time after it)
    return (s1 == 200 and strip2(j1) == strip2(o1) and j1["counts"].get("to_ok") == chips and chips >= 1
            and j1.get("to_ok_url") == "/finance/lab/pending"), (s1, j1.get("counts"), chips, strip2(j1) == strip2(o1))


safe("P1", P1)


def pushes():
    try:
        with open(STUB, encoding="utf-8") as fh:
            return [json.loads(x) for x in fh if x.strip()]
    except OSError:
        return []


NOON = dt.datetime.now(IST).replace(hour=12, minute=0)
import lab_collect as LC                                                  # noqa: E402
import lab_journey_web as WEB                                             # noqa: E402
_c = sqlite3.connect(os.environ["LAB_DB"])
for q in LC.SCHEMA:
    _c.execute(q)
_c.execute(WEB.BOOK_SCHEMA)
_c.execute("INSERT INTO lab_booking (day, slot, name, mobile, address, time_text, items, amount, state) VALUES"
           " (?, 'home', 'HOME PATIENT', ?, 'Civil Lines', '4 pm', '[]', 500, 'open')", (TODAY, "9" + "1" * 5 + "77777"))
_bid = _c.execute("SELECT MAX(id) FROM lab_booking").fetchone()[0]
_c.commit()
_c.close()


def P2():
    r1 = SP.tick(now=NOON)                         # first run: marks the two urgent samples already there
    n1 = len(pushes())
    c = sqlite3.connect(os.environ["LAB_DB"])
    c.execute("INSERT INTO lab_collect (kind, booking_id, staff, day, state, allot_by, allot_at, who, at) VALUES"
              " ('home', ?, 'vikky', ?, 'allotted', 'shivani', ?, 'shivani', ?)", (_bid, TODAY, TODAY + " 12:00:00",
                                                                                 TODAY + " 12:00:00"))
    c.commit()
    c.close()
    r2 = SP.tick(now=NOON)
    r3 = SP.tick(now=NOON)
    ps = pushes()[n1:]
    ok = r1.get("first") and n1 == 0 and r2.get("sent") == 1 and r3.get("sent") == 0 and len(ps) == 1 \
        and ps[0]["user"] == "vikky" and ps[0]["payload"]["url"] == "/finance/lab/c" \
        and "HOME PATIENT" in ps[0]["payload"]["body"] and "77777" not in json.dumps(ps)
    return ok, (r1, n1, r2, r3, ps)


safe("P2", P2)


def P3():
    n0 = len(pushes())
    c = sqlite3.connect(os.environ["LAB_DB"])
    c.execute("UPDATE lab_collect SET staff='surendra' WHERE kind='home'")             # given to someone else
    c.commit()
    c.close()
    SP.tick(now=NOON)
    c = sqlite3.connect(os.environ["LAB_DB"])
    c.execute("UPDATE lab_collect SET staff='ranjit', state='seen' WHERE kind='home'")  # seen: nobody told
    c.commit()
    c.close()
    SP.tick(now=NOON)
    ps = pushes()[n0:]
    return [p["user"] for p in ps] == ["surendra"], [p["user"] for p in ps]


safe("P3", P3)


def P4():
    n0 = len(pushes())
    c = _J.con()
    _J.save_sample(c, "shivani", TODAY, _k, "44", slip="5004", urgent=True, confirm=True)
    c.commit()
    c.close()
    night = SP.tick(now=dt.datetime.now(IST).replace(hour=23, minute=0))
    n_night = len(pushes()) - n0
    SP.tick(now=NOON)
    ps = pushes()[n0:]
    users = sorted(p["user"] for p in ps)
    bh = [p["payload"] for p in ps if p["user"] == "bhawna"]
    st = [p["payload"] for p in ps if p["user"] == "sukhveer"]
    return night.get("hours") is False and n_night == 0 and users == ["bhawna", "ranjit", "sukhveer"] and \
        st[0]["url"] == "/finance/lab/pending" and "अर्जेंट" in st[0]["title"] and bh[0]["title"] == "Urgent sample in" \
        and bh[0]["url"] == "/finance/lab/desk", (night, n_night, users, bh)


safe("P4", P4)


def P5():
    os.makedirs(os.path.join(TMP, "_off"), exist_ok=True)
    open(os.path.join(TMP, "_off", "STAFF_PUSH_OFF"), "w").close()
    r = SP.tick(now=NOON)
    os.remove(os.path.join(TMP, "_off", "STAFF_PUSH_OFF"))
    return r.get("off") is True, r


safe("P5", P5)


def P6():
    env = dict(os.environ, PYTHONPATH=LIVE)
    p = subprocess.run([sys.executable, "-B", os.path.join(TO, "lab_staff_push.py"), "push"], capture_output=True,
                       text=True, env=env, cwd=TMP)
    return p.returncode == 0, (p.returncode, p.stderr[-300:])


safe("P6", P6)


def P7():
    s, j = sj("sukhveer", "/finance/lab/api/staff_home")
    keys = set((j.get("counts") or {}).keys())
    return s == 200 and keys == {"samples", "reported", "pending", "urgent", "carried", "to_ok"} and \
        j["offtime"]["on"] is True, (s, keys)


safe("P7", P7)
print("WALK %d/%d" % (sum(RES), len(RES)))
