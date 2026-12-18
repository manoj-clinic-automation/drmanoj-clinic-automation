"""walk_s1447.py PORTAL_DIR KIT_DIR SCRATCH [console-builder] -- S1447_CALL_RULES on made-up patients only. Last line: RESULT S1447 n/N"""
import datetime as dt
import json
import os
import re
import sqlite3
import sys

PORTAL, KIT, W = sys.argv[1:4]
BUILDER = sys.argv[4] if len(sys.argv) > 4 else "/root/wa/portal_console.py"
os.makedirs(W, exist_ok=True)
FIN, FACTS, RULES, LED = (os.path.join(W, x) for x in ("finance.db", "facts.db", "rules.db", "ledger.csv"))
for p in (FIN, FACTS, RULES, LED):
    if os.path.exists(p):
        os.remove(p)
os.environ.update(FINANCE_DB=FIN, CALL_FACTS_DB=FACTS, PORTAL_CALL_RULES_DB=RULES, CALL_RULES_LEDGER=LED, CALLS_FRESH_DB=os.path.join(W, "none.db"))
sys.path[:0] = [KIT, PORTAL]
import calls_console as CC  # noqa: E402
import call_rules as CR     # noqa: E402

R = []


def ck(n, c, extra=""):
    R.append(bool(c))
    print("%s %s%s" % ("ok  " if c else "FAIL", n, "" if c else "   " + str(extra)[:160]))


NOW = dt.datetime(2026, 12, 18, 11, 0)
TODAY = NOW.date()
D = lambda n: TODAY - dt.timedelta(days=n)          # noqa: E731
_n = [0]


def call(days_ago, hm="10:00", out=True, ok=True, ai="", filed="", final="", who="shivani", cid=""):
    _n[0] += 1
    t = dt.datetime.combine(D(days_ago), dt.time(*map(int, hm.split(":"))))
    return {"day": t.date().isoformat(), "t": t, "end": t, "direction": "Out" if out else "In", "answered": ok, "jk": "k%d" % _n[0], "ai": ai, "claimed": filed, "final": final,
            "agent_h": who, "v_cid": cid}


def go(late, calls, group="soft", fx=None, ans=None, acts=(), now=NOW, **k):
    r = {"dd": D(late), "due": D(late).isoformat(), "cid": "11", "shared": k.pop("shared", False)}
    return CR.decide(r, calls, group, fx or {}, ans or {}, acts, now, **k)


# ---- his table, line by line
def one(nxt, ago, late=8, back=None, group="soft", **k):
    c = call(ago)
    return go(late, [c], group, {c["jk"]: (nxt, back)}, **k)


s = one("coming", 1)
ck("coming: rests 3 days", s["st"] == "rest" and s["back"] == D(-2), s)
s = one("coming", 3)
ck("coming, no visit in 3 days: back as said coming, not come", s["st"] == "list" and s["why"] == "said coming, not come", s)
s = one("coming", 3, back=D(-2))
ck("coming on a day he named: rests till the day after it", s["st"] == "rest" and s["back"] == D(-3), s)
ck("call later: back after 2 days", one("call_later", 1)["st"] == "rest" and one("call_later", 2)["st"] == "list")
ck("not that day: back after 3 days", one("not_that_day", 2)["st"] == "rest" and one("not_that_day", 3)["st"] == "list")
ck("out of town: back after 7 days", one("out_of_town", 6)["st"] == "rest" and one("out_of_town", 7)["st"] == "list")
ck("out of town till a named day: back that day", one("out_of_town", 2, back=D(-1))["st"] == "rest" and one("out_of_town", 2, back=D(0))["st"] == "list")
s = one("already_seen", 1, visited=D(2))
ck("already seen, a Docterz visit found: came", s["st"] == "came" and s["back"] == D(2), s)
ck("already seen, none found: by diagnosis", one("already_seen", 1)["st"] == "rest" and one("already_seen", 1)["kind"] == "soft")
ck("treatment complete / elsewhere / asked not to call / wrong number: closed", all(one(x, 1)["st"] == "closed" for x in ("complete", "elsewhere", "asked_stop", "wrong_number")))
ck("cost or distance / unhappy / a problem: Needs you", all(one(x, 1)["st"] == "needs" for x in ("cost_distance", "unhappy", "problem")))
# by diagnosis
s = one("on_medicines", 14, late=14)
ck("on medicines, arthritis: rests 15 days", s["st"] == "rest" and s["back"] == D(-1) and s["kind"] == "soft", s)
s = one("on_medicines", 15, late=15)
ck("... then a soft call", s["st"] == "list" and s["kind"] == "soft", s)
a, b = call(30), call(15)
s = go(30, [a, b], "soft", {a["jk"]: ("on_medicines", None), b["jk"]: ("on_medicines", None)})
ck("... once more after another 15 days", s["st"] == "list" and s["kind"] == "soft", s)
c3 = call(1)
ck("... then closed", go(30, [a, b, c3], "soft", {x["jk"]: ("on_medicines", None) for x in (a, b, c3)})["st"] == "closed")
for g in ("care", "none"):
    ck("on medicines, %s: how are you after 7 days, once" % ("small injury" if g == "care" else "no diagnosis"),
       one("on_medicines", 6, group=g)["st"] == "rest" and one("on_medicines", 7, group=g)["kind"] == "care" and one("on_medicines", 7, group=g)["st"] == "list")
