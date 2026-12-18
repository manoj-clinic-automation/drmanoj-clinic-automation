"""walk_s1455.py PORTAL_DIR KIT_DIR SCRATCH [console-builder] -- S1448_CALL_LIST_LIVE on made-up patients only: the rules again (walk_s1447), then the screens,
the buttons and the fallbacks through the portal's own routes. Last line: RESULT S1457 n/N. SHOTS=<dir> also writes the pages there."""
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
fp._serve_rec = lambda jk: "REC " + jk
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
ck("its address opens it", "#(fu-needs|fu-given)" in h and "hashchange" in h)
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
# S1457: a patient handed over, from the call that raised it to its result, on a moving clock, with the duty read from made-up punches
import json as _json  # noqa: E402
import threading  # noqa: E402
import call_facts as CF  # noqa: E402
TOLD = []
CR.AUTO = AUTO
MF, PF = os.path.join(W, "master.csv"), os.path.join(W, "punch.csv")
open(MF, "w").write("user_id,name,wd_start,wd_end,sun_start,sun_end,active\n1,Shavez K,09:00,20:30,09:00,14:30,Y\n2,Shivani S,09:00,17:00,09:00,14:30,Y\n3,Alisha A,12:00,20:30,09:00,14:30,Y\n")


def punch(*rows):
    with open(PF, "w") as fh:
        fh.write("user_id,datetime\n" + "".join("%s,%s\n" % r for r in rows))


punch((1, "%s 09:05:00" % TODAY), (2, "%s 09:00:00" % TODAY))
CFG["SR_STAFF_MASTER"], CFG["SR_PUNCH_CSV"] = MF, PF
CC.STAFF_MASTER_DEFAULT, CC.PUNCH_CSV_DEFAULT = MF, PF
import presence as PZ  # noqa: E402 -- the duty code itself, never the clinic's machine or calendar of today
PZ.machine_silent, PZ.clinic_closed, PZ.roster_on = (lambda *x, **k: False), (lambda *x, **k: False), (lambda *x, **k: False)
wipe = sqlite3.connect(RULES)
for t in ("told", "act", "given"):
    wipe.execute("DELETE FROM %s" % t)
wipe.commit()
k2 = con_()


def rang(i, day, hm, ok=1, code="", who="Shavez", direction="Out", back="", rec="f"):
    t = "%s %s:00" % (day.isoformat(), hm)
    jk = "%s_%d" % (PH(i), int(dt.datetime.fromisoformat(t + "+05:30").timestamp()))
    k2.execute("INSERT INTO calls (client_ref_id,category,status,direction,answered,total_duration,customer_ring_duration,customer_talk_duration,recording_filename,ended_at_ist,phone10,join_key) "
               "VALUES ('','obd','x',?,?,'40','20','30',?,?,?,?)", (direction, ok, rec if ok else "", t, PH(i), jk))
    k2.execute("INSERT INTO call_agent VALUES (?,?)", (jk, who))
    k2.commit()
    if code:
        read(jk, day, code, back, who)
    return jk


def read(jk, day, code, back="", who="Shavez"):
    k2.execute("INSERT INTO verdicts (join_key,ai_outcome,agent,claimed_outcome) VALUES (?,'UNCLEAR',?,'')", (jk, who))
    k2.commit()
    CF.keep(jk, day.isoformat(), "outgoing", {"next": code, "back_date": back, "confidence": "high"}, os.environ["CALL_FACTS_DB"])


def lst(now=None):
    if now is not None:
        _Now.at = now
    CR.forget()
    return CC.followup_list(con_(), _Now.at, fin_db=FIN, inbox_path="x")


