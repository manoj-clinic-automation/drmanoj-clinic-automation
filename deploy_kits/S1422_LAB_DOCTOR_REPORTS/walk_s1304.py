#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1304.py (S1408 edition: the new screens' words) -- install 2 of the NK lab journey (S1304 home collection . S1305 centre staff . S1306 DTH staff; NK
Pathology, session 701). Walks the kit's lab_door.py + lab_collect.py through the real Flask mount (lab_door.init) on
a MADE-UP lab.db (Labmate's bills in the live shape: group headers, subgroups and members on bill_tests -- F-2157 --
req_no, ipd_no, company) and a made-up finance.db (settings only). No server file, no real data; every phone number
is built at run time (the number gate). Labmate's tables proven unchanged.
  python3 walk_s1304.py <the kit's to/ folder> <the folder with the other live lab_*.py>   -> 'WALK n/m' last."""
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

TO = os.path.abspath(sys.argv[1])
LIVE = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else TO
TMP = tempfile.mkdtemp(prefix="w1304_")
os.environ["LAB_HOME"] = TMP
os.environ["LAB_DB"] = os.path.join(TMP, "lab.db")
os.environ["LAB_KEYS"] = os.path.join(TMP, "none.txt")
os.environ["FIN_DB"] = os.path.join(TMP, "finance.db")
os.environ["LAB_MASTERS_SRC"] = os.path.join(TMP, "masters_sources.json")
sys.path.insert(0, LIVE)
sys.path.insert(0, TO)
RES = []


def check(name, ok, why=""):
    RES.append(bool(ok))
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:400]))


