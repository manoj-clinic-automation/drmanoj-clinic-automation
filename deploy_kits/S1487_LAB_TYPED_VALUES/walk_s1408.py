#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1408.py -- S1408_LAB_SCREENS (NK Pathology, session 721, 16-Dec-2026), through the real Flask mount
(lab_door.init) on MADE-UP databases built from lab_reader's own schema. No server file, no real data. Every page is
opened as the login that uses it, and the taps are posted to the real doors.
  python3 -B walk_s1408.py <to/ folder> <the folder with the other live lab_*.py and lab_reader.py>  -> 'WALK n/m' last.
  W1408_OUT=<folder>: the pages are also written there, to be looked at."""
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
OUT = os.environ.get("W1408_OUT")
TMP = tempfile.mkdtemp(prefix="w1408_")
BEAT = os.path.join(TMP, "beat.json")
STUB = os.path.join(TMP, "pushes.jsonl")
os.makedirs(os.path.join(TMP, "dth"))
os.environ.update(LAB_HOME=TMP, LAB_DB=os.path.join(TMP, "lab.db"), LAB_KEYS=os.path.join(TMP, "none"),
                  FIN_DB=os.path.join(TMP, "finance.db"), LAB_MASTERS_SRC=os.path.join(TMP, "m.json"), LAB_PUSH_STUB=STUB,
                  LAB_BEAT=BEAT, LAB_STAFF_FRESH="0", LAB_CRIT_EVERY="0")
sys.path.insert(0, LIVE)
sys.path.insert(0, TO)
RES = []


def safe(name, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    RES.append(bool(ok))
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:420]))


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
D0 = dt.datetime.now(IST).date()
FIX = dt.datetime(D0.year, D0.month, D0.day, 13, 5, tzinfo=IST)
iso = lambda k: (D0 - dt.timedelta(days=k)).isoformat()                    # noqa: E731
MON = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def ds(k):
    d = D0 - dt.timedelta(days=k)
    return "%d %s" % (d.day, MON[d.month - 1])


f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [
    ("darpan.owners", "manoj"), ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer"), ("lab.journey.on", "1"),
    ("lab.collect.on", "1"), ("lab.journey.since", iso(6)), ("lab.backlog.cut", iso(6)), ("lab.backlog.until", iso(-5)),
    ("lab.staff.since", iso(12)), ("lab.desk.logins", "bhawna"), ("lab.backlog.logins", "shavez"), ("lab.reception.logins", "shivani,alisha,shavez")])
f.commit()
WHO = {"user": "manoj"}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
sys.modules["finance_app"] = fa
with open(os.path.join(LIVE, "lab_reader.py"), encoding="utf-8") as fh:
    SCHEMA = re.search(r'SCHEMA = """(.*?)"""', fh.read(), re.S).group(1)
EXTRA = ("ALTER TABLE bills ADD COLUMN req_no TEXT; ALTER TABLE bills ADD COLUMN clinic_id TEXT;"
         "CREATE TABLE IF NOT EXISTS lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));"
         "CREATE TABLE IF NOT EXISTS lm_master_meta (k TEXT PRIMARY KEY, v TEXT);")
L = sqlite3.connect(os.environ["LAB_DB"])
D = sqlite3.connect(os.path.join(TMP, "dth", "lab.db"))
for x in (L, D):
    x.executescript(SCHEMA)
    have = [r[1] for r in x.execute("PRAGMA table_info(bills)")]
    x.executescript(EXTRA if "req_no" not in have else EXTRA.split(";", 2)[2])
TESTS = ["CBC", "ESR", "URIC ACID", "PAP SMEAR", "TLC", "SERUM SODIUM", "URINE R/M"]
CODE = dict((t, "G01S01T%02d" % (i + 1)) for i, t in enumerate(TESTS))
for i, t in enumerate(TESTS):
    L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (i, json.dumps({
        "Group": "G01", "subgroup": "S01", "Tgrpcod": "T%02d" % (i + 1), "Desc": t, "Charge": "100", "Reptday": "0",
        "TestNotInUse": "False"})))
L.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", iso(0) + " 05:00:00"), ("copy", "x"), ("loaded_at", iso(0))])
N = [0]


def bill(k, hm, srl, name, tests=(), co="NKP", ipd=None, printed=None, net=500, bal=0, oth=None, req=None, db=L, src="labpc",
         ref="DR ARORA, M.D."):
    N[0] += 1
    r = "2620%04d" % N[0]
    d = iso(k)
    y = int(d[:4]) - (1 if int(d[5:7]) < 4 else 0)
    db.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, age, sex, refby, company, p_charge, disc, net,"
               " receipt, bal, oth_refno, ipd_no, cancelled, raw, asof, req_no) VALUES (?,?,?,?,?,?,'40','Male',?,?,?,0,"
               "?,?,?,?,?,0,'{}',?,?)", (src, r, "%s %s:00" % (d, hm), "%d-%02d" % (y, (y + 1) % 100), str(srl), name, ref, co, net,
                                         net, net - bal, bal, oth, ipd, iso(0), req))
    for t in tests:
        db.execute("INSERT INTO bill_tests VALUES (?,?,?,'',?)", (src, r, CODE[t], d))
    if printed:
        db.execute("INSERT INTO lm_report (source, refno, printed, first_print) VALUES (?,?,'Y',?)", (src, r, "%s %s:00" % printed))
    return "%s|%s" % (src, r)


def admission(ipd, cl, first, last, n):
    d = first
    y = int(d[:4]) - (1 if int(d[5:7]) < 4 else 0)
    cols = [r[1] for r in L.execute("PRAGMA table_info(admissions_labmate)")]
    v = {"ipd_no": ipd, "fy": "%d-%02d" % (y, (y + 1) % 100), "class": cl, "first_bill": first, "last_bill": last, "bills": n,
         "net_total": 500}
    v = dict((a, b) for a, b in v.items() if a in cols)
    L.execute("INSERT INTO admissions_labmate (%s) VALUES (%s)" % (",".join(v), ",".join("?" * len(v))), list(v.values()))


B = {}
B["anil"] = bill(0, "08:40", 12, "ANIL KUMAR", ("CBC", "ESR", "URIC ACID"))
B["fresh"] = bill(0, "12:30", 13, "FRESH SAMPLE", ("CBC",))
B["rita"] = bill(1, "18:14", 7, "RITA DEVI")
B["mohan"] = bill(2, "16:49", 8, "MOHAN SINGH")
B["seema"] = bill(5, "17:21", 9, "SEEMA RANI", ("PAP SMEAR",))
B["pooja"] = bill(1, "12:05", 1, "POOJA DEVI", ("TLC", "SERUM SODIUM"), "AYUSHMAN", "4372", (iso(1), "15:00"))
B["raj"] = bill(1, "13:28", 2, "RAJ KUMAR", ("CBC",), printed=(iso(1), "16:00"))
B["rahima"] = bill(1, "14:10", 6, "RAHIMA BEGUM", ("URINE R/M",), printed=(iso(1), "16:10"), bal=200, req="8041")
B["kamla"] = bill(1, "15:00", 5, "SMT. KAMLA DEVI", ("CBC",), "AYUSHMAN", printed=(iso(1), "17:00"))
bill(4, "10:00", 4, "KAMLA DEVI", ("CBC",), "AYUSHMAN", "4311", (iso(4), "12:00"))
bill(1, "15:30", 14, "MOHAN LAL", ("CBC",), "DTH PAID", printed=(iso(1), "17:00"), net=800)
for q in range(3):
    bill(1, "11:%02d" % q, 8001 + q, "SUGAR NEW%d" % q, (), "AYUSHMAN")
    bill(20, "11:%02d" % q, 7001 + q, "SUGAR OLD%d" % q, (), "AYUSHMAN")
bill(20, "12:00", 21, "OLD NO IPD", ("CBC",), "AYUSHMAN", printed=(iso(20), "15:00"))
for q in range(4):                                                         # IPDs open since before the app began
    bill(30 - q, "09:00", 30 + q, "OLD OPEN%d" % q, ("CBC",), "AYUSHMAN", str(2840 + q), (iso(30 - q), "12:00"))
    admission(str(2840 + q), "ayushman", iso(30 - q), iso(30 - q), 1)
admission("4311", "ayushman", iso(4), iso(4), 1)
admission("4372", "ayushman", iso(1), iso(1), 1)
B["old_s"] = bill(9, "10:00", 41, "OLD BALANCE STAFF", ("CBC",), printed=(iso(9), "12:00"), bal=120)
B["old_b"] = bill(9, "11:00", 42, "OLD BALANCE DOCTOR", ("CBC",), printed=(iso(9), "12:00"), bal=20)
bill(3, "10:00", 44, "CENTRE SLIP", ("CBC",), req="7523", printed=(iso(3), "12:00"))
bill(0, "09:00", 8001, "SUGAR LAB TODAY", (), "AYUSHMAN")
for q in range(29):
    bill(0, "09:%02d" % q, 7100 + q, "SUGAR D%d" % q, (), "AYUSHMAN", db=D, src="dthpc")
for q in range(48):
    bill(1, "09:%02d" % q, 7200 + q, "SUGAR E%d" % q, (), "AYUSHMAN", db=D, src="dthpc")
# one cut of the bill: Labmate writes BR and M within a minute
for i, (hm, a, disc, net) in enumerate((("12:30:00", "A", 0, 1000), ("12:40:00", "BR", 0, 1000), ("12:41:00", "M", 300, 700))):
    L.execute("INSERT INTO lm_activity (source, id, at, login, act, refno, p_charge, disc, net, receipt, bal, printed)"
              " VALUES ('labpc',?,?,'AAR',?,?,1000,?,?,?,0,'False')", (900 + i, "%s %s" % (iso(0), hm), a,
                                                                      B["fresh"].split("|")[1], disc, net, net))
# critical values: one on a report printed yesterday, one on today's running sample; one ordinary beside it
for i, (w, t, v, u) in enumerate((("raj", "SERUM SODIUM", "110", "mmol/L"), ("fresh", "CBC", "x", ""), ("anil", "SERUM SODIUM",
                                                                                                   "140", "mmol/L"))):
    L.execute("INSERT INTO lm_results (source, refno, rid, code, value, unit, nfrom, nto, login) VALUES ('labpc',?,?,?,?,?,'135',"
              "'145','AAR')", (B[w].split("|")[1], str(50 + i), CODE[t], v, u))
L.execute("INSERT INTO lm_activity (source, id, at, act, refno) VALUES ('labpc',950,?,'SR',?)", (iso(1) + " 15:50:00",
                                                                                                  B["raj"].split("|")[1]))
L.execute("INSERT INTO lm_activity (source, id, at, act, refno) VALUES ('labpc',951,?,'P',?)", (iso(1) + " 16:00:00",
                                                                                                 B["raj"].split("|")[1]))
L.commit()
D.commit()
L.close()
D.close()


def lm_md5():
    c = sqlite3.connect(os.environ["LAB_DB"])
    h = hashlib.md5()
    for t in ("bills", "bill_tests", "lm_master", "lm_activity"):
        for r in c.execute("SELECT * FROM %s ORDER BY 1, 2" % t):
            h.update(repr(r).encode())
    c.close()
    return h.hexdigest()


def beat(mins):
    with open(BEAT, "w", encoding="utf-8") as fh:
        json.dump({"received_ts": int(time.time() - mins * 60)}, fh)


MD0 = lm_md5()
beat(1)
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_journey as J                                                   # noqa: E402
import lab_one_exam as _X1471                                              # noqa: E402 -- S1472: this walk speaks Labmate's names; walk_s1472 holds the cards' names
_X1471.card = lambda n, code=None: _X1471.say(n)
import lab_staff as LS                                                    # noqa: E402
import lab_alerts as AL                                                   # noqa: E402
import lab_activity as AC                                                 # noqa: E402

J.now = lambda: FIX
LS.now = lambda: FIX
app = Flask("w1408")
lab_door.init(app, lambda: f)
cl = app.test_client()


def get(u, p):
    WHO["user"] = u
    r = cl.get(p)
    h = r.get_data(as_text=True)
    if OUT and r.status_code == 200 and h.startswith("<!doctype"):
        with open(os.path.join(OUT, "%s_%s.html" % (re.sub(r"[^a-z]+", "_", p.replace("/finance/lab/", "")), u)), "w",
                  encoding="utf-8") as fh:
            fh.write(h)
    return r.status_code, h


def post(u, p, j):
    WHO["user"] = u
    r = cl.post(p, json=j)
    return r.status_code, r.get_json(silent=True) or {}


def text(h):
    h = re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", h)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", h)))


def q(sql, a=()):
    c = sqlite3.connect(os.environ["LAB_DB"])
    try:
        return c.execute(sql, a).fetchall()
    finally:
        c.close()


def bal_mark(bk):
    c = J.con()
    try:
        return J.bal_of(c, bk)
    finally:
        c.close()


def strip_row(h, name):
    """the html of one patient's row"""
    i = h.find("<b>%s</b>" % name)
    j = h.rfind("<div class='kr'", 0, i)
    k = h.find("<div class='kr'", i)
    return h[j:k if k > 0 else None] if i >= 0 and j >= 0 else ""


