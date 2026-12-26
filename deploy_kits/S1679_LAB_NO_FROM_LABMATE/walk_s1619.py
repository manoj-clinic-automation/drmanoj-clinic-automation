#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1619.py <to> <live> <home_frame.py> -- S1619_LAB_CENTRE_NO_LABNO: walk_s1617's 86 kept, then N51-N55 (a centre's slip saved on reception's form before it reaches NK takes no Lab No.; Shavez's home links the report). Before: S1617_LAB_PATIENTS_RANGE: walk_s1614's 81 kept, then N46-N50 ("patients not entered"; the report open to Shavez; F-2426 a no-range far value checked; the 8401 book from 24-Dec). Before: S1614_LAB_NEW_BOOK: walk_s1612's 78 kept, then N43-N45 (a new slip book with a number the app does not know: whose book picked, on reception's page and Dr Bhawna's; the 8401 book names its slips). Earlier text: S1612_LAB_REPORT_WORDS: walk_s1611's 77 kept, then N42 (an indoor DTH bill's IPD in the missed table; the critical line in full). Earlier text: S1611_LAB_REPORT_PHONE: walk_s1609's 72 kept, then N37-N41 (the phone page: Back, Portal, the tables, every line a link; his and Dr Bhawna's only; Send queues one row or all, reception's missed entries on its list; lab_staff_push rings them; a report missing parts still draws). Earlier text: S1609_LAB_REPORT_WAY: walk_s1608's 70 kept, then N35-N36 (the button on his NK Pathology page; the card on the Day check it opens, his login only). Earlier text: S1608_LAB_SUGAR_SLIPS: walk_s1605's 66 kept, then N31-N34 (the sugar critical high 300 for bills made from the install on, 400 before; the report's top lines: slip photos not taken, reception and staff; yesterday's report made before S1608 made again). Earlier text: S1605_LAB_DAY_REPORT: walk_s1604's 60 kept (walk_s1602's 54 and S1604's N19-N24), then N25-N30 (the morning report made once by the tick and kept; its card on his check and the whole report; reception's box of yesterday's missed entries; the 8 pm word; a critical value far outside its range carries 'check the entry'). Earlier text: at the end (a second staff sample of one IPD joins its own bill; a bill no reception entry claims is flagged on his check, the card and the statement; a TEST patient and a bill younger than 30 minutes are not). Last line: WALK n/m."""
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
                  LAB_BEAT=os.path.join(TMP, "beat.json"), TILE_GRANTS_FILE=os.path.join(TMP, "grants.json"), LAB_STAFF_FRESH="0", LAB_CRIT_EVERY="0", LAB_RPY=sys.executable)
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
    return r.status_code, r.get_data(as_text=True)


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


def feed_():
    WHO["user"] = "manoj"
    return cl.get("/finance/lab/tests?feed=1").get_json()


def read_():
    import lab_labmate as Z
    c = J.con()
    try:
        return Z.read(c)
    finally:
        c.close()


def a1():
    """one line for a test that gives way to another, both by code: never 'take out kidney function test' and 'put in kidney function tests' apart"""
    t = text(raw("manoj", P_)[1]); b, n = rows(file()[1]); r = b[n.index("Tests in packages")]
    s4 = [x for x in r[1:] if "G00S05T15" in x]
    one = lambda a, z: any(a in x and z in x and "Replace" in x for x in s4)      # noqa: E731
    import lab_labmate as Z
    apart = [(p["code"], x[0], x[2]) for p in read_()["packs"] for x in Z._lines(p) if x[0] in ("Take out", "Put in") and re.search("KIDNEY FUNCTION|LIVER +FUNCTION|THYROX", x[2], re.I)]
    return ("Replace KIDNEY FUNCTION TEST G00S02T09" in t and "KIDNEY FUNCTION TESTS - KFT G00S02T13" in t and one("G00S02T09", "G00S02T13") and one("G00S02T10", "G00S02T14") and not apart), (s4, apart, t[:300])


def a2():
    """what each package must hold in the end = what it holds, less what goes, plus what comes; the look-alike names each with what to do"""
    b, n = rows(file()[1]); d = read_(); c = J.con(); J.test_master(c); c.close(); mem = J._TM["members"]; bad = []
    for p in d["packs"]:
        want = set(mem[p["code"]]) - set(k for k, _n in p["out"]) | set(k for k, _n in p["in"])
        if set(k for k, _n in p["after"]) != want or len(p["after"]) != len(set(p["after"])):
            bad.append(p["code"])
    al = dict((x[1], x[4]) for x in d["alike"]); sh = b[n.index("Packages after")]
    return (not bad and n[0] == "Rates to change" and "Look-alike names" in n and len(sh) - 1 == sum(len(p["after"]) for p in d["packs"]) and al["G00S02T09"].startswith("Comes out of SCREEN") and al["G00S02T13"].startswith("Goes into SCREEN")
            and "put right first" in al["G00S02T13"] and "SCREEN 3" in al["G00S02T13"] and not al["G00S06T11"].startswith(("Goes", "Comes"))), (bad, n, al)


def a3():
    m = msg()
    return "go by the code, not by the name" in m and "'Look-alike names'" in m and "'Packages after'" in m and len(m) < 2600, m


def f1():
    """FT4 stands once on the page and once in the Estimate, at our rate; both of Labmate's entries and CSF are on the list for support"""
    d = feed_(); g = d["groups"]; x = [t for t in d["tests"] if re.search("ft4|thyroxine|iodoty|macrosc|ferrit", (t[1] + " " + t[3]).lower()) and "profile" not in t[1].lower()]
    c = J.con(); e = [z for z in LM.estimate_rates(c) if re.search("FT4 |THYROXINE|MACROSC", z["name"] + " ", re.I) and "profile" not in z["name"].lower()]; c.close()
    R = dict((r[0], r[2:4]) for r in read_()["rates"])
    return (sorted(t[0] for t in x) == ["c s f", "x:ferritin", "x:ft3", "x:ft4"] and not [t for t in x if g[t[2]].startswith("In Labmate")] and [(z["name"], z["rate"]) for z in e] == [("FT4 (free T4)", 350.0)]
            and R.get("G06S02T04") == (440.0, 350.0) and R.get("G06S02T27") == (440.0, 350.0) and R.get("G17S01") == (350.0, 700.0) and "G06S01T37" not in R), ([t[:2] for t in x], e, R)


def f2():
    """a seldom used one is asked for only on his tap, and can be taken off; another login cannot"""
    P2 = P_ + "/do"; say = lambda u, on: raw(u, P2, "post", json={"id": "x:ferritin", "on": on})[0]      # noqa: E731
    R = lambda: dict((r[0], r[2:4]) for r in read_()["rates"]).get("G06S01T37")      # noqa: E731
    o = [x["id"] for x in read_()["other"]]; no = say("shivani", 1), R(); yes = say("manoj", 1), R(); off = say("manoj", 0), R()
    return "x:ferritin" in o and "ldh" not in o and "FERRITIN" not in [e["name"] for e in read_()["more"]] and no == (403, None) and yes == (200, (400.0, 1000.0)) and off == (200, None), (o, no, yes, off)




def n_seed(sets="PP3"):
    MP_._write("m_mka", "PP3", "all", json.dumps({"tests": [x for k, x, _r in MP_.MKA_SEED if k == "PP3"][0], "rate": 4400}), "manoj")
    f.execute("INSERT OR REPLACE INTO setting VALUES ('lab.labmate.newpack', ?, NULL)", (sets,)); f.commit()


def n1():
    """PP3, checked by him and carried by no package in Labmate, is asked for: its rate and every test by code"""
    d = read_()["newp"]
    return (len(d) == 1 and d[0]["name"] == "PP3" and d[0]["rate"] == 4400 and len(d[0]["tests"]) == 10 and all(k for k, _n in d[0]["tests"])
            and d[0]["tests"][0][0] == "G00S01T09" and len(set(k for k, _n in d[0]["tests"])) == 10), d


def n2():
    t = text(raw("manoj", P_)[1]); d = read_()
    n = len(d["rates"]) + len(d["packs"]) + len(d["add"]) + 1
    return ("New packages to make · 1" in t and "in MKA PROFILES (G00S06) · ₹4,400" in t and "COMPLETE HAEMOGRAM G00S01T09" in t and ("For Labmate · %d" % n) in t and "with the Excel file" in t), t[:700]


def n3():
    m = msg(); d = read_()["newp"][0]
    return ("Make a new package in MKA PROFILES (G00S06): name it exactly PP3, rate Rs 4,400, holding these 10 tests. Please tell us its code:" in m
            and all(("%s %s" % (k, n)) in m for k, n in d["tests"])), m[-1200:]


def n4():
    b, n = rows(file()[1]); sh = b[n.index("New packages to make")] if "New packages to make" in n else []
    return len(sh) == 11 and sh[1][0] == "PP3" and sh[1][1] == "MKA PROFILES G00S06" and sh[1][3] == "G00S01T09", (n, sh[:3])


def n5():
    """only the sets named; one Labmate carries already (A1 plus) is not asked for, nor a set still at the first seed (RAM), never looked at on the masters page"""
    MP_._write("m_mka", "RAM", "all", json.dumps({"tests": [x for k, x, _r in MP_.MKA_SEED if k == "RAM"][0], "rate": 1300}), MP_.SEED_WHO + "walk")
    n_seed("PP3|A1 plus|VBHP|RAM"); d = sorted(x["key"] for x in read_()["newp"]); n_seed(); e = [x["key"] for x in read_()["newp"]]
    return d == ["PP3", "VBHP"] and e == ["PP3"], (d, e)


def n6():
    """the line leaves when Labmate has a package of that name (spelt with a space, under NK's own profiles too); none asked for: none"""
    c = sqlite3.connect(os.environ["LAB_DB"]); c.execute("INSERT INTO lm_master VALUES ('TEST',7000,?)", (J9("G00S05T30", "PP 3", 4400),)); c.commit()
    a = read_()["newp"]; c.execute("DELETE FROM lm_master WHERE i=7000"); c.commit(); c.close()
    b = read_()["newp"]; n_seed("-"); z = read_()["newp"]; n_seed()
    return a == [] and len(b) == 1 and z == [], (a, b, z)


for nm_, fn_ in (("A1", a1), ("A2", a2), ("A3", a3), ("F1", f1), ("F2", f2)):
    safe(nm_, fn_)
try:
    n_seed()
except Exception as ex:                                                    # noqa: BLE001
    print("seed: %s" % ex)
for nm_, fn_ in (("N1", n1), ("N2", n2), ("N3", n3), ("N4", n4), ("N5", n5), ("N6", n6)):
    safe(nm_, fn_)

# ---- S1574: the button, with a stand-in reader in LAB_HOME (it counts its runs and writes now.json as lab_masters_now.py does)
STUB = """import json, os, sys, time, datetime as dt
H = os.path.dirname(os.path.abspath(__file__))
open(os.path.join(H, "runs.txt"), "a").write("x")
time.sleep(1.0)
n = lambda: dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d %H:%M:%S")
json.dump({"state": "done", "started": n(), "finished": n(), "by": sys.argv[-1], "copy": "labpc_x.zip", "asof": "x"}, open(os.path.join(H, "masters", "now.json"), "w"))
"""
os.makedirs(os.path.join(TMP, "masters"), exist_ok=True)
open(os.path.join(TMP, "lab_masters_now.py"), "w").write(STUB)
RD = P_ + "/read"
runs = lambda: len(open(os.path.join(TMP, "runs.txt")).read()) if os.path.exists(os.path.join(TMP, "runs.txt")) else 0      # noqa: E731
NJ = os.path.join(TMP, "masters", "now.json")


def jget(u):
    WHO["user"] = u
    r = cl.get(RD); return r.status_code, (r.get_json(silent=True) or {})


def jpost(u, body="{}", ct="application/json"):
    WHO["user"] = u
    r = cl.post(RD, data=body, content_type=ct); return r.status_code, (r.get_json(silent=True) or {})


def wait_done():
    for _i in range(40):
        if jget("manoj")[1].get("state") == "done":
            return True
        time.sleep(0.25)
    return False


def r1():
    """only those who may open the page; JSON only"""
    a = [jpost(u)[0] for u in ("shivani", "ranjit", "")] + [jget(u)[0] for u in ("shivani", "")]
    b = jpost("manoj", "x=1", "application/x-www-form-urlencoded")[0]
    return a == [403] * 5 and b == 415 and runs() == 0, (a, b, runs())


def r2():
    """his tap starts one read; the page hears 'running', then 'done'; Dr Bhawna may too"""
    s, j = jpost("manoj"); ok = wait_done(); n1 = runs()
    return s == 200 and j.get("state") == "running" and ok and n1 == 1 and jget("bhawna")[0] == 200, (s, j, ok, n1)


def r3():
    """a second tap within the minute starts nothing; after it, a new read"""
    s, j = jpost("bhawna"); n = runs()
    d = json.load(open(NJ)); d["finished"] = "2026-01-01 00:00:00"; json.dump(d, open(NJ, "w"))
    s2, j2 = jpost("bhawna"); wait_done(); n2 = runs()
    return s == 200 and j.get("state") == "done" and n == 1 and s2 == 200 and n2 == 2, (s, j, n, s2, n2)


def r4():
    """while a read runs, a tap starts nothing; a 'running' older than ten minutes is said as failed and a tap starts a new one"""
    nw = dt.datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")
    json.dump({"state": "running", "started": nw}, open(NJ, "w")); s, j = jpost("manoj"); n = runs()
    json.dump({"state": "running", "started": "2026-01-01 00:00:00"}, open(NJ, "w")); g = jget("manoj")[1]["state"]; s2, j2 = jpost("manoj"); wait_done(); n2 = runs()
    return j.get("state") == "running" and n == 2 and g == "failed" and n2 == 3, (j, n, g, n2)