def safe(name, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    check(name, ok, why)


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
NOW = dt.datetime.now(IST)
TODAY = NOW.date().isoformat()
PH = "9" + "8" + "7" * 4 + "4412"                     # a made-up mobile, built at run time (the number gate)

f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [("darpan.owners", "manoj"), ("lab.masters.logins", "bhawna"),
                                                       ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit")])
f.commit()
WHO = {"user": ""}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
sys.modules["finance_app"] = fa


def setv(k, v):
    if v is None:
        f.execute("DELETE FROM setting WHERE key=?", (k,))
    else:
        f.execute("INSERT OR REPLACE INTO setting VALUES (?,?,NULL)", (k, v))
    f.commit()


L = sqlite3.connect(os.environ["LAB_DB"])
L.executescript("""
CREATE TABLE bills (source TEXT, refno TEXT, bill_date TEXT, fy TEXT, srlno TEXT, name TEXT, age TEXT, sex TEXT,
 company TEXT, refby TEXT, p_charge REAL, disc REAL, net REAL, receipt REAL, bal REAL, oth_refno TEXT, ipd_no TEXT,
 cancelled INTEGER, type TEXT, raw TEXT, asof TEXT, copy TEXT, first_copy TEXT, req_no TEXT, clinic_id TEXT,
 PRIMARY KEY (source, refno));
CREATE TABLE bill_tests (source TEXT, refno TEXT, code TEXT, reported TEXT, asof TEXT, PRIMARY KEY (source, refno, code));
CREATE TABLE lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));
CREATE TABLE lm_master_meta (k TEXT PRIMARY KEY, v TEXT);
""")
T = [("G01", "S01", "T02", "HAEMOGLOBIN", "100", "1", "0"), ("G00", "S01", "T09", "COMPLETE HAEMOGRAM", "550", "", "0"),
     ("G01", "S05", "T01", "Neutrophil", "0", "", "0"), ("G02", "S01", "T10", "SERUM CREATININE", "200", "32", "0")]
for i, (g, s, t, d, ch, bk, rd) in enumerate(T):
    L.execute("INSERT INTO lm_master VALUES ('TEST', ?, ?)", (i, json.dumps(
        {"Group": g, "subgroup": s, "Tgrpcod": t, "Desc": d, "Charge": ch, "Reptday": rd, "booked_code": bk,
         "TestNotInUse": "False"})))
L.execute("INSERT INTO lm_master VALUES ('subgroup', 9, ?)", (json.dumps({"Group": "G01", "Tgrpcod": "S05", "Desc": "DLC",
                                                                         "Charge": "0"}),))
L.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", TODAY + " 05:00:00"), ("copy", "labpc_made_up.zip")])
N = [0]


def bill(srl, name, req=None, ipd=None, company="", codes=("G00", "G00S01T09", "G01S01T02", "G01S05", "G01S05T01")):
    N[0] += 1
    ref = "r%d" % N[0]
    L.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, net, receipt, bal, ipd_no, cancelled,"
              " req_no) VALUES ('labpc', ?, ?, ?, ?, ?, 550, 550, 0, ?, 0, ?)",
              (ref, TODAY + " 07:%02d:00" % N[0], str(srl), name, company, ipd, req))
    for cd in codes:                                    # Labmate's group header, the profile, a test, a subgroup, a member
        L.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc', ?, ?)", (ref, cd))
    L.commit()
    return ref


bill(1, "OLD ONE")
L.commit()
L.close()


def lm_md5():
    c = sqlite3.connect(os.environ["LAB_DB"])
    h = hashlib.md5()
    for t in ("bills", "bill_tests", "lm_master", "lm_master_meta"):
        for r in c.execute("SELECT * FROM %s ORDER BY 1,2" % t):
            h.update(repr(r).encode())
    c.close()
    return h.hexdigest()


from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_journey as J                                                   # noqa: E402
import lab_journey_web as WEB                                             # noqa: E402

app = Flask("w1304")
lab_door.init(app, lambda: f)
cl = app.test_client()
LC = sys.modules.get("lab_collect")
CAPI = "/finance/lab/c/api"


def as_(u):
    WHO["user"] = u


def get(p):
    r = cl.get(p)
    return r.status_code, r.get_data(as_text=True)


def post(url, body):
    r = cl.post(url, data=json.dumps(body), content_type="application/json")
    try:
        return r.status_code, r.get_json() or {}
    except Exception:                                                      # noqa: BLE001
        return r.status_code, {}


def cp(body):
    return post(CAPI, body)


def wp(body):
    return post(WEB.API, body)


def lc(q, a=()):
    c = sqlite3.connect(os.environ["LAB_DB"])
    try:
        return c.execute(q, a).fetchall()
    finally:
        c.close()


ST = {"m0": lm_md5()}

# ---- C1 the doors exist and are closed to an unsigned caller
def c1():
    as_("")
    codes = [get(p)[0] for p in ("/finance/lab/c", "/finance/lab/dth", "/finance/lab/r/home")]
    return codes == [403, 403, 403] and LC is not None, "codes %s, module %s, S1304_FAILED %s" % (
        codes, LC is not None, getattr(lab_door, "S1304_FAILED", "absent"))


safe("C1", c1)


# ---- C2 the switch OFF: staff closed; the owner's preview and the picker; reception's page untouched
def c2():
    setv("lab.journey.on", "1")
    as_("vikky")
    a = get("/finance/lab/c")[0]
    as_("sandeep")
    b = get("/finance/lab/dth")[0]
    as_("manoj")
    s, h = get("/finance/lab/c")
    as_("shivani")
    s2, h2 = get("/finance/lab/r")
    ok = (a == 403 and b == 403 and s == 200 and "Preview" in h and "?as=vikky" in h and "?as=alisha" in h
          and s2 == 200 and "/finance/lab/r/home" not in h2 and "रास्ते में" not in h2)
    return ok, "staff %s/%s owner %s picker %s rec %s home-tab %s" % (a, b, s, "?as=vikky" in h, s2,
                                                                      "/finance/lab/r/home" in h2)


safe("C2", c2)
setv("lab.collect.on", "1")


# ---- C3 a centre's staff: the four tabs; every centre (his word 06:11); a collector who is not a centre's staff
def c3():
    as_("vikky")
    s, h = get("/finance/lab/c")
    as_("shavez")
    s2, h2 = get("/finance/lab/c")
    ok = (s == 200 and all(x in h for x in ("सैंपल", "रिपोर्ट", "हिसाब", "Home", "Dr Bhatia", "Dr Mehta", "Dr Anju",
                                            "Dr Renuka"))
          and s2 == 200 and "सैंपल लिया — Save" not in h2 and "Home" in h2)
    return ok, "vikky %s shavez %s" % (s, s2)


safe("C3", c3)


# ---- C4 the centre's sample: saved; a slip twice refused; a slip outside the centres refused; a non-centre refused
def c4():
    as_("vikky")
    a = cp({"a": "centre_save", "slip": "7917", "cash": "400", "upi": "", "bal": "", "urgent": 1})
    b = cp({"a": "centre_save", "slip": "7917", "cash": "400"})
    d = cp({"a": "centre_save", "slip": "8250", "cash": "100"})
    as_("shavez")
    e = cp({"a": "centre_save", "slip": "7918", "cash": "100"})
    r = lc("SELECT state, place, cash, urgent, staff FROM lab_collect WHERE slip_no='7917'")
    ok = (a[1].get("ok") and not b[1].get("ok") and not d[1].get("ok") and not e[1].get("ok")
          and r == [("here", "Dr Mehta", 400.0, 1, "vikky")])
    return ok, "%s %s %s %s %s" % (a, b, d, e, r)


safe("C4", c4)


# ---- C5 reception: "रास्ते में" with the tap; the Home tab
def c5():
    as_("shivani")
    s, h = get("/finance/lab/r")
    pid = lc("SELECT id FROM lab_collect WHERE slip_no='7917'")[0][0]
    ST["pe1"] = pid
    ok = s == 200 and "रास्ते में · 1" in h and ("?pe=%d" % pid) in h and "/finance/lab/r/home" in h
    return ok, "status %s, section %s" % (s, "रास्ते में" in h)


safe("C5", c5)


# ---- C6 the tap fills the card: slip, cash, Urgent, the save carries pe
def c6():
    as_("shivani")
    s, h = get("/finance/lab/r?pe=%d" % ST["pe1"])
    ok = (s == 200 and "id='slip' inputmode='numeric' value='7917'" in h and "id='cash' inputmode='numeric' value='400'"
          in h and "id='urg' checked" in h and "{a:'save',pe:%d," % ST["pe1"] in h)
    return ok, "status %s" % s


safe("C6", c6)


# ---- C7 the save links the entry to its sample; the event; the same tap twice refused
def c7():
    as_("shivani")
    a = wp({"a": "save", "pe": ST["pe1"], "kind": "lab", "day": TODAY, "lab": "12", "slip": "7917", "cash": "400",
            "upi": "", "balance": "", "urgent": 1})
    sid = a[1].get("id")
    ST["sid1"] = sid
    r = lc("SELECT state, sample_id, arrived_by FROM lab_collect WHERE id=?", (ST["pe1"],))
    ev = lc("SELECT COUNT(*) FROM lab_event WHERE kind='pre_entry' AND sample_id=?", (sid,))[0][0]
    b = wp({"a": "save", "pe": ST["pe1"], "kind": "lab", "day": TODAY, "lab": "13", "slip": "7919", "cash": "1"})
    ok = a[1].get("ok") and r == [("arrived", sid, "shivani")] and ev == 1 and not b[1].get("ok")
    return ok, "%s %s ev %s second %s" % (a, r, ev, b)


safe("C7", c7)


# ---- C8 the centre's row now says where it is at NK
def c8():
    as_("vikky")
    s, h = get("/finance/lab/c?t=s")
    return s == 200 and "NK पर Lab No. 12" in h, "status %s" % s


safe("C8", c8)


# ---- C9 reception saves without the tap: the same slip links by itself
def c9():
    as_("ranjit")
    a = cp({"a": "centre_save", "slip": "7520", "cash": "", "upi": "300", "bal": "200"})
    as_("alisha")
    b = wp({"a": "save", "kind": "lab", "day": TODAY, "lab": "14", "slip": "7520", "cash": "", "upi": "300",
            "balance": "200"})
    ST["sid2"] = b[1].get("id")
    r = lc("SELECT state, sample_id FROM lab_collect WHERE slip_no='7520'")
    return a[1].get("ok") and b[1].get("ok") and r == [("arrived", ST["sid2"])], "%s %s %s" % (a, b, r)


safe("C9", c9)


# ---- C10 DTH: OPD and Ayushman entries (the IPD warning, then Save again), the batch with Sandeep; reception's DTH tap
def c10():
    as_("sandeep")
    s, h = get("/finance/lab/dth")
    a = cp({"a": "dth_save", "kind": "dth_opd", "slip": "7745", "receipt": "12"})
    b = cp({"a": "dth_save", "kind": "dth_ayushman", "ipd": "5021"})
    b2 = b
    if b[1].get("warn"):
        b2 = cp({"a": "dth_save", "kind": "dth_ayushman", "ipd": "5021", "confirm": 1})
    x = cp({"a": "dth_save", "kind": "dth_opd", "slip": "8250"})
    ids = [r[0] for r in lc("SELECT id FROM lab_collect WHERE kind LIKE 'dth_%' ORDER BY id")]
    ST["dth"] = ids
    n = cp({"a": "dth_send", "ids": ids, "to": "Sandeep"})
    st = lc("SELECT state, sent_with FROM lab_collect WHERE kind LIKE 'dth_%' ORDER BY id")
    as_("surendra")
    s3 = get("/finance/lab/dth")[0]
    as_("shivani")
    s2, h2 = get("/finance/lab/r?k=dth")
    ok = (s == 200 and a[1].get("ok") and b2[1].get("ok") and not x[1].get("ok") and n[1].get("n") == 2 and
          st == [("sent", "Sandeep"), ("sent", "Sandeep")] and s3 == 200 and "रास्ते में · 2" in h2 and
          "t=ayushman&pe=%d" % ids[1] in h2 and "t=opd&pe=%d" % ids[0] in h2)
    return ok, "%s %s %s %s %s %s %s" % (s, a, b2, x, n, st, s3)


safe("C10", c10)


# ---- C11 Labmate-led: a DTH entry links to Labmate's bill by itself (no reception entry) and shows its Lab No.
def c11():
    as_("surendra")
    a = cp({"a": "dth_save", "kind": "dth_tpa", "ipd": "5030", "confirm": 1})
    lab = sqlite3.connect(os.environ["LAB_DB"])
    lab.close()
    L2 = sqlite3.connect(os.environ["LAB_DB"])
    N[0] += 1
    L2.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, net, receipt, bal, ipd_no, cancelled)"
               " VALUES ('labpc', 'rx1', ?, '21', 'MADE UP TPA', 'TPA CASHLESS', 550, 0, 550, '5030', 0)",
               (TODAY + " 08:10:00",))
    L2.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc','rx1','G01S01T02')")
    L2.commit()
    L2.close()
    ST["m0"] = lm_md5()                                    # the walk's own made-up bill; from here nothing may change
    s, h = get("/finance/lab/dth")
    r = lc("SELECT state, bkey, arrived_by FROM lab_collect WHERE ipd_no='5030'")
    ok = a[1].get("ok") and r == [("arrived", "labpc|rx1", "labmate")] and "NK पर Lab No. 21" in h
    return ok, "%s %s %s" % (a, r, s)