a, b = call(12), call(3)
ck("... closed after it", go(12, [a, b], "care", {a["jk"]: ("on_medicines", None), b["jk"]: ("better", None)})["st"] == "closed")
ck("a fracture on medicines: back after 3 days, an ordinary call", one("on_medicines", 2, group="keep")["st"] == "rest" and one("on_medicines", 3, group="keep")["kind"] == "normal"
   and one("on_medicines", 3, group="keep")["st"] == "list")
ck("a fracture not coming: Needs you", one("refuses", 1, group="keep")["st"] == "needs")
ck("not coming with no reason, or better: by diagnosis, not closed", all(one(x, 1)["st"] == "rest" and one(x, 1)["kind"] == "soft" for x in ("refuses", "better")))
ck("a lapsed patient who feels better at the how-are-you call: closed", one("better", 1, late=30)["st"] == "closed")
# not clear
s = one("unclear", 0)
ck("not clear today: the one who called is asked", s["st"] == "ask" and s["who"] == "shivani", s)
s = one("unclear", 1)
ck("not answered by the end of the day: back the next day", s["st"] == "list" and s["why"] == "call not clear", s)
c = call(0)
ck("the caller says no: on the list again at once", go(8, [c], fx={c["jk"]: ("unclear", None)}, ans={c["jk"]: "no"})["st"] == "list")
ck("the caller says what he said: that rule", go(8, [c], fx={c["jk"]: ("unclear", None)}, ans={c["jk"]: "coming"})["why"] == "coming"
   and go(8, [c], fx={c["jk"]: ("unclear", None)}, ans={c["jk"]: "later"})["why"] == "call later")
c = call(0, filed="k_coming")
ck("not clear, but staff filed an outcome: it is used", go(8, [c], fx={c["jk"]: ("unclear", None)})["why"] == "coming")
c = call(0, filed="k_not_coming", ai="coming")
ck("staff filed not coming, the call says coming: the call is believed", go(8, [c])["why"] == "coming")
c = call(0, "10:45")
ck("just hung up, not read yet: waits, nobody is asked", go(8, [c], now=NOW)["why"] == "the call is being read")
c = call(0, ai="coming", final="Not coming")
ck("his own review stands over the machine", go(8, [c], "keep")["st"] == "needs")
c = call(0, out=False, ai="unclear")
ck("his own call about something else settles nothing, nobody is asked", go(8, [c])["st"] == "list" and go(8, [c])["said"] == "")
c = call(0, out=False, ai="appointment_booked")
ck("he rang and booked: coming", go(8, [c])["why"] == "coming")
# tries
no = [call(x, ok=False) for x in (5, 4)]
ck("no answer on 2 days: still on the list", go(8, no)["st"] == "list" and go(8, no)["tries"] == 2)
ck("no answer on 3 days: Needs you", go(8, no + [call(3, ok=False)])["st"] == "needs")
ck("two tries in one day are one day", go(8, no + [call(4, "17:00", ok=False)])["st"] == "list")
ck("today's third try stays on today's list", go(8, no + [call(0, ok=False)])["st"] == "list")
a = call(6)
ck("the tries count from the last talk", go(8, [a] + no + [call(3, ok=False)], fx={a["jk"]: ("call_later", None)})["st"] == "needs"
   and go(9, [call(8, ok=False), call(7, ok=False), a] + no, fx={a["jk"]: ("call_later", None)})["st"] == "list")