def r5():
    """the button and its words on the page; a reader missing on the server is said, nothing started"""
    h = raw("manoj", P_)[1]; t = text(h)
    os.rename(os.path.join(TMP, "lab_masters_now.py"), os.path.join(TMP, "gone.py"))
    d = json.load(open(NJ)); d["finished"] = "2026-01-01 00:00:00"; json.dump(d, open(NJ, "w")); s, j = jpost("manoj")
    os.rename(os.path.join(TMP, "gone.py"), os.path.join(TMP, "lab_masters_now.py"))
    return ("Read Labmate again" in t and "id='rdb'" in h and "/finance/lab/tools/labmate/read" in h and "The lab PC sends a new copy every few minutes" in t and s == 503 and runs() == 3), (s, j, t[:300])


# ---- S1574: lab_masters_now.py itself, on made-up copies (its own folder: no Labmate, no patient)
MH = os.path.join(TMP, "mh")
os.makedirs(os.path.join(MH, "incoming")); os.makedirs(os.path.join(MH, "_off")); os.makedirs(os.path.join(MH, "masters"))


def zp(name, member):
    with zipfile.ZipFile(os.path.join(MH, "incoming", name), "w") as z:
        z.writestr(member, "made up")


zp("labpc_20261223_1600.zip", "lab.mdb"); zp("labpc_20261223_1610.zip", "DELTA.json"); zp("dthpc_20261223_1620.zip", "lab.mdb")


def fake(path, want):
    if not want:
        return {"__schema__": {"TEST": {}, "profile": {}, "Patient": {}}}
    return {"TEST": {"Desc": ["MADE UP ONE", "MADE UP TWO"], "Charge": ["10", "20"]}, "profile": {"Sub_code": ["G00S06T99"]}}


def mload():
    import importlib
    import lab_masters as M0
    M0.LAB_HOME, M0.INCOMING, M0.OFF, M0.LOCKF, M0.WORK = MH, os.path.join(MH, "incoming"), os.path.join(MH, "_off", "MASTERS_OFF"), os.path.join(MH, ".masters.lock"), os.path.join(MH, "_work")
    import lab_masters_now as N0
    N0 = importlib.reload(N0)
    N0.STATUS = os.path.join(MH, "masters", "now.json")
    return M0, N0


def m1():
    """the newest copy that holds lab.mdb is read, not the newer change file; lab_masters.py's own choice is the newer change file"""
    M0, N0 = mload(); db = os.path.join(MH, "m.db")
    code, line = N0.run(by="manoj", reader=fake, db=db)
    st = json.load(open(N0.STATUS)); c = sqlite3.connect(db); rows = c.execute("SELECT tbl, COUNT(*) FROM lm_master GROUP BY tbl ORDER BY 1").fetchall(); meta = dict(c.execute("SELECT k, v FROM lm_master_meta")); c.close()
    return (code == 0 and "labpc_20261223_1600.zip" in line and st["state"] == "done" and st["copy"] == "labpc_20261223_1600.zip" and st["by"] == "manoj" and rows == [("TEST", 2), ("profile", 1)]
            and meta["copy"] == "labpc_20261223_1600.zip" and os.path.basename(M0.newest_copy() or "") == "labpc_20261223_1610.zip"), (code, line, st, rows)


def m2():
    """one at a time: another load holding the lock -- nothing read, nothing said over it; switched off -- said; no copy with lab.mdb -- said"""
    import fcntl as F
    M0, N0 = mload(); db = os.path.join(MH, "m2.db")
    json.dump({"state": "done", "finished": "x"}, open(N0.STATUS, "w"))
    lk = open(M0.LOCKF, "a"); F.flock(lk, F.LOCK_EX); a = N0.run(reader=fake, db=db); st1 = json.load(open(N0.STATUS)); lk.close()
    open(M0.OFF, "w").close(); b = N0.run(reader=fake, db=db); st2 = json.load(open(N0.STATUS)); os.remove(M0.OFF)
    os.rename(os.path.join(MH, "incoming", "labpc_20261223_1600.zip"), os.path.join(MH, "incoming", "x.zip")); cc = N0.run(reader=fake, db=db); st3 = json.load(open(N0.STATUS))
    os.rename(os.path.join(MH, "incoming", "x.zip"), os.path.join(MH, "incoming", "labpc_20261223_1600.zip"))
    return ("another load" in a[1] and st1 == {"state": "done", "finished": "x"} and not os.path.exists(db + "x") and "OFF" in b[1] and st2["state"] == "failed" and "switched off" in st2["why"]
            and cc[0] == 1 and st3["state"] == "failed" and "holding lab.mdb" in st3["why"]), (a, st1, b, st2, cc, st3)


def m3():
    """a read that fails is said as failed, with the error's kind only"""
    M0, N0 = mload()
    def bad(path, want):
        raise ValueError("made up")
    code, line = N0.run(reader=bad, db=os.path.join(MH, "m3.db")); st = json.load(open(N0.STATUS))
    return code == 1 and st["state"] == "failed" and st["why"] == "ValueError" and "made up" not in json.dumps(st), (code, line, st)


import zipfile                                                             # noqa: E402
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
for nm_, fn_ in (("R1", r1), ("R2", r2), ("R3", r3), ("R4", r4), ("R5", r5), ("M1", m1), ("M2", m2), ("M3", m3)):
    safe(nm_, fn_)
# ---- S1587: Labmate's codes as tables of lab.db (lab_codes.py), the same test under two codes, the page / message / Excel; S1574's and S1478's checks above kept
L = sqlite3.connect(os.environ["LAB_DB"])
TJ = lambda c, nm, ch, unit="", off="False": json.dumps({"Group": c[:3], "subgroup": c[3:6], "Tgrpcod": c[6:], "Desc": nm, "Charge": str(ch), "ShortName": "", "Meas": unit, "TestNotInUse": off})      # noqa: E731
X = [("G02S01T91", "SERUM ZZTESTALB", 200, "gm/dl"), ("G02S02T91", "S. ZZTESTALB LEVEL", 300, ""), ("G03S05T91", "ZZTESTALB", 100, ""), ("G02S05T91", "SERUM ZZTESTALB", 60, ""),
     ("G16S01T91", "SERUM ZZTESTALB", 120, ""), ("G08S02T91", "PQR", 100, ""), ("G08S02T92", "PQR", 200, ""), ("G08S02T93", "XYZ", 100, ""), ("G08S02T94", "X.Y.Z", 100, ""),
     ("G00S06T91", "ZZ PACK", 900, ""), ("G00S06T92", "ZZ PACK", 900, ""), ("G00S06T93", "ZZ PACK TWO", 500, ""), ("G00S06T94", "ZZ PACK TWO", 500, ""), ("G03S01T91", "Colour", 0, ""), ("G01S01T36", "S. FERRETIN", 400, "ug/L"),
     ("G00S02T96", "KIDNEY FUNCTION TESTS - KFT", 980, "")]
base = L.execute("SELECT COALESCE(MAX(i), 0) FROM lm_master").fetchone()[0] + 100
for j, (cd, nm, ch, un) in enumerate(X):
    L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (base + j, TJ(cd, nm, ch, un)))
for j, (pc, ms) in enumerate((("G00S06T91", ["G02S01T91", "G08S02T93"]), ("G00S06T92", ["G02S01T91", "G08S02T91"]), ("G00S06T94", ["G02S02T91"]), ("G00S06T95", ["G06S02T27", "G02S02T91"]))):
    d = {"Sub_code": pc}
    d.update(("Test%d" % (k + 1), m) for k, m in enumerate(ms))
    L.execute("INSERT INTO lm_master VALUES ('profile',?,?)", (base + 50 + j, json.dumps(d)))
L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (base + 60, TJ("G00S06T95", "ZZ HOLDER", 700)))
ub = [bill(10, "10:00", 9001, "MADE UP ONE", tests=("G02S02T91",)), bill(400, "10:00", 9002, "MADE UP TWO", tests=("G02S02T91",)), bill(5, "10:00", 9003, "MADE UP THREE", tests=("G02S02T91",)),
      bill(20, "10:00", 9004, "MADE UP FOUR", tests=("G02S01T91",)), bill(30, "10:00", 9005, "MADE UP FIVE", tests=("G01S01T36", "G00S02T96")),
      bill(31, "10:00", 9006, "MADE UP SIX", tests=("G00S02T96",))]
L.execute("UPDATE bills SET cancelled=1 WHERE refno=?", (ub[2].split("|")[1],))
if "booked" not in [r[1] for r in L.execute("PRAGMA table_info(bill_tests)")]:
    L.execute("ALTER TABLE bill_tests ADD COLUMN booked TEXT")             # the reader's S1202 column, as on the box
L.commit()
MD1 = lm_md5()                                                             # Labmate's rows with the walk's own added: from here on never changed
TOFILE = os.path.join(TO, "lab_codes.py")


def lcb():
    import importlib
    import lab_codes as C
    C = importlib.reload(C)
    return C, C.build(db=os.environ["LAB_DB"])


def dset(c=None):
    c = c or sqlite3.connect(os.environ["LAB_DB"])
    out = {}
    for k, code, role in c.execute("SELECT dkey, code, role FROM lm_code_dup"):
        out.setdefault(k, {})[code] = role
    return out


def c1():
    """the five tables built from lm_master: every code once, packages and their tests in Labmate's order, the copy's as-of; Labmate's own rows untouched"""
    md = lm_md5()
    C, r = lcb()
    c = sqlite3.connect(os.environ["LAB_DB"])
    n = c.execute("SELECT COUNT(*) FROM lm_code").fetchone()[0]
    want = set()
    for (row,) in c.execute("SELECT row FROM lm_master WHERE tbl='TEST'"):
        x = {k.lower(): v for k, v in json.loads(row).items()}
        k = (x.get("group") or "") + (x.get("subgroup") or "") + (x.get("tgrpcod") or "")
        if re.match(r"^G\d\dS\d\dT\d\d$", k):
            want.add(k)
    tests = set(x for (x,) in c.execute("SELECT code FROM lm_code WHERE kind IN ('test', 'package')"))
    p95 = [m for (m,) in c.execute("SELECT member FROM lm_pack WHERE pack='G00S06T95' ORDER BY pos")]
    meta = dict(c.execute("SELECT k, v FROM lm_code_meta")); asof = dict(c.execute("SELECT k, v FROM lm_master_meta"))["asof"]
    kinds = dict(c.execute("SELECT code, kind FROM lm_code WHERE code IN ('G00S06T95', 'G02S01T91', 'G03S01')"))
    return (r["ok"] and tests == want and n >= len(want) and p95 == ["G06S02T27", "G02S02T91"] and meta["asof"] == asof == r["asof"] and meta["kit"] == "S1587_LAB_CODES"
            and kinds == {"G00S06T95": "package", "G02S01T91": "test", "G03S01": "part"} and md == lm_md5()), (r, len(tests), len(want), p95, meta, kinds)


def c2():
    """the same test: FT4 twice -- G06S02T04 kept, G06S02T27 to delete, the package holding it named; Vitamin B12 S.VIT.B12 to delete, VIT B12 kept"""
    D = dset()
    c = sqlite3.connect(os.environ["LAB_DB"])
    sw = c.execute("SELECT switch FROM lm_code_dup WHERE code='G06S02T27'").fetchone()
    b12 = [k for k, v in D.items() if "G02S02T40" in v]
    return (D.get("G06S02T04", {}).get("G06S02T27") == "delete" and D["G06S02T04"]["G06S02T04"] == "keep" and sw and "G00S06T95 ZZ HOLDER" in sw[0]
            and (not b12 or (D[b12[0]]["G02S02T40"] == "delete" and b12[0] == "G07S01T01"))), (D.get("G06S02T04"), sw, b12)


def c3():
    """the named pairs: KFT on its own (G00S06T11) kept, G00S02T09 to delete; the Screens' kidney / liver blocks are never to delete"""
    D = dset()
    never = [v.get(k) for v in D.values() for k in ("G00S02T13", "G00S02T14") if k in v]
    return D.get("G00S06T11", {}).get("G00S02T09") == "delete" and all(x == "keep" for x in never), (D.get("G00S06T11"), never)


def c3b():
    """PREFER and SAME: ferritin's right entry (G06S01T37, the hormone group) kept over the one with more bills and its unit; a second code of the Screens'
    kidney block, on more bills: the block is kept, the other code goes"""
    D = dset()
    k = [x for x, v in D.items() if "G00S02T13" in v]
    c = sqlite3.connect(os.environ["LAB_DB"]); w = c.execute("SELECT why FROM lm_code_dup WHERE code='G00S02T13'").fetchone()
    return (D.get("G06S01T37", {}).get("G01S01T36") == "delete" and k and k[0] == "G00S02T13" and D[k[0]] == {"G00S02T13": "keep", "G00S02T96": "delete"}
            and w and "Screens' own" in w[0]), (D.get("G06S01T37"), k and D[k[0]], w)


def c4():
    """what is not the same test: a urine line against a blood one, the glucometer sugar line, imaging, a short name at another rate, two packages of one name
    holding other tests; what is: SERUM / S. / LEVEL set aside, a short name at the same rate, an empty package of a package's name"""
    D = dset()
    g = lambda code: [k for k, v in D.items() if code in v]                # noqa: E731
    z = g("G02S01T91")
    return (z and set(D[z[0]]) == {"G02S01T91", "G02S02T91"} and not g("G03S05T91") and not g("G02S05T91") and not g("G16S01T91") and not g("G08S02T91") and not g("G08S02T92")
            and set(D.get(g("G08S02T93")[0] if g("G08S02T93") else "", {})) == {"G08S02T93", "G08S02T94"} and not g("G00S06T91") and not g("G00S06T92")
            and D.get("G00S06T94", {}).get("G00S06T93") == "delete" and not g("G03S01T91")), (z and D[z[0]], g("G08S02T93"), D.get("G00S06T94"))