P = {"subah": ("sukhveer", "/finance/lab/subah"), "old ipd": ("sukhveer", "/finance/lab/subah?batch=ipd"),
     "lab": ("ranjit", "/finance/lab/pending"), "rep": ("ranjit", "/finance/lab/pending?tab=rep"),
     "dis": ("ranjit", "/finance/lab/subah/discharge"), "desk": ("bhawna", "/finance/lab/desk"),
     "ps": ("bhawna", "/finance/lab/desk/ps"), "alerts": ("bhawna", "/finance/lab/alerts"),
     "balances": ("bhawna", "/finance/lab/balances"), "samples": ("shivani", "/finance/lab/r"),
     "reports": ("shivani", "/finance/lab/r/reports"), "books": ("shivani", "/finance/lab/r/books"),
     "r balance": ("shivani", "/finance/lab/r/balance"), "estimate": ("shivani", "/finance/lab/r/estimate"),
     "backlog": ("manoj", "/finance/lab/backlog"), "centre": ("vikky", "/finance/lab/c"), "dth": ("sandeep", "/finance/lab/dth"),
     "report": ("bhawna", "/finance/lab/report?k=" + B["anil"]), "payments": ("bhawna", "/finance/lab/payments")}


def A1():
    """the morning list: no sugar patient, in the list or in the old bills; the real ones stay"""
    _s, h = get(*P["subah"])
    _s2, o = get(*P["old ipd"])
    return _s == 200 and _s2 == 200 and "SUGAR" not in h + o and "SMT. KAMLA DEVI" in h and "OLD NO IPD" in o, \
        (_s, _s2, text(h)[:200], text(o)[:200])


