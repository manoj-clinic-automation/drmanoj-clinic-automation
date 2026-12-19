#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1443.py -- S1443_BHAWNA_SAMPLES (NK Pathology, session 732, 18-Dec-2026): Dr Bhawna's home and her samples pages, through the real
Flask mounts (lab_door, bhawna_home) on MADE-UP databases (the scaffold of walk_s1418).
  python3 -B walk_s1443.py <to/ folder> <the other live lab files, bhawna_home's too> <home_frame.py>  -> 'WALK n/m' last. W1443_OUT=<folder>: the pages."""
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
OUT = os.environ.get("W1443_OUT")
TMP = tempfile.mkdtemp(prefix="w1443_")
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
app = Flask("w1443")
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


PK = lambda k, u="manoj": get(u, "b/patient?k=" + B[k])                  # noqa: E731
SAM = get("manoj", "b")[1]
CD = cards(SAM)


def S1():
    box = dict((b, int(a)) for a, b in re.findall(r"<b>(\d+)</b><span>([A-Z][\w ]+)</span></button>", SAM))
    return len(CD) == 12 and sum(box.values()) == 12 and box == {"In lab": 4, "Readings": 3, "Printed": 1, "Reception": 2, "Given": 2}, (box, CD)


def S2():
    want = {"1": "given", "2": "given", "3": "rec", "4": "rec", "5": "print", "6": "read", "7": "read", "8": "read", "9": "lab", "10": "lab", "11": "lab", "12": "lab"}
    return {k: v[0] for k, v in CD.items()} == want, CD


def S3():
    return (all(x in CD["8"][1] for x in ("Critical", "₹450", "all in")) and CD["8"][2] and "Urgent" in CD["9"][1] and "Due ₹750" in CD["9"][1] and CD["9"][2] and
            "Agilus" in CD["6"][1] and "3 not sent" in CD["6"][1] and "FSH, LH, PRL, E2" in CD["6"][1] and "CBC · Dr Arora by 5:20 pm" in CD["7"][1] and not CD["7"][2] and "DTH" in CD["10"][1] and
            "since 3:55 pm" in CD["5"][1] and "PS" not in CD["5"][1] and "Not in Labmate yet" in CD["11"][1] and "Slip 8211" in CD["11"][1]), CD


def S4():
    return "PS no" in CD["3"][1] and re.search(r"PS Due ₹300", CD["4"][1]) and re.search(r" PS ₹400", CD["1"][1]) and "3:30 pm" in CD["2"][1] and "CBC · Dr Arora" in CD["1"][1] and \
        "Rakesh Verma" in CD["1"][1] and "4447" not in CD["1"][1] and "<script>alert" not in SAM.lower(), CD


def S5():
    """the order: the red ones first, the given ones last"""
    k = [x.split(" · ")[0] for x in re.findall(r"<span class='cpa'><b>(.*?)</b>", SAM)]
    return k[:2] in (["9", "8"], ["8", "9"]) and k[-2:] == ["2", "1"] and k[-5] == "5", k


def counts():
    c = sqlite3.connect(os.environ["LAB_DB"])
    r = [c.execute("SELECT COUNT(*), MAX(id) FROM lab_event").fetchone(), c.execute("SELECT COUNT(*), MAX(at) FROM lab_match").fetchone()]
    c.close()
    return r


def S6():
    """an earlier day, an old report: only read, nothing written"""
    x = sqlite3.connect(os.environ["LAB_DB"])                              # a sample of yesterday the matcher never saw: her page leaves it so
    sid = x.execute("INSERT INTO lab_sample (machine, day, series, lab_no, kind, slip_no, cash, upi, balance, who, at) VALUES ('AUTO',?,'d',3,'lab',8100,100,0,0,'shivani',?)", (iso(1), iso(1) + " 12:10:00")).lastrowid
    x.commit()
    a = counts()
    s, h = get("manoj", "b?d=" + iso(1))
    s2, p = PK("orec")
    seen = x.execute("SELECT COUNT(*) FROM lab_match WHERE sample_id=?", (sid,)).fetchone()[0]
    x.execute("DELETE FROM lab_sample WHERE id=?", (sid,))
    x.commit()
    x.close()
    return not seen and s == s2 == 200 and counts() == a and sorted(cards(h)) == ["2", "3"] and "Next day" in h and "Next day" not in SAM and get("manoj", "b?d=xx")[0] == 200, (a, counts(), cards(h))