at = lambda h, m=0, d=0: NOW.replace(hour=h, minute=m) + dt.timedelta(days=d)      # noqa: E731
to = lambda who: [(t[1], t[2], t[3]) for t in TOLD if t[0] == who]      # noqa: E731
names = lambda rs: [r["name"] for r in rs]      # noqa: E731
CR.tell = lambda *x: TOLD.append(x)
_Now.at = at(11)
k2.execute("DELETE FROM calls WHERE phone10 IN (?,?,?,?,?,?)", tuple(PH(i) for i in (2, 3, 31, 32, 33, 34)))
k2.commit()
CR.AUTO = ()
lst()
CR.AUTO = AUTO
TOLD.clear()
jc = rang(3, TODAY - dt.timedelta(days=7), "10:06", code="unhappy", who="Shivani")
jb = rang(2, TODAY, "09:49", code="abusive", who="Reception")
d = lst(at(23, 0, -1))
ck("nothing is handed over at night", not d["given"] and not TOLD, TOLD)
d = lst(at(11, 1))
ck("a complaint and bad language go to Shavez by themselves", sorted((r["name"], r["reason"][0]) for r in d["given"] if r["name"] in ("Chandan", "Babu Lal")) == [("Babu Lal", "Bad language"), ("Chandan", "Complaint")], d["given"])
extra = [r for r in d["given"] if r["name"] not in ("Chandan", "Babu Lal")]
ck("only those two in this clinic", not extra, names(extra))
ck("Shavez and the owner are told at the same moment", [t[0] for t in TOLD] == ["shavez", "manoj"] and TOLD[0][1] == "Call 2 patients" and "Bad language - Babu Lal (1002)" in TOLD[0][2] and "Complaint - Chandan (1003)" in TOLD[0][2]
   and "Listen to the recordings first" in TOLD[0][2] and TOLD[0][3] == "/portal/console/staff#given" and TOLD[1][1] == "Given to Shavez: 2 patients", TOLD)
G3, G2 = (next(r["given"]["id"] for r in d["given"] if r["name"] == n) for n in ("Chandan", "Babu Lal"))
TOLD.clear()
lst()
ck("... once", not TOLD)
s1 = get("/portal/console/staff", "shavez", name="staff_new")[1]
v1 = s1.split('id="p-wa"')[0]
ck("his page: reason - name (ID), diagnosis, time and date, what to ask", "Complaint - Chandan</b> (1003)" in v1 and "Ask what the complaint is. Do not argue." in v1 and "Bad language - Babu Lal" in v1 and "Ask what upset them. Stay cool." in v1
   and "10:06, 11 Dec" in v1 and "Knee Osteoarthritis" in v1)
ck("every earlier call is there, the one it came of first, with Listen", 'data-jk="%s" data-src="1"' % jc in v1 and 'data-jk="%s" data-src="1"' % jb in v1 and "&#9654; Listen" in v1)
ck("Call waits for the recording", v1.count("Call (listen first)") == 2 and v1.count("gvk") >= 2 and re.search(r'class="bcall gvk"[^>]* disabled', v1) is not None)
ck("no transcript on a staff page", "transcript" not in v1.lower())
ck("no 'Settled' to tap before a call", 'data-how="settled"' not in v1 and 'data-how="doctor"' in v1)
ck("not on another's page", "Chandan</b> (1003)" not in get("/portal/console/staff", "shivani")[1].split("Listen, then call")[0] and "Listen, then call" not in get("/portal/console/staff", "shivani")[1])
ck("the recording plays for the one it was given to", get("/portal/console/staff/api/givenrec/%d/%s" % (G3, jc), "shavez") == (200, "REC " + jc))
ck("... not for another, not another call, not after a made-up number", get("/portal/console/staff/api/givenrec/%d/%s" % (G3, jc), "shivani")[0] == 403 and get("/portal/console/staff/api/givenrec/%d/%s" % (G3, jb), "shavez")[0] == 403
   and get("/portal/console/staff/api/givenrec/%d/%s" % (G3 + 90, jc), "shavez")[0] == 403 and get("/portal/console/staff/api/givenrec/%d/%s" % (G3, jc), "manoj")[0] == 404)
v1 = get("/portal/console/staff", "shavez", name="staff_heard")[1]
ck("once heard, Call is open, also after the page is opened again", v1.count("Call (listen first)") == 1)
b = get("/portal/console/api/fu/body/given", name="given_a")[1]
ck("the owner sees: the reason, that it was heard, and that he has not called", "Complaint: went by itself to Shavez 11:01" in b and "Shavez listened to the recording, 11:01" in b and "Shavez has not listened to the recording yet" in b and "Not called yet" in b, b[:900])
ck("each patient has his own address", 'data-gid="%d"' % G3 in b and "fu-given)(?:" in get("/portal/console")[1])
sm = lambda: _json.loads(sqlite3.connect(RULES).execute("SELECT v FROM summary").fetchone()[0])      # noqa: E731
sys.path.insert(0, KIT)
os.environ["CALL_RULES_STORE"] = RULES
import check_screens as KS   # noqa: E402


def red(who="shavez"):
    lst()
    wipe.execute("UPDATE summary SET at=?", (dt.datetime.now().strftime("%Y-%m-%d %H:%M"),))
    wipe.commit()
    return KS.s1455_given(who)


