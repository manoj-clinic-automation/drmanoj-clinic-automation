#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1478.py <to> <live> <home_frame.py> <portal.py> -- S1478_LAB_LIST_EXACT on made-up databases: the list for support by codes, one FT4, CSF R/M,
the samples and the ten report times, PSDTH from the printed reports, the page kept ready."""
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


def c1():
    """Labmate's MACROSCOPIC is CSF R/M on a card, CSF examination in a register, and no longer asked about"""
    import lab_names as N
    c = J.con(); u = N.unlisted(c); c.close(); t = text(raw("manoj", "/finance/lab/b")[1])
    return "CSF R/M" in t and "MACROSCOPIC" not in t and not [x for x in u if "MACROSCOPIC" in x[1]] and N.find("MACROSCOPIC") == "c s f" and X_.say("Macroscopic") == "CSF examination" and X_.say("MACROSCOPIC APPEARENCE") == "MACROSCOPIC APPEARENCE", (u, t[:400])


def s1():
    """21 samples stand confirmed; ten tests have no report time and are asked for it; what he types is kept, and the count goes down"""
    d = feed_(); last = len(d["groups"]) - 1; ask = [t for t in d["tests"] if not t[6]["ok"] and t[2] != last]
    t = next(t for t in ask if t[1] == "Bone biopsy"); card = dict(t[6], h=168, ok=1)
    s = raw("manoj", "/finance/lab/masters/api", "post", json={"a": "ms_save", "ver": d["ver"], "rates": {}, "costs": {}, "packs": [], "cards": {t[0]: card}})[0]
    d2 = feed_(); t2 = next(x for x in d2["tests"] if x[0] == t[0]); pg = raw("manoj", "/finance/lab/tests")[1]
    return len(ask) == 10 and all(re.search("biopsy|marrow|Malignant|AFB culture|Fungal", x[1]) for x in ask) and s == 200 and t2[6]["h"] == 168 and t2[6]["ok"] == 1 and "no report time yet" in pg and "samples to confirm" not in pg, ([x[1] for x in ask], s, t2[6])


def p1():
    """PSDTH: every report printed at DTH; the count in hand runs from the first PS given; the statement's foot too"""
    c = J.con(); a = J.ps_state(c, "dth"); t = text(raw("manoj", "/finance/lab/b/ps")[1])
    c.execute("INSERT INTO lab_ps (place, kind, qty, who, at) VALUES ('dth','issue',40,'manoj',?)", (iso(0) + " 11:03:00",)); c.execute("INSERT INTO lab_ps (place, kind, qty, who, at) VALUES ('dth','spoilt',1,'x',?)", (iso(0) + " 12:00:00",)); c.commit()
    b = J.ps_state(c, "dth"); st = W_.statement_data(c, iso(0))["ps"]["dth"]; y = W_.statement_data(c, iso(1))["ps"]["dth"]["used"]
    c.execute("DELETE FROM lab_ps WHERE place='dth'"); c.commit(); lab = J.ps_state(c, "lab"); c.close()
    mo = 7 + (2 if iso(1)[:7] == iso(0)[:7] else 0)
    return (a["used_today"], a["in_hand"], a["month"]["used"]) == (7, 0, mo) and "7 used and 0 spoilt today" in t and "read till" in t and b["in_hand"] == 40 - 4 - 1 and b["issue_due"] is False and st["used"] == 7 and y == 2 and "known" not in lab, (a, b, st, y, t[:600])


def p2():
    """the DTH copy cannot be read: the page says so and stands"""
    import lab_ps as Q
    keep = os.environ["LAB_DTH_DB"]; os.environ["LAB_DTH_DB"] = keep + ".none"
    try:
        s, h = raw("manoj", "/finance/lab/b/ps"); c = J.con(); p = J.ps_state(c, "dth"); D = W_.statement_data(c, iso(0))["ps"]["dth"]["used"]; c.close()
    finally:
        os.environ["LAB_DTH_DB"] = keep
    return s == 200 and "could not be read just now" in text(h) and p["used_today"] == 0 and D == 0 and Q.day(iso(0)) == 7, (s, p, D)


