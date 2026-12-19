#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1444.py -- S1444_BHAWNA_CASH_BALANCES (NK Pathology, session 732, 18-Dec-2026): her cash, UPI and balances pages, through the real
Flask mounts (lab_door, bhawna_home) on MADE-UP databases (the scaffold of walk_s1418).
  python3 -B walk_s1444.py <to/ folder> <the other live lab files, bhawna_home's too> <home_frame.py>  -> 'WALK n/m' last. W1444_OUT=<folder>: the pages."""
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
OUT = os.environ.get("W1444_OUT")
TMP = tempfile.mkdtemp(prefix="w1444_")
BEAT = os.path.join(TMP, "beat.json")
os.makedirs(os.path.join(TMP, "dth"))
os.environ.update(HOME_FRAME=os.path.abspath(sys.argv[3]), CONSOLE_ATT_DIR=TMP, S1321_OFF=os.path.join(TMP, "no1321"), LAB_HOME=TMP, LAB_DB=os.path.join(TMP, "lab.db"), LAB_KEYS=os.path.join(TMP, "none"),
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
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:1500]))


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
D0 = dt.datetime.now(IST).date()
FIX = dt.datetime(D0.year, D0.month, D0.day, 16, 5, tzinfo=IST)
iso = lambda k: (D0 - dt.timedelta(days=k)).isoformat()                    # noqa: E731
f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [
    ("darpan.owners", "manoj"), ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer"), ("lab.journey.on", "1"),
    ("lab.collect.on", "1"), ("lab.journey.since", iso(25)), ("lab.backlog.cut", iso(25)), ("lab.backlog.until", iso(-5)),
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
MASTER = (("CBC", "G00S01T09"), ("HAEMOGLOBIN", "G01S01T02"), ("TOTAL LEUCOCYTIC COUNT", "G01S01T03"), ("PLATELET COUNT", "G01S01T24"), ("BLOOD UREA", "G02S01T09"),
          ("SERUM URIC ACID", "G02S01T11"), ("SERUM CREATININE", "G02S01T10"), ("SERUM POTASSIUM", "G02S01T32"), ("SERUM CHOLESTEROL", "G02S02T07"), ("WIDAL TEST", "G08S01T21"),
          ("ANTI HCV", "G08S01T93"), ("SERUM PROLACTIN LEVEL", "G06S01T10"), ("FOLLICLE STIMULATING HORMONE", "G06S01T08"), ("LUTEINIZING HORMONE", "G06S01T09"),
          ("SERUM ESTRADIOL LEVEL (E2)", "G06S01T13"), ("URINE CULTURE AND SENSITIVITY REPORT", "G09S01T01"), ("PAP SMEAR REPORT", "G05S01T27"), ("COMMENT", "G99S01T01"))
for i, (t, cd) in enumerate(MASTER):
    CODE[t] = cd
    L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (i, json.dumps({"Group": cd[:3], "subgroup": cd[3:6], "Tgrpcod": cd[6:], "Desc": t, "Charge": "100",
              "Reptday": "2" if "CULTURE" in t else "0", "TestNotInUse": "False"})))
L.execute("INSERT INTO lm_master VALUES ('profile',0,?)", (json.dumps({"sub_code": "G00S01T09", "test1": "G01S01T02", "test2": "G01S01T03", "test3": "G01S01T24"}),))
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


def res(bk, rows, login="sukhveer"):
    for n, (t, v, unit, a, z) in enumerate(rows):
        L.execute("INSERT INTO lm_results (source, refno, rid, code, value, unit, nfrom, nto, login) VALUES ('labpc',?,?,?,?,?,?,?,?)", (bk.split("|")[1], str(n + 1), CODE[t], v, unit, a, z, login))


def pr(bk, hm, k=0):
    L.execute("INSERT OR REPLACE INTO lm_report (source, refno, printed, first_print) VALUES ('labpc',?,'Y',?)", (bk.split("|")[1], iso(k) + " %s:00" % hm))


