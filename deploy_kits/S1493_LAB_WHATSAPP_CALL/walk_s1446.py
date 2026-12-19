#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1446.py -- S1446_BHAWNA_CHANGES_PRICES_DTH (NK Pathology, session 732, 18-Dec-2026): the last pages of Dr Bhawna's portal, through the real Flask
mounts (lab_door, bhawna_home) on MADE-UP databases.
  python3 -B walk_s1446.py <to/ folder> <the other live lab files, bhawna_home's too> <home_frame.py>  -> 'WALK n/m' last. W1446_OUT=<folder>: the pages."""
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
OUT = os.environ.get("W1446_OUT")
TMP = tempfile.mkdtemp(prefix="w1446_")
os.makedirs(os.path.join(TMP, "dth"))
os.environ.update(HOME_FRAME=os.path.abspath(sys.argv[3]), CONSOLE_ATT_DIR=TMP, S1321_OFF=os.path.join(TMP, "no1321"), LAB_HOME=TMP, LAB_DB=os.path.join(TMP, "lab.db"), LAB_DTH_DB=os.path.join(TMP, "dth", "lab.db"),
                  LAB_KEYS=os.path.join(TMP, "none"), FIN_DB=os.path.join(TMP, "finance.db"), LAB_MASTERS_SRC=KDIR + "/made/masters_sources.json", LAB_PUSH_STUB=os.path.join(TMP, "p.jsonl"),
                  LAB_BEAT=os.path.join(TMP, "beat.json"), LAB_STAFF_FRESH="0", LAB_CRIT_EVERY="0")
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
app = Flask("w1446")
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
PAGES = ("changes", "check", "prices", "slips", "dth", "dth?old=ipd", "discharge", "corrections", "dth/patient?ipd=6001&fy=" + fy(iso(9)), "changes?d=" + iso(1), "check?d=" + iso(1))
BEFORE = [get("bhawna", p)[0] for p in PAGES]
ONBEF = do("bhawna", a="still_in", key="6001|" + fy(iso(9)))[0]
WHO["user"] = "manoj"
cl.post("/finance/lab/b/api", json={"a": "on"})
home = lambda: json.loads(raw("bhawna", "/finance/lab/b/api/home")[1])     # noqa: E731
ans = lambda k, key, fl: (lambda r: r[0] if r else None)(q("SELECT value, who, via, status FROM lab_answer WHERE kind=? AND key=? AND field=? ORDER BY id DESC LIMIT 1", k, key, fl))      # noqa: E731


def w1():
    a = [get("bhawna", p)[0] for p in PAGES]; o = [get("manoj", p)[0] for p in PAGES]
    st = [get(u, p)[0] for u in ("ranjit", "shivani", "") for p in PAGES + ("discharge.xlsx",)]
    sv = [do(u, a="still_in", key="6001|" + fy(iso(9)))[0] for u in ("ranjit", "shivani", "")]
    return BEFORE == [302] * len(PAGES) and ONBEF == 403 and a == o == [200] * len(PAGES) and set(st) == {403} and sv == [403] * 3 and not ans("adm", "6001|" + fy(iso(9)), "still_in"), (BEFORE, ONBEF, a, o, st, sv)


safe("W1", w1)


def h1():
    s, h = raw("bhawna", "/finance/mine")
    links = [x in h for x in ('href="/finance/lab/b/changes"', 'href="/finance/lab/b/prices"', 'href="/finance/lab/b/dth"')]
    return s == 200 and all(links) and 'href="/finance/lab/rates"' not in h, (s, links)


safe("H1", h1)


def e1():
    bad = [(p, re.findall(r".{12}[\u0900-\u097F]+.{8}", text(get("bhawna", p)[1]))[:2]) for p in PAGES if re.search(r"[\u0900-\u097F]", text(get("bhawna", p)[1]))]
    h = get("bhawna", "check")[1] + get("bhawna", "changes")[1]
    return not bad and "<script>alert" not in h and not re.search(r"\bsheet", text(h)), bad


safe("E1", e1)


