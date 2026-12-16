#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""(S1348 edition, 15-Dec-2026: R7 -- the module list grows, version >= 4.)
walk_s1345.py -- S1345_LAB_RECEPTION_CARD (NK Pathology, session 708, 15-Dec-2026) on S1343's harness: S1343's T1-T9
(T8: version >= 3) + R1-R9 the reception card door and the module list v4. Was: walk_s1336.py -- S1336_LAB_BALANCE_BACKLOG (on S1334's harness); was: S1334_LAB_BALANCE_LEDGER (NK Pathology, session 705, 14-Dec-2026): the balance ledger through the
real Flask mount (lab_door.init) on a MADE-UP lab.db and finance.db (S1330's harness). B1 the ledger's rows (1 NKP
only; DTH, the bulk, a paid bill and a bill older than the window never) . B2 who opens what . B3 the reports card .
B4 hand-over to the patient BLOCKED . B5 to a centre's staff allowed (the balance sits on him) . B6 released on a
doctor's word (named, told) . B7 taken at reception . B8 staff money per patient . B9 Let go (both doctors only) .
B10 her tile's balance line . B11 the tab . B12 over-take refused . B13 the counter's cash at hand-over . B14 Labmate's
tables untouched. No server file, no real data.
  python3 walk_s1334.py <the kit's to/ folder> <the folder with the other live lab_*.py>   -> 'WALK n/m' last."""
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
TMP = tempfile.mkdtemp(prefix="w1350_")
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
     ("G01", "S05", "T01", "Neutrophil", "0", "", "0"), ("G02", "S01", "T10", "SERUM CREATININE", "200", "32", "0"),
     ("G03", "S01", "T11", "URINE CULTURE", "400", "", "3"), ("G04", "S01", "T12", "FNAC", "800", "", "0")]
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

app = Flask("w1343")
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



# ================================================================================= S1334: the balance ledger
L2 = sqlite3.connect(os.environ["LAB_DB"])
L2.executescript("""
CREATE TABLE IF NOT EXISTS lm_report (source TEXT, refno TEXT, printed TEXT, first_print TEXT, last_reprint TEXT,
  reporting TEXT, promised TEXT, login TEXT, pc TEXT, asof TEXT, copy TEXT, PRIMARY KEY (source, refno));
""")
L2.commit()
L2.close()
L = sqlite3.connect(os.environ["LAB_DB"])


def day_ago(n):
    return (NOW.date() - dt.timedelta(days=n)).isoformat()


def bb(ref, day, srl, name, company, bal, req=None, refby=None, printed=True):
    L.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, refby, net, receipt, bal, cancelled,"
              " req_no) VALUES ('labpc', ?, ?, ?, ?, ?, ?, 900, ?, ?, 0, ?)",
              (ref, day + " 08:%02d:00" % (int(srl) % 60), str(srl), name, company, refby, 900 - bal, bal, req))
    L.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc', ?, 'G01S01T02')", (ref,))
    if printed:
        L.execute("INSERT INTO lm_report (source, refno, printed, first_print) VALUES ('labpc', ?, 'Y', ?)",
                  (ref, day + " 09:00:00"))


bb("y1", day_ago(3), 31, "OLD COUNTER", "1 NKP", 500, req="8203")
bb("y2", day_ago(2), 32, "OLD BHATIA", "1 NKP", 300, req="7502", refby="DR BHATIA")
bb("y3", day_ago(2), 33, "OLD UNPRINTED", "1 NKP", 200, printed=False)
bb("y4", day_ago(1), 34, "OLD NO BALANCE", "1 NKP", 0)
bb("y5", day_ago(3), 35, "OLD UNDECIDED", "1 NKP", 150)
bb("t1", TODAY, 36, "TODAY TAKEN", "1 NKP", 400, req="8204")
bb("t2", TODAY, 37, "TODAY BLOCKED", "1 NKP", 250, req="8205")
L.commit()
L.close()
setv("lab.journey.on", "1")
setv("lab.desk.logins", "bhawna")
setv("lab.reception.logins", "shivani,shavez")
setv("lab.backlog.logins", "shavez")
setv("lab.backlog.cut", TODAY)
setv("lab.journey.since", day_ago(5))
M0 = lm_md5()