HB, HBL = ("HAEMOGLOBIN", "13.8", "gm/dL", "13", "17"), ("HAEMOGLOBIN", "10.2", "gm/dL", "13", "17")
TLC, PLT = ("TOTAL LEUCOCYTIC COUNT", "8400", "/cu mm", "4000", "11000"), ("PLATELET COUNT", "2.4", "Lakh/cmm", "1.5", "4.5")
CBC3 = ("CBC", "HAEMOGLOBIN", "TOTAL LEUCOCYTIC COUNT", "PLATELET COUNT")
B = {}
B["given"] = bill(0, "09:00", 1, "RAKESH VERMA ( 4447)", CBC3, net=400)
res(B["given"], [HB, TLC, PLT])
pr(B["given"], "11:40")
B["given2"] = bill(0, "09:10", 2, "SUNITA DEVI", ("SERUM CREATININE",), net=1200, rcpt=((0, 1200, 8),))
res(B["given2"], [("SERUM CREATININE", "0.9", "mg%", "0.7", "1.4")])
pr(B["given2"], "13:10")
B["rec"] = bill(0, "11:05", 3, "MOHD ASIF", CBC3 + ("BLOOD UREA", "SERUM URIC ACID", "SERUM CREATININE", "SERUM CHOLESTEROL", "WIDAL TEST", "ANTI HCV"), net=1050, ref="DR MEHRA")
res(B["rec"], [HBL, TLC, PLT, ("BLOOD UREA", "52", "mg /dl", "15", "40"), ("SERUM URIC ACID", "8.1", "mg%", "3.5", "7.2"), ("SERUM CREATININE", "1.3", "mg%", "0.7", "1.4"),
               ("SERUM CHOLESTEROL", "250", "mg/dL", "", "Up to 200"), ("WIDAL TEST", "POSITIVE", "", "", "NEGATIVE"), ("ANTI HCV", "NON REACTIVE", "", "Non Reactive", ""), ("COMMENT", "<b>hello</b>", "", "", "")])
pr(B["rec"], "14:02")
B["recdue"] = bill(0, "11:40", 4, "KAMLA RANI", ("SERUM URIC ACID",), net=800, bal=300)
res(B["recdue"], [("SERUM URIC ACID", "5.0", "mg%", "3.5", "7.2")])
pr(B["recdue"], "14:50")
B["print"] = bill(0, "12:30", 5, "HARISH KUMAR", CBC3, net=1450)
res(B["print"], [HB, TLC, PLT])
pr(B["print"], "15:55")
B["out"] = bill(0, "13:00", 6, "NEHA SAXENA", ("SERUM PROLACTIN LEVEL", "FOLLICLE STIMULATING HORMONE", "LUTEINIZING HORMONE", "SERUM ESTRADIOL LEVEL (E2)"), net=2600)
res(B["out"], [("SERUM PROLACTIN LEVEL", "12", "ng/ml", "4", "23"), ("FOLLICLE STIMULATING HORMONE", "", "", "", ""), ("LUTEINIZING HORMONE", "", "", "", ""), ("SERUM ESTRADIOL LEVEL (E2)", "", "", "", "")])
B["some"] = bill(0, "15:20", 7, "IMRAN <script>alert(1)</script>", CBC3, net=650)
res(B["some"], [HB, TLC, ("PLATELET COUNT", "", "Lakh/cmm", "1.5", "4.5")])
B["crit"] = bill(0, "15:45", 8, "GEETA SHARMA", ("SERUM POTASSIUM",), net=450, ref="DR MEHRA")
res(B["crit"], [("SERUM POTASSIUM", "6.9", "mEq/L", "3.5", "5.1")])
B["lab"] = bill(0, "15:50", 9, "BABY OF POOJA", CBC3, net=750, bal=750, req="8209")
B["dth"] = bill(0, "15:55", 10, "PHOOL CHAND", ("BLOOD UREA",), net=200, bal=200, co="DTH AYUSHMAN", oth="IPD-5012", ipd="5012")
B["pap"] = bill(2, "12:00", 10, "SHABANA BEGUM", ("PAP SMEAR REPORT",), net=1200)
B["cult"] = bill(3, "12:00", 7, "VIMLA GUPTA", ("URINE CULTURE AND SENSITIVITY REPORT",), net=800)
B["orec"] = bill(4, "12:00", 1, "FARHAN ALI", CBC3, net=1600, bal=600)
res(B["orec"], [HB, TLC, PLT])
pr(B["orec"], "14:00", 4)
B["oprt"] = bill(1, "12:00", 2, "DEEPAK RAI", ("SERUM CREATININE",), net=100)
res(B["oprt"], [("SERUM CREATININE", "1.0", "mg%", "0.7", "1.4")])
pr(B["oprt"], "14:00", 1)
B["ogiven"] = bill(1, "12:10", 3, "GANGA GIVEN", ("SERUM CREATININE",), net=100)
res(B["ogiven"], [("SERUM CREATININE", "1.0", "mg%", "0.7", "1.4")])
pr(B["ogiven"], "14:00", 1)
for n_, (k_, due_) in enumerate(((5, 900), (9, 2400), (12, 350), (20, 1250))):
    B["o%d" % n_] = bill(k_, "10:40", 6, "OLD DUE %s" % "ABCD"[n_], ("SERUM CREATININE",), net=due_ + 100, bal=due_, ref="DR MEHRA")
