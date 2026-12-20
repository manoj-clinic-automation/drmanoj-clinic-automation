#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1485.py <to> <live> <home_frame.py> <portal.py> -- S1485_LAB_CORRECT_LABMATE on made-up databases: what Labmate has otherwise than reception, on the lab's page until it is right."""
import datetime as dt
import hashlib
import html as H
import io
import json
import os
import re
import sqlite3
import sys
import tempfile
import time
import zipfile

KDIR = os.path.dirname(os.path.abspath(__file__))
TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
OUT = os.environ.get("W1452_OUT")
TMP = tempfile.mkdtemp(prefix="w1474_")
os.makedirs(os.path.join(TMP, "dth"))
os.environ.update(HOME_FRAME=os.path.abspath(sys.argv[3]), CONSOLE_ATT_DIR=TMP, S1321_OFF=os.path.join(TMP, "no1321"), LAB_HOME=TMP, LAB_DB=os.path.join(TMP, "lab.db"), LAB_DTH_DB=os.path.join(TMP, "dth", "lab.db"),
                  LAB_KEYS=os.path.join(TMP, "none"), FIN_DB=os.path.join(TMP, "finance.db"), LAB_MASTERS_SRC=KDIR + "/made/masters_sources.json", LAB_PUSH_STUB=os.path.join(TMP, "p.jsonl"),
                  LAB_BEAT=os.path.join(TMP, "beat.json"), TILE_GRANTS_FILE=os.path.join(TMP, "grants.json"), LAB_STAFF_FRESH="0", LAB_CRIT_EVERY="0")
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
fy = lambda d: "%d-%02d" % ((int(d[:4]), int(d[2:4]) + 1) if int(d[5:7]) >= 4 else (int(d[:4]) - 1, int(d[2:4])))      # noqa: E731
f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [
    ("darpan.owners", "manoj"), ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer"), ("lab.journey.on", "1"), ("lab.collect.on", "1"), ("lab.journey.since", iso(25)), ("lab.journey.lead", "labmate"),
    ("lab.backlog.cut", iso(25)), ("lab.backlog.until", iso(-5)), ("lab.staff.since", iso(12)), ("lab.desk.logins", "bhawna"), ("lab.reception.logins", "shivani,alisha,shavez")])
f.commit()
WHO = {"user": "manoj"}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
sys.modules["finance_app"] = fa
with open(os.path.join(LIVE, "lab_reader.py"), encoding="utf-8") as fh:
    SCHEMA = re.search(r'SCHEMA = """(.*?)"""', fh.read(), re.S).group(1)
L = sqlite3.connect(os.environ["LAB_DB"])
DL = sqlite3.connect(os.environ["LAB_DTH_DB"])
for x in (L, DL):
    x.executescript(SCHEMA)
    have = [r[1] for r in x.execute("PRAGMA table_info(bills)")]
    for col in ("req_no", "clinic_id"):
        if col not in have:
            x.execute("ALTER TABLE bills ADD COLUMN %s TEXT" % col)
    x.executescript("CREATE TABLE IF NOT EXISTS lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));CREATE TABLE IF NOT EXISTS lm_master_meta (k TEXT PRIMARY KEY, v TEXT);")
L.execute("CREATE TABLE admissions (id INTEGER PRIMARY KEY, fy TEXT, scheme TEXT, sno INTEGER, month TEXT, name TEXT, doctor TEXT, doa TEXT, dod TEXT, ipd TEXT, uhid TEXT, amount REAL, paid_month TEXT, source TEXT)")
ROWS = json.load(open(KDIR + "/made/lm_rows.json", encoding="utf-8")) + [["G06S01T03", "FOLLICLE STIMULATING HORMONE", 500, 0], ["G06S01T05", "LUTEINIZING HORMONE", 500, 0], ["G15S01T25", "ULTRASOUND FOLLICULAR STUDY", 800, 0], ["G08S01T88", "ANTI DS DNA OLD", 900, 0]]
J9 = lambda c, nm, ch: json.dumps({"Group": c[:3], "subgroup": c[3:6], "Tgrpcod": c[6:], "Desc": nm, "Charge": str(ch), "Reptday": "0", "booked_code": "", "TestNotInUse": "False"})      # noqa: E731
for i, (cd, nm, ch, _u) in enumerate(ROWS):
    if len(cd) == 9:
        L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (i, J9(cd, nm, ch)))
    elif len(cd) == 6:
        L.execute("INSERT INTO lm_master VALUES ('subgroup',?,?)", (i, json.dumps({"Group": cd[:3], "Tgrpcod": cd[3:], "Desc": nm, "Charge": str(ch)})))
    else:
        L.execute("INSERT INTO lm_master VALUES ('group',?,?)", (i, json.dumps({"Gcode": cd, "Desc": nm, "Charge": str(ch)})))
for i, (cd, nm, ch) in enumerate((("G00S06T01", "A-1 +", 2870), ("G00S06T03", "A", 940), ("G00S06T04", "VD +", 1650), ("G00S06T05", "VDP", 2100), ("G00S06T06", "BHP", 2080), ("G00S06T07", "PP1", 3900),
                                  ("G00S06T08", "PP2", 6300), ("G00S06T09", "PREOPERATIVE PACKAGE", 1850), ("G00S06T12", "COMPLETE BONE HEALTH PANEL", 2950))):
    L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (900 + i, J9(cd, nm, ch)))
    L.execute("INSERT INTO lm_master VALUES ('profile',?,?)", (i, json.dumps({"Sub_code": cd, "Test1": "G01S01T12", "Test2": "G02S01T06"})))
L.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", iso(0) + " 05:00:00"), ("copy", "x"), ("loaded_at", iso(0))])
CBC, UA, CRE, TSH = "G00S01T09", "G02S01T11", "G02S01T10", "G06S02T03"
N, AN = [0], [0]


def bill(k, hm, srl, name, tests=(CBC,), co="1 NKP", net=500, bal=0, req=None, oth=None, ipd=None, ref="DR ARORA, M.D.", receipt=None, printed=None):
    N[0] += 1
    r, d = "2620%04d" % N[0], iso(k)
    L.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, age, sex, refby, company, p_charge, disc, net, receipt, bal, oth_refno, ipd_no, cancelled, raw, asof, req_no) VALUES ('labpc',?,?,?,?,?,'40 Yr.','M',?,?,"
              "?,0,?,?,?,?,?,0,'{}',?,?)", (r, "%s %s:00" % (d, hm) if k < 9 else d, fy(d), str(srl), name, ref, co, net, net, net - bal if receipt is None else receipt, bal, oth, ipd, iso(0) + " 15:07:00", req))
    for t in tests:
        L.execute("INSERT INTO bill_tests VALUES ('labpc',?,?,'',?)", (r, t, d))
    if printed:
        L.execute("INSERT INTO lm_report (source, refno, printed, first_print) VALUES ('labpc',?,'Y',?)", (r, d + " %s:00" % printed))
    return "labpc|" + r