def c5():
    """how often: a bill once per code, a cancelled bill not at all, the year back from the newest bill, the booked package too; the one used most kept"""
    c = sqlite3.connect(os.environ["LAB_DB"])
    u = dict((k, (a, b, l_)) for k, a, b, l_ in c.execute("SELECT code, bills_365, bills_all, last_bill FROM lm_code_use WHERE code IN ('G02S02T91', 'G02S01T91')"))
    D = dset(c)
    why = c.execute("SELECT why FROM lm_code_dup WHERE code='G02S02T91'").fetchone()[0]
    c.execute("UPDATE bill_tests SET booked='G00S06T94' WHERE refno=? AND code='G02S02T91'", (ub[0].split("|")[1],)); c.commit(); c.close()
    lcb()
    c = sqlite3.connect(os.environ["LAB_DB"])
    pk = c.execute("SELECT bills_365, bills_all FROM lm_code_use WHERE code='G00S06T94'").fetchone()
    c.execute("UPDATE bill_tests SET booked=NULL WHERE refno=?", (ub[0].split("|")[1],)); c.commit()
    return (u.get("G02S02T91", (0, 0, ""))[:2] == (1, 2) and u.get("G02S01T91", (0, 0, ""))[:2] == (1, 1) and D["G02S02T91"]["G02S01T91"] == "delete" and why.startswith("Kept: used most, 1 bill in the year")
            and pk == (1, 1)), (u, D.get("G02S02T91"), why, pk)


def c6():
    """S1590: two plain steps -- step 1 the packages to change (take out / put in), step 2 the codes free to delete now; a code a package still holds waits"""
    lcb()
    c = J.con()
    try:
        import lab_labmate as Z
        d = Z.read(c)
    finally:
        c.close()
    st1 = dict((q["pack"], q["out"]) for q in d["chg"])
    dl = [x for x, _n in d["del"]]
    return (st1.get("G00S06T95") == [("G06S02T27", "FREE THYROXINE ( FT4 )", "G06S02T04", "FREE THYROXINE(FT4)")] and "G06S02T27" not in dl and "G00S06T93" in dl
            and dl.index("G00S06T93") < len([x for x in dl if x.startswith("G00")]) and "G02S01T91" not in dl and "G00S06T91" in st1 and d["wait"] >= 2), (d["chg"][:4], dl[:8], d["wait"])


def c6b():
    """the page, the message, the Excel: step 1 and step 2 in plain words, no reasons or counts for support; his own login sees the reasons folded"""
    s, h = raw("manoj", P_)
    m = msg()
    st, b, _cd = file()
    sh, names = rows(b)
    s1 = sh[names.index("Step 1 Change packages")] if "Step 1 Change packages" in names else []
    s2 = sh[names.index("Step 2 Delete codes")] if "Step 2 Delete codes" in names else []
    t = text(h)
    return (s == 200 and "Step 1 \u00b7 Change these packages" in t and "Step 2 \u00b7 Delete these codes" in t and "Take out FREE THYROXINE ( FT4 ) G06S02T27" in t
            and ("'Step 1 Change packages'" in m or "take out G06S02T27 FREE THYROXINE ( FT4 ), put in G06S02T04 FREE THYROXINE(FT4)" in m) and "Delete " in m and "'Booking Allowed' to No" in m and any(r_[1:7] == ["G00S06T95", "ZZ HOLDER", "G06S02T27", "FREE THYROXINE ( FT4 )", "G06S02T04", "FREE THYROXINE(FT4)"] for r_ in s1)
            and not any("G00S02T09" in r_ or "G00S02T10" in r_ for r_ in s1)
            and "bill" not in m.lower().split("please take a backup")[0].split("change the tests inside")[-1] and "Kept:" not in m
            and s1 and s1[0][:4] == ["No.", "Package code", "Package", "Take out code"] and any("G06S02T27" in r_ for r_ in s1) and s2 and s2[0][:2] == ["No.", "Code to delete"]
            and "Same test, two codes" not in names and "Why these codes" in t and st == 200), (m[-900:], names, s1[:3], s2[:3])


def c6c():
    """support changes the package: at the next build it leaves step 1 and its old code moves to step 2; a package that holds the kept code already says so"""
    c = sqlite3.connect(os.environ["LAB_DB"])
    i, row = c.execute("SELECT i, row FROM lm_master WHERE tbl='profile' AND row LIKE '%G00S06T95%'").fetchone()
    c.execute("UPDATE lm_master SET row=? WHERE tbl='profile' AND i=?", (json.dumps({"Sub_code": "G00S06T95", "Test1": "G06S02T04", "Test2": "G02S02T91"}), i))
    i2, row2 = c.execute("SELECT i, row FROM lm_master WHERE tbl='profile' AND row LIKE '%G00S06T91%'").fetchone()
    c.execute("UPDATE lm_master SET row=? WHERE tbl='profile' AND i=?", (json.dumps({"Sub_code": "G00S06T91", "Test1": "G02S01T91", "Test2": "G02S02T91", "Test3": "G08S02T93"}), i2)); c.commit()
    try:
        lcb()
        cc = J.con()
        try:
            import lab_labmate as Z
            d = Z.read(cc)
        finally:
            cc.close()
    finally:
        c.execute("UPDATE lm_master SET row=? WHERE tbl='profile' AND i=?", (row, i)); c.execute("UPDATE lm_master SET row=? WHERE tbl='profile' AND i=?", (row2, i2)); c.commit(); lcb()
    st1 = dict((q["pack"], q["out"]) for q in d["chg"])
    dl = [x for x, _n in d["del"]]
    return ("G00S06T95" not in st1 and "G06S02T27" in dl and st1.get("G00S06T91") == [("G02S01T91", "SERUM ZZTESTALB", "", "S. ZZTESTALB LEVEL")]), (d["chg"][:4], dl[:10])


def c6d():
    """Tests inside packages never asks support to put in a code that step 2 deletes"""
    c = J.con()
    try:
        import lab_labmate as Z
        d = Z.read(c)
    finally:
        c.close()
    gone = set(x[0] for g in d["dup"] for x in g["drop"])
    bad = [(p["code"], k) for p in d["packs"] for k, _n in p["in"] + p["after"] if k in gone]
    return not bad, bad


def c7():
    """our own list (his login only): every line is a test of a package of ours with no Labmate code or only a code to delete, never a test that has its code"""
    c = J.con()
    try:
        import lab_labmate as Z
        d = Z.read(c)
    finally:
        c.close()
    import lab_master as LM
    c = J.con()
    try:
        M = LM.master(c)
    finally:
        c.close()
    by_name = {}
    for p in M["packs"]:
        for i in p["tests"]:
            t = M["by"].get(i)
            if t:
                by_name.setdefault(t["name"], []).append(t)
    drop = set(x[0] for g in d["dup"] for x in g["drop"])
    ok = d["ours"] and all(k in ("none", "deleted") for _n, _p, k, _t in d["ours"]) and all(not (k == "deleted" and not t) for _n, _p, k, t in d["ours"])
    ok = ok and all(all(not tt.get("lm") for tt in by_name[n]) if k == "none" else all(tt.get("lm") and all(x[0] in drop for x in tt["lm"]) for tt in by_name[n]) for n, _p, k, _t in d["ours"])
    s1, h1 = raw("manoj", P_)
    s2, h2 = raw("bhawna", P_)
    return (ok and (("Our own list" in h1) == bool(d["ours"])) and s1 == 200 and s2 == 200), (d["ours"][:5], s2)


def c8():
    """built again: the same tables, nothing doubled; Labmate's tables untouched"""
    md = lm_md5()
    def snap():
        c = sqlite3.connect(os.environ["LAB_DB"])
        return [hashlib.md5(repr(c.execute("SELECT * FROM %s ORDER BY 1, 2" % t).fetchall()).encode()).hexdigest() for t in ("lm_code", "lm_pack", "lm_code_use", "lm_code_dup")]
    a = snap(); lcb(); b = snap(); lcb(); cc = snap()
    return a == b == cc and md == lm_md5(), (a, b, cc)


def c9():
    """before the first build (no table) the page opens as before, without the list"""
    c = sqlite3.connect(os.environ["LAB_DB"])
    c.execute("ALTER TABLE lm_code_dup RENAME TO lm_code_dup_x"); c.commit()
    try:
        s, h = raw("manoj", P_)
    finally:
        c.execute("ALTER TABLE lm_code_dup_x RENAME TO lm_code_dup"); c.commit()
    return s == 200 and "Same test, more than one code" not in h and "Traceback" not in h, s


def m4():
    """a read of Labmate builds the tables too; the codes failing never fails the read"""
    M0, N0 = mload(); db = os.path.join(MH, "m4.db")
    def good(path, want):
        if not want:
            return {"__schema__": {"TEST": {}, "profile": {}}}
        return {"TEST": {"Group": ["G06", "G06"], "subgroup": ["S02", "S02"], "Tgrpcod": ["T04", "T27"], "Desc": ["FREE THYROXINE(FT4)", "FREE THYROXINE ( FT4 )"], "Charge": ["440", "440"]},
                "profile": {"Sub_code": ["G00S06T99"], "Test1": ["G06S02T27"]}}
    code, line = N0.run(by="manoj", reader=good, db=db); st = json.load(open(N0.STATUS))
    c = sqlite3.connect(db); n = c.execute("SELECT COUNT(*) FROM lm_code").fetchone()[0]; dd = c.execute("SELECT code, role FROM lm_code_dup ORDER BY role DESC").fetchall(); c.close()
    import lab_codes as C
    keep = C.build
    C.build = lambda **kw: (_ for _ in ()).throw(sqlite3.OperationalError("database is locked"))
    try:
        code2, line2 = N0.run(by="manoj", reader=good, db=os.path.join(MH, "m5.db")); st2 = json.load(open(N0.STATUS))
    finally:
        C.build = keep
    return (code == 0 and st["state"] == "done" and st["codes"] == 2 and st["dups"] == 1 and "codes 2, same test twice 1" in line and n == 2 and dd == [("G06S02T04", "keep"), ("G06S02T27", "delete")]
            and code2 == 0 and st2["state"] == "done" and st2["codes_why"] == "OperationalError" and "codes NOT made" in line2), (code, line, st, dd, code2, line2, st2)


def k1():
    """S1591: the Screens' kidney block (G00S02T13) loses the four protein tests; KFT alone (G00S06T11) gains them -- both asked in 'Tests inside packages'"""
    c = sqlite3.connect(os.environ["LAB_DB"])
    c.execute("INSERT INTO lm_master VALUES ('profile', 99001, ?)", (json.dumps({"Sub_code": "G00S06T11", "Test1": "G02S01T09", "Test2": "G02S01T10", "Test3": "G02S01T31", "Test4": "G02S01T32", "Test5": "G02S01T76"}),))
    c.commit(); c.close()
    lcb(); J._TM["sig"] = None                                             # the test master's cache goes by Labmate's copy, which the walk does not change
    P = packs_()
    PR = ["G02S01T16", "G02S01T17", "G02S01T18", "G02S01T19"]
    a, b = P.get("G00S02T13"), P.get("G00S06T11")
    return (a is not None and all(x in a[1] for x in PR) and b is not None and all(x in b[2] for x in PR) and not any(x in a[2] for x in PR)), (a, b)


def k2():
    """the message or its Excel carries both; our own model no longer counts the proteins twice in a Screen"""
    st, bb, _cd = file()
    sh, names = rows(bb)
    tp = sh[names.index("Tests in packages")] if "Tests in packages" in names else []
    m = msg()
    hit = lambda code: any(code in r_ for r_ in tp) or code in m                      # noqa: E731
    import lab_master as LM
    c = J.con()
    try:
        M = LM.master(c)
    finally:
        c.close()
    two = {}
    for p in M["packs"]:
        if p["key"].lower().startswith("screen"):
            out, act, ex, cov = LM.incl(p["tests"], M["by"])
            two[p["key"]] = sorted(k for k in LM.twice(act) if k in ("lm:G02S01T16", "lm:G02S01T17", "lm:G02S01T18", "lm:G02S01T19"))
    c = sqlite3.connect(os.environ["LAB_DB"]); c.execute("DELETE FROM lm_master WHERE tbl='profile' AND i=99001"); c.commit(); c.close(); lcb(); J._TM["sig"] = None
    return (st == 200 and hit("G00S02T13") and hit("G00S06T11") and two and not any(two.values())), (names, two, [r_ for r_ in tp if "G00S06T11" in r_][:3])


for nm_, fn_ in (("C1", c1), ("C2", c2), ("C3", c3), ("C3b", c3b), ("C4", c4), ("C5", c5), ("C6", c6), ("C6b", c6b), ("C6c", c6c), ("C6d", c6d), ("C7", c7), ("C8", c8), ("C9", c9), ("M4", m4), ("K1", k1), ("K2", k2)):
    safe(nm_, fn_)
safe("D1", lambda: ([raw(u, P_)[0] for u in ("manoj", "bhawna", "shivani", "ranjit", "")] == [200, 200, 403, 403, 403] and MD1 == lm_md5(), "doors, or Labmate's tables"))

# ---- S1595: the report check, kit 1 -- Labmate's notes on our packages' tests (TestComment in lm_master) and the order of the tests (lm_pack); S1591's checks above kept
L = sqlite3.connect(os.environ["LAB_DB"])
NT = lambda i, g, s, t, nm, txt, auto="True", kind="C": json.dumps({"ID": str(i), "Gcode": g, "Subgroup": s, "Testcode": t, "CommentName": nm, "CommentType": kind,      # noqa: E731
                                                                      "PrintYN": auto, "PrintInProfileYN": "False", "CommentDetails": txt})
HBN = ("INTERPRETATION : Non diabetic below 5.7 %%. Diabetes melitus 6.5 %% and above.\r\nGood managment keeps it below 7.0 %%. Fasting sugar 126 mg/dl and above "
       "is diabetic.") .replace("%%", "%")
B12N = "Methul Melonic acid is raised in B12 deficiency.Low values cannot be use alone to say deficiency ; repeat after 3 months."
VDN = "{\\rtf1\\ansi{\\fonttbl{\\f0 Arial;}}\\f0 Levels below 20 ng/ml should be consider deficient.\\par 30 to 100 is  biololgically  normal.}"
CLEAN = "Creatinine is read with the patient's age and weight."
OTHER = "Culture report: no growth after 48 hours of incubation."
L.executemany("INSERT INTO lm_master VALUES ('TestComment',?,?)", [
    (1, NT(11, "G01", "S03", "T18", "Comment1", HBN)), (2, NT(12, "G02", "S02", "T40", "Comment1", B12N)), (3, NT(13, "G06", "S01", "T35", "Comment1", VDN)),
    (4, NT(14, "G02", "S01", "T10", "Comment1", CLEAN, "False")), (5, NT(15, "G09", "S01", "T01", "NO GROWTH", OTHER, "False")),
    (6, json.dumps({"id": "16", "gcode": "G06", "subgroup": "S02", "testcode": "T03", "commentname": "Comment1", "commenttype": "C", "printyn": "true",
                    "printinprofileyn": "false", "commentdetails": "The thyriod  result is read with FT4."}))])
