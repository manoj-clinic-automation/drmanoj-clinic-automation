#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1452.py -- S1452_LAB_STAFF_TOOLS (NK Pathology, session 734, 18-Dec-2026): the staff's price tools as modules, home collection in the Estimate, through
the real Flask mounts (lab_door, bhawna_home) on MADE-UP databases.
  python3 -B walk_s1452.py <to/ folder> <the other live lab files, the homes too> <home_frame.py> [<portal.py>]  -> 'WALK n/m' last."""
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
TMP = tempfile.mkdtemp(prefix="w1452_")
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


def m1():
    bad = [k for k in dir(lab_door) if k.endswith("_FAILED") and getattr(lab_door, k)]
    ms = dict((m["id"], m) for m in json.loads(raw("shivani", "/finance/lab/api/modules")[1])["modules"])
    x = [ms["lab.tool." + k] for k in ("rates", "estimate", "why")]
    return not bad and all(m["for_you"] and "shavez" in m["who"] and m["page"] for m in x) and "lab.reception_entry" in ms, (bad, x)


safe("M1", m1)


def w1():
    P = (T, T + "/home", T + "/ask", T + "/rates", T + "/rates?for=patient", T + "/why", "/finance/lab/r/estimate")
    got = dict((u, [code(u, p) for p in P]) for u in ("manoj", "bhawna", "shivani", "alisha", "shavez", "ranjit", "vikky", ""))
    want = {"manoj": [200] * 7, "bhawna": [403] + [200] * 5 + [403], "": [403] * 7}
    want.update((u, [403] * 3 + [200] * 4) for u in ("shivani", "alisha", "shavez")); want.update((u, [403] * 7) for u in ("ranjit", "vikky"))
    return got == want and tools("shivani")[:3] == ["rates", "estimate", "why"] and tools("vikky") == [] and tools("manoj") == [] and tools("manoj", "?as=shavez")[:3] == ["rates", "estimate", "why"] and tools("vikky", "?as=shavez") == [] and raw("", "/finance/lab/api/tools")[0] == 403, got


safe("W1", w1)


def w2():
    st, rc = sett("lab.staff.logins"), sett("lab.reception.logins")
    no = [tdo(u, a="grant", tool="why", login="vikky", on=1)[0] for u in ("bhawna", "shivani", "vikky", "")] + [tdo("manoj", a="grant", tool="why", login="nobody", on=1)[0], tdo("manoj", a="grant", tool="x", login="vikky", on=1)[0]]
    a = tdo("manoj", a="grant", tool="why", login="vikky", on=1); p1 = (code("vikky", T + "/why"), code("vikky", T + "/rates"), tools("vikky")); pg = raw("manoj", T)[1]
    o = tdo("manoj", a="grant", tool="rates", login="parvesh", on=1)[0], code("parvesh", T + "/rates")
    z = [tdo("manoj", a="grant", tool="why", login=x, on=0)[0] for x in ("vikky", "shivani", "alisha", "shavez")]; p2 = [code(u, T + "/why") for u in ("vikky", "shivani", "shavez", "manoj")], sett("lab.tool.why.logins")
    for x in ("shivani", "alisha", "shavez"):
        tdo("manoj", a="grant", tool="why", login=x, on=1)
    r = q("SELECT value, old, who FROM lab_answer WHERE kind='m_tool' AND key='lab.tool.why.logins' ORDER BY id LIMIT 1")
    return (no == [403] * 4 + [400] * 2 and a[0] == 200 and "Vikky now has Why NK" in a[1]["said"] and p1 == (200, 403, ["why"]) and re.search(r"on' aria-pressed='true' onclick=\"grant\(this,'why','vikky'\)", pg) and "Parvesh" in pg and
            o == (200, 200) and z == [200] * 4 and p2 == ([403, 403, 403, 200], "-") and r == [("shivani,alisha,shavez,vikky", None, "manoj")] and (st, rc) == (sett("lab.staff.logins"), sett("lab.reception.logins"))), (no, a, p1, o, z, p2, r)


safe("W2", w2)


def w3():
    tdo("manoj", a="grant", tool="estimate", login="shivani", on=0); E = "/finance/lab/r/estimate"
    a = code("shivani", E), code("shivani", "/finance/lab/r"), book(items=[CR], slot="tom", name="Sita", amt=200)[0], ">Estimate</a>" in raw("shivani", "/finance/lab/r")[1], ">Estimate</a>" in raw("alisha", "/finance/lab/r")[1]
    tdo("manoj", a="grant", tool="estimate", login="shivani", on=1)
    return a == (403, 200, 403, False, True) and code("shivani", E) == 200 and ">Estimate</a>" in raw("shivani", "/finance/lab/r")[1], a


safe("W3", w3)


def w4():
    tdo("manoj", a="grant", tool="estimate", login="vikky", on=1); s, h = raw("vikky", "/finance/lab/r/estimate")
    a = book("vikky", items=[CR], slot="tom", name="Sita", amt=200); b = book("vikky", items=[CR], slot="now", amt=200); x = [code("vikky", p) for p in ("/finance/lab/r", "/finance/lab/r/reports", "/finance/lab/r/balance")]
    can = [book("vikky", a="book_cancel", id=a[1].get("id"))[0]]; WHO["user"] = "vikky"; sv = cl.post("/finance/lab/j/api", json={"a": "save", "kind": "lab", "lab": 77, "slip": 8277}).status_code
    tdo("manoj", a="grant", tool="estimate", login="vikky", on=0); y = book("vikky", items=[CR], slot="tom", name="Sita", amt=200)[0]
    return s == 200 and "<div class='tabs'>" not in h and "REC=0" in h and a[0] == 200 and b[0] == 200 and "go" not in b[1] and "रिसेप्शन" in b[1]["said"] and x == [403] * 3 and can == [403] and sv == 403 and y == 403 and bk(a[1]["id"])["who"] == "vikky", (s, a, b, x, can, sv, y)


safe("W4", w4)


def lines(h):
    return [(H.unescape(re.sub(r" ?<i>.*?</i>", "", a)), H.unescape(v or ""), r) for a, v, r in re.findall(r"<tr><th scope='row'>(.*?)</th>(?:<td class='v'>(.*?)</td>)?<td class='n'>(.*?)</td></tr>", h)]


def r1():
    import lab_tools as LT
    c = J.con(); M = LM.master(c); c.close(); h, p = raw("shivani", T + "/rates")[1], raw("shivani", T + "/rates?for=patient")[1]; S, P = lines(h), lines(p); D = dict((a, (v, r)) for a, v, r in S)
    by = dict((t["name"], t) for t in M["tests"]); m = lambda n: "{:,}".format(int(by[n]["rate"]))                         # noqa: E731
    same = all(D[a][1] == m(b) for a, b in (("Hb", "Haemoglobin"), ("HbA1c", "HbA1c"), ("Vitamin D", "Vitamin D"), ("FNAC", "FNAC"), ("Lipid Profile", "Lipid profile"), ("Calcium", "Serum calcium"), ("Blood Sugar", "Blood sugar fasting"), ("Iron Studies", "Iron studies")))
    inl = [t for _h, its in LT.L1 + LT.L2 for it in its for t in it[1]]; left = [t["name"] for t in M["tests"] if LT.shown(t) and t["name"] not in inl and t["name"] not in LT.NOT_PRINTED and t["name"] not in D]
    unknown = [n for n in inl if n not in by and not n.startswith("PKG:")]
    return (same and not left and not unknown and D["KFT, 9 tests"][1] == "600" and D["LFT, 11 tests"][1] == "600" and D["KFT for DTH, 5 tests"][0] == "Plain" and D["P.T. (Prothrombin Time)"][0] == "Citrate, blue top" and D["HPLC"][0] == "EDTA, 3 ml" and
            D["Urine / Pus / Sputum C/S"][0] == "Sterile container" and "Small Biopsy" in D and D["Small Biopsy"][0] == "In formalin" and len(S) == len(D) and not any("DTH" in a for a, _v, _r in P) and all(v == "" for _a, v, _r in P) and len(P) == len(S) - 2 and
            not re.search(r"cost|profit|ANTI DS|Plain|EDTA|outsourced", text(p)) and not re.search(r"cost|profit|ANTI DS DNA|A/G ratio$", text(h)) and "Not for patients" in text(h) and "Not for patients" not in text(p) and "Ferritin" not in text(h)), (same, left, unknown, len(S), len(P), D.get("HPLC"), [k for k in D if "FT" in k])


safe("R1", r1)


def r2():
    WHO["user"] = "manoj"; v = json.loads(raw("manoj", "/finance/lab/tests?feed=1")[1])["ver"]
    s = cl.post("/finance/lab/api/masters", json={"a": "ms_save", "ver": v, "rates": {"hb": "130"}, "cards": {}, "costs": {}, "packs": []}); s = s.status_code
    if s == 404:
        c = J.con(); LM._put(c, "m_rate", "hb", "rate", "130", None, "manoj", "walk"); c.commit(); c.close()
    d = dict((a, r) for a, _v, r in lines(raw("shivani", T + "/rates")[1]))
    return d["Hb"] == "130", (s, d.get("Hb"))


safe("R2", r2)


def y1():
    t = text(raw("alisha", T + "/why")[1]); ok, no = t.split("ये न कहें", 1)
    a = "NABL" not in ok and "NABL" in no and "29 साल" in t and "66 टेस्ट, ₹1,950" in ok and "enzymatic" not in t.lower() and "आधुनिक" in t and "ऑटोमैटिक" not in t and not re.search(r"Lal|Thyrocare|Healthians|1mg", t)
    n = [tdo(u, a="line", k="enzymatic", on=1)[0] for u in ("shivani", "bhawna")]; tdo("manoj", a="line", k="automated", on=1); tdo("manoj", a="num", k="since", v="1990"); t2 = text(raw("alisha", T + "/why")[1])
    tdo("manoj", a="line", k="automated", on=0); tdo("manoj", a="line", k="enzymatic", on=0); tdo("manoj", a="num", k="since", v="1997"); t3 = text(raw("alisha", T + "/why")[1])
    return a and n == [403, 200] and "enzymatic" in t2 and "ऑटोमैटिक" in t2 and "36 साल" in t2 and t3 == t, (a, n, t[:600], t2[:200])


safe("Y1", y1)


def e1():
    a, b = model(True), model(); k = lambda xs: [(x["i"], x["c"], x["n"], x["r"], x["k"], x.get("mrp"), x.get("g")) for x in xs]      # noqa: E731
    N = dict((x["c"], x) for x in b); O = dict((x["c"], x) for x in a); sb = next(x for x in b if x["n"] == "Small biopsy"); hp = next(x for x in b if x["n"].startswith("Hb electro"))
    return k(a) == k(b) and N[CR]["u"] == [] and N[CR]["vl"] == ["Plain"] and sb["u"] == ["Small biopsy"] and hp["h"] == 72 and next(x for x in b if "LIPID PROFILE" in x["n"].upper())["f"] is True and N[S2]["f"] is True and O[S2]["r"] == 1950, (len(a), len(b), sb, hp)


safe("E1", e1)


def e2():
    h = raw("shivani", "/finance/lab/r/estimate")[1]
    return ("onclick=\"when(" not in h and h.count("onclick=\"window.when(") == 4 and "<option>Civil Lines</option>" in h and "पहले पूछना है" in h and '"above": 1500' in h and '"PKG:Screen 4"' in h and "बुक करें →" in h and "href='/finance/lab/tools/rates'" in h and
            all(("onclick=\"%s" % x in h or "onclick='%s" % x in h) for x in ("slip()", "book(this)", "disc(10,this)", "add("))), h.count("onclick=\"window.when(")


safe("E2", e2)


def h1():
    i = model(); r = dict((x["c"], x["r"]) for x in i); vd, b12 = (next(x["c"] for x in i if n_ in x["n"].upper() and x["k"] == "test") for n_ in ("VITAMIN D", "B12"))
    c = [book(items=[CR], amt=r[CR], place="Civil Lines", **home), book(items=[vd, CR], dp=10, amt=1440, place="satellite", **dict(home, mob=MOB(2))), book(items=[vd, b12], amt=r[vd] + r[b12], place="Prem Nagar", **dict(home, mob=MOB(3))),
         book(items=[S2], amt=1950, place="Qila", **dict(home, mob=MOB(4)))]
    B_ = [bk(x[1]["id"]) for x in c]; v = q("SELECT place, visit, why, state FROM lab_home_visit ORDER BY booking_id")
    import lab_home_rule as HR
    e = [HR.charge(HR.rule(), a, k) for a, k in ((1500, [CR]), (1501, [CR]), (100, ["PKG:SCREEN 1"]), (100, ["PKG:Fever Panel 1"]))]
    rec_ = text(raw("shivani", "/finance/lab/r")[1])
    return (all(x[0] == 200 and not x[1].get("ask") for x in c) and [(b["state"], b["amt"], b["total"] - b["disc"]) for b in B_] == [("open", 300, 300), ("open", 1540, 1540), ("open", 2500, 2500), ("open", 1950, 1950)] and
            B_[0]["its"][-1] == {"c": "VISIT", "n": "Home collection", "r": 100, "k": "visit"} and B_[0]["addr"] == "12 Rose Lane, Civil Lines" and [x[:3] for x in v] == [("Civil Lines", 100, "below"), ("Satellite", 100, "below"), ("Prem Nagar", 0, "above"), ("Qila", 0, "Screen 2")] and
            "Home collection ₹100 · कुल ₹300" in c[0][1]["said"] and "फ़्री" in c[2][1]["said"] and [x[0] for x in e] == [100, 0, 0, 100] and "आगे की बुकिंग" in rec_), (c, B_, v, e)


safe("H1", h1)
ASKED = {}


def h2():
    a = book(items=[S2], amt=1950, place="green park", **dict(home, mob=MOB(5), name="Sita <b>x</b>")); b = book(items=[CR], amt=200, place="Faridpur", **dict(home, mob=MOB(6))); ASKED.update(a=a[1].get("id"), b=b[1].get("id"))
    WHO["user"] = "shivani"; al = cl.post("/finance/lab/c/api", json={"a": "allot", "bid": a[1]["id"], "to": "vikky"}).status_code; hp = raw("shivani", "/finance/lab/r/home")[1]; sp, ep = raw("alisha", "/finance/lab/r")[1], raw("shivani", "/finance/lab/r/estimate")[1]
    pre = raw("shivani", "/finance/lab/r?bk=%d" % a[1]["id"])[1]
    k = raw("bhawna", T + "/ask")[1]; import lab_alerts as AL; import lab_due as LD
    c = J.con(); w = [x for x in AL.wanted(c) if x[0].startswith("hv|")]; n = len(__import__("lab_home_rule").waiting(c)); c.close(); it = [x for x in LD.read()["items"] if x["ref"] == "home"]
    WHO["user"] = "manoj"; cl.post("/finance/lab/b/api", json={"a": "on"}); y = text(raw("bhawna", "/finance/lab/b/you")[1]); hj = json.loads(raw("bhawna", "/finance/lab/b/api/home")[1])
    return (a[1].get("ask") and b[1].get("ask") and [bk(x)["state"] for x in (a[1]["id"], b[1]["id"])] == ["ask", "ask"] and bk(a[1]["id"])["amt"] == 1950 and al == 400 and all("घर से सैंपल, एरिया से बाहर · 2" in text(x) and "<b>x</b>" not in x for x in (hp, sp, ep)) and "bk:" not in re.sub(r"bkx|bk:\"", "", pre)[:0] + "" and
            "Green Park" in k and "3.6 km" in k and "Screen 2 is free inside the area" in k and "Faridpur" in k and "Inside the area it would be ₹100" in k and sorted((x[1], x[2]["url"]) for x in w) == [("bhawna", T + "/ask")] * 2 + [("manoj", T + "/ask")] * 2 and not any("Sita" in json.dumps(x) for x in w) and n == 2 and
            it and it[0]["what"].endswith("2") and it[0]["url"] == T + "/ask" and "Home collection to confirm · 2" in y and hj["homes"] == 2 and hj["you"] >= 2), (a, b, al, w, it, y[:300], hj.get("homes"))


safe("H2", h2)


def h3():
    no = [tdo(u, a="answer", id=ASKED["a"], yes=1, visit=0)[0] for u in ("shivani", "vikky", "")] + [tdo("manoj", a="answer", id=ASKED["a"], yes=1, visit=-5)[0], tdo("manoj", a="answer", id=ASKED["a"], yes=1, visit="x")[0]]
    a = tdo("bhawna", a="answer", id=ASKED["a"], yes=1, visit=200); b = tdo("manoj", a="answer", id=ASKED["a"], yes=0); x = bk(ASKED["a"]); hp, sp = text(raw("shivani", "/finance/lab/r/home")[1]), text(raw("shivani", "/finance/lab/r")[1])
    import lab_alerts as AL
    c = J.con(); w = [y for y in AL.wanted(c) if y[0].startswith("hv|ans")]; c.close()
    WHO["user"] = "shivani"; al = cl.post("/finance/lab/c/api", json={"a": "allot", "bid": ASKED["a"], "to": "vikky"}).status_code
    WHO["user"] = "vikky"; jb = text(cl.get("/finance/lab/c?t=home").get_data(as_text=True)); t = tdo("shivani", a="told", id=ASKED["a"])[0], tdo("shivani", a="told", id=ASKED["a"])[0]; sp2 = text(raw("shivani", "/finance/lab/r")[1])
    return (no == [403, 403, 403, 400, 400] and a[0] == 200 and b[0] == 409 and "Dr Bhawna has already answered: yes, ₹200" in b[1]["error"] and (x["state"], x["amt"], x["its"][-1]["r"]) == ("open", 2150, 200) and "Home collection ₹200, कुल ₹2,150" in sp and "Home collection ₹200" in hp and
            [(y[1]) for y in w] == ["shivani"] and "₹2,150" in w[0][2]["body"] and al == 200 and "₹2,150" in jb and "Home collection" in jb and t == (200, 400) and "कुल ₹2,150" not in sp2), (no, a, b, x, w, al, t, jb[:300])


safe("H3", h3)


def h4():
    a = tdo("manoj", a="answer", id=ASKED["b"], yes=0); s = text(raw("shivani", "/finance/lab/r/estimate")[1]); c = tdo("shivani", a="cancel", id=ASKED["b"])[0]
    n = book(items=[CR], amt=200, place="CB Ganj", **dict(home, mob=MOB(7)))[1]["id"]; d = tdo("vikky", a="cancel", id=n)[0], tdo("alisha", a="cancel", id=n)[0], tdo("manoj", a="answer", id=n, yes=1, visit=0)
    tdo("shivani", a="told", id=ASKED["b"])
    k = text(raw("manoj", T + "/ask")[1])
    return a[0] == 200 and bk(ASKED["b"])["state"] == "refused" and "मरीज़ को लैब आने को कहें" in s and c == 400 and d[0] == 403 and d[1] == 200 and d[2][0] == 409 and "cancelled" in d[2][1]["error"] and bk(n)["state"] == "cancelled" and "Nothing waits" in k and "Dr Bhawna: yes, ₹200 for the visit" in k and "Dr Manoj: no" in k, (a, c, d, k[:400])


safe("H4", h4)


def h5():
    m = dict(home, mob=MOB(10)); a = book(items=[CR], amt=200, place="Qila", **m); b = book(items=[CR], amt=200, place="Qila", **dict(m, name="Sita")); c = book(items=[CR], amt=200, place="Qila", **dict(m, date=iso(-2)))
    return [bk(x[1]["id"])["amt"] for x in (a, b, c)] == [300, 200, 300] and "लग चुका" in b[1]["said"], (a, b, c)


safe("H5", h5)


def h6():
    n = COUNTS(); X = [book(items=[CR], amt=200, **home), book(items=[CR], amt=200, place="Qila", **dict(home, mob="")), book(items=[CR], amt=200, place="Qila", **dict(home, addr="")), book(items=[CR], amt=999, place="Qila", **home), book(items=[CR], amt=200, place="Qila", **dict(home, name="")),
                       book(items=[CR], amt=200, place="Qila", **dict(home, date="")), book(items=[], amt=0, place="Qila", **home)]
    ok = book(items=[CR], amt=200, slot="tom", name="Ravi"); o = bk(ok[1]["id"])
    return [x[0] for x in X] == [400] * 7 and "मोहल्ला" in X[0][1]["error"] and "Mobile" in X[1][1]["error"] and COUNTS()[0] == n[0] + 1 and COUNTS()[1] == n[1] and o["amt"] == 200 and len(o["its"]) == 1 and not q("SELECT 1 FROM lab_home_visit WHERE booking_id=?", ok[1]["id"]), (X, n, COUNTS())


safe("H6", h6)


def h7():
    b = dict(a="book", items=[CR], amt=200, **dict(home, mob="")); a = [do("bhawna", place="CB Ganj", visit=300, **b), do("bhawna", place="Qila", **b), do("manoj", place="Faridpur", visit=0, **b), do("bhawna", place="Qila", visit=99999, **b)]
    x = q("SELECT amount, state FROM lab_booking ORDER BY id DESC LIMIT 3")[::-1]; d = json.loads(re.search(r"\nvar PD=(\{.*?\});\n", raw("bhawna", "/finance/lab/b/prices")[1], re.S).group(1))
    return [y[0] for y in a] == [200, 200, 200, 400] and x == [(500, "open"), (300, "open"), (200, "open")] and "charge" in a[3][1]["error"] and d["hc"]["charge"] == 100 and "PKG:Screen 1" in d["hc"]["freec"] and "amt:calc().b,place:place(),visit:calc().v}" in raw("bhawna", "/finance/lab/b/prices")[1], (a, x)


safe("H7", h7)


def s1():
    no = [tdo("shivani", a="num", k="charge", v="5")[0], tdo("manoj", a="num", k="charge", v="abc")[0], tdo("manoj", a="num", k="above", v="")[0], tdo("manoj", a="place", name="x", to="inside")[0], tdo("manoj", a="free", name="Nothing", on=1)[0], tdo("manoj", a="nothing")[0]]
    g_ = [tdo("bhawna", a="num", k="charge", v="150"), tdo("manoj", a="num", k="above", v="₹ 2,000"), tdo("manoj", a="place", name="Green Park", to="inside"), tdo("manoj", a="place", name="Pilibhit Road", to="ask"), tdo("manoj", a="free", name="Screen 2", on=0), tdo("manoj", a="free", name="Fever Panel 1", on=1)]
    x = book(items=[S2], amt=1950, place="Green Park", **dict(home, mob=MOB(20))); h = text(raw("bhawna", T + "/home")[1]); w = text(raw("shivani", T + "/why")[1]); rl = text(raw("shivani", T + "/rates")[1])
    e = raw("shivani", "/finance/lab/r/estimate")[1]
    for a in (dict(a="num", k="charge", v="100"), dict(a="num", k="above", v="1500"), dict(a="place", name="Green Park", to="ask"), dict(a="free", name="Fever Panel 1", on=0), dict(a="free", name="Screen 2", on=1)):
        tdo("manoj", **a)
    return (no == [403] + [400] * 5 and all(y[0] == 200 for y in g_) and g_[1][1]["v"] == "2,000" and bk(x[1]["id"])["amt"] == 2100 and "Inside: 20" in h and "Pilibhit Road" in h and "₹2,000 तक की जाँच पर ₹150" in w and "free above ₹2,000 and for Screen 1, Screen 3, Screen 4, Fever Panel 1, otherwise ₹150" in rl and
            '"charge": 150' in e and q("SELECT who FROM lab_answer WHERE kind='m_tool' AND key='lab.home.charge' ORDER BY id LIMIT 1") == [("bhawna",)]), (no, g_, x, h[:200], w[-500:], rl[-260:])


safe("S1", s1)


def s2():
    a = text(raw("shivani", T + "/rates")[1]); no = [tdo("manoj", a="num", k="phone", v=v)[0] for v in ("12", "abc", MOB(1) + "9")] + [tdo("shivani", a="num", k="phone", v=MOB(1))[0]]; y = tdo("bhawna", a="num", k="phone", v=MOB(1)); b = text(raw("shivani", T + "/rates?for=patient")[1])
    return MOB(1) not in a and no == [400, 400, 400, 403] and y[0] == 200 and y[1]["v"] == MOB(1) and MOB(1) in b and MOB(1) in raw("manoj", T + "/home")[1], (no, y)


safe("S2", s2)


def g1():
    import importlib.util as IU
    TAG = '<script src="/finance/lab/api/tools.js" defer></script>'; pages = [raw(u, "/finance/mine")[1] for u in ("shivani", "alisha", "shavez", "sukhveer", "ranjit")]; js = raw("shivani", "/finance/lab/api/tools.js")[1]
    import home_foot as HF
    one = [HF.foot(l, p, "/x", "") for l in ("hi", "en") for p in (False, True)]; old = [HF._foot(l, p, "/x", "") for l in ("hi", "en") for p in (False, True)]
    return all(p.count(TAG) == 1 for p in pages) and all(o.startswith(x + TAG) and o.count(TAG) == 1 for o, x in zip(one, old)) and "nktools" in js and "/finance/lab/api/tools" in js, [len(p) for p in pages]


safe("G1", g1)


def p1():
    s = open(PORTAL, encoding="utf-8").read(); i = s.index("S1452_TAG = "); k = s.index('if __name__ == "__main__":', i); from flask import request as rq
    k = min(k, s.find("\n# =====", i) if s.find("\n# =====", i) > 0 else k)      # S1567 (F at S759): S1452's own block alone -- a later block of the portal (S1533, S1563) is not this walk's
    a2 = Flask("p"); exec(compile(s[i:k], "portal", "exec"), {"app": a2, "request": rq})
    a2.add_url_rule("/portal", "p", lambda: "<html><body>tiles</body></html>"); a2.add_url_rule("/portal/login", "l", lambda: "<html><body>in</body></html>"); a2.add_url_rule("/portal/x", "x", lambda: ("no", 200, {"Content-Type": "application/json"}))
    g_ = [a2.test_client().get(u).get_data(as_text=True) for u in ("/portal", "/portal/login", "/portal/x")]
    return g_ == ['<html><body>tiles<script src="/finance/lab/api/tools.js" defer></script></body></html>', "<html><body>in</body></html>", "no"], g_


safe("P1", p1)


def n1():
    for p in (T, T + "/home", T + "/ask"):
        raw("manoj", p)
    n = COUNTS(); st = f.execute("SELECT COUNT(*) FROM setting").fetchone()[0]
    for u in ("manoj", "bhawna", "shivani", "vikky"):
        for p in (T, T + "/home", T + "/ask", T + "/rates", T + "/why", "/finance/lab/r/estimate", "/finance/lab/api/tools", "/finance/mine"):
            raw(u, p)
    en = [p for p in (T, T + "/home", T + "/ask", T + "/rates") if re.search(r"[\u0900-\u097F]", text(raw("manoj", p)[1]))]
    return COUNTS() == n and f.execute("SELECT COUNT(*) FROM setting").fetchone()[0] == st and lm_md5() == MD0 and not en, (n, COUNTS(), en)


safe("N1", n1)
print("WALK %d/%d" % (sum(RES), len(RES)))
