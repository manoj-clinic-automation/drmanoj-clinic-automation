"""walk_s1455.py PORTAL_DIR KIT_DIR SCRATCH [console-builder] -- S1448_CALL_LIST_LIVE on made-up patients only: the rules again (walk_s1447), then the screens,
the buttons and the fallbacks through the portal's own routes. Last line: RESULT S1455 n/N. SHOTS=<dir> also writes the pages there."""
import datetime as dt
import os
import re
import runpy
import sqlite3
import sys
import types

PORTAL, KIT, W = sys.argv[1:4]
HERE = os.path.dirname(os.path.abspath(__file__))
G = runpy.run_path(os.path.join(HERE, "walk_s1447.py"), run_name="walk")
CC, CR, R, ck, ring, cdb, FIN, NOW, D, PH, P, RULES, TODAY = (G[k] for k in ("CC", "CR", "R", "ck", "ring", "cdb", "FIN", "NOW", "D", "PH", "P", "RULES", "TODAY"))
from flask import Flask, request  # noqa: E402
AUTO, CR.AUTO = CR.AUTO, ()                                        # first the road by hand; the one by itself is walked at the end
REAL_TELL, CR.tell = CR.tell, lambda *x: None            # this walk runs on the box too: no made-up patient is ever told to a real phone

# the clinic of walk_s1447 afresh: its own store emptied, some more calls
for p in (RULES, os.environ["CALL_FACTS_DB"]):
    if os.path.exists(p):
        os.remove(p)
cdb.execute("DELETE FROM calls")
cdb.execute("DELETE FROM verdicts")
cdb.execute("DELETE FROM call_agent")
CPATH = os.path.join(W, "console.db")
if os.path.exists(CPATH):
    os.remove(CPATH)
cdb.execute("UPDATE fu_all SET name='Asha Devi' WHERE key='F1'")
jk4 = ring(4, 0, "10:10", ai="coming", who="Shavez")             # Deepa, lapsed: coming
ring(5, 0, "10:20", ok=0, who="Shavez")                           # Ejaz, lapsed and of the backlog: no answer
ring(3, 5, "10:00", ai="coming", who="Alisha")                    # Chandan: said coming, did not
ring(2, 0, "09:30", ai="escalated", who="Shivani")                # Babu Lal: a problem -> Needs you
jk14 = ring(14, 0, "09:40", ai="UNCLEAR", who="Alisha")           # Nasir: not clear -> Alisha is asked
ring(1, 0, "10:30", ok=0, direction="In", who="")                 # Asha Devi rang, missed
ring(8, 6, "12:00", ai="close_followup", who="Alisha")            # Hari: complete -> closed
ring(30, 16, "12:00", ai="on_medication", who="Shavez")           # PuranaA: on medicines 16 days ago -> the soft call now
ring(6, 5, "12:00", ai="coming", who="Alisha")                    # Farida said coming and came
cdb.execute("INSERT INTO calls (client_ref_id,category,status,direction,answered,total_duration,recording_filename,ended_at_ist,phone10,join_key) VALUES ('','x','x','In',0,'20','',?,?,'')",
            ("%s 10:50:00" % TODAY.isoformat(), PH(88)))          # a new number rang, missed
cdb.execute("UPDATE verdicts SET claimed_outcome='k_not_coming' WHERE join_key=?", (jk4,))
cdb.execute("INSERT INTO transcripts (join_key, text) VALUES (?, 'Haan ji kal aa jayenge')", (jk4,))
cdb.commit()
bk = sqlite3.connect(CPATH)
cdb.backup(bk)
bk.close()


def con_():
    c = sqlite3.connect(CPATH)
    c.row_factory = sqlite3.Row
    return c


class _Now:
    at = NOW


CC.now_ist = lambda now=None: now if now is not None else _Now.at
LOGIN = {"u": "manoj"}
fp = types.ModuleType("fakeportal")
sys.modules["fakeportal"] = fp
src = open(os.path.join(KIT, "calls_console.py"), encoding="utf-8").read()
name = re.search(r'sso_user = (?:next\()?.*?getattr\(pm, "(\w+)"', src)


def gate(f):
    import functools

    @functools.wraps(f)
    def g(*a, **k):
        return f(*a, **k) if LOGIN["u"] == "manoj" else ("no", 403)
    return g


def any_login(f):
    return f


gate.__module__ = "fakeportal"
fp.login_required = any_login
fp._is_doctor = lambda r: LOGIN["u"] == "manoj"
for n in ("_sso_user", "sso_user", "clinic_user", "_clinic_user", "current_user", "sso_session_user"):
    setattr(fp, n, lambda r=None: {"user": LOGIN["u"]})
for n in re.findall(r'getattr\(pm, "(\w+)"', src):
    if not hasattr(fp, n):
        setattr(fp, n, lambda r=None: {"user": LOGIN["u"]})
CFG = {"FINANCE_DB_PATH": FIN, "PORTAL_INBOX_DB": os.path.join(W, "no_inbox.db"), "PORTAL_CALL_RULES_DB": RULES, "SR_STAFF_MASTER": "", "SR_PUNCH_CSV": ""}
app = Flask("walk1448")
CR.OFF = os.path.join(W, "OFF")
if os.path.exists(CR.OFF):
    os.remove(CR.OFF)