def k(x):
    return "labpc|" + x


def led():
    c = J.con()
    try:
        return J.ledger(c)
    finally:
        c.close()


def row(key):
    c = J.con()
    try:
        return J.bal_of(c, key)
    finally:
        c.close()


# ================================================================================= S1343: the day statement
setv("lab.staff.logins", "ranjit,sukhveer")
setv("lab.reception.logins", "shivani,shavez")
c = sqlite3.connect(os.environ["LAB_DB"])
c.executescript("""
CREATE TABLE IF NOT EXISTS lm_receipt_user (source TEXT, receiptno TEXT, refno TEXT, rdate TEXT, amount REAL, mode TEXT,
  login TEXT, cancelled INTEGER, asof TEXT, PRIMARY KEY (source, receiptno));
""")
def sb(ref, srl, name, company, net, receipt, bal, oth=None, ipd=None, req=None, day=TODAY):
    c.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, age, sex, company, refby, p_charge, disc, net, receipt,"
              " bal, oth_refno, ipd_no, cancelled, req_no, asof) VALUES ('labpc',?,?,?,?,'40 Yr.','M',?,'DR MADE UP',?,0,?,?,?,?,?,0,?,?)",
              (ref, day + " 09:%02d:00" % (int(srl) % 60), str(srl), name, company, net, net, receipt, bal, oth, ipd, req,
               TODAY + " 20:40:00"))
    c.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc', ?, 'G01S01T02')", (ref,))
sb("s1", 51, "STMT CASH", "1 NKP", 650, 650, 0, req="8206")
sb("s2", 52, "STMT MISMATCH", "1 NKP", 600, 600, 0, req="8207")
sb("s3", 53, "STMT DTH OPD", "DTH OPD", 450, 450, 0, oth="R-1187")
sb("s4", 54, "STMT AYUSH", "DTH AYUSHMAN", 800, 0, 800, oth="IPD-4502")
sb("s5", 55, "STMT TPA", "DTH CASHLESS", 1350, 0, 1350, oth="IPD-4498")
sb("s6", 56, "STMT OWES", "1 NKP", 900, 0, 900)
sb("s7", 8001, "SUGAR LABPC", "DTH AYUSHMAN", 0, 0, 0, oth="IPD-4455")
for no, ref, amt, mode in (("r1", "s1", 650, "Cash"), ("r2", "s2", 600, "Cash"), ("r3", "s3", 450, "Cash")):
    c.execute("INSERT INTO lm_receipt_user VALUES ('labpc',?,?,?,?,?,'AAR',0,?)", (no, ref, TODAY + " 10:00:00", amt, mode,
                                                                                 TODAY + " 20:40:00"))
c.commit()
c.close()
os.makedirs(os.path.join(TMP, "dth"), exist_ok=True)
d = sqlite3.connect(os.path.join(TMP, "dth", "lab.db"))
d.execute("CREATE TABLE bills (source TEXT, refno TEXT, bill_date TEXT, srlno TEXT, name TEXT, age TEXT, sex TEXT, company TEXT,"
          " refby TEXT, net REAL, oth_refno TEXT, ipd_no TEXT, cancelled INTEGER, PRIMARY KEY (source, refno))")
for i in range(4):
    d.execute("INSERT INTO bills VALUES ('dthpc', ?, ?, ?, ?, '60 Yr.', 'F', 'DTH AYUSHMAN', 'DR DTH', 0, ?, NULL, 0)",
              ("d%d" % i, TODAY + " 08:1%d:00" % i, str(8001 + i), "SUGAR DTH %d" % i, "IPD-44%02d" % i))