B["paidlm"] = bill(6, "11:00", 9, "LABMATE PAID", ("SERUM CREATININE",), net=700, bal=0, rcpt=((6, 400, 1), (0, 300, 1)))
B["saran"] = bill(1, "13:00", 11, "SARAN ONE", ("SERUM CREATININE",), net=450, bal=450, ref="DR G.S. KHANDUJA")
B["dthpay"] = bill(0, "16:00", 13, "DTH QUIET", ("BLOOD UREA",), net=300, bal=300, co="DTH AYUSHMAN", oth="IPD-5013", ipd="5013")
B["holdv"] = bill(2, "12:30", 12, "HELD BY VIKKI", ("SERUM CREATININE",), net=500, bal=500, ref="DR BHATIA")
pr(B["holdv"], "14:00", 2)
B["bulk"] = bill(0, "08:00", 8001, "SUGAR X", (), co="DTH AYUSHMAN", net=0)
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
app = Flask("w1444")
lab_door.init(app, lambda: f)
import bhawna_home as BH                                                  # noqa: E402

BH.init(app, lambda: f, None, lambda: {"user": WHO["user"]} if WHO["user"] else {})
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


def save(lab, slip, **kw):
    j = api(dict({"a": "save", "kind": "lab", "day": iso(0), "lab": lab, "slip": slip, "confirm": 1}, **kw))
    assert j.get("ok"), j
    return j["id"]


tap = lambda k, who, bk, v=None: api({"a": "tap", "k": k, "bk": B[bk], "v": v}, u=who)      # noqa: E731
save(9, 8209, cash=0, balance=750, urgent=1)
save(11, 8211, cash=300)
save(12, 8212, cash=0)
for k_ in ("given", "given2", "rec", "recdue"):
    tap("lab_ok", "ranjit", k_)
OLD_OFF = [get("bhawna", "b")[0], get("shivani", "b")[0], get("manoj", "b")[0]]
tap("lab_handed", "ranjit", "given", "ps")
TWICE = [tap("lab_handed", "sukhveer", "given", "ps"), None]
c_ = sqlite3.connect(os.environ["LAB_DB"])
TWICE[1] = c_.execute("SELECT COUNT(*) FROM lab_ps WHERE kind='used'").fetchone()[0]
c_.close()
tap("lab_handed", "ranjit", "given2", "ps")
tap("lab_handed", "ranjit", "rec")
tap("lab_handed", "ranjit", "recdue", "ps")
tap("lab_handed", "ranjit", "orec", "ps")
api({"a": "handover", "bk": B["given"], "to": "मरीज़"})
api({"a": "handover", "bk": B["given2"], "to": "मरीज़", "time": "15:30"})
api({"a": "handover", "bk": B["ogiven"], "to": "मरीज़"})
api({"a": "ps", "k": "spoilt", "place": "lab", "note": "Paper jam"}, u="ranjit")
MD0 = lm_md5()