CC.register(app, gate, lambda: LOGIN["u"], lambda k, d="": CFG.get(k, d), {"console_conn": con_})
CC._H["console_conn"] = con_                                       # the calls as they stand, no fresh overlay
import calls_staff as S    # noqa: E402
import call_list_page as L  # noqa: E402

c = app.test_client()
SH = os.environ.get("SHOTS")


def get(u, login="manoj", name=""):
    LOGIN["u"] = login
    r = c.get(u)
    t = r.get_data(as_text=True)
    if SH and name:
        open(os.path.join(SH, name + ".html"), "w", encoding="utf-8").write(t)
    return r.status_code, t


def post(u, d, login, h):
    LOGIN["u"] = login
    r = c.post(u, json=d, headers={h: "1"})
    return r.status_code, r.get_json(silent=True)


n0 = len(R)
ck("the new list is the one every page reads", CC.followup_list_old is not None and CC.followup_list(con_(), NOW, fin_db=FIN, inbox_path="x").get("new"))
code, h = get("/portal/console", name="hub")
ck("his page opens with the new block, once, and not the old sections", code == 200 and h.count('id="followups"') == 1 and "fuTop" in h and "Grace period · 1–3 days late" in h and "Only patients who have not visited" not in h, (code, h[:300]))
ck("every section is folded, with its live counts and the calls' arrows", "<details open" not in h and "Called 2 of 20" in h and re.search(r"Reached <b>1</b>.*?Coming <b>1</b>.*?No answer <b>1</b>.*?Left today <b>18</b>", h, re.S) is not None and "outgoing call, not answered" in h)
ck("who waits for a call back: the missed ones, with the time", "Waiting for a call back" in h and re.search(r"Waiting for a call back</span><span>2 ", h) is not None and "10:30" in h)
ck("the whole count is said", re.search(r"Follow-ups: \d+ not back", h) is not None)
ck("the folded lines say what is in them", "has a problem 1" in h and "asked to the one who called: Alisha 1" in h and "coming 1" in h and "said coming 3: came 1, did not 1, time left 1" in h, re.findall(r'<b>(?:Needs|Call not|Rest|Came).*?</summary>', h))
code, b = get("/portal/console/api/fu/body/overdue", name="overdue")
ck("a section opened lists its patients: today's first", code == 200 and "To call today" in b and "Chandan" in b and "Said coming, not come" in b and "Not called yet" in b, b[:300])
ck("each patient: his calls with the time, who, the AI's word, Play, the transcript", "1 try" in b and "AI: " in b and "Alisha" in b)
code, b = get("/portal/console/api/fu/body/rest", name="rest")
ck("staff and the call differ: said on the patient", "Staff wrote" in b and "the call says coming" in b and "back on 21 Dec" in b and "Haan ji kal" in b and "whole transcript" in b and "playJk(" in b, re.findall(r'class="tag.*?</span>', b))
code, b = get("/portal/console/api/fu/body/lapsed")
ck("lapsed: today's twenty, then the next days' -- all of them", "To call today · 19" in b and re.search(r"On the next days · \d+", b) is not None and b.count("data-pid=") == 31, (re.findall(r'class="cut">[^<]*', b), b.count("data-pid=")))
for part in L.PARTS:
    ck("section %s opens" % part, get("/portal/console/api/fu/body/" + part, name="part_" + part)[0] == 200)
ck("no such section: 404", get("/portal/console/api/fu/body/xx")[0] == 404)
code, j = post("/portal/console/api/fu/act", {"pid": "1002", "due": D(2).isoformat(), "act": "keep"}, "manoj", "X-Call-Console")
ck("Keep calling puts him back on the list", code == 200 and j["ok"] and any(r["name"] == "Babu Lal" for r in CC.followup_list(con_(), NOW, fin_db=FIN, inbox_path="x")["bands"][1][3]), j)
code, j = post("/portal/console/api/fu/act", {"pid": "1008", "due": D(8).isoformat(), "act": "back"}, "manoj", "X-Call-Console")
ck("Put back does the same for a closed one", code == 200 and any(r["name"] == "Hari" for r in CC.followup_list(con_(), NOW, fin_db=FIN, inbox_path="x")["bands"][2][3]), j)
ck("one who is not in the section: refused", post("/portal/console/api/fu/act", {"pid": "1003", "due": D(8).isoformat(), "act": "close"}, "manoj", "X-Call-Console")[0] == 409)
ck("no page header: refused", c.post("/portal/console/api/fu/act", json={"pid": "1002", "due": D(2).isoformat(), "act": "keep"}).status_code == 400)
ck("staff cannot open his doors", get("/portal/console/api/fu/hub", "shavez")[0] == 403 and post("/portal/console/api/fu/act", {"pid": "1002", "due": "", "act": "keep"}, "shavez", "X-Call-Console")[0] == 403)
code, h = get("/portal/console/api/fu/hub")
ck("the tiles read themselves again", code == 200 and '"ok":true' in h.replace(" ", "") and "Grace period" in h)