L.commit()
L.close()
lcb()
J._TM["sig"] = None
MD5_A = lm_md5()
RCP = "/finance/lab/tools/labmate/report"


def rc_mod():
    import importlib
    import lab_report_check as RC
    return importlib.reload(RC)


def r1():
    """the words: Labmate's known misspellings, a phrase, a unit, spacing; every number kept; a clean note left alone"""
    RC = rc_mod()
    f, s = RC.check(HBN)
    f2, s2 = RC.check(B12N)
    f3, s3 = RC.check(CLEAN)
    nums = lambda x: re.findall(r"\d+(?:\.\d+)?", x)                       # noqa: E731
    ok = (s and "mellitus" in s and "management" in s and "mg/dL" in s and "melitus" not in s and nums(s) == nums(HBN)
          and s2 and "methylmalonic" in s2.lower() and "cannot be used" in s2 and "deficiency. Low" in s2 and "deficiency;" in s2 and nums(s2) == nums(B12N)
          and f3 == [] and s3 is None and any(k == "units" for k, _w in f) and any(k == "grammar" for k, _w in f2))
    return ok, (f, s, f2, s2, f3, s3)


def r2():
    """a note Labmate keeps as rich text reads as its plain words"""
    RC = rc_mod()
    t = RC.rtf_text(VDN)
    f, s = RC.check(t)
    return ("rtf" not in t and "Arial" not in t and "\\" not in t and t.startswith("Levels below 20") and "\n30 to 100" in t and s and "should be considered" in s and "biologically" in s
            and "ng/mL" in s), (t, f, s)


def r3():
    """the agreed order: in order no line; a later section first, a test out of place inside its section, both named; interpretation and unknown tests left"""
    RC = rc_mod()
    nm = {"A": ("COMPLETE HAEMOGRAM",), "B": ("BLOOD SUGAR FASTING",), "C": ("GLYCOSYLATED HAEMOGLOBIN (HBA1c)",), "D": ("BLOOD UREA",), "E": ("SERUM POTASSIUM",),
          "F": ("SERUM CREATININE",), "G": ("INTERPRETATION",), "H": ("ZZ UNKNOWN",), "I": ("VITAMIN D",), "J": ("S.VIT.B12",), "U": ("Colour",)}
    good = RC.order_findings([(k, "x") for k in ("A", "B", "C", "D", "F", "E", "G", "H", "J", "I")], nm)
    bad = RC.order_findings([(k, "x") for k in ("A", "C", "B", "D", "E", "F", "I", "J", "H", "G")], nm)
    sec = [RC.place(c, n) for c, n in (("G03S01T03", "Colour"), ("G01S03T18", "GLYCOSYLATED HAEMOGLOBIN (HBA1c)"), ("G02S02T10", "L D L CHOLESTEROL"), ("G02S02T12", "TOTAL CHOLESTEROL/HDL RATIO"),
                                       ("G02S02T09", "V L D L"), ("G01S05T01", "Neutrophils"), ("G02S01T17", "SERUM ALBUMIN"), ("G03S02T02", "Albumin"), ("G06S02T04", "FREE THYROXINE(FT4)"))]
    return (good == [] and [b[0] for b in bad] == ["B", "F", "J"] and "Diabetes" in bad[0][4] and sec == [(9, 0), (2, 2), (5, 3), (5, 5), (5, 4), (1, 2), (4, 6), (9, 1), (6, 1)]), (good, bad, sec)


def r4():
    """his page: D lists the notes of our packages' tests with their findings (the outside one only counted); E names the Screen whose sugar stands after HbA1c"""
    s, h = raw("manoj", RCP)
    t = text(h)
    return (s == 200 and "D \u00b7 Notes printed with the report" in t and "Spelling: melitus \u2192 mellitus" in t and "Methul" in t and "Grammar" in t
            and "no growth after 48 hours" not in t and "Other notes in Labmate, on tests outside our packages: 1" in t and "E \u00b7 Order of the tests" in t
            and re.search(r"BLOOD SUGAR FASTING G02S01T02 stands after GLYCOSYLATED", t) is not None and re.search(r"G00S02T13 \d+ tests", t) is not None and "<script>alert(1)" not in h), t[:2500]


def r5():
    """who opens it: him and Dr Bhawna; the staff, reception and no login not"""
    return [raw(u, RCP)[0] for u in ("manoj", "bhawna", "shivani", "ranjit", "")] == [200, 200, 403, 403, 403], "doors"


def post(u, **j):
    WHO["user"] = u
    r = cl.post(RCP + "/do", json=j)
    return r.status_code, (r.get_json(silent=True) or {})


def r6():
    """a proposal, a changed screen refused, her OK, support's card on the For Labmate page, and the line gone once Labmate holds the text"""
    RC = rc_mod()
    _f, sug = RC.check(B12N)
    a = post("manoj", act="propose", code="G02S02T40", cid="12", text=sug)
    s1, t1 = raw("manoj", RCP)
    b = post("bhawna", act="approve", code="G02S02T40", cid="12", text=sug + " Changed.")
    c = post("bhawna", act="approve", code="G02S02T40", cid="12", text=sug)
    s2, h2 = raw("manoj", "/finance/lab/tools/labmate")
    t2 = text(h2)
    row = q("SELECT state, by_whom, ok_by FROM lab_note_fix WHERE code='G02S02T40' AND cid='12' AND state='approved'")
    L2 = sqlite3.connect(os.environ["LAB_DB"])
    i = L2.execute("SELECT i FROM lm_master WHERE tbl='TestComment' AND i=2").fetchone()[0]
    L2.execute("UPDATE lm_master SET row=? WHERE tbl='TestComment' AND i=?", (NT(12, "G02", "S02", "T40", "Comment1", sug.replace(" ", "  ")), i))
    L2.commit()
    L2.close()
    s3, h3 = raw("manoj", "/finance/lab/tools/labmate")
    s4, h4 = raw("manoj", RCP)
    return (a == (200, {"ok": True}) and "Proposed \u00b7 waits for Dr Bhawna's OK" in text(t1) and b[0] == 400 and c == (200, {"ok": True}) and row == [("approved", "manoj", "bhawna")]
            and s2 == 200 and "Notes to change in Labmate \u00b7 1" in t2 and "methylmalonic" in t2.lower() and "Report fixes: the notes and the order" in t2
            and s3 == 200 and "Notes to change in Labmate" not in text(h3) and "Done: Labmate shows it" in text(h4)), (a, b, c, row, t2[:600])


def r7():
    """the door refuses: another login, no JSON, an unknown act, a note not in Labmate, an empty or unchanged wording, an OK with nothing proposed"""
    WHO["user"] = "manoj"
    nj = cl.post(RCP + "/do", data="x").status_code
    got = [post("shivani", act="propose", code="G01S03T18", cid="11", text="x")[0], nj, post("manoj", act="zap", code="G01S03T18", cid="11", text="x")[0],
           post("manoj", act="propose", code="G01S03T99", cid="11", text="x")[0], post("manoj", act="propose", code="G01S03T18", cid="11", text="  ")[0],
           post("manoj", act="propose", code="G01S03T18", cid="11", text=HBN.replace("\r\n", "\n"))[0], post("bhawna", act="approve", code="G02S01T10", cid="14", text="")[0]]
    return got == [403, 415, 400, 400, 400, 400, 400], got


def r8():
    """Labmate's own tables are not written by any of it; the For Labmate page stands; the door mounted"""
    import lab_door as LDR
    s, _h = raw("bhawna", "/finance/lab/tools/labmate")
    return (MD5_A == MD5_B and s == 200 and getattr(LDR, "S1595_FAILED", "x") is None), (MD5_A == MD5_B, s, getattr(LDR, "S1595_FAILED", "x"))


for nm_, fn_ in (("N1", r1), ("N2", r2), ("N3", r3), ("N4", r4), ("N5", r5), ("N7", r7)):
    safe(nm_, fn_)
MD5_B = lm_md5()
safe("N8", r8)
safe("N6", r6)



# ---- S1598: a code to delete that Labmate shows ticked 'Test not in use' is done; the notes check's own words (S1595's N1-N8 above kept)
def n9():
    """a code of Step 2 ticked 'not in use' in Labmate leaves Step 2, the message and the page; the others stay; Why these codes no longer counts it"""
    import importlib
    import lab_labmate as LL
    LL = importlib.reload(LL)
    c = J.con()
    try:
        d0 = LL.read(c)
    finally:
        c.close()
    dl0 = [x for x, _n in d0["del"]]
    if not dl0:
        return False, ("no code in Step 2 to begin with", d0["chg"])
    x = dl0[0]
    L3 = sqlite3.connect(os.environ["LAB_DB"])
    hit = 0
    for i, row in L3.execute("SELECT i, row FROM lm_master WHERE tbl='TEST'").fetchall():
        r = json.loads(row)
        if (r.get("Group", "") + r.get("subgroup", "") + r.get("Tgrpcod", "")) == x:
            r["TestNotInUse"] = "True"
            L3.execute("UPDATE lm_master SET row=? WHERE tbl='TEST' AND i=?", (json.dumps(r), i))
            hit += 1
    L3.commit()
    L3.close()
    lcb()
    J._TM["sig"] = None
    c = J.con()
    try:
        d1 = LL.read(c)
    finally:
        c.close()
    dl1 = [k for k, _n in d1["del"]]
    s, h = raw("manoj", "/finance/lab/tools/labmate")
    t = text(h)
    step2 = t.split("Delete these codes")[1][:3000] if "Delete these codes" in t else ""
    done = [k for g in d1["dup"] for k, *_r in g.get("done", [])]
    return (hit >= 1 and x not in dl1 and set(dl1) == set(dl0) - {x} and x in done and x not in LL.message(d1) and s == 200 and x not in step2), (x, dl0, dl1, done)


def n10():
    """the notes check after the live read: 'liner' named, never turned into 'linear'; HbAIC / Hb Alc; mgm, pgm, Iu units; a fixed value; a result word; a range table left"""
    RC = rc_mod()
    f1, s1 = RC.check("hydroxylations in liner and kidney")
    f2, s2 = RC.check("Values above 220 mgm/dl, CRP 10 mgm/L, B12 167 pgm/ml, RA 30-50 Iu//ml")
    f3, s3 = RC.check("HbAIC (GLYCOSYLATED). Heamoglobin Alc or Hb Alc correlates")
    f4, _s4 = RC.check("Patient's Value = 150 pg/mL.")
    f5, _s5 = RC.check("Antibody Test for HIV I & II : NON REACTIVE")
    f6, _s6 = RC.check("ANTI HCV Positive Negative")
    f7, _s7 = RC.check("Below 30 IU/mL = Negative\nAbove 100 IU/mL = Highly raised")
    k = lambda f: [x for x, _w in f]                                       # noqa: E731
    return (k(f1) == ["spelling"] and s1 is None and s2 == "Values above 220 mg/dL, CRP 10 mg/L, B12 167 pg/mL, RA 30-50 IU/mL" and s3 and "HbA1c (GLYCOSYLATED)" in s3
            and "Haemoglobin A1c or HbA1c" in s3 and "value" in k(f4) and "result" in k(f5) and "result" in k(f6) and k(f7) == []), (f1, s1, s2, s3, f4, f5, f6, f7)


safe("N10", n10)
safe("N9", n9)



# ---- S1601: 'Booking Allowed' No in Labmate is done, as 'not in use' is (S1598's N9, N10 above kept)
def n11():
    """a Step 2 code set to Booking No leaves Step 2, the message and the page; one set to Booking Yes stays; the page and message ask for Booking No"""
    import importlib
    import lab_labmate as LL
    LL = importlib.reload(LL)
    c = J.con()
    try:
        d0 = LL.read(c)
    finally:
        c.close()
    dl0 = [x for x, _n in d0["del"]]
    if len(dl0) < 2:
        return False, ("fewer than two codes in Step 2", dl0)
    x, y = dl0[0], dl0[1]
    L4 = sqlite3.connect(os.environ["LAB_DB"])
    hit = 0
    for i, row in L4.execute("SELECT i, row FROM lm_master WHERE tbl='TEST'").fetchall():
        r = json.loads(row)
        k = r.get("Group", "") + r.get("subgroup", "") + r.get("Tgrpcod", "")
        if k in (x, y):
            r["Booking"] = "No" if k == x else "Yes"
            L4.execute("UPDATE lm_master SET row=? WHERE tbl='TEST' AND i=?", (json.dumps(r), i))
            hit += 1
    L4.commit()
    L4.close()
    J._TM["sig"] = None
    c = J.con()
    try:
        d1 = LL.read(c)
    finally:
        c.close()
    dl1 = [k for k, _n in d1["del"]]
    s, h = raw("manoj", "/finance/lab/tools/labmate")
    t = text(h)
    step2 = t.split("Delete these codes")[1][:3000] if "Delete these codes" in t else ""
    m = LL.message(d1)
    return (hit == 2 and x not in dl1 and y in dl1 and set(dl1) == set(dl0) - {x} and x not in m and x not in step2 and "'Booking Allowed' to No" in step2
            and "'Booking Allowed' to No instead" in m and "Never rename it" in t), (x, y, dl0, dl1)


safe("N11", n11)




# ---- S1602: the TEST patient run -- the staff sheet of a package and the check of a TEST bill's lines (S1601's N11 and all before kept)
TRP = "/finance/lab/tools/labmate/report/testrun"
L5 = sqlite3.connect(os.environ["LAB_DB"])
_bcols = [r[1] for r in L5.execute("PRAGMA table_info(bills)")]