def raw(u, p, method="get", **kw):
    WHO["user"] = u
    r = getattr(cl, method)(p, **kw)
    return r.status_code, r.get_data(as_text=True)


def jget(u, p):
    s, h = raw(u, p)
    return json.loads(h) if h.startswith("{") else {"status": s}


def lines(h):
    """{name: the ten cells and the line under them} of the register"""
    out = {}
    for tb in re.findall(r"(?s)<tbody>(.*?)</tbody>", h.split("class='reg'", 1)[-1]):
        td = [text(x) for x in re.findall(r"(?s)<td[^>]*>(.*?)</td>", tb)]
        if len(td) >= 12:
            out[td[1]] = td
    return out


def money(h):
    """the box on top: {line: (cash, upi, total)}"""
    out = {}
    for tr in re.findall(r"(?s)<tr[^>]*>(.*?)</tr>", h.split("class='mon'", 1)[-1].split("</table>")[0]):
        td = [text(x) for x in re.findall(r"(?s)<td[^>]*>(.*?)</td>", tr)]
        if len(td) == 4:
            out[td[0]] = tuple(float(x.replace(",", "")) for x in td[1:])
    return out


def row(nm, h=None):
    return next((v for k, v in lines(h or ST).items() if k.startswith(nm)), None)


def cards(h):
    """{lab no: (stage, whole text, red edge)}"""
    out = {}
    for cls, st, inner in re.findall(r"(?s)<a class='cp s-\w+( edg)?' data-s='(\w+)'[^>]*>(.*?)</a>", h):
        t = text(inner.replace("</span>", " </span>"))
        out[t.split(" · ", 1)[0]] = (st, t, bool(cls))
    return out


P = "/finance/lab/b/"
api({"a": "handover", "bk": B["holdv"], "to": "Vikki"})
PART = api({"a": "pay", "bk": B["o1"], "from": "Patient", "cash": 0, "upi": 500}, u="shivani")
FULL = api({"a": "pay", "bk": B["o0"], "from": "Patient", "cash": 600, "upi": 300}, u="shivani")
MD0 = lm_md5()
raw("manoj", "/finance/lab/b/api", "post", json={"a": "on"})
g = lambda p, u="bhawna": raw(u, P + p)                                  # noqa: E731
num = lambda x: float(x.replace("₹", "").replace(",", "").replace("–", "0"))      # noqa: E731


def box(h):
    return [text(x) for x in re.findall(r"<div><b[^>]*>(.*?)</b><span>", h.split("class='n3'", 1)[1])]


def due_cards(h):
    """[(days, rupees, name, whole text, html)] in the page's order"""
    return [(int(a), int(v), text(re.search(r"<b>(.*?)</b>", x).group(1)), text(x), x) for a, v, x in
            re.findall(r"(?s)<div class='cr du' data-a='(\d+)' data-v='(\d+)'>(.*?)Save</button></div></div>", h)]


def M1():
    """cash, UPI and total are the statement's own"""
    h = g("money")[1]
    m = money(get("bhawna", "statement")[1])["TOTAL — match the drawer"]
    b = [num(x) for x in box(h)]
    return b == list(m) and b[2] == b[0] + b[1] > 0 and "href='/finance/lab/statement'>See or print" in h, (b, m)