code, s = get("/portal/console/staff", "shavez", name="staff_shavez")
txt = re.sub(r"<script.*?</script>|<style.*?</style>", "", s, flags=re.S)
ck("Shavez: the missed calls on top, in Hindi, with Call", code == 200 and "पहले इन्हें कॉल करें" in txt and txt.index("पहले इन्हें कॉल करें") < txt.index("Lapsed · आज की 20") and "मिनट से इंतज़ार" in txt and "नया नंबर" in txt, (code, s[:200]))
ck("Shavez: his twenty and no more, the figures against twenty", "19 बाकी" in txt and "1/2/20" in txt and "पुरानी लिस्ट" in txt, re.findall(r'class="gh".*?</div>', txt)[:5])
ck("Shavez: how he is, and the words to say", "हाल पूछें · घुटने का दर्द" in txt and "ऐसे बोलें" in txt)
ck("the how-are-you call after 'on medicines' stands by itself, with the words open", "हाल पूछने की कॉल" in txt and "दिखाने को कहें" in txt and re.search(r"को कहा: दवा चल रही है", txt) is not None)
ck("no other group asks him in English", not re.search(r"Not called yet|call again now|due today|last spoke|waiting \d", txt.split('id="p-wa"')[0]), re.findall(r"Not called yet|call again now|due today|last spoke|waiting \d", txt))
code, s = get("/portal/console/staff", "alisha", name="staff_alisha")
ck("Alisha is asked about her own call", "बात साफ़ नहीं हुई" in s and "Nasir" in s and "क्या मरीज़ से आपकी बात ठीक से हो गई थी?" in s)
ck("Alisha: grace not reached, and Overdue", "Overdue · आज की 20" in s and "14 Dec" not in "" and re.search(r"को कहा आएँगे, नहीं आए", s) is not None)
code, s = get("/portal/console/staff", "shivani", name="staff_shivani")
ck("Shivani: today and grace, and nobody asks her about Alisha's call", "आज के follow-up" in s and "Grace period" in s and 'class="q" data-jk="' + jk14 not in s)
ck("another's call cannot be answered by him", post("/portal/console/staff/api/clear", {"jk": jk14, "ans": "no"}, "shivani", "X-Staff-Console")[0] == 409)
ck("the owner looking at her page cannot answer", post("/portal/console/staff/api/clear?as=alisha", {"jk": jk14, "ans": "no"}, "manoj", "X-Staff-Console")[0] == 403)
ck("she cannot answer about a call that was not asked", post("/portal/console/staff/api/clear", {"jk": jk4, "ans": "no"}, "alisha", "X-Staff-Console")[0] == 409)
code, j = post("/portal/console/staff/api/clear", {"jk": jk14, "ans": "no"}, "alisha", "X-Staff-Console")
code, s = get("/portal/console/staff", "alisha")
ck("her No: he is on her list again the same day", j["ok"] and "बात साफ़ नहीं हुई, फिर कॉल करें" in s and 'class="q" data-jk="' + jk14 not in s, j)
CR.put_answer(RULES, jk14, "coming", "alisha", NOW)
CR.forget()
ck("her 'coming' rests him", any(r["name"] == "Nasir" for r in CC.followup_list(con_(), NOW, fin_db=FIN, inbox_path="x")["rest"]))
CC.ivr_call = lambda *a, **k: (True, "ok", 200)
code, j = post("/portal/console/staff/api/call", {"phone10": PH(88)}, "alisha", "X-Staff-Console")
code, s = get("/portal/console/staff", "shavez", name="staff_shavez2")
code, s2 = get("/portal/console/staff", "alisha")
ck("Alisha is calling him: the others see it in place of the button, she does not", "Alisha कॉल कर रही हैं" in s and "कॉल कर रही हैं" not in s2, j)
_Now.at = NOW + dt.timedelta(minutes=6)
ck("... for a few minutes only", "कॉल कर रही हैं" not in get("/portal/console/staff", "shavez")[1])
_Now.at = NOW
k = con_()
t = "%s 10:58:00" % TODAY.isoformat()
k.execute("INSERT INTO calls (client_ref_id,category,status,direction,answered,total_duration,recording_filename,ended_at_ist,phone10,join_key) VALUES ('','x','x','Out',1,'20','',?,?,'')", (t, PH(88)))
k.commit()
ck("after a call that was answered he is off every page", PH(88)[-4:] not in re.sub(r"<script.*?</script>", "", get("/portal/console/staff", "shavez")[1].split('id="p-wa"')[0], flags=re.S))
LOGIN["u"] = "shavez"
j = c.get("/portal/console/staff/api/line").get_json()
ck("the homes' line: the same keys, against the day's twenty", j["ok"] and j["lapsed"] == {"reached": 1, "called": 2, "due": 20} and set(j) >= {"today", "grace", "overdue", "grace_left", "at"}
   and j["grace_left"] == {"reached": 1, "called": 1, "due": 1}, j)