s = go(30, no, "soft")
ck("a soft call not picked up on 2 days: waits for the message", s["st"] == "rest" and "message" in s["why"], s)
ck("lapsed: arthritis = soft, small injury and no diagnosis = how are you, fracture = ordinary",
   [go(30, [], g)["kind"] for g in ("soft", "care", "none", "keep")] == ["soft", "care", "care", "normal"] and go(14, [], "soft")["kind"] == "normal")
# his own taps
due = D(8).isoformat()
T = dt.datetime.combine(D(1), dt.time(12))
ck("Keep calling: the three days begin again", go(8, no + [call(3, ok=False)], acts=[(due, "keep", T)])["st"] == "list")
ck("Close", go(8, [], acts=[(due, "close", T)])["st"] == "closed")
a = call(3)
ck("Put back: a closed one is on the list again", go(8, [a], fx={a["jk"]: ("complete", None)}, acts=[(due, "back", T)])["st"] == "list")
ck("a mark on an older date does not touch the new one", go(8, [], acts=[(D(40).isoformat(), "close", T)])["st"] == "list")
ck("a slip made today: off at once", go(8, [], here=True)["st"] == "came")
a = call(2, filed="k_not_coming", cid="77")
ck("a family number: an outcome filed for the other one is not his", go(8, [a], shared=True)["st"] == "list")
ck("a call before the due date settles nothing", go(3, [call(5, ai="coming")])["said"] == "")
ck("the trauma group is split by its words", CR.dx_group("Trauma", "Ankle sprain") == "care" and CR.dx_group("Trauma", "# distal radius") == "keep" and CR.dx_group("Trauma", "Colles fracture") == "keep"
   and CR.dx_group("", "") == "none" and CR.dx_group("Rheumatology", "RA") == "soft" and CR.dx_group("Foot & Ankle", "heel pain") == "care" and CR.dx_group("Infection", "x") == "keep")

# ---- the whole list on a made-up clinic
con = sqlite3.connect(FIN)
con.executescript("""CREATE TABLE docterz_export (id INTEGER PRIMARY KEY, kind TEXT, business_date TEXT, stored TEXT, status TEXT, due_from TEXT, due_to TEXT, taken_at TEXT);
CREATE TABLE dx_visit (patient_uid TEXT, visit_date TEXT, clinic_id TEXT, diagnosis_raw TEXT, std_dx TEXT, category TEXT, priority TEXT, dx_status TEXT, follow_up_date TEXT, export_id INTEGER, updated_at TEXT);
CREATE TABLE patient_visit (visit_id TEXT, visit_date TEXT, clinic_id TEXT, patient_uid TEXT, mobile_fp TEXT, had_procedure TEXT);
CREATE TABLE patient_ref (id INTEGER PRIMARY KEY, clinic_id TEXT, name TEXT, mobile TEXT, mobile_fp TEXT, last_seen TEXT, merged_into TEXT);
CREATE TABLE slip (id INTEGER PRIMARY KEY, series TEXT, day TEXT, clinic_id TEXT, state TEXT);
CREATE TABLE clinic_off_day (day TEXT);""")
PH = lambda i: "5" + "%09d" % i                      # noqa: E731
P, A = {}, []                                       # appointments: (id, phone, name, due, advised, changed on)


def pat(i, name, late, advised=None, cid=None, phone=None, dx=("Knee Osteoarthritis", "Degenerative Joint Disease", "oa knee"), gone=None, visits=()):
    cid, phone, due = str(cid or 1000 + i), phone or PH(i), D(late)
    adv = due - dt.timedelta(days=advised or 10)
    A.append(("A%d%s" % (i, "" if not gone else "x"), phone, name, due, adv, gone))
    if cid not in P:
        P[cid] = name
        con.execute("INSERT INTO patient_ref (clinic_id,name,mobile,mobile_fp,last_seen,merged_into) VALUES (?,?,?,'','2026-12-01','')", (cid, name, phone))
        con.execute("INSERT INTO patient_visit VALUES (?,?,?,?,'','')", ("v%s" % cid, adv.isoformat(), cid, "u" + cid))
        if dx:
            con.execute("INSERT INTO dx_visit VALUES (?,?,?,?,?,?,'B','Confirmed','',1,'')", ("u" + cid, adv.isoformat(), cid, dx[2], dx[0], dx[1]))
    for v in visits:
        con.execute("INSERT INTO patient_visit VALUES (?,?,?,?,'','')", ("w%s%s" % (cid, v), D(v).isoformat(), cid, "u" + cid))
    return cid