def A2():
    """the open IPD of the same name is offered, and the tap writes it"""
    _s, h = get(*P["subah"])
    hit = "हाँ, IPD 4311" in h
    s, j = post("sukhveer", "/finance/lab/subah/api", {"a": "ipd", "key": B["kamla"], "v": "4311"})
    _s, h2 = get(*P["subah"])
    return hit and j.get("ok") and "KAMLA" not in strip_row(h2, "SMT. KAMLA DEVI"), (hit, s, j)


def A3():
    """the IPDs open since before the app: two a day, the oldest first; answering one brings no third today"""
    _s, h = get(*P["subah"])
    sect = lambda x: re.findall(r"OLD OPEN\d", x.split("डिस्चार्ज हुआ?", 1)[-1].split("</section>")[0])     # noqa: E731
    a = sect(h)
    c = q("SELECT fy FROM admissions_labmate WHERE ipd_no='2840'")[0][0]
    _s, j = post("sukhveer", "/finance/lab/subah/api", {"a": "still_in", "key": LS.akey("2840", c)})
    _s, h2 = get(*P["subah"])
    b = sect(h2)
    return a == ["OLD OPEN0", "OLD OPEN1"] and j.get("ok") and b == ["OLD OPEN1"], (a, j, b)


def B1():
    """alerts: late once (never 'OVERDUE' twice) with the sample's date and tests; no test = 'Test not entered', never late"""
    J.tick()
    J.tick()
    s, h = get(*P["alerts"])
    t = text(h)
    r = text(strip_row(h, "ANIL KUMAR"))
    n = q("SELECT COUNT(*) FROM lab_alert WHERE to_whom='bhawna' AND bkey=? AND akey LIKE '%|late|%'", (B["rita"],))[0][0]
    return (s == 200 and "Late · 1" in t and "OVERDUE" not in t and "Lab No. 12 · %s, 8:40 am" % ds(0) in r and
            "CBC, ESR, URIC ACID · Dr Arora · promised 11:40 am" in r and "Test not entered in Labmate · 1" in t and "RITA DEVI" in t and n == 0), \
        (s, t[:300], r, n)


