#!/usr/bin/env python3
"""walk_s1540.py <portal code dir with the kit's files> <dir with call_api.py, made> [<dir for the drawn page>] -- S948/S951's made-up clinic, a made-up calls.db, phone_rec.db and call_rules.db."""
import datetime as dt, importlib.util, json, os, re, sqlite3, sys, tempfile, time
sys.dont_write_bytecode = True
P, KIT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); DRAW = sys.argv[3] if len(sys.argv) > 3 else ""
root = tempfile.mkdtemp(prefix="s1540w_"); J = lambda *a: os.path.join(root, *a)
os.environ.update(CALLS_FRESH_DB=J("calls.db"), CALLS_FRESH_OFF=J("OFF"), RING_PORTAL_DIR=P, PORTAL_CALL_RULES_DB=J("rules.db"), PHONE_REC_DB=J("phone_rec.db"), PHONE_REC_DIR=J("rec"), CALL_PRESS=P + "/call_press.py", CC_CONSOLE_DB=J("c.db"))
sys.argv = [sys.argv[0], "walk", P]; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), P]
n = [0, 0]
def ok(c, w):
    n[0] += 1
    if not c: n[1] += 1; print("   RED ", w)
def tr(f, w):
    try: ok(f(), w)
    except Exception as ex: ok(False, "%s -- %r" % (w, ex))                  # noqa: E701
import walk_s951 as Y
W = Y.W; W.CODE = P; ph, TD, NOW = W.ph, W.TODAY, W.NOW
con_p, inbox_p = Y.fixture(root)
at = lambda hm: "%sT%s:30+05:30" % (TD, hm)
ts = lambda hm: int(dt.datetime.strptime(TD + " " + hm, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone(dt.timedelta(hours=5, minutes=30))).timestamp())
def call(ref, cat, st, d, a, hm, num, dur="16"):
    c = sqlite3.connect(con_p); c.execute("INSERT INTO calls (client_ref_id,ref_id,session_id,category,status,direction,answered,total_duration,ended_at_ist,phone10,join_key) VALUES (?,?,?,?,?,?,?,?,?,?,NULL)",
        (ref, "u" + ref, "s" + ref, cat, st, d, a, dur, at(hm), num)); c.commit(); c.close()
c = sqlite3.connect(con_p); c.execute("INSERT OR REPLACE INTO meta VALUES ('built_at', ?)", (TD + "T11:25:00",)); c.commit(); c.close()
call("IN-a", "incoming", "missed", "In", 0, "09:05", ph(2301)); call("CC%d-1x" % ts("09:10"), "obd", "missed", "Out", 0, "09:11", "")          # rang, was tried, not reached
call("IN-b", "incoming", "missed", "In", 0, "09:20", ph(2302))                                                                                       # rang; spoken to from the phone itself
call("IN-c", "incoming", "missed", "In", 0, "09:25", ph(2303))                                                                                       # rang; only a refused press
call("IN-d", "incoming", "missed", "In", 0, "09:26", ph(2304))                                                                                       # rang; nobody pressed
call("IN-e", "incoming", "missed", "In", 0, "11:00", ph(2305))                                                                                       # rang; called back just now
call("CC%d-9z" % ts("08:00"), "obd", "missed", "Out", 0, "08:01", "")                                                                             # nobody knows whose: stays numberless
c = sqlite3.connect(J("calls.db")); c.execute("CREATE TABLE call_log_raw (client_ref_id TEXT PRIMARY KEY, ref_id, session_id, category, status, total_duration, customer_result, customer_talk_duration,"
    " customer_ring_duration, recording_filename, ended_at_ist, captured_at_ist, source_event, phone10, events INTEGER, first_written_at TEXT, written_at TEXT)")