def act(k, hm, key, a, net=0, receipt=0, tests=CBC, disc=0, login="AAR", gone=False):
    AN[0] += 1
    ref = key.split("|")[1] if key else ""
    b = L.execute("SELECT bill_date, srlno FROM bills WHERE refno=?", (ref,)).fetchone() if ref else ("", "")
    L.execute("INSERT INTO lm_activity (source, id, at, login, pc, act, refno, bill_date, srlno, p_charge, disc, net, receipt, bal, booked_test, gone_at) VALUES ('labpc',?,?,?,'LABPC',?,?,?,?,?,?,?,?,0,?,?)",
              (AN[0], iso(k) + " %s:00" % hm, login, a, ref, b[0], b[1], net + disc, disc, net, receipt, tests, iso(0) if gone else None))
    return "row|labpc|%d" % AN[0]


B, K = {}, {}
# today: five bills
B["ok"] = bill(0, "09:00", 1, "RAKESH VERMA", net=400, req="8201", printed="11:00")
B["diff"] = bill(0, "09:30", 2, "SUNITA DEVI", (CRE,), net=200, req="8299")
B["cut"] = bill(0, "10:00", 3, "DINESH YADAV", net=1000, req="8203", printed="12:00")
B["dth"] = bill(0, "10:30", 5, "PHOOL <script>alert(1)</script>", (CRE,), net=200, bal=200, co="DTH AYUSHMAN", oth="IPD-5012", ipd="5012")
B["bulk"] = bill(0, "08:00", 8001, "SUGAR X", (), co="DTH AYUSHMAN", net=0)
act(0, "09:01", B["ok"], "A", 400, 400); act(0, "11:00", B["ok"], "P", 400, 400); act(0, "12:30", B["ok"], "M", 400, 400)
act(0, "09:31", B["diff"], "A", 200, 200, CRE); act(0, "13:00", B["diff"], "M", 300, 200, CRE + "," + UA)
act(0, "10:01", B["cut"], "A", 1400, 1400); act(0, "12:00", B["cut"], "P", 1400, 1400); K["br"] = act(0, "15:02", B["cut"], "BR", 1400, 1400); K["m"] = act(0, "15:02", B["cut"], "M", 1000, 1000)
# yesterday: a receipt cancelled
B["rc"] = bill(1, "10:15", 3, "ANITA RAWAT", net=500, bal=500, req="8190", printed="12:00")
act(1, "10:16", B["rc"], "A", 500, 500); K["rc"] = act(1, "13:26", B["rc"], "RC", 500, 0)
K["gone"] = act(1, "14:00", B["rc"], "M", 500, 0, gone=True).replace("row|", "gone|")
# DTH entries to complete
B["noipd"] = bill(1, "11:00", 7, "OM PRAKASH", (CRE,), net=350, co="DTH AYUSHMAN")
B["noipd2"] = bill(5, "11:00", 8, "RUKMINI", (CRE,), net=250, co="DTH CASHLESS TPA")
B["norc"] = bill(4, "12:00", 9, "JAGDISH", (UA,), net=150, co="DTH OPD")
B["norc2"] = bill(1, "12:00", 10, "ASHA", (UA,), net=150, co="DTH OPD")
B["co"] = bill(2, "12:00", 11, "SALIM", (UA,), net=450, co="1 NKP", oth="IPD-7001", receipt=0, bal=450)
B["co2"] = bill(2, "12:30", 12, "SHABNAM", (UA,), net=300, co="1 NKP", oth="IPD-7002")
B["a1"] = bill(9, "10:00", 4, "KUSUM", (CRE,), net=1000, co="DTH AYUSHMAN", oth="IPD-6001", ipd="6001")
B["a1b"] = bill(3, "10:00", 4, "KUSUM", (UA,), net=1400, co="DTH AYUSHMAN", oth="IPD-6001", ipd="6001")
B["a2"] = bill(2, "10:30", 6, "OM PRAKASH", (CRE,), net=900, co="DTH AYUSHMAN", oth="IPD-6002", ipd="6002")
B["a3"] = bill(10, "10:30", 6, "TARA CHAND", (CRE, "G06S01T03", "G06S01T05"), net=1850, co="DTH CASHLESS TPA", oth="IPD-6003", ipd="6003")
for ipd, cl, first, last, n, net in (("6001", "ayushman", 9, 3, 2, 2400), ("6002", "ayushman", 2, 2, 1, 900), ("6003", "tpa", 10, 10, 1, 1850)):
    L.execute("INSERT INTO admissions_labmate (ipd_no, fy, class, companies, first_bill, last_bill, bills, net_total) VALUES (?,?,?,?,?,?,?,?)", (ipd, fy(iso(first)), cl, "", iso(first), iso(last), n, net))
# S1466: urine as Labmate writes it -- its heading, its three parts and their lines
PN = (("subgroup", "G03S01", "PHYSICAL EXAMINATION", 150), ("subgroup", "G03S02", "CHEMICAL EXAMINATION", 0), ("subgroup", "G03S03", "MICROSCOPIC EXAMINATION", 0), ("subgroup", "G04S01", "PHYSICAL EXAMINATION", 150),
      ("subgroup", "G04S02", "CHEMICAL EXAMINATION", 0), ("subgroup", "G04S03", "MICROSCOPIC EXAMINATION", 0), ("group", "G03", "URINE EXAMINATION REPORT", 150), ("group", "G04", "STOOL EXAMINATION REPORT", 150),
      ("TEST", "G03S01T03", "Colour", 0), ("TEST", "G03S02T02", "Albumin", 100), ("TEST", "G03S02T03", "Sugar", 100), ("TEST", "G03S03T01", "Pus Cells", 0), ("TEST", "G09S01T01", "URINE CULTURE AND SENSITIVITY REPORT", 600))
have_ = set(r[0] for r in ROWS)
for i, (tb, cd, nm, ch) in enumerate(PN):
    if cd not in have_:
        L.execute("INSERT INTO lm_master VALUES (?,?,?)", (tb, 2000 + i, J9(cd, nm, ch) if tb == "TEST" else json.dumps({"Group": cd[:3], "Tgrpcod": cd[3:], "Desc": nm, "Charge": str(ch)}) if tb == "subgroup" else json.dumps({"Gcode": cd, "Desc": nm, "Charge": str(ch)})))