def B2():
    """printed -> the alert goes from the page at once, and the next tick closes it for everyone; it sits in the fold"""
    c = sqlite3.connect(os.environ["LAB_DB"])
    c.execute("INSERT INTO lm_report (source, refno, printed, first_print) VALUES ('labpc',?,'Y',?)",
              (B["anil"].split("|")[1], iso(0) + " 13:01:00"))
    c.commit()
    c.close()
    _s, h = get(*P["alerts"])
    gone = "ANIL KUMAR" not in h
    J.tick()
    op = q("SELECT COUNT(*) FROM lab_alert WHERE bkey=? AND seen_at IS NULL", (B["anil"],))[0][0]
    au = q("SELECT COUNT(*) FROM lab_alert WHERE bkey=? AND seen_by='auto'", (B["anil"],))[0][0]
    _s, h2 = get(*P["alerts"])
    ok = gone and op == 0 and au >= 2 and "Cleared by itself today · 1" in text(h2)
    c = sqlite3.connect(os.environ["LAB_DB"])                             # back: the screens below show her late again
    c.execute("DELETE FROM lm_report WHERE refno=?", (B["anil"].split("|")[1],))
    c.execute("DELETE FROM lab_alert WHERE bkey=?", (B["anil"],))
    c.commit()
    c.close()
    J.tick()
    return ok, (gone, op, au, text(h2)[:200])


def B3():
    """'not to take': a staff's word asks the two doctors; the owner's or Dr Bhawna's own is final and asks no one"""
    _s, j1 = post("shavez", "/finance/lab/j/api", {"a": "bk", "k": "bk_waive", "bk": B["old_s"]})
    a1 = q("SELECT COUNT(*) FROM lab_alert WHERE bkey=? AND seen_at IS NULL", (B["old_s"],))[0][0]
    _s, j2 = post("bhawna", "/finance/lab/j/api", {"a": "bk", "k": "bk_waive", "bk": B["old_b"]})
    a2 = q("SELECT COUNT(*) FROM lab_alert WHERE bkey=?", (B["old_b"],))[0][0]
    s1, s2 = bal_mark(B["old_s"])["state"], bal_mark(B["old_b"])["state"]
    _s, j3 = post("manoj", "/finance/lab/j/api", {"a": "bk", "k": "bk_waive", "bk": B["old_s"]})
    J.tick()
    a3 = q("SELECT COUNT(*) FROM lab_alert WHERE bkey=? AND seen_at IS NULL", (B["old_s"],))[0][0]
    return j1.get("ok") and a1 == 2 and j2.get("ok") and a2 == 0 and s1 == "open" and s2 == "closed" and j3.get("ok") and \
        a3 == 0, (j1, a1, j2, a2, s1, s2, j3, a3)