def v1():
    """the page is kept while nothing changed, and is new at once after a save, a new Labmate list or a new bill"""
    a = feed_(); k = list(LM._KEPT.items())[0]; b = feed_(); same = list(LM._KEPT.items())[0][1] is k[1]
    MP_._write("m_rate", "x:ft4", "rate", "360", "manoj"); r = next(t for t in feed_()["tests"] if t[0] == "x:ft4")[4]; MP_._write("m_rate", "x:ft4", "rate", "350", "manoj")
    c = sqlite3.connect(os.environ["LAB_DB"]); c.execute("INSERT INTO lm_master VALUES ('TEST',6000,?)", (J9("G08S03T77", "MADE UP NEW TEST", 111),)); c.commit(); n = [t for t in feed_()["tests"] if t[1] == "MADE UP NEW TEST"]
    c.execute("DELETE FROM lm_master WHERE i=6000"); c.commit(); n2 = [t for t in feed_()["tests"] if t[1] == "MADE UP NEW TEST"]; lm = MP_.labmate(c)[0]; ip = LM._in_old(c, lm) == MP_._in_packages(c, lm) and MP_._in_packages(c, lm) is MP_._in_packages(c, lm) and "ZZ" in MP_._in_packages(c, [{"kind": "package", "code": "ZZ", "rate": 5}]); c.close()
    return a == b and same and r == 360 and len(n) == 1 and not n2 and ip, (same, r, n, n2, ip)


def x1():
    """his patient: 3,500 in Labmate, the same 1,700 entered twice by two names; one taken out -- the day's cash, the balance, the part payments and the steps hold one"""
    c = J.con(); bk = B["imr"]; D0_ = W_.statement_data(c, iso(0))["cash"]
    J._take_free = PF._take; PF._take(c, "shivani", bk, cash=1700, staff="Alisha", final=False, from_who="Alisha"); PF._take(c, "shivani", bk, cash=1700, final=False, from_who="Patient")
    D1_ = W_.statement_data(c, iso(0))["cash"]; due1 = J.bal_of(c, bk)["due"]; pg = text(raw("manoj", PF.PAGE)[1]); w1 = len([x for x in J.part_waits(c) if x["bkey"] == bk]); ids = [r[0] for r in c.execute("SELECT id FROM lab_bal WHERE bkey=? AND kind='taken' ORDER BY id", (bk,))]; c.commit()
    no = [raw(u, PF.DO, "post", json={"a": "out", "id": ids[0], "why": "Entered twice"})[0] for u in ("shivani", "ranjit", "")], raw("manoj", PF.DO, "post", json={"a": "out", "id": ids[0], "why": ""})[0]
    ok = raw("manoj", PF.DO, "post", json={"a": "out", "id": ids[0], "why": "Entered twice"})[0]; again = raw("manoj", PF.DO, "post", json={"a": "out", "id": ids[0], "why": "Entered twice"})[0]
    r = J.bal_of(c, bk); D2_ = W_.statement_data(c, iso(0))["cash"]; w2 = [x for x in J.part_waits(c) if x["bkey"] == bk]; ev = c.execute("SELECT COUNT(*) FROM lab_event WHERE bkey=? AND kind='bal_taken'", (bk,)).fetchone()[0]; pg2 = text(raw("bhawna", PF.PAGE)[1]); c.close()
    return (D1_ - D0_ == 3400 and due1 == 100 and w1 == 2 and "Looks entered twice · 2" in pg and no == ([403, 403, 403], 400) and ok == 200 and again == 400 and r["due"] == 1800 and r["taken"] == 1700 and D2_ - D0_ == 1700
            and len(w2) == 1 and w2[0]["from_who"] == "Patient" and ev == 1 and "Looks entered twice" not in pg2 and "Taken out · 1" in pg2), (D0_, D1_, D2_, due1, w1, no, ok, again, r["due"], len(w2), ev, pg[:300])


def x2():
    """put back: all as it was; put back twice, or beyond what is due: refused"""
    c = J.con(); bk = B["imr"]; i = c.execute("SELECT id FROM lab_bal WHERE bkey=? AND kind='taken_x'", (bk,)).fetchone()[0]; c.commit()
    ok = raw("manoj", PF.DO, "post", json={"a": "back", "id": i})[0]; r = J.bal_of(c, bk); w = len([x for x in J.part_waits(c) if x["bkey"] == bk]); two = raw("manoj", PF.DO, "post", json={"a": "back", "id": i})[0]
    raw("manoj", PF.DO, "post", json={"a": "out", "id": i, "why": "Entered twice"}); c.commit(); PF._take(c, "manoj", bk, cash=500); over = raw("manoj", PF.DO, "post", json={"a": "back", "id": i}); r2 = J.bal_of(c, bk); c.close()
    return ok == 200 and r["due"] == 100 and w == 2 and two == 400 and over[0] == 400 and "Only" in over[1] and r2["due"] == 1300, (ok, r["due"], w, two, over, r2["due"])