UR = ("G03", "G03S01", "G03S01T03", "G03S02", "G03S02T02", "G03S02T03", "G03S03", "G03S03T01", "G99S01T01")
B["ur"] = bill(0, "11:00", 21, "GEETA RANI", UR, net=150, printed="12:30")
B["uc"] = bill(1, "11:00", 22, "MADE UP URMILA", (CBC,) + UR + ("G09", "G09S01T01"), net=1300, bal=950, printed="13:30")
B["st"] = bill(0, "11:05", 23, "HARI OM", ("G04", "G04S01", "G04S02", "G04S03"), net=150)
B["su"] = bill(0, "11:06", 24, "LALTA PRASAD", ("G03", "G03S02", "G03S02T03"), net=100)
B["up"] = bill(0, "11:07", 25, "KAMLA", ("G03", "G03S05T01"), net=130)
B["ip"] = bill(2, "10:40", 26, "KUSUM", UR, net=150, co="DTH AYUSHMAN", oth="IPD-6001", ipd="6001")
act(0, "11:01", B["ur"], "A", 150, 150, "UR/M|C|M"); act(0, "13:05", B["ur"], "M", 700, 150, "UR/M|C|M|URIC ACID")
# S1469
have2 = set(r[0] for r in ROWS)
for i, (cd, nm, ch) in enumerate((("G01S03T18", "GLYCOSYLATED HAEMOGLOBIN (HBA1c)", 600), ("G02S01T13", "TOTAL BILIRUBIN", 200), ("G02S01T14", "Direct Bilirubin", 0), ("G02S01T15", "Indirect Bilirubin", 0), ("G05S01T27", "PAP SMEAR REPORT", 1000))):
    if cd not in have2:
        L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (2100 + i, J9(cd, nm, ch)))
BI = ("G02S01T13", "G02S01T14", "G02S01T15")
B["hb"] = bill(0, "11:10", 31, "MANJU DEVI", ("G01S03T18",) + BI, net=800, printed="12:40")
B["tb"] = bill(0, "11:11", 32, "BHOLA NATH", ("G02S01T13",), net=200)
B["pap"] = bill(0, "11:12", 33, "MADE UP LALITA", ("G05S01T27",), net=1100)
B["pc"] = bill(0, "11:13", 34, "MADE UP SAROJ", (CBC, "G05S01T27"), net=1550)
B["ih"] = bill(2, "10:41", 35, "KUSUM", ("G01S03T18",) + BI, net=800, co="DTH AYUSHMAN", oth="IPD-6001", ipd="6001")
act(0, "11:10", B["hb"], "A", 800, 800, "GLYCOSYLATED HAEMOGLOBIN (HBA1c)|TOTAL BILIRUBIN")
# S1470: a package of NK's own in Labmate at another rate
L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (2200, J9("G00S05T15", "SCREEN 4", 3450)))
L.execute("INSERT INTO lm_master VALUES ('profile',?,?)", (2200, json.dumps({"Sub_code": "G00S05T15", "Test1": "G01S01T12"})))
# S1473: Labmate's packages as its own copy of 17-Dec-2026 holds them (codes of tests, no patient)
for cd, nm, ch in (("G06S02T04", "FREE THYROXINE(FT4)", 440), ("G06S02T02", "T 4 (Thyroxin)", 0), ("G02S02T40", "S.VIT.B12", 0), ("G00S05T16", "SCREEN 4", 2450), ("G00S05T17", "SCREEN 2", 1950), ("G00S05T18", "SCREEN 1", 1450), ("G00S05T20", "ESSENTIAL 1", 300)):
    if cd not in have2 and cd not in have_:
        L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (2300 + int(cd[-2:]) + (100 if cd[:3] == "G00" else 0), J9(cd, nm, ch)))
URI = ["G03S01", "G03S02", "G03S03"]; BIL = ["G02S01T13", "G02S01T14", "G02S01T15"]; PP = ["G00S01T09", "G01S01T13", "G01S03T02", "G01S03T24", "G02S01T09", "G02S01T10"] + BIL + ["G02S01T21", "G02S01T31", "G02S01T32", "G02S01T34", "G06S02T02", "G06S02T03"]
SC = ["G01S03T18", "G02S01T02", "G00S02T10", "G00S02T09", "G00S02T08"]
MEMB = {"G00S06T01": ["G00S01T09", "G01S01T12", "G02S01T06", "G02S01T10", "G02S01T11", "G02S01T21", "G02S01T76", "G08S03T04", "G08S03T02"] + URI, "G00S06T02": ["G01S01T02", "G01S01T12", "G02S01T11", "G08S03T04", "G08S03T02"],
        "G00S06T03": ["G08S03T04", "G02S01T11", "G01S01T12"], "G00S06T04": ["G02S01T76", "G06S01T35"], "G00S06T05": ["G02S01T11", "G02S01T76", "G02S01T35", "G06S01T35"], "G00S06T06": ["G02S01T27", "G02S01T76", "G02S01T35", "G06S01T35"],
        "G00S06T07": PP, "G00S06T08": PP + ["G06S01T35", "G02S02T40"], "G00S05T15": ["G00S01T09"] + SC + ["G06S02T10", "G02S02T40", "G06S01T35"] + URI, "G00S05T16": ["G00S01T09"] + SC + ["G06S02T03", "G06S01T35"] + URI,
        "G00S05T17": ["G00S01T09"] + SC + ["G06S02T10"] + URI, "G00S05T18": SC[1:] + ["G06S02T10"] + URI, "G00S06T09": ["G00S01T09", "G02S01T06", "G02S01T09", "G02S01T10", "G08S01T26", "G08S01T93", "G08S02T13"],
        "G00S06T12": ["G00S01T09", "G02S01T11", "G02S01T27", "G02S01T76", "G02S01T35", "G08S03T04", "G08S03T02", "G06S01T35"], "G00S05T20": ["G01S01T02", "G02S01T02", "G02S01T10", "G02S02T07"],
        "G00S02T13": ["G02S01T09", "G02S01T10", "G02S01T31", "G02S01T32", "G02S01T16", "G02S01T17", "G02S01T18", "G02S01T19"] + URI, "G00S02T14": BIL + ["G02S01T21", "G02S01T20", "G02S01T16", "G02S01T17", "G02S01T18", "G02S01T19"]}
for i, r in L.execute("SELECT i, row FROM lm_master WHERE tbl='profile'").fetchall():
    if json.loads(r)["Sub_code"] in MEMB:
        L.execute("DELETE FROM lm_master WHERE tbl='profile' AND i=?", (i,))
