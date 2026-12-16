#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1421.py -- S1421_LAB_OLD_REPORTS (NK Pathology, session 725, 16-Dec-2026), through the real Flask mount on MADE-UP
databases (the scaffold of walk_s1418). python3 -B walk_s1421.py <to/ folder> <the folder with the other live lab_*.py and
lab_reader.py>  -> 'WALK n/m' last. No server file, no real data.
  K1 a report of 43 days ago, counted as given: found by day + number, put on the list . K2 one Labmate never printed (FNAC)
  K3 two bills of one name, one wrongly 'given': back on both pages, the other stays given . K4 given again: off the list
  K5 a staff member's balance goes off him and onto the next . K6 a counter balance is never asked or counted twice
  K7 wrong input said, not served; reception only . K8 the owner's list: put in once, a second run changes nothing
  K9 the balance pages say the same . K10 the backlog page's own taps as before, and its count . K11 today's . L1 Labmate untouched"""
import datetime as dt
import hashlib
import html as H
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
OUT = os.environ.get("W1421_OUT")
TMP = tempfile.mkdtemp(prefix="w1421_")
BEAT = os.path.join(TMP, "beat.json")
os.makedirs(os.path.join(TMP, "dth"))
os.environ.update(LAB_HOME=TMP, LAB_DB=os.path.join(TMP, "lab.db"), LAB_KEYS=os.path.join(TMP, "none"),
                  FIN_DB=os.path.join(TMP, "finance.db"), LAB_MASTERS_SRC=os.path.join(TMP, "m.json"),
                  LAB_PUSH_STUB=os.path.join(TMP, "p.jsonl"), LAB_BEAT=BEAT, LAB_STAFF_FRESH="0", LAB_CRIT_EVERY="0")
sys.path.insert(0, LIVE)
sys.path.insert(0, TO)
RES = []


def safe(name, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    RES.append(bool(ok))
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:500]))


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
D0 = dt.datetime.now(IST).date()
FIX = dt.datetime(D0.year, D0.month, D0.day, 16, 5, tzinfo=IST)
iso = lambda k: (D0 - dt.timedelta(days=k)).isoformat()                    # noqa: E731
f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [
    ("darpan.owners", "manoj"), ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer"), ("lab.journey.on", "1"),
    ("lab.collect.on", "1"), ("lab.journey.since", iso(3)), ("lab.backlog.cut", iso(3)), ("lab.backlog.until", iso(-5)),
    ("lab.staff.since", iso(25)), ("lab.desk.logins", "bhawna"), ("lab.reception.logins", "shivani,alisha,shavez")])
f.commit()
WHO = {"user": "manoj"}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
sys.modules["finance_app"] = fa
with open(os.path.join(LIVE, "lab_reader.py"), encoding="utf-8") as fh:
    SCHEMA = re.search(r'SCHEMA = """(.*?)"""', fh.read(), re.S).group(1)
L = sqlite3.connect(os.environ["LAB_DB"])
DL = sqlite3.connect(os.path.join(TMP, "dth", "lab.db"))
for x in (L, DL):
    x.executescript(SCHEMA)
    have = [r[1] for r in x.execute("PRAGMA table_info(bills)")]
    for col in ("req_no", "clinic_id"):
        if col not in have:
            x.execute("ALTER TABLE bills ADD COLUMN %s TEXT" % col)
    x.executescript("CREATE TABLE IF NOT EXISTS lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));"
                    "CREATE TABLE IF NOT EXISTS lm_master_meta (k TEXT PRIMARY KEY, v TEXT);")
CODE = {}
for i, t in enumerate(("CBC", "URIC ACID", "CREATININE", "URINE R/M")):
    CODE[t] = "G01S01T%02d" % (i + 1)
    L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (i, json.dumps({"Group": "G01", "subgroup": "S01", "Tgrpcod": "T%02d" % (
        i + 1), "Desc": t, "Charge": "100", "Reptday": "0", "TestNotInUse": "False"})))
L.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", iso(0) + " 05:00:00"), ("copy", "x"), ("loaded_at", iso(0))])
N, RN = [0], [0]


def bill(k, hm, srl, name, tests=("CBC",), co="1 NKP", net=500, bal=0, disc=0, req=None, oth=None, ipd=None, printed=False,
         ref="DR ARORA, M.D.", rcpt=()):
    """rcpt: [(days ago, amount, Labmate's mode number)] -- the lines Labmate writes in its receipt table."""
    N[0] += 1
    r = "2620%04d" % N[0]
    d = iso(k)
    L.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, age, sex, refby, company, p_charge, disc, net,"
              " receipt, bal, oth_refno, ipd_no, cancelled, raw, asof, req_no) VALUES ('labpc',?,?,'2026-27',?,?,'40 Yr.','M',?,?,"
              "?,?,?,?,?,?,?,0,'{}',?,?)", (r, "%s %s:00" % (d, hm), str(srl), name, ref, co, net + disc, disc, net, net - bal,
                                            bal, oth, ipd, iso(0) + " 15:07:00", req))
    for t in tests:
        L.execute("INSERT INTO bill_tests VALUES ('labpc',?,?,'',?)", (r, CODE[t], d))
    if printed:
        L.execute("INSERT INTO lm_report (source, refno, printed, first_print) VALUES ('labpc',?,'Y',?)", (r, d + " 18:00:00"))
    for dk, a, m in rcpt:
        RN[0] += 1
        L.execute("INSERT INTO lm_receipt_user VALUES ('labpc',?,?,?,?,?,'AAR',0,?)", ("R%d" % RN[0], r, iso(dk) + " 12:00:00", a,
                                                                                      str(m), iso(0)))
    return "labpc|" + r


B = {}
B["nov"] = bill(43, "12:00", 13, "SHEELA OLD", printed=True)
B["fnac"] = bill(6, "12:00", 2, "SOMNATH FNAC", (), net=0, ref="SELF")
B["sun"] = bill(5, "12:00", 1, "ILYAS WAIT", printed=True, net=3500, bal=3500)
B["k3"] = bill(2, "12:00", 3, "KAMLA ( 1212)", printed=True)
B["k7"] = bill(2, "12:10", 7, "KAMLA ( 1212)", printed=True)
B["y"] = bill(1, "12:00", 7, "ARUN LAB", (), net=0, ref="SELF")
B["stf"] = bill(1, "13:00", 15, "OMPAL STAFF", net=1000, printed=True, ref="DR D.S. MEHTA")
B["ctr"] = bill(1, "13:10", 16, "PARVEEN CTR", net=1000, printed=True)
B["bk"] = bill(4, "12:00", 4, "BACKLOG KEPT", printed=True)
B["tod"] = bill(0, "09:00", 1, "TODAY GIVEN", printed=True)
L.commit()
L.close()
DL.commit()
DL.close()


def lm_md5():
    c = sqlite3.connect(os.environ["LAB_DB"])
    h = hashlib.md5()
    for t in ("bills", "bill_tests", "lm_master", "lm_receipt_user", "lm_report"):
        for r in c.execute("SELECT * FROM %s ORDER BY 1, 2" % t):
            h.update(repr(r).encode())
    c.close()
    return h.hexdigest()


with open(BEAT, "w", encoding="utf-8") as fh:
    json.dump({"received_ts": int(time.time()) - 60}, fh)
MD0 = lm_md5()
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_journey as J                                                   # noqa: E402
import lab_staff as LS                                                    # noqa: E402
import lab_look as LK                                                     # noqa: E402

J.now = lambda: FIX
LS.now = lambda: FIX
app = Flask("w1421")
lab_door.init(app, lambda: f)
cl = app.test_client()


def get(u, p):
    WHO["user"] = u
    r = cl.get("/finance/lab/" + p)
    h = r.get_data(as_text=True)
    if OUT and r.status_code == 200 and h.startswith("<!doctype"):
        with open(os.path.join(OUT, re.sub(r"[^a-z0-9]+", "_", p) + ".html"), "w", encoding="utf-8") as fh:
            fh.write(h)
    return r.status_code, h


def api(j, u="shivani"):
    WHO["user"] = u
    r = cl.post("/finance/lab/j/api", json=j)
    return r.get_json(silent=True) or {"status": r.status_code}


def text(h):
    h = re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", h)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def rep(p="r/reports"):
    return text(get("shivani", p)[1].split("id='dhoondo'")[0])


def find(k, no, u="shivani"):
    return get(u, "r/reports?fd=%s&fl=%s" % (iso(k), no))[1].split("id='dhoondo'")[-1]


def tap(h):
    """the page's own button, as the browser would send it"""
    m = re.search(r"jpost\((\{a:'still'.*?\}),this\)", H.unescape(h))
    if not m:
        return {"no button": text(h)[:200]}
    return api(json.loads(re.sub(r"([{,])(\w+):", r'\1"\2":', m.group(1)).replace("'", '"')))


S_ST = api({"a": "save", "kind": "lab", "day": iso(1), "lab": 15, "slip": 7911, "cash": 300, "balance": 700, "confirm": 1})["id"]
S_CT = api({"a": "save", "kind": "lab", "day": iso(1), "lab": 16, "slip": 8201, "cash": 600, "balance": 400, "confirm": 1})["id"]


def K1():
    a = rep()
    h = find(43, 13)
    t = text(h)
    r = tap(h)
    b, s = rep(), rep("r")
    return "SHEELA" not in a and "SHEELA OLD" in t and "दी हुई मानी गई" in t and r.get("ok") and "SHEELA OLD" in b and "SHEELA OLD" in s and \
        "लिस्ट में है" in text(find(43, 13)), (t[:200], r, b[:200])


def K2():
    h = find(6, 2)
    r = tap(h)
    b = rep()
    return r.get("ok") and "SOMNATH FNAC" in b.split("अभी लैब में", 1)[-1] and "दी गई नहीं लिखी" in text(h), (text(h)[:200], r, b[:300])


def K3():
    g = [api({"a": "handover", "bk": B[x], "to": "मरीज़"}) for x in ("k3", "k7")]
    a = rep()
    h = find(2, 7)
    r = tap(h)
    b = rep()
    return all(x.get("ok") for x in g) and "KAMLA" not in a and "दी ✓ · मरीज़" in text(h) and r.get("ok") and b.count("KAMLA") == 1 and \
        "Lab No. 7" in b.split("KAMLA")[1][:60] and "KAMLA" in rep("r"), (g, text(h)[:200], r, b[:400])


def K4():
    g = [api({"a": "handover", "bk": B[x], "to": "मरीज़"}) for x in ("k7", "nov", "fnac")]
    b, s = rep(), rep("r").split("आज ·")[0]
    back = tap(find(43, 13))
    d = rep()
    return all(x.get("ok") for x in g) and not re.search("KAMLA|SHEELA|SOMNATH", b + s) and back.get("ok") and "SHEELA" in d, (g, b[:300], back)


def K5():
    def own():
        c = J.con()
        try:
            return dict(((k[0], k[1]), v) for k, v in J.owed_left(c).items() if abs(v) > 0.5)
        finally:
            c.close()
    g = api({"a": "handover", "sid": S_ST, "bk": B["stf"], "to": "Vikki"})
    a = own()
    r = tap(find(1, 15))
    b = own()
    g2 = api({"a": "handover", "sid": S_ST, "bk": B["stf"], "to": "Ranjit"})
    return g.get("ok") and a == {("Vikki", S_ST): 700.0} and r.get("ok") and b == {} and g2.get("ok") and own() == {("Ranjit", S_ST): 700.0}, (g, a, r, b, g2, own())


def K6():
    def day():
        h = get("shivani", "statement?d=" + iso(1))[1]
        return re.findall(r"id='(cash|upi|all)'>([\d,.]+)<", h)
    g = api({"a": "handover", "sid": S_CT, "bk": B["ctr"], "to": "मरीज़", "bal": "cash"})
    a = day()
    r = tap(find(1, 16))
    b = day()
    card = get("shivani", "r/reports")[1].split("PARVEEN CTR")[-1].split("दी ✓")[0]
    g2 = api({"a": "handover", "sid": S_CT, "bk": B["ctr"], "to": "मरीज़"})
    return g.get("ok") and r.get("ok") and a == b == day() and a and "नहीं लिया" not in card and g2.get("ok"), (g, a, r, b, day(), g2, text(card)[:200])


def K7():
    st, h = get("shivani", "r/reports?fd=2026-99-99&fl=<b>x")
    t = text(find(43, 99))
    e = text(get("shivani", "r/reports?fd=&fl=4")[1].split("id='dhoondo'")[-1])
    no = [api({"a": "still", "bk": B["k3"]}, u=u) for u in ("ranjit", "")]
    return st == 200 and "<b>x" not in h and "नहीं मिला" in t and "दोनों भरें" in e and not any(x.get("ok") for x in no) and \
        not api({"a": "still"}).get("ok"), (st, t, e, no)


def K8():
    api({"a": "handover", "bk": B["nov"], "to": "मरीज़"})
    run = lambda: subprocess.run([sys.executable, "-B", os.path.join(HERE, "seed_s1421.py"), SEEDDIR, iso(43) + ":13", iso(5) + ":1",  # noqa: E731
                                  iso(2) + ":7", iso(1) + ":7", iso(1) + ":99"], capture_output=True, text=True, env=dict(os.environ))
    n = lambda: sqlite3.connect(os.environ["LAB_DB"]).execute("SELECT COUNT(*) FROM lab_event").fetchone()[0]                 # noqa: E731
    a = run()
    n1 = n()
    b = run()
    t = rep()
    return "SEED 4 of 5 on the list" in a.stdout and a.stdout.count("put on the list") == 3 and "not found" in a.stdout and n1 == n() and \
        b.stdout.count("already on the list") == 4 and all(x in t for x in ("SHEELA", "ILYAS", "KAMLA", "ARUN LAB")) and \
        not re.search("SHEELA|ILYAS|KAMLA|ARUN", a.stdout), (a.stdout, a.stderr[-300:], b.stdout, t[:200])


def K9():
    c = J.con()
    try:
        a = J._given(c, B["sun"])
        c2 = J._given(c, B["k3"])
        r = J.bal_of(c, B["sun"])
    finally:
        c.close()
    t = text(get("shivani", "r/balance")[1])
    return a is None and c2 and c2["to"] == "मरीज़" and r["where"] != "staff" and r["state"] == "open" and "ILYAS" in t, (a, c2, r)


def K10():
    n0 = json.loads(get("shivani", "api/adhoore")[1])["parts"]["kept"]
    a = api({"a": "kept", "bk": B["bk"]}, u="manoj")
    b = rep()
    n1 = json.loads(get("shivani", "api/adhoore")[1])["parts"]["kept"]
    u = api({"a": "kept", "bk": B["bk"], "undo": 1}, u="manoj")
    return a.get("ok") and "BACKLOG KEPT" in b and n1 == n0 + 1 and u.get("ok") and "BACKLOG KEPT" not in rep() and \
        get("manoj", "backlog")[0] == 200, (n0, n1, a, u)


def K11():
    g = api({"a": "handover", "bk": B["tod"], "to": "मरीज़"})
    a = rep().split("आज की")[0]
    r = tap(find(0, 1))
    b = rep()
    return g.get("ok") and "TODAY GIVEN" not in a and r.get("ok") and b.count("TODAY GIVEN") == 1, (g, r, b[:300])


def L1():
    return lm_md5() == MD0 and not [k for k in vars(lab_door) if k.endswith("_FAILED") and vars(lab_door)[k]], "changed or not mounted"


HERE = os.path.dirname(os.path.abspath(__file__))
SEEDDIR = os.path.join(TMP, "mix")
os.makedirs(SEEDDIR)
for d in (LIVE, TO):
    for n in os.listdir(d):
        if n.endswith(".py"):
            shutil.copy(os.path.join(d, n), SEEDDIR)
for nm, fn in (("K1", K1), ("K2", K2), ("K3", K3), ("K4", K4), ("K5", K5), ("K6", K6), ("K7", K7), ("K8", K8), ("K9", K9), ("K10", K10),
               ("K11", K11), ("L1", L1)):
    safe(nm, fn)
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