r_ = red()
ck("the red bar, folded: his words", r_["big"] == "Call 2 patients. Listen to the recording before calling." and "Complaint - Chandan" in r_["small"] and "Bad language - Babu Lal" in r_["small"] and r_["go"] == "/portal/console/staff#given" and red("alisha") is None, r_)
# the first hour, the evening
TOLD.clear()
lst(at(11, 40))
ck("not yet an hour: quiet", not TOLD, TOLD)
lst(at(12, 2))
lst(at(12, 8))
ck("an hour: Shavez alone, once", to("manoj") == [] and [t[0] for t in to("shavez")] == ["Not called yet: 2 patients"], TOLD)
TOLD.clear()
ck("'Settled' is not taken before there is a call to settle", post("/portal/console/staff/api/given", {"id": G3, "how": "settled"}, "shavez", "X-Staff-Console")[0] == 400)
# Chandan: no answer, again in two hours, then he rings back, then he is coming
jn = rang(3, TODAY, "12:30", ok=0)
d = lst(at(12, 40))
p3 = next(r for r in d["given"] if r["name"] == "Chandan")["prog"]
ck("no answer: he stays, one try", p3["state"] == "tried" and len(p3["tries"]) == 1 and not TOLD, (p3, TOLD))
ck("his page says the try and when to try again", "1 try: 12:30, 18 Dec. Try again after 14:30." in get("/portal/console/staff", "shavez", name="staff_tried")[1], re.findall(r"\d tr[^<]{0,60}", get("/portal/console/staff", "shavez")[1]))
lst(at(14, 35))
ck("two hours on: try again", ("Try again: Chandan (1003)", "1 try so far.", "/portal/console/staff#g%d" % G3) in to("shavez") and not to("manoj"), TOLD)
TOLD.clear()
rang(3, TODAY, "14:50", ok=0, who="", direction="In")
lst(at(14, 55))
lst(at(14, 58))
ck("he rang back and nobody picked up: at once, once", to("shavez") == [("Chandan (1003) called you back", "Nobody picked up. Call now.", "/portal/console/staff#g%d" % G3)], TOLD)
ck("... and on his page", "The patient called back at 14:50, 18 Dec" in get("/portal/console/staff", "shavez", name="staff_back")[1])
TOLD.clear()
jok = rang(3, TODAY, "15:10")
d = lst(at(15, 12))
ck("his call is being read: nobody is told anything", next(r for r in d["given"] if r["name"] == "Chandan")["prog"]["state"] == "reading" and not TOLD, TOLD)
ck("... and he is told there is nothing to do", "The call is being read. Nothing to do now." in get("/portal/console/staff", "shavez")[1])
read(jok, TODAY, "coming", (TODAY + dt.timedelta(days=2)).isoformat())
lst(at(22, 0))
ck("at night no result is told; it waits for the morning", not TOLD, TOLD)
d = lst(at(15, 20))
ck("the call says coming: settled by itself, both are told, with the day", to("manoj") == [("Settled: Chandan (1003)", "Coming 20 Dec", "/portal/console#fu-given/g%d" % G3)] and to("shavez") == [("Settled: Chandan (1003)", "Nothing more to do.", "/portal/console/staff")], TOLD)
ck("... he rests till that day, and is in no 'Needs you'", "Chandan" not in names(d["given"] + d["needs"]) and [r["st"]["why"] for r in d["rest"] if r["name"] == "Chandan"] == ["coming"], [(r["name"], r["st"]) for r in d["rest"]][:3])
TOLD.clear()
lst()
ck("... told once", not TOLD)
b = get("/portal/console/api/fu/body/given", name="given_b")[1]
ck("under 'With Shavez' for seven days with every call: tries, recording, transcript road, the result", "Result: Settled, 15:20. Coming 20 Dec" in b and "1 try without an answer: 18 Dec 12:30" in b and jok in b and jn not in re.findall(r"playJk\('([^']+)'", b) and "nobody picked up" in b, b[-1500:])
_Now.at = at(11, 0, 5)
d5 = CR.followup_list(CC, con_(), at(11, 0, 5), fin_db=FIN, inbox_path="x", share_write=False)
ck("... and what the AI heard in each call, with the day", "AI: not satisfied" in b and "AI: coming, 20 Dec" in b)
ck("... did not come on that day: back on the calling list, not resting on", "Chandan" in [r["name"] for x in d5["bands"] for r in x[3]], [(r["name"], r["st"]["st"]) for r in d5["rest"]][:5])
_Now.at = at(15, 20)
ck("... gone from there after a week", "Coming 20 Dec" not in b or "Chandan" not in names(lst(at(11, 0, 8))["settled_rows"]))
_Now.at = at(15, 21)
wipe.execute("DELETE FROM told WHERE k LIKE 'six:%' OR k LIKE 'four:%' OR k LIKE 'hour:%' OR k LIKE 'need:%' OR k LIKE 'auto:%' OR k LIKE 'absent:%'")
wipe.commit()
lst()
exec(cut("def s1455_lines(", "\n\n\n"), ns)
ns["CALL_RULES_STORE"] = RULES
r_ = red()
ln = ns["s1455_lines"]()
ck("the command console: who is with Shavez and what was settled, each opening that patient", any(x["dot"] == "n" and "Babu Lal (bad language)" in x["text"] and x["href"].endswith("#fu-given/g%d" % G2) for x in ln)
   and any(x["dot"] == "g" and "Coming 20 Dec" in x["text"] and x["b"] == "Chandan:" and x["href"].endswith("/g%d" % G3) for x in ln), ln)
