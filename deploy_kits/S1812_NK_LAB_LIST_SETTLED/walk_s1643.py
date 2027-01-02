#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1643.py <to> <live> -- S1643_LAB_URINE_LATER (NK Pathology, session 783, 26-Dec-2026). Made-up data only (no patient of the lab):
a lab.db in Labmate's own shape (lab_reader.py's SCHEMA from <live>), the real lab pages mounted by the real lab_door.py from <to> then <live>,
every tap through the real routes. U01-U30: pending, the DTH tap, reception's question, the link of the urine line only (kind changes, window,
order, other IPD), money (Rs 0, charged twice), never came (reminder once, not done), same bill, OPD, cancelled, the switches, who may, escaping,
Labmate unchanged. Prints 'WALK n/m'. Run with <to> = the old files: the control (red)."""
import datetime as dt
import hashlib
import html as H
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile

TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
TMP = tempfile.mkdtemp(prefix="w1643_")
os.makedirs(os.path.join(TMP, "dth"))
os.makedirs(os.path.join(TMP, "_off"))
ENV = dict(CONSOLE_ATT_DIR=TMP, S1321_OFF=os.path.join(TMP, "no1321"), LAB_HOME=TMP, LAB_DB=os.path.join(TMP, "lab.db"),
           LAB_DTH_DB=os.path.join(TMP, "dth", "lab.db"), LAB_KEYS=os.path.join(TMP, "none"), FIN_DB=os.path.join(TMP, "finance.db"),
           LAB_PUSH_STUB=os.path.join(TMP, "p.jsonl"), LAB_BEAT=os.path.join(TMP, "beat.json"), TILE_GRANTS_FILE=os.path.join(TMP, "grants.json"),
           LAB_STAFF_FRESH="0", LAB_CRIT_EVERY="0", LAB_RPY=sys.executable)
if os.environ.get("HOME_FRAME"):
    ENV["HOME_FRAME"] = os.environ["HOME_FRAME"]
os.environ.update(ENV)
sys.path.insert(0, LIVE)
sys.path.insert(0, TO)
RES = []


def safe(name, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    RES.append(bool(ok))
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:900]))


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
D0 = dt.datetime.now(IST).date()
FIX = dt.datetime(D0.year, D0.month, D0.day, 16, 5, tzinfo=IST)
iso = lambda k: (D0 - dt.timedelta(days=k)).isoformat()                    # noqa: E731
fy = lambda d: "%d-%02d" % ((int(d[:4]), int(d[2:4]) + 1) if int(d[5:7]) >= 4 else (int(d[:4]) - 1, int(d[2:4])))      # noqa: E731
f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [
    ("darpan.owners", "manoj"), ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer"), ("lab.journey.on", "1"), ("lab.collect.on", "1"),
    ("lab.journey.since", iso(25)), ("lab.journey.lead", "labmate"), ("lab.backlog.cut", iso(25)), ("lab.backlog.until", iso(-5)),
    ("lab.staff.since", iso(12)), ("lab.desk.logins", "bhawna"), ("lab.reception.logins", "shivani,alisha,shavez"),
    ("lab.dth.logins", "sandeep,surendra"), ("lab.urine.since", iso(20))])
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
    x.executescript("CREATE TABLE IF NOT EXISTS lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));"
                    "CREATE TABLE IF NOT EXISTS lm_master_meta (k TEXT PRIMARY KEY, v TEXT);")
CBC, CRE, UA = "G00S01T09", "G02S01T10", "G02S01T11"
URI = ("G03", "G03S01", "G03S01T03", "G03S02", "G03S02T02", "G03S03", "G03S03T01")
MASTER = (("TEST", CBC, "COMPLETE HAEMOGRAM", 300), ("TEST", CRE, "SERUM CREATININE", 200), ("TEST", UA, "URIC ACID", 150),
          ("group", "G03", "URINE EXAMINATION REPORT", 150), ("subgroup", "G03S01", "PHYSICAL EXAMINATION", 0),
          ("subgroup", "G03S02", "CHEMICAL EXAMINATION", 0), ("subgroup", "G03S03", "MICROSCOPIC EXAMINATION", 0), ("TEST", "G03S01T03", "Colour", 0),
          ("TEST", "G03S02T02", "Albumin", 0), ("TEST", "G03S03T01", "Pus Cells", 0))
for i, (tb, cd, nm, ch) in enumerate(MASTER):
    if tb == "TEST":
        row = {"Group": cd[:3], "subgroup": cd[3:6], "Tgrpcod": cd[6:], "Desc": nm, "Charge": str(ch), "Reptday": "0"}
    elif tb == "subgroup":
        row = {"Group": cd[:3], "Tgrpcod": cd[3:], "Desc": nm, "Charge": str(ch)}
    else:
        row = {"Gcode": cd, "Desc": nm, "Charge": str(ch)}
    L.execute("INSERT INTO lm_master VALUES (?,?,?)", (tb, i, json.dumps(row)))
L.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", iso(0) + " 05:00:00"), ("copy", "x"), ("loaded_at", iso(0))])
L.commit()
N = [0]


def bill(k, hm, srl, name, tests, co="DTH AYUSHMAN", net=0, ipd=None, done=(), gross=None):
    N[0] += 1
    r, d = "2643%04d" % N[0], iso(k)
    c = sqlite3.connect(os.environ["LAB_DB"])
    c.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, age, sex, refby, company, p_charge, disc, net, receipt, bal, oth_refno,"
              " ipd_no, cancelled, raw, asof) VALUES ('labpc',?,?,?,?,?,'40 Yr.','M','DR X',?,?,0,?,?,0,?,?,0,'{}',?)",
              (r, "%s %s:00" % (d, hm), fy(d), str(srl), name, co, net if gross is None else gross, net, net, ("IPD-%s" % ipd) if ipd else None, ipd,
               iso(0) + " 15:07:00"))
    for t in tests:
        c.execute("INSERT INTO bill_tests VALUES ('labpc',?,?,'',?)", (r, t, d))
    for j, t in enumerate(done):
        c.execute("INSERT INTO lm_results (source, refno, rid, code, value) VALUES ('labpc',?,?,?,'ok')", (r, "r%d" % j, t))
    c.commit()
    c.close()
    return "labpc|" + r


def results(bk, codes):
    c = sqlite3.connect(os.environ["LAB_DB"])
    for j, t in enumerate(codes):
        c.execute("INSERT INTO lm_results (source, refno, rid, code, value) VALUES ('labpc',?,?,?,'ok')", (bk.split("|")[1], "x%d%s" % (j, t), t))
    c.commit()
    c.close()


def q(sql, *a):
    c = sqlite3.connect(os.environ["LAB_DB"])
    try:
        return c.execute(sql, a).fetchall()
    finally:
        c.close()


def lm_md5():
    return hashlib.md5("".join(repr(q("SELECT * FROM %s ORDER BY 1, 2, 3" % t)) for t in ("bills", "bill_tests", "lm_results", "lm_master"))
                       .encode()).hexdigest()


B = {}
B["a0"] = bill(2, "10:00", 11, "MADE UP KUSUMA <script>x</script>", (CBC,) + URI, "DTH AYUSHMAN", 0, "6101", done=(CBC,))
B["b0"] = bill(1, "11:00", 12, "MADE UP RAMVATI", (CBC,) + URI, "DTH", 450, "6102", done=(CBC,))
B["c0"] = bill(1, "11:10", 13, "MADE UP OMVATI", (CBC,) + URI, "DTH", 450, "6103", done=(CBC,))
B["d0"] = bill(4, "10:00", 14, "MADE UP PHOOLMATI", (CBC,) + URI, "DTH CASHLESS TPA", 0, "6104", done=(CBC,))
B["e0"] = bill(9, "10:00", 15, "MADE UP SUKHDEI", (CBC,) + URI, "DTH AYUSHMAN", 0, "6105", done=(CBC,))
B["e_old"] = bill(12, "10:00", 16, "MADE UP OLD", (CBC,) + URI, "DTH AYUSHMAN", 0, "6115", done=(CBC,))
B["f0"] = bill(1, "12:00", 17, "MADE UP BHAGWATI", (CBC,) + URI, "DTH AYUSHMAN", 0, "6106", done=(CBC,))
B["f_other"] = bill(0, "09:00", 2, "MADE UP OTHER", (CRE,) + URI, "DTH AYUSHMAN", 0, "6107", done=URI)
B["g0"] = bill(9, "11:00", 18, "MADE UP GOMTI", (CBC,) + URI, "DTH AYUSHMAN", 0, "6108", done=(CBC,))
B["g1"] = bill(0, "09:10", 3, "MADE UP GOMTI", (CRE,) + URI, "DTH AYUSHMAN", 0, "6108", done=URI)
B["h0"] = bill(1, "12:10", 19, "MADE UP HIRA", (CBC,) + URI, "DTH", 450, "6109", done=(CBC,))
B["opd"] = bill(1, "12:20", 20, "MADE UP OPD", (CBC,) + URI, "DTH OPD", 450, None, done=(CBC,))
B["k0"] = bill(1, "12:30", 21, "MADE UP KAMLI", (CBC,) + URI, "DTH AYUSHMAN", 0, "6110", done=(CBC,))
B["l0"] = bill(0, "08:00", 1, "MADE UP LALI", (CBC,) + URI, "DTH AYUSHMAN", 0, "6111")
B["m0"] = bill(0, "12:00", 6, "MADE UP MEERA", (CBC,) + URI, "DTH AYUSHMAN", 0, "6112", done=(CBC,))
B["m1"] = bill(0, "09:20", 4, "MADE UP MEERA", (CRE,) + URI, "DTH AYUSHMAN", 0, "6112", done=(CRE,) + URI)
B["n0"] = bill(1, "09:00", 22, "MADE UP NOURINE", (CBC, CRE), "DTH AYUSHMAN", 0, "6113", done=(CBC,))
with open(os.environ["LAB_BEAT"], "w", encoding="utf-8") as fh:
    json.dump({"received_ts": 0}, fh)
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_journey as J                                                   # noqa: E402
import lab_staff as LS                                                    # noqa: E402

J.now = lambda: FIX
LS.now = lambda: FIX
app = Flask("w1643")
lab_door.init(app, lambda: f)
cl = app.test_client()


def raw(u, p, method="get", **kw):
    WHO["user"] = u
    r = getattr(cl, method)(p, **kw)
    return r.status_code, r.get_data(as_text=True)


def tap(u, **j):
    WHO["user"] = u
    r = cl.post("/finance/lab/urine/api", json=j)
    return r.status_code, (r.get_json(silent=True) or {})


def text(h):
    h = re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", h)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def U():
    import lab_urine_later as UL                                           # noqa: PLC0415
    return UL


def tick():
    UL = U()
    c = UL.con()
    try:
        n = UL.scan(c)
        n["pushed"] = UL.push_due(c)
        return n
    finally:
        c.close()


def W_(bk):
    r = q("SELECT state, bk1, link_by, kind1, money, rec_ans, collect_id, pushed_at, no_bk FROM lab_urine_wait WHERE bk0=?", bk)
    return dict(zip(("state", "bk1", "link_by", "kind1", "money", "rec_ans", "collect_id", "pushed_at", "no_bk"), r[0])) if r else None


def sett(k, v):
    f.execute("INSERT OR REPLACE INTO setting VALUES (?,?,NULL)", (k, v))
    f.commit()


MD = {}


def u01():
    """lab_door mounts S1643; the three pages wrapped"""
    UL = U()
    return lab_door.S1643_FAILED is None and set(UL.WRAPS) == {"s1306_dth", "s1282_samples", "s1284_desk"}, (lab_door.S1643_FAILED, UL.WRAPS)


def u02():
    """the first scan: pending for an indoor bill booking urine with no urine values; the kinds as booked"""
    MD["a"] = lm_md5()
    n = tick()
    MD["b"] = lm_md5()
    want = {"a0": "open", "b0": "open", "c0": "open", "d0": "open", "f0": "open", "h0": "open", "k0": "open", "m0": "open"}
    got = dict((k, (W_(B[k]) or {}).get("state")) for k in want)
    return got == want and n["new"] >= 8, (got, n)


def u03():
    """not pending: OPD, no urine booked, booked today with nothing entered yet, a bill older than the window, a later urine bill itself"""
    got = dict((k, W_(B[k])) for k in ("opd", "n0", "l0", "e_old", "f_other", "g1", "m1"))
    return all(v is None for v in got.values()), got


def u04():
    """a booking 9 days ago with no later urine: 'urine booked, not done'; one 9 days before its later urine is not linked (window 7)"""
    e, g0 = W_(B["e0"]), W_(B["g0"])
    return e and e["state"] == "not_done" and g0 and g0["state"] == "not_done" and g0["bk1"] is None, (e, g0)


def u05():
    """a later urine of the same day but EARLIER than the booking is not its urine"""
    m = W_(B["m0"])
    return m and m["state"] == "open" and m["bk1"] is None, m


def u06():
    """the reminder: once to each DTH login, for the pending 3+ days old (d0, 4 days); none for the younger ones"""
    p = [json.loads(x) for x in open(os.environ["LAB_PUSH_STUB"], encoding="utf-8")] if os.path.exists(os.environ["LAB_PUSH_STUB"]) else []
    users = sorted(x["user"] for x in p)
    return users == ["sandeep", "surendra"] and all("6104" in x["payload"]["body"] for x in p) and W_(B["d0"])["pushed_at"], (users, p[:1])


def u07():
    """a second tick pushes nothing again"""
    tick()
    p = open(os.environ["LAB_PUSH_STUB"], encoding="utf-8").read().splitlines()
    return len(p) == 2, len(p)


def u08():
    """the DTH staff's IPD tab: 'यूरिन बाकी' cards with the IPD, its Lab No. and date, the tap; the name escaped"""
    s, h = raw("sandeep", "/finance/lab/dth?t=ayushman")
    t = text(h)
    return (s == 200 and "यूरिन बाकी · 8" in t and "IPD 6101 · Ayushman" in t and "Lab No. 11 (%s)" % J.dm(iso(2)) in t and
            "upost({a:'taken'" in h and "<script>x</script>" not in h and "&lt;script&gt;x" in h and "4 दिन से" in t), (s, t[:600])