d.commit()
d.close()
WEB.DTH_DB = os.path.join(TMP, "dth", "lab.db")
cc = J.con()
try:
    sid, warn = J.save_sample(cc, "shivani", TODAY, "lab", "52", slip="8207", upi="600", confirm=True)
    sid1, _w = J.save_sample(cc, "shivani", TODAY, "lab", "51", slip="8206", cash="650", confirm=True)
    J.refresh(cc, TODAY)
    cc.execute("INSERT INTO lab_ps (place, kind, qty, who, at) VALUES ('lab','issue',50,'bhawna',?)", (day_ago(3) + " 09:00:00",))
    cc.execute("INSERT INTO lab_ps (place, kind, qty, who, at) VALUES ('lab','used',3,'ranjit',?)", (TODAY + " 11:00:00",))
    cc.commit()
finally:
    cc.close()
as_("shavez")
wp({"a": "pay", "bk": k("y5"), "cash": "100", "upi": "50", "from": "Patient", "src": "backlog"})
M0 = lm_md5()


def page():
    s, h = get(WEB.STMT)
    return s, h


def T1():
    out = []
    for u, code in (("shivani", 200), ("bhawna", 200), ("manoj", 200), ("ranjit", 403), ("sukhveer", 403)):
        as_(u)
        out.append((u, get(WEB.STMT)[0], code))
    return all(a == b for _u, a, b in out), str(out)


safe("T1", T1)


def T2():
    """every day bill on the register, the sugar bulk only as counts per PC"""
    as_("shivani")
    s, h = page()
    names = ("STMT CASH", "STMT MISMATCH", "STMT DTH OPD", "STMT AYUSH", "STMT TPA", "STMT OWES")
    miss = [n for n in names if n not in h]
    return (s == 200 and not miss and "SUGAR LABPC" not in h and "Lab PC 1 · DTH laptop 4" in h,
            "miss %s sugar %s" % (miss, re.findall(r"Lab PC \d+ · DTH laptop \S+", h)))


safe("T2", T2)


def T3():
    """DTH kinds tagged; Ayushman / TPA are DTH credit, not a patient balance"""
    as_("shivani")
    s, h = page()
    ay = [x for x in h.split("<tr>") if "STMT AYUSH" in x][0]
    op = [x for x in h.split("<tr>") if "STMT DTH OPD" in x][0]
    nb = re.search(r"Balance, today's patients</span><b>₹ ([\d,]+)", h)
    cr = re.search(r"DTH account</span><b>₹ ([\d,]+)", h)
    return ("AYUSHMAN" in ay and "IPD 4502" in ay and "DTH OPD" in op and "R-1187" in op and
            nb and nb.group(1) == "1,550" and cr and cr.group(1) == "2,150"), "nb %s cr %s" % (nb and nb.group(1), cr and cr.group(1))


safe("T3", T3)


def T4():
    """reception's entry matched: ✓ when equal, CHECK when the mode differs; the count in the summary"""
    as_("shivani")
    s, h = page()
    ok1 = [x for x in h.split("<tr>") if "STMT CASH" in x][0]
    mm = [x for x in h.split("<tr>") if "STMT MISMATCH" in x][0]
    tc = re.search(r"To check</span><b>(.*?)</b>", h)
    ok1 = "CHECK" not in ok1 and "<span class='m'>650</span>" in ok1
    return (ok1 and "CHECK" in mm and "reception UPI 600" in mm and "Labmate cash 600" in mm and
            tc and ">1<" in tc.group(1)), "ok1 %s mm %s tc %s" % (ok1, "CHECK" in mm, tc and tc.group(1))


safe("T4", T4)


def T5():
    """previous balances received today, from S1342's payments"""
    as_("shivani")
    s, h = page()
    box = h.split("BALANCES RECEIVED ON THIS DAY")[1]
    return "OLD UNDECIDED" in box and "<td class='n m'>100</td><td class='n m'>50</td>" in box and re.search(r"Balances received <b>\(\d+\)</b></td><td class='n'>[\d,]+</td><td class='n'>[\d,]+</td>", h), \
        "box %s" % box[:300]


safe("T5", T5)


def T6():
    as_("shivani")
    s, h = page()
    return "<b>PS used</b> Lab 3 · DTH 0" in h and "<b>in hand</b> Lab 47" in h, re.findall(r"PS used.{0,120}", h)[:1]


