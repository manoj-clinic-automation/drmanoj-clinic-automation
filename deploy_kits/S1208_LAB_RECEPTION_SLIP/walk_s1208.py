#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1208.py -- S1208_LAB_RECEPTION_SLIP. Walks the kit's files on a MADE-UP lab.db and finance db through the real
Flask mount (lab_door.init on a Flask app, as finance_app does). No server file, no real data.
  python3 walk_s1208.py <the kit's to/ folder>   -> one line per check, last 'WALK n/m'.
control_s1208.py runs this walk on copies of the kit with one rule broken in each; every one must go red."""
import datetime as dt
import hashlib
import json
import os
import sqlite3
import sys
import tempfile

TO = os.path.abspath(sys.argv[1])
TMP = tempfile.mkdtemp(prefix="w1208_")
os.environ["LAB_HOME"] = TMP
os.environ["LAB_DB"] = os.path.join(TMP, "lab.db")
os.environ["LAB_KEYS"] = os.path.join(TMP, "none.txt")
sys.path.insert(0, TO)
RES = []


def check(name, ok, why=""):
    RES.append(bool(ok))
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:260]))


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
T = dt.datetime.now(IST).date()
D0, D1, D3 = T.isoformat(), (T - dt.timedelta(days=1)).isoformat(), (T - dt.timedelta(days=3)).isoformat()

# ------------------------------------------------------------------ made-up finance db + the current user
FDB = os.path.join(TMP, "finance.db")
f = sqlite3.connect(FDB, check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [("darpan.owners", "manoj"), ("lab.staff.on", "1"),
                                                         ("lab.staff.logins", "ranjeet,sukhveer"), ("lab.reception.on", "0")])
f.commit()
WHO = {"user": ""}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
sys.modules["finance_app"] = fa


def setv(k, v):
    f.execute("INSERT OR REPLACE INTO setting VALUES (?,?,NULL)", (k, v))
    f.commit()


# ------------------------------------------------------------------ made-up lab.db (bills as lab_reader makes them)
L = sqlite3.connect(os.environ["LAB_DB"])
L.execute("CREATE TABLE bills (source TEXT, refno TEXT, bill_date TEXT, fy TEXT, srlno TEXT, name TEXT, age TEXT, sex TEXT,"
          " company TEXT, refby TEXT, p_charge REAL, disc REAL, net REAL, receipt REAL, bal REAL, oth_refno TEXT, ipd_no TEXT,"
          " cancelled INTEGER, type TEXT, raw TEXT, asof TEXT, copy TEXT, first_copy TEXT, req_no TEXT,"
          " PRIMARY KEY (source, refno))")
B = [("labpc", "a15", D0, "15", "MADE UP FIFTEEN", "8215", 0), ("labpc", "a16", D0, "16", "MADE UP SIXTEEN", None, 0),
     ("labpc", "a17", D0, "17", "MADE UP SEVENTEEN", "8299", 0), ("labpc", "a20", D0, "20", "MADE UP <script>x</script>", None, 0),
     ("labpc", "a21", D0, "21", "MADE UP CANCELLED", None, 1), ("dthpc", "d20", D0, "22", "MADE UP DTH", None, 0),
     ("labpc", "y3", D1, "3", "MADE UP YESTERDAY", "8219", 0), ("labpc", "y4", D1, "4", "MADE UP Y FOUR", None, 0)]
for s, r, d, srl, nm, rq, cx in B:
    L.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, net, cancelled, req_no, company) VALUES"
              " (?,?,?,?,?,500,?,?,'LAB CASH')", (s, r, d, srl, nm, cx, rq))
L.commit()
L.close()


def bills_md5():
    c = sqlite3.connect(os.environ["LAB_DB"])
    r = hashlib.md5(json.dumps(c.execute("SELECT * FROM bills ORDER BY source, refno").fetchall()).encode()).hexdigest()
    c.close()
    return r


M0 = bills_md5()

from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402

app = Flask("w1208")
lab_door.init(app, lambda: f)
cl = app.test_client()
rules = set(r.rule for r in app.url_map.iter_rules())
check("R1", lab_door.S1208_FAILED is None and {"/finance/lab/aaya", "/finance/lab/aaya/api", "/finance/lab/slips"} <= rules
      and "/finance/lab/subah" in rules, (lab_door.S1208_FAILED, sorted(x for x in rules if "/lab/" in x)))


def as_(u):
    WHO["user"] = u


def get(p):
    r = cl.get(p)
    return r.status_code, r.get_data(as_text=True)


def post(j):
    r = cl.post("/finance/lab/aaya/api", data=json.dumps(j), content_type="application/json")
    return r.status_code, (r.get_json(silent=True) or {})


# ---- the gate
as_("")
a = get("/finance/lab/aaya")[0]
as_("ravi")
setv("lab.reception.on", "1")
b = get("/finance/lab/aaya")[0]
as_("ranjeet")
setv("lab.reception.on", "0")
c0 = get("/finance/lab/aaya")[0]
setv("lab.reception.on", "1")
c1 = get("/finance/lab/aaya")[0]
as_("manoj")
setv("lab.reception.on", "0")
o = get("/finance/lab/aaya")[0]
setv("lab.reception.on", "1")
check("R2", (a, b, c0, c1, o) == (403, 403, 403, 200, 200), "no login / other / staff off / staff on / owner off: %s"
      % ((a, b, c0, c1, o),))
setv("lab.reception.logins", "shivani")
as_("ranjeet")
x1 = get("/finance/lab/aaya")[0]
as_("shivani")
x2 = get("/finance/lab/aaya")[0]
setv("lab.reception.logins", "")
as_("ranjeet")
x3 = get("/finance/lab/aaya")[0]
check("R3", (x1, x2, x3) == (403, 200, 200), "lab.reception.logins overrides; empty falls back to lab.staff.logins: %s"
      % ((x1, x2, x3),))
as_("ravi")
check("R4", post({"act": "save", "day": D0, "slip": "8215", "lab": "15"})[0] == 403, "a stranger's save not refused")

# ---- saving
as_("ranjeet")
s1 = post({"act": "save", "day": D0, "slip": "8215", "lab": "15", "urgent": 1})
L = sqlite3.connect(os.environ["LAB_DB"])
row = L.execute("SELECT day, lab_no, slip_no, book, urgent, who FROM lab_reception").fetchall()
check("R5", s1 == (200, {"ok": True}) and row == [(D0, "15", "8215", "Lab counter", 1, "ranjeet")], (s1, row))
e1 = post({"act": "save", "day": D0, "slip": "8215", "lab": "30"})
e2 = post({"act": "save", "day": D0, "slip": "8230", "lab": "15"})
e3 = post({"act": "save", "day": D0, "slip": "82a5", "lab": "31"})
e4 = post({"act": "save", "day": D0, "slip": "8231", "lab": "0"})
e5 = post({"act": "save", "day": D3, "slip": "8232", "lab": "32"})
check("R6", [e[0] for e in (e1, e2, e3, e4, e5)] == [400] * 5 and "लैब नं. 15" in e1[1].get("error", "")
      and "स्लिप 8215" in e2[1].get("error", ""), "a slip used twice / a Lab No. twice a day / bad numbers / 3 days back: %s"
      % ([e[1] for e in (e1, e2, e3, e4, e5)],))
for sl, lb in (("8216", "16"), ("8217", "17"), ("8218", "18"), ("8219", "19")):
    post({"act": "save", "day": D0, "slip": sl, "lab": lb})
st, h = get("/finance/lab/aaya")
blk = {k: h[h.find("लैब नं. %s</b>" % k):h.find("लैब नं. %s</b>" % k) + 900] for k in ("15", "16", "17", "18", "19")}
check("R7", st == 200 and "Labmate में मिला ✓" in blk["15"] and "यहाँ से जुड़ गया" in blk["16"]
      and "Labmate में स्लिप 8299 लिखा है" in blk["17"] and "Labmate में अभी नहीं" in blk["18"]
      and "लैब नं. 3 (" in blk["19"] and "URGENT" in blk["15"] and "लैब काउंटर" in blk["15"],
      "each entry judged against Labmate: %s" % {k: v[:200] for k, v in blk.items()})
miss = h[h.find("स्लिप नं. कहीं नहीं"):h.find("की एंट्री</h2>")]
check("R8", "लैब नं. 20" in miss and "लैब नं. 15" not in miss and "लैब नं. 21" not in miss and "लैब नं. 22" not in miss
      and "&lt;script&gt;" in miss and "<script>x" not in h, "the day's Labmate bills with no slip anywhere (lab PC, not "
      "cancelled), names escaped: %s" % miss[:400])
check("R9", "आज · 5 एंट्री · Labmate से जुड़ीं 2" in h and "देखिए 2" in h, "the day line: %s" % h[h.find("आज ·"):h.find("आज ·") + 160])
s20 = post({"act": "save", "day": D0, "slip": "8220", "lab": "20"})
h2 = get("/finance/lab/aaya")[1]
check("R10", s20[1].get("ok") and "स्लिप नं. कहीं नहीं" not in h2, "a slip typed from the missing list clears it: %s" % (s20,))

# ---- cancelling
L = sqlite3.connect(os.environ["LAB_DB"])
i18 = L.execute("SELECT id FROM lab_reception WHERE lab_no='18'").fetchone()[0]
L.close()
as_("sukhveer")
cx1 = post({"act": "cancel", "id": i18})
as_("ranjeet")
cx2 = post({"act": "cancel", "id": i18})
re1 = post({"act": "save", "day": D0, "slip": "8218", "lab": "18"})
L = sqlite3.connect(os.environ["LAB_DB"])
i19 = L.execute("SELECT id FROM lab_reception WHERE lab_no='19'").fetchone()[0]
L.execute("UPDATE lab_reception SET at=? WHERE id=?", ((dt.datetime.now(IST) - dt.timedelta(hours=25)).strftime("%Y-%m-%d %H:%M:%S"), i19))
L.commit()
L.close()
cx3 = post({"act": "cancel", "id": i19})
as_("manoj")
cx4 = post({"act": "cancel", "id": i19})
check("R11", cx1[0] == 400 and cx2[1].get("ok") and re1[1].get("ok") and cx3[0] == 400 and cx4[1].get("ok"),
      "another's entry refused; own within 24 h; the slip free again; staff after 24 h refused; the owner any: %s"
      % ((cx1, cx2, re1, cx3, cx4),))
as_("ranjeet")
y1 = post({"act": "save", "day": D1, "slip": "8204", "lab": "4"})
hk = get("/finance/lab/aaya?din=kal")[1]
check("R12", y1[1].get("ok") and "लैब नं. 4</b>" in hk and "लैब नं. 15</b>" not in hk and "class='on' href='/finance/lab/aaya?din=kal'" in hk,
      "yesterday's tab: %s" % (y1,))
check("R13", post({"act": "nope"})[0] == 400 and cl.post("/finance/lab/aaya/api", data="x").status_code == 400,
      "unknown act / not JSON")

# ---- the owner's check
as_("ranjeet")
k1 = get("/finance/lab/slips")[0]
as_("manoj")
k2, hc = get("/finance/lab/slips")
row0 = hc[hc.find("<tr><td>%s/%s" % (D0[8:10], D0[5:7])) if False else hc.find("<tr><td>%s" % D0[8:10]):][:200]
check("R14", k1 == 403 and k2 == 200 and "Labmate slip 8299 . reception slip 8217" in hc and "To act on" in hc
      and "<td>Lab counter</td><td>8200–8299</td>" in hc, "staff 403 / owner 200 / the difference listed: %s" % hc[-900:])
check("R15", "<td>4</td><td>1</td><td>0</td><td>2</td><td class='r'>1</td><td class=''>0</td><td>1</td>" in hc,
      "today's counts (4 bills: both 1 . Labmate only 0 . reception only 2 . different 1 . none 0 . waiting 1 -- 19 cancelled): %s"
      % hc[hc.find("Per day"):hc.find("Per day") + 700])

# ---- Labmate never written; without S1207's column
check("R16", bills_md5() == M0, "the bills table changed")
L = sqlite3.connect(os.environ["LAB_DB"])
L.execute("ALTER TABLE bills RENAME TO bills_full")
L.execute("CREATE TABLE bills AS SELECT source, refno, bill_date, srlno, name, net, cancelled, company FROM bills_full")
L.commit()
L.close()
as_("ranjeet")
st3, h3 = get("/finance/lab/aaya")
as_("manoj")
st4 = get("/finance/lab/slips")[0]
check("R17", st3 == 200 and st4 == 200 and "Labmate में मिला ✓" not in h3 and "यहाँ से जुड़ गया" in h3,
      "before S1207's column: the pages still answer, nothing claims a Labmate match: %s %s" % (st3, st4))

# ---- the staff morning list carries the door
import lab_staff                                                          # noqa: E402
src = open(os.path.join(TO, "lab_staff.py"), encoding="utf-8").read()
check("R18", src.count("href='/finance/lab/aaya'") == 1 and lab_staff.KIT == "S1198_LAB_STAFF_APP",
      "the morning list's link to the reception page")
print("WALK %d/%d" % (sum(RES), len(RES)))