def P1():
    s, h = PK("rec")
    t = text(h)
    a, b, n = (t.find(x) for x in ("Out of range · 5", "Widal Positive Negative", "In range · 4"))
    return (s == 200 and 0 < a < b < n and re.search(r"Hb 10\.2 ↓ 13–17", t) and re.search(r"Urea 52 ↑ 15–40", t) and re.search(r"Uric acid 8\.1 ↑", t) and re.search(r"Cholesterol 250 ↑ Up to 200", t) and
            "Not compared" not in t and "Anti HCV Non reactive" in t[n:] and "hello" not in t), t[:900]


def P7():
    """a critical value with no range printed on the report is still among the red ones"""
    import lab_bhawna_pages as BP
    c = J.con()
    c.execute("UPDATE lm_results SET nfrom='', nto='' WHERE refno=?", (B["crit"].split("|")[1],))
    r = BP.readings(c, {"bill": {"source": "labpc", "refno": B["crit"].split("|")[1]}})
    c.rollback()
    c.close()
    return len(r["out"]) == 1 and r["out"][0][3] == "high" and r["out"][0][4] and not r["nc"], r


def P2():
    h = PK("some")[1]
    t = text(h)
    return "Still to come · 1 Platelets" in t and "Not in yet" not in t and "<script>alert" not in h and "<Script>" not in h and "readings coming in" in t, t[:500]


def P3():
    a, b, c = text(PK("given")[1]), text(PK("rec")[1]), text(PK("some")[1])
    return "PS Yes" in a and "PS No" in b and "PS" not in c.replace("UPSC", "") and "Given to the patient" in a and "At reception since 4:05 pm" in b and "₹1,050 Paid ₹1,050 Cash" in b and "Mark as signed (optional)" in b \
        and "Mark as signed" not in c and "Balance ₹300" in text(PK("recdue")[1]), (a[:300], b[:300])


def P4():
    WHO["user"] = "manoj"
    j = cl.post("/finance/lab/report/api", json={"a": "fix", "k": B["rec"], "note": "repeat the Hb"}).get_json()
    lab, me = text(get("ranjit", "pending")[1]), text(PK("rec")[1])
    return j.get("ok") and "repeat the Hb" in lab and "MOHD ASIF" in lab and "repeat the Hb · the lab has not corrected it yet" in me and "Sent back to the lab: repeat the Hb" in me, (j, me[-600:])


def P5():
    j = tap("signed", "manoj", "rec")
    return j.get("ok") and re.search(r"Signed, \d+ \w+, 4:05 pm", text(PK("rec")[1])) and "Marked as signed · Dr Manoj" in text(PK("rec")[1]) and "Given to reception, PS No · Ranjit" in text(PK("rec")[1]), text(PK("rec")[1])[-400:]


def P6():
    return get("manoj", "b/patient?k=labpc|999")[0] == 404 and get("manoj", "b/patient?k=x")[0] == 404 and get("manoj", "b/patient")[0] == 404 and \
        get("manoj", "b/patient?s=%d" % [r for r in sqlite3.connect(os.environ["LAB_DB"]).execute("SELECT id FROM lab_sample WHERE lab_no='11'")][0][0])[0] == 200, ""


def Y1():
    """the critical value waits for her; her approval through the door takes it off"""
    api({"a": "on"}, u="manoj")
    t = text(get("manoj", "b/you")[1])
    WHO["user"] = "manoj"
    m = re.search(r"id:(&quot;|\")(labpc\|[^&\"]+)", H.unescape(get("manoj", "b/you")[1]))
    j = cl.post("/finance/lab/api/bhawna_called", json={"id": m.group(2)}).get_json() if m else {}
    t2 = text(get("manoj", "b/you")[1])
    return "Critical value · 1" in t and "Geeta Sharma" in t and "6.9 ↑" in t and "normal 3.5–5.1" in t and j.get("ok") and "Critical value · 0" in t2, (t[:400], m and m.group(2), j)


def Y2():
    t = text(get("manoj", "b/you")[1])
    return "Reports you write · 1" in t and "Shabana Begum" in t and "Report ready" in t and "Expected day" in t, t[:600]


def O1():
    p, r = cards(get("manoj", "b/pending")[1]), cards(get("manoj", "b/reception")[1].split("Earlier days", 1)[-1])        # S1461: today's stand above them
    c = J.con()
    import lab_journey_web as W
    n = len(W._with_us(c))
    c.close()
    return len(p) + len(r) == n == 4 and "With you" in p["10"][1] and "not sent" in p["7"][1] and "printed, in the lab" in p["2"][1] and "Due ₹600" in r["1"][1] and "PS" in r["1"][1], (p, r, n)


