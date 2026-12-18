#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1458.py -- S1458_LAB_OWNER_AND_ENQUIRY (NK Pathology, session 734, 18-Dec-2026): his own page of five modules, reception's enquiry, through
the real Flask mounts (lab_door, bhawna_home) on MADE-UP databases.
  python3 -B walk_s1458.py <to/ folder> <the other live lab files, the homes too> <home_frame.py> [<portal.py>]  -> 'WALK n/m' last."""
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
TMP = tempfile.mkdtemp(prefix="w1458_")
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
ME, EQ, SD = "/finance/lab/me", "/finance/lab/tools/enquiry", "/finance/lab/tools/send"
try:
    import lab_enquiry as EN                                              # noqa: E402
    import lab_bhawna_pages as BP                                         # noqa: E402
except ImportError:                                                        # the old files: every check is red
    EN = BP = None
import lab_master as LM2                                                  # noqa: E402
f.execute("INSERT INTO setting VALUES ('lab.phone.shown',?,NULL) ON CONFLICT(key) DO UPDATE SET value=excluded.value", ("98765" + "99999",)); f.commit()


def fnd(u, t):
    WHO["user"] = u
    r = cl.post(EQ + "/find", json={"q": t})
    return r.status_code, (r.get_json(silent=True) or {})


def its():
    return json.loads(re.search(r"var IT=(\[.*?\]),EST=", raw("manoj", EQ)[1], re.S).group(1))


def a1():
    s, h = raw("manoj", ME); t = text(h); no = [raw(u, ME)[0] for u in ("bhawna", "shivani", "shavez", "ranjit", "vikky", "")]
    ls = sorted(set(re.findall(r'href="(/finance/[^"]+)"', h))); st = dict((u, raw("manoj", u)[0]) for u in ls); want = ["/finance/lab/" + x for x in ("b", "b/money", "b/changes", "b/prices", "b/dth", "statement", "b/balances", "b/check", "activity", "tests", "tests/costs", "tests/expenses", "tools", "tools/ask", "tools/sent", "tools/enquiry", "tools/send", "r", "pending", "subah", "c", "dth", "b/discharge", "b/saran")]
    return s == 200 and no == [403] * 6 and not re.search(r"[\u0900-\u097F]", t) and all(x in ls for x in want) and not [u for u, c_ in st.items() if c_ != 200] and all(x in t for x in ("Samples and reports", "Cash, UPI and balances", "Bill changes in Labmate", "Prices and booking", "DTH entries and discharge")) and "/finance/lab/b/api/home" in h, (no, [x for x in want if x not in ls], st)


safe("A1", a1)


def a2():
    WHO["user"] = "manoj"; cl.post("/finance/lab/b/api", json={"a": "on"}); o, b = {}, {}
    for p in ("b", "b/money", "b/balances", "b/changes", "b/check", "b/prices", "b/dth", "b/discharge", "b/pending", "b/ps"):
        o[p], b[p] = raw("manoj", "/finance/lab/" + p)[1], raw("bhawna", "/finance/lab/" + p)[1]
    bk_ = lambda h: re.search(r"class='bh'><a class='ic' href='([^']+)'", h)                                    # noqa: E731
    X = [p for p in o if bk_(o[p]) and (bk_(b[p]).group(1) == "/finance/mine") != (bk_(o[p]).group(1) == ME)]; hm = raw("manoj", "/finance/mine")[1]
    return not X and bk_(o["b"]).group(1) == ME and bk_(b["b"]).group(1) == "/finance/mine" and not [p for p in o if "Dr Bhawna uses these pages" in o[p]] and "Dr Bhawna uses these pages" in hm and ME not in "".join(b.values()), (X, [p for p in o if "Dr Bhawna uses" in o[p]])


safe("A2", a2)


def a3():
    s = open(PORTAL, encoding="utf-8").read(); i = s.index("# S1458_LAB_OWNER"); k = s.index("# S1452_LAB_STAFF_TOOLS", i); run = lambda e: (exec(compile(s[i:k], "portal", "exec"), e), e)[1]                                    # noqa: E731
    mk = lambda: {"TILES": [{"name": "X"}, {"name": "Labmate activity"}, {"name": "Lab rates"}], "GROUP_ORDER": ["A", "NK Pathology"], "GROUP_META": {}, "_TILE_GROUP": {}, "S1397_GROUP": "NK Pathology"}      # noqa: E731
    e = run(mk()); run(e); n = [t["name"] for t in e["TILES"]]; b_ = mk(); b_["GROUP_ORDER"] = ["A"]; run(b_); t = e["TILES"][1]
    return n == ["X", "NK Pathology", "Labmate activity", "Lab rates"] and (t["url"], t["roles"], t["group"], t["live"]) == (ME, ["doctor"], "NK Pathology", True) and e["_TILE_GROUP"]["NK Pathology"] == "NK Pathology" and len(b_["TILES"]) == 3, (n, t)


safe("A3", a3)


def e1():
    no = [raw(u, EQ)[0] for u in ("shivani", "alisha", "shavez", "ranjit", "vikky", "")] + [fnd(u, "RAKESH")[0] for u in ("shivani", "vikky", "")]; ok = [raw(u, EQ)[0] for u in ("manoj", "bhawna")]; t0 = [t["id"] for t in json.loads(raw("shivani", "/finance/lab/api/tools")[1])["tools"]]
    own = text(raw("manoj", "/finance/lab/tools")[1]); g1_ = tdo("manoj", a="grant", tool="enquiry", login="shivani", on=1); p1 = raw("shivani", EQ)[0], fnd("shivani", "RAKESH")[0], raw("alisha", EQ)[0], [t["id"] for t in json.loads(raw("shivani", "/finance/lab/api/tools")[1])["tools"]]
    off = tdo("manoj", a="grant", tool="enquiry", login="shivani", on=0); p2 = raw("shivani", EQ)[0]; z = [raw("shivani", "/finance/lab/tools/why")[0], raw("alisha", "/finance/lab/tools/rates")[0]]
    return no == [403] * 9 and ok == [200, 200] and t0 == ["rates", "estimate", "why", "send"] and "Given to nobody until you give it" in own and g1_[0] == off[0] == 200 and p1 == (200, 200, 403, ["enquiry", "rates", "estimate", "why", "send"]) and p2 == 403 and z == [200, 200], (no, ok, t0, g1_, p1, p2, z)


safe("E1", e1)


def e2():
    c = J.con(); m = LM2.master(c); c.close(); I = its(); T_ = dict((x["id"], x) for x in I if x["k"] == "t"); P_ = dict((x["id"], x) for x in I if x["k"] == "p"); A_ = dict((x["n"], x["in"]) for x in I if x["k"] == "a")
    sh = [t for t in m["tests"] if tools_shown(t)]; cr = next(t for t in sh if t["name"] == "Serum creatinine"); out = next(t for t in sh if t["w"] != "NK"); unk = next(t for t in sh if not t["ok"] and not t["f"]); li = next(t for t in sh if t["name"] == "Lipid profile"); s2_ = P_["Screen 2"]
    h = raw("manoj", EQ)[1]
    return (len(T_) == len(sh) and all(T_[t["id"]]["r"] == J.inr(t["rate"]) for t in sh) and T_[cr["id"]]["f"] == "ज़रूरी नहीं" and T_[cr["id"]]["at"] == "" and T_[out["id"]]["at"] == out["w"] and T_[unk["id"]]["f"] == T_[unk["id"]]["h"] == "लैब से पूछें" and all(T_[t["id"]]["s"] == "" for t in sh if not t["ok"]) and
            "10 से 12 घंटे" in T_[li["id"]]["f"] and (s2_["r"], s2_["c"]) == ("₹1,950", 66) and "फ़्री" in s2_["home"] and "₹100" in P_["Essential 1"]["home"] and "RAM" not in P_ and A_["Qila"] == 1 and A_["Green Park"] == 0 and "cost" not in text(h).lower() and '"cost"' not in h), (s2_, T_[unk["id"]])


def tools_shown(t):
    import lab_tools as LT
    return LT.shown(t)


safe("E2", e2)


def e3():
    a = fnd("manoj", "RAKESH")[1]; b = fnd("manoj", "2")[1]; e = fnd("manoj", "%s 3" % J.dm(iso(1)))[1]; z = [fnd("manoj", x)[1] for x in ("RA", "77", "ZZZZ", "45 Dec 3", "", "%%%", "8001")]
    r = a["rows"][0]; due = e["rows"][0]
    return (r["n"] == "Rakesh Verma" and r["no"].startswith("Lab No. 1, ") and r["st"] == "रिपोर्ट तैयार है" and "लैब से मँगा लें" in r["ln"] and b["rows"][0]["st"] == "अभी तैयार नहीं" and due["n"] == "Anita Rawat" and due["m"] == "₹500 बाकी" and due["due"] == 1 and
            all(not x["rows"] and x["no"] and not re.search(r"[A-Za-z]{4,}", x["no"].replace("Labmate", "")) for x in z)), (a, b, e, z)


safe("E3", e3)


def e4():
    c = sqlite3.connect(os.environ["LAB_DB"]); ref = B["ok"].split("|")[1]
    c.execute("INSERT INTO lm_results (source, refno, code, name, value, unit) VALUES ('labpc',?,'G02S01T10','CREATININE','9.97','mg')" if "name" in [x[1] for x in c.execute("PRAGMA table_info(lm_results)")] else "INSERT INTO lm_results (source, refno, code, value, unit) VALUES ('labpc',?,'G02S01T10','9.97','mg')", (ref,)); c.commit(); c.close()
    s = json.dumps([fnd("manoj", x)[1] for x in ("RAKESH", "SUNITA", "DINESH", "KUSUM")], ensure_ascii=False)
    X = fnd("manoj", "PHOOL")[1]["rows"][0]
    return "9.97" not in s and "PS" not in s and "critical" not in s.lower() and X["m"] == "DTH" and not X["due"], s[:600]


safe("E4", e4)


def e5():
    c = J.con(); m = LM2.master(c); c.close(); i = next(t["id"] for t in m["tests"] if t["name"] == "Serum creatinine"); import urllib.parse as U
    a = raw("shivani", "/finance/lab/r/estimate?add=" + U.quote(i))[1]; p = raw("shivani", "/finance/lab/r/estimate?add=PKG:Screen%202")[1]; n = raw("shivani", "/finance/lab/r/estimate")[1]; x = raw("shivani", "/finance/lab/r/estimate?add=</script><b>")[1]
    cs = lambda h: json.loads(re.search(r"\(function\(\)\{var w=(\[.*?\]),i=-1", h).group(1))                 # noqa: E731
    it = json.loads(re.search(r"var IT=(\[.*?\]);", n, re.S).group(1)); hit = [y["n"] for y in it if y["c"] in cs(a)]; s = raw("shivani", SD + "?pkg=Screen%202")[1]
    return hit and all("CREATININE" in y.upper() for y in hit) and cs(p) == ["PKG:Screen 2"] and "(function(){var w=[" not in n and "(function(){var w=[" not in x and "</script><b>" not in x and "URLSearchParams" in s and "data-k='loc'" in s, (hit, cs(p))


safe("E5", e5)


def n1():
    n = COUNTS(); st = f.execute("SELECT COUNT(*) FROM setting").fetchone()[0]
    for u in ("manoj", "bhawna"):
        for p in (ME, EQ, "/finance/lab/b", "/finance/mine", "/finance/lab/tools"):
            raw(u, p)
    fnd("manoj", "RAKESH"); fnd("bhawna", "3")
    return COUNTS() == n and f.execute("SELECT COUNT(*) FROM setting").fetchone()[0] == st, (n, COUNTS())


safe("N1", n1)
print("WALK %d/%d" % (sum(RES), len(RES)))