def x3():
    """a staff member's account goes back with it"""
    c = J.con(); bk = B["hold"]; sid = J.save_sample(c, "shivani", iso(0), "lab", 44, slip="8244")
    sid = c.execute("SELECT id FROM lab_sample WHERE lab_no='44' ORDER BY id DESC").fetchone()[0]; c.execute("INSERT OR REPLACE INTO lab_match (sample_id, bkey, how, at) VALUES (?,?,?,?)", (sid, bk, "walk", iso(0) + " 12:00:00")) if c.execute("SELECT COUNT(*) FROM lab_match WHERE sample_id=?", (sid,)).fetchone()[0] == 0 else c.execute("UPDATE lab_match SET bkey=? WHERE sample_id=?", (bk, sid))
    c.execute("INSERT INTO staff_balance (staff, sample_id, amount, kind, who, at) VALUES ('Vikki',?,600,'owed','shivani',?)", (sid, iso(0) + " 12:01:00")); c.commit(); h = lambda: J.owed_left(c).get(("Vikki", sid))      # noqa: E731
    a = h(); PF._take(c, "shivani", bk, cash=600, staff="Vikki", final=False, from_who="Vikki"); b = h(); i = c.execute("SELECT MAX(id) FROM lab_bal WHERE bkey=? AND kind='taken'", (bk,)).fetchone()[0]; c.commit()
    raw("manoj", PF.DO, "post", json={"a": "out", "id": i, "why": "Wrong patient"}); d = h(); raw("manoj", PF.DO, "post", json={"a": "back", "id": i}); e = h(); c.close()
    return (a, b, d, e) == (600, 0, 600, 0), (a, b, d, e)


def x4():
    """the same amount for the same bill and day is said, not kept: staff never, he only after ten minutes; another amount goes through; the way to the page stands on his three pages, never on staff's"""
    c = J.con(); bk = B["twice"]; J.bal_take(c, "shivani", bk, cash=200, final=False); er = []
    for u in ("shivani", "manoj"):
        try:
            J.bal_take(c, u, bk, cash=150, upi=50, final=False); er.append("kept")
        except ValueError as ex:
            er.append(str(ex))
    J.bal_take(c, "shivani", bk, cash=100, final=False); c.execute("UPDATE lab_bal SET at=? WHERE bkey=? AND cash=200", (iso(0) + " 08:00:00", bk)); c.commit(); J.bal_take(c, "manoj", bk, cash=200); r = J.bal_of(c, bk)["taken"]; c.close()
    link = [PF.PAGE in raw(u, p)[1] for u, p in (("manoj", W_.PAY_PAGE), ("manoj", "/finance/lab/b/money"), ("manoj", "/finance/lab/b/balances"), ("shivani", "/finance/lab/r/balance"), ("shivani", "/finance/lab/r"))]
    return "पहले ही" in er[0] and "already entered" in er[1] and r == 500 and link == [True, True, True, False, False] and raw("shivani", PF.PAGE)[0] == 403, (er, r, link)


try:
    import lab_payfix as PF
except ImportError:                                                        # the old files: every X is red
    PF = None
import lab_one_exam as X_                                                  # noqa: E402
import lab_journey_web as W_                                               # noqa: E402
for nm_, fn_ in (("A1", a1), ("A2", a2), ("A3", a3), ("F1", f1), ("F2", f2), ("C1", c1), ("S1", s1), ("P1", p1), ("P2", p2), ("V1", v1), ("X1", x1), ("X2", x2), ("X3", x3), ("X4", x4)):
    safe(nm_, fn_)
safe("D1", lambda: ([raw(u, P_)[0] for u in ("manoj", "bhawna", "shivani", "ranjit", "")] == [200, 200, 403, 403, 403] and raw("shivani", "/finance/lab/b/ps")[0] == 403 and MD1 == lm_md5(), "doors, or Labmate's tables"))
print("WALK %d/%d" % (sum(RES), len(RES)))
