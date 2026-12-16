#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1423.py -- S1423_LAB_BHAWNA_DESK (NK Pathology, session 725, 16-Dec-2026: read from Dr Bhawna's own login), through the real
Flask mount on MADE-UP databases (the scaffold of walk_s1422). python3 -B walk_s1423.py <to/> <the other live files> -> 'WALK n/m'.
  D1 a culture sent to Agilus by the old tap stays listed when the rest is printed, for her and for reception . D2 her desk: printed and
  still in the lab, apart from at reception, every day's . D3 a CSF count is named CSF, with no 'low' and no 'Words' . D4 a blood count
  as before . D5 the Agilus count is Agilus's only . D6 PS before the first issue, and after it . L1 Labmate untouched"""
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
OUT = os.environ.get("W1423_OUT")
TMP = tempfile.mkdtemp(prefix="w1423_")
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
    ("lab.staff.since", iso(25)), ("lab.desk.logins", "bhawna"), ("lab.critical.since", iso(5)), ("lab.reception.logins", "shivani,alisha,shavez")])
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
for i, t in enumerate(("CBC", "URIC ACID", "CREATININE", "URINE R/M", "CULTURE", "FNAC", "PAP SMEAR REPORT", "F.N.A.C. (A+B)", "HISTOPATHOLOGY TISSUE")):
    CODE[t] = "G01S01T%02d" % (i + 1)
    L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (i, json.dumps({"Group": "G01", "subgroup": "S01", "Tgrpcod": "T%02d" % (
        i + 1), "Desc": t, "Charge": "100", "Reptday": "2" if t == "CULTURE" else "0", "TestNotInUse": "False"})))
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
B["mix"] = bill(0, "09:00", 1, "ROSE CULTURE", ("CBC", "CULTURE"), printed=True)
B["lab"] = bill(0, "09:10", 2, "PRINTED ONLY", printed=True)
B["old"] = bill(2, "09:20", 3, "HELD OLD", printed=True)
B["mdc"] = bill(1, "09:30", 4, "MDC SENT", ("CULTURE",))
B["csf"] = bill(1, "09:40", 5, "SPINAL MAN", ("CBC",), printed=True)
B["tlc"] = bill(1, "09:50", 6, "BLOOD MAN", ("CBC",), printed=True)
for t_, d_ in (("G17", "S01T09"), ("G01", "S09T09")):
    L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (900 + int(t_[1:]), json.dumps({"Group": t_, "subgroup": d_[:3], "Tgrpcod": d_[3:],
              "Desc": "Total Leucocyte Count", "Charge": "0", "Reptday": "0", "TestNotInUse": "False"})))
for k_, c_, v_, a_, b_ in (("csf", "G17S01T09", "156", "Words", ""), ("tlc", "G01S09T09", "900", "4000", "11000")):
    L.execute("INSERT INTO lm_results (source, refno, rid, code, value, unit, nfrom, nto, reported, login) VALUES ('labpc',?,?,?,?,'/cmm',?,?,?,'AAR')",
              (B[k_].split("|")[1], "9" + k_, c_, v_, a_, b_, iso(1) + " 19:00:00"))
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
import lab_journey_web as W                                               # noqa: E402

J.now = lambda: FIX
LS.now = lambda: FIX
app = Flask("w1423")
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


def secs(u, p):
    """{the section's title without its count: its text}"""
    out = {}
    for x in get(u, p)[1].split("<h2")[1:]:
        t = text("<h2" + x)
        out[re.split(r" · \d+", t)[0]] = t
    return out


def has(nm, u="shivani", p="r/reports"):
    return [k for k, v in secs(u, p).items() if nm in v]


def home():
    j = json.loads(get("bhawna", "api/bhawna_home")[1])
    return {r["name"]: (r["step"], r["due"], r["overdue"]) for r in j["pending_all"] + j["urgent"]}, j["agilus"]["count"]


