#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1399.py -- S1399_LAB_JOURNEY_FAST (NK Pathology, session 719, 16-Dec-2026), through the real Flask mount on
MADE-UP databases built from lab_reader's own schema. No server file, no real data.
  G1 every answer the same from the old file (kit's was/) and the new: each day's bills, items, bulk counts, signatures,
     the masters; Dr Bhawna's home, the staff card, reception's three pages, pending, desk, balances
  G2 a new load of the masters is seen at once (its stamp), and so is one with no stamp (the old way)
  G3 no statement of Dr Bhawna's home reads the whole bills or master table
  G4 Labmate's rows untouched; the small index made once   G5 the pages quick   G6 every mount up
  python3 -B walk_s1399.py <to/ folder> <the folder with the other live lab_*.py and lab_reader.py>  -> 'WALK n/m' last."""
import datetime as dt
import hashlib
import json
import os
import random
import re
import sqlite3
import subprocess
import sys
import tempfile
import time

TO, LIVE, ME = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), os.path.abspath(__file__)
WAS = os.environ.get("W1399_WAS") or os.path.join(os.path.dirname(ME), "was")
DUMP = os.environ.get("W1399_DUMP")
TMP = tempfile.mkdtemp(prefix="w1399_")
os.environ.update(LAB_HOME=TMP, LAB_DB=os.path.join(TMP, "lab.db"), LAB_KEYS=os.path.join(TMP, "none"),
                  FIN_DB=os.path.join(TMP, "finance.db"), LAB_MASTERS_SRC=os.path.join(TMP, "m.json"),
                  LAB_PUSH_STUB=os.path.join(TMP, "p"))
sys.path.insert(0, LIVE)
sys.path.insert(0, TO)
RES = []


def safe(name, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    RES.append(bool(ok))
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:300]))


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
NOW = dt.datetime.now(IST)
D0 = NOW.date()
iso = lambda k: (D0 - dt.timedelta(days=k)).isoformat()                    # noqa: E731
f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [
    ("darpan.owners", "manoj"), ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer"), ("lab.journey.on", "1"),
    ("lab.collect.on", "1"), ("lab.journey.since", iso(3)), ("lab.backlog.cut", iso(5))])
f.commit()
WHO = {"user": "manoj"}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]}
sys.modules["finance_app"] = fa

with open(os.path.join(LIVE, "lab_reader.py"), encoding="utf-8") as fh:
    SCHEMA = re.search(r'SCHEMA = """(.*?)"""', fh.read(), re.S).group(1)
L = sqlite3.connect(os.environ["LAB_DB"])
L.executescript(SCHEMA)
L.executescript("ALTER TABLE bills ADD COLUMN req_no TEXT; ALTER TABLE bills ADD COLUMN clinic_id TEXT;"
                "CREATE TABLE lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));"
                "CREATE TABLE lm_master_meta (k TEXT PRIMARY KEY, v TEXT);")
rnd = random.Random(19)
NAMES = ["CBC", "SERUM CREATININE", "URINE CULTURE", "BLOOD CULTURE", "HBA1C", "THYROID PROFILE", "WIDAL", "BIOPSY"]
CODES = []
for i in range(300):
    g, s, t = "G%02d" % (1 + i // 100), "S%02d" % (1 + i // 25 % 4), "T%02d" % (1 + i % 25)
    CODES.append(g + s + t)
    L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (i, json.dumps({
        "Group": g, "subgroup": s, "Tgrpcod": t, "Desc": NAMES[i % 8] if i < 40 else "TEST %d" % i, "Charge": "100",
        "Reptday": str(i % 5), "TestNotInUse": "False", "pad": "x" * 1500})))
    L.execute("INSERT INTO test_master VALUES ('labpc',?,?,?)", ("k%d" % i, json.dumps({"tcode": g + s + t, "reptday": "1",
                                                                                         "pad": "y" * 1500}), iso(0)))
L.executemany("INSERT INTO lm_master VALUES ('PanelRates',?,?)", [(k, json.dumps({"compcatid": str(k % 9), "Rate": "1",
                                                                                  "pad": "z" * 90})) for k in range(6000)])
L.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", iso(0) + " 05:00:00"), ("copy", "made_up.zip"),
                                                          ("loaded_at", iso(0) + " 05:01:00")])
ref = 0
for back in range(400, -1, -1):
    day = iso(back)
    for n in range(36):
        ref += 1
        r, net = "R%06d" % ref, rnd.choice([300, 850, 1200])
        bal = rnd.choice([0, 0, 0, 200]) if back < 60 else 0
        when = day if n == 35 else "%s %02d:%02d:00" % (day, 9 + n // 5, n)       # one bill a day with no time on it
        srl = str(8000 + n) if n % 17 == 16 else str(1 + n)
        L.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, age, sex, refby, company, p_charge, disc, net,"
                  " receipt, bal, cancelled, raw, asof, req_no) VALUES (?,?,?,?,?,'40','Male',?,?,?,0,?,?,?,?,?,?,?)", (
                      "labpc" if n % 11 else "dthpc", r, when, srl, "MADE UP %d" % ref, rnd.choice(["SELF", "DR KHANDUJA", "DR X"]),
                      rnd.choice(["NKP", "NKP", "DTH OPD", "AYUSHMAN"]), net, net, net - bal, bal, 1 if n % 23 == 22 else 0,
                      '{"pad":"%s"}' % ("r" * 900), iso(0), str(500 + ref) if n % 4 == 0 else None))
        if back < 60:
            for x in rnd.sample(CODES[:60], 3):
                L.execute("INSERT INTO bill_tests VALUES ('labpc',?,?,'',?)", (r, x, day))
                L.execute("INSERT OR IGNORE INTO lm_results (source, refno, rid, code, value) VALUES ('labpc',?,?,?,?)", (
                    r, str(rnd.randrange(10 ** 6)), x, rnd.choice(["", "12.0", "2.1", "900"])))
            if rnd.random() < (0.8 if back > 1 else 0.4):
                L.execute("INSERT INTO lm_report (source, refno, printed, first_print) VALUES ('labpc',?,'Y',?)", (r, day + " 18:00:00"))
            for a, hh in (("A", "09"), ("M", "19" if n % 6 == 0 else "10")):
                L.execute("INSERT INTO lm_activity (source, id, at, login, act, refno) VALUES ('labpc',?,?,'AAR',?,?)", (
                    ref * 3 + (a == "M"), "%s %s:30:00" % (day, hh), a, r))
L.commit()
L.close()


def rows_md5():
    c = sqlite3.connect(os.environ["LAB_DB"])
    h = hashlib.md5()
    for t in ("bills", "bill_tests", "lm_master", "lm_master_meta", "test_master", "lm_activity", "lm_report", "lm_results"):
        for r in c.execute("SELECT * FROM %s ORDER BY 1, 2" % t):
            h.update(repr(r).encode())
    c.close()
    return h.hexdigest()


from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_journey as J                                                   # noqa: E402
import lab_bhawna as LB                                                   # noqa: E402
import lab_staff_fast as SF                                               # noqa: E402

FIX = NOW.replace(hour=13, minute=0, second=0, microsecond=0) if not os.environ.get("W1399_NOW") else \
    dt.datetime.fromisoformat(os.environ["W1399_NOW"])
J.now = lambda: FIX
app = Flask("w1399")
lab_door.init(app, lambda: f)
cl = app.test_client()


def enter():
    """reception's entries, through the journey's own table: matched, urgent, not in Labmate, cancelled"""
    c = J.con()
    cs = J.cols(c, "lab_sample")
    for k in range(6, -1, -1):
        for n in range(0, 14, 2):
            v = {"day": iso(k), "at": "%s %02d:10:00" % (iso(k), 9 + n // 5), "kind": "lab", "machine": J.MACHINE, "series": "D",
                 "lab_no": str(1 + n) if n < 12 else "777", "name": "MADE UP", "urgent": 1 if n == 4 else 0, "who": "ranjit",
                 "cancelled_at": iso(k) + " 12:00:00" if n == 10 else None, "cash": 100 * n, "upi": 0}
            v = dict((a, b) for a, b in v.items() if a in cs)
            c.execute("INSERT INTO lab_sample (%s) VALUES (%s)" % (", ".join(v), ",".join("?" * len(v))), list(v.values()))
    c.commit()
    c.close()


def answers():
    got = {}
    enter()
    c = J.con()
    try:
        got["masters"] = [J.test_master(c), sorted((k, v) for k, v in J._TM["members"].items())]
        for k in list(range(0, 45)) + [60, 399, 400, 401]:
            d = iso(k)
            got["bills " + d] = J.day_bills(c, d)
            got["dth " + d] = J.day_bills(c, d, "dthpc")
            got["bulk " + d] = J.bulk_count(c, d)
            got["items " + d] = J.items(c, d)
            got["sig " + d] = J.bk_day_sig(c, d)
        got["bhawna"] = LB.home_data(c)
        got["core"] = SF.core(c)
    finally:
        c.close()
    for u, p in (("manoj", "r"), ("manoj", "r/reports"), ("manoj", "pending"), ("bhawna", "desk"), ("manoj", "balances"),
                 ("manoj", "check"), ("bhawna", "api/bhawna_home")):
        WHO["user"] = u
        r = cl.get("/finance/lab/" + p)
        got["page " + p] = [r.status_code, r.get_data(as_text=True)]
    return dict((k, json.dumps(v, ensure_ascii=False, default=str, sort_keys=True)) for k, v in got.items())


if DUMP:
    with open(DUMP, "w", encoding="utf-8") as fh:
        json.dump(answers(), fh, ensure_ascii=False)
    sys.exit(0)

M0 = rows_md5()


def G1():
    x = os.path.join(TMP, "old.json")
    r = subprocess.run([sys.executable, "-W", "ignore", "-B", ME, WAS, LIVE], capture_output=True, text=True, timeout=300,
                       env=dict(os.environ, W1399_DUMP=x, W1399_NOW=FIX.isoformat()))
    if not os.path.isfile(x):
        return False, r.stderr[-250:]
    with open(x, encoding="utf-8") as fh:
        old = json.load(fh)
    new = answers()
    stamp = lambda s: re.sub(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d(\.\d+)?", "T", s)      # noqa: E731 -- the moment a row was written
    bad = [k for k in old if stamp(old[k]) != stamp(new.get(k, ""))]
    n_it = len(json.loads(new["items " + iso(1)]))
    big = [k for k in new if k.startswith("page") and json.loads(new[k])[0] != 200]
    w = ""
    if bad:
        a, b = stamp(old[bad[0]]), stamp(new[bad[0]])
        i = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), 0)
        w = (a[max(0, i - 60):i + 60], b[max(0, i - 60):i + 60])
    return not big and len(old) == len(new) > 240 and n_it > 20, (len(bad), bad[:4], big, n_it, w)


safe("G1", G1)


def G2():
    c = J.con()
    n0 = J.test_master(c)[0][CODES[0]]
    raw = c.execute("SELECT row FROM lm_master WHERE tbl='TEST' AND i=0").fetchone()[0]

    def put(desc, stamp):
        c.execute("UPDATE lm_master SET row=json_set(row, '$.Desc', ?) WHERE tbl='TEST' AND i=0", (desc,))
        if stamp:
            c.execute("UPDATE lm_master_meta SET v=? WHERE k='loaded_at'", (stamp,))
        c.commit()
        return J.test_master(c)[0][CODES[0]]
    a = put("NEW NAME", iso(0) + " 06:00:00")
    c.execute("DELETE FROM lm_master_meta WHERE k='loaded_at'")
    c.commit()
    b0 = J.test_master(c)[0][CODES[0]]
    b = put("A LONGER NEW NAME", None)
    c.execute("INSERT INTO lm_master_meta VALUES ('loaded_at', ?)", (iso(0) + " 05:01:00",))
    z = put(n0, iso(0) + " 05:01:00")
    c.execute("UPDATE lm_master SET row=? WHERE tbl='TEST' AND i=0", (raw,))
    c.commit()
    c.close()
    return (n0, a, b0, b, z) == ("CBC", "NEW NAME", "NEW NAME", "A LONGER NEW NAME", "CBC"), (n0, a, b0, b, z)


safe("G2", G2)


def G3():
    asked, c = set(), J.con()
    c.set_trace_callback(lambda q: asked.add(q))
    LB.home_data(c)
    c.set_trace_callback(None)
    bad, n = [], 0
    for q in asked:
        if not q.lstrip().upper().startswith("SELECT"):
            continue
        for r in c.execute("EXPLAIN QUERY PLAN " + q):
            p = r[3]
            if re.search(r"\b(bills|lm_master|b)\b", p) and "lm_master_meta" not in p:
                n += 1
                if not re.search(r"bill_date>|refno=|\(tbl=|SCAN (TABLE )?lm_master USING", p) or "SCAN" in p:
                    bad.append((p, q[:120]))
    c.close()
    # asked once a call, not once a day or a bill: yesterday's cash, and Saran's account (lab_centre, kept 60 s)
    once = ("SUM(receipt)", "SELECT COUNT(*), MAX(asof) FROM bills", "company, net, receipt, bal, refby", "name, company, net, bal")
    bad = [b for b in bad if not any(x in b[1] for x in once)]
    return not bad and n > 100, (n, len(bad), bad[:2])


safe("G3", G3)


def G4():
    c = sqlite3.connect(os.environ["LAB_DB"])
    ix = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='test_master'")]
    c.close()
    return rows_md5() == M0 and "test_master_asof" in ix, ix


safe("G4", G4)


def G5():
    WHO["user"] = "manoj"
    t = []
    for p in ("api/bhawna_home", "r", "r/reports", "pending"):
        t0 = time.time()
        cl.get("/finance/lab/" + p)
        t.append(round(time.time() - t0, 2))
    print("G5 times: Dr Bhawna's home %.2f s, reception %.2f, reports %.2f, pending %.2f" % tuple(t))
    return t[0] < 2.5 and max(t[1:]) < 1.5, t


safe("G5", G5)


def G6():
    bad = [n for n in vars(lab_door) if n.startswith("S1") and n.endswith("_FAILED") and getattr(lab_door, n) is not None]
    return not bad and len(lab_door.MOUNTS) == 38, bad


safe("G6", G6)
import shutil                                                             # noqa: E402

shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
# S1556: 37 mounts
# S1558: 38 mounts (lab_repeat)
