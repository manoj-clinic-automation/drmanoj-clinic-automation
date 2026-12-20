#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1483.py <to> <live> <home_frame.py> <portal.py> -- S1483_LAB_PATIENT_CARD on made-up databases: the card's one box and money line, which lines are asked, words judged, DLC only when complete,
still to come, what happened, the call buttons and their page."""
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


def a1():
    """his 18-Dec Lab No. 9 again: the amount, the discount, what was paid, how, when and to whom; the report and PS in the same box"""
    fresh(); rec(lab=51, slip=8251, cash=5000)
    k = new(0, "11:40", 51, "MADE UP KIRAN", (CBC, CRE), net=5000, req="8251", printed="12:30"); res(k, *(CBCL() + ((CRE, "1.9", "mg", "0.6", "1.2"),)))
    c = J.con(); c.execute("UPDATE bills SET p_charge=6900, disc=1900 WHERE refno=?", (k.split("|")[1],)); J.refresh(c, iso(0)); J.lab_tap(c, "sukhveer", "lab_handed", J.item_of(c, None, k)["sid"], k, value="ps"); c.close()
    h = PT(k); t = text(h); b = text(re.search(r"<div class='c-b'.*?</div></div></div>", h, re.S).group(0))
    return b.startswith("At reception since 4:05 pm PS Yes ₹6,900 Discount ₹1,900 Paid ₹5,000 Cash · 4:05 pm · Shivani") and "bill" not in b.lower() and "PS:" not in t and "40 M · Dr Arora · " in t and "Not compared" not in t and "Not in yet" not in t and "Still to come" not in t, (b, t[:300])


def a2():
    """unpaid is not a full discount: 'Balance' with the way to change it, or 'Full discount' and never 'Paid'; DTH is never a balance"""
    u = new(0, "11:41", 52, "MADE UP UNPAID", (CRE,), net=900, bal=900, receipt=0); z = new(0, "11:42", 53, "MADE UP FREE", (CRE,), net=0, receipt=0)
    c = J.con(); c.execute("UPDATE bills SET p_charge=1200, disc=1200 WHERE refno=?", (z.split("|")[1],)); c.commit(); c.close()
    m = lambda k: text(re.search(r"<div class='c-m'>.*?</div></div>|<div class='c-m'>.*?</div>", PT(k), re.S).group(0))      # noqa: E731
    a, b, d = m(u), m(z), m(B["dth"])
    return a == "₹900 Balance ₹900 Nothing paid yet Change to discount" and b.startswith("₹1,200 Full discount") and "Paid" not in b and "Balance" not in d and "Paid" not in d and "DTH Ayushman" in d, (a, b, d)


def a3():
    """part paid: the balance on the first line, what was paid on the second; a payment taken later is a line of its own, and gone when it was taken out"""
    rec(lab=54, slip=8254, upi=2000, balance=700); k = new(0, "11:43", 54, "MADE UP PART", (CRE,), net=2700, bal=700, receipt=2000, req="8254")
    m = lambda: text(re.search(r"<div class='c-m'>.*?</div></div>", PT(k), re.S).group(0))      # noqa: E731
    a = m(); c = J.con(); import lab_payfix as PF; PF._take(c, "alisha", k, cash=700, from_who="Patient"); c.commit(); i = c.execute("SELECT MAX(id) FROM lab_bal WHERE kind='taken'").fetchone()[0]
    b = m(); PF.take_out(c, "manoj", i, "Wrong amount"); c.close(); d = m()
    return a == "₹2,700 Balance ₹700 Paid ₹2,000 UPI · 4:05 pm · Shivani Change to discount" and b == "₹2,700 Paid ₹2,700 ₹2,000 UPI · 4:05 pm · Shivani ₹700 cash · 4:05 pm · Alisha Correct" and d == a, (a, b, d)


def b1():
    """F-2325: headings, profile names and lines this lab never fills are no results: of nine tests two complete says so; the same words on the day list"""
    fresh(); k = new(0, "11:44", 55, "MADE UP NINE", (CBC, CRE, UA), net=900); res(k, *(CBCL() + (("G02", ""), ("G02S01", ""), (CRE, "", "mg", "0.6", "1.2"), (UA, "", "mg", "3", "7"))))
    t = text(PT(k)); dl = text(raw("bhawna", "/finance/lab/b")[1])
    i = dl.find("55 · Made Up Nine")
    q2 = "In the lab, 1 of 3 tests complete" in t and "Still to come · 2 Creatinine Uric acid" in t and "Monocytes" not in t and "1 of 3" in dl[i:i + 120]
    c = J.con(); p = C.progress(c, J.item_of(c, None, k)); c.close()
    return q2 and p == (True, 1, 3), (t[:500], dl[i:i + 120], p)


def b2():
    """F-2326: a differential count that is not finished is neither shown nor judged; finished, it is"""
    fresh(); k = new(0, "11:45", 56, "MADE UP DLC", (CBC,), net=400); res(k, *CBCL("100", "", "")); t1 = text(PT(k)); res(k, *CBCL("82", "15", "3")); t2 = text(PT(k))
    c = J.con(); c.execute("INSERT OR REPLACE INTO lm_report (source, refno, printed, first_print) VALUES ('labpc',?,'Y',?)", (k.split("|")[1], iso(0) + " 13:00:00")); c.commit(); c.close(); res(k, *CBCL("100", "", "")); t3 = text(PT(k))
    return "Neutrophils" not in t1 and "Still to come · 1 DLC" in t1 and "TLC 13,400 ↑ 4,000–11,000" in t1 and "Neutrophils 82 ↑ 45–75" in t2 and "Lymphocytes 15 ↓" in t2 and "Still to come" not in t2 and "Neutrophils" not in t3 and "DLC Not complete in Labmate" in t3 and "Still to come" not in t3, (t1[:400], t2[:400], t3[:500])


def b3():
    """F-2327: the words as they stand on the live reports of December, each against Labmate's own range"""
    J_ = lambda *x: C.judge(*x)                                            # noqa: E731
    want = {("Nil", "Nil", "", "G03S02T02"): "in", ("(++)", "Nil", "", "G03S02T02"): "out", ("Trace", "Nil", "", "G03S02T02"): "out", ("(+)", "Nil", "", "G03S02T03"): "out", ("Present", "NEGATIVE", "", "G03S05T09"): "out", ("1-2", "5-6", "", "G03S03T01"): "in",
            ("16-18", "5-6", "", "G03S03T01"): "high", ("FULL FIELD", "5-6", "", "G03S03T01"): "high", ("In clumps", "5-6", "", "G03S03T01"): "high", ("0-2", "0-1", "", "G03S03T01"): "high", ("10-12", "Nil", "", "G03S03T02"): "high", ("Calcium Oxalate 2-3", "NA", "", "G03S03T07"): "out",
            ("Amorphous Urates", "NA", "", "G03S03T07"): "out", ("NA", "NA", "", "G03S03T07"): "in", ("Present", "Absent", "", "G03S01T07"): "out", ("Absent", "Absent", "", "G03S01T07"): "in", ("Not Clear", "Clear", "", "G03S01T04"): "out", ("Hazy", "Clear", "", "G03S01T04"): "out",
            ("Transperant", "Clear", "", "G03S01T04"): "in", ("Yellow", "Pale Yellow", "", "G03S01T03"): None, ("1.020", "Q.N.S.", "", "G03S01T05"): None, ("2-3", "", "", "G03S03T06"): None, ("NEGATIVE", "POSITIVE", "", "G01S01T21"): None, ('"B"', '"A"', "", "G01S01T20"): None,
            ('"A"', '"A"', "", "G01S01T20"): None, ("NON REACTIVE", "NON REACTIVE", "", "G08S02T13"): "in", ("REACTIVE", "NON REACTIVE", "", "G08S02T13"): "out", ("NK NEGATIVE", "", "", "G08S01T26"): "in", ("POSITIVE", "", "", "G08S02T19"): "out", ("negative", "", "", "G08S02T19"): "in",
            ("Negative", "", "", "G12S02T07"): "in", ("Acidic", "Acidic", "", "G03S01T06"): "in", ("79", "", "", "G17S01T01"): None, ("13.2", "12", "16", "G01S01T02"): "in", ("<0.5", "Up to 5", "", "G08S03T02"): "in", ("<9", "5", "10", "G02S01T10"): None, ("1,20,000", "150000", "450000", "G01S01T24"): "low",
            ("Soft", "Seni Formed", "", "G04S01T02"): None, ("NOT DETECTED", "NOT DETECTED", "", "G08S01T99"): "in", ("Weakly Positive", "Negative", "", "G08S01T99"): "out", ("clear", "", "", "G17S01T02"): "in"}
    bad = dict((k, (J_(*k), v)) for k, v in want.items() if J_(*k) != v)
    return not bad, bad