def _bill(ref, name, day, booked):
    d = dict.fromkeys(_bcols)
    d.update(source="labpc", refno=ref, bill_date=day, fy=fy(day), srlno=ref[-3:], name=name, age="40 Y", sex="M", cancelled=0, asof=day + " 10:00:00")
    L5.execute("INSERT OR REPLACE INTO bills (%s) VALUES (%s)" % (",".join(_bcols), ",".join("?" * len(_bcols))), [d[k] for k in _bcols])
    L5.execute("INSERT OR REPLACE INTO bill_tests (source, refno, code, reported, asof) VALUES ('labpc',?,?,NULL,?)", (ref, booked, day + " 10:00:00"))


def _lines(ref, booked, rows, day):
    """rows: (code, value, unit, from, to) -- in the order Labmate makes them"""
    L5.execute("DELETE FROM lm_results WHERE source='labpc' AND refno=?", (ref,))
    for k, (code, v, u, a, b) in enumerate(rows):
        L5.execute("INSERT INTO lm_results VALUES ('labpc',?,?,?,?,?,?,?,NULL,NULL,'lab1','Y',?,?)", (ref, str(7000 + k), code, v, u, a, b, booked, day + " 11:00:00"))


CBC_H = (("G01S01T02", "13.%d", "g/dL", "12.0", "16.0"), ("G01S01T03", "76%d0", "/cumm", "4000", "11000"), ("G01S05T01", "6%d", "%", "40", "75"), ("G01S05T02", "2%d", "%", "20", "45"),
         ("G01S05T03", "%d", "%", "1", "6"), ("G01S05T04", "5", "%", "2", "10"), ("G01S05T05", "0", "%", "0", "1"), ("G01S05T06", "", "", "", ""), ("G01S01T24", "2.4%d", "lakh/cumm", "1.50", "4.50"))
URI_H = (("G03S01T03", "PALE YELLOW", "", "", ""), ("G03S01T05", "1.01%d", "", "1.005", "1.030"), ("G03S01T06", "6.%d", "", "4.5", "8.0"), ("G03S02T02", "NIL", "", "", ""),
         ("G03S02T03", "NIL", "", "", ""), ("G03S03T01", "2-3", "/hpf", "", ""), ("G03S03T08", "", "", "", ""))
KFT_H = (("G02S01T09", "2%d", "mg/dl", "15", "45"), ("G02S01T10", "0.9%d", "mg/dl", "0.60", "1.40"), ("G02S01T31", "13%d", "mEq/L", "135", "145"), ("G02S01T32", "4.%d", "mEq/L", "3.5", "5.1"),
         ("G02S01T16", "7.%d", "g/dl", "6.0", "8.0"), ("G02S01T17", "4.%d", "g/dl", "3.5", "5.0"), ("G02S01T18", "2.%d", "g/dl", "2.0", "3.5"), ("G02S01T19", "1.4%d", "", "1.00", "2.00"))
PRE_H = (("G02S01T06", "11%d", "mg/dl", "70", "140"), ("G08S01T26", "NON REACTIVE", "", "", ""), ("G08S01T93", "NON REACTIVE", "", "", ""), ("G08S02T13", "NEGATIVE", "", "", ""))
for k in range(6):                                                        # made-up real patients: what Labmate's lines of each test look like
    day = iso(30 - k)
    _bill("ZZ9%03d" % k, "ZZ MADEUP %d" % k, day, "G00S01T09")
    _lines("ZZ9%03d" % k, "G00S01T09", [(c, (v % (k % 9)) if "%d" in v else v, u, a, b) for c, v, u, a, b in CBC_H], day)
    _bill("ZZ8%03d" % k, "ZZ MADEUP U%d" % k, day, "G03S01")
    _lines("ZZ8%03d" % k, "G03S01", [(c, (v % (k % 9)) if "%d" in v else v, u, a, b) for c, v, u, a, b in URI_H], day)
    _bill("ZZ7%03d" % k, "ZZ MADEUP K%d" % k, day, "G00S02T13")
    _lines("ZZ7%03d" % k, "G00S02T13", [(c, (v % (k % 9)) if "%d" in v else v, u, a, b) for c, v, u, a, b in KFT_H + URI_H], day)
    _bill("ZZ6%03d" % k, "ZZ MADEUP P%d" % k, day, "G00S06T09")
    _lines("ZZ6%03d" % k, "G00S06T09", [(c, (v % (k % 9)) if "%d" in v else v, u, a, b) for c, v, u, a, b in CBC_H + PRE_H + KFT_H[:2]], day)
L5.commit()
MD5_C = lm_md5()


def sheet_rows(p):
    r = q("SELECT rows FROM lab_test_sheet WHERE pack=? AND state='current' ORDER BY id DESC LIMIT 1", p)
    return json.loads(r[0][0]) if r else None


def n12():
    """the staff's sheet of KFT: Hindi, made once and kept; every typed value different; one high and one low in kidney; globulin and A/G worked out from protein and
    albumin; the urine parts opened into their tests; a heading line left out"""
    s1, h1 = raw("ranjit", TRP + "/sheet?p=G00S02T13")
    rows = sheet_rows("G00S02T13")
    s2, h2 = raw("bhawna", TRP + "/sheet?p=G00S02T13")
    n = q("SELECT count(*) FROM lab_test_sheet WHERE pack='G00S02T13'")[0][0]
    if not rows:
        return False, (s1, text(h1)[:600])
    by = dict((r["code"], r) for r in rows)
    typed = [r["value"] for r in rows if r["kind"] == "num"]
    kid = [r["mark"] for r in rows if r["sec"] == 3 and r["kind"] == "num"]
    tp, al, gl, ag = (float(by[k]["value"]) for k in ("G02S01T16", "G02S01T17", "G02S01T18", "G02S01T19"))
    t1 = text(h1)
    tb = lambda h: h.split("<table class='tr'>")[1].split("</table>")[0] if "<table class='tr'>" in h else None     # noqa: E731
    return (s1 == 200 and s2 == 200 and tb(h1) and tb(h1) == tb(h2) and n == 1 and "TEST" in t1 and "हर वैल्यू ठीक वैसी ही टाइप करें" in t1 and len(typed) == len(set(typed)) and len(typed) >= 6
            and "H" in kid and "L" in kid and by["G02S01T18"]["kind"] == "calc" and abs(gl - (tp - al)) < 0.051 and abs(ag - al / gl) < 0.006
            and by["G03S01T03"]["value"] == "PALE YELLOW" and by["G03S01T05"]["kind"] == "num" and by["G03S01T05"]["value"].startswith("1.0") and "G03S03T08" in by
            and by["G03S03T08"]["kind"] == "blank" and "G03S03T08" not in t1 and by["G02S01T10"]["value"].count(".") == 1 and len(by["G02S01T10"]["value"].split(".")[1]) == 2
            and "<script>alert" not in h1), (s1, n, [(r["code"], r["kind"], r["value"], r["mark"]) for r in rows])


def n13():
    """the pre-operative package: the haemogram Labmate's list does not open is opened from the lines booked under it; the DLC adds to 100; the word tests carry their
    usual word"""
    s, h = raw("manoj", TRP + "/sheet?p=G00S06T09")
    rows = sheet_rows("G00S06T09") or []
    by = dict((r["code"], r) for r in rows)
    dl = [float(by[k]["value"]) for k in ("G01S05T01", "G01S05T02", "G01S05T03", "G01S05T04", "G01S05T05") if k in by]
    return (s == 200 and "G01S01T02" in by and "G00S01T09" not in by and len(dl) == 5 and abs(sum(dl) - 100) < 0.01 and by["G08S01T26"]["value"] == "NON REACTIVE"
            and by["G08S02T13"]["value"] == "NEGATIVE" and by["G01S01T24"]["value"].count(".") == 1), [(r["code"], r["kind"], r["value"]) for r in rows]


def _test_bills():
    k = dict((r["code"], r) for r in sheet_rows("G00S02T13"))
    lines = []
    for code in [r["code"] for r in sheet_rows("G00S02T13")]:
        r = k[code]
        if r["kind"] == "blank" or code == "G02S01T32":                     # potassium left out: A missing
            continue
        v = r["value"]
        if code == "G02S01T09":
            v = k["G02S01T10"]["value"]                                      # urea and creatinine typed in each other's row: C wrong row
        elif code == "G02S01T10":
            v = k["G02S01T09"]["value"]
        elif code == "G02S01T18":
            v = "9.9"                                                          # globulin worked out otherwise
        unit = "" if code == "G02S01T17" else ("mgm/dl" if code == "G02S01T31" else "x")
        a, b = ("", "") if code == "G02S01T16" else ("1", "99")
        lines.append((code, v, unit, a, b))
        if code == "G02S01T31":
            lines.append((code, v, unit, a, b))                               # sodium twice: B
    lines.append(("G02S01T11", "5.1", "mg/dl", "3.5", "7.2"))                 # uric acid that is not the package's: A extra
    _bill("TT0001234", "TEST", iso(0), "G00S02T13")
    _lines("TT0001234", "G00S02T13", lines, iso(0))
    pk = dict((r["code"], r) for r in sheet_rows("G00S06T09"))
    good = [(r["code"], r["value"], r["unit"] or "x", "1" if r["lo"] is None else str(r["lo"]), "99" if r["hi"] is None else str(r["hi"])) for r in sheet_rows("G00S06T09") if r["kind"] != "blank"]
    _bill("TT0005678", "test", iso(0), "G00S06T09")
    _lines("TT0005678", "G00S06T09", good, iso(0))
    _bill("TT0009999", "TESTER KUMAR", iso(0), "G00S02T13")                  # a real name that starts with TEST: never read as a TEST bill
    _lines("TT0009999", "G00S02T13", [("G02S01T09", "1", "x", "1", "2")], iso(0))
    L5.commit()
    return pk


def n14():
    """his page: KFT's TEST bill shows each fault by its letter, the pre-operative one comes clean; only the last four of a bill number; a bill named TESTER not read"""
    _test_bills()
    s, h = raw("manoj", TRP)
    t = text(h)
    kft = t.split("KIDNEY FUNCTION TESTS - KFT G00S02T13")[1].split("Package")[0] if "KIDNEY FUNCTION TESTS - KFT G00S02T13" in t else ""
    pre = t.split("PREOPERATIVE PACKAGE G00S06T09")[1][:700] if "PREOPERATIVE PACKAGE G00S06T09" in t else ""
    want = ("Missing: the package holds this test", "SERUM POTASSIUM", "Twice: 2 lines of this test", "Extra: a line on the TEST report", "SERUM URIC ACID",
            "is the value meant for SERUM CREATININE", "is the value meant for BLOOD UREA", "No unit prints (Labmate's lines of this test carry g/dl)", "No normal range prints", "Worked out as 9.9",
            "The unit is written mgm/dl", "\u20261234")
    miss = [w for w in want if w not in kft]
    return (s == 200 and not miss and "Every line as the sheet" in pre and "\u20265678" in pre and "TT0001234" not in h and "\u20269999" not in t
            and "Bills named TEST found: 2" in t), (miss, pre[:900], t[:600])


def n15():
    """who opens what: his page him and Dr Bhawna; the staff sheet the lab staff too (not reception); no login nothing"""
    a = [raw(u, TRP)[0] for u in ("manoj", "bhawna", "shivani", "ranjit", "")]
    b = [raw(u, TRP + "/sheet?p=G00S02T13")[0] for u in ("manoj", "bhawna", "ranjit", "shivani", "")]
    c = raw("manoj", TRP + "/sheet?p=G99ZZZZZ")
    return a == [200, 200, 403, 403, 403] and b == [200, 200, 200, 403, 403] and c[0] == 200 and "नहीं मिला" in text(c[1]), (a, b, c[0])


def tpost(u, **j):
    WHO["user"] = u
    r = cl.post(TRP + "/do", json=j)
    return r.status_code, (r.get_json(silent=True) or {})


def n16():
    """a new sheet: refused to the staff, to no JSON, to an unknown act or package; his makes the old one old and a new one current"""
    WHO["user"] = "manoj"
    nj = cl.post(TRP + "/do", data="x").status_code
    got = [tpost("shivani", act="renew", p="G00S02T13")[0], nj, tpost("manoj", act="zap", p="G00S02T13")[0], tpost("manoj", act="renew", p="G00S99T99")[0]]
    ok = tpost("bhawna", act="renew", p="G00S06T09")
    st = q("SELECT state FROM lab_test_sheet WHERE pack='G00S06T09' ORDER BY id")
    nr = dict((r["code"], r) for r in sheet_rows("G00S06T09") or [])                    # the TEST bills' own lines ('x' units) never teach the new sheet
    return got == [403, 415, 400, 400] and ok == (200, {"ok": True}) and [x[0] for x in st] == ["old", "current"] and nr.get("G08S01T26", {}).get("unit") == "" and nr["G02S01T09"]["unit"] == "mg/dl", (got, ok, st)


def n17():
    """Labmate's own tables not written by the run; the Report fixes page leads to it; the door mounted"""
    import lab_door as LDR
    s, h = raw("manoj", RCP)
    _b = lm_md5()
    return (MD5_D == lm_md5() and s == 200 and "Open the TEST patient run" in text(h) and getattr(LDR, "S1602_FAILED", "x") is None
            and getattr(LDR, "S1595_FAILED", "x") is None), (MD5_D == lm_md5(), s, getattr(LDR, "S1602_FAILED", "x"))


def n18():
    """the made-up sums: a sheet for a range '< x' and '> x' and none; the values of a section stay apart; a mark is high above, low below"""
    import importlib
    import lab_test_run as TR
    TR = importlib.reload(TR)
    rows = [{"code": "A", "name": "A", "sec": 3, "kind": "num", "lo": 15.0, "hi": 45.0, "dec": 0, "i": 0, "median": None},
            {"code": "B", "name": "B", "sec": 3, "kind": "num", "lo": 0.6, "hi": 1.4, "dec": 2, "i": 1, "median": None},
            {"code": "C", "name": "C", "sec": 3, "kind": "num", "lo": None, "hi": 200.0, "dec": 0, "i": 2, "median": None},
            {"code": "D", "name": "D", "sec": 3, "kind": "num", "lo": 40.0, "hi": None, "dec": 0, "i": 3, "median": None},
            {"code": "E", "name": "E", "sec": 3, "kind": "num", "lo": None, "hi": None, "dec": 1, "i": 4, "median": 7.25}]
    TR._values(rows)
    v = [r["value"] for r in rows]
    mk = [TR.mark(r["value"], r["lo"], r["hi"]) for r in rows]
    return (len(set(v)) == 5 and float(v[0]) > 45 and float(v[1]) < 0.6 and float(v[1]) > 0 and 0 < float(v[2]) < 200 and float(v[3]) > 40 and v[4] == "7.2"
            and mk[:2] == ["H", "L"] and TR.mark("0", 0, 1) == "" and TR.same("10.40", "10.4", 1) and not TR.same("10.5", "10.4", 1)), (v, mk)