def u09():
    """the DTH OPD tab: one line pointing to the IPD tabs, no cards"""
    s, h = raw("sandeep", "/finance/lab/dth")
    t = text(h)
    return s == 200 and "यूरिन बाकी · 8 — IPD वाले टैब" in t and "upost({a:'taken'" not in h, (s, t[:400])


def u10():
    """the tap 'यूरिन सैंपल लिया': a DTH entry of that IPD today, its kind as the IPD's newest bill; a second tap makes no second entry"""
    rid = q("SELECT id FROM lab_urine_wait WHERE bk0=?", B["a0"])[0][0]
    s1, j1 = tap("sandeep", a="taken", id=rid)
    s2, j2 = tap("sandeep", a="taken", id=rid)
    rows = q("SELECT kind, ipd_no, state, staff, place FROM lab_collect WHERE ipd_no='6101'")
    w = W_(B["a0"])
    return (s1 == 200 and j1.get("ok") and s2 == 200 and j2.get("ok") and rows == [("dth_ayushman", "6101", "here", "sandeep", "DTH")]
            and w["collect_id"]), (s1, j1, s2, j2, rows, w)


def u11():
    """the tap joins today's DTH entry of that IPD when there is one (no second entry)"""
    WHO["user"] = "sandeep"
    r = cl.post("/finance/lab/c/api", json={"a": "dth_save", "kind": "dth_ipd", "ipd": "6109", "confirm": 1})
    rid = q("SELECT id FROM lab_urine_wait WHERE bk0=?", B["h0"])[0][0]
    s, j = tap("sandeep", a="taken", id=rid)
    rows = q("SELECT id FROM lab_collect WHERE ipd_no='6109'")
    return r.status_code == 200 and s == 200 and len(rows) == 1 and W_(B["h0"])["collect_id"] == rows[0][0], (r.get_json(), s, j, rows)


