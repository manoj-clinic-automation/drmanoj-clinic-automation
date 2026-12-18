#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""walk_s1467.py <finance dir> <finance.db> -- Reports pending as the slip desk's third tab, over made-up rows. From the real database only the table SHAPES and the
price list are read (read only); every patient here is made up. Prints one line a check and RESULT S1467 n/n."""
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
for t in ("owner_service", "xf_study", "slip_book"):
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
g = con()
SL.ensure(g)
SL.blood_ensure(g)
SL.pend_ensure(g)
g.commit()
P, B = "/finance/slips/pending", "/finance/slips/deskplace"


def get(p, u="manoj"):
    return C.get(p, headers={"X-U": u})


def txt(h):
    h = re.sub(r"(?s)<(script|style)[^>]*>.*?</\1>", " ", h[h.find("<body"):])
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " | ", h)).replace("&quot;", '"').replace("&#39;", "'")


HINDI = re.compile(r"\b(baaki|baad|nahi|aayi|aaya|likha|likhi|ki|ka|ke|hai|hain|mein|mareez|parchi|naam|kal|aur|ko|ho|der|gayi|daali|bheja|tha|thi|par|jis|wahi|galat|dekhein|intezaar|chunein)\b", re.I)
D = "2026-12-1"
BL = [dict(id=1, day=D + "7", clinic_id="901", name="Anand Namoona", st="late", word="der ho gayi"), dict(id=2, day=D + "6", clinic_id="902", name="Bimal Namoona", st="nomail", word="mail bheja 08:25, nahi aaya — dobara bhejein"),
      dict(id=3, day=D + "8", clinic_id="903", name="", st="wait", word="baaki"), dict(id=4, day=D + "8", clinic_id="904", name="Chetan Namoona", st="mailed", word="mail bheja 09:10 — aane ka intezaar"),
      dict(id=5, day=D + "8", clinic_id="905", name="Dinesh Namoona", st="later", word="baad mein — 20-Dec tak")]
GOT = [dict(clinic_id="906", name="Esha Namoona", received_at=SL._today() + " 10:11:00", msg_id="m1", day=SL._today())]
ORPH = [dict(key="or:m2", day=D + "5", clinic_id="907", name="Farid Namoona")]
XR = [dict(key="x%d" % i, day=D + "7", clinic_id="90%d" % i, name="Gopal Namoona", st=st, word=w, what="Knee AP & Lateral view", slip_no=17 + i) for i, (st, w) in enumerate((
    ("wait", "photo baaki"), ("mailed", "photo mil gayi — file ho rahi hai"), ("nomail", "14:10 ko daali, file nahi hui — naam / folder dekhein"), ("mailed", "14:10 ko daali — file hone ka intezaar"), ("late", "der ho gayi")))]
ANS = [dict(XR[0], st="answered", word="X-ray nahi hua — shivani ne 17-Dec 14:20 likha (Check karein)")]
SL.blood_pending = lambda c: (list(BL), list(GOT), list(ORPH))
SL.xray_pending = lambda c: list(XR)
SL._s1029_split = lambda c: ([], list(ANS))
SL.noid_pending = lambda c: [dict(msg_id="m3", name="HARI NAMOONA", received_at=D + "4 12:00:00")]
SL.name_mismatches = lambda c: [dict(key="nm:1", clinic_id="908", our_name="Indu Namoona", day=D + "3", report_name="ISHA NAMOONA")]
BOX = []
_held = [dict(msg_id="h1", rep_name="MRS. JAYA NAMOONA", received_at=D + "2 10:00:00", sent_cid="901")]
SL.s1462_held = lambda c: list(_held)
SL._name_for = lambda c, cid, seen="": "Kavi Namoona"
g.execute("INSERT INTO lab_hold(msg_id,rep_name,received_at,sent_cid,clinic_id,state,at) VALUES ('h2','MR. LAL NAMOONA','2026-12-11 10:00:00','901','902','moved',?)", (SL._stamp(),)) if "lab_hold" in [r[0] for r in g.execute("SELECT name FROM sqlite_master")] else None
try:
    SL._s1462_ensure(g)
    if not g.execute("SELECT 1 FROM lab_hold WHERE msg_id='h2'").fetchone():
        g.execute("INSERT INTO lab_hold(msg_id,rep_name,received_at,sent_cid,clinic_id,state,at) VALUES ('h2','MR. LAL NAMOONA','2026-12-11 10:00:00','901','902','moved',?)", (SL._stamp(),))
except Exception as ex:                                  # noqa: BLE001
    print("lab_hold:", ex)
g.commit()
# ---- the way in and the way back
r = get(P)
safe("his opening of the page lands on his slip desk's tab", lambda: r.status_code == 302 and r.headers["Location"].endswith(B + "?desk=pending"))
r2 = get(P + "?t=xray&ok=Done&go=first")
safe("with its own tab and the answer kept", lambda: r2.status_code == 302 and "t=xray" in r2.headers["Location"] and "ok=Done" in r2.headers["Location"] and "go=" not in r2.headers["Location"])
safe("staff: the page as it was, no redirect", lambda: get(P, "shivani").status_code == 200 and "Report baaki" in get(P, "shivani").get_data(as_text=True) and "dp-head" not in get(P, "shivani").get_data(as_text=True))
safe("a login with no role: not sent to his desk", lambda: get(P, "nobody").status_code == 200 and "Not permitted" in get(P, "nobody").get_data(as_text=True))
safe("staff cannot open the tab", lambda: get(B + "?desk=pending", "shivani").status_code == 403)
h, x = get(B + "?desk=pending").get_data(as_text=True), get(B + "?desk=pending&t=xray").get_data(as_text=True)
for nm, p in (("blood", h), ("X-ray", x)):
    safe("%s: under the desk's header, the tab marked, the way back there" % nm, lambda: p.count("class='dp-head'") == 1 and "class='on' href='%s?desk=pending'" % B in p and "href='%s?desk=slips'" % B in p and "href='/portal'" in p)
    safe("%s: its inner tabs stay here" % nm, lambda: 'href="%s?desk=pending&amp;t=blood"' % B in p and 'href="%s?desk=pending&amp;t=xray"' % B in p and 'href="%s' % P not in p)
    bad = HINDI.findall(txt(p))
    safe("%s: every word in English" % nm, lambda: bad == [] or (bad, [w for w in txt(p).split("|") if HINDI.search(w)][:6]))
for w in ("Blood reports pending", "lab mailed at 08:25, not come", "lab mailed at 09:10, waiting for it", "put off till 20-Dec", "Whose report is it? \u00b7 1", "the lab wrote ID 901, which is Kavi Namoona", "Put on the right patient \u00b7 1",
          "the lab had written ID 901", "no ID written", "Reports that came with no blood slip", "Came yesterday and today", "Anand Namoona", "5 \u00b7 2 late"):
    safe("blood says: " + w[:40], lambda: w in txt(h) or txt(h)[:0] == "x")
for w in ("X-ray photos pending", "photo pending", "put in at 14:10 but not filed", "put in at 14:10, waiting to be filed", "photo has come, being filed", "slip 17", "X-ray not done", "written by shivani, 17-Dec 14:20"):
    safe("X-ray says: " + w[:40], lambda: w in txt(x))
safe("nothing for him to press there: it is the staff's to answer", lambda: "<form" not in h and "<form" not in x)
SL._s1462_box = lambda c, u: ""
nb = txt(get(B + "?desk=pending").get_data(as_text=True))
safe("the older 'different name' box in English too", lambda: "A different name on the report" in nb and "on the report: ISHA NAMOONA" in nb and not HINDI.search(nb))
SL.pending_page_was, PW = SL.pending_page, __import__("desk_place")
PW._PEND_WORDS = PW._PEND_WORDS + (("(", ""),)
safe("a broken word rule: the page in the staff's words, never no page", lambda: "Blood report baaki" in get(B + "?desk=pending").get_data(as_text=True))
PW._PEND_WORDS = PW._PEND_WORDS[:-1]
SL.blood_pending = lambda c: ([], [], [])
SL.xray_pending = lambda c: []
SL._s1029_split = lambda c: ([], [])
SL.noid_pending = SL.name_mismatches = SL.s1462_held = lambda c: []
safe("empty lists in English", lambda: "No report is pending" in txt(get(B + "?desk=pending").get_data(as_text=True)) and "No photo is pending" in txt(get(B + "?desk=pending&t=xray").get_data(as_text=True)))
# ---- the other two tabs
s = get(B).get_data(as_text=True)
safe("Slips: three tabs, no loose link", lambda: s.count("<nav aria-label='Slip desk tabs'>") == 1 and "?desk=pending'" in s and "class='dp-pend'" not in s and "href='%s'" % P not in s and 'id="opd_id"' in s)
safe("an unknown tab is Slips", lambda: 'id="opd_id"' in get(B + "?desk=zzz").get_data(as_text=True))
safe("the health door names three", lambda: get(B + "/api/healthz").get_json()["tabs"] == ["slips", "check", "pending"])
for f in os.listdir(TMP):
    os.remove(os.path.join(TMP, f))
os.rmdir(TMP)
print("RESULT S1467 %d/%d" % tuple(N))