def row_of(nm, h=None):
    """the text of one patient's row on the Reports page"""
    h = h or get("shivani", "r/reports")[1]
    return next((text("<div class='kr'" + x.split("<section")[0]) for x in h.split("<div class='kr'")[1:] if nm in x), "")


OUTS = "Outside, or a part still to come"


def D1():
    g = api({"a": "tap", "k": "srl_sent", "bk": B["mix"]}, u="sukhveer")
    d, s = has("ROSE", "bhawna", "desk"), secs("bhawna", "desk").get(OUTS, "")
    r, h = row_of("ROSE"), home()
    b = api({"a": "handover", "bk": B["mix"], "to": "मरीज़", "part": 1, "what": "CULTURE"})
    r2 = row_of("ROSE")
    return (g.get("ok") and d == [OUTS] and "At Agilus" in s and "the rest printed" in s and "CULTURE Agilus में" in r and h[1] == 1 and
            h[0].get("ROSE CULTURE", ("",))[0].startswith("At Agilus") and b.get("ok") and "Agilus में" in r2 and "बाकी रिपोर्ट दे दी" in r2), (g, d, s[:300], r, h, b, r2)


def D2():
    d0 = has("HELD", "bhawna", "desk")
    api({"a": "back", "bk": B["old"]})
    t = get("bhawna", "desk")[1]
    i, j = t.find("Printed, still in the lab"), t.find("At reception, to be given")
    return "PRINTED ONLY" in text(t[i:j]) and "HELD OLD" in text(t[j:]) and "HELD OLD" not in text(t[i:j]) and "Printed, with reception" not in t and 0 < i < j, (
        d0, i, j, text(t[i:])[:300])


def crit():
    j = json.loads(get("bhawna", "api/bhawna_home")[1])
    return {x["name"]: x for x in j["critical"]}


def D3():
    x, t = crit().get("SPINAL MAN"), text(get("bhawna", "alerts")[1])
    s = t.split("SPINAL MAN")[-1][:160]
    q = text(get("bhawna", "report?k=" + B["csf"])[1])
    return x and x["test"] == "CSF · Total Leucocyte Count" and x["which"] == "" and x["range"] == "" and "CSF · Total Leucocyte Count 156 /cmm" in s and \
        "↓" not in s.split("Approve")[0] and "Words" not in t + q and "CRITICAL" in q and "156 ↓" not in q, (x, s, q[:300])


def D4():
    x, s = crit().get("BLOOD MAN"), text(get("bhawna", "alerts")[1]).split("BLOOD MAN")[-1][:160]
    return x and x["test"] == "Total Leucocyte Count" and x["which"] == "low" and "900 /cmm ↓ · normal 4000–11000" in s, (x, s)


def D5():
    api({"a": "place", "bk": B["mdc"], "lab": "MDC", "due": iso(-1)}, u="ranjit")
    h = home()
    return h[1] == 1 and h[0]["MDC SENT"][0].startswith("At MDC"), h


def D6():
    c = J.con()
    c.execute("INSERT INTO lab_ps (place, kind, qty, who, at) VALUES ('lab','used',7,'sukhveer',?)", (J.stamp(),))
    c.commit()
    c.close()
    a = text(get("bhawna", "desk/ps")[1])
    api({"a": "ps", "k": "issue", "place": "lab", "qty": "57"}, u="bhawna")
    b = text(get("bhawna", "desk/ps")[1])
    return "-7" not in a and "sheets given not entered yet" in a and "the 7 already used" in a and "Lab · in hand 50" in b, (a[:300], b[:200])


def L1():
    return lm_md5() == MD0 and not [k for k in vars(lab_door) if k.endswith("_FAILED") and vars(lab_door)[k]], "changed or not mounted"


for nm, fn in (("D1", D1), ("D2", D2), ("D3", D3), ("D4", D4), ("D5", D5), ("D6", D6), ("L1", L1)):
    safe(nm, fn)
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