def c1():
    h = get("bhawna", "changes")[1]; t = text(h); n = home()["changes"]
    g = t.split("Other changes", 1)[0]
    return (n == 2 and "Changes 2" in t and "Look at these · 2" in t and "Dinesh Yadav" in g and "Amount cut" in g and "₹1,400 → ₹1,000" in g and "after the report was printed" in g and "Staff (shared login) · 3:02 pm today" in g and
            "Anita Rawat" in g and "Receipt cancelled" in g and g.count("Check this") == 3 and "log altered · 1" in g), (n, g[:1200])


safe("C1", c1)


def c2():
    t = text(get("bhawna", "changes")[1]).split("Other changes", 1)[1]
    return t.startswith(" today · 2") and "Bill changed: Uric acid added · Bill ₹200 → ₹300" in t and "Rakesh Verma" in t and "Bill changed, the same tests and amount" in t and "Sunita Devi" in t and "Uric acid added" in t and "Dinesh" not in t.split("Day check")[0].split("Discounts")[0], t[:700]


safe("C2", c2)


def c3():
    WHO["user"] = "bhawna"
    m = lambda k, v, u="bhawna": (WHO.update(user=u), cl.post("/finance/lab/api/activity_mark", json={"k": k, "v": v}).status_code)[1]      # noqa: E731
    a = m(K["br"], "check"); t = text(get("bhawna", "changes")[1]); n1 = home()["changes"]
    b = m(K["br"], "ok"); c = m(K["rc"], "ok"); t2 = text(get("bhawna", "changes")[1]); n2 = home()["changes"]
    y = text(get("bhawna", "changes?d=" + iso(1))[1])
    return (a == b == c == 200 and n1 == 1 and "Being checked · 1" in t and "Being checked since" in t and "OK now" in t and "Look at these · 1" in t and n2 == 0 and "Being checked" not in t2 and "Nothing new to look at" in t2 and
            m(K["m"], "ok", "ranjit") == 403 and "To look at that day · 1" in y and "Anita Rawat" in y and "Check this" not in y), (a, b, c, n1, n2, t[:400], t2[:200], y[:400])


safe("C3", c3)


def k1():
    t = text(get("bhawna", "check")[1]); y = text(get("bhawna", "check?d=" + iso(1))[1])
    return ("Reception entered 4, Labmate has 4" in t and "1 entry matches" in t and "2 differences for the lab to correct in Labmate" in t and "Sunita Devi" not in t and "Typed straight into Labmate 1" in t and "not in Labmate yet 1" in t and
            "Lab No. missing in the series: 4" in t and "Not part of this check: 1 sugar test of the camps" in t and "Look at these · 1" in t and "Reception entered 0" in y and "Typed straight" in y), (t[:1200], y[:300])


safe("K1", k1)


def r1():
    n = lambda: (q("SELECT COUNT(*) FROM lab_event")[0][0], q("SELECT COUNT(*) FROM lab_match")[0][0], q("SELECT COUNT(*) FROM lab_answer")[0][0], q("SELECT COUNT(*) FROM lab_alert")[0][0])       # noqa: E731
    a = n(); [get("bhawna", p) for p in PAGES]; [get("bhawna", "check?d=" + iso(k)) for k in range(1, 6)]
    return n() == a, (a, n())


safe("R1", r1)


def data():
    h = get("bhawna", "prices")[1]
    return json.loads(re.search(r"\nvar PD=(\{.*?\});\n", h, re.S).group(1)), h


def p1():
    d, h = data(); T = dict((t["n"], t) for t in d["tests"]); P = dict((p["n"], p) for p in d["packs"])
    u = T["Serum uric acid"]; inn = [d["packs"][i]["n"] for i in u["in"]]
    return (u["r"] == 200 and u["c"] and u["at"] == "Our lab" and u["s"].startswith("Plain vial") and {"A 1", "VDP"} <= set(inn) and P["Screen 4"]["r"] == 2950 and P["Screen 4"]["mrp"] > 8000) and (
        P["Screen 4"]["k"] == 68 and T["A/G ratio"]["c"] is None and T["A/G ratio"]["r"] is None and T["KFT for walk-ins"]["r"] == 1750 and sum("follic" in (t["n"] + t["w"]).lower() for t in d["tests"]) == 1 and
        not any("ULTRA" in t["n"].upper() for t in d["tests"]) and T["ANTI DS DNA OLD"]["u"] == 1 and T["ANTI DS DNA OLD"]["o"] == 1 and T["ANTI DS DNA OLD"]["c"] is None and T["FSH"]["u"] == 0 and T["FSH"]["r"] == 500 and T["FSH"]["c"] and not re.search(r"cost|profit", json.dumps(d), re.I) and len(d["packs"]) == 53), (u, inn, P["Screen 4"], T.get("FSH"), len(d["packs"]))