def u12():
    """after the tap: the card says taken, the DTH list's entry says '+ यूरिन (Lab No. 11'"""
    s, h = raw("sandeep", "/finance/lab/dth?t=ayushman")
    t = text(h)
    return s == 200 and "✓ लिया · भेजना है" in t and "+ यूरिन (Lab No. 11" in t, t[:900]


def u13():
    """reception's DTH tab: the same list (no tap); the 'रास्ते में' card reads '+ Lab No. 11 (date) का यूरिन'"""
    s, h = raw("shivani", "/finance/lab/r?k=dth&t=ayushman")
    t = text(h)
    return (s == 200 and "यूरिन बाकी · 8" in t and "+ Lab No. 11 (%s) का यूरिन" % J.dm(iso(2)) in t and "upost({a:'taken'" not in h), t[:900]


def u14():
    """reception's form asks for an IPD with a pending urine not tapped at DTH -- 6102 asked, 6101 (tapped) not"""
    s, h = raw("shivani", "/finance/lab/r?k=dth&t=ipd")
    m = re.search(r"var UQ=(\[.*?\]);", h)
    data = json.loads(m.group(1)) if m else []
    ipds = sorted(x["ipd"] for x in data)
    return s == 200 and "id='uq'" in h and "6102" in ipds and "6101" not in ipds and "6109" not in ipds, (s, ipds)