def M2():
    """patient by patient: the rows, their foot, the link to the patient; DTH's bills apart, in one line"""
    h = g("money")[1]
    rows = re.findall(r"(?s)<tr><th scope='row'>(.*?)</th><td>(.*?)</td><td>(.*?)</td><td[^>]*>(.*?)</td></tr>", h)
    ft = [num(text(x)) for x in re.findall(r"<td>(.*?)</td>", h.split("<tfoot>")[1].split("</tfoot>")[0])[1:]]
    d = dict((text(r[0]), tuple(r[1:])) for r in rows)
    st = lines(get("bhawna", "statement")[1])
    return (d["4. Kamla Rani"] == ("500", "–", "300") and d["2. Sunita Devi"] == ("–", "1,200", "–") and d["9. Baby Of Pooja"] == ("–", "–", "750") and "11. Slip 8211" in d
            and d["11. Slip 8211"][0] == "300" and ft == [sum(num(r[k]) for r in rows) for k in (1, 2, 3)] and "PHOOL" not in h.upper().split("<TFOOT>")[0] and
            "2 DTH patients: the hospital pays" in text(h) and "b/patient?k=" + B["recdue"] in h and len(rows) + 2 == len([k for k in st if k]) and "<script>alert" not in h.lower()), (d, ft, len(st))


def M3():
    """older balances received: each once, how, by whom, what is left; Labmate's own receipt too"""
    t = text(g("money")[1])
    return ("Older balance received · ₹1,700" in t and re.search(r"Old Due A Cash ₹600 UPI ₹300 Lab No\. 6 · \d+ \w+ · Dr Mehra Received by Shivani, 4:05 pm · nothing left to pay", t)
            and re.search(r"Old Due B UPI ₹500 .{5,60} Received by Shivani, 4:05 pm · ₹1,900 still due", t) and re.search(r"Labmate Paid Cash ₹300 .{5,60} Received in Labmate · nothing left", t)
            and "Includes ₹900 cash and ₹800 UPI received for earlier bills" in t), t[-1500:]


def M4():
    """an earlier day: only read; the next day's arrow; a wrong day = today"""
    a = counts()
    s, h = g("money?d=" + iso(1))
    b = counts()
    return s == 200 and a == b and "Next day" in h and "Deepak Rai" in h and "statement?d=" + iso(1) in h and "Next day" not in g("money")[1] and "Rakesh" in g("money?d=zz")[1] and g("money?d=" + iso(40))[0] == 200, (s, a, b)


def M5():
    """Labmate and reception: they agree, or what differs is named"""
    t = text(g("money")[1])
    a = "Reception and Labmate agree" in t and "2 samples are not in Labmate yet" in t
    c = sqlite3.connect(os.environ["LAB_DB"])
    sid = c.execute("SELECT id FROM lab_sample WHERE lab_no='9'").fetchone()[0]
    c.execute("UPDATE lab_sample SET cash=750, balance=0 WHERE id=?", (sid,))
    c.commit()
    t2 = text(g("money")[1])
    c.execute("UPDATE lab_sample SET cash=0, balance=750 WHERE id=?", (sid,))
    c.commit()
    c.close()
    return a and "Reception and Labmate differ · 1 9. Baby Of Pooja Reception cash" in t2 and "not marked paid in Labmate" in t2 and "agree" not in t2, (t[-400:], t2[-500:])


def counts():
    c = sqlite3.connect(os.environ["LAB_DB"])
    r = [c.execute("SELECT COUNT(*) FROM " + t).fetchone()[0] for t in ("lab_event", "lab_match", "lab_bal", "staff_balance")]
    c.close()
    return r