safe("C11", c11)


# ---- C12 home: a booking (as the Estimate stores it) allotted on the Home tab; the collector's card
def c12():
    c = sqlite3.connect(os.environ["LAB_DB"])
    c.execute(WEB.BOOK_SCHEMA)
    c.execute("INSERT INTO lab_booking (day, slot, name, mobile, address, time_text, items, total, discount, amount,"
              " fasting, who, at, state) VALUES (?, 'home', 'Mrs Made Up', ?, '12, Rampur Garden', '7:30', ?, 2950, 0,"
              " 2950, 1, 'shivani', ?, 'open')", (TODAY, PH, json.dumps([{"c": "P1", "n": "Screen 4", "r": 2950,
                                                                           "k": "package"}]), TODAY + " 06:00:00"))
    ST["bid"] = c.execute("SELECT last_insert_rowid()").fetchone()[0]
    c.commit()
    c.close()
    as_("shivani")
    s, h = get("/finance/lab/r/home")
    a = cp({"a": "allot", "bid": ST["bid"], "to": "ranjit"})
    as_("vikky")
    x = cp({"a": "allot", "bid": ST["bid"], "to": "vikky"})
    as_("ranjit")
    s2, h2 = get("/finance/lab/c?t=home")
    ok = (s == 200 and "Mrs Made Up" in h and "Screen 4" in h and a[1].get("ok") and not x[1].get("ok") and
          s2 == 200 and "98XXXX4412" in h2 and ("tel:%s" % PH) in h2 and PH not in h2.replace("tel:%s" % PH, "")
          and "google.com/maps" in h2 and "देख लिया — करूँगा" in h2 and "खाली पेट" in h2)
    return ok, "%s %s %s %s" % (s, a, x, s2)