ck("the lists answer as JSON", c.get("/portal/console/staff/api/lists").get_json()["ok"] is True)
# the fallbacks
open(CR.OFF, "w").close()
CR.forget()
code, h = get("/portal/console")
ck("the OFF file: the old page, whole", code == 200 and "Only patients who have not visited" in h and "fuTop" not in h)
ck("... and the old staff page", "Missed calls — today" in get("/portal/console/staff", "shavez")[1])
os.remove(CR.OFF)
keep = CR.appointments
CR.appointments = lambda *a, **k: 1 / 0
CR.forget()
code, h = get("/portal/console")
ck("the new list fails: the old page by itself", code == 200 and "Only patients who have not visited" in h)
CR.appointments = keep
CR.forget()
keep, L.staff_groups = L.staff_groups, lambda *a: 1 / 0
ck("the Hindi groups fail: the page still opens, with the rows", "Lapsed" in get("/portal/console/staff", "shavez")[1])
L.staff_groups = keep
keep, L.hub_html = L.hub_html, lambda *a: 1 / 0
ck("the new block fails: the old sections", "Only patients who have not visited" in get("/portal/console")[1])
L.hub_html = keep
ck("the comparison still reads the OLD list beside the new", sum(CR.compare(CC, con_(), NOW, fin_db=FIN, inbox_path="x")["old"].values()) < 10)
# S1449
CR.forget()
y = con_()
y.execute("INSERT INTO calls (client_ref_id,category,status,direction,answered,total_duration,recording_filename,ended_at_ist,phone10,join_key) VALUES ('','x','x','In',0,'20','',?,?,'')", ("%s 16:37:20" % D(1).isoformat(), PH(89)))
y.execute("UPDATE patients SET diagnosis='Knee Osteoarthritis' WHERE clinic_id='1012'")
y.commit()
f = sqlite3.connect(FIN)
f.execute("INSERT INTO patient_visit VALUES ('wp',?,'1012','u1012','','Y')", (D(1).isoformat(),))
f.commit()
f.close()
CR.forget()
code, s = get("/portal/console/staff", "shavez", name="staff_shavez3")
ck("a procedure row says his diagnosis", re.search(r"कल के procedure.*?Lalit</b></span>\s*<span class=\"l2\"><span>घुटने का दर्द", s, re.S) is not None, re.findall(r"कल के procedure.{0,900}", re.sub(r"<svg.*?</svg>", "", s), re.S)[:1])
h = get("/portal/console")[1]
ck("a missed call of yesterday carries its date on his tile, today's does not", re.search(r"</svg>17/12 16:37<", h) is not None and re.search(r"</svg>10:30<", h) is not None, re.findall(r"</svg>([^<]*)<", h.split("fuTop")[0])[-6:])
s = get("/portal/console/staff", "alisha")[1]
ck("Alisha: the grace period before Overdue", 0 < s.index("Grace period") < s.index("Overdue · आज की 20"))
# S1450: the doctor's own record gives the diagnosis when the call store has none; none anywhere is said
y.execute("UPDATE patients SET diagnosis='' WHERE clinic_id='1012'")
y.execute("INSERT INTO patients VALUES (?,'Zoya','','','','','u1090','1090')", (PH(90),))
y.commit()
f = sqlite3.connect(FIN)
f.execute("INSERT INTO patient_visit VALUES ('wq',?,'1090','u1090','','Y')", (D(1).isoformat(),))
f.commit()
f.close()
CR.forget()
s = re.sub(r"<svg.*?</svg>", "", get("/portal/console/staff", "shavez")[1], flags=re.S)
s = s[s.index("कल के procedure"):s.index("Lapsed · आज की 20")]
ck("the diagnosis from the doctor's records", re.search(r"Lalit</b></span>\s*<span class=\"l2\"><span>घुटने का दर्द", s) is not None, s[:900])
ck("no diagnosis on record: said, not an empty line", re.search(r"Zoya</b></span>\s*<span class=\"l2\"><span>बीमारी नहीं लिखी है", s) is not None, s[:1500])
keep, CR.dx_of = CR.dx_of, lambda *a: 1 / 0
ck("the records cannot be read: the rows still stand", len(S.proc_rows(TODAY, S._pats(con_()), FIN)) == 2)
CR.dx_of = keep
# S1451: the list keeps its counts; his command console says them
import json  # noqa: E402
CR.forget()
CR._SAID[0] = None
d = CC.followup_list(con_(), NOW, fin_db=FIN, inbox_path="x")
q = sqlite3.connect(RULES)
v, at = q.execute("SELECT v, at FROM summary").fetchone()
v = json.loads(v)
ck("the list keeps its own counts", v["whole"] == d["whole"] and v["needs"] == len(d["needs"]) and v["goal"] == sum(x["goal"] for x in d["fl"].values()) and at == NOW.strftime("%Y-%m-%d %H:%M"), v)
ck("with the patients who need him", [w[0] for w in v["who"]] == [x["name"] for x in d["needs"]] and set(v) == {"whole", "goal", "called", "reached", "needs", "who", "given", "settled"})
q.execute("UPDATE summary SET at='x'")
q.commit()
CR._LAST[0] = None
CC.followup_list(con_(), NOW + dt.timedelta(seconds=20), fin_db=FIN, inbox_path="x")
ck("... once a minute, not at every look", q.execute("SELECT at FROM summary").fetchone()[0] == "x")
CR.forget()
CC.followup_list(con_(), NOW + dt.timedelta(seconds=30), fin_db=FIN, inbox_path="x")
ck("... and at once after his own tap", q.execute("SELECT at FROM summary").fetchone()[0] != "x")
FDIR = os.environ.get("FIN_DIR", "/root/finance")
os.environ["CALL_RULES_STORE"], os.environ["CALL_LIST_OFF"] = RULES, CR.OFF
src = open(os.path.join(KIT, "owner_console.py"), encoding="utf-8").read()
ns = {"os": os, "json": json, "sqlite3": sqlite3, "dt": dt, "re": re, "FIN": os.path.join(W, "root", "finance")}
cut = lambda a, b: src[src.index(a):src.index(b, src.index(a))]      # noqa: E731 -- the three functions by themselves: the whole console needs the box
exec("def tidy(t):\n    return t\n" + cut("def L(dot,", "\n\n\n") + "\n" + cut('FUT_DIR = os.path.join', "\ndef sec_work("), ns)
fut = os.path.join(W, "root", "followup_tracker", "logs")
os.makedirs(fut, exist_ok=True)
open(os.path.join(fut, "runner.log"), "w").write("[2026-12-17 21:10] x\nCALL CAP: kept 120 of 344 due for a call -- 224 wait\n")
lines = lambda: ns["_s911_call_cap_lines"]()                         # noqa: E731
now_ = dt.datetime.now()
q.execute("UPDATE summary SET at=?, v=?", (now_.strftime("%Y-%m-%d %H:%M"), json.dumps({"whole": 360, "goal": 61, "called": 5, "reached": 3, "needs": 2})))
q.commit()
l1 = lines()
ck("his console says the new list", len(l1) == 1 and l1[0]["text"] == "Call list: 360 patients not back yet -- called today 5 of 61, reached 3 -- 2 need you (read %s)" % now_.strftime("%H:%M")
   and l1[0]["href"] == "/portal/console#followups", l1)