safe("T6", T6)


def T7():
    """the sugar list per PC, on screen; not for the lab staff"""
    as_("bhawna")
    s1, h1 = get(WEB.SUGAR)
    s2, h2 = get(WEB.SUGAR + "?pc=dthpc")
    as_("ranjit")
    s3 = get(WEB.SUGAR)[0]
    return (s1 == 200 and "SUGAR LABPC" in h1 and s2 == 200 and "SUGAR DTH 3" in h2 and "SUGAR LABPC" not in h2 and s3 == 403,
            "%s %s %s" % (s1, s2, s3))


safe("T7", T7)


def T8():
    as_("shivani")
    s, h = get(WEB.R + "/balance")
    as_("manoj")
    m = cl.get("/finance/lab/api/modules").get_json()
    ids = [x["id"] for x in m["modules"]]
    return s == 200 and "Day statement — print A4" in h and m["version"] >= 3 and "lab.day_statement" in ids, \
        "%s %s %s" % (s, m["version"], ids)


safe("T8", T8)


def T9():
    """read only: one 'statement' event per opening; Labmate untouched"""
    n = lc("SELECT COUNT(*) FROM lab_event WHERE kind='statement'")[0][0]
    return lm_md5() == M0 and n >= 5, "events %s" % n


safe("T9", T9)


# ================================================================================= S1345: the reception card + modules v4
CARD = "/finance/lab/api/reception_card"
setv("lab.collect.on", "1")
NAMES = ("OLD ONE", "OLD COUNTER", "OLD BHATIA", "OLD UNPRINTED", "OLD NO BALANCE", "OLD UNDECIDED", "TODAY TAKEN",
         "TODAY BLOCKED", "STMT CASH", "STMT MISMATCH", "STMT DTH OPD", "STMT AYUSH", "STMT TPA", "STMT OWES")


def fresh():
    rc = getattr(WEB, "_rc_cache", None)
    if rc is not None:
        rc["at"] = 0.0


def card(u):
    as_(u)
    r = cl.get(CARD)
    try:
        return r.status_code, r.get_json() or {}, r.get_data(as_text=True)
    except Exception:                                                      # noqa: BLE001
        return r.status_code, {}, r.get_data(as_text=True)


EV0 = lc("SELECT COUNT(*) FROM lab_event")[0][0]
LM0 = lm_md5()


def R1():
    """the door: reception and the owner; not Dr Bhawna, not the lab staff, not a stranger"""
    out = []
    for u, want in (("shivani", 200), ("shavez", 200), ("manoj", 200), ("bhawna", 403), ("ranjit", 403), ("", 403)):
        fresh()
        out.append((u, card(u)[0], want))
    return all(a == b for _u, a, b in out), str(out)


safe("R1", R1)


def R2():
    """each count is the length of the list the reception page itself shows; something to count in each"""
    c = J.con()                                                            # S1421: printed is not yet reception's; received is
    x = next(d for d in J.items(c, TODAY) if d["printed"] and not d["over"])
    J.add_event(c, "lab_handed", "ranjit", x["sid"], x["bkey"])
    c.commit()
    c.close()
    fresh()
    s, j, _t = card("shivani")
    c = J.con()
    try:
        want = (len(WEB._rec_list(c, TODAY)), len(WEB._to_give(c)), len(J.part_waits(c)))
    finally:
        c.close()
    got = (j.get("samples_today"), j.get("reports_waiting"), j.get("part_waiting"))
    return s == 200 and got == want and want[0] >= 1 and want[1] >= 1, "got %s want %s" % (got, want)


safe("R2", R2)


def R3():
    """the same 'to give' number the reception Reports page's tile shows; the card links there"""
    fresh()
    _s, j, _t = card("shivani")
    as_("shivani")
    s, h = get(WEB.R + "/reports")
    m = re.search(r">Reports (\d+)<", h)
    return s == 200 and m and int(m.group(1)) == j.get("reports_waiting") and j.get("url_reports") == "/finance/lab/r/reports", "page %s tile %s card %s" % (
        s, m and m.group(1), j.get("reports_waiting"))