safe("C12", c12)


# ---- C13 seen, then collected: the total checked (warn, then Save again); a tap made offline keeps the phone's time
def c13():
    rid = lc("SELECT id FROM lab_collect WHERE booking_id=?", (ST["bid"],))[0][0]
    as_("vikky")
    no = cp({"a": "seen", "id": rid})
    as_("ranjit")
    a = cp({"a": "seen", "id": rid, "q": 1})
    tc = (NOW - dt.timedelta(minutes=40)).strftime("%Y-%m-%d %H:%M")
    w = cp({"a": "taken", "id": rid, "q": 1, "tc": tc, "cash": "2000", "upi": "500", "bal": ""})
    b = cp({"a": "taken", "id": rid, "q": 1, "tc": tc, "cash": "2000", "upi": "500", "bal": "", "confirm": 1})
    r = lc("SELECT state, taken_at, taken_offline, cash, upi, seen_at IS NOT NULL FROM lab_collect WHERE id=?", (rid,))
    ok = (not no[1].get("ok") and a[1].get("ok") and w[1].get("warn") and b[1].get("ok") and
          r == [("taken", tc + ":00", 1, 2000.0, 500.0, 1)])
    return ok, "%s %s %s %s %s" % (no, a, w, b, r)


safe("C13", c13)