safe("P1", p1)


def p2():
    d, _h = data(); T = dict((t["n"], t) for t in d["tests"]); P = dict((p["n"], p) for p in d["packs"])
    ok = dict(a="book", items=[P["Screen 1"]["c"], T["Serum uric acid"]["c"], P["RAM"]["c"]], dp=10, da=0, slot="date", date=iso(-2), name="Om", mob="", amt=1450 + 200 + 1300 - 150)
    n0 = q("SELECT COUNT(*) FROM sqlite_master WHERE name='lab_booking'")[0][0]
    bad = [do(**dict(ok, items=[])), do(**dict(ok, slot="x")), do(**dict(ok, name="")), do(**dict(ok, date=iso(3))), do(**dict(ok, date="")), do(**dict(ok, mob="12345")), do(**dict(ok, slot="home", addr="")), do(**dict(ok, amt=5)),
           do(**dict(ok, items=["G99S99T99"]))]
    none = not n0 or q("SELECT COUNT(*) FROM lab_booking")[0][0] == 0
    none = none and (not q("SELECT 1 FROM sqlite_master WHERE name='lab_booking'") or q("SELECT COUNT(*) FROM lab_booking")[0][0] == 0)
    r = do(**ok); row = q("SELECT amount, discount, who, day, state, id FROM lab_booking")
    t = text(get("bhawna", "prices")[1]); WHO["user"] = "shivani"; rc = text(cl.get("/finance/lab/r").get_data(as_text=True))
    x = do(a="unbook", id=row[0][5]); y = do(a="unbook", id=row[0][5])
    rate = [i for i, b in enumerate(bad) if "rate has changed" in b[1]["error"]]
    return (rate == [7, 8] and all(b[0] == 400 and re.match(r"[A-Z]", b[1]["error"]) and not re.search(r"[\u0900-\u097F]", b[1]["error"]) for b in bad) and none and r[0] == 200 and row[0][:5] == (2800, 150, "bhawna", iso(-2), "open") and "Booked · 1" in t and
            "₹2,800" in t and "₹2,800" in rc and x[0] == 200 and y[0] == 400 and q("SELECT state, done_by FROM lab_booking") == [("cancelled", "bhawna")]), (bad, none, r, row, x, y)


safe("P2", p2)


def p3():
    t = text(get("bhawna", "slips")[1]); z = text(get("bhawna", "slips?q=8201")[1]); n = text(get("bhawna", "slips?q=8204")[1])
    a = do(a="slip_cancel", slip="8204"); t2 = text(get("bhawna", "slips?q=8204")[1]); b = [do(a="book_add", first="123"), do(a="book_add", first="6601"), do(a="slip_cancel", slip="abc")]; c = do(a="book_add", first="8300"); d = do(a="book_add", first="8300")
    return ("Lab counter 8200 to 8299" in t and "Dr Renuka" in t and "At reception:" in z and "In Labmate:" in z and "In no entry" in n and "It was cancelled" in n and a[0] == 200 and "Cancelled on" in t2 and all(x[0] == 400 for x in b) and
            c[0] == 200 and "Dr Renuka, 8300 to 8399" in c[1]["said"] and d[0] == 400), (t[:300], z[:300], n[:200], a, t2[:200], b, c, d)


safe("P3", p3)


def d1():
    t = text(get("bhawna", "dth")[1]); o = home()["dth"]; n = o["fill"] + o["discharge"]
    WHO["user"] = "ranjit"; s = text(cl.get("/finance/lab/subah").get_data(as_text=True)); st = int(re.search(r"(\d+) पेंडिंग", s).group(1))
    return (n == st and "To complete %d " % n in t and "%d to complete" % n in t and "UHID or admission date missing · 3" in t and "IPD number missing · 2" in t and "DTH receipt number missing · 2" in t and "Discharged or not? · 2" in t and
            "Is the hospital’s register the same? · 1" in t and "Is the company right? · 2" in t and "A patient of the same name is admitted: IPD 6002" in t and "Open since this morning" in t and "Open for 4 days" in t and
            "UHID and admission date not entered" in t), (n, st, o, t[:1600])


