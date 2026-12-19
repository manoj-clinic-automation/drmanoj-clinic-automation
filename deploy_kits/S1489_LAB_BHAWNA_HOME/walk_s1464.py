#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1464.py -- S1464_LAB_FIND_ANYTHING (NK Pathology, session 734, 18-Dec-2026): every test found by every name, the Estimate's search first, one locality many spellings, through
the real Flask mounts (lab_door, bhawna_home) on MADE-UP databases.
  python3 -B walk_s1464.py <to/ folder> <the other live lab files, the homes too> <home_frame.py> [<portal.py>]  -> 'WALK n/m' last."""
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
TMP = tempfile.mkdtemp(prefix="w1464_")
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


# the walk's own part: after base (walk_s1452's head)
import lab_home_rule as HR                                                # noqa: E402
import lab_finder as FI                                                   # noqa: E402
FT = "/finance/lab/test"
EQ = "/finance/lab/tools/enquiry"
nz = lambda s: " %s " % re.sub(r"[^a-z0-9+\u0900-\u097f]+", " ", s.lower().replace(".", "")).strip()      # noqa: E731


def lst(u, p=FT + "?b=r"):
    h = raw(u, p)[1]
    return json.loads(re.search(r"var IT=(\[.*?\]),EST=", h, re.S).group(1)), h


def hits(I, t, k=None):
    return [x for x in I if (k is None or x["k"] == k) and all(" " + w in nz(x["n"] + " " + (x.get("w") or "")) for w in nz(t).split())]


def est():
    h = raw("shivani", "/finance/lab/r/estimate")[1]
    return json.loads(re.search(r"var IT=(\[.*?\]);", h, re.S).group(1)), h


def f1():
    I, h = lst("shivani"); want = {"cbc": "CBC (complete haemogram)", "vitamin": "Vitamin D", "vit d": "Vitamin D", "b12": "Vitamin B12", "hemogram": "CBC (complete haemogram)", "platelet": "Platelet count", "mcv": "CBC (complete haemogram)", "crp": "CRP (quantitative)", "ra factor": "RA factor (quantitative)", "hbsag": "Australia antigen (HBsAg)",
                                   "typhoid": "Widal test", "kidney": "Serum creatinine", "3 months": "HbA1c", "hcv": "Anti HCV", "inr": "Prothrombin time (PT, INR)"}
    miss = [k for k, n in want.items() if n not in [x["n"] for x in hits(I, k, "t")]]; left = []
    for r in FI.ROWS:
        ws = [w for w in nz(re.split(r"[(,]", r["n"])[0]).split() if len(w) > 1]
        if not [x for x in I if all(" " + w in nz(x["n"] + " " + x["w"]) for w in ws)]:
            left.append(r["n"])
    return not miss and not [x for x in left if next(r for r in FI.ROWS if r["n"] == x)["w"] != "NK"] and len(left) <= 3 and len(I) > 150 and hits(I, "screen 2", "p"), (miss, left, len(I))


safe("F1", f1)


def f2():
    P = [raw(u, FT + "?b=" + b)[1] for u, b in (("shivani", "r"), ("shavez", "e"), ("vikky", "c"), ("manoj", "e"), ("bhawna", "r"))] + [raw("manoj", EQ)[1]]; lab = raw("ranjit", FT + "?b=l")[1]
    I = lst("shivani")[0]; ana = next(x for x in I if x["n"].startswith("ANA")); t = [next(x for x in I if x["n"].upper().startswith(n)) for n in ("TORCH", "AMH")]
    return not [1 for h in P if re.search(r"Agilus|MDC|Charak", h)] and "Agilus" in lab and "MDC" in lab and (ana["at"], ana["no"]) == (1, "1100") and "lab" not in ana and ana["s"] and [x["r"] for x in t] == ["₹3,000", "₹2,300"] and [x["e"] for x in t] == [0, 0] and t[0]["no"] == "9901M", (ana, t)


safe("F2", f2)


def f3():
    s = [raw(u, FT + "?b=r")[0] for u in ("shivani", "ranjit", "vikky", "bhawna", "parvesh", "")]; h = raw("shivani", FT + "?b=r")[1]; o = raw("shivani", FT + "?old=1")[1]; v = raw("vikky", FT + "?b=c&as=vikky")[1]; e = raw("manoj", EQ)[1]
    return s == [200, 200, 200, 200, 403, 403] and "PAT=false" in h and "मरीज़ का नाम" not in h and "PAT=true" in e and "class='fr'" in o and "Agilus form" in o and "/finance/lab/c?as=vikky" in v and "Estimate बनाएँ" in h and 'EST=""' in v and 'SND=""' in v and "href='/finance/lab/r'" in h, (s, h[:300])


safe("F3", f3)


def f4():
    r = HR.rule(); all_ = r["inside"] + r["ask"]; keys = {}
    for n in all_:
        keys.setdefault(HR.place_key(n), []).append(n)
    W = {"Shahamatganj": ("Shyamganj", "shamganj", "Shamadganj", "Shahamadganj", "SHAHMATGANJ", "शाहमतगंज", "श्यामगंज"), "Qutubkhana": ("kutub khana", "Kutubkhana"), "Qila": ("Kila", "किला"), "Chaupla": ("Chopla",), "DD Puram": ("Deen Dayal Puram", "D.D. Puram"), "Madhinath": ("Madinath",), "Koharapeer": ("Kohrapir", "Kohadapeer")}
    bad = [(k, x, HR.place_of(r, x)) for k, xs in W.items() for x in xs if HR.place_of(r, x) != (k, True)]; ask = [HR.place_of(r, x) for x in ("Izatnagar", "green park", "Faridpur", "Ga", "")]
    return not bad and not [v for v in keys.values() if len(v) > 1] and len(HR.spellings(r)) >= len(all_) and ask == [("Izzatnagar", False), ("Green Park", False), ("Faridpur", False), ("Ga", False), ("", False)], (bad, [v for v in keys.values() if len(v) > 1], ask)


safe("F4", f4)


def f5():
    a = book(items=[CR], amt=200, place="Shyamganj", **dict(home, mob="98765" + "00071")); b = book(items=[CR], amt=200, place="Shamadganj", **dict(home, mob="98765" + "00072")); c = book(items=[CR], amt=200, place="Izatnagar", **dict(home, mob="98765" + "00073"))
    v = q("SELECT place, visit, state FROM lab_home_visit ORDER BY booking_id DESC LIMIT 3")[::-1]
    return [x[0] for x in (a, b, c)] == [200] * 3 and v == [("Shahamatganj", 100, "ok"), ("Shahamatganj", 100, "ok"), ("Izzatnagar", 100, "ask")], (a, b, c, v)


safe("F5", f5)


def e1():
    I, h = est(); vis = [x for x in I if not x.get("h2")]; S_ = lambda t: [x.get("d") or x["n"] for x in vis if all(" " + w in nz((x.get("d") or "") + " " + x["n"] + " " + (x.get("w") or "") + " " + x["c"]) for w in nz(t).split())]      # noqa: E731
    bad = [t for t, n in (("cbc", "CBC (complete haemogram)"), ("vit d", "Vitamin D"), ("crp", "CRP (quantitative)"), ("ra factor", "RA factor (quantitative)"), ("hemogram", "CBC (complete haemogram)")) if n not in S_(t)]
    k = [(nz(x.get("d") or x["n"]), x["r"]) for x in vis if x["k"] in ("test", "profile")]; i = [h.index(x) for x in ("id='q'", "id='cart'", "id='mka'", "<b>पैकेज ▾</b>", "class='fgo'")]
    return not bad and len(k) == len(set(k)) and i == sorted(i) and h.count("class='fgo'") == 1 and "<details class='cd' id='mka'>" in h and h.index("id='q'") < h.index("/finance/lab/tools/rates") and "<option value='Shahamatganj'>Shahamatganj (Shyamganj)</option>" in h and "function putin(" in h and h.count("function pick(") == 1, (bad, i, len(k) - len(set(k)))


safe("E1", e1)


def e3():
    import lab_tools as LT
    L_ = [{"n": "WIDAL TEST", "d": "Widal test", "r": 200, "k": "test"}, {"n": "Widal Test", "d": "Widal test", "r": 200, "k": "test"}, {"n": "Widal slide", "d": "Widal test", "r": 250, "k": "test"}, {"n": "A 1", "r": 1600, "k": "mka"}, {"n": "A 1", "r": 1700, "k": "profile"}, {"n": "LIPID", "r": 1, "k": "package"}]
    LT.one_each(L_)
    return [x.get("h2") for x in L_] == [None, 1, None, None, 1, None], L_


safe("E3", e3)


def e2():
    c = J.con(); a, b = W.est_model(c)[0], None
    import lab_tools as LT
    b = LT._est_model(c)[0]; c.close()
    import lab_send as SN
    x = next(x for x in a if x.get("d") == "CBC (complete haemogram)"); p = next(x for x in a if x["c"] == "PKG:Fever Panel 1"); d = [y for y in a if "for DTH" in (y.get("d") or "")]
    return [(x["c"], x["r"], x["n"], x["i"]) for x in a] == [(x["c"], x["r"], x["n"], x["i"]) for x in b] and SN.nice(x) == "CBC (complete haemogram)" and p["d"] == "Fever Panel 1" and d and not [y for y in d if "DTH" in SN.nice(y)], (x, p, d[:1])


safe("E2", e2)


def n1():
    n = COUNTS()
    for u, p in (("shivani", FT + "?b=e"), ("vikky", FT + "?b=c"), ("ranjit", FT + "?b=l"), ("shivani", "/finance/lab/r/estimate"), ("manoj", EQ)):
        raw(u, p)
    return COUNTS() == n and lm_md5() == MD0, n


safe("N1", n1)
print("WALK %d/%d" % (sum(RES), len(RES)))