def b4():
    """words and reports on paper are plain lines under the others; blood group with its Rh in one line, never judged; nobody is told to read them himself"""
    fresh(); k = new(0, "11:46", 57, "MADE UP WORDS", (CRE, "G01S01T20", "G01S01T21", "G08S03T02"), net=900, printed="12:00")
    res(k, (CRE, "1.0", "mg", "0.6", "1.2"), ("G01S01T20", '"B"', "", '"A"', '"A"'), ("G01S01T21", "NEGATIVE", "", "POSITIVE", "POSITIVE"), ("G08S03T02", "Patient report", "mg", "", ""), ("G03S01T05", "1.020", "", "Q.N.S.", "Q.N.S."), ("G03S03T01", "16-18", "", "5-6", "5-6"))
    h = PT(k); t = text(h); x = [text(y) for y in re.findall(r"<div class='tn'>.*?</div>", h)]
    return "Blood group B negative" in x and "CRP On the printed report" in x and any(y.startswith("Specific") or "gravity" in y for y in x) and "Pus cells, urine 16-18 ↑ 5–6" in t and "read them yourself" not in t and "Patient report" not in t and "In range · 1 Creatinine 1.0" in t, (x, t[:700])


def c1():
    """what happened, in order and in plain words: the slip, the payment, Labmate's entry, the discount with its amount and time, the print, the hand-over"""
    k = [x[0] for x in q("SELECT 'labpc|'||refno FROM bills WHERE name='MADE UP KIRAN'")][0]
    L_ = sqlite3.connect(os.environ["LAB_DB"])
    for i, (a, hm, disc) in enumerate((("A", "11:40", 0), ("M", "11:52", 1900), ("M", "12:40", 1900))):
        L_.execute("INSERT INTO lm_activity (source, id, at, login, pc, act, refno, p_charge, disc, net, receipt, bal) VALUES ('labpc',?,?,'AAR','LABPC',?,?,6900,?,?,5000,0)", (9000 + i, iso(0) + " %s:00" % hm, a, k.split("|")[1], disc, 6900 - disc))
    L_.commit(); L_.close()
    h = PT(k); w = [text(x) for x in re.findall(r"<div class='tl3'>.*?</div>", h)]
    s = " | ".join(w)
    return all(x in s for x in ("11:40 am Entered in Labmate · staff login", "11:52 am Discount ₹1,900 · staff login", "12:30 pm Printed, changed in Labmate after that", "4:05 pm Received, booking slip 8251 · Shivani", "4:05 pm Paid ₹5,000 cash · Shivani", "Given to reception, PS Yes · Sukhveer")) and s.count("Discount") == 1 and \
        "no edit after" not in s and "<summary><span>What happened</span><em>%d steps" % len(w) in h and "<details class='cr fd3 c-f'><summary><span>What happened" in h, w


