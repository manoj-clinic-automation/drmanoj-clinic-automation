#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1482.py <to> <live> <home_frame.py> <portal.py> -- S1482_LAB_SLIP_PHOTO on made-up databases: Add slip for every patient of reception, opened in place, gone after its days,
the switch, who may see it, the folder closed, nothing else of the pages changed."""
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


import base64                                                              # noqa: E402
import stat                                                                # noqa: E402
import subprocess                                                          # noqa: E402

try:
    import lab_slip as S
except ImportError:                                                        # the old files: every check below is red
    S = None
SL, DIR_ = "/finance/lab/slip", os.path.join(TMP, "slips")
PIC = lambda n=1, size=4000: b"\xff\xd8\xff\xe0" + bytes([n]) * size + b"\xff\xd9"      # noqa: E731 -- no picture of anybody
URL = lambda b: "data:image/jpeg;base64," + base64.b64encode(b).decode()               # noqa: E731
files = lambda: sorted(os.listdir(DIR_)) if os.path.isdir(DIR_) else []                # noqa: E731
SID = lambda lab, day=0: q("SELECT id FROM lab_sample WHERE lab_no=? AND day=? AND cancelled_at IS NULL", str(lab), iso(day))[0][0]      # noqa: E731


def post(u="shivani", **j):
    s, h = raw(u, SL + "/do", "post", json=j)
    try:
        return s, json.loads(h)
    except ValueError:
        return s, {}


def put(sid=None, n=1, u="shivani", **j):
    if sid:
        j["sid"] = sid
    return post(u, a="add", img=URL(PIC(n)), **j)


def rows_of(u="shivani", p="/finance/lab/r"):
    """{the patient's name: the card's own html}"""
    h = raw(u, p)[1]
    return dict((text(re.search(r"<b>(.*?)</b>", x).group(1)), x) for x in re.split(r"(?=<div class='kr'>)", h)[1:]), h


def wipe():
    c = J.con(); S.ensure(c); c.execute("DELETE FROM lab_slip"); c.commit(); c.close()
    for x in files():
        os.remove(os.path.join(DIR_, x))
    f.execute("DELETE FROM setting WHERE key LIKE 'lab.slip.%'"); f.commit(); S._LAST["t"] = 0


def age(i, k):
    c = J.con(); c.execute("UPDATE lab_slip SET at=? WHERE id=?", (iso(k) + " 10:00:00", i)); c.commit(); c.close()


def balanced(h):
    n = 0
    for t in re.findall(r"<(/?)div\b", re.sub(r"(?s)<(script|style)\b.*?</\1>", "", h)):
        n += -1 if t else 1
        if n < 0:
            return False
    return n == 0


def a1():
    """every patient on reception's page has Add slip -- lab, discount or none, unpaid, DTH, yesterday, an older report -- and the entry form has it before Save"""
    wipe()
    R_, h = rows_of()
    none = [n for n, x in R_.items() if x.count(">Add slip<") != 1]
    Y, hy = rows_of(p="/finance/lab/r?din=kal"); D_, hd = rows_of(p="/finance/lab/r?k=dth")
    none += [n for m in (Y, D_) for n, x in m.items() if x.count(">Add slip<") != 1]
    form = all(x.index("slForm(this)") < x.index("class='big dark'") for x in (h, hy, hd))
    return len(R_) > 8 and len(Y) > 2 and not none and form and all(balanced(x) for x in (h, hy, hd)), (len(R_), len(Y), len(D_), none, form, [balanced(x) for x in (h, hy, hd)])


def a2():
    """a photo added: kept closed (700, 600), the card says Slip ✓ with who, when and the day it goes; the other cards as before"""
    wipe(); i = SID(1); s, j = put(i)
    R_, _h = rows_of(); x = [v for v in R_.values() if "data-s='%d'" % i in v]
    m = [stat.S_IMODE(os.stat(p).st_mode) for p in [DIR_] + [os.path.join(DIR_, y) for y in files()]]
    s2, b = raw("shivani", SL + "/img?id=%s" % j.get("id"))
    return s == 200 and j["ok"] and j["goes"] == J.dm(iso(-7)) and "Shivani" in j["by"] and len(x) == 1 and "Slip ✓" in x[0] and "Add slip" not in x[0] and "data-g='%s'" % J.dm(iso(-7)) in x[0] and \
        sum("Slip ✓" in v for v in R_.values()) == 1 and m == [0o700, 0o600] and s2 == 200, (s, j, len(x), m, s2)