def C1():
    """the lab's page carries what her home counts: every sample not printed, older days too, with the Agilus tap"""
    _s, h = get(*P["lab"])
    t = text(h)
    s2, j = get("bhawna", "/finance/lab/api/bhawna_home")
    j = json.loads(j)
    names = sorted(r["name"] for r in j["urgent"] + j["pending_all"])
    miss = [n for n in names if n not in t]
    seema = strip_row(h, "SEEMA RANI")
    return (not miss and "MOHAN SINGH" in names and "SEEMA RANI" in names and "दिन 6" in text(seema) and "कहाँ है · कब तक" in seema
            and "Labmate में टेस्ट लिखिए · 2" in t and "छपी, चेक करें" in t), (miss, names, t[:300])


def C2():
    """the Agilus tap goes through the real door and the row moves to 'Agilus को भेजे'"""
    body = {"a": "tap", "k": "srl_sent", "bk": B["seema"]}                 # S1421: the page's own button is 'place' now (walk_s1421 P1)
    s, j = post("ranjit", "/finance/lab/j/api", body)
    n = q("SELECT COUNT(*) FROM lab_event WHERE kind='srl_sent' AND bkey=?", (B["seema"],))[0][0]
    c = sqlite3.connect(os.environ["LAB_DB"])
    c.execute("DELETE FROM lab_event WHERE kind='srl_sent'")
    c.commit()
    c.close()
    return s == 200 and j.get("ok") and n == 1, (body, s, j, n)


def C3():
    """her desk: only what is not printed is 'not printed yet'; the printed ones in the fold; sugar today and yesterday"""
    s, h = get(*P["desk"])
    i = h.find("<details class='kf'>")
    top, fold = text(h[:i]), text(h[i:h.find("To sign", i)])
    return (s == 200 and "Not printed yet · 4" in top and "Your reports to write — FNAC, PAP, biopsy · 1" in top and "RAJ KUMAR" not in top and "RAJ KUMAR" in fold and "MOHAN SINGH" in top
            and "PAP SMEAR · Dr Arora · no day given yet" in top and "Day 6" in top and "late" in top and "Today so far Lab 1 · DTH 29" in top
            and "30 Today" in top and "51 Yesterday Lab 3 · DTH 48" in top and "Alerts · " in top), (s, top[:700], fold[:200])


def C4():
    """one strip line per patient, the long number and the '#' nowhere, the date as '14 Dec', on every page"""
    bad = []
    for k, (u, p) in P.items():
        s, h = get(u, p)
        t = text(h)
        if s != 200:
            bad.append((k, s))
        for rx in (r"#\s?\d", r"\b2620\d{4}\b", r"\b\d\d-\d\d\b(?!-)", r"\d\d/\d\d", "बाकी", r"\bSRL\b", r"\bNone\b(?!\.| waiting| yet)"):
            m = re.search(rx, t)
            if m:
                bad.append((k, rx, t[max(0, m.start() - 40):m.end() + 20]))
        for r in re.split(r"<div class='kr'", h)[1:]:
            r = text("<div class='kr'" + r.split("<details")[0])
            if len(re.findall(r"Lab No\. \d+", r)) > 1 and "Home" not in r and "entry" not in r:
                bad.append((k, "twice", r[:120]))
    return not bad, bad[:6]


def D1():
    """reception: the patients and centres apart from DTH / Ayushman; Sandeep and Surendra first there; a tap hands over"""
    c_ = J.con()                                                           # S1421: received at reception first, then given
    import lab_journey_web as W_
    for d_ in J.items(c_, J.today()) + W_._with_us(c_):
        if d_["printed"] and not d_["over"]:
            J.add_event(c_, "lab_handed", "ranjit", d_["sid"], d_["bkey"])
    c_.commit()
    c_.close()
    s, h = get(*P["reports"])
    t = text(h)
    a, b = t.find("मरीज़ / सेंटर"), t.find("DTH / आयुष्मान")
    r = strip_row(h, "POOJA DEVI")
    names = re.findall(r"data-v='([^']+)'", r)
    s2, j = post("shivani", "/finance/lab/j/api", {"a": "handover", "sid": None, "bk": B["pooja"], "to": "Sandeep", "bal": ""})
    return (s == 200 and "रिसेप्शन पर" in text(r) and "RAJ KUMAR" in t and names[:2] == ["Sandeep", "Surendra"]
            and "Balance ₹" in text(strip_row(h, "RAHIMA BEGUM")) and j.get("ok")), (s, a, b, names, s2, j, t[:200])


def D2():
    """a report that owes money is not handed over by a mere 'दी ✓'"""
    s, j = post("shivani", "/finance/lab/j/api", {"a": "handover", "sid": None, "bk": B["rahima"], "to": "मरीज़", "bal": ""})
    return s == 400 and "Balance" in (j.get("error") or ""), (s, j)


def D3():
    """the next slip counts a slip that reached only Labmate; the four books' ranges are off the screen"""
    import lab_collect as C                                                # noqa: PLC0415
    c = C.con()
    try:
        n = C.next_slip(c, (7500, 7599, "Dr Bhatia"))
    finally:
        c.close()
    s, h = get(*P["centre"])
    return n[2] == 7524 and s == 200 and "7500–7599" not in text(h), (n, s)