MD5_D = None
for nm_, fn_ in (("N12", n12), ("N13", n13), ("N15", n15)):
    safe(nm_, fn_)
MD5_D = lm_md5()
safe("N14", n14)
MD5_D = lm_md5()
for nm_, fn_ in (("N16", n16), ("N18", n18), ("N17", n17)):
    safe(nm_, fn_)


# ===================================================================================================== S1604 (N19-N24)
import importlib                                                          # noqa: E402
import lab_collect as LC                                                  # noqa: E402

S4 = {}


def s4_fix():
    """two DTH IPD bills of yesterday under one IPD (lab no 41 at 11:20, 42 at 15:20); reception entered 41 (its staff entry linked);
    the staff's second entry of 15:09 is open; a TEST patient of yesterday and two bills of today (15:00 and 15:55) with no entry"""
    if S4:
        return S4
    c = sqlite3.connect(os.environ["LAB_DB"])
    def b(k, hm, srl, name, co="DTH IPD", ipd=None, ref="DR SUJOY", net=600):
        N[0] += 1
        r, d = "2640%04d" % N[0], iso(k)
        c.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, age, sex, refby, company, p_charge, disc, net, receipt, bal, oth_refno, ipd_no, cancelled, raw, asof, req_no) VALUES ('labpc',?,?,?,?,?,'30','M',?,?,?,0,?,?,0,?,?,0,'{}',?,NULL)",
                  (r, "%s %s:00" % (d, hm), fy(d), str(srl), name, ref, co, net, net, 0 if co.startswith("DTH") else net, ("IPD-%s" % ipd) if ipd else None, ipd, iso(0) + " 15:00:00"))
        c.execute("INSERT INTO bill_tests (source, refno, code, reported, asof) VALUES ('labpc',?,?,'',?)", (r, CBC, d))
        return "labpc|" + r
    S4["b41"] = b(1, "11:20", 41, "MADE UP RAMESH", ipd="9185")
    S4["b42"] = b(1, "15:20", 42, "MADE UP RAMESH", ipd="9185")
    S4["test"] = b(1, "16:00", 43, "TEST", co="1 NKP", ref="DR SUJOY", net=100)
    S4["test2"] = b(1, "16:10", 46, "PP3", co="1 NKP", ref="DR TEST", net=100)
    S4["old"] = b(0, "15:00", 61, "MADE UP KAVITA", co="1 NKP", net=640)
    S4["new"] = b(0, "15:55", 62, "MADE UP ARUN", co="1 NKP", net=50)
    c.commit(); c.close()
    c = J.con()
    try:
        sid, _w = J.save_sample(c, "shivani", iso(1), "dth_ipd", 41, ipd="9185", confirm=True)
        J.refresh(c, iso(1))
        for x in LC.SCHEMA:
            c.execute(x)
        c.execute("INSERT INTO lab_collect (kind, staff, place, day, ipd_no, state, sample_id, who, at) VALUES ('dth_ipd','sandeep','DTH',?,'9185','arrived',?,'sandeep',?)", (iso(1), sid, iso(1) + " 11:05:00"))
        c.execute("INSERT INTO lab_collect (kind, staff, place, day, ipd_no, state, who, at) VALUES ('dth_ipd','sandeep','DTH',?,'9185','sent','sandeep',?)", (iso(1), iso(1) + " 15:09:00"))
        S4["rid"] = c.execute("SELECT max(id) FROM lab_collect").fetchone()[0]
        c.commit()
    finally:
        c.close()
    return S4


def n19():
    """the staff's 15:09 entry joins lab no 42 (the bill nobody claims), not left open as 'no Labmate bill'"""
    s = s4_fix()
    c = J.con()
    try:
        importlib.reload(LC).bill_links(c)
        r = c.execute("SELECT state, bkey FROM lab_collect WHERE id=?", (s["rid"],)).fetchone()
        r41 = c.execute("SELECT count(*) FROM lab_collect WHERE bkey=?", (s["b41"],)).fetchone()[0]
    finally:
        c.close()
    return r == ("arrived", s["b42"]) and r41 == 0, (r, r41)


def n20():
    """his check of yesterday: lab no 42 amber, 'Not entered at reception · taken by ... 15:09 (IPD paid)'; no 'no Labmate bill' line; a TEST patient (by name, by doctor) plain"""
    s = s4_fix()
    st, h = raw("manoj", "/finance/lab/check?d=" + iso(1))
    t = text(h)
    row42 = re.search(r"<tr class='(\w+)'><td>42</td>.*?</tr>", h)
    row43 = re.search(r"<tr class='(\w+)'><td>43</td>.*?</tr>", h)
    row46 = re.search(r"<tr class='(\w+)'><td>46</td>.*?</tr>", h)
    ok42 = row42 and row42.group(1) in ("amber", "red") and re.search(r"Not entered at reception · taken by \w+ · 15:09 \(IPD paid\)", text(row42.group(0)))
    ok43 = row43 and row43.group(1) in ("grey", "red") and "Not entered" not in text(row43.group(0)) and row46 and "Not entered" not in text(row46.group(0))
    return st == 200 and ok42 and ok43 and "no Labmate bill" not in t, (st, row42 and text(row42.group(0))[:200], row43 and text(row43.group(0))[:160])


def n21():
    """his check of today: the bill of 15:00 flagged (an hour old at 16:05), the bill of 15:55 not yet (10 minutes)"""
    s4_fix()
    st, h = raw("manoj", "/finance/lab/check?d=" + iso(0))
    r44 = re.search(r"<tr class='(\w+)'><td>61</td>.*?</tr>", h)
    r45 = re.search(r"<tr class='(\w+)'><td>62</td>.*?</tr>", h)
    return (st == 200 and r44 and r44.group(1) in ("amber", "red") and "Not entered at reception" in text(r44.group(0))
            and r45 and r45.group(1) in ("grey", "red") and "Not entered" not in text(r45.group(0))), (r44 and text(r44.group(0))[:160], r45 and text(r45.group(0))[:160])


def n22():
    """the day statement of yesterday marks lab no 42 and counts the unentered bills; lab no 41 (entered) and the TEST patient unmarked"""
    s4_fix()
    st, h = raw("manoj", "/finance/lab/statement?d=" + iso(1))
    body = {m.group(1): text(m.group(0)) for m in re.finditer(r"<tbody><tr><td>(\d+)</td>.*?</tbody>", h, re.S)}
    side = re.search(r"Not entered at reception \((\d+)\)", text(h))
    return (st == 200 and "NOT ENTERED AT RECEPTION" in body.get("42", "") and "taken by" in body.get("42", "")
            and "NOT ENTERED" not in body.get("41", "x NOT ENTERED") and "NOT ENTERED" not in body.get("43", "x NOT ENTERED")
            and side and int(side.group(1)) >= 1), (st, body.get("42", "")[:200], body.get("41", "")[:120], side and side.group(0))


def n23():
    """the patient card of lab no 42 says it (Dr Bhawna and him); lab no 41's card does not"""
    s = s4_fix()
    a = get("manoj", "patient?k=" + s["b42"])
    b = get("manoj", "patient?k=" + s["b41"])
    c_ = get("manoj", "patient?k=" + s["test"])
    return (a[0] == 200 and "Not entered at reception" in text(a[1]) and "15:09" in text(a[1])
            and b[0] == 200 and "Not entered at reception" not in text(b[1]) and c_[0] == 200 and "Not entered at reception" not in text(c_[1])), (a[0], b[0], c_[0])


def n24():
    """Labmate's tables untouched by all of it; the old pages still answer (pending, reception, statement of today)"""
    s4_fix()
    codes = [raw(u, p)[0] for u, p in (("ranjit", "/finance/lab/pending"), ("shivani", "/finance/lab/r"), ("shivani", "/finance/lab/statement"), ("manoj", "/finance/lab/check"))]
    return MD5_E == lm_md5() and codes == [200, 200, 200, 200], codes


MD5_E = None
s4_fix()
MD5_E = lm_md5()
for nm_, fn_ in (("N19", n19), ("N20", n20), ("N21", n21), ("N22", n22), ("N23", n23), ("N24", n24)):
    safe(nm_, fn_)


# ===================================================================================================== S1605 (N25-N30)
try:
    import lab_day_report as DR                                           # noqa: E402
except ImportError:                                                       # the control: the old files have none
    DR = None


def n25():
    """the tick makes yesterday's report once and keeps it (lab no 42 missed, the TEST patients not); the next tick has nothing to do"""
    s4_fix()
    DR = importlib.reload(sys.modules["lab_day_report"])
    c = J.con()
    try:
        DR.ensure(c)
        c.execute("DELETE FROM lab_day_report WHERE day=?", (iso(1),))    # his first look may have made it already
        c.commit()
    finally:
        c.close()
    a = J.tick()
    b = J.tick()
    c = J.con()
    try:
        D, at = DR.kept(c, iso(1))
    finally:
        c.close()
    miss = [x["lab_no"] for x in (D or {}).get("reception", {}).get("missed", [])]
    return (D is not None and "42" in miss and "43" not in miss and "46" not in miss and "report %s made" % iso(1) in a and "nothing due" in b
            and not any((D.get(k) or {}).get("err") for k in ("money", "reception", "dth", "desk", "activity", "stock", "owner"))), (a[-160:], b[-80:], miss, {k: (D or {}).get(k, {}).get("err") for k in ("money", "reception", "dth", "desk", "activity", "stock", "owner")})


def n26():
    """his check of today carries the card of yesterday; another day's check none; the whole report his alone"""
    s4_fix()
    s1, h1 = raw("manoj", "/finance/lab/check")
    s2, h2 = raw("manoj", "/finance/lab/check?d=" + iso(1))
    s3, h3 = raw("manoj", "/finance/lab/check/report?d=" + iso(1))
    who = [raw(u, "/finance/lab/check/report")[0] for u in ("bhawna", "shivani", "ranjit")]
    t1, t3 = text(h1), text(h3)
    return (s1 == 200 and "Yesterday's working" in t1 and "Lab No. 42" in t1 and s2 == 200 and "Yesterday's working" not in text(h2)
            and s3 == 200 and "Not entered at reception" in t3 and "Staff" in t3 and who == [200, 403, 403]), (s1, s2, s3, who, t1[:300])     # S1611: Dr Bhawna opens it; the page redrawn


def n27():
    """reception's screen: the box of yesterday's missed entries (not on yesterday's own entry screen); an entry made goes by itself"""
    s = s4_fix()
    s1, h1 = raw("shivani", "/finance/lab/r")
    s2, h2 = raw("shivani", "/finance/lab/r?din=kal")
    t1 = text(h1)
    if os.environ.get("W1605_DUMP"):
        open(os.environ["W1605_DUMP"], "w", encoding="utf-8").write(h1)
    c = J.con()
    try:
        J.save_sample(c, "shivani", iso(1), "dth_ipd", 42, ipd="9185", confirm=True)
        J.refresh(c, iso(1))
    finally:
        c.close()
    s3, h3 = raw("shivani", "/finance/lab/r")
    box3 = re.search(r"<h2 class='am'>कल की छूटी एंट्री.*?</section>", h3, re.S)
    t3 = text(box3.group(0)) if box3 else ""
    if os.environ.get("W1605_DUMP"):
        c = J.con()
        try:
            print("DBG", c.execute("SELECT m.sample_id, m.bkey, m.state FROM lab_match m JOIN lab_sample s ON s.id=m.sample_id WHERE s.lab_no='42' OR m.bkey=?", (s["b42"],)).fetchall(), t3[:200])
        finally:
            c.close()
    return (s1 == 200 and "कल की छूटी एंट्री" in t1 and "Lab No. 42" in t1 and "कल की छूटी एंट्री" not in text(h2)
            and s3 == 200 and "Lab No. 42" not in t3), (s1, s2, s3, t1[:200], "Lab No. 42" in t3)


def n28():
    """8 pm: today's missed entry (lab no 61) on reception's own list, once; it closes by itself once entered"""
    s4_fix()
    keep = J.now
    J.now = lambda: FIX.replace(hour=20, minute=5)
    try:
        c = J.con()
        try:
            a = DR.tick(c)
            b = DR.tick(c)
        finally:
            c.close()
        s1, h1 = raw("shivani", "/finance/lab/r")
        c = J.con()
        try:
            J.save_sample(c, "shivani", iso(0), "lab", 61, slip="8261", cash=640, confirm=True)
            J.refresh(c, iso(0))
            J.clear_alerts(c)
            left = c.execute("SELECT count(*) FROM lab_alert WHERE akey LIKE 'miss|%' AND seen_at IS NULL AND text LIKE 'Lab No. 61 %'").fetchone()[0]
            made = c.execute("SELECT count(*) FROM lab_alert WHERE akey LIKE 'miss|%' AND text LIKE 'Lab No. 61 %'").fetchone()[0]
        finally:
            c.close()
    finally:
        J.now = keep
    return ("8 pm word:" in a and "8 pm word" not in b and s1 == 200 and "Lab No. 61" in text(h1) and made == 1 and left == 0), (a, b, made, left)


def n29():
    """a critical value far outside its normal range: 'check the entry in Labmate' on the line (her words and the staff's) and on her card; a near one not"""
    import lab_critical as CR
    import lab_bhawna_pages as BP
    x = {"test": "BLOOD SUGAR FASTING", "value": "1121", "unit": "mg/dl", "which": "high", "range": "70–110", "doctor": "", "corrected": None,
         "check": CR.far("1121", "70", "110"), "name": "MADE UP", "strip_line": "", "id": "labpc|1#1", "bkey": "labpc|1"}
    y = dict(x, value="450", check=CR.far("450", "70", "110"))
    return (x["check"] and not y["check"] and CR.far("0.5", "70", "110") and not CR.far("90", "70", "110") and not CR.far("x", "70", "110")
            and "check the entry in Labmate" in CR.line(x) and "Labmate में एंट्री जाँचें" in CR.line(x, hi=True) and "check the entry" not in CR.line(y)
            and "Check the entry in Labmate" in BP.crit_card(x) and "Check the entry" not in BP.crit_card(y)), (CR.line(x), CR.line(y))