for i, (cd, ms) in enumerate(sorted(MEMB.items())):
    L.execute("INSERT INTO lm_master VALUES ('profile',?,?)", (3000 + i, json.dumps(dict({"Sub_code": cd}, **dict(("Test%d" % (n + 1), m) for n, m in enumerate(ms))))))
MP = (D0.replace(day=1) - dt.timedelta(days=1)).replace(day=12)            # a day of last month
L.execute("INSERT INTO admissions VALUES (1,?,'ayushman',1,'',?,?,?,?,'5100','U51',4200,'','excel')", (fy(MP.isoformat()), "MUNNI DEVI", "Dr X", MP.replace(day=8).isoformat(), MP.isoformat()))
L.execute("INSERT INTO admissions VALUES (2,?,'tpa',2,'',?,?,?,?,'5101','U52',2950,'NOV','excel')", (fy(MP.isoformat()), "IQBAL", "Dr X", MP.replace(day=10).isoformat(), MP.isoformat()))
L.commit()
L.close()
DL.commit()
DL.close()


def q(sql, *a):
    c = sqlite3.connect(os.environ["LAB_DB"])
    try:
        return c.execute(sql, a).fetchall()
    finally:
        c.close()


def lm_md5():
    return hashlib.md5("".join(repr(q("SELECT * FROM %s ORDER BY 1, 2, 3" % t)) for t in ("bills", "bill_tests", "lm_master", "lm_receipt_user", "lm_report", "lm_activity", "admissions", "admissions_labmate")).encode()).hexdigest()


with open(os.environ["LAB_BEAT"], "w", encoding="utf-8") as fh:
    json.dump({"received_ts": int(time.time()) - 60}, fh)
MD0 = lm_md5()
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_journey as J                                                   # noqa: E402
import lab_staff as LS                                                    # noqa: E402

J.now = lambda: FIX
LS.now = lambda: FIX
app = Flask("w1452")
lab_door.init(app, lambda: f)
import bhawna_home as BH                                                  # noqa: E402

BH.init(app, lambda: f, None, lambda: {"user": WHO["user"]} if WHO["user"] else {})
cl = app.test_client()
import lab_masters_page as MP_                                            # noqa: E402
MP_.seed_mka()
_c = MP_.con_ro(); _m5 = MP_.model5(_c); _c.close()
for d in _m5["m"]["pkgs"]:
    v = d["now"]; MP_._write("m_pkg", d["key"], "all", json.dumps({"tests": v["tests"], "offer": v["offer"], "mrp": v["mrp"], "group": d["section"]}), "manoj")
try:
    import lab_master as LM                                               # noqa: E402
    LM.seed()
except Exception as ex:                                                   # noqa: BLE001
    print("no test master: %s" % ex)


def raw(u, p, method="get", **kw):
    WHO["user"] = u
    r = getattr(cl, method)(p, **kw)
    return r.status_code, r.get_data().decode("utf-8", "replace")


def get(u, p):
    s, h = raw(u, "/finance/lab/b/" + p)
    fn = os.path.join(OUT or TMP, re.sub(r"[^a-z0-9]+", "_", p) + ".html")
    if OUT and s == 200 and h.startswith("<!doctype") and not os.path.exists(fn):
        with open(fn, "w", encoding="utf-8") as fh:
            fh.write(h)
    return s, h


def do(u="bhawna", **j):
    WHO["user"] = u
    r = cl.post("/finance/lab/b/do", json=j)
    return r.status_code, (r.get_json(silent=True) or {})


def text(h):
    h = re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", h)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def rec(**kw):
    WHO["user"] = "shivani"
    j = cl.post("/finance/lab/j/api", json=dict({"a": "save", "kind": "lab", "day": iso(0), "confirm": 1}, **kw)).get_json()
    assert j.get("ok"), j


rec(lab=1, slip=8201, cash=400)
rec(lab=2, slip=8202, cash=200)
rec(lab=3, slip=8203, upi=1400)
rec(lab=9, slip=8209, cash=100)

PORTAL = sys.argv[4] if len(sys.argv) > 4 else os.path.join(TO, "portal.py")
with open(os.environ["TILE_GRANTS_FILE"], "w", encoding="utf-8") as fh:
    json.dump({"users": {"manoj": {}, "bhawna": {}, "parvesh": {}, "shivani": {}}}, fh)
import lab_journey_web as W                                               # noqa: E402

T = "/finance/lab/tools"
code = lambda u, p: raw(u, p)[0]                                          # noqa: E731
sett = lambda k: (lambda r: r[0] if r else None)(f.execute("SELECT value FROM setting WHERE key=?", (k,)).fetchone())      # noqa: E731


def tdo(u, **j):
    WHO["user"] = u
    r = cl.post(T + "/do", json=j)
    return r.status_code, (r.get_json(silent=True) or {})


def book(u="shivani", **j):
    WHO["user"] = u
    r = cl.post("/finance/lab/j/api", json=dict({"a": "book", "dp": 0, "da": 0}, **j))
    return r.status_code, (r.get_json(silent=True) or {})


def tools(u, qs=""):
    return [t["id"] for t in json.loads(raw(u, "/finance/lab/api/tools" + qs)[1]).get("tools", [])]


def model(old=False):
    c = J.con()
    try:
        import lab_tools as LT
        return (LT._est_model if old else W.est_model)(c)[0]
    finally:
        c.close()


def bk(i):
    r = q("SELECT state, total, discount, amount, items, address, who FROM lab_booking WHERE id=?", i)[0]
    return dict(zip(("state", "total", "disc", "amt", "its", "addr", "who"), r), its=json.loads(r[4]))


MOB = lambda n: "98765" + "%05d" % n                                     # noqa: E731 -- made-up
CR, S2 = "G02S01T10", "PKG:Screen 2"
home = dict(slot="home", date=iso(-1), addr="12 Rose Lane", time="8 am", name="Om Prakash", mob=MOB(43210))
COUNTS = lambda: tuple(q("SELECT COUNT(*) FROM %s" % t)[0][0] if q("SELECT 1 FROM sqlite_master WHERE name=?", t) else 0 for t in ("lab_booking", "lab_home_visit", "lab_answer", "lab_event", "lab_alert"))      # noqa: E731


# the walk's own part
import io as _io
P_ = "/finance/lab/tools/labmate"