def D4():
    """slip books: the numbers before the first slip ever used are not 'missing'"""
    import lab_journey_web as W                                            # noqa: PLC0415
    c = J.con()
    try:
        g = [b for b in W.book_stats(c) if b["family"] == "Dr Bhatia"][0]["gaps"]
    finally:
        c.close()
    return g == [], g[:5]


def E1():
    """the lab PC silent: the red Hindi line on the lab's and reception's pages, the foot line on hers, one push to him"""
    AL.tick()                                                              # the first run ever only marks what is there
    beat(100)
    o = {}
    for k in ("subah", "lab", "reports", "samples", "desk", "alerts"):
        o[k] = text(get(*P[k])[1])
    want = "लैब PC 1 घं 40 मि से online नहीं है। चेक करें और चालू करें।"
    AL.tick()
    AL.tick()
    AL.tick()
    if not os.path.isfile(STUB):
        return False, "no push"
    with open(STUB, encoding="utf-8") as fh:
        p = [json.loads(x) for x in fh if x.strip()]
    p = [x for x in p if x["payload"]["tag"] == "lab-link"]
    ok = all(want in o[k] for k in ("subah", "lab", "reports", "samples")) and want not in o["desk"] and \
        "The lab PC is not online since" in o["desk"] and "not online since" in o["alerts"] and len(p) == 1 and p[0]["user"] == "manoj"
    return ok, ([k for k in o if want in o[k]], len(p), o["desk"][-120:])


def E2():
    """the lab PC back: no red line anywhere, 'Labmate last reached us at ...' at the foot; silent at night: nothing"""
    global FIX
    beat(1)
    a = text(get(*P["lab"])[1])
    b = text(get(*P["desk"])[1])
    day, FIX = FIX, FIX.replace(hour=22)
    beat(100)
    n = text(get(*P["lab"])[1])
    FIX = day
    beat(1)
    return "online नहीं" not in a and "Labmate last reached us at" in b and "online नहीं" not in n, (b[-100:],)


def F1():
    """the parent's two feeds: strip_line on every row, the sugar counts on hers"""
    _s, a = get("bhawna", "/finance/lab/api/bhawna_home")
    _s2, b = get("ranjit", "/finance/lab/api/staff_home")
    a, b = json.loads(a), json.loads(b)
    ra = a["urgent"] + a["pending_all"] + a["critical"]
    rb = b["urgent"] + b["pending"] + b["carried"]
    m = [r for r in ra if r["name"] == "MOHAN SINGH"][0]
    return (ra and rb and all(re.match(r"^Lab No\. \d+ · \d{1,2} [A-Z][a-z]{2}, \d{1,2}:\d\d [ap]m$", r["strip_line"]) for r in ra + rb)
            and m["strip_line"] == "Lab No. 8 · %s, 4:49 pm" % ds(2) and not m["overdue"] and m["due"] == "Test not entered"
            and a["sugar"] == {"today": {"lab": 1, "dth": 29}, "yesterday": {"lab": 3, "dth": 48}}), (
        [r.get("strip_line") for r in ra + rb][:8], a.get("sugar"), m.get("due"))


def G1():
    """Labmate's own log: the BR and the M of one cut are one card"""
    c = J.con()
    try:
        x = [(y["act"], y["red"]) for y in AC.flagged(c, iso(0), iso(0))]
        k = AC.red_keys(c, iso(0), iso(0)).get(iso(0), [])
    finally:
        c.close()
    return [a for a, _r in x] == ["BR"] and len(k) == 1, (x, k)


def G2():
    """his check page: the sugar tests of the DTH laptop are in the count"""
    s, h = get("manoj", "/finance/lab/check")
    t = text(h)
    return s == 200 and "30 Ayushman sugar tests today" in t and "DTH laptop 29" in t, t[:400]


def G3():
    """the engineer's list never marks a package that has a rate, or a test inside a package"""
    import lab_masters_page as M                                           # noqa: PLC0415
    c = J.con()
    try:
        J.test_master(c)
        J._TM["members"]["G00S01"] = ["G02S02T10"]
        x = M._in_packages(c, [{"code": "G00S05", "kind": "package", "rate": 999}, {"code": "G00S09", "kind": "package", "rate": None}])
    finally:
        J._TM["members"].pop("G00S01", None)
        c.close()
    return x >= {"G00S05", "G02S02T10"} and "G00S09" not in x, x


def labmate(value=None, act=None, hm="13:10:00", who="raj", rid="50"):
    """what Labmate itself would write: a value changed, a line in its log"""
    ref = B[who].split("|")[1]
    c = sqlite3.connect(os.environ["LAB_DB"])
    if value is not None:
        c.execute("UPDATE lm_results SET value=? WHERE refno=? AND rid=?", (value, ref, rid))
    if act:
        c.execute("INSERT INTO lm_activity (source, id, at, act, refno) VALUES ('labpc',(SELECT MAX(id)+1 FROM lm_activity),?,?,?)",
                  ("%s %s" % (iso(0), hm), act, ref))
    c.commit()
    c.close()