ck("the red bar: one left, opening him", r_["n"] == 1 and r_["big"].startswith("Call 1 patient.") and r_["go"].endswith("#g%d" % G2), r_)
# Babu Lal: nobody called him
TOLD.clear()
lst(at(16, 5))
ck("four o'clock: Shavez is warned", to("shavez") == [("Not called yet: Babu Lal (1002)", "Doctor will be told at 6 pm.", "/portal/console/staff#g%d" % G2)] and not to("manoj"), TOLD)
TOLD.clear()
lst(at(18, 3))
lst(at(18, 9))
ck("six o'clock: both, once", [t[0] for t in to("shavez")] == ["Doctor has been told: Babu Lal (1002)"] and [t[0] for t in to("manoj")] == ["Shavez has not called: Babu Lal (1002)"], TOLD)
TOLD.clear()
ju = rang(2, TODAY, "18:20")
read(ju, TODAY, "unclear")
d = lst(at(18, 30))
ck("the AI could not follow the call: Shavez is asked, nobody else", next(r for r in d["given"] if r["name"] == "Babu Lal")["prog"]["state"] == "ask" and ("Call not clear: Babu Lal (1002)", "Tap Settled or Doctor to decide.", "/portal/console/staff#g%d" % G2) in to("shavez") and not to("manoj"), TOLD)
v1 = get("/portal/console/staff", "shavez", name="staff_ask")[1]
ck("his page asks with two buttons", "Call not clear. What happened?" in v1 and 'data-how="settled"' in v1 and 'data-how="doctor"' in v1)
ck("the red bar says so", red()["big"] == "1 call not clear. Tap Settled or Doctor to decide.", red())
ck("another cannot answer it, nor the owner, nor with a word that is none", post("/portal/console/staff/api/given", {"id": G2, "how": "settled"}, "shivani", "X-Staff-Console")[0] in (400, 409)
   and post("/portal/console/staff/api/given", {"id": G2, "how": "settled"}, "manoj", "X-Staff-Console")[0] == 403 and post("/portal/console/staff/api/given", {"id": G2, "how": "x"}, "shavez", "X-Staff-Console")[0] == 400)