safe("R3", R3)


def R6():
    """counts only: no name, no number of a patient, only the agreed keys"""
    fresh()
    _s, j, t = card("shivani")
    keys = {"ok", "kit", "day", "samples_today", "reports_waiting", "part_waiting", "earlier_open", "url", "url_reports", "url_payments",
            "age_s"}
    leak = [n for n in NAMES if n in t] + [x for x in ("8203", "8204", "8205", "8206", "8207", "IPD", PH) if x in t]
    return set(j) == keys and not leak, "keys %s leak %s" % (sorted(set(j) ^ keys), leak)


safe("R6", R6)


def R7():
    """the module list v4: the five new modules, their pages and who; the earlier ten unchanged in place"""
    as_("manoj")
    m = cl.get("/finance/lab/api/modules").get_json()
    by = dict((x["id"], x) for x in m["modules"])
    ids = [x["id"] for x in m["modules"]]
    first = ["lab.balance", "lab.adhoore", "lab.staff_card", "lab.offtime", "lab.bhawna_tile", "lab.reception_entry",
             "lab.approvals", "lab.alerts", "lab.centre_statement", "lab.day_statement"]
    new = {"lab.reception_card": ("/finance/lab/r", CARD), "lab.centre_entry": ("/finance/lab/c", None),
           "lab.dth_entry": ("/finance/lab/dth", None), "lab.subah": ("/finance/lab/subah", None),
           "lab.home_bookings": ("/finance/lab/r/home", None)}
    bad = [k for k, (pg, dr) in new.items() if k not in by or by[k]["page"] != pg or by[k]["door"] != dr
           or by[k]["state"] != "live"]
    w = lambda k: set(by.get(k, {}).get("who") or [])                    # noqa: E731
    who_ok = ({"shivani", "shavez", "owner"} <= w("lab.reception_card") and "bhawna" not in w("lab.reception_card") and
              {"vikky", "surendra", "ranjit"} <= w("lab.centre_entry") and {"sandeep", "surendra"} <= w("lab.dth_entry") and
              w("lab.subah") == {"ranjit", "sukhveer", "owner"} and {"bhawna", "shivani", "owner"} <= w("lab.home_bookings")
              and w("lab.offtime") == {"sukhveer", "owner"})
    as_("shivani")
    fy = dict((x["id"], x["for_you"]) for x in cl.get("/finance/lab/api/modules").get_json()["modules"])
    return (m["version"] >= 4 and ids[:10] == first and not bad and who_ok and fy.get("lab.reception_card") and
            not fy.get("lab.subah")), "v %s ids %s bad %s who %s" % (m["version"], ids, bad, dict((k, sorted(w(k))) for k in new))


safe("R7", R7)


def R8():
    """every new page and the door answer on this mount for the owner"""
    as_("manoj")
    fresh()
    codes = [(p, cl.get(p).status_code) for p in (CARD, "/finance/lab/c", "/finance/lab/dth", "/finance/lab/subah",
                                                  "/finance/lab/r/home")]
    return all(c == 200 for _p, c in codes), str(codes)


safe("R8", R8)


def R9():
    """read only: the card calls above wrote nothing; Labmate untouched"""
    return lc("SELECT COUNT(*) FROM lab_event")[0][0] == EV0 + 1 and lm_md5() == LM0, "events %s -> %s" % (
        EV0, lc("SELECT COUNT(*) FROM lab_event")[0][0])


safe("R9", R9)


def R4():
    """a staff part payment shows as waiting for Dr Bhawna; her 'approve all' clears it"""
    fresh()
    n0 = card("shivani")[1].get("part_waiting")
    as_("shivani")
    s1, j1 = wp({"a": "pay", "bk": k("t1"), "cash": "100", "upi": "", "from": "Patient"})
    fresh()
    n1 = card("shivani")[1].get("part_waiting")
    as_("bhawna")
    s2, j2 = wp({"a": "part_ok_all"})
    fresh()
    n2 = card("shivani")[1].get("part_waiting")
    return (s1 == 200 and n1 == (n0 or 0) + 1 and s2 == 200 and n2 == 0), "n %s->%s->%s pay %s %s ok %s %s" % (
        n0, n1, n2, s1, j1, s2, j2)