q.execute("UPDATE summary SET at='2026-01-02 18:00'")
q.commit()
ck("an older reading says its day and no 'today'", lines()[0]["text"] == "Call list: 360 patients not back yet (read 02-Jan 18:00)", lines())
open(CR.OFF, "w").close()
ck("the old list switched back on: the old line", "120 of 344" in lines()[0]["text"])
os.remove(CR.OFF)
q.execute("DELETE FROM summary")
q.commit()
ck("no counts yet: the old line", "120 of 344" in lines()[0]["text"])
# S1453: 'Needs you', there and here
exec(cut("def dmy(", "\n\n\n") + "\n" + cut("def s1453_calls(", "\ndef s1245_add("), ns)
base = {"lines": [{"dot": "g", "text": "Nothing is waiting for you."}], "chip": "0", "cls": "g", "word": "all clear"}
q.execute("INSERT OR REPLACE INTO summary VALUES (1,?,?)", (json.dumps({"who": [["Babu Lal", "1002", PH(2), "has a problem", TODAY.isoformat()], ["Deepa", "1004", PH(4), "not satisfied", ""]]}), now_.strftime("%Y-%m-%d %H:%M")))
q.commit()
cx = {"tile": {}}
o = ns["s1453_calls"](dict(base), cx)
ck("his own 'Needs you' names them, first, and counts", o["chip"] == "1" and cx["tile"]["needs_n"] == 1 and o["cls"] == "w" and len(o["lines"]) == 1
   and o["lines"][0]["text"] == " 2 patients need you -- has a problem 1, not satisfied 1" and o["lines"][0]["href"] == "/portal/console#fu-needs"
   and [x[0] for x in o["lines"][0]["table"]["rows"]] == ["Babu Lal", "Deepa"], o)
o = ns["s1453_calls"]({"lines": [{"dot": "b", "text": "x"}], "chip": "3", "cls": "b", "word": "2 late"}, {"tile": {}})
ck("... over the lines already there, the late count kept", o["chip"] == "4" and o["cls"] == "b" and o["word"] == "2 late" and o["lines"][1]["text"] == "x")
q.execute("UPDATE summary SET v=?", (json.dumps({"who": []}),))
q.commit()
ck("nobody: nothing added", ns["s1453_calls"](dict(base), {"tile": {}}) == base)
q.execute("UPDATE summary SET v=?, at='2026-01-02 10:00'", (json.dumps({"who": [["A", "1", "", "x", ""]]}),))
q.commit()
ck("a reading older than a day: nothing said from it", ns["s1453_calls"](dict(base), {"tile": {}}) == base)
CR.forget()
h = get("/portal/console", name="hub2")[1]
ck("on the Call Console it stands above the sections, once", h.count('id="fu-needs"') == 1 and h.count('data-fu="needs"') >= 1 and h.index('id="fu-needs"') < h.index('id="fuTop"') < h.index('id="fu-today"'))
ck("its address opens it", "location.hash!=='#fu-needs'" in h and "hashchange" in h)
h = get("/portal/console/api/fu/hub")[1]
ck("its tile still reads itself again", '"needs"' in h and "Needs you" in h)
CR.forget()
ring(3, 0, "10:40", ai="escalated", who="Alisha")
k2 = con_()
for t_, cols in (("calls", "client_ref_id,category,status,direction,answered,total_duration,customer_ring_duration,customer_talk_duration,recording_filename,ended_at_ist,phone10,join_key"), ("call_agent", "join_key,agent"), ("verdicts", "join_key,ai_outcome,agent,claimed_outcome")):
    row = cdb.execute("SELECT %s FROM %s ORDER BY rowid DESC LIMIT 1" % (cols, t_)).fetchone()
    k2.execute("INSERT INTO %s (%s) VALUES (%s)" % (t_, cols, ",".join("?" * len(row))), tuple(row))