def fresh(ref, st, hm):
    c.execute("INSERT INTO call_log_raw VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (ref, "u" + ref, "s" + ref, "obd", st, 50, "", 30, 5, "", at(hm), at(hm), "call.summary", "", 1, at(hm), at(hm))); c.commit()
fresh("CC%d-5q" % ts("11:20"), "bridged", "11:21")
import phone_rec as Q
Q.init(); r_ = sqlite3.connect(J("phone_rec.db"))
def rec(k, hm, num, secs, text, st="done"):
    r_.execute("INSERT INTO rec (key,at,who,num,bytes,secs,got_at,st,text) VALUES (?,?,?,?,?,?,?,?,?)", (k, "%s %s:00" % (TD, hm), num, num, 9, secs, "", st, text)); r_.commit()
rec("k1", "09:40", ph(2302), 33, "haan ji"); rec("k2", "09:41", ph(2304), 5, "hello"); rec("k3", "09:42", ph(2304), 20, "", "short"); rec("k4", "09:20", ph(2303), 40, "before she rang"); rec("k5", "10:00", ph(2399), 40, "nobody waiting")
import call_rules; call_rules._store(J("rules.db")).close(); rules = sqlite3.connect(J("rules.db"))
rules.execute("INSERT INTO calling VALUES (?,?,?)", (ph(2301), "shivani", TD + " 09:10:01")); rules.commit()

try:
    import call_press as CP
except ImportError:
    CP = None
ok(CP is not None, "the press log is there")
if CP:
    CP.init(dt.datetime.strptime(TD + " 08:30:00", "%Y-%m-%d %H:%M:%S")); CP.init()
    ok(CP.since() == TD + " 08:30:00", "the log's first minute is kept")
    os.environ["CC_CONSOLE_DB"] = con_p
    a, b = CP.backfill(con_p); ok(b == 1 and CP.backfill(con_p)[1] == 0, "the past: one given back by the call list's own mark, the unknown left alone, once")
    AT = lambda hm: dt.datetime.strptime("%s %s:05" % (TD, hm), "%Y-%m-%d %H:%M:%S")
    CP.put("CC%d-5q" % ts("11:20"), ph(2305), agent="Reception Mobile", at=AT("11:20")); CP.put("CC%d-5q" % ts("11:20"), ph(2305), who="shivani")
    ok(CP._rows("SELECT agent, who, ok FROM press WHERE phone=?", (ph(2305),)) == [("Reception Mobile", "shivani", 1)], "the two writers make one line")
    CP.put("", ph(2303), who="shivani", ok=False, why="the list on the screen was old, 98" + "7650" + "1234", at=AT("09:30"))
    ok("1234" in CP._rows("SELECT why FROM press WHERE ok=0")[0][0] and "7650" not in CP._rows("SELECT why FROM press WHERE ok=0")[0][0], "a number in a reason is cut")
    ok(CP.put("x", "12") is False and CP.put("PRESS1", ph(2306), agent="Shivani Srivastava", at=AT("09:50")), "no number: not written")
    ln = CP.lines(ph(2306), AT("09:45"), at=NOW); ok(len(ln) == 1 and "09:50, Shivani pressed Call: asked of MyOperator, no word came back" in ln[0], "asked, no word back: said")
    ok(CP.lines(ph(2306), AT("09:45"), known={"PRESS1"}, at=NOW) == [] and CP.lines(ph(2306), AT("08:00"), at=NOW), "a press that became a call is not said twice")
    ok(CP.lines(ph(2304), AT("08:00"), at=NOW) == [], "before the log began it claims nothing")
    st0 = CP.STORE; CP.STORE = "/nonexistent/x.db"; ok(CP.put("a", ph(1)) is False and CP.refs() == {} and CP.lines(ph(1), AT("09:00")) == [], "a store that cannot be opened stops nothing"); CP.STORE = st0

app, cc = Y.setup(root, con_p, inbox_p, NOW); cl = app.test_client(); D = W.H("manoj", "doctor")
def people():
    import calls_fresh as CF
    k = sqlite3.connect("file:%s?mode=ro" % con_p, uri=True); k.row_factory = sqlite3.Row; CF.overlay(k)
    pp, items, nn = cc.build_people(k, TD, TD, NOW); k.close()
    return {p["phone"]: p for p in pp}, items, nn
G, items, nn = people(); s = lambda x: (G.get(ph(x)) or {}).get("state")
ok(s(2301) == "amber" and G[ph(2301)]["calls"][-1]["kind"] == "out_miss", "tried and not reached: said so, no more 'nobody'")
ok(nn == 1, "one call stays without a number, not two or three")
ok(s(2302) == "green" and cc.item_words(G[ph(2302)]["calls"][-1])[0].startswith("Spoken to on the reception phone"), "spoken to from the phone itself: cleared, and said how")
ok(G[ph(2302)]["calls"][-1]["agent_h"].lower() == "reception" and G[ph(2302)]["calls"][-1]["t_h"] == "09:40", "at its time, on the reception phone")
ok(s(2303) == "rose" and s(2304) == "rose", "a talk before the missed call, a few seconds, an empty recording: none of them clears")
ok(ph(2399) not in G, "a phone talk with nobody waiting is laid down nowhere")
ok(s(2305) == "green" and G[ph(2305)]["calls"][-1]["agent_h"].lower() == "reception", "called back a minute ago: cleared at once, before its recording is filed")
for f, w in ((lambda: [x for x in cc.press_words(G[ph(2303)])] and "Shivani pressed Call: it did not go out" in cc.press_words(G[ph(2303)])[0], "the refused press is said"),
             (lambda: cc.press_words(G[ph(2304)]) == ["No Call button has been pressed for this number since then"], "nobody pressed: said"), (lambda: cc.press_words(G[ph(2302)]) == [], "a cleared caller: nothing more")): tr(f, w)
h = cl.get("/portal/console", headers=D); t = h.get_data(as_text=True); ok(h.status_code == 200 and "No Call button has been pressed for this number since then" in t and "it did not go out" in t, "his page carries the lines")
if DRAW: open(DRAW + "/console.html", "w").write(re.sub(r'(<details class="p rose")', r"\1 open", t))
li = Y.lists(cl)[1]; w_ = {r["phone"] for k in ("missed", "again", "eve") for r in li["tabs"][k]}
ok(ph(2302) not in w_ and ph(2305) not in w_ and ph(2304) in w_, "her own list: the spoken ones are off it, the waiting one stays")

# ---- the doors
sent = []
def post(u, b, k, to): sent.append(b); return REPLY
import inspect
env = J("env"); open(env, "w").write("CALL_API_SECRET=x\n"); cc._ro().ivr_agent = lambda lg, agents=None: "Reception Mobile" if lg == "shivani" else ""
REPLY = (200, dict(accepted=True, reference_id="CC1-aa")); r = cc.ivr_call(ph(2310), "shivani", env_path=env, post=post, now=1000.0)
q = lambda x: (CP._rows("SELECT ref, who, ok, why FROM press WHERE phone=? ORDER BY at, rowid", (ph(x),)) if CP else [])
ok(r[0] and q(2310) == [("CC1-aa", "shivani", 1, "")], "a press that went out: the number, who")
r = cc.ivr_call(ph(2310), "shivani", env_path=env, post=post, now=1010.0); ok(not r[0] and len(q(2310)) == 2 and "less than a minute" in q(2310)[1][3], "again within the minute: refused, and written down")
REPLY = (200, dict(accepted=False, reason="agent busy", reference_id="CC2-bb")); cc.ivr_call(ph(2311), "shivani", env_path=env, post=post, now=2000.0); ok(q(2311) == [("CC2-bb", "shivani", 0, "agent busy")], "MyOperator refused")
def boom(*a): raise OSError()
cc.ivr_call(ph(2312), "shivani", env_path=env, post=boom, now=3000.0); ok(q(2312) and q(2312)[0][2:] == (0, "no answer from the IVR server"), "no answer: written down")
cc.ivr_call(ph(2313), "nobody", env_path=env, post=post, now=4000.0); ok(q(2313) and q(2313)[0][2] == 0, "a login without an agent: written down")
r = cl.post("/portal/console/staff/api/call", json={"phone10": ph(2314)}, headers=dict(W.H("shivani"), **{"X-Staff-Console": "1"})); ok(r.status_code == 409 and q(2314) and q(2314)[0][3] == "the list on the screen was old", "an old list: refused, and written down")
sp = importlib.util.spec_from_file_location("call_api", KIT + "/call_api.py"); A = importlib.util.module_from_spec(sp); sp.loader.exec_module(A)
A.read_env = lambda *a: dict(CALL_API_SECRET="k", MYOP_OBD_SECRET="a", MYOP_OBD_XAPIKEY="b", MYOP_PUBLIC_IVR_ID="c"); ac = A.app.test_client()
ag = next(iter([x for x in ("Reception Mobile", "16", "12") if A.resolve_agent(x)]), "16")
A.place_obd_call = lambda b, k: (200, dict(status="success", unique_id="1")); r = ac.post("/call", json=dict(agent=ag, patient_number=ph(2320), reference_id="inbox"), headers={"X-Call-Key": "k"}).get_json()
ok(r["accepted"] and q(2320) and q(2320)[0][0] == r["reference_id"] and q(2320)[0][2] == 1, "MyOperator's door writes down every button's call (here the Inbox's)")
A.place_obd_call = lambda b, k: (400, dict(details="bad")); r = ac.post("/call", json=dict(agent=ag, patient_number=ph(2321), reference_id="IPD5"), headers={"X-Call-Key": "k"}).get_json(); ok(not r["accepted"] and q(2321) and q(2321)[0][2:] == (0, "bad"), "refused there: written down")
A.place_obd_call = lambda b, k: (200, dict(status="success")); getattr(A, "_PRESS", [0])[0] = None; os.environ["CALL_PRESS"] = "/nonexistent.py"; r = ac.post("/call", json=dict(agent=ag, patient_number=ph(2322)), headers={"X-Call-Key": "k"}).get_json(); ok(r["accepted"], "the log missing: the call still goes")
# ---- the AI reading
import types
CT = types.ModuleType("call_transcription"); CT.load_env = lambda: None; CT.require_env = lambda *a: "x"; CT.SarvamAI = lambda **k: None; CT.SHORT_CALL_THRESHOLD_S = 30
CV = types.ModuleType("call_verdict"); CV.requests = None; CV.require_env = lambda *a: "x"; CV.DEFAULT_MODEL = "m"; CV.call_ai_judge = lambda *a: "{\"kind\":\"\"}" if CV.requests else CV.requests.exceptions
sys.modules.update(call_transcription=CT, call_verdict=CV)
tr(lambda: Q._engines()[1]("t", 9).startswith("{"), "the AI reading has what it needs")
# ---- speed
big = sqlite3.connect(con_p); big.executemany("INSERT INTO calls (client_ref_id,category,status,direction,answered,total_duration,ended_at_ist,phone10) VALUES (?,?,?,?,?,?,?,?)",
    [("IN-z%d" % i, "incoming", "missed", "In", 0, "5", "2026-11-%02dT10:00:00+05:30" % (1 + i % 20), ph(4000 + i % 900)) for i in range(9000)]); big.commit(); big.close()
for i in range(150): r_.execute("INSERT INTO rec (key,at,who,num,bytes,secs,got_at,st,text) VALUES (?,?,?,?,?,?,?,?,?)", ("b%d" % i, TD + " 10:0%d:00" % (i % 10), "", ph(4000 + i), 9, 30, "", "done", "x"))
r_.commit(); t0 = time.time(); people(); took = time.time() - t0; ok(took < 1.5, "9000 calls and 150 recordings: %.2f s" % took)
print("WALK %s: %d checks, %d red" % ("RED" if n[1] else "GREEN", *n))