def n30():
    """Labmate's tables untouched; the pages answer; lab_door mounted the report (S1605_FAILED None)"""
    import lab_door as LDR
    codes = [raw(u, p)[0] for u, p in (("ranjit", "/finance/lab/pending"), ("shivani", "/finance/lab/r"), ("manoj", "/finance/lab/check"), ("manoj", "/finance/lab/check/report"), ("bhawna", "/finance/lab/alerts"))]
    return MD5_E == lm_md5() and codes == [200, 200, 200, 200, 200] and getattr(LDR, "S1605_FAILED", "x") is None, (codes, getattr(LDR, "S1605_FAILED", "x"))


for nm_, fn_ in (("N25", n25), ("N26", n26), ("N27", n27), ("N28", n28), ("N29", n29), ("N30", n30)):
    safe(nm_, fn_)


# ===================================================================================================== S1608 (N31-N34)
import lab_critical as CR8                                                # noqa: E402


def n31():
    """the limits: a sugar of 350 critical at 300 (new), not at the old 400; 450 and 45 critical either way; a range printed beside it still rules"""
    f = CR8.is_critical
    return (f("BLOOD SUGAR FASTING", "mg/dl", "350") == "high" and f("BLOOD SUGAR FASTING", "mg/dl", "350", new=False) is None
            and f("GLUCOSE RANDOM", "mg/dl", "301") == "high" and f("GLUCOSE RANDOM", "mg/dl", "299") is None
            and f("BLOOD SUGAR FASTING", "mg/dl", "450", new=False) == "high" and f("BLOOD SUGAR FASTING", "mg/dl", "45") == "low"
            and f("POTASSIUM", "mmol/L", "6.5") == "high" and f("BLOOD SUGAR RANDOM", "mg/dl", "320", "70", "400") is None), "limits"


def n32():
    """the sweep: a sugar of 350 on a bill made before the install time is not opened; on one made after, it is, and stays open (not 'corrected')"""
    c0 = sqlite3.connect(os.environ["LAB_DB"])
    try:
        out = []
        for hm, srl in (("11:00", 71), ("13:00", 72)):
            N[0] += 1
            r, d = "2680%04d" % N[0], iso(0)
            c0.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, age, sex, refby, company, p_charge, disc, net, receipt, bal, oth_refno, ipd_no, cancelled, raw, asof, req_no) VALUES ('labpc',?,?,?,?,?,'50','F','DR X','1 NKP',100,0,100,100,0,NULL,NULL,0,'{}',?,NULL)",
                       (r, "%s %s:00" % (d, hm), fy(d), str(srl), "MADE UP SUGAR %d" % srl, iso(0) + " 15:00:00"))
            c0.execute("INSERT INTO lm_results (source, refno, rid, code, value, unit, nfrom, nto, reported, asof) VALUES ('labpc',?,'1','G02S01T02','350','mg/dl','','','',?)", (r, iso(0) + " 15:00:00"))
            out.append("labpc|" + r)
        c0.commit()
    finally:
        c0.close()
    c = J.con()
    try:
        CR8.ensure(c)
        c.execute("INSERT OR REPLACE INTO lab_critical_meta VALUES ('sugar300_from', ?)", (iso(0) + " 12:00:00",))
        c.commit()
        CR8.sweep(c, force=True)
        got = set(r[0] for r in c.execute("SELECT bkey FROM lab_critical WHERE code='G02S01T02'")) & set(out)
        ol = [x for x in CR8.open_list(c, force=True) if x["bkey"] in out]
    finally:
        c.close()
    return got == {out[1]} and len(ol) == 1 and ol[0]["corrected"] is None and ol[0]["which"] == "high", (got, out, [(x["bkey"], x["corrected"]) for x in ol])


def n33():
    """the report's first lines: slip photos not taken -- reception's entries (a photo on one is enough) and the staff's (a photo on one of Sandeep's two)"""
    s4_fix()
    DR8 = importlib.reload(sys.modules["lab_day_report"])
    import lab_slip as LSL
    c = J.con()
    try:
        LSL.ensure(c)
        sid1 = c.execute("SELECT id FROM lab_sample WHERE day=? AND lab_no='1' AND cancelled_at IS NULL", (iso(0),)).fetchone()[0]
        c.execute("INSERT INTO lab_slip (sample_id, fname, who, at) VALUES (?, 'x.jpg', 'shivani', ?)", (sid1, iso(0) + " 09:05:00"))
        rid = c.execute("SELECT min(id) FROM lab_collect WHERE day=? AND staff='sandeep'", (iso(1),)).fetchone()[0]
        c.execute("INSERT INTO lab_slip (collect_id, fname, who, at) VALUES (?, 'y.jpg', 'sandeep', ?)", (rid, iso(1) + " 11:06:00"))
        c.commit()
        a = DR8.slips(c, iso(0))
        b = DR8.slips(c, iso(1))
        D = DR8.make(c, iso(1))
    finally:
        c.close()
    ls = DR8.lines(D)
    miss0 = [x["lab_no"] for x in a["reception"]["missing"]]
    sand = [x for x in b["staff"] if x["login"] == "sandeep"]
    return ("1" not in miss0 and "2" in miss0 and sand and sand[0]["n"] == 2 and len(sand[0]["missing"]) == 1 and ls and ls[0][1].startswith("Slip photos")
            and "without a slip photo" in ls[0][2]), (miss0, sand, ls[:2])


def n34():
    """yesterday's report kept before S1608 (no slips part) is made again when he looks; an older day's is left as kept"""
    DR8 = sys.modules["lab_day_report"]
    c = J.con()
    try:
        DR8.ensure(c)
        for d in (iso(1), iso(3)):
            c.execute("INSERT OR REPLACE INTO lab_day_report (day, made_at, took, data) VALUES (?,?,0,?)", (d, iso(0) + " 06:00:00", json.dumps({"money": {"err": "old"}})))
        c.commit()
        y, _a = DR8.get(c, iso(1))
        o, _b = DR8.get(c, iso(3))
    finally:
        c.close()
    return "slips" in y and y.get("v") == DR8.VERSION and "slips" not in o, (sorted(y), sorted(o))


for nm_, fn_ in (("N31", n31), ("N32", n32), ("N33", n33), ("N34", n34)):
    safe(nm_, fn_)


# ===================================================================================================== S1609 (N35-N36)
def n35():
    """his NK Pathology page: 'Yesterday's working' beside 'Day check', once, to the whole report"""
    s, h = raw("manoj", "/finance/lab/me")
    return s == 200 and h.count('href="/finance/lab/check/report"') == 1 and "Yesterday's working" in h and h.index("Day check</a>") < h.index("Yesterday's working"), (s, h.count("/finance/lab/check/report"))


def n36():
    """the Day check (/finance/lab/b/check): his login carries the card -- yesterday's by default, the day picked when it is past; Dr Bhawna's page has none"""
    s4_fix()
    s1, h1 = raw("manoj", "/finance/lab/b/check")
    s2, h2 = raw("manoj", "/finance/lab/b/check?d=" + iso(3))
    s3, h3 = raw("bhawna", "/finance/lab/b/check")
    t1, t2 = text(h1), text(h2)
    return (s1 == 200 and "Yesterday's working · %s" % J.dm(iso(1)) in t1 and "The whole report" in t1 and s2 == 200 and "The day's working · %s" % J.dm(iso(3)) in t2
            and "working ·" not in text(h3) and h1.index("</nav>") < h1.index("s working · ")), (s1, s2, s3, t1[:160], "working" in text(h3))


for nm_, fn_ in (("N35", n35), ("N36", n36)):
    safe(nm_, fn_)


# ===================================================================================================== S1611 (N37-N41)
def n37():
    """the phone page: Back, Portal, day arrows, six tiles, Staff / Not entered / Waiting, Lab No. 42 a link to its card, Send buttons"""
    s = s4_fix()
    st, h = raw("manoj", "/finance/lab/check/report?d=" + iso(1))
    t = text(h)
    need = ["‹ Back", "href='/portal' aria-label='Portal'", "aria-label='Day before'", "Staff", "Not entered at reception", "Waiting", "Patients", "Cash", "Sugar tests",
            "/finance/lab/b/patient?k=labpc|", "/finance/lab/activity", "/finance/lab/b/reception", "rsend('rec',this)", "viewport"]
    return st == 200 and all(x in h for x in need) and "Sandeep" in t, [x for x in need if x not in h]


def n38():
    """who opens it: him and Dr Bhawna; reception, the lab and no login not; the send door the same"""
    a = [raw(u, "/finance/lab/check/report")[0] for u in ("manoj", "bhawna", "shivani", "ranjit", "")]
    WHO["user"] = "shivani"
    b = cl.post("/finance/lab/check/report/send", json={"d": iso(1), "k": "rec"}).status_code
    return a[:2] == [200, 200] and all(x in (302, 401, 403) for x in a[2:]) and b == 403, (a, b)


def n39():
    """Send on reception's row: a reminder for each reception login, the missed entries on reception's own list, 'Sent hh:mm' on the page; 'all' sends the rest once"""
    s4_fix()
    WHO["user"] = "manoj"
    r1 = cl.post("/finance/lab/check/report/send", json={"d": iso(1), "k": "rec"}).get_json() or {}
    st, h = raw("manoj", "/finance/lab/check/report?d=" + iso(1))
    WHO["user"] = "manoj"
    r2 = cl.post("/finance/lab/check/report/send", json={"d": iso(1), "k": "all"}).get_json() or {}
    c = J.con()
    try:
        rows = c.execute("SELECT row, login, body FROM lab_day_send WHERE day=?", (iso(1),)).fetchall()
        ks = [x["bkey"] for x in (DR.get(c, iso(1))[0].get("reception") or {}).get("missed", []) if x.get("bkey")]
        al = c.execute("SELECT count(*) FROM lab_alert WHERE to_whom='reception' AND akey IN (%s)" % ",".join("?" * len(ks)), ["miss|%s|rec" % k for k in ks]).fetchone()[0] if ks else 0
    finally:
        c.close()
    rec = [x for x in rows if x[0] == "rec"]
    return (r1.get("ok") and set(r1.get("people") or []) == {"shivani", "alisha", "shavez"} and len(rec) >= 3 and "Lab No." in rec[0][2] and al >= 1
            and "Sent " in text(h) and r2.get("ok")), (r1, r2, len(rows), al)


def n40():
    """lab_staff_push rings each queued reminder once (a key per row), in Hindi, opening its page"""
    import lab_staff_push as SP
    SP = importlib.reload(SP)
    c = J.con()
    try:
        w = [x for x in SP.wanted(c, J.now()) if x[0].startswith("dayrep|")]
        n = c.execute("SELECT count(*) FROM lab_day_send").fetchone()[0]
    finally:
        c.close()
    return len(w) == n and n >= 3 and any(x[1] == "shivani" and "रिसेप्शन" in x[2]["body"] and x[2]["url"] == "/finance/lab/r?din=kal" for x in w), (len(w), n)


def n41():
    """a kept report that misses its parts still draws, saying what could not be read"""
    c = J.con()
    try:
        DR.ensure(c)
        c.execute("INSERT OR REPLACE INTO lab_day_report (day, made_at, took, data) VALUES (?,?,0,?)", (iso(5), iso(4) + " 06:00:00", json.dumps({"money": {"err": "old"}, "v": 9})))
        c.commit()
    finally:
        c.close()
    st, h = raw("manoj", "/finance/lab/check/report?d=" + iso(5))
    return st == 200 and "could not be read" in text(h) and "Staff" in text(h), (st, text(h)[:200])


for nm_, fn_ in (("N37", n37), ("N38", n38), ("N39", n39), ("N40", n40), ("N41", n41)):
    safe(nm_, fn_)


# ===================================================================================================== S1612 (N42)
def n42():
    """yesterday's report: a DTH IPD bill nobody entered shows 'IPD 9186' (not a dash); Dr Bhawna's row names the whole test"""
    c0 = sqlite3.connect(os.environ["LAB_DB"])
    try:
        N[0] += 1
        r, d = "2690%04d" % N[0], iso(1)
        c0.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, age, sex, refby, company, p_charge, disc, net, receipt, bal, oth_refno, ipd_no, cancelled, raw, asof, req_no) VALUES ('labpc',?,?,?,'47','MADE UP GOPAL','40','M','DR X','DTH IPD',300,0,300,0,0,'IPD-9186','9186',0,'{}',?,NULL)",
                   (r, d + " 12:00:00", fy(d), iso(0) + " 15:00:00"))
        c0.execute("INSERT INTO bill_tests (source, refno, code, reported, asof) VALUES ('labpc',?,?,'',?)", (r, CBC, d))
        c0.commit()
    finally:
        c0.close()
    c = J.con()
    try:
        DR.ensure(c)
        c.execute("INSERT OR REPLACE INTO lab_day_report (day, made_at, took, data) VALUES (?,?,0,?)", (iso(1), iso(0) + " 06:00:00", json.dumps({"v": 3, "reception": {"missed": []}})))   # kept by S1611: made again
        c.commit()
    finally:
        c.close()
    st, h = raw("manoj", "/finance/lab/check/report?d=" + iso(1))
    row = re.search(r"<tr><th scope='row'><a href='[^']*'>47</a></th>.*?</tr>", h)
    t = text(h)
    return (st == 200 and row is not None and "IPD 9186" in text(row.group(0)) and re.search(r"Critical: Lab \d+ · BLOOD SUGAR FASTING 350", t) is not None), (st, row and text(row.group(0)), t[t.find("Critical"):t.find("Critical") + 80])


safe("N42", n42)


# ===================================================================================================== S1614 (N43-N45)
def _rpost(u, **j):
    WHO["user"] = u
    r = cl.post("/finance/lab/j/api", json=j)
    return r.status_code, (r.get_json(silent=True) or {})