safe("R4", R4)


def R5():
    """kept 60 s per worker: a change inside the minute waits for the next read after it"""
    fresh()
    a = card("shivani")[1]
    as_("shivani")
    wp({"a": "pay", "bk": k("t2"), "cash": "50", "upi": "", "from": "Patient"})
    b = card("shivani")[1]
    fresh()
    c2 = card("shivani")[1]
    return (a.get("part_waiting") == b.get("part_waiting") and b.get("age_s", 99) <= 5 and
            c2.get("part_waiting") == (a.get("part_waiting") or 0) + 1 and getattr(WEB, "REC_CARD_TTL", 0) == 60), \
        "a %s b %s c %s" % (a.get("part_waiting"), b.get("part_waiting"), c2.get("part_waiting"))


safe("R5", R5)


# ================================================================================= S1350: Saran Hospital
try:
    import lab_centre as LC2                                              # noqa: E402
except ImportError:                                                       # the old files: every S check red
    LC2 = None
MON = TODAY[:7]
L = sqlite3.connect(os.environ["LAB_DB"])
bb("sr1", TODAY, 61, "SARAN BY REF", "1 NKP", 700, refby="DR G S KHANDUJA")
bb("sr2", TODAY, 62, "SARAN BY CO", "SARAN HOSPITAL", 500, refby="SELF")
bb("sr3", TODAY, 63, "AYUSH KHANDUJA", "DTH AYUSHMAN", 800, refby="DR G S KHANDUJA")
bb("sr4", TODAY, 64, "COUNTER ONE", "1 NKP", 300, refby="SELF")
L.commit()
L.close()
M9 = lm_md5()


def S1():
    """recognised from the referrer or the company; never a DTH scheme bill; others as before"""
    a = J.centre_of_ref("DR G S KHANDUJA", "1 NKP")
    b = J.centre_of_ref("SELF", "SARAN HOSPITAL")
    c2 = J.centre_of_ref("DR G S KHANDUJA", "DTH AYUSHMAN")
    d2 = J.centre_of_ref("DR BHATIA", "1 NKP")
    e2 = J.centre_of_ref("SELF", "1 NKP")
    return (a, b, c2, d2, e2) == ("Saran Hospital", "Saran Hospital", None, "Dr Bhatia", None), str((a, b, c2, d2, e2))


safe("S1", S1)


def S2():
    """the ledger: Saran's row sits on the hospital, off the patient and staff lists; a counter bill stays with the patient"""
    c = J.con()
    try:
        Lg = J.ledger(c)
    finally:
        c.close()
    sr = [r for r in Lg["open"] if r["bkey"] == k("sr1")]
    pt = [r["bkey"] for r in Lg["patient"]]
    st = [r["bkey"] for r in Lg["staff"]]
    return (sr and sr[0]["centre"] == "Saran Hospital" and sr[0]["where"] == "centre" and k("sr1") not in pt and
            k("sr1") not in st and k("sr4") in pt), "%s pt %s" % (sr, pt)


safe("S2", S2)


def S3():
    """hand-over: Saran's report goes without the balance check; a counter bill is still stopped"""
    c = J.con()
    try:
        ok1 = True
        try:
            J.hand_over(c, "shivani", None, "मरीज़", bk=k("sr1"))
        except ValueError as ex:
            ok1 = str(ex)
        try:
            J.hand_over(c, "shivani", None, "मरीज़", bk=k("sr4"))
            ok2 = False
        except ValueError:
            ok2 = True
    finally:
        c.close()
    return ok1 is True and ok2, "saran %s counter-stopped %s" % (ok1, ok2)


safe("S3", S3)