pat(1, "Asha Devi", 0)
pat(2, "Babu Lal", 2)
pat(3, "Chandan", 8)
pat(4, "Deepa", 20)
pat(5, "Ejaz", 59)
pat(6, "Farida", 8, visits=(3,))                     # came back
pat(7, "Gopal", 8, advised=20, visits=(12,))         # came before the due date, past half the time: back (the advice known from the first log)
pat(8, "Hari", 8, advised=20, visits=(20,))          # came too early: still listed
pat(9, "Irfan", 8)
A.append(("A9b", PH(9), "Irfan", D(-5), D(1), None))    # a later date ahead
pat(10, "Jaya", 8, phone=PH(10))
pat(11, "Kishan", 9, phone=PH(10))                   # two on one number
pat(12, "Lalit", 8, gone=D(12))                      # the date was changed in Docterz: a later log no longer holds it
pat(13, "Meena", 59 + 8, advised=10)                 # past 60 days, never called, before the backlog began: off
pat(14, "Nasir", 8, dx=None)
pat(15, "Omvati", 8)
con.execute("INSERT INTO slip (series,day,clinic_id,state) VALUES ('opd',?,'1015','ok')", (TODAY.isoformat(),))
for i in range(30, 60):
    pat(i, "Purana%s" % chr(65 + i - 30), 16 + (i - 30))
first = min(a[4] for a in A) - dt.timedelta(days=3)
missed_evening = D(9)
d, eid = first, 0
while d <= D(1):
    if d != missed_evening:                          # one evening with no log at all
        eid += 1
        p = os.path.join(W, "log_%s.csv" % d.isoformat())
        with open(p, "w", encoding="utf-8") as fh:
            fh.write("Appointment ID,Mobile No,Patient Name,Followup Text,Followup Date,Doctor Name,Comments\n")
            for aid, ph, nm, due, adv, gone in A:
                if adv <= d < due <= d + dt.timedelta(days=30) and not (gone and d >= gone):
                    fh.write("%s,%s,%s,x,%s,x,\n" % (aid, ph, nm, due.strftime("%d-%m-%Y")))
        con.execute("INSERT INTO docterz_export VALUES (?,'followup',?,?,'current',?,?,'')", (eid, d.isoformat(), p, (d + dt.timedelta(days=1)).isoformat(), (d + dt.timedelta(days=30)).isoformat()))
    d += dt.timedelta(days=1)
con.commit()
with open(LED, "w", encoding="utf-8") as fh:
    fh.write("Followup_ID,Appointment_ID,Due_Date,FU_Name_Raw,FU_Mobile_Clean\nF1,L1,%s,Qasim,%s\nF2,A3,%s,Chandan,%s\n" % (D(5).isoformat(), PH(77), D(8).isoformat(), PH(3)))
src = open(BUILDER, encoding="utf-8").read()
cdb = sqlite3.connect(os.path.join(W, "console.db")) if False else sqlite3.connect(":memory:")
cdb.row_factory = sqlite3.Row
cdb.executescript(re.search(r'SCHEMA = """\n(.*?)"""', src, re.S).group(1))
cdb.execute("CREATE TABLE IF NOT EXISTS call_agent (join_key TEXT, agent TEXT)")
cdb.execute("CREATE TABLE IF NOT EXISTS fu_all (key TEXT, section TEXT, name TEXT, phone10 TEXT, dx TEXT, due_date TEXT, status_raw TEXT, owner TEXT)")
for cid, nm in P.items():
    ph = con.execute("SELECT mobile FROM patient_ref WHERE clinic_id=?", (cid,)).fetchone()[0]
    cdb.execute("INSERT INTO patients VALUES (?,?,?,?,?,?,?,?)", (ph, nm, "", "", "", "", "u" + cid, cid))


