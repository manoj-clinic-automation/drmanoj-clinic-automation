#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1498.py <to> <live> <home_frame.py> <portal.py> -- S1498_LAB_STATEMENT_APPROVED on made-up databases: an approved discount is the statement's at once, Labmate's figures named beside it; nothing else moves."""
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
os.environ["LAB_DISC_SINCE"] = (dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).date() - dt.timedelta(days=1)).isoformat()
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
    import lab_disc as D
except ImportError:
    D = None
DDO = "/finance/lab/b/disc/do"
BAL = "/finance/lab/b/balances"


def tap(u="bhawna", **j):
    s_, h_ = raw(u, DDO, "post", json=j)
    try:
        return s_, json.loads(h_)
    except ValueError:
        return s_, {}


def S(k):
    c = J.con(); x = D.state(c, k); c.close()
    return x


def led():
    c = J.con(); x = J.ledger(c); c.close()
    return dict((r["bkey"], r["due"]) for r in x["open"]), x["total"]


def wait():
    with app.test_request_context("/"):
        c = J.con(); x = dict((y["bkey"], y["st"]["pend"]) for y in D.waiting(c)); c.close()
    return x


def mk(srl, name, gross, disc, receipt=None, k=0, **kw):
    net = gross - disc
    key = new(k, "11:%02d" % (srl % 60), srl, name, (CRE,), net=net, bal=net - (net if receipt is None else receipt), receipt=receipt, **kw); setb(key, p_charge=gross, disc=disc)
    return key


def line(k, day=None):
    c = J.con(); D_ = W_.statement_data(c, day or iso(0)); c.close()
    r = [x for x in D_["rows"] if x["bkey"] == k][0]
    return {"charge": r["b"]["p_charge"], "disc": r["b"]["disc"], "net": r["b"]["net"], "cash": r["cash"], "upi": r["upi"], "bal": r["bal"], "why": r["why"], "note": r.get("note") or "", "html": text(W_._stmt_row(r))}, D_


def few(k, day=None):
    x = line(k, day)[0]
    return x["disc"], x["net"], x["cash"], x["upi"], x["bal"]


def a1():
    """his Lab No. 9: bill 600, reception took 420, Labmate has 120 and 480. Before the approval as it was; approved 180: the statement, the day's cash and her home say 420 at once, Labmate's figures named; Undo brings it back; Labmate corrected: nothing to name"""
    rec(lab=92, slip=8292, cash=420); k = mk(92, "MADE UP AYAAN", 600, 120, req="8292"); r0, d0 = line(k); hm0 = raw("bhawna", "/finance/lab/b/money")
    tap("manoj", a="mark", bk=k, amt="180", open=180); r1, d1 = line(k); pg = text(raw("shavez", "/finance/lab/statement")[1]); pc = text(raw("manoj", "/finance/lab/statement")[1]); L1 = led()[0].get(k)
    tap("manoj", a="unmark", bk=k); r2, d2 = line(k); tap("manoj", a="mark", bk=k, amt="180", open=180); chk1 = d1["checks"]
    setb(k, disc=180, net=420, receipt=420, bal=0); r3 = line(k)[0]
    return (r0["disc"], r0["net"], r0["cash"]) == (120, 480, 480) and "(counted)" in r0["why"] and (r1["disc"], r1["net"], r1["cash"], r1["bal"], r1["why"]) == (180, 420, 420, 0, "") and "600 180 420 420" in r1["html"] and "Discount approved ₹180 · Labmate still shows discount ₹120, cash ₹480" in r1["html"] and "CHECK" not in r1["html"] and \
        d1["cash"] == d0["cash"] - 60 and d1["tot"]["disc"] == d0["tot"]["disc"] + 60 and d1["tot"]["net"] == d0["tot"]["net"] - 60 and d1["tot"]["charge"] == d0["tot"]["charge"] and chk1 == d0["checks"] - 1 and "Labmate still shows discount ₹120, cash ₹480" in pc and L1 is None and \
        (r2["disc"], r2["cash"]) == (120, 480) and "(counted)" in r2["why"] and (r3["disc"], r3["net"], r3["cash"], r3["note"], r3["why"]) == (180, 420, 420, "", ""), (r0, r1, d0["cash"], d1["cash"], chk1, d0["checks"], pc[-900:], L1, r2, r3)