def c2():
    """the correction asked of the lab still reaches it, from its own fold with the three ready reasons; the fold stands open until the lab has done it"""
    k = [x[0] for x in q("SELECT 'labpc|'||refno FROM bills WHERE name='MADE UP KIRAN'")][0]
    h0 = PT(k); WHO["user"] = "bhawna"; j = cl.post("/finance/lab/report/api", json={"a": "fix", "k": k, "note": "Please run it again"}).get_json(); h1 = PT(k)
    return j.get("ok") and all(x in h0 for x in ("Run it again", "Typing mistake", "Name or age wrong")) and "c-f'><summary><span>Ask the lab" in h0 and "c-f' open><summary><span>Ask the lab" in h1 and "Please run it again" in text(h1) and "Please run it again" in text(raw("ranjit", "/finance/lab/pending")[1]), text(h1)[:300]


def c3():
    """every card of the day opens whole, for both; the pages are sound; a name with a tag in it stays words; nothing is written by looking"""
    n0 = q("SELECT COUNT(*) FROM lab_event"), q("SELECT COUNT(*) FROM lab_bal")
    us = set(H.unescape(x) for d in ("", "?d=" + iso(1), "?d=" + iso(2)) for x in re.findall(r"class='cp [^>]*href='([^']+)'", raw("manoj", "/finance/lab/b" + d)[1])); bad = []
    for x in us:
        for u in ("bhawna", "manoj"):
            s, h = raw(u, x); m = re.sub(r"(?s)<(script|style)\b.*?</\1>", "", h)
            if s != 200 or "What happened" not in h or m.count("<div") != m.count("</div>") or m.count("<details") != m.count("</details>") or "<script>alert" in m.lower() or "None" in text(h):
                bad.append((x[-12:], s, m.count("<div"), m.count("</div>")))
    return len(us) > 20 and not bad and (q("SELECT COUNT(*) FROM lab_event"), q("SELECT COUNT(*) FROM lab_bal")) == n0, (len(us), bad[:4])