def O2():
    f = lambda q: cards(raw("manoj", "/finance/lab/b/reception", "post", data={"q": q})[1].split("id='found'", 1)[-1])      # noqa: E731
    d = D0 - dt.timedelta(days=1)
    no = raw("manoj", "/finance/lab/b/reception", "post", data={"q": "zz%"})[1]
    return list(f("ganga")) == ["3"] and list(f("%d %s 3" % (d.day, J.MONTHS[d.month - 1]))) == ["3"] and list(f("%02d-%02d 3" % (d.day, d.month))) == ["3"] and not f("SUGAR X") and \
        "at least three letters" in no and "not a date" in raw("manoj", "/finance/lab/b/reception", "post", data={"q": "31 Feb 3"})[1], (f("ganga"), f("31-12 3"))


def Q1():
    """one tap, one PS; printed again and handed again: a second one"""
    _s, h = get("manoj", "b/ps")
    t = text(h)
    c = sqlite3.connect(os.environ["LAB_DB"])
    c.execute("INSERT INTO lm_activity (source, id, at, act, refno) VALUES ('labpc', 9001, ?, 'P', ?)", (iso(0) + " 16:20:00", B["orec"].split("|")[1]))
    n0 = c.execute("SELECT COUNT(*) FROM lab_ps WHERE kind='used'").fetchone()[0]
    c.commit()
    tap("lab_handed", "ranjit", "orec", "ps")
    n1 = c.execute("SELECT COUNT(*) FROM lab_ps WHERE kind='used'").fetchone()[0]
    c.execute("DELETE FROM lm_activity WHERE id=9001")
    c.commit()
    c.close()
    return TWICE[0].get("ok") and TWICE[1] == 1 and (n0, n1) == (4, 5) and "PSNK" in t and "PSDTH" in t and "PSNK used today · 4" in t and "Spoilt, to approve · 1" in t and "Paper jam" in t, (TWICE, n0, n1, t[:500])


def Q2():
    j = api({"a": "ps", "k": "issue", "place": "lab", "qty": "50"}, u="manoj")
    t = text(get("manoj", "b/ps")[1])
    return j.get("ok") and "44 left" in t and "Every report the DTH lab prints counts as one" in t and api({"a": "ps", "k": "issue", "place": "lab", "qty": "0"}, u="manoj").get("error") == "How many PS?", (j, t[:400])


def W1():
    """the switch: off = her desk of before; only he turns it on"""
    api_ = lambda u, a: raw(u, "/finance/lab/b/api", "post", json={"a": a})[0]      # noqa: E731
    old = raw("bhawna", "/finance/mine")[1]
    his = raw("manoj", "/finance/mine")[1]
    no = api_("bhawna", "on"), api_("shivani", "on"), raw("bhawna", "/finance/lab/b/api/home")[0]
    v0 = jget("bhawna", "/finance/mine/api").get("version", "")
    on = api_("manoj", "on")
    new, v1, pg, sh = raw("bhawna", "/finance/mine")[1], jget("bhawna", "/finance/mine/api").get("version", ""), get("bhawna", "b")[0], get("shivani", "b")[0]
    return (OLD_OFF == [302, 403, 200] and "to sign" in old and "Samples and reports" not in old and "Only you see this" in his and "Samples and reports" in his and no == (403, 403, 403) and on == 200
            and "Samples and reports" in new and "Only you see this" not in new and "Dr Bhawna uses these" not in new and v1 == v0 + "+S1443" and "/* %s */" % v1 in new and pg == 200 and sh == 403
            and "to sign" in raw("manoj", "/finance/mine?old=1")[1]), (OLD_OFF, no, on, v0, v1, pg, sh)


def H1():
    c0 = jget("bhawna", "/finance/lab/b/api/home")["cash"]
    p = api({"a": "pay", "bk": B["orec"], "from": "Patient", "cash": 100, "upi": 0}, u="bhawna")          # an old balance, taken today
    j = jget("bhawna", "/finance/lab/b/api/home")
    if j["cash"] != c0 + 100:
        return False, (c0, j["cash"], p)
    m = money(get("bhawna", "statement")[1])["TOTAL — match the drawer"]
    r = [text(x) for x in re.findall(r">(Today|Pending|Reception|You) (\d+)<", get("bhawna", "b")[1]) for x in x]
    return (j["ok"] and j["samples"] == 12 == j["printed"] + j["to_print"] and j["printed"] == 5 and (j["cash"], j["upi"]) == m[:2] and j["pending"] + j["reception"] == 4 and r[1::2] == [
        str(j[k] + (2 if k == "reception" else 0)) for k in ("samples", "pending", "reception", "you")] and j["write"] == 1 and j["changes"] is not None and j["dth"] is not None and j["sugar"]["today"]["lab"] == 1), (j, m, r)


