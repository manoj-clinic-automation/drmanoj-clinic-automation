#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1291.py (S1408 edition: the new screens' words) -- S1291_LAB_SRL_SECTION on install 1 of the NK lab journey (S1281-S1284, S1286, S1288): the S1288 walk, W11 corrected + W22. Walks the kit's files on a MADE-UP lab.db and
finance db through the real Flask mount (lab_door.init on a Flask app, as finance_app does). No server file, no real
data; Labmate's tables are proven unchanged.
  python3 walk_s1291.py <the kit's to/ folder> <the folder with the other live lab_*.py>   -> 'WALK n/m' last.
control_s1291.py runs this walk on copies of the kit with one rule broken in each; every one must go red."""
import datetime as dt
import hashlib
import json
import os
import sqlite3
import sys
import tempfile

TO = os.path.abspath(sys.argv[1])
LIVE = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else TO
TMP = tempfile.mkdtemp(prefix="w1291_")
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
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:300]))


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
REAL = dt.datetime.now(IST)
FIX = REAL.replace(hour=14, minute=30, second=0, microsecond=0)          # a fixed afternoon, today
D0 = FIX.date().isoformat()
D1 = (FIX.date() - dt.timedelta(days=1)).isoformat()


def ago(h, m=0):
    return (FIX - dt.timedelta(hours=h, minutes=m)).strftime("%Y-%m-%d %H:%M:%S")


# ------------------------------------------------------------------ made-up finance db + the current user
FDB = os.environ["FIN_DB"]
f = sqlite3.connect(FDB, check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [
    ("darpan.owners", "manoj"), ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer"),
    ("lab.reception.on", "1"), ("lab.masters.logins", "bhawna")])
f.commit()
WHO = {"user": ""}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
sys.modules["finance_app"] = fa


def setv(k, v):
    f.execute("INSERT OR REPLACE INTO setting VALUES (?,?,NULL)", (k, v))
    f.commit()


# ------------------------------------------------------------------ made-up lab.db (as lab_reader / lab_masters make it)
L = sqlite3.connect(os.environ["LAB_DB"])
L.executescript("""
CREATE TABLE bills (source TEXT, refno TEXT, bill_date TEXT, fy TEXT, srlno TEXT, name TEXT, age TEXT, sex TEXT,
 company TEXT, refby TEXT, p_charge REAL, disc REAL, net REAL, receipt REAL, bal REAL, oth_refno TEXT, ipd_no TEXT,
 cancelled INTEGER, type TEXT, raw TEXT, asof TEXT, copy TEXT, first_copy TEXT, req_no TEXT, clinic_id TEXT,
 PRIMARY KEY (source, refno));
CREATE TABLE bill_tests (source TEXT, refno TEXT, code TEXT, reported TEXT, asof TEXT, PRIMARY KEY (source, refno, code));
CREATE TABLE test_master (source TEXT, key TEXT, row TEXT, asof TEXT, PRIMARY KEY (source, key));
CREATE TABLE lm_report (source TEXT, refno TEXT, printed TEXT, first_print TEXT, last_reprint TEXT, reporting TEXT,
 promised TEXT, login TEXT, pc TEXT, asof TEXT, copy TEXT, PRIMARY KEY (source, refno));
CREATE TABLE lm_activity (source TEXT, id INTEGER, at TEXT, m_date TEXT, m_time TEXT, login TEXT, pc TEXT, act TEXT,
 refno TEXT, bill_date TEXT, srlno TEXT, p_charge REAL, disc REAL, net REAL, receipt REAL, bal REAL, printed TEXT,
 reported TEXT, booked_test TEXT, digest TEXT, first_copy TEXT, last_copy TEXT, gone_at TEXT, altered_at TEXT,
 PRIMARY KEY (source, id));
CREATE TABLE lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));
CREATE TABLE lab_answer (id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, key TEXT NOT NULL, field TEXT NOT
 NULL, value TEXT, old TEXT, who TEXT, at TEXT, via TEXT, status TEXT, note TEXT);