def B1():
    """the register: every open balance once, newest first; due in all = home's 'All dues'; over 7 days; Saran apart"""
    n0 = counts()
    h = g("balances")[1]
    if counts() != n0:
        return False, "the page wrote something"
    cd, b = due_cards(h), box(h)
    j = jget("bhawna", "/finance/lab/b/api/home")
    nm = [x[2] for x in cd]
    return (len(nm) == len(set(nm)) == 7 and set(nm) == {"Kamla Rani", "Baby Of Pooja", "Farhan Ali", "Old Due B", "Old Due C", "Old Due D", "Held By Vikki"} and [x[0] for x in cd] == sorted(x[0] for x in cd)
            and num(b[0]) == sum(x[1] for x in cd) + 450 == j["due_all"] and b[1] == "8" and b[2] == "3" and "₹450 of it is Saran Hospital’s (1 patient)" in text(h) and "Show the other 2" in h
            and "data-a='9'" in h and "9 days" in text(h) and "Balances 8" in text(h)), (nm, b, j["due_all"])


def B2():
    """one line says where its report is, what was paid already, and who holds the money"""
    d = dict((x[2], x[3]) for x in due_cards(g("balances")[1]))
    x = next(x[4] for x in due_cards(g("balances")[1]) if x[2] == "Held By Vikki")
    return "₹500 of ₹2,400 paid" in d["Old Due B"] and "with Vikki" in d["Held By Vikki"] and "<option selected>Vikki" in x and "report at reception" in d["Kamla Rani"] and "report at reception" in d["Farhan Ali"] and "report not given" in d["Baby Of Pooja"] and "<option selected>Patient" in next(
        x[4] for x in due_cards(g("balances")[1]) if x[2] == "Kamla Rani"), d


def B3():
    """Received: part by her is final; the rest closes it; too much is refused"""
    a = api({"a": "pay", "bk": B["o2"], "from": "Patient", "cash": 200, "upi": 0, "date": iso(0), "src": "desk"}, u="bhawna")
    w = "To approve 1" in text(g("balances")[1])
    no = api({"a": "pay", "bk": B["o2"], "from": "Patient", "cash": 900, "upi": 0, "src": "desk"}, u="bhawna")
    b = api({"a": "pay", "bk": B["o2"], "from": "Patient", "cash": 0, "upi": 150, "src": "desk"}, u="bhawna")
    return a["ok"] and a["left"] == 150 and w and not no.get("ok") and "due" in no["error"] and b["full"] and "Old Due C" not in [x[2] for x in due_cards(g("balances")[1])], (a, w, no, b)


def B4():
    """Let go needs a reason, and takes it off the list"""
    no = api({"a": "bal_letgo", "bk": B["o3"], "reason": ""}, u="bhawna")
    sh = api({"a": "bal_letgo", "bk": B["o3"], "reason": "too old"}, u="shivani")
    ok = api({"a": "bal_letgo", "bk": B["o3"], "reason": "too old"}, u="bhawna")
    t = g("balances")[1]
    return not no.get("ok") and not sh.get("ok") and ok.get("ok") and "Old Due D" not in [x[2] for x in due_cards(t)] and ("1 let go" in text(t) or "1 written off" in text(t)), (no, sh, ok)


def B5():
    """a part payment taken by staff: she approves it; or not"""
    t = text(g("balances")[1])
    wid = int(re.search(r"part_ok&#x27;,id:(\d+)|part_ok&#39;,id:(\d+)", g("balances")[1]).group(1) or re.search(r"part_ok&#39;,id:(\d+)", g("balances")[1]).group(1))
    a = re.search(r"Part payment to approve · 1 Old Due B ₹1,900 still due .{5,50} Paid ₹500 of ₹2,400, UPI · taken by Shivani today Not approved Approve ₹500", t)
    sh = api({"a": "part_ok", "id": wid}, u="shivani")
    ok = api({"a": "part_ok", "id": wid}, u="bhawna")
    t2 = text(g("balances")[1])
    return a and not sh.get("ok") and ok.get("ok") and "To approve 0" in t2 and "part payment approved" in dict((x[2], x[3]) for x in due_cards(g("balances")[1]))["Old Due B"], (t[-900:], sh, ok)