def a3():
    """the photo goes out as it came, to reception, Dr Bhawna and him; to nobody else, and never kept by the browser"""
    wipe(); i = put(SID(1), 7)[1]["id"]; got = {}
    for u in ("shivani", "alisha", "shavez", "bhawna", "manoj", "ranjit", "sukhveer", "parvesh", ""):
        WHO["user"] = u; r = cl.get(SL + "/img?id=%d" % i)
        got[u] = (r.status_code, r.get_data() == PIC(7), r.headers.get("Cache-Control"))
    ok = all(got[u] == (200, True, "private, no-store") for u in ("shivani", "alisha", "shavez", "bhawna", "manoj")) and all(got[u][0] == 403 and not got[u][1] for u in ("ranjit", "sukhveer", "parvesh", ""))
    no = [put(SID(1), 1, u)[0] for u in ("ranjit", "parvesh", "")] + [post(u, a="remove", id=i)[0] for u in ("ranjit", "")]
    return ok and no == [403] * 5 and len(files()) == 1, (got, no)


def a4():
    """a second photo of the same patient takes the place of the first; another patient's stays; Remove takes one away"""
    wipe(); a, b = SID(1), SID(2); put(a, 1); i2 = put(b, 2)[1]["id"]; i3 = put(a, 3, "alisha")[1]["id"]
    two = len(files()); s1, s2 = raw("shivani", SL + "/img?id=%d" % i2)[0], raw("shivani", SL + "/img?id=%d" % i3)[0]
    r = post(a="remove", id=i3); again = post(a="remove", id=i3)[0]
    g = q("SELECT gone_why, gone_by FROM lab_slip WHERE gone_at IS NOT NULL ORDER BY id")
    return two == 2 and (s1, s2) == (200, 200) and r[0] == 200 and again == 409 and len(files()) == 1 and g == [("replaced", "alisha"), ("removed", "shivani")] and raw("shivani", SL + "/img?id=%d" % i3)[0] == 404, (two, s1, s2, r, again, g, files())


def b1():
    """seven days: shown on the seventh day, not on the eighth, whether or not the deletion ran; the deletion then takes the picture and leaves the new ones"""
    wipe(); a, b, d = put(SID(1), 1)[1]["id"], put(SID(2), 2)[1]["id"], put(SID(3), 3)[1]["id"]
    age(a, 6); age(b, 7)
    see = [raw("bhawna", SL + "/img?id=%d" % x)[0] for x in (a, b, d)]
    had = len(files()); c = J.con(); p = S.purge(c, 7); c.close()
    return see == [200, 404, 200] and had == 3 and p == (1, 2, 0) and len(files()) == 2 and q("SELECT id, gone_why FROM lab_slip WHERE gone_at IS NOT NULL") == [(b, "time")], (see, had, p, files())


def b2():
    """three days when he says three; never more than seven, whatever stands in the setting"""
    wipe(); a, b = put(SID(1), 1)[1]["id"], put(SID(2), 2)[1]["id"]; age(a, 3); age(b, 2)
    s = [post("manoj", a="days", v=v)[0] for v in (3, 30, "x")]; n = S.days() if not s[0] == 200 else None
    with app.test_request_context("/"):
        n = S.days()
    see = [raw("shivani", SL + "/img?id=%d" % x)[0] for x in (a, b)]
    f.execute("UPDATE setting SET value='30' WHERE key='lab.slip.days'"); f.commit()
    with app.test_request_context("/"):
        n30 = S.days()
    return s == [200, 400, 400] and n == 3 and see == [404, 200] and n30 == 7 and S._days("0") == 7 and S._days(None) == 7, (s, n, see, n30)


def b3():
    """the nightly deletion by itself, as the crontab runs it: past their day gone, a stray file gone, the rest kept; the days read from the setting"""
    wipe(); a, b = put(SID(1), 1)[1]["id"], put(SID(2), 2)[1]["id"]; age(a, 5); age(b, 4)
    post("manoj", a="days", v=5)
    p0, p1 = os.path.join(DIR_, "a" * 32 + ".jpg"), os.path.join(DIR_, "b" * 32 + ".jpg")
    for p in (p0, p1):
        open(p, "wb").write(b"x")
    os.utime(p0, (time.time() - 2 * 86400,) * 2)
    r = subprocess.run([sys.executable, "-W", "ignore", "-B", S.__file__, "purge"], capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=os.pathsep.join((TO, LIVE))), cwd="/")
    return r.returncode == 0 and re.search(r"deleted 2, kept 1$", r.stdout.strip()) is not None and len(files()) == 2 and not os.path.exists(p0) and os.path.exists(p1), (r.returncode, r.stdout, r.stderr[-400:], files())