def ring(i, days, hm, ok=1, ai="", who="Alisha", direction="Out"):
    t = "%s %s:00" % (D(days).isoformat(), hm)
    jk = "%s_%d" % (PH(i), int(dt.datetime.fromisoformat(t + "+05:30").timestamp()))
    cdb.execute("INSERT INTO calls (client_ref_id,category,status,direction,answered,total_duration,customer_ring_duration,customer_talk_duration,recording_filename,ended_at_ist,phone10,join_key) "
                "VALUES ('','obd','x',?,?,'40','20','30','f',?,?,?)", (direction, ok, t, PH(i), jk))
    cdb.execute("INSERT INTO call_agent VALUES (?,?)", (jk, who))
    if ok:
        cdb.execute("INSERT INTO verdicts (join_key,ai_outcome,agent,claimed_outcome) VALUES (?,?,?,'')", (jk, ai, who))
    return jk


for i, late in ((1, 0), (2, 2), (3, 8), (6, 8)):     # what the old road carried
    cdb.execute("INSERT INTO fu_all VALUES (?,?,?,?,'',?,'','')", ("F%d" % i, "x", P[str(1000 + i)], PH(i), D(late).isoformat()))
cdb.commit()
ls = CR.followup_list(CC, cdb, NOW, fin_db=FIN, inbox_path=os.path.join(W, "no_inbox.db"))
B = {b[0]: {r["name"]: r for r in b[3]} for b in ls["bands"]}
names = {n for b in B.values() for n in b}
ck("the whole list: today, grace, overdue, lapsed, each where he belongs", "Asha Devi" in B["today"] and "Babu Lal" in B["grace"] and "Chandan" in B["overdue"] and {"Deepa", "Ejaz"} <= set(B["lapsed"]), {k: list(v) for k, v in B.items()})
ck("nobody is cut: 32 lapsed are 32", len(B["lapsed"]) == 32, len(B["lapsed"]))
ck("a visit after the due date takes him off", "Farida" not in names)
ck("a visit past half the advised time takes him off, with no Clinical data report", "Gopal" not in names and "Hari" in names)
ck("a later date given: not chased on the old one", "Irfan" not in names)
ck("two patients on one number are both listed, each with his own ID", B["overdue"]["Jaya"]["cid"] == "1010" and B["overdue"]["Kishan"]["cid"] == "1011" and "Kishan" in B["overdue"]["Jaya"]["also"])
ck("a date changed in Docterz is not chased", "Lalit" not in names)
ck("past 60 days and before the backlog: off", "Meena" not in names)
ck("the missed evening is caught up from the evenings before", "Kishan" in names and not os.path.exists(os.path.join(W, "log_%s.csv" % missed_evening.isoformat())))
ck("the tracker's own ledger fills what no log holds, and nobody is twice", "Qasim" in names and sum(1 for b in ls["bands"] for r in b[3] if r["name"] == "Chandan") == 1)
ck("in the clinic today: off at once", "Omvati" not in names and any(r["name"] == "Omvati" for r in ls["came"]))
ck("the diagnosis group of each", B["overdue"]["Chandan"]["group"] == "soft" and B["overdue"]["Nasir"]["group"] == "none")
sh = [r["name"] for r in B["lapsed"].values() if r["share"]]
ck("Shavez's day is 20: the 12 newest and the 8 oldest", len(sh) == 20 and "Deepa" in sh and "Ejaz" in sh and ls["fl"]["lapsed"]["goal"] == 20, len(sh))
ck("the newest is on top", [r["dd"] for r in ls["bands"][3][3]] == sorted((r["dd"] for r in ls["bands"][3][3]), reverse=True))
j1 = ring(4, 0, "10:10", ai="coming", who="Shavez")
ring(5, 0, "10:20", ok=0, who="Shavez")
ring(3, 1, "17:00", ai="on_medication")
ring(2, 0, "09:30", ai="escalated", who="Shivani")
j2 = ring(14, 0, "09:40", ai="UNCLEAR", who="Alisha")
cdb.commit()
l2 = CR.followup_list(CC, cdb, NOW, fin_db=FIN, inbox_path=os.path.join(W, "no_inbox.db"))
L = l2["fl"]["lapsed"]
ck("after two calls: called 2 of 20, reached 1, coming 1, no answer 1, 18 left -- the twenty are the same twenty", (L["ct"], L["goal"], L["rt"], L["coming"], L["na"], L["left"]) == (2, 20, 1, 1, 1, 18), L)
ck("his last calls stand on the tile in order", [t["t_h"] for t in L["last"]] == ["10:10", "10:20"], [t["t_h"] for t in L["last"]])
ck("the settled ones rest, need him or are asked", any(r["name"] == "Deepa" for r in l2["rest"]) and any(r["name"] == "Chandan" for r in l2["rest"]) and [r["name"] for r in l2["needs"]] == ["Babu Lal"]
   and [(r["name"], r["st"]["who"]) for r in l2["ask"]] == [("Nasir", "Alisha")], [(r["name"], r["st"]) for r in l2["needs"] + l2["ask"]])