TOLD.clear()
code, j = post("/portal/console/staff/api/given", {"id": G2, "how": "doctor"}, "shavez", "X-Staff-Console")
ck("Doctor to decide: one tap, no writing", code == 200 and to("manoj") == [("Please decide: Babu Lal (1002)", "Shavez asks you to decide", "/portal/console#fu-needs/g%d" % G2)], (j, TOLD))
d = lst()
ck("he stands in 'Needs you'", "Babu Lal" in names(d["needs"]) and "Babu Lal" not in names(d["given"]))
ck("a second answer is not taken", post("/portal/console/staff/api/given", {"id": G2, "how": "doctor"}, "shavez", "X-Staff-Console")[0] == 409)
b = get("/portal/console/api/fu/body/needs", name="needs_a")[1]
ck("with the result and the buttons", "Result: For you to decide" in b and "Keep calling" in b and 'data-gid="%d"' % G2 in b and '<option value="shivani">' in b)
TOLD.clear()
due2 = next(r["due"] for r in d["needs"] if r["name"] == "Babu Lal")
code, j = post("/portal/console/api/fu/act", {"pid": "1002", "due": due2, "act": "give", "to": "shivani", "note": "Offer a Sunday slot"}, "manoj", "X-Call-Console")
G5 = next(r["given"]["id"] for r in lst()["given"] if r["name"] == "Babu Lal")
ck("he gives him on, to Shivani, with a note: she is told it is the doctor's word", code == 200 and j["msg"] == "Given to Shivani ✓" and to("shivani")[0] == ("Doctor says call again: Babu Lal (1002)", "Bad language. Doctor: Offer a Sunday slot", "/portal/console/staff#g%d" % G5), (j, TOLD))
ck("... and stands on her page with it", "Doctor: Offer a Sunday slot" in get("/portal/console/staff", "shivani")[1] and "Babu Lal</b> (1002)" not in get("/portal/console/staff", "shavez")[1])
ck("the red bar is each one's own", red("shivani")["n"] == 1 and "Babu Lal" in red("shivani")["small"] and red("shavez") is None, (red("shivani"), red("shavez")))
ck("nobody else may be given a patient", post("/portal/console/api/fu/act", {"pid": "1002", "due": due2, "act": "give", "to": "darpan"}, "manoj", "X-Call-Console")[0] == 400)
TOLD.clear()
rang(2, TODAY, "18:50", code="abusive", who="Shivani")
d = lst(at(19, 5))
ck("still a difficulty: to the owner by itself, both told", "Babu Lal" in names(d["needs"]) and to("manoj") == [("Please decide: Babu Lal (1002)", "Used bad language again", "/portal/console#fu-needs/g%d" % G5)] and to("shivani") == [("Sent to doctor: Babu Lal (1002)", "Used bad language again", "/portal/console/staff")], TOLD)
w0 = sm()["who"]
ck("... in the command console's Needs you, in those words", any(x[0] == "Babu Lal" and x[3] == "Shivani: Used bad language again" and x[5] == G5 for x in w0), w0)
TOLD.clear()
code, j = post("/portal/console/api/fu/act", {"pid": "1002", "due": due2, "act": "close"}, "manoj", "X-Call-Console")
d = lst()
ck("he closes it: she hears it, and it is over", code == 200 and to("shivani") == [("Closed by doctor: Babu Lal (1002)", "Nothing more to do.", "/portal/console/staff")] and "Babu Lal" not in names(d["needs"] + d["given"]), (j, TOLD))
# three days without an answer; absence; came by himself
TOLD.clear()
rang(31, TODAY, "10:50", code="distance", who="Shivani")
d = lst(at(19, 10))
g31 = next(r for r in d["given"] if r["name"] == "PuranaB")
ck("too far: 'Distance', with the online consultation", g31["reason"] == ("Distance", "Ask when they can come. Offer online consultation.") and TOLD[0][1].startswith("Call PuranaB") and TOLD[0][2] == "Distance. Listen to the recording first.", TOLD)
for n_ in (1, 2):
    punch((1, "%s 09:05:00" % (TODAY + dt.timedelta(days=n_))))
    rang(31, TODAY + dt.timedelta(days=n_), "10:00", ok=0)
    d = lst(at(10, 30, n_))
    ck("day %d without an answer: still Shavez's" % n_, "PuranaB" in names(d["given"]))