def u15():
    """reception's answers: 6102 yes, 6103 no; the question then not asked for them"""
    r2 = q("SELECT id FROM lab_urine_wait WHERE bk0=?", B["b0"])[0][0]
    r3 = q("SELECT id FROM lab_urine_wait WHERE bk0=?", B["c0"])[0][0]
    s1, j1 = tap("shivani", a="rec", id=r2, ans="yes")
    s2, j2 = tap("shivani", a="rec", id=r3, ans="no")
    s, h = raw("shivani", "/finance/lab/r?k=dth&t=ipd")
    m = re.search(r"var UQ=(\[.*?\]);", h)
    ipds = sorted(x["ipd"] for x in (json.loads(m.group(1)) if m else []))
    return (s1 == 200 and j1.get("ok") and s2 == 200 and j2.get("ok") and W_(B["b0"])["rec_ans"] == "yes" and W_(B["c0"])["rec_ans"] == "no"
            and "6102" not in ipds and "6103" not in ipds), (j1, j2, ipds)


def u16():
    """who may: reception cannot tap 'taken'; the DTH staff cannot link; staff cannot open the English page; Dr Bhawna and he can"""
    rid = q("SELECT id FROM lab_urine_wait WHERE bk0=?", B["c0"])[0][0]
    a = tap("shivani", a="taken", id=rid)[0]
    b = tap("sandeep", a="close", id=rid)[0]
    c = tap("sandeep", a="rec", id=rid, ans="yes")[0]
    d = raw("shivani", "/finance/lab/urine")[0]
    e = raw("bhawna", "/finance/lab/urine")[0]
    g = raw("manoj", "/finance/lab/urine")[0]
    return (a, b, c, d, e, g) == (403, 403, 403, 403, 200, 200), (a, b, c, d, e, g)