def T1():
    """the statement's PS line: hers and his, in the new words; not on reception's copy"""
    a, b = text(get("bhawna", "statement")[1]), text(get("shivani", "statement")[1])
    return "PS used PSNK" in a and "PSDTH" in a and "PS used" not in b and "PSNK" not in b and "Sugar tests Lab PC 1" in a and "Sugar tests Lab PC 1" in b and \
        a.split("PS used")[0].replace("Dr Bhawna", "").split("Labmate up to")[1] == b.split("Sugar tests")[0].replace("Dr Bhawna", "").split("Labmate up to")[1], (a[-400:], b[-300:])


PAGES = ("b", "b?d=" + iso(1), "b/you", "b/pending", "b/reception", "b/ps", "b/patient?k=" + B["rec"], "b/patient?k=" + B["crit"], "b/patient?k=" + B["pap"], "b/patient?k=" + B["given"], "desk/ps")


def L1():
    """every page opens for her, its tags close, its code compiles, no Hindi, never the word 'sheet'"""
    bad, codes = [], []
    for p in PAGES:
        s, h = get("bhawna", p)
        x = re.sub(r"(?s)<(script|style)\b.*?</\1>", "", h)
        if s != 200 or [t for t in ("div", "span", "a", "b", "button", "details") if len(re.findall(r"<%s[\s>]" % t, x)) != x.count("</%s>" % t)]:
            bad.append((p, s))
        if re.search("[\u0900-\u097f]", text(h)) or "sheet" in text(h).lower():
            bad.append((p, re.findall("[\u0900-\u097f]+|.{20}sheet.{10}", text(h))[:3]))
        codes += [H.unescape(x) for x in re.findall(r'\son[a-z]+="(.*?)"', h)] + [H.unescape(x) for x in re.findall(r"\son[a-z]+='(.*?)'", x)] + re.findall(r"(?s)<script>(.*?)</script>", h)
    for who in ("bhawna", "manoj"):
        h = raw(who, "/finance/mine")[1]
        codes += re.findall(r"(?s)<script>(.*?)</script>", h) + [H.unescape(x) for x in re.findall(r'\son[a-z]+="(.*?)"', h)]
        bad += [("home", x) for x in re.findall(r"__[A-Z]+__", h)]
    node = shutil.which("node")
    if node:
        src = "let c=JSON.parse(require('fs').readFileSync(0,'utf8')),b=[];for(const x of c){try{new Function(x)}catch(e){b.push(x.slice(0,80))}}console.log(JSON.stringify(b))"
        bad += json.loads(subprocess.run([node, "-e", src], input=json.dumps(codes), capture_output=True, text=True, timeout=60).stdout or '["node"]')
    return not bad and len(codes) > 40, (bad, len(codes))


def L2():
    return lm_md5() == MD0 and not [k for k in vars(lab_door) if k.endswith("_FAILED") and vars(lab_door)[k]], [(k, vars(lab_door)[k]) for k in vars(lab_door) if k.endswith("_FAILED")]


def L3():
    out = []
    for p in PAGES + ("b/api/home",):
        t = time.time()
        get("bhawna", p)
        out.append((round(time.time() - t, 2), p[:14]))
    return max(out)[0] < 0.5, sorted(out)[-3:]


def V1():
    """our class names meet none of the shell's (S732: '.c1' was a white circle there, and the names on the cards could not be seen)"""
    import lab_bhawna_pages as BP
    import lab_journey_web as W
    mine = set(re.findall(r"\.([a-z][\w-]*)", BP.CSS)) - set(("wrap", "kbt", "on", "no", "am", "gr", "rd"))      # these are meant: the shell's own
    return not mine & set(re.findall(r"\.([a-z][\w-]*)", LS.CSS + LK.THEME + W.CSS)), sorted(mine & set(re.findall(r"\.([a-z][\w-]*)", LS.CSS + LK.THEME + W.CSS)))


if OUT:
    for x_, p_ in (("you1", "b/you"), ("crit1", "b/patient?k=" + B["crit"])):
        with open(os.path.join(OUT, x_ + ".html"), "w", encoding="utf-8") as fh:
            fh.write(get("manoj", p_)[1])
    for p in PAGES + ("b/you",):
        get("bhawna", p)
    for who in ("manoj", "bhawna"):
        with open(os.path.join(OUT, "home_%s.html" % who), "w", encoding="utf-8") as fh:
            fh.write(raw(who, "/finance/mine")[1])
for nm in ("S1", "S2", "S3", "S4", "S5", "S6", "P1", "P2", "P3", "P4", "P5", "P6", "P7", "W1", "Y2", "O1", "O2", "H1", "T1", "Q1", "Q2", "Y1", "L1", "L2", "L3", "V1"):
    safe(nm, globals()[nm])
if OUT:
    with open(os.path.join(OUT, "home.json"), "w", encoding="utf-8") as fh:
        json.dump(jget("bhawna", "/finance/lab/b/api/home"), fh)
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