def c1():
    """his switch: off takes Add slip away everywhere and refuses a photo; the one already there still opens and still goes; on brings it back. Only he has it"""
    wipe(); i = put(SID(1), 1)[1]["id"]; no = [post(u, a="on", v=0)[0] for u in ("shivani", "bhawna", "ranjit", "")] + [post("bhawna", a="days", v=3)[0]]
    s = post("manoj", a="on", v=0)[0]; R_, h = rows_of(); x = [v for v in R_.values() if "Slip ✓" in v]
    off = ("Add slip" not in h, "slForm(this)" not in re.sub(r"(?s)<script\b.*?</script>", "", h), len(x) == 1 and "data-a='0'" in x[0], put(SID(2), 2)[0], post(a="remove", id=i)[0], raw("shivani", SL + "/img?id=%d" % i)[0])
    age(i, 8); c = J.con(); p = S.purge(c, 7); c.close()
    clean = "class='slb" not in rows_of()[1] and "function slAdd" not in rows_of()[1]
    s2 = post("manoj", a="on", v=1)[0]; back = "Add slip" in rows_of()[1]
    said = [r[0] for r in q("SELECT field FROM lab_answer WHERE key LIKE 'lab.slip.%'")] if "key" in [r[1] for r in q("PRAGMA table_info(lab_answer)")] else ["-"]
    return no == [403] * 5 and (s, s2) == (200, 200) and off == (True, True, True, 409, 409, 200) and p == (1, 0, 0) and clean and back and said, (no, s, off, p, clean, s2, back, said)


def d1():
    """Dr Bhawna's and his card of that patient has the slip in one line; of a patient with a discount and no slip, Add slip; of any other, nothing more than before"""
    wipe(); put(SID(1), 1)
    c = J.con(); c.execute("UPDATE bills SET disc=0"); c.execute("UPDATE bills SET disc=200 WHERE refno=?", (B["cut"].split("|")[1],)); c.commit(); c.close()
    P_1 = lambda u, bk: raw(u, "/finance/lab/b/patient?k=" + bk)           # noqa: E731
    out = []
    for u in ("bhawna", "manoj"):
        a, b, d = (P_1(u, B[k])[1] for k in ("ok", "cut", "ur"))
        out.append((a.count("class='cr slc'"), "Shivani" in text(a), ">Open<" in a, b.count("class='cr slc'"), ">Add slip<" in b, "slc'" not in d and "slAdd" not in d, balanced(a) and balanced(b), a.index("cr slc") < a.index("What happened")))
    return out == [(1, True, True, 1, True, True, True, True)] * 2, out


def d2():
    """his page: the switch, the days, the photos kept now by name; Dr Bhawna sees the photos, not the switch; the staff neither. The way to it on his home and on the cash page"""
    wipe(); put(SID(1), 1); put(SID(2), 2)
    a, b, n = raw("manoj", SL + "/photos"), raw("bhawna", SL + "/photos"), raw("ranjit", SL + "/photos")
    ta, tb = text(a[1]), text(b[1])
    return (a[0], b[0], n[0]) == (200, 200, 403) and "Kept now · 2" in ta and "Rakesh Verma" in ta and "Sunita Devi" in ta and "3 days 5 days 7 days" in ta and "Kept now · 2" in tb and "slSet(this" not in b[1] and raw("shivani", SL + "/photos")[0] == 403 and \
        SL + "/photos" in raw("manoj", "/finance/lab/me")[1] and "Slip photos · 2" in text(raw("bhawna", "/finance/lab/b/money")[1]) and balanced(a[1]), (a[0], b[0], n[0], ta[-500:], text(raw("bhawna", "/finance/lab/b/money")[1])[:200])