def u17():
    """Dr Bhawna's desk: one line -- waiting 3+ days, not done, the way to the page"""
    s, h = raw("bhawna", "/finance/lab/desk")
    t = text(h)
    return s == 200 and "Urine (DTH indoor, done on a later Lab No.)" in t and "1 waiting 3+ days" in t and "2 not done" in t and \
        "/finance/lab/urine" in h, (s, t[:500])


def u18():
    """the later bills come: the urine of the later Lab No. linked to the booking-day bill -- by the IPD across a kind change (Ayushman -> TPA),
    by DTH's tap; reception's yes; Rs 0 'ok'; a later bill charging the urine again 'twice'"""
    B["a1"] = bill(0, "09:30", 7, "MADE UP KUSUMA", (CRE,) + URI, "DTH CASHLESS TPA", 0, "6101", done=URI)
    B["b1"] = bill(0, "10:00", 8, "MADE UP RAMVATI", (CRE,) + URI, "DTH", 350, "6102", done=URI)
    B["c1"] = bill(0, "10:10", 9, "MADE UP OMVATI", (CRE,) + URI, "DTH", 200, "6103", done=URI)
    B["f1"] = bill(0, "10:20", 10, "MADE UP BHAGWATI", (CRE,) + URI, "DTH AYUSHMAN", 380, "6106", done=URI)
    MD["c"] = lm_md5()
    tick()
    MD["d"] = lm_md5()
    a, b, f1 = W_(B["a0"]), W_(B["b0"]), W_(B["f0"])
    return (a["state"] == "linked" and a["bk1"] == B["a1"] and a["kind1"] == "TPA" and a["link_by"] == "dth" and a["money"] == "ok"
            and b["state"] == "linked" and b["bk1"] == B["b1"] and b["link_by"] == "reception" and b["money"] == "twice"
            and f1["state"] == "linked" and f1["money"] == "check" and W_(B["a1"]) is None and W_(B["b1"]) is None), (a, b, f1)