# ---- C14 the booking arrives: Samples shows the collector's line; the card filled with his payment; Save links it
def c14():
    as_("shivani")
    s, h = get("/finance/lab/r")
    s2, h2 = get("/finance/lab/r?bk=%d" % ST["bid"])
    a = wp({"a": "save", "bk": ST["bid"], "kind": "lab", "day": TODAY, "lab": "15", "slip": "8251", "cash": "2000",
            "upi": "500", "balance": ""})
    r = lc("SELECT state, sample_id FROM lab_collect WHERE booking_id=?", (ST["bid"],))
    ok = (s == 200 and "Home · Ranjit" in h and s2 == 200 and "id='cash' inputmode='numeric' value='2000'" in h2 and
          "id='upi' inputmode='numeric' value='500'" in h2 and a[1].get("ok") and r == [("arrived", a[1].get("id"))])
    return ok, "%s %s %s %s" % (s, s2, a, r)


safe("C14", c14)


# ---- C15 a home job not allotted by its time: reception + Dr Bhawna told once; the desk's and the check's line
def c15():
    c = sqlite3.connect(os.environ["LAB_DB"])
    c.execute("INSERT INTO lab_booking (day, slot, name, mobile, address, time_text, items, total, discount, amount,"
              " fasting, who, at, state) VALUES (?, 'home', 'Mr Late', NULL, 'Civil Lines', '00:01', '[]', 500, 0, 500, 0,"
              " 'alisha', ?, 'open')", (TODAY, TODAY + " 00:00:00"))
    late = c.execute("SELECT last_insert_rowid()").fetchone()[0]
    c.commit()
    c.close()
    as_("bhawna")
    s, h = get("/finance/lab/desk")
    as_("manoj")
    s2, h2 = get("/finance/lab/check")
    al = lc("SELECT to_whom FROM lab_alert WHERE akey LIKE ? ORDER BY to_whom", ("home|%d|allot|%%" % late,))
    as_("bhawna")
    _s3, h3 = get("/finance/lab/alerts")
    al2 = lc("SELECT COUNT(*) FROM lab_alert WHERE akey LIKE ?", ("home|%d|%%" % late,))[0][0]
    ok = (s == 200 and "Home collections · 1" in h and "not allotted yet" in h3 and s2 == 200 and
          "Home collections · 1" in h2 and al == [("bhawna",), ("reception",)] and al2 == 2)
    return ok, "%s %s %s %s | %s | %s | %s" % (s, s2, al, al2, re.findall(r"Home collections[^<]*", h), "not allotted yet" in h, re.findall(r"Home collections[^<]*", h2))


safe("C15", c15)


# ---- C16 reports: reception hands the centre's report to Vikki with a balance -> his रिपोर्ट + हिसाब; "दी" recorded
def c16():
    as_("alisha")
    a = wp({"a": "handover", "sid": ST["sid2"], "to": "Vikki", "time": "14:21"})
    as_("vikky")
    s, h = get("/finance/lab/c?t=r")
    s2, h2 = get("/finance/lab/c?t=h")
    g = cp({"a": "gave", "sid": ST["sid2"], "to": "patient"})
    ev = lc("SELECT value FROM lab_event WHERE kind='staff_gave' AND sample_id=?", (ST["sid2"],))
    s3, h3 = get("/finance/lab/c?t=r")
    ok = (a[1].get("ok") and s == 200 and "रिपोर्ट Vikki लाया 14:21" in h and "Balance ₹200 लेना है" in h and
          s2 == 200 and "₹200" in h2 and g[1].get("ok") and len(ev) == 1 and json.loads(ev[0][0])["to"] == "patient"
          and "मरीज़ को दी" in h3)
    return ok, "%s %s %s %s %s" % (a, s, s2, g, ev)


