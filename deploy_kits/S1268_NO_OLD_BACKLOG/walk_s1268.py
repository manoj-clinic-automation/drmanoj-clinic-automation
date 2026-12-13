#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1268.py -- the made-up walk of kit S1268_NO_OLD_BACKLOG (S1267's walk + the backlog baseline, his word of 16:11 IST). Made-up lists, made-up punches, a scratch database; no network,
no real push (a fake pusher counts). Run against a folder holding escalate.py + owner_console.py + owner_console.html:
    python3 walk_s1264.py <folder> <scratch dir>
Prints PASS/FAIL per check and 'RESULT S1268 <passed>/<total>'. The live code (no escalate.py, the old console) must go red."""
import datetime as dt
import importlib
import json
import os
import shutil
import sqlite3
import sys
import types

SRC, SCR = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
shutil.rmtree(SCR, ignore_errors=True)
os.makedirs(SCR)
DB = os.path.join(SCR, "walk.db")
os.environ["ESC_FINANCE_DB"] = DB
os.environ["ESC_VPY"] = "/nonexistent"
os.environ["ESC_PORTAL_DIR"] = "/nonexistent"                          # the walk never reaches a real phone
sys.path.insert(0, SRC)
RES = []


def check(name, fn):
    try:
        ok = bool(fn())
    except Exception as e:                                               # noqa: BLE001
        ok = False
        name += " (%s: %s)" % (type(e).__name__, str(e)[:120])
    RES.append(ok)
    print("%s  %s" % ("PASS" if ok else "FAIL", name))


con = sqlite3.connect(DB)
con.execute("CREATE TABLE clinic_off_day (day TEXT PRIMARY KEY, how TEXT, by TEXT, at TEXT, note TEXT)")
con.execute("CREATE TABLE amir_step_log (id INTEGER PRIMARY KEY, day TEXT, step INTEGER, done_at TEXT, by_user TEXT, note TEXT, replaces INTEGER)")
con.execute("INSERT INTO clinic_off_day VALUES ('2026-12-16','owner','manoj','x','walk')")
con.execute("INSERT INTO amir_step_log (day, step, done_at, note) VALUES ('2026-12-14', 1, '2026-12-14 11:05:12', 'remote')")
con.commit()

try:
    E = importlib.import_module("escalate")
except Exception as e:                                                   # noqa: BLE001
    E = None
    print("escalate.py not importable: %r" % (e,))

MON = dt.date(2026, 12, 14)                                              # a Monday


def T(h, m, d=MON):
    return dt.datetime.combine(d, dt.time(h, m))


def item(i, person, n=1, since="2026-12-12", late=True, kind="sql", door="/finance/x", **k):
    d = dict(id=i, person=person, kind=kind, n=n, since=since, late=late, err=None, soft=False, fact=False, en="EN " + i, hi="HI " + i,
             door=door, tile="Tile", live=True, done=None)
    d.update(k)
    return d


NAMES = {"alisha": "Alisha", "shivani": "Shivani", "reception": "Reception", "shavez": "Shavez", "darpan": "Darpan", "amir": "Amir",
         "bhati": "Bhati", "sukhveer": "Sukhveer", "manoj": "Dr Manoj"}
WORKS = {"reception": ["reception", "alisha"], "shivani": ["alisha", "reception"], "alisha": ["alisha", "reception"]}


def aaj(items, on=True):
    return dict(names=NAMES, works=WORKS, items=items, on=on)


def att(**punches):
    pres = [dict(uid=i, name=n.title() + " Kumar", first=t) for i, (n, t) in enumerate(punches.items())]
    return dict(day=dict(present=pres, absent=[]), usual={})


ITEMS = [item("alisha.match_flags", "alisha"),                            # C, from Saturday
         item("alisha.check_blood", "alisha", since="2026-12-14"),        # C, today's: not flagged
         item("reception.bill_scan", "reception", late=False, since="2026-12-13"),   # D, inside its allowance
         item("darpan.cash_handover", "darpan"), item("darpan.spot_count", "darpan", n=3),
         item("bhati.physio_tick", "bhati", n=2), item("amir.bills_answer", "amir", n=4),
         item("sukhveer.blood_mail", "sukhveer", n=2),
         item("reception.docterz_followup", "alisha"),                    # pushed elsewhere
         item("manoj.approve_days", "manoj"),                             # his own: never here
         item("darpan.mw_ask", "darpan", n=0)]                            # done: not here
A = att(alisha=T(8, 55), shivani=T(8, 10), darpan=T(9, 20))

if E is not None:
    ev = lambda now, its=ITEMS, a=A: E.evaluate(aaj(its), a, con, now)  # noqa: E731
    st = lambda e, i: [r["state"] for r in e["rows"] if r["id"] == i]   # noqa: E731
    e1 = ev(T(9, 50))
    e2 = ev(T(10, 25))
else:
    e1 = e2 = None
check("01 Alisha's list: the hour runs from the FIRST punch at her desk (Shivani 08:10) -> 09:10",
      lambda: e1["people"]["alisha"]["flag_at"] == T(9, 10))
check("02 a question from Saturday is flagged after the hour", lambda: st(e1, "alisha.match_flags") == ["flagged"])
check("03 a question raised today is not flagged", lambda: st(e2, "alisha.check_blood") == ["fine"])
check("04 a queue inside its allowance is not flagged", lambda: st(e2, "reception.bill_scan") == ["fine"])
check("05 Darpan punched 09:20: coming up at 09:50, flagged from 10:20",
      lambda: st(e1, "darpan.cash_handover") == ["coming"] and st(e2, "darpan.cash_handover") == ["flagged"])
check("06 done inside the hour = never on the list (n 0)", lambda: not st(e2, "darpan.mw_ask"))
check("07 his own lines are never staff lines", lambda: not st(e2, "manoj.approve_days"))
check("08 Bhati: no biometric, 10:30", lambda: e1["people"]["bhati"]["flag_at"] == T(10, 30))
check("09 Amir: no punch, his AnyDesk start 11:05 -> 12:05", lambda: e1["people"]["amir"]["flag_at"] == T(12, 5))
check("10 Sukhveer: no punch, no stand-in punch -> noon", lambda: e1["people"]["sukhveer"]["flag_at"] == T(12, 0))
check("11 no punch but the stand-in punched: stand-in + 1 h",
      lambda: ev(T(9, 0), [item("shavez.sale_report", "shavez")], att(shivani=T(8, 10)))["people"]["shavez"]["flag_at"] == T(9, 10))
SUN, OFF = dt.date(2026, 12, 13), dt.date(2026, 12, 16)


def att_on(d):
    return att(alisha=T(8, 55, d), shivani=T(8, 10, d), darpan=T(9, 20, d))


check("12 Sunday is a working day: Saturday's question is flagged after the hour",
      lambda: st(ev(T(10, 25, SUN), ITEMS, att_on(SUN)), "alisha.match_flags") == ["flagged"])
check("13 a day he is not sitting still counts for the staff",
      lambda: st(ev(T(10, 25, OFF), ITEMS, att_on(OFF)), "alisha.match_flags") == ["flagged"])
check("13b nobody has punched (a holiday): nothing flagged, even past noon",
      lambda: all(r["state"] == "fine" for r in ev(T(13, 0), ITEMS, att())["rows"]))

SENT = []


def fake(login, payload):
    SENT.append((login, payload))
    return 1, 0


if E is not None:
    r1 = E.run(DB, now=T(10, 25), pusher=fake, lists=(aaj(ITEMS), A))
    r2 = E.run(DB, now=T(10, 40), pusher=fake, lists=(aaj(ITEMS), A))
else:
    r1 = r2 = None
check("14 one push per person whose time has come (Alisha's list, Darpan) -- to him only",
      lambda: sorted(p["person"] for p in r1) == ["alisha", "darpan"] and all(s[0] == "manoj" for s in SENT))
check("15 one job: the tap opens that job's page", lambda: [p["url"] for p in r1 if p["person"] == "alisha"] == ["/finance/x"])
check("16 two jobs: the tap opens the console on that person's lines",
      lambda: [p["url"] for p in r1 if p["person"] == "darpan"] == ["/finance/console#w-darpan"] and "2 jobs late" in
      [p["title"] for p in r1 if p["person"] == "darpan"][0])
check("17 a line another script pushes is never pushed again",
      lambda: "docterz" not in json.dumps([s[1] for s in SENT]).lower())
check("18 at most once a day per person; the next person's time (Bhati 10:30) brings only his",
      lambda: [p["person"] for p in r2] == ["bhati"] and len(SENT) == 3)
check("19 no push at all on a day nobody punched", lambda: E.run(DB, now=T(13, 0, dt.date(2026, 12, 17)), pusher=fake, lists=(aaj(ITEMS), att())) == [])

if E is not None:
    nm, wk = NAMES, WORKS
    E.record(con, "tomorrow", "darpan.spot_count", "darpan", 3, "en", "hi", "/d", "manoj", T(10, 30), nm, wk, since="2026-12-12")
    E.record(con, "handled", "darpan.cash_handover", "darpan", 1, "en", "hi", "/d", "manoj", T(10, 31), nm, wk, since="2026-12-12")
    rid, note, send = E.record(con, "remind", "alisha.match_flags", "alisha", 1, "en", "hi", "/d", "manoj", T(10, 32), nm, wk)
    sid, snote, ssend = E.record(con, "standin", "bhati.physio_tick", "bhati", 2, "en", "hi", "/d", "manoj", T(10, 33), nm, wk)
    e3 = ev(T(10, 40))
check("20 Tomorrow hides the line until the next working day",
      lambda: st(e3, "darpan.spot_count") == ["hidden"] and st(ev(T(10, 40, dt.date(2026, 12, 15))), "darpan.spot_count") == ["flagged"])
check("21 I've handled it hides it; a rise in the count brings it back",
      lambda: st(e3, "darpan.cash_handover") == ["hidden"] and
      st(ev(T(10, 40), [item("darpan.cash_handover", "darpan", n=2)]), "darpan.cash_handover") == ["flagged"])
check("22 Remind now goes to the people at that desk, in Hindi, and is counted",
      lambda: send and E.deliver(rid, DB, pusher=fake) == 2 and SENT[-1][1]["title"] == E.HI_REMIND
      and sorted(s[0] for s in SENT[-2:]) == ["alisha", "shivani"])
check("23 Give to the stand-in notifies the stand-in only",
      lambda: ssend and E.deliver(sid, DB, pusher=fake) == 1 and SENT[-1][0] == "shavez")
check("24 every tap is recorded with his name and time",
      lambda: con.execute("SELECT COUNT(*) FROM esc_action WHERE by='manoj' AND at LIKE '2026-12-14 10:3%'").fetchone()[0] == 4)

# ---- the console: the section, the order, the act door, the page
oc = None
try:
    oc = importlib.import_module("owner_console")
except Exception as e:                                                   # noqa: BLE001
    print("owner_console not importable: %r" % (e,))
check("25 the console's order puts Waiting on staff right under Needs you",
      lambda: [k for k, _f in oc.ORDER][:2] == ["needs", "waiting"])
if oc is not None and hasattr(oc, "sec_waiting"):
    cx = dict(aaj=aaj(ITEMS), att=A, now=T(10, 50), tile={})
    sw = oc.sec_waiting(con, cx)
else:
    sw = None
check("26 the section: flagged lines carry the five buttons, the person's anchor and a chip",
      lambda: sw["name"] == "Waiting on staff" and int(sw["chip"]) >= 3 and
      any(l.get("acts") and len(l["acts"]) == 4 and l.get("aid") == "w-alisha" and l.get("href") for l in sw["lines"]))
check("27 the punch strip says when each list reaches him", lambda: "Darpan in 09:20 → 10:20" in json.dumps(sw["lines"], ensure_ascii=False))
check("28 a fault in the section is one grey line, never the reading down",
      lambda: oc.sec_waiting(con, dict(aaj=dict(items=None, names=None), att=None, now=None, tile={}))["chip"] in ("not read",))

APP = None
try:
    import flask
    APP = flask.Flask("walk")
    who = {"u": "manoj"}

    def req(role, unit=None):
        if who["u"] == "manoj":
            return {"user": "manoj"}, None
        return None, ("not yours", 403)
    oc.init(APP, lambda: con, req, "packs")
except Exception as e:                                                   # noqa: BLE001
    print("app: %r" % (e,))
check("29 the act door records his tap and answers his note",
      lambda: APP.test_client().post("/finance/console/api/act", json=dict(act="tomorrow", id="alisha.match_flags", person="alisha", n=1,
                                                                             since="2026-12-12")).get_json()["ok"])
check("30 the act door refuses a made-up act", lambda: APP.test_client().post("/finance/console/api/act", json=dict(
    act="delete", id="alisha.match_flags", person="alisha")).status_code == 400)


def other():
    who["u"] = "darpan"
    try:
        return APP.test_client().post("/finance/console/api/act", json=dict(act="handled", id="x.yy", person="darpan")).status_code == 403
    finally:
        who["u"] = "manoj"


check("31 only his login opens the act door", other)
H = open(os.path.join(SRC, "owner_console.html"), encoding="utf-8").read()
check("32 the page refreshes itself every 2 minutes and says 'Updated'", lambda: "},120000);" in H and "'Updated '" in H)
check("33 the page draws the buttons and posts to the act door, with no confirm()",
      lambda: "button','act'" in H and "/finance/console/api/act" in H and "confirm(" not in H.split("function act(")[1].split("function jump(")[0])
check("34 a notification's #w-<person> opens that person's line", lambda: "function jump()" in H and "if(!jumped)jump();" in H)

def bad_door():
    APP.test_client().post("/finance/console/api/act", json=dict(act="handled", id="alisha.check_blood", person="alisha", door="//elsewhere.example"))
    r = con.execute("SELECT note FROM esc_action WHERE line_id='alisha.check_blood' ORDER BY id DESC LIMIT 1").fetchone()
    return r and json.loads(r[0])["door"] == ""


check("35 a link to another site is never carried into a staff notification", bad_door)


def retry():
    D2 = os.path.join(SCR, "retry.db")
    c2 = sqlite3.connect(D2)
    c2.execute("CREATE TABLE clinic_off_day (day TEXT PRIMARY KEY, how TEXT, by TEXT, at TEXT, note TEXT)")
    c2.commit()
    c2.close()
    nope = lambda login, payload: (0, 1)                                  # noqa: E731 -- no phone took it
    its = [item("alisha.match_flags", "alisha")]
    got = [len(E.run(D2, now=T(10, 0 + 5 * k), pusher=nope, lists=(aaj(its), A))) for k in range(5)]
    return got == [1, 1, 1, 0, 0]


check("36 a push that reached no phone is tried again, three times at most", retry)


def backlog():
    D3 = os.path.join(SCR, "base.db")
    c3 = sqlite3.connect(D3)
    c3.close()
    its = [item("alisha.match_flags", "alisha", n=18, since="2026-10-07"), item("darpan.cash_handover", "darpan")]
    k1 = E.baseline(D3, now=T(10, 30), lists=(aaj(its), A))
    k2 = E.baseline(D3, now=T(10, 35), lists=(aaj(its), A))
    c3 = sqlite3.connect(D3)
    try:
        e0 = E.evaluate(aaj(its), A, c3, T(10, 40))
        grown = E.evaluate(aaj([item("alisha.match_flags", "alisha", n=19, since="2026-10-07")]), A, c3, T(10, 40))
        new = E.evaluate(aaj(its + [item("alisha.check_blood", "alisha", since="2026-12-13")]), A, c3, T(10, 40))
        sec = E.section(c3, dict(aaj=aaj(its), att=A, now=T(10, 40), tile={}), L)
    finally:
        c3.close()
    pushed = E.run(D3, now=T(10, 45), pusher=fake, lists=(aaj(its), A))
    D4 = os.path.join(SCR, "base4.db")
    sqlite3.connect(D4).close()
    k4 = E.baseline(D4, now=T(7, 0), lists=(aaj(its), att()))             # before anyone has punched
    c4 = sqlite3.connect(D4)
    try:
        shrunk = E.evaluate(aaj([item("alisha.match_flags", "alisha", n=10, since="2026-11-02")]), A, c4, T(10, 40))
    finally:
        c4.close()
    return dict(k1=k1, k2=k2, e0=[r["state"] for r in e0["rows"]], grown=[r["state"] for r in grown["rows"]],
                new=[(r["id"], r["state"]) for r in new["rows"]], sec=sec, pushed=pushed, k4=k4,
                shrunk=[r["state"] for r in shrunk["rows"]])


try:
    from owner_console import L                                          # the console's own line maker
    BK = backlog()
except Exception as e:                                                   # noqa: BLE001
    BK = None
    print("backlog walk: %r" % (e,))
check("38 the one-time baseline sets aside every line late now (2), and only once", lambda: BK["k1"] == 2 and BK["k2"] == 0)
check("38b the baseline works even before anyone has punched", lambda: BK["k4"] == 2)
check("38c a backlog line that shrinks (oldest cleared, fewer left) stays backlog", lambda: BK["shrunk"] == ["backlog"])
check("39 set-aside lines are older backlog: not flagged", lambda: BK["e0"] == ["backlog", "backlog"])
check("40 ... and never pushed", lambda: BK["pushed"] == [])
check("41 a backlog line that grows comes back flagged", lambda: BK["grown"] == ["flagged"])
check("42 work late after the start is flagged as before", lambda: ("alisha.check_blood", "flagged") in BK["new"])
check("43 the section folds the backlog in one grey line, outside the chip",
      lambda: BK["sec"]["chip"] == "0" and any("Older backlog — 2" in (l.get("text") or "") for l in BK["sec"]["lines"]))
con.close()
print("RESULT S1268 %d/%d" % (sum(RES), len(RES)))
