#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1456.py -- S1456_LAB_SEND_WHATSAPP (NK Pathology, session 734, 18-Dec-2026): a message to one patient, sent from the lab phone by the staff, through
the real Flask mounts (lab_door, bhawna_home) on MADE-UP databases.
  python3 -B walk_s1456.py <to/ folder> <the other live lab files, the homes too> <home_frame.py> [<portal.py>]  -> 'WALK n/m' last."""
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
TMP = tempfile.mkdtemp(prefix="w1456_")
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
SD = "/finance/lab/tools/send"
MOB = lambda n: "98765" + "%05d" % n                                       # noqa: E731
try:
    import lab_send as S                                                  # noqa: E402
except ImportError:                                                        # the old files: every check is red
    S = None
import lab_tools as LT                                                    # noqa: E402
import lab_master as LM2                                                  # noqa: E402


def sdo(u, **j):
    WHO["user"] = u
    r = cl.post(SD + "/do", json=j)
    return r.status_code, (r.get_json(silent=True) or {})


def pv(u="shivani", **j):
    s, d = sdo(u, a="preview", **j)
    return d.get("text") if s == 200 else (s, d.get("error"))


def M():
    c = J.con()
    try:
        return LM2.master(c)
    finally:
        c.close()


def tid(n):
    return next(t["id"] for t in M()["tests"] if t["name"] == n)


def lst(u="shivani"):
    return json.loads(raw(u, SD + "/list")[1])


f.execute("INSERT INTO setting VALUES ('lab.phone.shown',?,NULL) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (MOB(99999),)); f.commit()
ROWS_ = lambda: q("SELECT id, who, mobile, last4, kind, what, state FROM lab_send ORDER BY id") if q("SELECT 1 FROM sqlite_master WHERE name='lab_send'") else []      # noqa: E731


def m1():
    h = [raw(u, SD) for u in ("shivani", "alisha", "shavez", "manoj", "bhawna")]; no = [raw(u, p)[0] for u in ("vikky", "ranjit", "") for p in (SD, SD + "/list", "/finance/lab/tools/sent")] + [raw("shivani", "/finance/lab/tools/sent")[0]]
    post = [sdo(u, a="preview", kind="loc")[0] for u in ("vikky", "ranjit", "")] + [sdo("shivani", a="preview", kind="x")[0], sdo("shivani", a="zz")[0]]
    js = [json.loads(raw(u, "/finance/lab/api/tools")[1])["tools"] for u in ("shivani", "shavez")]
    g1_ = tdo("manoj", a="grant", tool="send", login="vikky", on=1); p1 = raw("vikky", SD)[0]; tdo("manoj", a="grant", tool="send", login="vikky", on=0); p2 = raw("vikky", SD)[0]
    own = text(raw("manoj", "/finance/lab/tools")[1])
    return (all(x[0] == 200 and "मरीज़ को भेजें" in x[1] for x in h) and set(no) == {403} and post == [403, 403, 403, 400, 400] and all([t["id"] for t in x if t["id"] != "dthpay"] == ["rates", "estimate", "why", "send"] and x[3]["name"] == "WhatsApp" for x in js) and
            g1_[0] == 200 and (p1, p2) == (200, 403) and "The staff press Send" in own and "Messages" in own and ROWS_() == []), (no, post, js, g1_, p1, p2, ROWS_())


safe("M1", m1)


def t1():
    m = M(); p = next(x for x in m["packs"] if x["key"] == "Screen 2"); t = pv(kind="pkg", c="Screen 2"); n = LM2.count(p["tests"], m["by"])
    e = pv(kind="pkg", c="Essential 1"); ep = next(x for x in m["packs"] if x["key"] == "Essential 1")
    return (t.startswith("*Screen 2: कुल %d टेस्ट*\nCBC, खाली पेट शुगर, " % n) and "*आपके लिए ₹1,950*" in t and "घर से सैंपल फ़्री, हमारे एरिया में" in t and "10 से 12 घंटे खाली पेट रहें। पानी पी सकते हैं।" in t and "रिपोर्ट: सैंपल के 4 घंटे बाद" in t and
            "✓ फ़ुल-टाइम MD Pathologist, 29+ साल का अनुभव" in t and t.endswith("*NK Pathology*, रामपुर गार्डन, बरेली\nफ़ोन " + MOB(99999)) and "घर से सैंपल ₹100, हमारे एरिया में" in e and J.inr(ep["price"]) in e and
            pv(kind="pkg", c="RAM")[0] == 400 and pv(kind="pkg", c="")[0] == 400 and "NABL" not in t and "cost" not in t.lower()), (t, e)


safe("T1", t1)


def t2():
    v, b, k = tid("Vitamin D"), tid("Vitamin B12"), tid("Serum calcium"); m = M(); r = dict((i, m["by"][i]["rate"]) for i in (v, b, k)); t = pv(kind="rates", t=[v, b, k, v])
    out = next(x for x in m["tests"] if LT.shown(x) and x["w"] != "NK"); unk = next(x for x in m["tests"] if LT.shown(x) and not x["ok"]); slow = next(x for x in m["tests"] if LT.shown(x) and x["ok"] and x["h"] > 24 and x["w"] == "NK")
    o, w_, sl = pv(kind="rates", t=[out["id"]]), pv(kind="rates", t=[unk["id"], k]), pv(kind="rates", t=[slow["id"]]); f_ = pv(kind="rates", t=[tid("Lipid profile")]); pan = next(x["id"] for x in m["tests"] if x["pan"]); nor = next(x["id"] for x in m["tests"] if not x["rate"])
    return (all("%s: %s" % (n, J.inr(r[i])) in t for n, i in (("Vitamin D", v), ("Vitamin B12", b), ("Serum calcium", k))) and "*कुल: %s*" % J.inr(sum(r.values())) in t and "*Vitamin+ Health Check Up, ₹1,500*" in t and "खाली पेट रहना ज़रूरी नहीं" in t and
            "अपनी लैब में" in t and "अपनी लैब में" not in o and "रिपोर्ट जल्दी" not in o and "रिपोर्ट का समय लैब से पूछ लें (" in w_ and "ज़रूरी नहीं" not in w_ and "रिपोर्ट जल्दी" not in sl and "दिन बाद" in sl and "खाली पेट रहें" in f_ and "कुल:" not in f_ and
            [pv(kind="rates", t=x)[0] for x in ([], "x", ["nope"], [pan], [nor], [t_["id"] for t_ in m["tests"] if LT.shown(t_)][:16])] == [400] * 6), (t, o, w_, sl, f_)


safe("T2", t2)


def t3():
    a = pv(kind="all"); m = M(); lo = min(p["price"] for p in m["packs"] if p["kind"] == "pkg" and p["on"] and p["price"] and p["name"].startswith("Fever"))
    l_ = pv(kind="loc"); d = D0 + dt.timedelta(days=2); p_ = pv(kind="prep", p="mantoux", d=iso(0)); p2 = pv(kind="prep", p="mantoux", d=iso(1)); d2 = D0 + dt.timedelta(days=1)
    hr = lambda x: "सुबह 8.30 से दोपहर 2 के बीच" if x.weekday() == 6 else "सुबह 8.30 से रात 8.30 के बीच"                                   # noqa: E731
    no = [pv(kind="prep", p="mantoux", d=x)[0] for x in (iso(3), iso(-1), "abc")] + [pv(kind="prep", p="")[0]]
    return ("बुखार के पैकेज: %s से" % J.inr(lo) in a and "पूरे शरीर की जाँच" in a and "G-15-B" in l_ and "रविवार: सुबह 8.30 से दोपहर 2" in l_ and "https://maps.app.goo.gl/" in l_ and "*दिखाने आएँ: %s, %s*\n%s" % (J.dm(d.isoformat()), S.DAYS[d.weekday()], hr(d)) in p_ and
            "%s, %s*\n%s" % (J.dm(d2.isoformat()), S.DAYS[d2.weekday()], hr(d2)) in p2 and no == [400] * 4 and "10 से 12 घंटे कुछ न खाएँ" in pv(kind="prep", p="fast") and "दवा अपने आप बंद न करें" in pv(kind="prep", p="thin")), (a, l_, p_, p2, no)


safe("T3", t3)


def t4():
    r = dict((x["c"], x["r"]) for x in model()); b = dict(kind="est", items=[CR], amt=r[CR], slot="home", date=iso(-1), time="8 am", place="Civil Lines"); a = pv(**b)
    o = pv(**dict(b, place="Green Park")); z = pv(**dict(b, items=[S2, CR], amt=1950 + r[CR])); d = pv(**dict(b, dp=10, amt=r[CR] - round(r[CR] / 10.0), slot="now", place="")); d3 = pv(**dict(b, da=50, amt=r[CR] - 50, slot="tom"))
    x = pv(**dict(b, time="<b>9</b> *am*"))
    no = [pv(**dict(b, amt=1))[0], pv(**dict(b, items=[]))[0], pv(**dict(b, items=["ZZ"]))[0], pv(**dict(b, slot="date", date="x"))[0]]
    return ("Home collection: ₹100\n*कुल रकम (1 टेस्ट): %s*" % J.inr(r[CR] + 100) in a and "सैंपल: %s, 8 am, घर से" % J.dm(iso(-1)) in a and "यह अनुमान है" in a and "Home collection: पूछकर बताएँगे\n*कुल रकम (1 टेस्ट): %s*" % J.inr(r[CR]) in o and "Home collection: फ़्री" in z and
            "कुल रकम: " in z and "Screen 2: ₹1,950" in z and "Discount 10%%: −%s" % J.inr(round(r[CR] / 10.0)) in d and "सैंपल: आज" in d and "लैब में" in d and "Home collection" not in d and "Discount: −₹50" in d3 and "<" not in x and "*am*" not in x and no == [400] * 4), (a, o, z, d, d3, x, no)


safe("T4", t4)
IDS = {}


def s1():
    no = [sdo("shivani", a="add", kind="loc", mob=x) for x in ("", "12345", "1234567890", "5" + MOB(1)[1:], MOB(99999))] + [sdo("vikky", a="add", kind="loc", mob=MOB(1)), sdo("shivani", a="add", kind="pkg", c="", mob=MOB(1))]
    n0 = len(ROWS_()); a = sdo("shivani", a="add", kind="pkg", c="Screen 2", mob="+91 " + MOB(1)[:5] + " " + MOB(1)[5:]); b = sdo("alisha", a="add", kind="loc", mob="0" + MOB(2)); w2 = sdo("shavez", a="add", kind="pkg", c="Screen 2", mob=MOB(1)); n1 = len(ROWS_())
    w3 = sdo("shavez", a="add", kind="pkg", c="Screen 2", mob=MOB(1), again=1); IDS.update(a=a[1]["id"], b=b[1]["id"], c=w3[1]["id"]); L_ = lst("shavez"); R = ROWS_()
    return ([x[0] for x in no] == [400] * 5 + [403, 400] and "अपना नंबर" in no[4][1]["error"] and n0 == 0 and w2[0] == 409 and w2[1].get("twice") and n1 == 2 and w3[0] == 200 and R[0][1:] == ("shivani", MOB(1), MOB(1)[-4:], "pkg", "Screen 2", "wait") and R[1][2] == MOB(2) and
            [(x["no"], x["by"], x["st"]) for x in L_["wait"]] == [(MOB(1)[-4:], "Shivani", "wait"), (MOB(2)[-4:], "Alisha", "wait"), (MOB(1)[-4:], "Shavez", "wait")] and MOB(1) not in json.dumps(L_) and "98765" not in json.dumps(L_) and L_["done"] == []), (no, w2, R, L_)


safe("S1", s1)


def s2():
    early = sdo("shavez", a="sent", id=IDS["a"])[0]; o = sdo("shavez", a="open", id=IDS["a"]); st = [x["st"] for x in lst()["wait"]]; ag = sdo("shavez", a="again", id=IDS["a"])[0]; o2 = sdo("shavez", a="open", id=IDS["a"])[0]; ok = sdo("shavez", a="sent", id=IDS["a"])[0]
    late = [sdo("shavez", a=x, id=IDS["a"])[0] for x in ("open", "sent", "drop", "again")]; dr = sdo("alisha", a="drop", id=IDS["b"])[0]; no = [sdo("vikky", a="open", id=IDS["c"])[0], sdo("shivani", a="open", id=999)[0], sdo("shivani", a="open", id="x")[0]]; L_ = lst()
    return (early == 409 and o[0] == 200 and o[1]["to"] == "91" + MOB(1) and o[1]["text"] == q("SELECT text FROM lab_send WHERE id=?", IDS["a"])[0][0] and st == ["open", "wait", "wait"] and (ag, o2, ok) == (200, 200, 200) and late == [409] * 4 and dr == 200 and no == [403, 400, 400] and
            [x["no"] for x in L_["done"]] == [MOB(1)[-4:]] and len(L_["wait"]) == 1), (early, o, st, late, dr, no, L_)


safe("S2", s2)


def s3():
    old = [(iso(8) + " 10:00:00", "wait", MOB(31)), (iso(8) + " 10:05:00", "sent", MOB(32)), (iso(6) + " 10:00:00", "sent", MOB(33)), (iso(2) + " 10:00:00", "wait", MOB(34)), (iso(1) + " 19:00:00", "wait", MOB(35))]; c = sqlite3.connect(os.environ["LAB_DB"])
    for at, st, mo in old:
        c.execute("INSERT INTO lab_send (at, who, mobile, last4, kind, what, text, state) VALUES (?,'shivani',?,?,'loc','','x',?)", (at, mo, mo[-4:], st))
    c.commit(); c.close(); w0 = [x["no"] for x in lst()["wait"]]; sdo("shivani", a="add", kind="loc", mob=MOB(40)); have = dict((r[3], r[2]) for r in ROWS_())
    return (w0 == [MOB(35)[-4:], MOB(1)[-4:]] or w0 == [MOB(1)[-4:], MOB(35)[-4:]]) and [have[x[2][-4:]] for x in old] == [None, None, MOB(33), MOB(34), MOB(35)], (w0, have)


safe("S3", s3)


def o1():
    s, h = raw("manoj", "/finance/lab/tools/sent"); t = text(h); b = raw("bhawna", "/finance/lab/tools/sent")[0]; hm = raw("bhawna", "/finance/lab/tools/home")[1]
    w = lambda u, **j: (WHO.__setitem__("user", u), cl.post("/finance/lab/tools/sent/set", json=j))[1]                                          # noqa: E731
    r = [w("manoj", k="week", v="सुबह 8 से रात 9").status_code, w("shivani", k="week", v="x").status_code, w("manoj", k="zz", v="x").status_code, w("manoj", k="map", v="http://evil.example/x").status_code, w("bhawna", k="address", v='A "q" <i>').status_code]
    l_ = pv(kind="loc"); h2_ = raw("manoj", "/finance/lab/tools/sent")[1]; w("manoj", k="week", v=""); w("manoj", k="address", v=""); l2 = pv(kind="loc")
    return (s == b == 200 and "Sent in the last two weeks: 3" in t and "Shivani" in t and "Screen 2" in t and "Not sent yet" in t and not re.search(r"[\u0900-\u097F]", t) and MOB(1) not in h and "Messages" in hm and r == [200, 403, 400, 400, 200] and "सुबह 8 से रात 9" in l_ and
            "<i>" not in h2_ and "&lt;i&gt;" in h2_ and "&quot;q&quot;" in h2_ and "सुबह 8.30 से रात 8.30" in l2 and "G-15-B" in l2 and q("SELECT COUNT(*) FROM lab_answer WHERE key LIKE 'lab.send.%'")[0][0] == 4), (t[:500], r, l_)


safe("O1", o1)


def e1():
    a = [raw(u, "/finance/lab/r/estimate")[1] for u in ("shivani", "shavez")]; tdo("manoj", a="grant", tool="send", login="alisha", on=0); b = raw("alisha", "/finance/lab/r/estimate"); x = raw("alisha", SD)[0]; tdo("manoj", a="grant", tool="send", login="alisha", on=1)
    pg = raw("shivani", SD)[1]
    return (all("var WA=" in h and "id='wag'" in h and h.count("window.when=") == 1 or "var WA=" in h and "id='wag'" in h for h in a) and b[0] == 200 and "var WA=" not in b[1] and SD not in b[1] and x == 403 and "nklabwa" in pg and MOB(1) not in pg and "98765" not in pg.replace(MOB(99999), "") and "cost" not in text(pg).lower()), (b[0], x)


safe("E1", e1)


def n1():
    n = (COUNTS(), len(ROWS_()))
    for u in ("manoj", "bhawna", "shivani"):
        for p in (SD, SD + "/list", "/finance/lab/tools/sent", "/finance/lab/r/estimate", "/finance/lab/tools"):
            raw(u, p)
    for j in (dict(kind="loc"), dict(kind="all"), dict(kind="pkg", c="Screen 1")):
        pv(**j)
    return (COUNTS(), len(ROWS_())) == n and lm_md5() == MD0, (n, COUNTS())


safe("N1", n1)
print("WALK %d/%d" % (sum(RES), len(RES)))