def rows(b):
    z = zipfile.ZipFile(_io.BytesIO(b)); out = []
    for n in sorted(x for x in z.namelist() if "worksheets" in x):
        x = z.read(n).decode("utf-8"); out.append([[H.unescape(re.sub("<[^>]+>", "", c)) for c in re.findall(r"<c [^>]*>(.*?)</c>", r, re.S)] for r in re.findall(r"<row [^>]*>(.*?)</row>", x, re.S)])
    return out, re.findall(r"sheet name='([^']+)'", z.read("xl/workbook.xml").decode())


def file(u="manoj"):
    WHO["user"] = u
    r = cl.get(P_ + ".xlsx"); return r.status_code, r.get_data(), r.headers.get("Content-Disposition") or ""


def msg():
    return H.unescape(re.search(r"<textarea[^>]*>(.*?)</textarea>", raw("manoj", P_)[1], re.S).group(1))


def packs_():
    c = J.con()
    try:
        import lab_labmate as Z
        return dict((p["code"], (p["new"], [x[0] for x in p["out"]], [x[0] for x in p["in"]])) for p in Z.read(c)["packs"])
    finally:
        c.close()



# S1478's own rows of Labmate
L = sqlite3.connect(os.environ["LAB_DB"])
have3 = set()
for (r_,) in L.execute("SELECT row FROM lm_master WHERE tbl='TEST'"):
    r_ = dict((k.lower(), v) for k, v in json.loads(r_).items()); have3.add(r_["group"] + r_["subgroup"] + r_["tgrpcod"])
for i_, (cd, nm, ch) in enumerate((("G06S02T27", "FREE THYROXINE ( FT4 )", 440), ("G06S02T05", "FREE TRI - IODOTYROXINE (FT3)", 440), ("G06S01T37", "SERUM FERRITIN", 400), ("G02S02T03", "L D H ", 600), ("G00S02T09", "KIDNEY FUNCTION TEST", 1350), ("G00S06T11", "KIDNEY FUNCTION TESTS", 1300))):
    if cd not in have3:
        L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (5000 + i_, J9(cd, nm, ch)))
L.execute("INSERT INTO lm_master VALUES ('subgroup',5100,?)", (json.dumps({"Group": "G17", "Tgrpcod": "S01", "Desc": "MACROSCOPIC", "Charge": "350"}),))
B["ft4"] = bill(0, "11:21", 42, "MADE UP KIRTI", ("G06S02T04",), net=440)                       # billed: so it stands in the rates page's own rows too
B["imr"] = bill(5, "10:15", 43, "MADE UP ASLAM", net=3500, bal=3500)
B["hold"] = bill(0, "11:30", 44, "MADE UP HOLD", net=600, bal=600, req="8244")
B["twice"] = bill(3, "11:31", 45, "MADE UP TWICE", net=900, bal=900)
B["csf"] = bill(0, "11:20", 41, "MADE UP NIRMALA", ("G17", "G17S01"), net=350)
L.execute("UPDATE lm_master_meta SET v='s1478' WHERE k='loaded_at'"); L.commit(); L.close()
DT = sqlite3.connect(os.environ["LAB_DTH_DB"])
for i_, at_ in enumerate([iso(0) + " 11:%02d:00" % k for k in range(7)] + [iso(1) + " 23:59:59", iso(1) + " 00:00:00"]):
    DT.execute("INSERT INTO lm_report (source, refno, printed, first_print, asof) VALUES ('dthpc',?,'Yes',?,?)", ("26%04d" % i_, at_, iso(0) + " 15:30:00"))
DT.execute("INSERT INTO lm_report (source, refno, printed, asof) VALUES ('dthpc','269999','No',?)", (iso(0) + " 15:30:00",))
DT.commit(); DT.close()
MP_._write("m_rate", "c s f", "rate", "700", "manoj"); MP_._write("m_rate", "x:ft4", "rate", "350", "manoj"); MP_._write("m_rate", "x:ferritin", "rate", "1000", "manoj")
MD1 = lm_md5()



try:
    import lab_card as C
    import lab_call as CA
except ImportError:                                                        # the old files: every check below is red
    C = CA = None
import lab_bhawna_pages as B_                                              # noqa: E402
import lab_critical as CR_                                                 # noqa: E402

PT = lambda k, u="bhawna": raw(u, "/finance/lab/b/patient?k=" + k)[1]      # noqa: E731
RID = [0]


def res(key, *ls):
    """result lines of a bill: (code, value, unit, from, to)"""
    c = sqlite3.connect(os.environ["LAB_DB"]); ref = key.split("|")[1]
    c.execute("DELETE FROM lm_results WHERE refno=?", (ref,))
    for x in ls:
        RID[0] += 1
        code, val, unit, a, z = (tuple(x) + ("", "", "", ""))[:5]
        c.execute("INSERT INTO lm_results (source, refno, rid, code, value, unit, nfrom, nto, login) VALUES ('labpc',?,?,?,?,?,?,?,'SUKH')", (ref, str(RID[0]), code, val, unit, a, z))
    c.commit(); c.close()


def new(k, hm, srl, name, tests, **kw):
    """a bill after the others were made"""
    global L
    L = sqlite3.connect(os.environ["LAB_DB"])
    try:
        key = bill(k, hm, srl, name, tests, **kw)
        L.commit()
    finally:
        L.close()
    c = J.con(); J.refresh(c, iso(k)); c.close()
    return key


def names(*xs):
    c = sqlite3.connect(os.environ["LAB_DB"])
    for i, (cd, nm) in enumerate(xs):
        if not c.execute("SELECT 1 FROM lm_master WHERE row LIKE ? AND row LIKE ?", ('%"Group": "' + cd[:3] + '"%', '%"Desc": "' + nm + '"%')).fetchone():
            c.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (7000 + RID[0] + i, J9(cd, nm, 0)))
    RID[0] += 100
    c.execute("UPDATE lm_master_meta SET v=v||'x' WHERE k='loaded_at'"); c.commit(); c.close()


names(("G01S01T02", "HAEMOGLOBIN"), ("G01S01T03", "TOTAL LEUCOCYTIC COUNT"), ("G01S05T01", "NEUTROPHILS"), ("G01S05T02", "LYMPHOCYTES"), ("G01S05T03", "EOSINOPHILS"), ("G01S05T04", "MONOCYTES"), ("G01S01T24", "PLATELET COUNT"), ("G01S01T20", "BLOOD GROUP (ABO)"), ("G01S01T21", "RHTYPING"),
      ("G08S03T02", "C-REACTIVE PROTEIN (QUANTITATIVE)"), ("G03S03T02", "RBC"), ("G03S03T07", "Crystals"), ("G03S01T05", "Specific Gravity"), ("G08S02T13", "AUSTRALIA ANTIGEN (HBSAG)"), ("G20S02T01", "FNAC"))