def u19():
    """reception said 'not this urine' for 6103 today: its later Lab No. is not linked by itself; the page lists it to check"""
    c = W_(B["c0"])
    s, h = raw("bhawna", "/finance/lab/urine")
    t = text(h)
    return c["state"] == "open" and c["bk1"] is None and "To check · 1" in t and "{a:'link'" in h, (c, t[:800])


def u20():
    """Dr Bhawna links it from her page: linked by her"""
    rid = q("SELECT id FROM lab_urine_wait WHERE bk0=?", B["c0"])[0][0]
    s, j = tap("bhawna", a="link", id=rid, bk=B["c1"])
    c = W_(B["c0"])
    bad = tap("bhawna", a="link", id=q("SELECT id FROM lab_urine_wait WHERE bk0=?", B["m0"])[0][0], bk=B["c1"])
    return s == 200 and j.get("ok") and c["state"] == "linked" and c["link_by"] == "bhawna" and bad[0] == 400, (s, j, c, bad)


def u21():
    """the page: done on a later Lab No. with the money words; charged twice said plainly; the patient's name escaped"""
    s, h = raw("manoj", "/finance/lab/urine")
    t = text(h)
    return (s == 200 and "Done on a later Lab No. (14 days) · 4" in t and "charged twice — correct in Labmate" in t and "Rs 350" in t
            and "<script>x</script>" not in h and "Urine booked, not done · 2" in t), t[:1200]


def u22():
    """the desk line now counts 'may be charged twice'"""
    s, h = raw("bhawna", "/finance/lab/desk")
    t = text(h)
    return s == 200 and "1 may be charged twice" in t, t[:400]


def u23():
    """'Not this' on a wrong link: the pending is open again and that Lab No. is never linked to it again"""
    rid = q("SELECT id FROM lab_urine_wait WHERE bk0=?", B["a0"])[0][0]
    s, j = tap("bhawna", a="unlink", id=rid)
    tick()
    a = W_(B["a0"])
    return s == 200 and j.get("ok") and a["state"] == "open" and a["bk1"] is None and B["a1"] in (a["no_bk"] or ""), (s, j, a)


def u24():
    """values come on the booking-day bill itself: closed as done on the same bill"""
    results(B["h0"], URI)
    tick()
    return W_(B["h0"])["state"] == "same", W_(B["h0"])


def u25():
    """the booking-day bill cancelled in Labmate: the pending goes"""
    c = sqlite3.connect(os.environ["LAB_DB"])
    c.execute("UPDATE bills SET cancelled=1 WHERE refno=?", (B["k0"].split("|")[1],))
    c.commit()
    c.close()
    tick()
    return W_(B["k0"])["state"] == "off", W_(B["k0"])