k2.commit()
b = get("/portal/console/api/fu/body/needs", name="needs3")[1]
ck("each patient who needs him is open, with the call and his buttons", "Chandan" in b and '<details class="pt" open' in b and "Called, answered" in b and "Keep calling" in b and "playJk(" in b, b[:400])
ck("in the other sections they stay folded", '<details class="pt" open' not in get("/portal/console/api/fu/body/lapsed")[1])
# S1455: handed to Shavez, and what came of it
import threading  # noqa: E402
TOLD = []
real_tell, CR.tell = REAL_TELL, lambda *x: TOLD.append(x)
wipe = sqlite3.connect(RULES)
wipe.execute("DELETE FROM told")
wipe.commit()


def lst(now=NOW):
    CR.forget()
    return CC.followup_list(con_(), now, fin_db=FIN, inbox_path="x")


lst()
ck("the first look tells nothing of those already there", TOLD == [])
need = {r["name"]: r for r in lst()["needs"]}
ck("two stand in Needs you", {"Chandan"} <= set(need), list(need))
w0 = lst()["whole"]
code, j = post("/portal/console/api/fu/act", {"pid": "1003", "due": need["Chandan"]["due"], "act": "give", "note": "  Phone him,   hear him out "}, "manoj", "X-Call-Console")
d = lst()
ck("Give to Shavez: he leaves Needs you for 'With Shavez'", code == 200 and j["ok"] and "Chandan" not in [r["name"] for r in d["needs"]] and [r["name"] for r in d["given"]] == ["Chandan"] and d["whole"] == w0, j)
ck("Shavez is told at once, with the note", len(TOLD) == 1 and TOLD[0][0] == "shavez" and TOLD[0][2] == "Chandan: Phone him, hear him out" and TOLD[0][3] == "/portal/console/staff", TOLD)
h = get("/portal/console", name="hub3")[1]
ck("his page has the fold, by its own address too", h.count('id="fu-given"') == 1 and "With Shavez" in h and "#fu-given" in h and h.index('id="fu-needs"') < h.index('id="fu-given"') < h.index('id="fuTop"'))
b = get("/portal/console/api/fu/body/given", name="given")[1]
ck("the fold says when and what, with Take back", "Given to Shavez" in b and "Phone him, hear him out" in b and "Take back" in b)
ck("the needs rows carry the button and a place for the note", "Give to Shavez" in get("/portal/console/api/fu/body/needs")[1] and "Give to Shavez" not in get("/portal/console/api/fu/body/lapsed")[1] if lst()["needs"] else True)
s1 = get("/portal/console/staff", "shavez", name="staff_given")[1]
v1 = s1.split('id="p-wa"')[0]
ck("Shavez's page: under the missed calls, with the note, Call and a place to write", "डॉक्टर साहब ने दिया" in v1 and v1.index("पहले इन्हें कॉल करें" if "पहले इन्हें कॉल करें" in v1 else "मिस्ड कॉल") < v1.index("डॉक्टर साहब ने दिया") < v1.index("Lapsed · आज की 20") and "तकलीफ़ बताई है" in v1 and "Phone him, hear him out" in v1 and "gvSend(this)" in v1)
ck("nobody else has him", "Chandan" not in get("/portal/console/staff", "alisha")[1].split('id="p-mine"')[0] and "डॉक्टर साहब ने दिया" not in get("/portal/console/staff", "shivani")[1])
S._OFFERED.clear()
get("/portal/console/staff", "shavez")
code, j = post("/portal/console/staff/api/call", {"phone10": PH(3)}, "shavez", "X-Staff-Console")
ck("his Call button rings the number", code == 200 and j["ok"], j)
gid = d["given"][0]["given"]["id"]
ck("an empty answer is not taken", post("/portal/console/staff/api/given", {"id": gid, "text": " "}, "shavez", "X-Staff-Console")[0] == 400)
ck("another's answer is not taken", post("/portal/console/staff/api/given", {"id": gid, "text": "baat ho gayi", "how": "settled"}, "alisha", "X-Staff-Console")[0] == 409 and post("/portal/console/staff/api/given", {"id": gid, "text": "baat ho gayi", "how": "settled"}, "manoj", "X-Staff-Console")[0] == 403)
TOLD.clear()
lst(NOW.replace(hour=18, minute=5))
lst(NOW.replace(hour=18, minute=9))
ck("by six in the evening nothing from Shavez: the owner is told, once", len([t for t in TOLD if "has not answered yet" in t[1]]) == 1 and TOLD[0][0] == "manoj" and TOLD[0][3] == "/portal/console#fu-given", TOLD)
TOLD.clear()
code, j = post("/portal/console/staff/api/given", {"id": gid, "text": "Baat ho gayi, kal aayenge", "how": "doctor"}, "shavez", "X-Staff-Console")
ck("Shavez sends him to the doctor: the owner is told, with his words", code == 200 and [(t[0], t[2]) for t in TOLD] == [("manoj", "Baat ho gayi, kal aayenge")] and TOLD[0][3] == "/portal/console#fu-needs", (j, TOLD))
d = lst()
b = get("/portal/console/api/fu/body/needs")[1]
ck("he is back in Needs you with Shavez's words, for the owner to decide", "Chandan" in [r["name"] for r in d["needs"]] and not d["given"] and "Baat ho gayi, kal aayenge" in b and "Give again" in b)
ck("... and off Shavez's page", "Baat ho" not in get("/portal/console/staff", "shavez")[1] and "डॉक्टर साहब ने दिया" not in get("/portal/console/staff", "shavez")[1])
ck("a second answer is not taken", post("/portal/console/staff/api/given", {"id": gid, "text": "x y", "how": "doctor"}, "shavez", "X-Staff-Console")[0] == 409)
sm = json.loads(sqlite3.connect(RULES).execute("SELECT v FROM summary").fetchone()[0])
ck("the command console's line carries his words", ["Shavez: Baat ho gayi, kal aayenge"] == [x[3] for x in sm["who"] if x[0] == "Chandan"], sm["who"])
code, j = post("/portal/console/api/fu/act", {"pid": "1003", "due": need["Chandan"]["due"], "act": "close"}, "manoj", "X-Call-Console")
ck("his Close ends it", code == 200 and "Chandan" not in [r["name"] for r in lst()["needs"] + lst()["given"]], j)
bl = {"pid": "1002", "due": D(2).isoformat()}
wipe.execute("DELETE FROM act WHERE pid='1002'")
wipe.commit()
code, j = post("/portal/console/api/fu/act", dict(bl, act="give"), "manoj", "X-Call-Console")
code2, j2 = post("/portal/console/api/fu/act", dict(bl, act="takeback"), "manoj", "X-Call-Console")
ck("Take back: in Needs you again", code == 200 and code2 == 200 and "Babu Lal" in [r["name"] for r in lst()["needs"]] and not lst()["given"], (j, j2))
TOLD.clear()
ring(31, 0, "10:50", ai="escalated", who="Shavez")
k2 = con_()
for t_, cols in (("calls", "client_ref_id,category,status,direction,answered,total_duration,customer_ring_duration,customer_talk_duration,recording_filename,ended_at_ist,phone10,join_key"), ("call_agent", "join_key,agent"), ("verdicts", "join_key,ai_outcome,agent,claimed_outcome")):
    row = cdb.execute("SELECT %s FROM %s ORDER BY rowid DESC LIMIT 1" % (cols, t_)).fetchone()
    k2.execute("INSERT INTO %s (%s) VALUES (%s)" % (t_, cols, ",".join("?" * len(row))), tuple(row))