CBCL = lambda n="64", ly="29", eo="3", hb="12.2": (("G01", ""), ("G01S01T02", hb, "gm", "12", "16"), ("G01S01T03", "13400", "cumm", "4000", "11000"), ("G01S05", ""), ("G01S05T01", n, "%", "45", "75"), ("G01S05T02", ly, "%", "20", "45"), ("G01S05T03", eo, "%", "1", "6"),      # noqa: E731
                                                       ("G01S05T04", "", "%", "2", "10"), ("G01S01T24", "2.85", "lakh", "1.5", "4.5"))
# the printed reports the lab has: monocytes never filled, the headings neither
for k_ in range(6):
    x_ = new(12 + k_, "10:00", 60 + k_, "MADE UP OLD %s" % "ABCDEF"[k_], (CBC,), printed="12:00"); res(x_, *CBCL())
raw("manoj", "/finance/lab/b/api", "post", json={"a": "on"})


def fresh():
    if C:
        C._ASK.update(t=0.0, r={})



try:
    import lab_pay as P
except ImportError:
    P = None
import lab_journey_web as W_                                               # noqa: E402

PAY = "/finance/lab/r/pay"
raw("manoj", "/finance/lab/b/api", "post", json={"a": "on"})


def pay(u="shivani", **j):
    s, h = raw(u, PAY + "/do", "post", json=dict({"a": "pay"}, **j))
    try:
        return s, json.loads(h)
    except ValueError:
        return s, {}


def cash(day):
    c = J.con(); x = W_.statement_data(c, day); c.close()
    return x["cash"], x["upi"]


def setb(key, **kw):
    c = sqlite3.connect(os.environ["LAB_DB"]); c.execute("UPDATE bills SET %s WHERE refno=?" % ", ".join("%s=?" % k for k in kw), list(kw.values()) + [key.split("|")[1]]); c.commit(); c.close()


def box(k, u="bhawna"):
    return text(re.search(r"<div class='c-m'>.*?(?=<h2|<div class='cr|<details)", PT(k, u), re.S).group(0))


def chip(k):
    c = J.con(); h = text(W_.pay_chip(c, J.item_of(c, None, k))); c.close()
    return h



try:
    import lab_correct as LC
except ImportError:
    LC = None
LAB_, SUB_, REC_, DO_ = "/finance/lab/pending", "/finance/lab/subah", "/finance/lab/r", "/finance/lab/fix/do"
import lab_activity as AC                                                  # noqa: E402
import lab_staff_push as SP                                                # noqa: E402


def sect(u="ranjit", p=LAB_):
    m = re.search(r"<section id='correct'>.*?</section>", raw(u, p)[1], re.S)
    return m.group(0) if m else ""


def cards(u="ranjit", p=LAB_):
    return dict((re.search(r"Lab No\. (\S+)", text(x)).group(1) + "|" + re.search(r"(Payment|Discount|Booking slip|IPD no\.|DTH receipt no\.)", text(x)).group(1), text(x)) for x in re.split(r"(?=<div class='fxc')", sect(u, p))[1:])


def fix(u, a, k):
    s, h = raw(u, DO_, "post", json={"a": a, "k": k})
    try:
        return s, json.loads(h)
    except ValueError:
        return s, {}


def refresh(k=0):
    c = J.con(); J.refresh(c, iso(k)); c.close()


def entry(day, **kw):
    """an entry of an earlier day, as it was made then"""
    rec(**kw); c = sqlite3.connect(os.environ["LAB_DB"]); c.execute("UPDATE lab_sample SET day=?, at=? WHERE lab_no=?", (iso(day), iso(day) + " 10:05:00", str(kw["lab"]))); c.commit(); c.close()