def B6():
    """reception's own entry that a staff member holds is in the list too, taken from him, with no Let go"""
    c = sqlite3.connect(os.environ["LAB_DB"])
    sid = c.execute("SELECT id FROM lab_sample WHERE lab_no='12'").fetchone()[0]
    c.execute("INSERT INTO staff_balance (staff, sample_id, amount, kind, who, at) VALUES ('Ranjit',?,250,'owed','shivani',?)", (sid, iso(0) + " 15:00:00"))
    c.commit()
    c.close()
    x = next((x for x in due_cards(g("balances")[1]) if "with Ranjit" in x[3]), None)
    ok = api({"a": "pay", "bk": "s:%d" % sid, "from": "Ranjit", "cash": 250, "upi": 0, "src": "desk"}, u="bhawna")
    return x and x[1] == 250 and "Let go" not in x[3].replace("Why let", "") and "Write off" not in x[3] .split("Received")[0] and ok.get("ok") and "with Ranjit" not in g("balances")[1], (x and x[3], ok)


def R1():
    """Saran as on today's page: the month so far, the statement and the cash page"""
    s, h = g("saran")
    import lab_centre as CE
    c = J.con()
    cur = next((r for r in CE.account(c) if r["month"] == J.today()[:7]), {"due": 0, "n": 0})
    c.close()
    return s == 200 and box(h)[0] == J.inr(cur["due"]) and CE.PAGE + "'" in h and CE.PAY_PAGE in h and "Saran Hospital" in h, (s, box(h), cur)


def W1():
    """closed to others; the owner sees them before the switch, she does not; her home opens them"""
    hm = raw("bhawna", "/finance/mine")[1]
    shut = [g(p, u)[0] for p in ("money", "balances", "saran") for u in ("shivani", "ranjit", "")]
    raw("manoj", "/finance/lab/b/api", "post", json={"a": "off"})
    off = [g(p)[0] for p in ("money", "balances", "saran")] + [g(p, "manoj")[0] for p in ("money", "balances", "saran")]
    raw("manoj", "/finance/lab/b/api", "post", json={"a": "on"})
    return 'href="/finance/lab/b/money"' in hm and 'href="/finance/lab/b/balances"' in hm and set(shut) == {403} and off == [302] * 3 + [200] * 3, (shut, off)


def L1():
    """tags close, the code compiles, no Hindi, no name of a style that the shell already has"""
    bad = []
    for p in ("money", "balances", "saran", "money?d=" + iso(1)):
        h = g(p)[1]
        b = re.sub(r"(?s)<(script|style)\b.*?</\1>", "", h)
        for t in ("div", "a", "b", "span", "button", "table", "tr", "td", "th", "label", "select", "option"):
            if len(re.findall(r"<%s[ >]" % t, b)) != b.count("</%s>" % t):
                bad.append((p, t))
        bad += [(p, "Hindi", x) for x in re.findall(r"[\u0900-\u097f]+", re.sub(r"(?s)<script.*?</script>", "", b))[:2]]
        for js in re.findall(r"(?s)<script>(.*?)</script>", h):
            if shutil.which("node"):
                f_ = os.path.join(TMP, "x.js")
                open(f_, "w", encoding="utf-8").write(js)
                r = subprocess.run(["node", "--check", f_], capture_output=True, text=True)
                bad += [(p, r.stderr[:200])] if r.returncode else []
    import lab_bhawna_pages as BP
    import lab_journey_web as W
    cls = set(re.findall(r"\.([a-z][\w-]*)", BP.CSS)) - {"wrap", "kbt", "on", "no", "am", "gr", "rd"}
    return not bad and not cls & set(re.findall(r"\.([a-z][\w-]*)", LS.CSS + LK.THEME + W.CSS)) and lm_md5() == MD0, bad


if OUT:
    for p in ("money", "balances", "saran"):
        with open(os.path.join(OUT, p + ".html"), "w", encoding="utf-8") as fh:
            fh.write(g(p)[1])
for nm in ("M1", "M2", "M3", "M4", "M5", "B1", "B2", "B3", "B4", "B5", "B6", "R1", "W1", "L1"):
    safe(nm, globals()[nm])
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
