#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1418.py -- S1418_LAB_RECEPTION_STATEMENT (NK Pathology, session 725, 16-Dec-2026), through the real Flask mount
(lab_door.init) on MADE-UP databases built from lab_reader's own schema. No server file, no real data.
  M1 cash bills (no line in Labmate's receipt table) are in the day's cash . M2 UPI = the receipt table's lines . M3 a sample
  only reception has entered is on the statement with its money . M4 a balance of today received today, an older one, a staff's
  deposit . M5 reception and Labmate differ: CHECK, and which one counts . M6 the same money never twice . M7 the totals of the
  box = the totals of the lists . M8 a cheque, a Labmate cash line, a payment Labmate received later . M9 DTH apart . M10 the word 'balance' only where one is owed or paid . M11 'pending' for work not done
  D1-D5 a staff member's deposit is always one patient's: Reports, Balance, statement, payments, his own account
  R1 yesterday's FNAC on today's Samples page . R2 a report of 20 days ago still with us . R3 'दी ✓' on it, through the real
  door, takes it off . R4 given, cancelled and before-the-start ones are not there . R5 the card's counts . R6 a name for a
  sample Labmate does not have . R7 an older balance still blocks . H1 her home's 'yesterday' = the statement . L1 the page
  (A4) is whole, its code compiles . L2 'Dr Dr.' . L3 Labmate's tables untouched
  python3 -B walk_s1418.py <to/ folder> <the folder with the other live lab_*.py and lab_reader.py>  -> 'WALK n/m' last.
  W1418_OUT=<folder>: the pages are also written there."""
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
OUT = os.environ.get("W1418_OUT")
TMP = tempfile.mkdtemp(prefix="w1418_")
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
# today
B["cash"] = bill(0, "09:00", 1, "ASHOK KUMAR ( 1234)", ("URIC ACID",), net=150, disc=50, printed=True, ref="MANOJ KUMAR AGARWAL, M.B.B.S")
B["upi"] = bill(0, "09:10", 2, "BEENA DEVI", net=1365, disc=585, rcpt=((0, 1365, 8),))
B["split"] = bill(0, "09:20", 3, "CHETAN LAL", net=1000)                                    # Labmate: all cash; reception: 400 + 600
B["mode"] = bill(0, "09:30", 4, "DEEPA RANI", net=600)                                      # reception says UPI
B["owes"] = bill(0, "09:40", 5, "ESHA GUPTA", net=900, bal=900)                             # reception took 900 cash
B["part"] = bill(0, "09:50", 6, "FAROOQ ALI", net=700, bal=300)                             # 300 received later today
B["aysh"] = bill(0, "10:00", 7, "GEETA AYUSH", co="DTH AYUSHMAN", net=400, bal=400, oth="IPD-3407", ipd="3407")
B["opd"] = bill(0, "10:10", 8, "HARI DTH", co="DTH OPD", net=450, bal=450, oth="R-1199")
B["twice"] = bill(0, "10:20", 9, "INDU TWICE", net=250, bal=250)                            # entered, and again as a balance
B["chq"] = bill(0, "10:30", 10, "JAI CHEQUE", net=2000, rcpt=((0, 2000, 7),))
B["late"] = bill(3, "10:00", 4, "KIRAN LATE", net=1000, rcpt=((3, 300, 8), (0, 200, 8)), printed=True)  # 200 in Labmate today
B["amt"] = bill(0, "10:40", 12, "LATA AMOUNT", net=650)                                     # reception typed 500
bill(0, "11:00", 8001, "SUGAR X", (), co="DTH AYUSHMAN", net=0)
# earlier days
B["fnac"] = bill(1, "18:14", 7, "AMAN FNAC", (), net=0, ref="SELF")
B["old20"] = bill(20, "12:00", 3, "BIMLA OLD", printed=True)
B["old_bal"] = bill(6, "12:00", 9, "CHAND OWES", net=800, bal=800, printed=True)
B["gone"] = bill(1, "12:00", 1, "DEV GIVEN", printed=True, net=350)
B["y_upi"] = bill(1, "12:10", 2, "EKTA YEST", net=2300, rcpt=((1, 2300, 8),))
B["before"] = bill(30, "12:00", 5, "FATIMA BEFORE")
B["wait2"] = bill(2, "12:00", 6, "GOPAL RUNNING")
B["pay_old"] = bill(5, "12:00", 8, "HEMA PAYS", net=550, bal=550, printed=True)
B["vs"] = bill(1, "15:00", 15, "OMPAL STAFF", net=1000, printed=True, ref="DR D.S. MEHTA")       # Labmate: all paid; 700 is with Vikki
B["vl"] = bill(2, "15:00", 16, "NEENA CENTRE", net=600, bal=600, printed=True, ref="DR D.S. MEHTA")
B["vx"] = bill(2, "15:10", 17, "PREM HELD", net=450, bal=450, printed=True, ref="DR D.S. MEHTA")
B["shoeb"] = bill(2, "13:00", 11, "IRFAN S", ref="DR.SHOEB KHAN")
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
app = Flask("w1418")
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


def save(lab, slip, **kw):
    j = api(dict({"a": "save", "kind": "lab", "day": iso(0), "lab": lab, "slip": slip, "confirm": 1}, **kw))
    assert j.get("ok"), j
    return j["id"]


save(3, 8201, cash=400, upi=600)
save(4, 8202, upi=600)
save(5, 8203, cash=900)
save(9, 8204, cash=250)
save(12, 8205, cash=500)
S_WAIT = save(13, 8044, cash=2250)
S_DTH = api({"a": "save", "kind": "dth_ipd", "day": iso(0), "lab": 14, "ipd": 3456, "confirm": 1})["id"]
PAYS = [api({"a": "pay", "bk": B["part"], "cash": "300", "from": "Patient"}), api({"a": "pay", "bk": B["twice"], "cash": "250", "from": "Patient"}),
        api({"a": "pay", "bk": B["pay_old"], "cash": "350", "upi": "200", "from": "Patient"})]
S_ST = api({"a": "save", "kind": "lab", "day": iso(1), "lab": 15, "slip": 7911, "cash": 300, "balance": 700, "confirm": 1})["id"]
GIVEN = [api({"a": "handover", "sid": S_ST, "to": "Vikki"}), api({"a": "handover", "bk": B["vl"], "to": "Vikki"}), api({"a": "handover", "bk": B["vx"], "to": "Vikki"})]
_s, REP0 = get("shivani", "r/reports")
_s, BAL0 = get("shivani", "r/balance")
_s, VIK0 = get("vikky", "c?t=h")
LUMP = api({"a": "staff_paid", "staff": "Vikki", "amount": 500})
OVER = api({"a": "staff_paid", "staff": "Vikki", "sid": S_ST, "cash": 900})
DEP = [api({"a": "pay", "bk": "s:%d" % S_ST, "cash": "300", "upi": "200", "from": "Vikki", "src": "rec"}),
       api({"a": "bal_take_many", "staff": "Vikki", "bks": [B["vl"]]})]
api({"a": "handover", "bk": B["gone"], "to": "मरीज़"})
_s, ST = get("shivani", "statement")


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


def M1():
    r, m = row("ASHOK KUMAR (1234)"), money(ST)
    old = text(ST)
    return r and r[6] == "150" and r[7] == "–" and "Cash received ₹ 0" not in old and m["TOTAL — match the drawer"][0] > 0, (r, m, old[:300])


def M2():
    r = row("BEENA")
    return r and r[6] == "–" and r[7] == "1,365", r


def M3():
    r, d, m = row("Slip 8044"), row("IPD 3456"), money(ST)
    return (r and r[0] == "13" and r[6] == "2,250" and r[7] == "–" and "NOT IN LABMATE YET" in r[-1] and d and d[6] == "–" and
            "IPD PAID" in d[-1] and m.get("Patients not in Labmate yet (2)") == (2250.0, 0.0, 2250.0)), (r, d, m)


def M4():
    m, t = money(ST), text(ST.split("BALANCES RECEIVED ON THIS DAY", 1)[-1])
    return (all(p.get("ok") for p in PAYS) and all(x.get("ok") for x in DEP) and m.get("Balances received (6)") == (1800.0, 600.0, 2400.0) and "HEMA PAYS" in t and "FAROOQ ALI" in t and "KIRAN LATE" in t
            and "Deposited" not in t and row("FAROOQ")[8] == ""), (PAYS, DEP, m, t[:400])


def M5():
    sp, mo, ow, am = row("CHETAN"), row("DEEPA"), row("ESHA"), row("LATA")
    return (sp[6:8] == ["400", "600"] and "CHECK" not in sp[-1] and mo[6:8] == ["–", "600"] and "CHECK" in mo[-1] and
            "reception UPI 600 · Labmate cash 600" in mo[-1] and ow[6:9] == ["900", "–", ""] and "CHECK" in ow[-1] and
            am[6] == "650" and "reception cash 500 · Labmate cash 650 (counted)" in am[-1] and re.search(r"To check 4\b", text(ST))), (sp, mo, ow, am)


def M6():
    r = row("INDU")
    return r[6] == "–" and r[8] == "" and "CHECK" in r[-1] and text(ST).count("INDU TWICE") == 2, r


def M7():
    m, rs = money(ST), lines(ST)
    n = lambda x: 0.0 if x == "–" else float(x.replace(",", ""))          # noqa: E731
    cash = sum(n(r[6]) for r in rs.values())
    upi = sum(n(r[7]) for r in rs.values())
    tot = m["TOTAL — match the drawer"]
    by = [v for k, v in m.items() if not k.startswith("TOTAL")]
    a = [sum(v[i] for v in by) for i in (0, 1, 2)]
    # by hand: cash 150+400+900+400+650+2250 patients . 900 balances . 900 by staff ; UPI 1365+600+600+2000 . 400 . 200
    return (cash, upi) == (4750.0, 4565.0) and tot == (6550.0, 5165.0, 11715.0) and a == list(tot), (cash, upi, tot, a)


def M8():
    q = row("JAI CHEQUE")
    t = text(ST.split("BALANCES RECEIVED ON THIS DAY", 1)[-1])
    _s, o = get("shivani", "statement?d=" + iso(3))
    k = row("KIRAN", o)
    import lab_journey_web as W
    return (q[6:8] == ["–", "2,000"] and "KIRAN LATE Dr Arora 1,000 200 – 200 0" in t and k[6:8] == ["500", "300"] and
            W._is_cash("1") and not W._is_cash("8") and not W._is_cash("7")), (q, k, t[:300])


def M9():
    g, h, tt = row("GEETA"), row("HARI"), text(ST)
    return (g[6:10] == ["–", "–", "", "400"] and "AYUSHMAN IPD 3407" in g[-1] and h[9] == "450" and "DTH OPD R-1199" in h[-1] and
            "SUGAR X" not in tt and re.search(r"Patients 13\b", tt)), (g, h)


def M10():
    """his 16:35: the word 'balance' stands only where a patient owes or has paid one"""
    t = text(ST).replace("BALANCES RECEIVED ON THIS DAY", "").replace("Balances received (6)", "")
    _s, o = get("shivani", "statement?d=" + iso(20))
    _s, k = get("shivani", "statement?d=" + iso(6))
    return "balance" not in t.lower().replace("bal was", "") and "balance" not in text(o).lower() and row("CHAND", k)[8] == "800" and \
        text(k).count("Balance") == 2, (re.findall(r"(?i).{30}balance.{20}", t), re.findall(r"(?i).{30}balance.{20}", text(o)), text(k)[:600])


def M11():
    """his 16:36: a sample or a question still to be done is 'pending', never 'balance' (the lab's morning list, its home)"""
    _s, h = get("sukhveer", "subah")
    _s2, o = get("sukhveer", "subah?batch=ipd")
    with open(os.path.join(TO, "staff_home.py"), encoding="utf-8") as fh:
        code = fh.read().split('"""', 2)[2]
    return _s == _s2 == 200 and "Balance" not in text(h) + text(o) and "पेंडिंग" in text(h) and "alance" not in code and \
        "'Pehle se pending · '" in code and "/print pending|not printed/i" in code, (_s, _s2, text(h)[:200], len(re.findall("alance", code)))


def D1():
    """his 16:51: what a staff member holds stands patient by patient on both pages; a sum with no patient is refused"""
    ok = all(g.get("ok") for g in GIVEN)
    for h in (REP0, BAL0):
        t = text(h)
        ok = ok and "Vikki से लेना है · ₹1,750" in t and "जमा ₹" not in h
        for nm, no, d in (("OMPAL STAFF", 15, 700), ("NEENA CENTRE", 16, 600), ("PREM HELD", 17, 450)):
            ok = ok and re.search(r"%s Balance ₹%d Lab No\. %d · \d+ \w+ · Dr D\.?S\.? Mehta · Bill ₹" % (nm, d, no), t)
    return ok and not LUMP.get("ok") and not OVER.get("ok"), (GIVEN, LUMP, OVER, text(REP0)[-900:])


def D2():
    t = text(ST.split("BALANCES RECEIVED ON THIS DAY", 1)[-1])
    return ("Still due, all days (4) ₹ 2,350" in text(ST) and re.search(r"15 OMPAL STAFF Dr D\.?S\.? Mehta 1,000 700 300 200 200 Vikki \(staff\) Shivani", t) and
            re.search(r"16 NEENA CENTRE Dr D\.?S\.? Mehta 600 600 600 – 0 Vikki \(staff\) Shivani", t)), t[:700]


def D3():
    _s, h = get("bhawna", "payments")
    t = text(h)
    return "OMPAL STAFF" in t and "NEENA CENTRE" in t and t.count("Vikki (staff)") == 2 and "bill ₹1,000" in t, t[:600]


def D4():
    """his own account: whose money he has to bring, and for whom he has deposited; the ledger's line closed with it"""
    _s, h = get("vikky", "c?t=h")
    a, b = text(VIK0), text(h)
    c = J.con()
    n = [r["bkey"] for r in J.ledger(c)["open"]]
    left = sum(x["row"]["due"] for x in J.staff_dues(c))
    c.close()
    todo, done = b.split("रिसेप्शन पर जमा किया", 1)
    return ("₹1,750" in a and all(x in a for x in ("OMPAL STAFF", "NEENA CENTRE", "PREM HELD")) and "₹650" in todo and "OMPAL STAFF" in todo
            and "PREM HELD" in todo and "NEENA" not in todo and "NEENA CENTRE" in done and "OMPAL STAFF" in done and
            B["vl"] not in n and B["vx"] in n and left == 650), (a[:400], b[:500], left)


def D5():
    """money still with the staff is not counted on the bill's day because Labmate says 'paid' -- only on the day it comes"""
    _s, o = get("shivani", "statement?d=" + iso(1))
    r = row("OMPAL", o)
    return r[6] == "300" and r[8] == "700" and "still to come" in r[-1], r


def R1():
    s, h = get("shivani", "r")
    t = text(h)
    old = h.split("id='pichhle'", 1)[-1].split("आज ·", 1)[0]
    i = h.find("AMAN FNAC")
    return s == 200 and i > 0 and "AMAN FNAC" in old and "लैब में · दिन 2" in text(old) and re.search(r"पुरानी रिपोर्ट — रिसेप्शन पर \d+ · अभी नहीं आईं \d+", t) \
        and h.find("href='#pichhle'") < h.find("id='lab'") < h.find("id='pichhle'") < h.find("आज ·"), (s, i, t[:300])


def R2():
    _s, h = get("shivani", "r")
    _s, g = get("shivani", "r/reports")
    return "BIMLA OLD" in h and "BIMLA OLD" in g and "छपी — लैब से लेनी है" in text(h), ("BIMLA OLD" in h, "BIMLA OLD" in g)


def R3():
    """the FNAC made outside Labmate: given from the Reports page by its own button, and gone from both pages"""
    _s, g = get("shivani", "r/reports")
    sec = g.split("id='purani'", 1)[-1].split("id='dhoondo'")[0]             # S1421: first 'रिपोर्ट आ गई', then 'दी ✓'
    came = B["fnac"] in H.unescape(sec) and api({"a": "back", "bk": B["fnac"]}).get("ok")
    g = get("shivani", "r/reports")[1]
    sec = g.split("id='purani'", 1)[-1] if came else ""
    m = re.search(r'onclick="(give\([^"]*%s[^"]*)"' % re.escape(B["fnac"].split("|")[1]), sec)
    gid = re.search(r"give\(this,'(\w+)'", H.unescape(m.group(1))).group(1) if m else ""
    one = len(re.findall(r"data-g='%s'" % gid, g))
    j = api({"a": "handover", "bk": B["fnac"], "to": "मरीज़"})
    _s, h2 = get("shivani", "r")
    _s, g2 = get("shivani", "r/reports")
    ids = re.findall(r"id='(g\d+)o'", g)
    return bool(m) and one >= 1 and len(ids) == len(set(ids)) and j.get("ok") and "AMAN FNAC" not in h2 + g2, (bool(m), one, j, ids)


def R4():
    _s, h = get("shivani", "r")
    _s, g = get("shivani", "r/reports")
    return not [n for n in ("DEV GIVEN", "FATIMA BEFORE") if n in h + g] and "GOPAL RUNNING" in h and "GOPAL RUNNING" in g, text(h)[:400]


def R5():
    WHO["user"] = "shivani"
    j = cl.get("/finance/lab/api/reception_card").get_json()
    c = J.con()
    import lab_journey_web as W
    a, b = len(W._to_give(c)), len(W._with_us(c))
    c.close()
    return j["reports_waiting"] == a and j.get("earlier_open") == b and b >= 7, (j, a, b)


def R6():
    _s, h = get("shivani", "r")
    _s, k = get("ranjit", "pending")
    return "<b>Slip 8044</b>" in h and "Labmate में अभी नहीं" in h and "<b>—</b>" not in h + k and not re.search(r"class='kl[^']*'> ?·", k), (
        re.findall(r"class='kl[^']*'> ?·.{0,60}", k)[:2],)


def R7():
    j = api({"a": "handover", "bk": B["old_bal"], "to": "मरीज़"})
    _s, h = get("shivani", "r")
    return not j.get("ok") and "CHAND OWES" in h, j


def H1():
    WHO["user"] = "bhawna"
    j = cl.get("/finance/lab/api/bhawna_home").get_json()
    _s, o = get("bhawna", "statement?d=" + iso(1))
    m = money(o)
    n = sum(m[k][2] for k in m if k.startswith("Patients"))
    return j["money"]["total_p"] == int(n * 100) == 295000 and j["money"]["matches"] is False, (j["money"], m)


def L1():
    body = re.sub(r"(?s)<style\b.*?</style>", "", ST)
    bal = [t for t in ("div", "table", "tbody", "tr", "td", "th", "span", "b") if len(re.findall(r"<%s[\s>]" % t, body)) != body.count("</%s>" % t)]
    bad = []
    node = shutil.which("node")
    codes = []
    for p in ("r", "r/reports", "r?k=dth", "r?din=kal"):
        _s, h = get("shivani", p)
        if _s != 200 or re.sub(r"(?s)<script\b.*?</script>", "", h).count("<div") != re.sub(r"(?s)<script\b.*?</script>", "", h).count("</div>"):
            bad.append((p, _s, "div"))
        codes += [H.unescape(x) for x in re.findall(r'\son[a-z]+="(.*?)"', h)] + re.findall(r"(?s)<script>(.*?)</script>", h)
    if node:
        src = "let c=JSON.parse(require('fs').readFileSync(0,'utf8')),b=[];for(const x of c){try{new Function(x)}catch(e){b.push(x.slice(0,80))}}console.log(JSON.stringify(b))"
        bad += json.loads(subprocess.run([node, "-e", src], input=json.dumps(codes), capture_output=True, text=True, timeout=60).stdout or '["node"]')
    return not bal and not bad and "thead{display:table-header-group}" in ST and "size:A4" in ST and len(codes) > 40, (bal, bad, len(codes))


def L2():
    return LK.doc("DR.SHOEB KHAN") == "Dr Shoeb Khan" and LK.doc("DR ARORA, M.D.") == "Dr Arora" and LK.doc("DRISHTI RAO") == "Dr Drishti Rao", (
        LK.doc("DR.SHOEB KHAN"), LK.doc("DRISHTI RAO"))


def L3():
    return lm_md5() == MD0 and not [k for k in vars(lab_door) if k.endswith("_FAILED") and vars(lab_door)[k]], "changed or not mounted"


for nm, fn in (("M1", M1), ("M2", M2), ("M3", M3), ("M4", M4), ("M5", M5), ("M6", M6), ("M7", M7), ("M8", M8), ("M9", M9), ("M10", M10), ("M11", M11),
               ("D1", D1), ("D2", D2), ("D3", D3), ("D4", D4), ("D5", D5), ("R1", R1), ("R2", R2), ("R3", R3), ("R4", R4), ("R5", R5), ("R6", R6), ("R7", R7), ("H1", H1), ("L1", L1), ("L2", L2), ("L3", L3)):
    safe(nm, fn)
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