""")
TM = [("G01S01T01", "CBC", "0"), ("G02S01T01", "LIPID PROFILE", "0"), ("G03S01T01", "TSH", "0"),
      ("G04S01T01", "LFT", "0"), ("G05S01T01", "VITAMIN D", "3"), ("G06S01T01", "KFT", "0"),
      ("G07S01T01", "RANDOM BLOOD SUGAR", "0"), ("G08S01T01", "HBA1C", "0")]
for code, nm, rd in TM:
    L.execute("INSERT INTO test_master VALUES ('labpc', ?, ?, '2026-12-01')",
              (code, json.dumps({"tcode": code, "tname": nm, "reptday": rd})))
LMM = [("TEST", {"Group": "G00", "subgroup": "S01", "Tgrpcod": "T09", "Desc": "COMPLETE HAEMOGRAM", "Reptday": "0"}),
       ("TEST", {"Group": "G01", "subgroup": "S01", "Tgrpcod": "T02", "Desc": "HAEMOGLOBIN", "Reptday": "0"}),
       ("TEST", {"Group": "G01", "subgroup": "S01", "Tgrpcod": "T03", "Desc": "TOTAL LEUCOCYTIC COUNT", "Reptday": "0"}),
       ("TEST", {"Group": "G05", "subgroup": "S02", "Tgrpcod": "T04", "Desc": "T.S.H.", "Reptday": "0"}),
       ("TEST", {"Group": "G03", "subgroup": "S01", "Tgrpcod": "T02", "Desc": "Colour", "Reptday": "0"}),
       ("TEST", {"Group": "G03", "subgroup": "S01", "Tgrpcod": "T03", "Desc": "Quantity", "Reptday": "0"}),
       ("TEST", {"Group": "G01", "subgroup": "S05", "Tgrpcod": "T01", "Desc": "Neutrophil", "Reptday": "0"}),
       ("TEST", {"Group": "G99", "subgroup": "S01", "Tgrpcod": "T01", "Desc": "COMMENT", "Reptday": "0"}),
       ("group", {"gcode": "G01", "Desc": "HAEMATOLOGY"}), ("subgroup", {"Group": "G03", "Tgrpcod": "S01", "Desc": "URINE ROUTINE"}),
       ("subgroup", {"Group": "G01", "Tgrpcod": "S05", "Desc": "DLC"}),
       ("profile", {"sub_code": "G00S01T09", "test1": "G01S01T02", "test2": "G01S01T03", "test3": "G01S05"})]
for i, (t, r) in enumerate(LMM):
    L.execute("INSERT INTO lm_master VALUES (?,?,?)", (t, i, json.dumps(r)))
# (srl, name, company, req, oth, ipd, tests, entered h ago, printed h ago or None, net)
BILLS = [
    ("15", "MADE UP SUNITA", "1 NKP", "8231", "", None, ["G02S01T01"], 0.4, None, 1200),
    ("11", "MADE UP OM", "1 NKP", "8229", "", None, ["G08S01T01"], 1.5, 1.4, 600),
    ("12", "MADE UP AJAY", "1 NKP", None, "", None, ["G01S01T01"], 2.0, None, 300),
    ("14", "MADE UP RAKESH", "DTH OPD", "7742", "R-4412", None, ["G03S01T01"], 1.3, 0.7, 500),
    ("8", "MADE UP ANIL", "DTH OPD", "7740", "", None, ["G01S01T01"], 2.6, 2.0, 200),
    ("9", "MADE UP KAMLA", "CASHLESS TPA", "6688", "IPD-5009", "5009", ["G06S01T01"], 1.8, None, 700),
    ("13", "MADE UP SITA", "AYUSHMAN", None, "IPD 5012", "5012", ["G01S01T01", "G06S01T01"], 0.8, None, 0),
    ("3", "MADE UP MOHAN <script>x</script>", "1 NKP", "7511", "", None, ["G04S01T01"], 4.2, None, 400),
    ("6", "MADE UP FARIDA", "1 NKP", "7905", "", None, ["G01S01T01"], 3.0, 2.5, 650),
    ("7", "MADE UP GEETA", "1 NKP", "7916", "", None, ["G05S01T01"], 2.2, None, 1500),
    ("16", "MADE UP NO RECEPTION", "1 NKP", "8232", "", None, ["G01S01T01"], 0.2, None, 300),
    ("17", "MADE UP PACKAGE", "1 NKP", "8233", "", None, ["G00S01T09", "G01", "G01S01T02", "G01S01T03"], 0.5, None, 550),
    ("18", "MADE UP THYROID", "1 NKP", "8234", "", None, ["G05", "G05S02T04"], 0.5, None, 400),
    ("19", "MADE UP CBC DLC", "1 NKP", "8235", "", None, ["G00S01T09", "G01", "G01S01T02", "G01S05T01",
                                                         "G99S01T01"], 0.5, None, 550),
    ("20", "MADE UP URINE", "1 NKP", "8236", "", None, ["G03", "G03S01", "G03S01T02", "G03S01T03", "G99S01T01"], 0.5, None,
     150),
    ("8001", "MADE UP BULK A", "AYUSHMAN", None, "", None, ["G07S01T01"], 1.0, 1.0, 0),
    ("8002", "MADE UP BULK B", "AYUSHMAN", None, "", None, ["G07S01T01"], 1.0, 1.0, 0),
]
for i, (srl, nm, co, rq, oth, ipd, tests, eh, ph, net) in enumerate(BILLS):
    ref = "r%s" % srl
    L.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, company, req_no, oth_refno, ipd_no, net,"
              " cancelled, type) VALUES ('labpc',?,?,?,?,?,?,?,?,?,?,0,?)",
              (ref, D0 + " 00:00:00", "2026-27", srl, nm, co, rq, oth, ipd, net, "9" if int(srl) > 7000 else "1"))
    for t in tests:
        L.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc', ?, ?)", (ref, t))
    L.execute("INSERT INTO lm_activity (source, id, at, login, act, refno, srlno) VALUES ('labpc',?,?,?,'A',?,?)",
              (100 + i, ago(0, int(eh * 60)), "AAR", ref, srl))
    if ph is not None:
        L.execute("INSERT INTO lm_report (source, refno, printed, first_print) VALUES ('labpc',?,'Y',?)",
                  (ref, ago(0, int(ph * 60))))
L.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, cancelled) VALUES"
          " ('dthpc','d8003',?,'8003','MADE UP DTH BULK','AYUSHMAN',0)", (D0 + " 09:00:00",))
L.execute("INSERT INTO lm_activity (source, id, at, login, act, refno) VALUES ('labpc', 900, ?, 'AAR', 'M', 'r11')",
          (ago(0, 30),))                                                    # an edit after the first print (r11)
L.commit()
L.close()
LM_TABLES = ("bills", "bill_tests", "test_master", "lm_report", "lm_activity")


def lm_md5():
    c = sqlite3.connect(os.environ["LAB_DB"])
    h = hashlib.md5()
    for t in LM_TABLES:
        h.update(json.dumps(c.execute("SELECT * FROM %s ORDER BY 1, 2" % t).fetchall()).encode())
    c.close()
    return h.hexdigest()


M0 = lm_md5()

from flask import Flask                                                   # noqa: E402

import lab_journey as J                                                   # noqa: E402
import lab_one_exam as _X1471                                              # noqa: E402 -- S1471: this walk speaks Labmate's names; walk_s1471 holds the cards' names
_X1471.card = lambda n, code=None: _X1471.say(n)
import lab_staff as LSm                                                   # noqa: E402

J.now = lambda: FIX
LSm.now = lambda: FIX
import lab_door                                                           # noqa: E402

app = Flask("w1291")
lab_door.init(app, lambda: f)
cl = app.test_client()
rules = set(r.rule for r in app.url_map.iter_rules())
need = {"/finance/lab/r", "/finance/lab/r/reports", "/finance/lab/r/books", "/finance/lab/pending", "/finance/lab/desk",
        "/finance/lab/desk/ps", "/finance/lab/check", "/finance/lab/j/api", "/finance/lab/aaya", "/finance/lab/subah"}
check("W1", getattr(lab_door, "S1281_FAILED", "absent") is None and need <= rules,
      (getattr(lab_door, "S1281_FAILED", "absent"), sorted(need - rules)))


def as_(u):
    WHO["user"] = u


def get(p):
    r = cl.get(p)
    return r.status_code, r.get_data(as_text=True), r.headers.get("Location", "")


def post(j):
    r = cl.post("/finance/lab/j/api", data=json.dumps(j), content_type="application/json")
    return r.status_code, (r.get_json(silent=True) or {})


# ---- W2 the switch OFF: only the owner previews; the old pages exactly as before
codes = {}
for u, p in (("shivani", "/finance/lab/r"), ("ranjit", "/finance/lab/pending"), ("bhawna", "/finance/lab/desk"),
             ("ranjit", "/finance/lab/check"), ("", "/finance/lab/r"), ("ravi", "/finance/lab/pending")):
    as_(u)
    codes[(u, p)] = get(p)[0]
as_("manoj")
own = get("/finance/lab/r")
as_("ranjit")
old = get("/finance/lab/aaya")
sub = get("/finance/lab/subah")
check("W2", set(codes.values()) == {403} and own[0] == 200 and "Preview" in own[1] and old[0] == 200 and
      "सैंपल आया" in old[1] and sub[0] == 200 and "class='tabs'" not in sub[1],
      (codes, own[0], old[0], sub[0]))
as_("shivani")
x = post({"a": "save", "kind": "lab", "day": D0, "lab": "15", "slip": "8231"})
check("W3", x[0] == 403, x)

# ---- W4 the switch ON: the old doors lead to the new pages; the Lab tile's page routes each login
setv("lab.journey.on", "1")
setv("lab.journey.since", D1)
as_("ranjit")
a1 = get("/finance/lab/aaya")
as_("manoj")
a2 = get("/finance/lab/slips")
as_("shivani")
a3 = get("/finance/lab/subah")
as_("bhawna")
a4 = get("/finance/lab/subah")
as_("ranjit")
a5 = get("/finance/lab/subah")
check("W4", (a1[0], a2[0], a3[0], a4[0]) == (302, 302, 302, 302) and a1[2].endswith("/finance/lab/r") and
      a2[2].endswith("/finance/lab/check") and a3[2].endswith("/finance/lab/r") and a4[2].endswith("/finance/lab/desk")
      and a5[0] == 200 and "class='tabs'" in a5[1] and "/finance/lab/pending" in a5[1]
      and "href='/finance/lab/aaya'" not in a5[1], (a1[:1], a1[2], a2[2], a3[2], a4[2], a5[0]))

# ---- W5 reception's minimal entry (Lab / Centre) and its refusals
as_("shivani")
s15 = post({"a": "save", "kind": "lab", "day": D0, "lab": "15", "slip": "8231", "cash": "0", "upi": "1200",
            "balance": ""})
dup = post({"a": "save", "kind": "lab", "day": D0, "lab": "15", "slip": "8240"})
dslip = post({"a": "save", "kind": "lab", "day": D0, "lab": "20", "slip": "8231"})
noslip = post({"a": "save", "kind": "lab", "day": D0, "lab": "21", "slip": ""})
old_day = post({"a": "save", "kind": "lab", "day": "2026-01-01", "lab": "22", "slip": "8241"})
bulk = post({"a": "save", "kind": "lab", "day": D0, "lab": "8004", "slip": "8242"})
check("W5", s15[1].get("ok") and not dup[1].get("ok") and not dslip[1].get("ok") and not noslip[1].get("ok") and
      not old_day[1].get("ok") and not bulk[1].get("ok"), (s15, dup, dslip, noslip, old_day, bulk))

# ---- W6 the rest of the day's entries: centre, counter, DTH OPD (no money), indoor kinds; the IPD warning
ok = []
for j in ({"kind": "lab", "lab": "11", "slip": "8228", "cash": "300", "balance": "300"},
          {"kind": "lab", "lab": "12", "slip": "8012", "cash": "300"},
          {"kind": "lab", "lab": "3", "slip": "7511", "cash": "400"},
          {"kind": "lab", "lab": "6", "slip": "7905", "cash": "0", "balance": "650"},
          {"kind": "lab", "lab": "7", "slip": "7917", "cash": "1500"},
          {"kind": "dth_opd", "lab": "14", "slip": "7742", "receipt": "", "urgent": 1, "cash": "999"},
          {"kind": "dth_opd", "lab": "8", "slip": "7740"},
          {"kind": "dth_tpa", "lab": "9", "ipd": "5009"},
          {"kind": "dth_ayushman", "lab": "13", "ipd": "5012"}):
    j.update(a="save", day=D0)
    ok.append(post(j)[1].get("ok"))
bad_opd = post({"a": "save", "kind": "dth_opd", "day": D0, "lab": "30", "slip": "8233"})
far = post({"a": "save", "kind": "dth_ayushman", "day": D0, "lab": "31", "ipd": "5090"})
far2 = post({"a": "save", "kind": "dth_ayushman", "day": D0, "lab": "31", "ipd": "5090", "confirm": 1})
c = sqlite3.connect(os.environ["LAB_DB"])
dthmoney = c.execute("SELECT COUNT(*) FROM lab_sample WHERE kind LIKE 'dth%' AND (cash IS NOT NULL OR upi IS NOT NULL"
                     " OR balance IS NOT NULL)").fetchone()[0]
check("W6", all(ok) and not bad_opd[1].get("ok") and far[1].get("warn") and not far[1].get("ok") and far2[1].get("ok")
      and dthmoney == 0, (ok, bad_opd, far, far2, dthmoney))

# ---- W7 the matcher: machine + date + Lab No., the slip / IPD / receipt as the second check
c.close()
c = J.con()
m = {d["lab_no"]: d for d in J.items(c, D0)}
st = {k: m[k]["state"] for k in ("15", "11", "12", "14", "8", "9", "13", "16", "7") if k in m}
want = {"15": "matched", "11": "differs", "12": "provisional", "14": "matched", "8": "provisional",
        "9": "wrong_entry", "13": "matched", "16": "no_entry", "7": "differs"}
check("W7", st == want and "8001" not in m and "8002" not in m, (st, sorted(m)))

# ---- W8 "सही करें": reception corrects its own entry, the change logged; another login may not cancel it
as_("shivani")
sid11 = m["11"]["sid"]
cor = post({"a": "correct", "id": sid11, "slip": "8229"})
c2 = J.con()
st11 = [d for d in J.items(c2, D0) if d["sid"] == sid11][0]["state"]
ev = c2.execute("SELECT detail FROM lab_event WHERE sample_id=? AND kind='corrected'", (sid11,)).fetchone()
as_("alisha")
setv("lab.reception.logins", "shivani,alisha,shavez")
canc = post({"a": "cancel", "id": sid11})
check("W8", cor[1].get("ok") and st11 == "matched" and ev and "8228" in ev[0] and not canc[1].get("ok"),
      (cor, st11, ev, canc))

# ---- W9 report times: the longest test, Urgent = half, after 18:00 -> next morning 10:00, the masters' agreed time
r0 = FIX.replace(hour=11, minute=0)
d_cbc = J.due_at(r0, 2, False)
d_urg = J.due_at(r0, 4, True)
d_eve = J.due_at(FIX.replace(hour=18, minute=30), 3, False)
d_eveu = J.due_at(FIX.replace(hour=18, minute=30), 3, True)
h_tsh = J.hours_of("TSH", None, {})
h_vitd = J.hours_of("VITAMIN D", 3, {})
h_agreed = J.hours_of("TSH", None, {"tsh": 6.0})
h_parse = (J.parse_hours("4 h"), J.parse_hours("2 days"), J.parse_hours("30 min"))
m14 = [d for d in J.items(c2, D0) if d["lab_no"] == "14"][0]
check("W9", d_cbc.hour == 13 and d_urg.hour == 13 and d_eve.date() > FIX.date() and d_eve.hour == 10 and
      d_eveu.hour == 20 and h_tsh == 4 and h_vitd == 72 and h_agreed == 6 and h_parse == (4, 48, 0.5) and
      m14["urgent"] and m14["hours"] == 4,
      (d_cbc, d_urg, d_eve, d_eveu, h_tsh, h_vitd, h_agreed, h_parse, m14["hours"]))

# ---- W10 reception's Samples page: the status on every row, escapes, the DTH list
c2.execute("UPDATE lab_sample SET at=? WHERE lab_no='3' AND day=?", (ago(4, 12), D0))
c2.execute("UPDATE lab_sample SET at=? WHERE lab_no='12' AND day=?", (ago(2, 0), D0))
c2.commit()
as_("shivani")
sp = get("/finance/lab/r")
dp = get("/finance/lab/r?k=dth&t=opd")
ip = get("/finance/lab/r?k=dth&t=ayushman")
check("W10", sp[0] == 200 and "<script>x</script>" not in sp[1] and "&lt;script&gt;" in sp[1] and "देर" in sp[1]
      and "सही करें" in sp[1] and "छपी" in sp[1] and dp[0] == 200 and "Receipt no." in dp[1] and "Cash ₹" not in dp[1]
      and ip[0] == 200 and "IPD no." in ip[1] and "सिर्फ़ OPD में" in ip[1] and "पिछला" in sp[1],
      (sp[0], dp[0], ip[0]))

# ---- W11 the lab's list by due time: छपी नहीं red, छपी ✓ green, OK / Not OK only on printed rows
as_("sukhveer")
lp = get("/finance/lab/pending")
it = {d["lab_no"]: d for d in J.items(c2, D0)}
import html as _h
okb = _h.unescape(lp[1]).count("k:'lab_ok'")
printed_pending = len([d for d in it.values() if d["printed"] and not d["lab_ok"]])
check("W11", lp[0] == 200 and "देर हो गई" in lp[1] and "छपी, चेक करें" in lp[1] and
      okb == printed_pending and "बाहर भेजी / बाकी रिपोर्ट" not in lp[1] and "MADE UP BULK" not in lp[1],   # S1291: no SRL flag, no tap -> no section
      (lp[0], okb, printed_pending))

# ---- W13 OK, then handed to reception with a pre-signed sheet; PS counts
setv("lab.journey.since", D0)
t1 = post({"a": "tap", "k": "lab_ok", "sid": it["14"]["sid"], "bk": it["14"]["bkey"]})
t2 = post({"a": "tap", "k": "lab_handed", "sid": it["14"]["sid"], "bk": it["14"]["bkey"], "v": "ps"})
t3 = post({"a": "tap", "k": "lab_ok", "sid": None, "bk": it["16"]["bkey"]})
as_("bhawna")
i1 = post({"a": "ps", "k": "issue", "place": "lab", "qty": "50"})
as_("sukhveer")
i2 = post({"a": "ps", "k": "issue", "place": "lab", "qty": "50"})
sp1 = post({"a": "ps", "k": "spoilt", "place": "lab", "note": "misprint"})
psx = J.ps_state(J.con(), "lab")
rp = get("/finance/lab/pending?tab=rep")
check("W12", t1[1].get("ok") and t2[1].get("ok") and t3[1].get("ok") and i1[1].get("ok") and i2[0] == 403 and
      sp1[1].get("ok") and psx["in_hand"] == 48 and psx["used_today"] == 1 and "रिसेप्शन को दी" in rp[1],
      (t1, t2, t3, i1, i2, sp1, psx))

# ---- W14 reception: Reports -- hand-over by name; a centre's balance onto that staff's account; a counter balance
as_("shivani")
rr = get("/finance/lab/r/reports")
it = {d["lab_no"]: d for d in J.items(J.con(), D0)}
h6 = post({"a": "handover", "sid": it["6"]["sid"], "to": "Ranjit", "time": "14:21"})
h11a = post({"a": "handover", "sid": it["11"]["sid"], "to": "मरीज़"})
h11 = post({"a": "handover", "sid": it["11"]["sid"], "to": "मरीज़", "bal": "cash"})
h14 = post({"a": "handover", "sid": it["14"]["sid"], "to": "Sandeep"})
hn = post({"a": "handover", "sid": it["8"]["sid"], "to": ""})
bal = J.balances(J.con())
pay_over = post({"a": "staff_paid", "staff": "Ranjit", "sid": it["6"]["sid"], "cash": "900"})
pay = post({"a": "staff_paid", "staff": "Ranjit", "sid": it["6"]["sid"], "cash": "400"})
bal2 = J.balances(J.con())
sp2 = get("/finance/lab/r")
it = {d["lab_no"]: d for d in J.items(J.con(), D0)}
check("W13", rr[0] == 200 and "किसे दी?" in rr[1] and "Sandeep" in rr[1] and h6[1].get("ok") and h11[1].get("ok")
      and h14[1].get("ok") and not hn[1].get("ok") and not h11a[1].get("ok") and bal.get("Ranjit") == 650 and not pay_over[1].get("ok") and
      pay[1].get("ok") and bal2.get("Ranjit") == 250 and it["6"]["status"][0] == "given" and "दी ✓" in sp2[1],
      (rr[0], h6, h11a, h11, h14, hn, bal, pay_over, pay, bal2, it["6"]["status"]))

# ---- W15 the cron's tick: nothing while OFF; alerts while ON, once; Dr Bhawna's desk and the timeline
setv("lab.journey.on", "0")
tk0 = J.tick()
setv("lab.journey.on", "1")
tk1 = J.tick()
tk2 = J.tick()
c3 = J.con()
nb = len(J.alerts(c3, "bhawna"))
no = len(J.alerts(c3, "owner"))
nr = len(J.alerts(c3, "reception"))
as_("bhawna")
dk = get("/finance/lab/desk")
ps = get("/finance/lab/desk/ps")
check("W14", tk0.startswith("OFF") and tk1.startswith("TICK") and "new alerts 0 " in tk2 and " to correct " in tk1 and nb >= 1 and
      no >= 1 and nr >= 1 and dk[0] == 200 and " late</span>" in dk[1] and "Received" in dk[1] and "Labmate entry" in dk[1]
      and "Printed" in dk[1] and "Differences" not in dk[1] and ps[0] == 200 and "in hand 48" in ps[1] and "Approve" in ps[1],
      (tk0, tk1, tk2, nb, no, nr, dk[0], ps[0]))

# ---- W16 the desk's taps; the roles kept apart on the api
dsign = post({"a": "tap", "k": "signed", "sid": it["14"]["sid"], "bk": it["14"]["bkey"]})
spid = J.ps_spoilt_open(J.con())[0]["id"]
appr = post({"a": "ps", "k": "approve", "ref": spid})
appr2 = post({"a": "ps", "k": "approve", "ref": spid})
dsave = post({"a": "save", "kind": "lab", "day": D0, "lab": "40", "slip": "8250"})
as_("ranjit")
lsave = post({"a": "save", "kind": "lab", "day": D0, "lab": "40", "slip": "8250"})
lsign = post({"a": "tap", "k": "signed", "sid": it["14"]["sid"]})
as_("shivani")
rok = post({"a": "tap", "k": "lab_ok", "sid": it["15"]["sid"]})
as_("ravi")
xx = post({"a": "tap", "k": "lab_ok", "sid": it["15"]["sid"]})
check("W15", dsign[1].get("ok") and appr[1].get("ok") and not appr2[1].get("ok") and dsave[0] == 403 and
      lsave[0] == 403 and lsign[0] == 403 and rok[0] == 403 and xx[0] == 403, (dsign, appr, appr2, dsave, lsave, lsign,
                                                                             rok, xx))

# ---- W17 his check page: tiles, the rows coloured, the bulk never on it; owner only
as_("manoj")
ck = get("/finance/lab/check")
as_("bhawna")
ck2 = get("/finance/lab/check")
tiles, rows, seq = J.day_check(J.con(), D0)
colors = {r["lab_no"]: r["color"] for r in rows}
check("W16", ck[0] == 200 and ck2[0] == 403 and "Ayushman sugar tests today" in ck[1] and tiles["patients"] == 15 and
      sum(tiles["bulk"].values()) == 3 and colors.get("9") == "red" and colors.get("12") == "amber" and
      colors.get("15") == "green" and colors.get("16") == "grey" and   # S1308 copy: Labmate leads (S1309), no entry = grey "MADE UP BULK" not in ck[1] and
      "edit(s) after print" in ck[1], (ck[0], ck2[0], tiles, colors))

# ---- W18 slip books: a new book named from its first number; find a slip; a cancelled slip
as_("shivani")
nb1 = post({"a": "book_add", "first": "8001"})
nb2 = post({"a": "book_add", "first": "7850"})
bk = get("/finance/lab/r/books?q=7999")
sc = post({"a": "slip_cancel", "slip": "7999"})
bk2 = get("/finance/lab/r/books")
check("W17", nb1[1].get("ok") and "Dr Anju" in nb1[1].get("said", "") and "8001–8100" in nb1[1].get("said", "") and
      not nb2[1].get("ok") and bk[0] == 200 and "किसी एंट्री में नहीं" in bk[1] and sc[1].get("ok") and
      "कैंसल 1" in bk2[1], (nb1, nb2, bk[0], sc))

# ---- W19 Labmate never written; the journey writes only its own tables
M1 = lm_md5()
c4 = sqlite3.connect(os.environ["LAB_DB"])
mine = set(r[0] for r in c4.execute("SELECT name FROM sqlite_master WHERE type='table'"))
check("W18", M1 == M0 and set(J.OWN_TABLES) <= mine, (M0, M1, sorted(mine)))

# ---- W20 a fresh process: the switch OFF puts every old page back exactly
setv("lab.journey.on", "0")
as_("manoj")
o1 = get("/finance/lab/aaya")
as_("ranjit")
o2 = get("/finance/lab/subah")
as_("shivani")
o3 = get("/finance/lab/r")
check("W19", o1[0] == 200 and "class='tabs'" not in o2[1] and o3[0] == 403, (o1[0], o2[0], o3[0]))

# ---- W20 S1286: the bill's tests as BILLED -- a package with its members and group codes is one line, named
J._TM["sig"] = None
cw = J.con()
t17 = J.tests_of(cw, "labpc", "r17")
t18 = J.tests_of(cw, "labpc", "r18")
i17 = [d for d in J.items(cw, D0) if d["lab_no"] == "17"][0]
cw.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, net, cancelled, type) VALUES"
           " ('labpc', 'ry5', ?, '5', 'MADE UP YESTERDAY', '1 NKP', 300, 0, '1')", (D1 + " 00:00:00",))
cw.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc', 'ry5', 'G00S01T09')")
cw.execute("INSERT INTO lm_activity (source, id, at, login, act, refno, srlno) VALUES ('labpc', 990, ?, 'AAR', 'A',"
           " 'ry5', '5')", (D1 + " 13:00:00",))
cw.commit()
as_("manoj")
setv("lab.journey.on", "1")
lpx = get("/finance/lab/pending")
check("W20", [x[1] for x in t17] == ["COMPLETE HAEMOGRAM"] and t17[0][2] == 2 and [x[1] for x in t18] == ["T.S.H."]
      and t18[0][2] == 4 and i17["hours"] == 2 and "COMPLETE HAEMOGRAM" in lpx[1] and "G01S01T02" not in lpx[1] and "1:00 pm" in lpx[1],
      (t17, t18, i17["hours"]))
setv("lab.journey.on", "0")

# ---- W21 S1288: a package member that is a subgroup takes its parts with it; a subgroup billed whole is one line;
#      Labmate's comment lines off
t19 = J.tests_of(cw, "labpc", "r19")
t20 = J.tests_of(cw, "labpc", "r20")
check("W21", [x[1] for x in t19] == ["COMPLETE HAEMOGRAM"] and [x[1] for x in t20] == ["Urine R/M"], (t19, t20))

# ---- W22 S1291 (F-2150): the SRL section holds only a test the masters list marks SRL, or one tapped "SRL को भेजा";
#      a 48-hour in-house culture stays on the lab's own list (with the tap offered), and the 72-hour Vitamin D too
with open(os.environ["LAB_MASTERS_SRC"], "w", encoding="utf-8") as fh:
    json.dump({"tat": {"rows": [{"name": "HISTOPATHOLOGY", "by": "SRL (outside lab)"},
                                {"name": "URINE CULTURE", "by": "NK lab"}]}}, fh)
cw.execute("INSERT INTO test_master VALUES ('labpc', 'G09S01T01', ?, '2026-12-01')",
           (json.dumps({"tcode": "G09S01T01", "tname": "URINE CULTURE", "reptday": "2"}),))
cw.execute("INSERT INTO test_master VALUES ('labpc', 'G10S01T01', ?, '2026-12-01')",
           (json.dumps({"tcode": "G10S01T01", "tname": "HISTOPATHOLOGY", "reptday": "0"}),))
for k, (srl, nm, code) in enumerate((("21", "MADE UP CULTURE", "G09S01T01"), ("22", "MADE UP BIOPSY", "G10S01T01"))):
    cw.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, net, cancelled, type) VALUES"
               " ('labpc', ?, ?, ?, ?, '1 NKP', 900, 0, '1')", ("r" + srl, D0 + " 00:00:00", srl, nm))
    cw.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc', ?, ?)", ("r" + srl, code))
    cw.execute("INSERT INTO lm_activity (source, id, at, login, act, refno, srlno) VALUES ('labpc', ?, ?, 'AAR', 'A', ?, ?)",
               (995 + k, ago(1, 0), "r" + srl, srl))
cw.commit()
J._TM["sig"] = None
J._TAT["sig"] = None
setv("lab.journey.on", "1")


def srl_part(html):
    h = "बाहर भेजी / बाकी रिपोर्ट"
    return (html.split(h, 1)[1] if h in html else ""), html.split(h, 1)[0]


as_("sukhveer")
p1 = get("/finance/lab/pending")
out1, rest1 = srl_part(p1[1])
iz = {d["lab_no"]: d for d in J.items(J.con(), D0)}
cul_row = out1.split("MADE UP CULTURE", 1)[1].split("<div class='kr'", 1)[0] if "MADE UP CULTURE" in out1 else ""   # S1427: a culture goes out by the finder's list
tap = post({"a": "tap", "k": "srl_sent", "sid": iz["21"]["sid"], "bk": iz["21"]["bkey"]})
p2 = get("/finance/lab/pending")
out2, rest2 = srl_part(p2[1])
check("W22", p1[0] == 200 and iz["22"]["sent_out"] and iz["21"]["sent_out"] and not iz["7"]["sent_out"] and
      iz["21"]["hours"] >= 24 and iz["7"]["hours"] >= 24 and "MADE UP BIOPSY" in out1 and
      "MADE UP CULTURE" in out1 and "MADE UP GEETA" not in out1 and "MADE UP CULTURE" not in rest1 and
      "MADE UP GEETA" in rest1 and "a:'place'" in _h.unescape(cul_row) and tap[1].get("ok") and "MADE UP CULTURE" in out2 and
      "MADE UP CULTURE" not in rest2 and "MADE UP BIOPSY" in out2 and "MADE UP GEETA" not in out2,
      (p1[0], iz["22"]["sent_out"], iz["21"]["sent_out"], iz["7"]["sent_out"], iz["21"]["hours"], iz["7"]["hours"],
       "BIOPSY" in out1, "CULTURE" in out1, "GEETA" in out1, bool(cul_row), tap, "CULTURE" in out2))
setv("lab.journey.on", "0")

print("WALK %d/%d" % (sum(RES), len(RES)))