safe("C16", c16)


# ---- C17 DTH reports: the OPD entry arrives at NK, its report goes with Sandeep -> "वार्ड को दी" on the DTH app
def c17():
    as_("shivani")
    a = wp({"a": "save", "pe": ST["dth"][0], "kind": "dth_opd", "day": TODAY, "lab": "16", "slip": "7745",
            "receipt": "12"})
    sid = a[1].get("id")
    b = wp({"a": "handover", "sid": sid, "to": "Sandeep", "time": "13:10"})
    as_("surendra")
    s, h = get("/finance/lab/dth?v=r")
    g = cp({"a": "gave", "sid": sid, "to": "ward"})
    s2, h2 = get("/finance/lab/dth?v=r")
    ok = (a[1].get("ok") and b[1].get("ok") and s == 200 and "रिपोर्ट Sandeep लाया 13:10" in h and "वार्ड को दी</button>"
          in h and g[1].get("ok") and "वार्ड को दी" in h2 and "दी ✓" in h2)
    return ok, "%s %s %s %s" % (a, b, s, g)


safe("C17", c17)


# ---- C18 who may: a collector cannot take another's job; a non-DTH login cannot save DTH; staff cannot allot
def c18():
    as_("shavez")
    a = cp({"a": "dth_save", "kind": "dth_opd", "slip": "7746"})
    as_("ranjit")
    b = cp({"a": "allot", "bid": ST["bid"], "to": "ranjit"})
    as_("alisha")
    d = cp({"a": "cancel", "id": ST["dth"][1]})
    return (a[0] == 403 and b[0] == 403 and not d[1].get("ok")), "%s %s %s" % (a, b, d)


safe("C18", c18)


# ---- C19 the switch OFF again: staff closed, reception's page without this install's lines
def c19():
    setv("lab.collect.on", None)
    as_("vikky")
    a = get("/finance/lab/c")[0]
    as_("shivani")
    s, h = get("/finance/lab/r")
    setv("lab.collect.on", "1")
    return (a == 403 and s == 200 and "रास्ते में" not in h and "/finance/lab/r/home" not in h and "Home ·" not in h), \
        "%s %s" % (a, s)


safe("C19", c19)


# ---- C22 the Lab tile: a collector to his app, the DTH staff to theirs, reception as before; Surendra sees both
def c22():
    out = []
    for u in ("vikky", "sandeep", "shivani"):
        as_(u)
        r = cl.get("/finance/lab/subah")
        out.append((r.status_code, r.headers.get("Location", "")))
    as_("ranjit")                                      # a lab staff login who also collects
    s4, h4 = get("/finance/lab/subah")
    as_("surendra")
    s, h = get("/finance/lab/c")
    ok = (s4 == 200 and "<a href='/finance/lab/c'>Home / सेंटर</a>" in h4 and out[0] == (302, "/finance/lab/c") and out[1] == (302, "/finance/lab/dth") and
          out[2][1] != "/finance/lab/c" and out[2][1] != "/finance/lab/dth" and s == 200 and "href='/finance/lab/dth'" in h)
    return ok, "%s %s" % (out, s)


safe("C22", c22)


# ---- C20 the page script parses (node when there is one; else brackets and the functions)
def c20():
    src = LC.CJS
    nj = shutil.which("node") or shutil.which("nodejs")
    if not nj:
        bare = re.sub(r"'[^'\\]*'|\"[^\"\\]*\"", "''", src)
        ok = (all(bare.count(a) == bare.count(b) for a, b in (("(", ")"), ("{", "}"), ("[", "]"))) and
              all(x in src for x in ("function cpost(b,el)", "function flush()", "function arm(el,fn)")))
        print("      (no node here -- C20 reads the script: brackets balanced, the functions there)")
        return ok, "brackets or functions"
    p = subprocess.run([nj, "-e", "new Function(require('fs').readFileSync(0,'utf8'))"], input=src, text=True,
                       capture_output=True, timeout=30)
    return p.returncode == 0, p.stderr[-300:]


safe("C20", c20)

# ---- C21 Labmate's tables never written
safe("C21", lambda: (lm_md5() == ST["m0"], "Labmate's tables changed"))

print("WALK %d/%d" % (sum(RES), len(RES)))
if os.environ.get("W1304_KEEP"):
    print("KEPT %s" % TMP)
else:
    shutil.rmtree(TMP, ignore_errors=True)