def a2():
    """Labmate has no discount and 180 due; UPI the same; a part approved leaves the rest as balance; the balance taken the same day is counted once"""
    rec(lab=93, slip=8293, upi=420); k = mk(93, "MADE UP NO DISC", 600, 0, receipt=420, req="8293"); a = few(k); tap(a="mark", bk=k, amt="180", open=180); b = few(k); n = line(k)[0]["note"]
    rec(lab=94, slip=8294, cash=1000); m = mk(94, "MADE UP PART", 1950, 950, req="8294"); t0 = cash(iso(0)); tap(a="mark", bk=m, amt="580", open=950); c_ = few(m); t1 = cash(iso(0))
    tap(a="take", bk=m, cash=370, by="Patient", day=iso(0)); d = few(m); t2 = cash(iso(0))
    return a[:4] == (0, 600, 0, 420) and b == (180, 420, 0, 420, 0) and n == "Discount approved ₹180 · Labmate still shows discount ₹0" and c_ == (580, 1370, 1000, 0, 370) and t1 == t0 and d == (580, 1370, 1000, 0, 0) and t2 == (t0[0] + 370, t0[1]), (a, b, n, c_, d, t0, t1, t2)


def a3():
    """nothing to say where Labmate has the same; nothing moves where nobody approved, where reception entered nothing, or at DTH"""
    rec(lab=95, slip=8295, cash=900); k = mk(95, "MADE UP SAME", 1000, 100, req="8295"); a = line(k)[0]; tap(a="mark", bk=k, amt="100", open=100); b = line(k)[0]
    m = mk(96, "MADE UP LABMATE ONLY", 1000, 100); c0 = few(m); tap(a="mark", bk=m, amt="100", open=100); c1 = few(m)
    rec(lab=97, slip=8297, cash=500); n = mk(97, "MADE UP NOT APPROVED", 800, 200, req="8297"); x = line(n)[0]
    a.pop("html"); b.pop("html")
    return a == b and b["note"] == "" and c0 == c1 == (100, 900, 900, 0, 0) and (x["disc"], x["cash"]) == (200, 600) and "(counted)" in x["why"], (a, b, c0, c1, x)


def a4():
    """a day that is over stays as it was closed: an approval, or an Undo, of the next day does not touch it; what was approved on the day itself stays"""
    c = sqlite3.connect(os.environ["LAB_DB"]); rec(lab=98, slip=8298, cash=420); k = mk(98, "MADE UP YESTERDAY", 600, 120, k=1, req="8298")
    sid = c.execute("SELECT id FROM lab_sample WHERE lab_no=98 AND day=?", (iso(0),)).fetchone()[0]
    c.execute("UPDATE lab_sample SET day=?, at=REPLACE(at,?,?) WHERE id=?", (iso(1), iso(0), iso(1), sid)); c.execute("INSERT OR REPLACE INTO lab_match (sample_id, bkey, at) VALUES (?,?,?)", (sid, k, iso(1) + " 12:00:00")) if not c.execute("SELECT 1 FROM lab_match WHERE sample_id=?", (sid,)).fetchone() else c.execute("UPDATE lab_match SET bkey=? WHERE sample_id=?", (k, sid)); c.commit()
    r0 = few(k, iso(1)); c.execute("INSERT INTO lab_bal (bkey, kind, cash, reason, who, at) VALUES (?,'mark',180,'180','manoj',?)", (k, iso(0) + " 09:00:00")); c.commit(); r1 = few(k, iso(1))
    c.execute("UPDATE lab_bal SET at=? WHERE bkey=? AND kind='mark'", (iso(1) + " 17:10:00", k)); c.commit(); r2 = few(k, iso(1))
    c.execute("INSERT INTO lab_bal (bkey, kind, who, at) VALUES (?,'mark_x','manoj',?)", (k, iso(0) + " 09:00:00")); c.commit(); r3 = few(k, iso(1)); c.close()
    return r0 == r1 and r0[:3] == (120, 480, 480) and r2 == r3 == (180, 420, 420, 0, 0), (r0, r1, r2, r3)


def a5():
    """switched off the statement is the old one; Labmate's own tables were only read"""
    m = lm_md5(); k = "labpc|" + q("SELECT refno FROM bills WHERE name='MADE UP NO DISC'")[0][0]; on_ = few(k); os.environ["LAB_DISC_SINCE"], was = "off", os.environ["LAB_DISC_SINCE"]
    off = few(k); os.environ["LAB_DISC_SINCE"] = was
    return on_[0] == 180 and off[0] == 0 and few(k) == on_ and lm_md5() == m, (on_, off)


for nm_, fn_ in (("A1", a1), ("A2", a2), ("A3", a3), ("A4", a4), ("A5", a5)):
    safe(nm_, fn_)
if OUT:
    open(os.path.join(OUT, "st.html"), "w", encoding="utf-8").write(raw("manoj", "/finance/lab/statement")[1])
print("WALK %d/%d" % (sum(RES), len(RES)))