def d1():
    """the call buttons: none until he has typed the numbers; then Sukhveer and reception at the foot of his and Dr Bhawna's pages, Dr Bhawna on reception's and the lab's; a wrong number is refused; nobody else sets or reads them"""
    P = (("bhawna", "/finance/lab/b"), ("manoj", "/finance/lab/b/patient?k=" + B["ok"]), ("bhawna", "/finance/lab/b/you"), ("shivani", "/finance/lab/r"), ("shivani", "/finance/lab/r/reports"), ("ranjit", "/finance/lab/pending"), ("ranjit", "/finance/lab/subah"))
    b0 = [raw(u, p)[1].count("tel:+91") for u, p in P]
    post = lambda u, **n: raw(u, CA.DO, "post", json={"n": n})[0]          # noqa: E731
    no = [post(u, sukhveer=MOB(1)) for u in ("bhawna", "shivani", "ranjit", "")] + [post("manoj", sukhveer="12345", reception="", bhawna=""), raw("bhawna", CA.PAGE)[0], raw("shivani", CA.PAGE)[0]]
    s = post("manoj", sukhveer=MOB(11), reception="+91 " + MOB(22), bhawna="0" + MOB(33))
    got = [re.findall(r"tel:\+91(\d+)", raw(u, p)[1]) for u, p in P]; A, R_, D_ = MOB(11), MOB(22), MOB(33)
    pg = raw("manoj", CA.PAGE); me = CA.PAGE in raw("manoj", "/finance/lab/me")[1]
    other = [raw(u, p)[1].count("callbar") for u, p in (("shivani", "/finance/lab/statement"), ("manoj", "/finance/lab/tests"))]
    s2 = post("manoj", sukhveer=A, reception="", bhawna=D_); one = re.findall(r"tel:\+91(\d+)", raw("bhawna", "/finance/lab/b")[1])
    kept = q("SELECT COUNT(*) FROM lab_answer WHERE key LIKE 'lab.call%' OR value LIKE ?", "%" + A + "%") if "key" in [x[1] for x in q("PRAGMA table_info(lab_answer)")] else [(0,)]
    return b0 == [0] * 7 and no == [403] * 4 + [400, 403, 403] and s == 200 and got == [[A, R_]] * 3 + [[D_]] * 4 and pg[0] == 200 and all(x in pg[1] for x in (A, R_, D_)) and me and other == [0, 0] and s2 == 200 and one == [A] and kept == [(0,)], (b0, no, s, got, me, other, one, kept)


for nm_, fn_ in (("A1", a1), ("A2", a2), ("A3", a3), ("B1", b1), ("B2", b2), ("B3", b3), ("B4", b4), ("C1", c1), ("C2", c2), ("C3", c3), ("D1", d1)):
    safe(nm_, fn_)
if OUT and C:                                                              # the made-up pages, for a look at them
    for nm_, f_ in (("MADE UP KIRAN", "ready"), ("MADE UP NINE", "inlab"), ("MADE UP PART", "part"), ("MADE UP FREE", "free"), ("MADE UP WORDS", "words"), ("MADE UP UNPAID", "unpaid")):
        open(os.path.join(OUT, f_ + ".html"), "w", encoding="utf-8").write(PT(q("SELECT 'labpc|'||refno FROM bills WHERE name=?", nm_)[0][0]))
    for u_, p_, n_ in (("bhawna", "/finance/lab/b", "day"), ("manoj", CA.PAGE, "calls"), ("shivani", "/finance/lab/r", "rec")):
        open(os.path.join(OUT, n_ + ".html"), "w", encoding="utf-8").write(raw(u_, p_)[1])
print("WALK %d/%d" % (sum(RES), len(RES)))