def crit_seen():
    """where the critical value of RAJ KUMAR shows now: her home, her alerts, the staff's home and their two pages"""
    a = json.loads(get("bhawna", "/finance/lab/api/bhawna_home")[1])["critical"]
    b = json.loads(get("ranjit", "/finance/lab/api/staff_home")[1])["critical"]
    s = json.loads(get("sukhveer", "/finance/lab/api/staff_home")[1])["critical"]
    al = text(get("bhawna", "/finance/lab/alerts")[1])
    p1, p2 = text(get("ranjit", "/finance/lab/pending")[1]), text(get("sukhveer", "/finance/lab/subah")[1])
    return [len(a), len(b), len(s), int("Critical values · 1" in al), int("Critical value · 1" in p1), int("Critical value · 1" in p2)]


def V1():
    """a critical value on a report PRINTED YESTERDAY is still there, for her and for both staff, with the doctor"""
    n = crit_seen()
    a = json.loads(get("bhawna", "/finance/lab/api/bhawna_home")[1])["critical"][0]
    t = text(get("bhawna", "/finance/lab/alerts")[1])
    return (n == [1] * 6 and a["test"] == "SERUM SODIUM" and a["value"] == "110" and a["strip_line"] == "Lab No. 2 · %s, 1:28 pm" % ds(1)
            and "SERUM SODIUM 110 mmol/L ↓ · normal 135–145 · Dr Arora" in t and "Approve" in t), (n, a, t[:300])


def V2():
    """corrected but not printed: it stays, and says so; an emptied value, and a print of the OLD save, change nothing"""
    labmate("138", "MR", "13:10:00")
    n1, t = crit_seen(), text(get("bhawna", "/finance/lab/alerts")[1])
    labmate(act="P", hm="13:09:00")                                        # a print from before the correction
    n2 = crit_seen()
    labmate(value="")
    n3 = crit_seen()
    labmate(value="138")
    return n1 == n2 == n3 == [1] * 6 and "now 138, not printed again yet" in t, (n1, n2, n3, t[:250])


def V3():
    """printed again with the right value: gone everywhere at once; critical again later: back again"""
    labmate(act="DP", hm="13:20:00")
    n1 = crit_seen()
    labmate("105", "MR", "13:30:00")
    n2 = crit_seen()
    labmate(act="DP", hm="13:31:00")                                       # printed, but the value is still critical
    n3 = crit_seen()
    return n1 == [0] * 6 and n2 == n3 == [1] * 6, (n1, n2, n3)


def V4():
    """only Dr Bhawna (or the owner) approves; then gone everywhere; another critical value on the test opens it again"""
    i = json.loads(get("bhawna", "/finance/lab/api/bhawna_home")[1])["critical"][0]["id"]
    s0, _j = post("ranjit", "/finance/lab/api/bhawna_called", {"id": i})
    n0 = crit_seen()
    s1, j1 = post("bhawna", "/finance/lab/api/bhawna_called", {"id": i})
    n1 = crit_seen()
    labmate("100", "MR", "13:40:00")
    n2 = crit_seen()
    post("bhawna", "/finance/lab/api/bhawna_called", {"id": i})
    return s0 == 403 and n0 == [1] * 6 and s1 == 200 and j1.get("ok") and n1 == [0] * 6 and n2 == [1] * 6 and \
        crit_seen() == [0] * 6, (s0, n0, s1, j1, n1, n2)


def V5():
    """a NEW critical value rings three phones once; one already old when the kit came rings nobody"""
    def sent():
        with open(STUB, encoding="utf-8") as fh:
            return [x for x in (json.loads(y) for y in fh if y.strip()) if x["payload"]["tag"].startswith("lab-crit")]
    open(STUB, "a", encoding="utf-8").close()
    n0 = [x for x in sent() if "110" in x["payload"]["title"]]
    b0 = len(sent())
    labmate("165", "SR", "13:45:00", "anil", "52")
    AL.tick()
    AL.tick()
    new = sent()[b0:]
    return (not n0 and sorted(x["user"] for x in new) == ["bhawna", "ranjit", "sukhveer"] and
            "SERUM SODIUM 165" in new[0]["payload"]["title"] and "ANIL KUMAR" in new[0]["payload"]["body"]), (n0, new)


def V6():
    """the doctor on every patient card: her desk and alerts, the lab's page, the morning list, reception, the discharge list"""
    bad = []
    for k in ("desk", "alerts", "lab", "subah", "old ipd", "reports", "samples", "dis"):
        _s, h = get(*P[k])
        rows = re.split(r"<(?:div|a) class='(?:pk )?kr'", h)[1:]
        for r in rows:
            r = text("<div" + r)
            if re.search(r"Lab No\. \d|IPD \d", r) and "Dr Arora" not in r and "done" not in r:
                bad.append((k, r[:90]))
        if not rows and k != "samples":
            bad.append((k, "no card"))
    return not bad, bad[:5]