k2.commit()
lst(NOW.replace(hour=22))
ck("no notice at night", TOLD == [])
lst()
lst()
ck("a patient newly come to need him: one notice, with the name", [t[1] for t in TOLD] == ["Call list: PuranaB needs you"] and TOLD[0][3] == "/portal/console#fu-needs", TOLD)
NR = []
rl, CC.followup_list = CC.followup_list, lambda *x, **k: NR.append(1)
ck("read a minute ago: the timer lets it be", CR.look(CC, NOW.replace(tzinfo=None) + dt.timedelta(minutes=1)) is False and not NR)
ck("nobody opened a page for five minutes: the timer reads it itself", CR.look(CC, NOW.replace(tzinfo=None) + dt.timedelta(minutes=6)) is True and len(NR) == 1)
ck("never at night", CR.look(CC, NOW.replace(hour=23, tzinfo=None)) is False and len(NR) == 1)
CC.followup_list = rl
GOT = []
sys.modules["ring_common"] = types.SimpleNamespace(push_user=lambda u, p: (GOT.append((u, p["title"], p["url"])), (1, 0))[1])
real_tell("manoj", "T", "b", "/x", "t")
[t.join(3) for t in threading.enumerate() if t is not threading.current_thread()]
ck("the notice goes on the clinic app's own road", GOT == [("manoj", "T", "/x")], GOT)
# the rule he asked about: staff pressed 'to the doctor', the call itself says nothing of the kind
CR.AUTO = AUTO
wipe.execute("DELETE FROM act")
wipe.execute("DELETE FROM given")
wipe.execute("DELETE FROM told")
wipe.commit()
TOLD.clear()
CR.tell = lambda *x: TOLD.append(x)
d = lst(NOW.replace(hour=22))
ck("by itself: not at night", len(d["needs"]) >= 2 and not d["given"] and not TOLD, [r_["name"] for r_ in d["needs"]])
nn = [r_["name"] for r_ in d["needs"] if r_["st"]["why"] in AUTO]
d = lst()
ck("by itself: whoever told of a problem goes to Shavez, nobody taps", sorted(r_["name"] for r_ in d["given"]) == sorted(nn) and len(nn) >= 2 and not [r_ for r_ in d["needs"] if r_["st"]["why"] in AUTO], (nn, d["needs"]))
ck("one notification each: to Shavez in Hindi, to the owner in English", [t[0] for t in TOLD] == ["shavez", "manoj"] and "मरीज़" in TOLD[0][1] and TOLD[1][1].startswith("Given to Shavez"), TOLD)
TOLD.clear()
lst()
ck("... and not again", TOLD == [])
s1 = get("/portal/console/staff", "shavez", name="staff_auto")[1]
ck("his page says what to do, and has the two answers", "पूछें क्या तकलीफ़ है" in s1 and "बात हो गई, सुलझ गया" in s1 and "डॉक्टर साहब देखें" in s1)
sm = lambda: json.loads(sqlite3.connect(RULES).execute("SELECT v FROM summary").fetchone()[0])     # noqa: E731
ck("the summary names them for the red bar and the console", sorted(x[1] for x in sm()["given"]) == sorted(nn) and not [x for x in sm()["who"] if x[0] in nn], sm())
sys.path.insert(0, KIT)
exec(cut("def s1455_lines(", "\n\n\n"), ns)
os.environ["CALL_RULES_STORE"] = RULES
import check_screens as KS   # noqa: E402
now_s = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
wipe.execute("UPDATE summary SET at=?", (now_s,))
wipe.commit()
bar_ = KS.s1455_given("shavez")
ck("the red bar: his alone, with the names", bar_ and bar_["n"] == len(nn) and all(n_ in bar_["small"] for n_ in nn) and bar_["go"] == "/portal/console/staff" and KS.s1455_given("alisha") is None and KS.s1455_given("") is None, bar_)
KS.R = types.SimpleNamespace(_who=lambda u: u, CP="/finance/checks")
KS._json_gate = lambda: ("shavez", None)
KS._s1455_bar_before = lambda: KS.jsonify(ok=True, open=3, bar=True, big="Check karein: 3 kaam baaki", small="X-ray photo 3", btn="K", go="/finance/checks?go=first")
with app.test_request_context():
    a1 = KS._s1022_api_bar().get_json()
    KS._json_gate = lambda: ("alisha", None)
    a2 = KS._s1022_api_bar().get_json()
    KS.s1455_given, kg = (lambda w: 1 // 0), KS.s1455_given
    a3 = KS._s1022_api_bar().get_json()
    KS.s1455_given = kg
ck("Check karein's own bar stands as it was beside it", a1["open"] == 3 and a1["big"].startswith("Check karein") and a1["dr"]["n"] == len(nn) and "dr" not in a2 and a2["open"] == 3 and a3 == a2, (a1, a3))
ns["CALL_RULES_STORE"] = RULES
ln = ns["s1455_lines"]()
ck("the command console: with Shavez, by name, under 'Waiting on staff'", len(ln) == 1 and ln[0]["dot"] == "n" and "with Shavez" in ln[0]["text"] and all(n_ in ln[0]["text"] for n_ in nn), ln)
sh_ = open(os.path.join(KIT, "shavez_home.py"), encoding="utf-8").read()
ck("his home has the red strip above Check karein", 0 < sh_.index("id=dr ") < sh_.index("id=ck ") and "dr(d&&d.dr)" in sh_)
g1 = d["given"][0]["given"]
TOLD.clear()
ck("an answer without one of the two is not taken", post("/portal/console/staff/api/given", {"id": g1["id"], "text": "ok theek"}, "shavez", "X-Staff-Console")[0] == 400)
code, j = post("/portal/console/staff/api/given", {"id": g1["id"], "text": "Dawa se aaram hai", "how": "settled"}, "shavez", "X-Staff-Console")
ck("settled: the owner is told, with the words", code == 200 and [(t[0], t[1], t[2]) for t in TOLD] == [("manoj", "Settled by Shavez: " + g1["name"], "Dawa se aaram hai")], (j, TOLD))
TOLD.clear()
d = lst()
ck("... he has nothing to do: in no 'Needs you', resting a week", g1["name"] not in [r_["name"] for r_ in d["needs"] + d["given"]] and [r_["st"]["why"] for r_ in d["rest"] if r_["name"] == g1["name"]] == ["settled by Shavez"] and not TOLD, d["rest"])
wipe.execute("UPDATE summary SET at=?", (now_s,))
wipe.commit()
ck("the red bar drops him at once", g1["name"] not in ((KS.s1455_given("shavez") or {}).get("small") or ""))
ln = ns["s1455_lines"]()
ck("the command console says what was settled", any(x["dot"] == "g" and "Dawa se aaram hai" in x["text"] and g1["name"] in x["b"] for x in ln), ln)
ck("'With Shavez' keeps his words for a week", "Dawa se aaram hai" in get("/portal/console/api/fu/body/given", name="given2")[1])
d8 = lst(NOW + dt.timedelta(days=8))
ck("after a week the list asks for him again, never as a problem", g1["name"] in [r_["name"] for b_ in d8["bands"] for r_ in b_[3]] and g1["name"] not in [r_["name"] for r_ in d8["needs"] + d8["given"]], [r_["name"] for r_ in d8["needs"]])
lst()
g2 = next(r_ for r_ in lst()["given"])
code, j = post("/portal/console/api/fu/act", {"pid": g2["pid"], "due": g2["due"], "act": "takeback"}, "manoj", "X-Call-Console")
ck("what he takes back stays with him", code == 200 and g2["name"] in [r_["name"] for r_ in lst()["needs"]] and g2["name"] in [r_["name"] for r_ in lst()["needs"]], j)
O = lambda **k: CR.outcome(dict(G["call"](3), **k), {}, {}, NOW)[0]     # noqa: E731
ck("the AI could not follow the call, staff pressed 'to the doctor': not clear, never 'has a problem'", O(ai="UNCLEAR", claimed="problem") == "unclear")
ck("the AI heard a problem: it stands", O(ai="escalated", claimed="") == "problem" and O(ai="problem", claimed="coming") == "problem")
ck("a call nobody could read: staff's word, and said to be so", O(ai="", claimed="problem") == "staff_problem" and "staff wrote" in CR.WORDS["staff_problem"])
ck("staff's other words still help an unclear call", O(ai="UNCLEAR", claimed="k_coming") == "coming")
print("RESULT S1455 %d/%d" % (sum(R), len(R)))