def u26():
    """a later bill booking urine that is not yet done still links (the urine of the later Lab No.); the later bill is no pending of its own"""
    B["m2"] = bill(0, "14:00", 23, "MADE UP MEERA", (UA,) + URI, "DTH AYUSHMAN", 0, "6112", done=(UA,))
    tick()
    m = W_(B["m0"])
    return m["state"] == "linked" and m["bk1"] == B["m2"] and W_(B["m2"]) is None, (m, W_(B["m2"]))


def u27():
    """Labmate's tables are never written by the scan, the taps or the pages"""
    return MD["a"] == MD["b"] and MD["c"] == MD["d"], MD


def u28():
    """the switch off (lab.urine.on = 0): the staff pages as before, the tick does nothing"""
    sett("lab.urine.on", "0")
    try:
        s, h = raw("sandeep", "/finance/lab/dth?t=ayushman")
        s2, h2 = raw("shivani", "/finance/lab/r?k=dth&t=ipd")
        s3, h3 = raw("bhawna", "/finance/lab/desk")
        UL = U()
        before = q("SELECT * FROM lab_urine_wait ORDER BY id")
        rc = UL.tick()
        after = q("SELECT * FROM lab_urine_wait ORDER BY id")
        return (s == 200 and "यूरिन बाकी" not in h and "var UQ=" not in h2 and "Urine (DTH indoor" not in h3 and rc == 0 and before == after), \
            (s, s2, s3)
    finally:
        sett("lab.urine.on", "1")


def u29():
    """the cron's way: 'python3 lab_urine_later.py tick' prints its counts; URINE_OFF stops it"""
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([TO, LIVE]))
    prog = ("import sys;sys.argv=['x','tick'];sys.path[:0]=%r;import types;fa=types.ModuleType('finance_app');"
            "fa.current_user=lambda:{};sys.modules['finance_app']=fa;import lab_urine_later as UL;sys.exit(UL.main(sys.argv))" % ([TO, LIVE],))
    a = subprocess.run([sys.executable, "-B", "-c", prog], env=env, capture_output=True, text=True, timeout=120)
    open(os.path.join(TMP, "_off", "URINE_OFF"), "w").close()
    b = subprocess.run([sys.executable, "-B", "-c", prog], env=env, capture_output=True, text=True, timeout=120)
    os.remove(os.path.join(TMP, "_off", "URINE_OFF"))
    sett("lab.urine.on", "0")
    try:
        d = subprocess.run([sys.executable, "-B", "-c", prog], env=env, capture_output=True, text=True, timeout=120)
    finally:
        sett("lab.urine.on", "1")
    return (a.returncode == 0 and a.stdout.startswith("TICK ") and "linked" in a.stdout and b.returncode == 0 and "TICK off (URINE_OFF)" in b.stdout
            and d.returncode == 0 and "TICK off (lab.urine.on)" in d.stdout), (a.returncode, a.stdout[-300:], a.stderr[-600:], b.stdout, d.stdout)


def u30():
    """the lab's other pages answer as before (reception, DTH reports, pending, desk, his check)"""
    out = {}
    for u, p in (("shivani", "/finance/lab/r"), ("sandeep", "/finance/lab/dth?v=r"), ("ranjit", "/finance/lab/pending"), ("bhawna", "/finance/lab/desk"),
                 ("manoj", "/finance/lab/check")):
        s, h = raw(u, p)
        out[p] = (s, "Traceback" in h)
    return all(v == (200, False) for v in out.values()), out


for nm_, fn_ in (("U01", u01), ("U02", u02), ("U03", u03), ("U04", u04), ("U05", u05), ("U06", u06), ("U07", u07), ("U08", u08), ("U09", u09),
                 ("U10", u10), ("U11", u11), ("U12", u12), ("U13", u13), ("U14", u14), ("U15", u15), ("U16", u16), ("U17", u17), ("U18", u18),
                 ("U19", u19), ("U20", u20), ("U21", u21), ("U22", u22), ("U23", u23), ("U24", u24), ("U25", u25), ("U26", u26), ("U27", u27),
                 ("U28", u28), ("U29", u29), ("U30", u30)):
    safe(nm_, fn_)

print("WALK %d/%d" % (sum(RES), len(RES)))