def longest_hold(work):
    """the longest a second writer had to wait for the database while work() ran: (seconds, work's answer)"""
    import threading                                                       # noqa: PLC0415
    worst, stop = [0.0], threading.Event()

    def probe():
        c = sqlite3.connect(os.environ["LAB_DB"], timeout=120, isolation_level=None)
        while not stop.is_set():
            t = time.time()
            c.execute("BEGIN IMMEDIATE")
            c.execute("ROLLBACK")
            worst[0] = max(worst[0], time.time() - t)
            time.sleep(0.01)
        c.close()
    th = threading.Thread(target=probe)
    th.start()
    time.sleep(0.05)
    try:
        r = work()
    finally:
        stop.set()
        th.join()
    return worst[0], r


def L1():
    """ringing the phones never holds the database: slow phones, and a second writer waits under a second (the first
    install, 14:26 16-Dec, undid itself on this) -- her alerts' push, the staff's push, the activity watch's push"""
    import lab_staff_push as SP                                            # noqa: PLC0415
    real = AL._push

    def slow(u, p):
        time.sleep(0.4)
        return real(u, p)
    AL._push = slow
    got = []
    try:
        for m, t in ((AL, "lab_push_sent"), (SP, "lab_staff_sent"), (AC, "lab_act_sent")):
            c = J.con()
            m.ensure(c)
            c.execute("INSERT OR IGNORE INTO %s (pkey, who, at, sent, failed) VALUES ('seed','cron','',0,0)" % t)
            c.commit()
            c.close()
            keep, n0 = m.wanted, q("SELECT COUNT(*) FROM %s" % t)[0][0]
            m.wanted = lambda *a, **k: [("walk|%d" % i, "ranjit", AL._payload("t", "b", "/x", "walk")) for i in range(6)]
            try:
                got.append((m.__name__, round(longest_hold(m.tick)[0], 2), q("SELECT COUNT(*) FROM %s" % t)[0][0] - n0))
            finally:
                m.wanted = keep
    finally:
        AL._push = real
    return all(h < 1.0 and n == 6 for _m, h, n in got), got


def L2():
    """closing the alerts never holds it either, however long each takes to judge"""
    c = J.con()
    c.executemany("INSERT INTO lab_alert (akey, bkey, level, to_whom, text, at) VALUES (?,?,'amber','owner','x',?)",
                  [("b%s|late|w%d" % (B["raj"], i), B["raj"], iso(0)) for i in range(12)])
    c.commit()
    real = J.alert_done
    J.alert_done = lambda *a: (time.sleep(0.2), real(*a))[1]
    try:
        h, n = longest_hold(lambda: J.clear_alerts(c))
    finally:
        J.alert_done = real
        c.close()
    return n >= 12 and h < 1.0, (h, n)


NODE = shutil.which("node")


def K1():
    """every button's code on every page compiles, and the page is whole: one top bar of one line, the look last"""
    codes, bad = [], []
    for k, (u, p) in P.items():
        _s, h = get(u, p)
        body = re.sub(r"(?s)<script\b.*?</script>", "", h)
        for m in re.finditer(r"\son[a-z]+=(\"|')(.*?)\1(?=[\s>/])", body):
            codes.append((k, H.unescape(m.group(2))))
        for m in re.finditer(r"(?s)<script>(.*?)</script>", h):
            codes.append((k, m.group(1)))
        if h.count("<div class='hd'>") != 1 or "NK Pathology</div><h1>" in h:
            bad.append((k, "top bar"))
        if body.count("<div") != body.count("</div>"):
            bad.append((k, "div", body.count("<div"), body.count("</div>")))
    if NODE:
        src = ("let c=JSON.parse(require('fs').readFileSync(0,'utf8')),b=[];for(const [k,x] of c){try{new Function(x)}catch(e)"
               "{b.push([k,x.slice(0,90),String(e)])}}console.log(JSON.stringify(b))")
        r = subprocess.run([NODE, "-e", src], input=json.dumps(codes), capture_output=True, text=True, timeout=60)
        bad += json.loads(r.stdout or '["node failed"]')
    else:
        bad += [(k, x[:90]) for k, x in codes if any(x.count(a) != x.count(b) for a, b in ("()", "{}")) or x.count("'") % 2]
    return not bad and len(codes) > 60, (len(codes), bad[:4])


def K2():
    """Labmate's tables untouched; every lab module mounted"""
    return lm_md5() == MD0 and not [k for k in vars(lab_door) if k.endswith("_FAILED") and vars(lab_door)[k]], "changed or not mounted"


for nm, fn in (("A1", A1), ("A2", A2), ("A3", A3), ("B1", B1), ("B2", B2), ("B3", B3), ("C1", C1), ("C2", C2), ("C3", C3),
               ("C4", C4), ("D1", D1), ("D2", D2), ("D3", D3), ("D4", D4), ("E1", E1), ("E2", E2), ("F1", F1), ("G1", G1),
               ("G2", G2), ("G3", G3), ("V6", V6), ("V1", V1), ("K1", K1), ("K2", K2), ("V2", V2), ("V3", V3), ("V4", V4), ("V5", V5), ("L1", L1), ("L2", L2)):
    safe(nm, fn)
if OUT:
    labmate("110", "MR", "13:50:00")
    beat(100)
    for _k, (_u, _p) in P.items():
        get(_u, _p)
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