safe("D1", d1)


def d2():
    k1_, k3 = "6001|" + fy(iso(9)), "6002|" + fy(iso(2)); n0 = q("SELECT COUNT(*) FROM lab_answer")[0][0]
    bad = [do(a="receipt", key=B["norc"], v="x"), do(a="receipt", key="labpc|none", v="5"), do(a="uhid", key=k1_, uhid="", doa=iso(9)), do(a="uhid", key=k1_, uhid="U1", doa=iso(-1)), do(a="uhid", key="999|2026-27", uhid="U1", doa=iso(1)),
           do(a="still_in", key="999|2026-27"), do(a="register", key="99", v="haan"), do(a="register", key="1", v="x"), do(a="company", key=B["co"], v="x"), do(a="nothing")]
    kept = q("SELECT COUNT(*) FROM lab_answer")[0][0] == n0
    g = [do(a="receipt", key=B["norc"], v="0155"), do(a="ipd", key=B["noipd"], v="6002"), do(a="uhid", key=k1_, uhid="UH-77", doa=iso(9)), do(a="still_in", key="6003|" + fy(iso(10))), do(a="register", key="1", v="haan"),
         do(a="company", key=B["co"], v="ayushman"), do(a="company", key=B["co2"], v="tpa")]
    got = [ans("bill", B["norc"], "receipt"), ans("bill", B["noipd"], "ipd"), ans("adm", k1_, "uhid"), ans("adm", k1_, "doa"), ans("adm", "6003|" + fy(iso(10)), "still_in"), ans("register", "1", "same"), ans("company", B["co"], "class"),
           ans("company", B["co"], "set"), ans("company", B["co2"], "class"), ans("company", B["co2"], "set")]
    t = text(get("bhawna", "dth")[1])
    return (all(x[0] == 400 for x in bad) and kept and all(x[0] == 200 for x in g) and got[0] == ("155", "bhawna", "desk", None) and got[1][0] == "6002" and got[2][0] == "UH-77" and got[3][0] == iso(9) and got[4][0] == iso(-7) and got[5][0] == "haan" and
            got[6][0] == "ayushman" and got[6][3] == "changed" and got[7][0] == "ayushman" and got[8][3] == "open" and got[9] is None and "8 done today" not in t and "7 done today" in t and "Jagdish" not in t and "Tara Chand" in t and
            "Discharged or not? · 1" in t and k3), ([x[0] for x in bad], kept, g, got, t[:700])


safe("D2", d2)


def d3():
    y = fy(iso(9)); n0 = q("SELECT COUNT(*) FROM lab_discharge")[0][0]
    p = text(get("bhawna", "dth/patient?ipd=6001&fy=" + y)[1])
    bad = [do(a="discharge", ipd="6001", fy=y, dod=iso(-1)), do(a="discharge", ipd="6001", fy=y, dod=iso(15)), do(a="discharge", ipd="999", fy=y, dod=iso(0)), do(a="discharge", ipd="6001", fy=y, dod="x")]
    kept = q("SELECT COUNT(*) FROM lab_discharge")[0][0] == n0
    r = do(a="discharge", ipd="6001", fy=y, dod=iso(0)); again = do(a="discharge", ipd="6001", fy=y, dod=iso(0)); h = text(get("bhawna", "dth/patient?ipd=6001&fy=" + y)[1])
    row = q("SELECT stamp_no, total, who, uhid FROM lab_discharge"); did = q("SELECT id FROM lab_discharge")[0][0]
    c = sqlite3.connect(os.environ["LAB_DB"]); c.execute("UPDATE lab_discharge SET at=?", (iso(2) + " 10:00:00",)); c.commit(); c.close()
    old = do(a="undo_discharge", id=did); nobtn = "Marked by mistake" not in text(get("bhawna", "dth/patient?ipd=6001&fy=" + y)[1]); own = do("manoj", a="undo_discharge", id=did); r2 = do(a="discharge", ipd="6001", fy=y, dod=iso(0)); n2 = q("SELECT MAX(stamp_no) FROM lab_discharge")[0][0]
    return ("Kusum" in p and "₹2,400" in p and "Creatinine" in p and "Mark as discharged" in p and all(x[0] == 400 for x in bad) and kept and r[0] == 200 and again[0] == 400 and row == [(1, 2400.0, "bhawna", "UH-77")] and "Write this number on the discharge slip" in h and
            "Marked by mistake" in h and old[0] == 400 and "Dr Manoj" in old[1]["error"] and nobtn and own[0] == 200 and r2[0] == 200 and n2 == 2), (p[:300], bad, kept, r, again, row, h[:200], old, nobtn, own, r2, n2)