f.execute("INSERT INTO setting (key, value) VALUES ('lab.journey.since',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (iso(6),)); f.commit()


def a1():
    """the lab's page, on top: the payment, the slip, reception's figure beside Labmate's; DTH's money never, what agrees never; it goes when Labmate is put right"""
    rec(lab=51, slip=8251, cash=600); k1 = new(0, "11:30", 51, "MADE UP KAVITA", (CRE,), net=550, req="8251")
    rec(lab=52, slip=8252, cash=500); k2 = new(0, "11:31", 52, "MADE UP FARID", (CRE,), net=500)
    rec(lab=53, slip=8253, cash=500); k3 = new(0, "11:32", 53, "MADE UP SAME", (CRE,), net=500, req="8253")
    rec(lab=54, slip=8254, cash=100); k4 = new(0, "11:33", 54, "MADE UP <i>FREE</i>", (CRE,), net=0, receipt=0, req="8254"); setb(k4, p_charge=300, disc=300)
    x = cards(); h = sect(); pg = raw("ranjit", LAB_)[1]
    setb(k1, net=600, receipt=600); setb(k2, req_no="8252"); y = cards()
    return x.get("51|Payment", "").endswith("Payment Reception ₹600 cash Labmate ₹550 cash Labmate is right") and "Made Up Farid Lab No. 52 Booking slip Reception 8252 Labmate Not entered" == x.get("52|Booking slip") and "52|Payment" not in x and not [z for z in x if z.startswith("53|") or z.startswith("5|")] and \
        "Reception ₹100 cash, discount ₹200 Labmate Full discount" in x.get("54|Payment", "") and "<i>" not in h.lower() and "Correct in Labmate · today · " in text(h) and pg.index("id='correct'") < pg.index("लैब में") and "51|Payment" not in y and "52|Booking slip" not in y and "54|Payment" in y, (x, list(y))


def a2():
    """what is left from earlier days stands first and stays, day after day; cash against UPI is a difference; a split that Labmate cannot hold is none; a payment both do not have is none"""
    entry(2, lab=55, slip=8255, cash=700); k = new(2, "10:00", 55, "MADE UP ROHAN", (CRE,), net=900, receipt=700, bal=200, req="8255")
    entry(3, lab=56, slip=8256, upi=400); new(3, "10:00", 56, "MADE UP UPI", (CRE,), net=400, req="8256")
    rec(lab=57, slip=8257, cash=300, upi=200); new(0, "11:40", 57, "MADE UP SPLIT", (CRE,), net=500, req="8257")
    rec(lab=58, slip=8258, balance=450); new(0, "11:41", 58, "MADE UP NOTYET", (CRE,), net=450, bal=450, receipt=0, req="8258")
    x = cards(); pay(bk=k, cash=200); z = cards(); t = text(sect())
    return "55|Payment" not in x and "Reception ₹400 UPI Labmate ₹400 cash" in x.get("56|Payment", "") and "· %s" % J.dm(iso(3)) in x["56|Payment"] and not [y for y in x if y[:2] in ("57", "58")] and "Reception ₹900 cash Labmate ₹700 cash, balance ₹200" in z.get("55|Payment", "") and \
        t.index("left from %s · 1" % J.dm(iso(3))) < t.index("today · "), (x, z.get("55|Payment"), t[:300])


def b1():
    """'Labmate is right': off the lab's list, to reception; 'Ours is right' sends it back and says who looked; 'Correct our entry' makes it Labmate's figure, the old one kept. Each only for its own login"""
    rec(lab=61, slip=8261, cash=600); k = new(0, "11:50", 61, "MADE UP RITU", (CRE,), net=550, req="8261") + "|pay"
    no = [fix(u, "right", k)[0] for u in ("shivani", "")] + [fix("ranjit", "ours", k)[0], fix("shivani", "ours", k)[0]]
    r = fix("ranjit", "right", k); a = cards(); w = cards("shivani", REC_); g = fix("shivani", "keep", k); a2_ = cards(); w2 = cards("shivani", REC_)
    fix("sukhveer", "right", k); o = fix("shivani", "ours", k); s = q("SELECT cash, upi, balance FROM lab_sample WHERE lab_no='61'")[0]; e = q("SELECT value, detail, who FROM lab_event WHERE kind='corrected' ORDER BY id DESC LIMIT 1")[0]; a3, w3 = cards(), cards("shivani", REC_)
    return no == [403, 403, 403, 400] and r[0] == 200 and "61|Payment" not in a and "Ranjit says Labmate is right Ours is right Correct our entry" in w.get("61|Payment", "") and g[0] == 200 and "Checked by Shivani: reception is right" in a2_.get("61|Payment", "") and "61|Payment" not in w2 and \
        o[0] == 200 and s == (550, None, None) and '"cash": 600' in e[1] and e[2] == "shivani" and "61|Payment" not in a3 and "61|Payment" not in w3, (no, r, list(a), w.get("61|Payment"), g, a2_.get("61|Payment"), o, s, e, list(w3))


def b2():
    """the numbers: a slip that differs, the IPD, the receipt; 'Correct our entry' of a slip. 'Labmate is right' stands on none that Labmate does not have"""
    rec(lab=62, slip=8262, cash=100); k = new(0, "11:51", 62, "MADE UP SLIP", (CRE,), net=100, req="8292")
    rec(kind="dth_ayushman", lab=63, ipd="6401"); new(0, "11:52", 63, "MADE UP IPD", (CRE,), net=100, bal=100, co="DTH AYUSHMAN", receipt=0)
    rec(kind="dth_ayushman", lab=64, ipd="6402"); new(0, "11:53", 64, "MADE UP REQ", (CRE,), net=100, bal=100, co="DTH AYUSHMAN", receipt=0, req="8264")
    rec(kind="dth_opd", lab=65, slip=7765, receipt="7701"); new(0, "11:54", 65, "MADE UP RCPT", (CRE,), net=100, co="DTH OPD", req="7765")
    x = cards(); no = fix("ranjit", "right", q("SELECT key FROM lab_fix WHERE ours='6401'")[0][0])[0]; fix("ranjit", "right", k + "|slip"); fix("shivani", "ours", k + "|slip"); s = q("SELECT slip_no FROM lab_sample WHERE lab_no='62'")[0][0]
    return "Reception 8262 Labmate 8292 Labmate is right" in x.get("62|Booking slip", "") and x.get("63|IPD no.", "").endswith("Reception 6401 Labmate Not entered") and x.get("64|IPD no.", "").endswith("Reception IPD 6402 Labmate Slip 8264 written") and \
        x.get("65|DTH receipt no.", "").endswith("Reception R-7701 Labmate Not entered") and no == 400 and s == "8292" and "62|Booking slip" not in cards(), (x, no, s)


def b3():
    """a balance received later, or an older day: not reception's to change -- Dr Bhawna's page, counted on her home and his, with the way to 'Correct a payment'. Otherwise the section is not there"""
    none = "Reception and Labmate differ" in text(raw("bhawna", "/finance/lab/b/you")[1]); fig = lambda: json.loads(raw("bhawna", "/finance/lab/b/api/home")[1]); n0 = fig()      # noqa: E731
    k = [x for x in q("SELECT key FROM lab_fix WHERE gone_at IS NULL AND ours='₹900 cash' AND lab LIKE '₹700%'")][0][0]; k2 = [x for x in q("SELECT key FROM lab_fix WHERE gone_at IS NULL AND ours='₹400 UPI'")][0][0]
    fix("ranjit", "right", k); fix("ranjit", "right", k2); r = cards("shivani", REC_); y = text(raw("bhawna", "/finance/lab/b/you")[1]); n1 = fig(); no = fix("shivani", "ours", k2)[0]; go = fix("bhawna", "ours", k2); s = q("SELECT cash, upi FROM lab_sample WHERE lab_no='56'")[0]; bad = fix("bhawna", "ours", k)
    return not none and not r and "Reception and Labmate differ · 2" in y and "Made Up Rohan" in y and "Correct the payment" in y and n1["fix"] == 2 and n1["you"] == n0["you"] + 2 and no == 403 and go[0] == 200 and s == (400, None) and bad[0] == 400 and "Correct a payment" in bad[1]["error"] and "'payment','payments')+' to correct'" in raw("manoj", "/finance/lab/me")[1], (none, r, y[:300], n0, n1, no, go, s, bad)


def c1():
    """one reminder of the day, from 8 pm, to the lab staff; none when nothing is open. The list is the matcher's (its own run brings it up to date)"""
    tk = J.tick(); c = J.con(); at = lambda h: J.now().replace(hour=h, minute=1)      # noqa: E731
    w = lambda h: [(k, u, p["title"], p["body"], p["url"]) for k, u, p in SP.wanted(c, at(h)) if k.startswith("fix|")]      # noqa: E731
    a, b = w(19), w(20); c.execute("UPDATE lab_fix SET gone_at='x' WHERE gone_at IS NULL"); n = w(21); c.rollback(); c.close()
    return " to correct " in tk and "not read" not in tk and a == [] and [x[1] for x in b] == ["sukhveer", "ranjit"] and b[0][0] == "fix|%s|sukhveer" % iso(0) and b[0][2] == "Correct in Labmate" and re.fullmatch(r"\d+ from today( · \d+ left from before)?", b[0][3]) and b[0][4] == LAB_ and n == [], (tk, a, b, n)


def c2():
    """Labmate activity: the correction the list asked for is not red; a cut nobody asked for is, and so is one that left the bill wrong, and a bill deleted"""
    def line(key, a, hm, net, receipt):
        global L
        L = sqlite3.connect(os.environ["LAB_DB"]); r = act(0, hm, key, a, net, receipt); L.commit(); L.close(); return r
    ks = {}
    for n, (lab, nm) in enumerate(((71, "ASKED"), (72, "UNASKED"), (73, "STILLWRONG"), (74, "GONE"))):
        rec(lab=lab, slip=8200 + lab, cash=500 if lab != 72 else 600); ks[lab] = new(0, "12:0%d" % n, lab, "MADE UP " + nm, (CRE,), net=600, req=str(8200 + lab)); line(ks[lab], "A", "12:0%d" % n, 600, 600)
    c = J.con(); LC.keep(c); c.execute("UPDATE lab_fix SET first_at=? WHERE first_at>?", (iso(0) + " 12:30:00", iso(0) + " 12:30:00")); c.commit()
    for lab, to in ((71, 500), (72, 500), (73, 550)):
        line(ks[lab], "M", "13:00", to, to); setb(ks[lab], net=to, receipt=to)
    line(ks[74], "D", "13:00", 600, 600); c.execute("UPDATE bills SET cancelled=1 WHERE refno=?", (ks[74].split("|")[1],)); c.commit(); LC.keep(c); c.close()
    c = J.con(); red = dict((x["refno"], x["red"]) for x in AC.analyse(c, iso(0))["red"]); c.close(); got = [red.get(ks[l].split("|")[1]) for l in (71, 72, 73, 74)]
    return got[0] is None and got[1] and got[2] and got[3] == "Bill deleted", got


def d1():
    """nobody is told twice: no 'Entry differs' alert, Dr Bhawna's older page has no 'Differences'. Day check: today only how many the lab has to correct; an earlier day what was still open when it ended"""
    c = J.con(); d = J.item_of(c, None, B["diff"]); J._alert(c, "s%s|differs|%s" % (d["sid"], d["finding"]), d, "amber", "bhawna", "x"); c.commit(); J.tick(); left = c.execute("SELECT COUNT(*) FROM lab_alert WHERE akey LIKE '%|differs|%' AND seen_at IS NULL").fetchone()[0]; c.execute("DELETE FROM lab_alert WHERE akey LIKE '%|differs|%'"); c.commit()
    J.tick(); n = left + c.execute("SELECT COUNT(*) FROM lab_alert WHERE akey LIKE '%|differs|%' OR akey LIKE '%|wrong|%'").fetchone()[0]
    LC.keep(c); c.close(); t = text(raw("bhawna", "/finance/lab/b/check")[1]); y = text(raw("bhawna", "/finance/lab/b/check?d=" + iso(2))[1]); dk = raw("bhawna", "/finance/lab/desk")[1]
    k = q("SELECT key FROM lab_fix WHERE ours='₹900 cash'")[0][0]; ref = k.split("|")[1]; c = sqlite3.connect(os.environ["LAB_DB"]); c.execute("UPDATE bills SET receipt=900, bal=0 WHERE refno=?", (ref,)); c.execute("UPDATE lab_fix SET day=? WHERE key=?", (iso(2), k)); c.commit(); c.close()
    y2 = text(raw("bhawna", "/finance/lab/b/check?d=" + iso(2))[1])
    return n == 0 and re.search(r"\d+ differences for the lab to correct in Labmate", t) and "differs from reception" not in t and "Differences" not in dk and "Payment: reception ₹900 cash" not in y and re.search(r"Payment: reception ₹900 cash, Labmate ₹700 cash, balance ₹200 · put right ", y2), (n, t[:400], y[:200], y2[:500])


def d2():
    """only where it belongs: the morning list has one line to it; not on the lab's other tab, not on reception's other days; closed to others; the pages are whole"""
    s = raw("ranjit", SUB_)[1]; rp = raw("ranjit", LAB_ + "?tab=rep")[1]; pages = [raw("ranjit", LAB_)[1], s, raw("shivani", REC_)[1], raw("bhawna", "/finance/lab/b/you")[1]]
    sound = [x.count("<div") == x.count("</div>") and x.count("<section") == x.count("</section>") for x in (re.sub(r"(?s)<(script|style)\b.*?</\1>", "", y) for y in pages)]
    return re.search(r"Correct in Labmate · \d+ ›", text(s)) and "pending#correct" in s and "id='correct'" not in rp and "Correct in Labmate" not in raw("shivani", REC_)[1] and raw("bhawna", DO_, "post", json={"a": "right", "k": "x"})[0] == 403 and raw("ranjit", DO_, "post", data={"a": 1})[0] == 415 and all(sound) and LC.ERR["last"] is None, (text(s)[:200], sound, LC.ERR)


def e1():
    """a balance written off here and still due in Labmate is a discount to give there; it has no 'Labmate is right'. Labmate's own tables were only read"""
    k = new(1, "12:10", 81, "MADE UP OFF", (CRE,), net=800, bal=800, receipt=0); c = J.con(); c.execute("INSERT INTO lab_bal (bkey, kind, who, at) VALUES (?,'letgo','bhawna',?)", (k, J.stamp())); c.commit(); c.close()
    m0 = lm_md5(); x = cards(); no = fix("ranjit", "right", k + "|pay")[0]; raw("shivani", REC_); raw("ranjit", SUB_); J.tick()
    return x.get("81|Discount", "").endswith("Reception written off ₹800 Labmate balance ₹800") and no == 400 and lm_md5() == m0, (x.get("81|Discount"), no)


for nm_, fn_ in (("A1", a1), ("A2", a2), ("B1", b1), ("B2", b2), ("B3", b3), ("C1", c1), ("C2", c2), ("D1", d1), ("D2", d2), ("E1", e1)):
    safe(nm_, fn_)
if OUT and LC:
    rec(lab=91, slip=8291, cash=600); k_ = new(0, "12:40", 91, "MADE UP SEEMA", (CRE,), net=550, req="8291"); fix("ranjit", "right", k_ + "|pay")
    for u_, p_, n_ in (("ranjit", LAB_, "lab"), ("ranjit", SUB_, "subah"), ("shivani", REC_, "rec"), ("bhawna", "/finance/lab/b/you", "you"), ("bhawna", "/finance/lab/b/check?d=" + iso(2), "check")):
        open(os.path.join(OUT, n_ + ".html"), "w", encoding="utf-8").write(raw(u_, p_)[1])
print("WALK %d/%d" % (sum(RES), len(RES)))