def S4():
    """the statement: Dr Bhawna and him; Saran's two bills, not the DTH one, not the counter one; the total"""
    out = {}
    for u in ("bhawna", "manoj", "shivani", "ranjit"):
        as_(u)
        out[u] = get("%s?m=%s" % (LC2.PAGE, MON))
    h = out["manoj"][1]
    return (out["bhawna"][0] == 200 and out["manoj"][0] == 200 and out["shivani"][0] == 403 and out["ranjit"][0] == 403
            and "SARAN BY REF" in h and "SARAN BY CO" in h and "AYUSH KHANDUJA" not in h and "COUNTER ONE" not in h
            and "Total due<b>₹ 1,200</b>" in h and "Cash received against" in h), str({u: v[0] for u, v in out.items()})


safe("S4", S4)


def S5():
    """cash received: saved against the month; refused when empty, in the future or from reception"""
    as_("bhawna")
    a = post(LC2.API, {"month": MON, "cash": "500", "date": TODAY})
    b = post(LC2.API, {"month": MON, "cash": "", "date": TODAY})
    c2 = post(LC2.API, {"month": MON, "cash": "100", "date": "2099-01-01"})
    as_("shivani")
    d2 = post(LC2.API, {"month": MON, "cash": "100", "date": TODAY})
    as_("manoj")
    s, h = get("%s?m=%s" % (LC2.PAGE, MON))
    sp, hp = get(LC2.PAY_PAGE)
    return ([x[0] for x in (a, b, c2, d2)] == [200, 400, 400, 403] and "Still due: ₹ 700" in h and "· ₹ 500 · cash ·" in h
            and sp == 200 and "Cash received" in hp and "UPI" not in hp), "%s %s" % ([x[0] for x in (a, b, c2, d2)],
                                                                             re.findall(r"Still due[^<]*", h))


safe("S5", S5)


def S6():
    """the month paid in full closes its Saran rows"""
    as_("manoj")
    a = post(LC2.API, {"month": MON, "cash": "700", "date": TODAY})
    c = J.con()
    try:
        Lg = J.ledger(c)
    finally:
        c.close()
    still = [r for r in Lg["open"] if r["bkey"] == k("sr1")]
    as_("manoj")
    s, h = get("%s?m=%s" % (LC2.PAGE, MON))
    return a[0] == 200 and not still and "Paid in full" in h, "%s %s" % (a, still)


safe("S6", S6)


def S7():
    """his balances page shows the Saran account with its two links"""
    as_("manoj")
    s, h = get("/finance/lab/balances")
    return (s == 200 and "Saran Hospital · Dr G.S. Khanduja — centre account" in h and LC2.PAGE in h and LC2.PAY_PAGE in h
            and h.find("centre account") < h.find("With the patient")), "%s %s" % (s, "centre account" in h)


safe("S7", S7)


def S8():
    """module list v6: the centre statement live"""
    as_("manoj")
    m = cl.get("/finance/lab/api/modules").get_json()
    x = [y for y in m["modules"] if y["id"] == "lab.centre_statement"]
    as_("bhawna")
    m2 = cl.get("/finance/lab/api/modules").get_json()
    x2 = [y for y in m2["modules"] if y["id"] == "lab.centre_statement"]
    return (m["version"] >= 6 and x and x[0]["state"] == "live" and x[0]["page"] == LC2.PAGE and x2 and x2[0]["for_you"]),\
        "%s %s" % (m["version"], x)


safe("S8", S8)


def S9():
    """the installer's count: spellings of the doctor and hospital, numbers only -- no patient"""
    r = subprocess.run([sys.executable, "-B", os.path.join(TO, "lab_centre.py"), "counts", os.environ["LAB_DB"]],
                       capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=os.pathsep.join([TO, LIVE])))
    o = r.stdout
    return (r.returncode == 0 and "referrer: DR G S KHANDUJA" in o and "company: SARAN HOSPITAL" in o and
            "SARAN BY" not in o and "COUNTER" not in o and "AYUSH KHANDUJA" not in o), o + r.stderr[-300:]


safe("S9", S9)


def S10():
    return lm_md5() == M9, "Labmate's tables changed"


safe("S10", S10)
print("WALK %d/%d" % (sum(RES), len(RES)))