safe("D3", d3)


def d4():
    t = text(get("bhawna", "discharge")[1]); m = MP.isoformat()[:7]; p = text(get("bhawna", "discharge?m=" + m)[1])
    WHO["user"] = "bhawna"; r = cl.get("/finance/lab/b/discharge.xlsx?m=" + m); z = zipfile.ZipFile(io.BytesIO(r.get_data())); x = z.read("xl/worksheets/sheet1.xml").decode()
    return ("1 discharged" in t and "₹2,400 lab bills" in t and "Kusum" in t and "No. 2" in t and "2 discharged" in p and "₹7,150 lab bills" in p and "Munni Devi" in p and "In register" in p and "to mark" not in p and r.status_code == 200 and
            "Munni Devi" in x and "7150" in x and "Iqbal" in x), (t[:600], p[:500], r.status_code, x[:200])


safe("D4", d4)


def d5():
    c = sqlite3.connect(os.environ["LAB_DB"]); c.execute("INSERT INTO lab_answer (kind,key,field,value,who,at,via,status) VALUES ('company',?,'class','tpa','ranjit',?,'staff','open')", (B["ok"], iso(0) + " 10:00:00"))
    c.execute("UPDATE bills SET receipt=0 WHERE refno=?", (B["ok"].split("|")[1],)); c.execute("INSERT INTO lab_answer (kind,key,field,value,who,at,via) VALUES ('bill',?,'ipd','9999','ranjit',?,'staff')", (B["a2"], iso(0) + " 10:00:00")); c.commit(); c.close()
    t = text(get("bhawna", "corrections")[1]); ids = dict((k, i) for i, k in q("SELECT id, key FROM lab_answer WHERE kind='company' AND status='open'"))
    a = do(a="fix", v="change", id=ids[B["co2"]]); b = do(a="fix", v="seen", id=ids[B["co2"]]); d = do(a="fix", v="change", id=ids[B["ok"]]); e = do(a="fix", v="change", id=ids[B["ok"]]); k = do(a="take", key=B["a2"], f="ipd"); t2 = text(get("bhawna", "corrections")[1])
    return ("Company written wrongly · 2" in t and "it is to be corrected in Labmate" in t and "Correct our record" in t and "IPD 9999 was entered by Ranjit, Labmate says 6002" in t and "Corrections 3" in t and a[0] == 400 and b[0] == 200 and d[0] == 200 and
            e[0] == 400 and ans("company", B["ok"], "set")[0] == "tpa" and k[0] == 200 and ans("bill", B["a2"], "ipd")[3] == "labmate" and "Company written wrongly · 0" in t2 and "another number" not in t2), (t[:900], a, b, d, e, k, t2[:300])


safe("D5", d5)


def l1():
    c = sqlite3.connect(os.environ["LAB_DB"]); c.execute("UPDATE bills SET receipt=400 WHERE refno=?", (B["ok"].split("|")[1],)); c.commit(); c.close()
    s, h = raw("bhawna", "/finance/lab/tests?t=uric%20acid"); s2, _h = raw("bhawna", "/finance/lab/packages?p=Screen%202")
    return s == s2 == 200 and "qs.get('t')" in h and "lab_bhawna_more" in [m[1] for m in lab_door.MOUNTS] and not [x for x in vars(lab_door) if x.endswith("_FAILED") and vars(lab_door)[x]], (s, s2, [x for x in vars(lab_door) if x.endswith("_FAILED") and vars(lab_door)[x]])


safe("L1", l1)
safe("N1", lambda: (lm_md5() == MD0, "a Labmate table was written"))
print("WALK %d/%d" % (sum(RES), len(RES)))