TOLD.clear()
rang(31, TODAY + dt.timedelta(days=3), "10:00", ok=0)
punch((1, "%s 09:05:00" % (TODAY + dt.timedelta(days=3))))
d = lst(at(10, 30, 3))
ck("three days: for the owner", "PuranaB" in names(d["needs"]) and to("manoj")[0][:2] == ("Please decide: PuranaB (1031)", "No answer on 3 days, 3 tries"), TOLD)
TOLD.clear()
punch((2, "%s 09:00:00" % (TODAY + dt.timedelta(days=4))))
rang(32, TODAY + dt.timedelta(days=3), "18:00", code="cost", who="Alisha")
d = lst(at(11, 30, 4))
lst(at(12, 45, 4))
lst(at(18, 45, 4))
ck("Shavez absent: the owner is told once, Shavez gets no reminders", [t[0] for t in to("manoj")][-1] == "Shavez is absent" and len([t for t in to("manoj") if t[0] == "Shavez is absent"]) == 1 and not [t for t in to("shavez") if t[0].startswith(("Not called", "Doctor has"))], TOLD)
jp = rang(33, TODAY + dt.timedelta(days=4), "18:50", code="refuses", who="Alisha", rec="")
TOLD.clear()
punch((1, "%s 09:05:00" % (TODAY + dt.timedelta(days=5))), (1, "%s 14:30:00" % (TODAY + dt.timedelta(days=5))))
d = lst(at(15, 30, 5))
ck("gone home: no reminder", d["given"] and not [t for t in to("shavez") if t[0].startswith(("Not called yet", "Try again"))], TOLD)
# the old rows of this morning, and pieces
ck("a hand-over of this morning's kit is read by the new one", CR.reason_of({"at": "2026-12-18 10:41:00", "said": "has a problem"}) == ("Problem", "Ask what the problem is."))
P0 = lambda **k: dict({"ch": "", "answered": True, "t": at(10), "end": at(10), "has_rec": True, "jk": "a", "direction": "Out", "ai": "", "final": "", "claimed": ""}, **k)      # noqa: E731
G0 = {"at": "%s 10:30:00" % TODAY, "said": "has a problem"}
pr = lambda hist, fx, now=at(12): CR.progress(G0, hist, fx, {}, now)      # noqa: E731
fx0 = {"a": ("problem", None), "b": ("call_later", (NOW + dt.timedelta(days=2)).date()), "c": ("other", None), "d": ("better", None)}
ck("the newer reading of the first call names the reason", CR.reason_of(G0, [P0()], {"a": ("abusive", None)}, {}, at(12))[0] == "Bad language" and CR.reason_of(G0, [P0()], fx0, {}, at(12))[0] == "Problem")
ck("'call me later' is not a result", pr([P0(), P0(t=at(11), jk="b")], fx0)["state"] == "later")
ck("a call about something else, or not understood, is asked", pr([P0(), P0(t=at(11), jk="c")], fx0)["state"] == "ask")
ck("feeling better: settled", pr([P0(), P0(t=at(11), jk="d")], fx0)["words"] == "Feeling better")
ck("the call before the hand-over is no result", pr([P0()], fx0)["state"] == "new")
ck("no recording: Call is open at once", pr([P0(has_rec=False)], fx0)["jk"] == "")
for code in CF.NEXT:
    ck("what the AI may say has a road: %s" % code, code in CR.GOOD or code in CR.BAD or code in ("call_later", "other", "unclear"))
ck("each reason has its words", all(w in CR.REASON for w in CR.AUTO))
KS.R = types.SimpleNamespace(_who=lambda u: u, CP="/finance/checks")
KS._json_gate = lambda: ("shavez", None)
KS._s1455_bar_before = lambda: KS.jsonify(ok=True, open=3, bar=True, big="Check karein: 3 kaam baaki", small="X-ray photo 3", btn="K", go="/finance/checks?go=first")
with app.test_request_context():
    a1 = KS._s1022_api_bar().get_json()
    KS.s1455_given, kg = (lambda w: 1 // 0), KS.s1455_given
    a3 = KS._s1022_api_bar().get_json()
    KS.s1455_given = kg
ck("Check karein's own bar stands as it was beside it", a1["open"] == 3 and a1["big"].startswith("Check karein") and "dr" not in a3 and a3["open"] == 3, (a1, a3))
NR = []
rl, CC.followup_list = CC.followup_list, lambda *x, **k: NR.append(1)
wipe.execute("UPDATE summary SET at=?", (at(11).strftime("%Y-%m-%d %H:%M"),))
wipe.commit()
ck("the timer reads the list when no page has, never at night", CR.look(CC, at(11, 1).replace(tzinfo=None)) is False and CR.look(CC, at(11, 6).replace(tzinfo=None)) is True and CR.look(CC, at(23).replace(tzinfo=None)) is False and len(NR) == 1)
CC.followup_list = rl
GOT = []
sys.modules["ring_common"] = types.SimpleNamespace(push_user=lambda u, p: (GOT.append((u, p["title"], p["url"])), (1, 0))[1])
REAL_TELL("manoj", "T", "b", "/x", "t")
[t.join(3) for t in threading.enumerate() if t is not threading.current_thread() and t.name != "beat" and not t.daemon]
import time as _t  # noqa: E402
_t.sleep(0.3)
ck("the notice goes on the clinic app's own road", GOT == [("manoj", "T", "/x")], GOT)
O = lambda **k: CR.outcome(dict(G["call"](3), **k), {}, {}, NOW)[0]     # noqa: E731
ck("the AI could not follow the call, staff pressed 'to the doctor': not clear, never 'has a problem'", O(ai="UNCLEAR", claimed="problem") == "unclear")
ck("a call nobody could read: staff's word, and said to be so", O(ai="", claimed="problem") == "staff_problem" and "staff wrote" in CR.WORDS["staff_problem"])
print("RESULT S1457 %d/%d" % (sum(R), len(R)))