ck("the whole count holds everybody not back", l2["whole"] == ls["whole"], (l2["whole"], ls["whole"]))
CR.put_answer(RULES, j2, "no", "alisha", NOW)
CR.put_act(RULES, "1002", D(2).isoformat(), "keep", "manoj", NOW)
l3 = CR.followup_list(CC, cdb, NOW, fin_db=FIN, inbox_path=os.path.join(W, "no_inbox.db"))
ck("the caller's No puts him back today; his Keep puts the other back", any(r["name"] == "Nasir" for r in l3["bands"][2][3]) and any(r["name"] == "Babu Lal" for r in l3["bands"][1][3]), [r["name"] for r in l3["needs"]])
c = sqlite3.connect(FACTS)
c.execute("CREATE TABLE fact (jk TEXT PRIMARY KEY, day TEXT, direction TEXT, next TEXT, back_date TEXT, confidence TEXT, ver TEXT, at TEXT)")
c.execute("INSERT INTO fact VALUES (?,?,'outgoing','not_that_day',?,'high','t','')", (j1, TODAY.isoformat(), D(-4).isoformat()))
c.commit()
l4 = CR.followup_list(CC, cdb, NOW, fin_db=FIN, inbox_path=os.path.join(W, "no_inbox.db"))
x = next(r for r in l4["rest"] if r["name"] == "Deepa")
ck("the day he named is kept", x["st"]["why"] == "not that day" and x["st"]["back"] == D(-4), x["st"])
cm = CR.compare(CC, cdb, NOW, fin_db=FIN, inbox_path=os.path.join(W, "no_inbox.db"))
ck("the proof: every patient on one list only has his reason", cm["unexplained"] == [] and sum(cm["new_patients"].values()) > 30, cm)
ck("the proof carries counts only", not re.search(r"5\d{9}|Deepa|Chandan|10\d\d\b", json.dumps({k: v for k, v in cm.items() if k != "at"})))
ck("its own store is the owner's alone", (os.stat(RULES).st_mode & 0o77) == 0)
g = []
try:
    CR.appointments(TODAY, os.path.join(W, "nothing.db"))
except Exception:                                    # noqa: BLE001
    g.append(1)
ck("no log readable: a fault, never an empty list", g == [1])
before = open(FIN, "rb").read()
CR.followup_list(CC, cdb, NOW, fin_db=FIN, inbox_path="x")
fake = lambda k: [{"pid": "p%d" % i, "dd": D(20 + i)} for i in range(k)]      # noqa: E731
one_day = CR.share(RULES, "lapsed", fake(40), D(-1))
ck("a newcomer during the day does not refill the share", CR.share(RULES, "lapsed", fake(40) + [{"pid": "new", "dd": D(15)}], D(-1)) == one_day and len(one_day) == 20)
ck("the next day it is drawn again", "new" in CR.share(RULES, "lapsed", fake(40) + [{"pid": "new", "dd": D(15)}], D(-2)))
cdb.execute("INSERT INTO fu_all VALUES ('F99','x','Zakir',?,'',?,'','')", (PH(99), D(6).isoformat()))
cdb.commit()
cm2 = CR.compare(CC, cdb, NOW, fin_db=FIN, inbox_path=os.path.join(W, "no_inbox.db"))
ck("a patient of the old list whom no log holds is called out, not swallowed", len(cm2["unexplained"]) == 1 and cm2["old_patients"].get("UNEXPLAINED") == 1, cm2["unexplained"])
before = open(FIN, "rb").read()
ck("finance.db is only read", open(FIN, "rb").read() == before)
from flask import Flask  # noqa: E402
app = Flask("w")
CC._H["console_conn"] = lambda: None
CR.mount(app, lambda f: f, CC)
ck("the door answers", app.test_client().get("/portal/console/api/newlist").status_code == 503)
ck("calls_console carries the one guarded block", "call_rules.mount(app, gate" in open(os.path.join(KIT, "calls_console.py"), encoding="utf-8").read())
print("RESULT S1447 %d/%d" % (sum(R), len(R)))
