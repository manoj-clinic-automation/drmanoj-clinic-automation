#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""walk_s1468.py <finance dir> <finance.db> -- a lab report finds its patient by itself or by one tap, over made-up rows. From the real database only the table SHAPES and the
price list are read (read only); every patient here is made up. Prints one line a check and RESULT S1468 n/n."""
import datetime as dt
import json
import os
import re
import sqlite3
import sys
import tempfile

D, SRC = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, D)
TMP = tempfile.mkdtemp()
DB = os.path.join(TMP, "w.db")
N = [0, 0]


def ck(name, ok, why=""):
    N[1] += 1
    N[0] += 1 if ok else 0
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else "  -- %s" % str(why)[:200]))


def safe(name, fn):
    try:
        r = fn()
        ck(name, r is True, r)
    except Exception as ex:                              # noqa: BLE001
        ck(name, False, "%s %s" % (type(ex).__name__, ex))


src = sqlite3.connect("file:%s?mode=ro" % SRC, uri=True)
b = sqlite3.connect(DB)
for (q,) in src.execute("SELECT sql FROM sqlite_master WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%' ORDER BY type='index', type='trigger', type='view'"):
    try:
        b.execute(q)
    except sqlite3.Error:
        pass
for t in ("slip_book",):
    rs = src.execute("SELECT * FROM " + t).fetchall()
    if rs:
        b.executemany("INSERT INTO %s VALUES (%s)" % (t, ",".join("?" * len(rs[0]))), rs)
src.close()
b.execute("UPDATE slip_book SET first_no=1, last_no=99999, start_no=500 WHERE series='opd'")
b.execute("UPDATE slip_book SET first_no=1, last_no=99999, start_no=100 WHERE series='xp'")
b.commit()
b.close()


def con():
    c = sqlite3.connect(DB, timeout=8)
    c.row_factory = sqlite3.Row
    return c


from flask import Flask, request                                     # noqa: E402
app = Flask("walk")


def req(*roles, **kw):
    u = request.headers.get("X-U") or "manoj"
    if u == "nobody":
        return None, ("no", 403)
    r = ["checker"] if u == "manoj" else ["maker"]
    return ({"user": u, "roles": r}, None) if set(r) & set(roles) else (None, ("no", 403))


import slip_log as SL                                               # noqa: E402
import owner_sheets as OS                                           # noqa: E402
SL.init(app, con, req, lambda *a, **k: None)
import parchi_desk as PD                                            # noqa: E402
if "parchi_desk" not in app.blueprints:
    PD.init(app, con, req, lambda *a, **k: None)
OS.init(app, con, req, lambda *a, **k: None)
C = app.test_client()
os.environ["FINANCE_CRON_TOKEN"] = "walk-token"
import check_screens as CS                                           # noqa: E402
g = con()
SL.ensure(g)
SL.blood_ensure(g)
SL.pend_ensure(g)
(getattr(SL, "_s1462_ensure", None) or SL.noid_ensure)(g)
for t_ in ("record_file", "lab_report", "lab_noid", "lab_hold", "pend_mark", "blood_order", "patient_visit"):
    g.execute("DELETE FROM " + t_)
NOW = SL._now()
ago = lambda n, hm="12:00:00": (NOW.date() - dt.timedelta(days=n)).isoformat() + (" " + hm if hm else "")          # noqa: E731
P, B = "/finance/slips/pending", "/finance/slips/deskplace"


def patient(cid, nm, seen=40):
    g.execute("INSERT INTO patient_ref(clinic_id,name,first_seen,last_seen) VALUES (?,?,?,?)", (cid, nm, ago(seen, ""), ago(seen, "")))


VC = [(r[1], r[2], r[3], r[4], r[5]) for r in g.execute("PRAGMA table_info(patient_visit)")]


def visit(cid, n):
    d = {"clinic_id": cid, "visit_date": ago(n, "")}
    for c, ty, nn, df, pk in VC:
        if nn and df is None and c not in d and not (pk and "INT" in (ty or "").upper()):
            d[c] = 0 if "INT" in (ty or "").upper() else "x%s%s" % (cid, n)
    g.execute("INSERT INTO patient_visit(%s) VALUES (%s)" % (",".join(d), ",".join("?" * len(d))), list(d.values()))


def noid(msg, nm, n):
    g.execute("INSERT INTO lab_noid(msg_id,name,received_at,pushed_at) VALUES (?,?,?,?)", (msg, nm, ago(n), ago(n)))


def report(msg, cid, nm, n):
    g.execute("INSERT INTO lab_report(msg_id,clinic_id,received_at,pushed_at) VALUES (?,?,?,?)", (msg, cid, ago(n), ago(n)))
    g.execute("INSERT INTO record_file(clinic_id,kind,day,drive_id,file_name,mime,bytes,source,source_ref,note,added_by,added_at) VALUES (?,'blood',?,?,?,'',1,'lab_mail',?,'','mailbox',?)",
              (cid, ago(n, ""), "drive_" + msg + "0000000", "%s · %s · %s · Blood report.pdf" % (ago(n, ""), cid, nm), msg + "#drive_" + msg, ago(n)))


for c_, n_ in (("7001", "Anand Namoona"), ("7002", "Bimal Trial"), ("7003", "Chetan Sample"), ("7004", "Chetan Sample"), ("7005", "Dinesh Pratik"), ("7006", "Esha Udaharan"), ("7007", "Farida Begamx"), ("7008", "Farida Khatunx"),
               ("7009", "Gopal"), ("7100", "Harish Walkin"), ("7011", "Indu Nakal"), ("7012", "Jaya Ek"), ("701", "Kiran Shabd")):
    patient(c_, n_)
visit("7001", 9)                                                     # Anand came the day of his report: alone with the whole name
visit("7003", 8)                                                     # Chetan: two patients of one name -- asked
visit("7005", 25)                                                    # Dinesh: the only one of the name, came four days before -- asked
visit("7007", 10)
visit("7009", 9)
visit("7008", 10)
noid("a1", "MR. ANAND NAMOONA", 9)
noid("a2", "MR. CHETAN SAMPLE", 8)
noid("a3", "MR. DINESH PRATIK", 21)
noid("a4", "MRS. ESHA UDAHARAN ( 70061", 20)                          # one digit too many, the bracket not closed
noid("a5", "MRS. FARIDA", 10)                                         # two who came: tap the right one
noid("a6", "MR. ZUBIN QADRI", 30)                                     # nobody
noid("a7", "MR. GOPAL", 9)                                            # one word: never by itself
noid("a8", "MR. KIRAN SHABD ( 7001", 9)                                # the lab wrote another patient's ID: never by the name alone
report("b1", "7100", "MR. HARISH WALKIN", 2)                          # no blood slip: the record has it, nobody is asked
report("b2", "70122", "MRS. JAYA EK", 3)                              # an ID that is nobody's, one digit too many
report("b3", "7002", "MRS. JAYA EK", 4)                               # another patient's ID: held, asked
report("b4", "7105", "MR. KAMAL NAYA", 0)                             # today's new patient, not in the list yet: not held
g.commit()


def get(p, u="manoj"):
    return C.get(p, headers={"X-U": u})


def post(msg, to, u="shivani", door="name", **k):
    r_ = C.post(P + "/" + door, data=dict(msg=msg, to=to, **k), headers={"X-U": u})
    return r_.status_code, r_.headers.get("Location", "")


row = lambda m, t="lab_noid": dict(con().execute("SELECT * FROM %s WHERE msg_id=?" % t, (m,)).fetchone() or {})             # noqa: E731
files = lambda m: [(r[0], r[1]) for r in con().execute("SELECT clinic_id,state FROM record_file WHERE source_ref LIKE ?", (m + "#%",))]            # noqa: E731
rep = lambda m: [r[0] for r in con().execute("SELECT clinic_id FROM lab_report WHERE msg_id=?", (m,))]             # noqa: E731


def txt(h):
    h = re.sub(r"(?s)<(script|style)[^>]*>.*?</\1>", " ", h[h.find("<body"):])
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " | ", h))


def card(h, name):
    i = h.find("<b>%s</b>" % name)
    j = h.find('<div class="lrow miss"', i)
    return h[i:j if j > 0 else h.find("</section>", i)] if i >= 0 else ""


st = get(P, "shivani").get_data(as_text=True)
his = get(B + "?desk=pending").get_data(as_text=True)
# ---- by itself
safe("the whole name, alone, and the visit that day: placed by itself", lambda: (row("a1")["clinic_id"], row("a1")["how"], row("a1")["by_user"]) == ("7001", "auto", "visit") and rep("a1") == ["7001"])
safe("one digit too many, nobody's ID: placed by itself", lambda: (row("a4")["clinic_id"], row("a4")["by_user"]) == ("7006", "digit"))
safe("two patients of one name: not by itself", lambda: row("a2")["clinic_id"] == "" and row("a2")["how"] == "")
safe("the visit four days off: not by itself", lambda: row("a3")["clinic_id"] == "")
safe("one word alone: not by itself", lambda: row("a7")["clinic_id"] == "")
safe("the lab wrote another patient's ID: not by the name", lambda: row("a8")["clinic_id"] == "")
safe("a report under nobody's ID, one digit too many: moved by itself, its file with it", lambda: row("b2", "lab_hold")["state"] == "moved" and files("b2") == [("7012", "ok")] and rep("b2") == ["7012"])
safe("another patient's ID: held and asked as before", lambda: row("b3", "lab_hold")["state"] == "held" and files("b3") == [("7002", "void")])
safe("today's new patient is not held", lambda: row("b4", "lab_hold") == {} and files("b4") == [("7105", "ok")])
# ---- nobody is asked about a report with no slip
safe("no slip: nobody asked, the report stays in the record", lambda: "Harish Walkin" not in st and "test likha nahi" not in st and "no blood slip" not in his and files("b1") == [("7100", "ok")])
safe("the counts say none", lambda: SL.pending_counts(con())["orphans"] == 0)
# ---- the one box
safe("one box: the six with no ID and the held one", lambda: "Report kis ki hai? · 7" in st and "Whose report is it? · 7" in his and "ID nahi likha" not in st and "no clinic ID<" not in his)
safe("one likely patient: a yes or no", lambda: "Is it the report of Dinesh Pratik · 7005?" in card(his, "MR. DINESH PRATIK") and "Yes, this patient" in card(his, "MR. DINESH PRATIK"))
safe("two: tap the right name", lambda: all(x in card(st, "MRS. FARIDA") for x in ("Sahi naam dabayein", 'value="7007"', 'value="7008"')))
safe("nobody: the ID box and Not ours", lambda: "No patient was found" in card(his, "MR. ZUBIN QADRI") and 'value="gone"' in card(his, "MR. ZUBIN QADRI") and 'value="typed"' in card(his, "MR. ZUBIN QADRI"))
HINDI = re.compile(r"\b(baaki|nahi|aayi|aaye|likha|likhi|ki|ka|ke|hai|mein|mareez|parchi|naam|kal|aur|ko|ho|der|gayi|haan|wapas|hamara|yahi|sahi|aapne|apne|yeh)\b", re.I)
safe("his page wholly in English", lambda: [w for w in txt(his).split("|") if HINDI.search(w)] == [] or [w for w in txt(his).split("|") if HINDI.search(w)][:4])
safe("his buttons answer to the same doors", lambda: his.count('action="%s/name"' % P) >= 5 and 'action="%s/hold"' % P in his)
safe("placed by itself, shown with Undo", lambda: "Put on the right patient · 3" in his and "by itself" in his and 'value="undo">Undo' in his)
# ---- one tap, by anyone
s1, l1 = post("a3", "7005", "manoj")
safe("his tap places it", lambda: s1 == 303 and "Dinesh+Pratik" in l1.replace("%20", "+") and row("a3")["how"] == "pick" and row("a3")["by_user"] == "manoj" and rep("a3") == ["7005"])
post("a5", "7008", "shivani")
safe("reception's tap places it", lambda: row("a5")["clinic_id"] == "7008")
s2, l2 = post("a5", "7007", "manoj")
safe("a second tap changes nothing", lambda: row("a5")["clinic_id"] == "7008" and "already" in l2)
safe("the typed ID", lambda: post("a2", "typed", typed="7004")[0] == 303 and row("a2")["clinic_id"] == "7004")
safe("an ID of nobody is refused", lambda: "err=" in post("a7", "typed", typed="9999")[1] and row("a7")["clinic_id"] == "")
safe("Not ours", lambda: post("a6", "gone", "manoj")[0] == 303 and row("a6")["how"] == "gone" and "ZUBIN" in get(P, "shivani").get_data(as_text=True).split("Sahi mareez par")[1])
safe("a login with no role is refused", lambda: post("a7", "7009", "nobody")[0] == 403 and row("a7")["clinic_id"] == "")
safe("the held one by his tap", lambda: post("b3", "7012", "manoj", "hold")[0] == 303 and files("b3") == [("7012", "ok")])
# ---- Undo
g.execute("INSERT INTO record_file(clinic_id,kind,day,drive_id,file_name,mime,bytes,source,source_ref,note,added_by,added_at) VALUES ('7001','blood',?,'drive_a10000000','x · 7001 · MR. ANAND NAMOONA · Blood report.pdf','',1,'lab_mail','a1#drive_a1','','mailbox',?)", (ago(9, ""), ago(0)))
g.commit()
post("a1", "undo", "manoj")
safe("Undo: out of that record, its file waits, asked again", lambda: row("a1")["how"] == "" and files("a1") == [("7001", "void")] and rep("a1") == [] and "ANAND NAMOONA" in get(B + "?desk=pending").get_data(as_text=True))
SL._s1468_seen.clear()
get(P, "shivani")
safe("never placed by itself again", lambda: row("a1")["clinic_id"] == "")
post("a1", "7002")
safe("then the right patient: the file goes with it", lambda: files("a1") == [("7002", "ok")] and rep("a1") == ["7002"])
post("b2", "undo", "manoj", "hold")
get(P, "shivani")
safe("Undo of a moved one: held, not moved again by itself", lambda: row("b2", "lab_hold")["state"] == "held" and files("b2") == [("70122", "void")] and "which is no patient" in get(B + "?desk=pending").get_data(as_text=True))
# ---- the mailbox
H = {"X-Finance-Cron": "walk-token"}
door = lambda **k: C.post("/finance/slips/api/lab-noid", json=k, headers=H).get_json()                             # noqa: E731
visit("7011", 0)
g.commit()
safe("a fresh mail with no ID, sure: answered at once", lambda: door(reports=[dict(msg_id="c1", name="MRS. INDU NAKAL", received_at=ago(0))])["reports"][0]["clinic_id"] == "7011")
safe("one taken back is not answered", lambda: post("c1", "undo")[0] == 303 and door(reports=[dict(msg_id="c1", name="MRS. INDU NAKAL", received_at=ago(0))])["reports"][0]["clinic_id"] == "")
post("c1", "7011")
lt = door(reports=[], late=1)["late"]
safe("the late ones named by id: answered, old, no PDF yet", lambda: {x["msg_id"] for x in lt} == {"a2", "a3", "a4", "a5"} and all(x["clinic_id"] for x in lt) or lt)
safe("without 'late' the answer is as it was", lambda: set(door(reports=[])) == {"ok", "reports"})
safe("no token, no answer", lambda: C.post("/finance/slips/api/lab-noid", json=dict(reports=[], late=1)).status_code == 401)
SL.patient_was = SL.patient
safe("Check's 'filed by themselves' says why", lambda: "full name, and the visit that day" in open(CS.__file__, encoding="utf-8").read())
for f in os.listdir(TMP):
    os.remove(os.path.join(TMP, f))
os.rmdir(TMP)
print("RESULT S1468 %d/%d" % tuple(N))