def e1():
    """a slip on an entry whose Labmate bill is put right goes with the entry, never with the bill; one added to a bill with no entry is found by the bill"""
    wipe(); i = SID(1); put(i, 1)
    c = J.con(); c.execute("UPDATE lab_match SET bkey=? WHERE sample_id=?", (B["hb"], i)); c.commit()
    d_ok, d_no = {"sid": i, "bkey": B["hb"]}, {"sid": None, "bkey": B["ok"]}
    with app.test_request_context("/"):
        x = (S.of(c, d_ok) is not None, S.of(c, d_no) is None)
    c.execute("UPDATE lab_match SET bkey=? WHERE sample_id=?", (B["ok"], i)); c.commit()
    j = put(None, 5, bk=B["tb"])[1]
    with app.test_request_context("/"):
        y = ((S.of(c, {"sid": None, "bkey": B["tb"]}) or {}).get("id") == j["id"], (S.of(c, {"sid": 999, "bkey": B["tb"]}) or {}).get("id") == j["id"])
    c.close()
    return x == (True, True) and y == (True, True) and q("SELECT COUNT(*) FROM lab_slip WHERE sample_id IS NOT NULL AND bkey IS NOT NULL") == [(0,)], (x, y)


def e2():
    """what is not a photo, too big, of nobody, of a cancelled entry: refused, and nothing is left in the folder"""
    wipe(); i = SID(1)
    rec(lab=91, slip=8291, cash=10); k = SID(91); raw("shivani", "/finance/lab/j/api", "post", json={"a": "cancel", "id": k})
    got = [post(a="add", sid=i, img=URL(b"GIF89a" + b"x" * 4000))[0], post(a="add", sid=i, img="data:image/jpeg;base64,@@@")[0], post(a="add", sid=i)[0], post(a="add", sid=i, img=URL(PIC(1, 1000 * 1024)))[0], post(a="add", sid=i, img=URL(PIC(1, 2000 * 1024)))[0],
           put(99999)[0], put(None, 1, bk="labpc|nobody")[0], put(None)[0], put(k)[0], raw("shivani", SL + "/do", "post", data="a=add")[0], post(a="zzz")[0]]
    return got == [400, 400, 400, 400, 413, 400, 400, 400, 400, 415, 400] and files() == [] and raw("shivani", SL + "/img?id=../../x")[0] == 404, (got, files())


def e3():
    """the pages with no slip on them are byte for byte the old ones, and Labmate's tables are not touched"""
    wipe()
    pages = [(u, p) for u, p in (("shivani", "r/reports"), ("shivani", "r/balance"), ("shivani", "statement"), ("ranjit", "pending"), ("bhawna", "b"), ("bhawna", "b/pending"), ("bhawna", "b/reception"), ("bhawna", "b/money"))]
    bad_ = [p for u, p in pages if "slb" in raw(u, "/finance/lab/" + p)[1] or "lab/slip" in raw(u, "/finance/lab/" + p)[1]]
    f.execute("INSERT INTO setting VALUES ('lab.slip.on','0',NULL)"); f.commit()
    h = raw("shivani", "/finance/lab/r")[1]
    rr, old = W_._row_rec, W_._old_row
    import lab_slip as Z
    plain = "slb" not in h and "slp" not in h
    wipe()
    return not bad_ and plain and rr is W_._row_rec and old is W_._old_row and Z is S, (bad_, plain)


import lab_journey_web as W_                                               # noqa: E402
raw("manoj", "/finance/lab/b/api", "post", json={"a": "on"})                # Dr Bhawna has her pages, as live
for nm_, fn_ in (("A1", a1), ("A2", a2), ("A3", a3), ("A4", a4), ("B1", b1), ("B2", b2), ("B3", b3), ("C1", c1), ("D2", d2), ("E1", e1), ("E2", e2), ("E3", e3), ("D1", d1)):
    safe(nm_, fn_)
if OUT and S:                                                              # the made-up pages, for a look at them
    wipe(); put(SID(1), 1)
    for u_, p_, n_ in (("shivani", "/finance/lab/r", "samples"), ("bhawna", "/finance/lab/b/patient?k=" + B["ok"], "card_slip"), ("bhawna", "/finance/lab/b/patient?k=" + B["cut"], "card_add"), ("manoj", SL + "/photos", "his"), ("manoj", "/finance/lab/me", "me"), ("shivani", "/finance/lab/r", "samples_off")):
        if n_ == "samples_off":
            post("manoj", a="on", v=0)
        open(os.path.join(OUT, n_ + ".html"), "w", encoding="utf-8").write(raw(u_, p_)[1])
print("WALK %d/%d" % (sum(RES), len(RES)))