def n43():
    """reception: 8401 alone is refused ('pick whose book'), with 'Lab counter' saved 8401-8500; then slip 8404 is the Lab counter's; twice refused"""
    a = _rpost("shivani", a="book_add", first="8401")
    b = _rpost("shivani", a="book_add", first="8401", fam="Lab counter")
    c2 = _rpost("shivani", a="book_add", first="8401", fam="Lab counter")
    d = _rpost("shivani", a="book_add", first="8901", fam="Nobody")
    c = J.con()
    try:
        bk = [x for x in J.books(c) if x["first_no"] == 8401]
        fam = J.family_of(8404, J.books(c))
    finally:
        c.close()
    return (not a[1].get("ok") and "चुनें" in (a[1].get("error") or "") and b[1].get("ok") and not c2[1].get("ok") and not d[1].get("ok")
            and len(bk) == 1 and bk[0]["last_no"] == 8500 and bk[0]["family"] == "Lab counter" and fam and fam[0] == "Lab counter"), (a, b, c2, d, bk, fam)


def n44():
    """Dr Bhawna's slip books: a new number with its pick saved; a new number without one, and an admission number, refused; a known number still names itself"""
    a = do("manoj", a="book_add", first="8601", fam="Dr Mehta")
    b = do("manoj", a="book_add", first="8701")
    e = do("manoj", a="book_add", first="6601", fam="Dr Mehta")
    f = do("manoj", a="book_add", first="7900")
    return ("Dr Mehta, 8601 to 8700" in (a[1].get("said") or "") and b[1].get("ok") is False and "pick" in json.dumps(b[1]).lower()
            and "admission" in json.dumps(e[1]).lower() and "Dr Mehta, 7900 to 7999" in (f[1].get("said") or "")), (a, b, e, f)


def n45():
    """both pages carry the pick of whose book"""
    s1, h1 = raw("shivani", "/finance/lab/r/books")
    s2, h2 = raw("manoj", "/finance/lab/b/slips")
    return (s1 == 200 and "id='nbf'" in h1 and ">Lab counter<" in h1 and "Ayushman admission<" not in h1 and s2 == 200 and "<select class='bi' id='nbf'" in h2 and ">Dr Renuka<" in h2), (s1, s2)


for nm_, fn_ in (("N43", n43), ("N44", n44), ("N45", n45)):
    safe(nm_, fn_)

# ===================================================================================================== S1617 (N46-N50)
def n46():
    """reception's row says 'N patient(s) not entered', never 'bills'; the empty table says 'Every patient was entered'"""
    s4_fix()
    st, h = raw("manoj", "/finance/lab/check/report?d=" + iso(1))
    t = text(h)
    st2, h2 = raw("manoj", "/finance/lab/check/report?d=" + iso(9))
    return (st == 200 and re.search(r"\b\d+ patients? not entered\b", t) is not None and re.search(r"\bbills? not entered\b", t) is None
            and st2 == 200 and "bill was entered" not in text(h2)), (st, t[t.find("Reception"):t.find("Reception") + 120], st2)


def n47():
    """Shavez opens the report and can Send; reception, the lab and no login still cannot"""
    a = [raw(u, "/finance/lab/check/report?d=" + iso(1))[0] for u in ("shavez", "shivani", "ranjit", "")]
    WHO["user"] = "shavez"
    r = cl.post("/finance/lab/check/report/send", json={"d": iso(1), "k": "rec"})
    WHO["user"] = "shivani"
    r2 = cl.post("/finance/lab/check/report/send", json={"d": iso(1), "k": "rec"})
    return (a[0] == 200 and all(x in (302, 401, 403) for x in a[1:]) and r.status_code == 200 and (r.get_json(silent=True) or {}).get("ok")
            and r2.status_code == 403), (a, r.status_code, r2.status_code)


def _crit_bill(srl, value, nfrom="", nto=""):
    c0 = sqlite3.connect(os.environ["LAB_DB"])
    try:
        N[0] += 1
        r, d = "2700%04d" % N[0], iso(0)
        c0.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, age, sex, refby, company, p_charge, disc, net, receipt, bal, oth_refno, ipd_no, cancelled, raw, asof, req_no) VALUES ('labpc',?,?,?,?,?,'50','F','DR X','1 NKP',100,0,100,100,0,NULL,NULL,0,'{}',?,NULL)",
                   (r, "%s 14:%02d:00" % (d, srl % 60), fy(d), str(srl), "MADE UP FAR %d" % srl, iso(0) + " 15:00:00"))
        c0.execute("INSERT INTO lm_results (source, refno, rid, code, value, unit, nfrom, nto, reported, asof) VALUES ('labpc',?,'1','G02S01T02',?,'mg/dl',?,?,'',?)",
                   (r, value, nfrom, nto, iso(0) + " 15:00:00"))
        c0.commit()
    finally:
        c0.close()
    return "labpc|" + r


def n48():
    """F-2426: fasting sugar 1121 with NO range printed carries 'check the entry in Labmate' (judged against the range the lab prints most for
    that test, 70 - 110 here); 450 with no range is critical but not 'check'; a value inside a printed range is no alert at all"""
    import lab_critical as CRn
    for i in range(20):                                                    # the lab's own printed range for the test, on twenty other lines
        _crit_bill(80 + i, "92", "70", "110")
    far1, near, inside = _crit_bill(101, "1121"), _crit_bill(102, "450"), _crit_bill(103, "95", "70", "110")
    CRn._USUAL.clear()
    c = J.con()
    try:
        CRn.ensure(c)
        c.execute("INSERT OR REPLACE INTO lab_critical_meta VALUES ('sugar300_from', ?)", (iso(0) + " 12:00:00",))
        c.commit()
        CRn.sweep(c, force=True)
        ol = {x["bkey"]: x for x in CRn.open_list(c, force=True)}
        u = CRn.usual_range(c, "G02S01T02", "BLOOD SUGAR FASTING")
    finally:
        c.close()
    a, b = ol.get(far1), ol.get(near)
    return (u == ("70", "110") and a is not None and a["check"] and "check the entry in Labmate" in CRn.line(a) and "Labmate में एंट्री जाँचें" in CRn.line(a, hi=True)
            and b is not None and not b["check"] and "check the entry" not in CRn.line(b) and inside not in ol), (u, a and a["check"], b and b["check"], inside in ol)


def n49():
    """usual_range: platelets never pooled across scales; a broken read gives None (the line as before), never an error"""
    import lab_critical as CRn
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE lm_results (code TEXT)")
    bad = CRn.usual_range(c, "X1", "BLOOD SUGAR")
    c.close()
    c = J.con()
    try:
        pl = CRn.usual_range(c, "NO_SUCH_PL", "PLATELET COUNT")
    finally:
        c.close()
    return bad is None and pl is None and CRn.far("1121", "", "") is False, (bad, pl)


def n50():
    """the data step: the Lab counter book 8401 - 8500 of 25-Dec counts from 24-Dec, once; again changes nothing; another date left alone"""
    import subprocess
    d = tempfile.mkdtemp(prefix="b1617_")
    db = os.path.join(d, "lab.db")
    x = sqlite3.connect(db)
    x.execute("CREATE TABLE lab_book (id INTEGER PRIMARY KEY, first_no INTEGER, last_no INTEGER, family TEXT, since TEXT, who TEXT, at TEXT)")
    x.execute("INSERT INTO lab_book (first_no, last_no, family, since, who, at) VALUES (8401, 8500, 'Lab counter', '2026-12-25', 'manoj', '2026-12-25 12:20:00')")
    x.execute("INSERT INTO lab_book (first_no, last_no, family, since, who, at) VALUES (8601, 8700, 'Dr Mehta', '2026-12-25', 'manoj', '2026-12-25 12:20:00')")
    x.commit(); x.close()
    run = lambda p: subprocess.run([sys.executable, "-B", os.path.join(KDIR, "book_since_s1617.py"), p], capture_output=True, text=True, timeout=60).stdout.strip()   # noqa: E731
    o1, o2 = run(db), run(db)
    x = sqlite3.connect(db)
    got = x.execute("SELECT first_no, since FROM lab_book ORDER BY first_no").fetchall()
    x.close()
    e = os.path.join(d, "empty.db")
    sqlite3.connect(e).close()
    o3 = run(e)
    return (got == [(8401, "2026-12-24"), (8601, "2026-12-25")] and "now counts from 24-Dec" in o1 and "already counts from 24-Dec" in o2
            and "no lab_book table" in o3), (got, o1, o2, o3)


for nm_, fn_ in (("N46", n46), ("N47", n47), ("N48", n48), ("N49", n49), ("N50", n50)):
    safe(nm_, fn_)

# ===================================================================================================== S1619 (N51-N55)
S19 = {}


def _rsave(**kw):
    WHO["user"] = "shivani"
    r = cl.post("/finance/lab/j/api", json=dict({"a": "save", "kind": "lab", "day": iso(0), "confirm": 1}, **kw))
    return r.status_code, (r.get_json(silent=True) or {})


def n51():
    """Shivani at Dr Anju's saves a Dr Anju slip on reception's form: no Lab No. taken -- the centre's entry 'on its way' (place Dr Anju,
    her money); the page she is sent to says so and shows it under 'raaste mein'"""
    st, j = _rsave(lab=5, slip=8122, cash=500)
    c = J.con()
    try:
        smp = c.execute("SELECT count(*) FROM lab_sample WHERE slip_no='8122'").fetchone()[0]
        pre = c.execute("SELECT id, kind, staff, place, state, cash FROM lab_collect WHERE slip_no='8122'").fetchall()
    finally:
        c.close()
    S19["rid"] = pre[0][0] if pre else None
    s2, h = raw("shivani", (j.get("go") or "/finance/lab/r"))
    t = text(h)
    return (st == 200 and j.get("ok") and str(j.get("go", "")).startswith("/finance/lab/r?held=") and smp == 0 and len(pre) == 1
            and pre[0][1:] == ("centre", "shivani", "Dr Anju", "here", 500.0) and s2 == 200 and "रास्ते में लिखा" in t and "Slip 8122" in t), (st, j, smp, pre, s2)


def n52():
    """the same slip saved again before it arrives: refused, the arrival tap named; still one entry and no Lab No."""
    st, j = _rsave(lab=5, slip=8122, cash=500)
    c = J.con()
    try:
        n = c.execute("SELECT count(*) FROM lab_collect WHERE slip_no='8122'").fetchone()[0]
        smp = c.execute("SELECT count(*) FROM lab_sample WHERE slip_no='8122'").fetchone()[0]
    finally:
        c.close()
    return st == 400 and "आ गए" in (j.get("error") or "") and n == 1 and smp == 0, (st, j, n, smp)


def n53():
    """at NK: 'aa gaye -> Lab No.' (the tap) saves it with its Lab No. and the entry is linked"""
    st, j = _rsave(lab=77, slip=8122, cash=500, pe=S19.get("rid"))
    c = J.con()
    try:
        smp = c.execute("SELECT id, lab_no FROM lab_sample WHERE slip_no='8122' AND cancelled_at IS NULL").fetchall()
        pre = c.execute("SELECT state, sample_id FROM lab_collect WHERE id=?", (S19.get("rid"),)).fetchone()
    finally:
        c.close()
    return st == 200 and j.get("ok") and len(smp) == 1 and str(smp[0][1]) == "77" and pre and pre[0] == "arrived" and pre[1] == smp[0][0], (st, j, smp, pre)


def n54():
    """a centre slip Labmate has already billed (the sample is at NK): saved with its Lab No. as ever; a Lab counter slip as ever"""
    c0 = sqlite3.connect(os.environ["LAB_DB"])
    try:
        N[0] += 1
        r, d = "2710%04d" % N[0], iso(0)
        c0.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, age, sex, refby, company, p_charge, disc, net, receipt, bal, oth_refno, ipd_no, cancelled, raw, asof, req_no) VALUES ('labpc',?,?,?,'78','MADE UP CENTRE','50','F','DR X','1 NKP',300,0,300,300,0,NULL,NULL,0,'{}',?,'8133')",
                   (r, d + " 16:20:00", fy(d), iso(0) + " 16:20:00"))
        c0.execute("INSERT INTO bill_tests (source, refno, code, reported, asof) VALUES ('labpc',?,?,'',?)", (r, CBC, d))
        c0.commit()
    finally:
        c0.close()
    s1, j1 = _rsave(lab=78, slip=8133, cash=300)
    s2, j2 = _rsave(lab=79, slip=8241, cash=100)
    c = J.con()
    try:
        a = c.execute("SELECT lab_no FROM lab_sample WHERE slip_no='8133'").fetchall()
        b = c.execute("SELECT lab_no FROM lab_sample WHERE slip_no='8241'").fetchall()
        p = c.execute("SELECT count(*) FROM lab_collect WHERE slip_no IN ('8133','8241')").fetchone()[0]
    finally:
        c.close()
    return (s1 == 200 and j1.get("ok") and j1.get("id") and s2 == 200 and j2.get("ok") and j2.get("id") and [str(x[0]) for x in a] == ["78"]
            and [str(x[0]) for x in b] == ["79"] and p == 0), (s1, j1, s2, j2, a, b, p)


def n55():
    """Shavez's home: 'Kal ka report' in its NK Pathology box, opening the report (which S1617 opened to him); the box otherwise as it was"""
    p = os.path.join(TO, "shavez_home.py")
    s = open(p if os.path.exists(p) else os.path.join(LIVE, "shavez_home.py"), encoding="utf-8").read()
    want = ('<a class=u id=nka href="/finance/lab/r/reports">Adhoore kaam</a><a class=u id=nkr href="/finance/lab/check/report">Kal ka report</a>'
            '<a class=go href="/finance/lab/r">Lab reception entry &rarr;</a>')
    st = raw("shavez", "/finance/lab/check/report?d=" + iso(1))[0]
    return s.count(want) == 1 and s.count("/finance/lab/check/report") == 2 and st == 200, (s.count(want), st)


for nm_, fn_ in (("N51", n51), ("N52", n52), ("N53", n53), ("N54", n54), ("N55", n55)):
    safe(nm_, fn_)

print("WALK %d/%d" % (sum(RES), len(RES)))
