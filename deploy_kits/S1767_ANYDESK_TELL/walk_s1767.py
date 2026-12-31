#!/usr/bin/env python3
"""walk_s1767.py -- S1767_ANYDESK_TELL on a COPY. usage: --fin <finance folder> --ingest <marg_ingest folder> --db <copy of finance.db> [--dump dir]
Made-up AnyDesk numbers, through the PC's own door and the owner's page.  Last line RESULT n/n."""
import datetime as D, json, os, re, sqlite3, sys
A = dict(zip(sys.argv[1::2], sys.argv[2::2])); sys.dont_write_bytecode = True; DB = os.path.abspath(A["--db"])
SEEN = DB + ".seen"; STUB = DB + ".push"
for p in (STUB,):
    if os.path.exists(p): os.remove(p)
os.environ.pop("ORDER_PUSH_NONE", None); os.environ["ORDER_PUSH_STUB"] = STUB
if os.path.exists(SEEN): os.remove(SEEN)
os.environ.update(FINANCE_MARG_TOKEN="walk", S722_SEEN_FILE=SEEN, FINANCE_DB=DB)
sys.path[:0] = [os.path.abspath(A["--fin"]), os.path.abspath(A["--ingest"])]
from flask import Flask, jsonify
import marg_door as MD
MD.sys.path[:] = [p for p in sys.path if not p.startswith("/root/marg_ingest")] if A["--ingest"] != "/root/marg_ingest" else sys.path
import marg_ingest as MI, marg_take as MT; MI.DB_DEFAULT = DB
MT.take = lambda raw, name='', source='': dict(status='REFUSED', md5='', type='', variant='', verdict='REFUSED', lines=0, kept=0, stamp='', date_from='', date_to='', reason='walk')   # no real file is written
con = sqlite3.connect(DB, timeout=60); con.row_factory = sqlite3.Row; OWNER = [True]
def req(*roles, unit="medical"): return ({"user": "manoj", "username": "manoj", "roles": ["checker"]}, None) if OWNER[0] and unit in ("medical", "clinic") else (None, (jsonify(ok=False), 403))
app = Flask("walk"); MD.init(app, lambda: con, req); W = app.test_client()
try: import anydesk_book as B
except ImportError: B = None
ok = n = 0
def T(name, f):
    global ok, n
    n += 1
    try: v, w = f(), ""
    except Exception as e: v, w = False, "  [%s: %s]" % (type(e).__name__, str(e)[:140])          # noqa: BLE001
    ok += bool(v); print(("ok    " if v else "FAIL  ") + name + w)
IST = D.timedelta(hours=5, minutes=30); NOW = D.datetime.utcnow().replace(microsecond=0) + IST
if B:
    TODAY = NOW.date(); B.now = lambda: D.datetime.combine(TODAY, D.time(21, 0))
else: TODAY = NOW.date()
u = lambda day, hms: (D.datetime.fromisoformat("%s %s" % (day, hms)) - IST)
I1, I2, I3 = "900000001", "900000002", "900000003"
def ad(day, hms, pid, what): return dict(src="ad", text="info %s.123       back  %d  77      app.backend_session - %s" % (u(day, hms), pid, what))
def conn(day, hms, i, how="User"): return dict(src="conn", text="Incoming    %s    %s                 %s    %s" % (u(day, hms).strftime("%Y-%m-%d, %H:%M"), how, i, i))
def ses(day, i, shown, pid, ask, start, stop): return [ad(day, ask, pid, "Incoming session request: %s (%s)" % (shown, i))] + ([ad(day, start, pid, "Session started (ok).")] if start else []) + ([ad(day, stop, pid, "Session stopped.")] if stop else [])
H = {"X-Finance-Marg": "walk"}
def post(L, h=None): return W.post("/finance/api/marg-file", json=dict(pc="MEDICAL", version="S1761", lines=L), headers=dict(H, **{"X-Marg-Note": "anydesk"}, **(h or {})))
def page(q="", tag=""):
    h = W.get("/finance/anydesk" + q).get_data(as_text=True)
    if tag and A.get("--dump"): os.makedirs(A["--dump"], exist_ok=True); open(os.path.join(A["--dump"], tag + ".html"), "w").write(h)
    return h
txt = lambda h: re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", re.sub("<style.*?</style>", "", h, flags=re.S)))
q = lambda s, *a: (lambda r: r[0] if r else None)(con.execute(s, a).fetchone())
d0 = TODAY.isoformat(); d1 = (TODAY - D.timedelta(days=40)).isoformat()
msgs = lambda: [json.loads(x)["payload"] for x in open(STUB)] if os.path.exists(STUB) else []
mi0 = q("SELECT COUNT(*) FROM mi_file") if q("SELECT 1 FROM sqlite_master WHERE name='mi_file'") else 0
for t in ("anydesk_line", "anydesk_name", "anydesk_seen", "anydesk_told"): con.execute("DROP TABLE IF EXISTS " + t)
con.execute("DELETE FROM amir_step_log WHERE day=?", (d0,)); con.commit()
T("the door says it takes AnyDesk's lines", lambda: W.get("/finance/api/marg-file", headers=H).get_json()["anydesk"] is True)
T("a wrong key is refused", lambda: post([], {"X-Finance-Marg": "x"}).status_code == 401)
L = ses(d0, I1, "h", 11, "08:50:33", "08:50:37", "08:55:38") + ses(d0, I1, "h", 12, "08:55:45", "", "08:57:07") + ses(d0, I1, "h", 13, "08:57:14", "08:57:29", "09:02:30") \
    + [conn(d0, "08:50:00", I1), conn(d0, "08:57:00", I1)] + ses(d0, I2, "rsc", 14, "12:11:05", "", "12:11:21") + [conn(d0, "12:11:00", I2, "REJECTED")] \
    + [dict(src="svc", text="info 2026-12-31 04:21:19.749 gsvc 1 2 3 anynet.any_socket - Logged in from somewhere"), dict(src="proc", text="x"), dict(src="ad", text="nonsense")]
T("the PC's lines are taken, the rest is not kept", lambda: post(L).get_json()["status"] == "NOTED" and q("SELECT COUNT(*) FROM anydesk_line") == 13)
T("sent twice: nothing twice", lambda: post(L).get_json()["new"] == 0)
T("no line of it becomes a Marg report", lambda: q("SELECT COUNT(*) FROM mi_file") == mi0)
def one():
    V = B.visits(con); v = [x for x in V if x["id"] == I1]
    return len(V) == 2 and len(v) == 1 and v[0]["from"] == d0 + " 08:50:37" and v[0]["to"] == d0 + " 09:02:30" and v[0]["n"] == 2 and v[0]["secs"] == 602 and len(v[0]["parts"]) == 3
T("three connections close together are one visit, in IST, 08:50 - 09:02, 10 minutes connected", one)
T("asked and not let in is its own line", lambda: "asked, was not let in" in txt(page(tag="1_first")) and [v["in"] for v in B.visits(con) if v["id"] == I2] == [False])
T("no name yet: the page asks who it is, and Amir's day is untouched", lambda: page().count("Who is this?") == 1 and page().count("class='c w'") >= 2 and q("SELECT COUNT(*) FROM amir_step_log WHERE day=?", d0) == 0)
T("the numbers are masked on the page's face", lambda: "ending 0001" in page() and I1 not in txt(page()))
def named(i, name, other=""): return W.post("/finance/anydesk/name", data=dict(id=i, name=name, other=other)).status_code == 303
T("named Amir: his day is an AnyDesk day by itself, by the system", lambda: named(I1, "Amir") and [tuple(r) for r in con.execute("SELECT note, by_user FROM amir_step_log WHERE day=? AND step=1", (d0,))] == [("remote", "system")])
T("once only", lambda: post(ses(d0, I1, "h", 15, "10:00:00", "10:00:05", "10:05:00")).status_code == 200 and q("SELECT COUNT(*) FROM amir_step_log WHERE day=? AND step=1", d0) == 1)
def punched(at):
    con.execute("DELETE FROM amir_step_log WHERE day=?", (d0,)); con.execute("INSERT INTO amir_step_log (day, step, done_at, by_user, note) VALUES (?,1,?,'amir','punched')", (d0, d0 + " " + at)); con.commit(); B.mark_amir(con)
    return q("SELECT note FROM amir_step_log WHERE day=? AND step=1 ORDER BY id DESC LIMIT 1", d0)
T("he tapped 'punched' while on AnyDesk: put right; tapped hours apart (at his desk): believed", lambda: punched("08:54:00") == "remote" and punched("17:30:00") == "punched")
T("another name typed; the total of the month by name", lambda: named(I2, "", "BL Computers") and "BL Computers" in page() and "Who is this?" not in page() and "Amir 2 visits" in txt(page(tag="2_named")))
T("a visit of twelve hours ago is not announced now, nor one that was not let in", lambda: B.tell(con) == 0 and msgs() == [])
T("connected now", lambda: post(ses(d0, I3, "ram", 16, "20:55:00", "20:55:30", "")).status_code == 200 and "connected now since 20:55" in txt(page(tag="3_now")))
T("one message to the owner: who and since when, opening the log", lambda: [(m["title"], m["body"], m["url"]) for m in msgs()] == [("AnyDesk: a computer not named yet (“ram”, ending 0003) is on the medical PC", "Since 20:55.", "/finance/anydesk")])
T("then it ends", lambda: post([ad(d0, "20:58:30", 16, "Session stopped.")]).status_code == 200 and "20:55 – 20:58" in txt(page()))
T("its end, and the same computer back in ten minutes, are not said again", lambda: post(ses(d0, I3, "ram", 17, "20:59:00", "20:59:10", "20:59:50")).status_code == 200 and len(msgs()) == 1)
def fails():
    import order_rules as OR
    real_, OR._push = OR._push, lambda u, p: (0, 1)
    named(I2, "", "BL Computers")
    try: post(ses(d0, I2, "rsc", 18, "20:58:00", "20:58:10", "")); a = len(msgs())
    finally: OR._push = real_
    W.get("/finance/api/marg-file", headers=dict(H, **{"X-Marg-Beat": "MEDICAL waiting=0"})); W.get("/finance/api/marg-file", headers=dict(H, **{"X-Marg-Beat": "MEDICAL waiting=0"}))
    m = msgs(); return a == 1 and len(m) == 2 and m[1]["title"] == "AnyDesk: BL Computers is on the medical PC"
T("a message that could not go goes with the PC's next beat, once", fails)
def off():
    d = os.path.join(os.path.abspath(A["--fin"]), "_off"); os.makedirs(d, exist_ok=True); p = os.path.join(d, "ANYDESK_TELL_OFF"); open(p, "w").close(); con.execute("DELETE FROM anydesk_told"); con.commit()
    try: return B.tell(con) == 0 and len(msgs()) == 2
    finally: os.remove(p)
T("switched off: no message", off)
def setup():
    con.execute("UPDATE anydesk_name SET name='Amir' WHERE ad_id=?", (I2,)); con.commit(); B.setup(con); a = q("SELECT name FROM anydesk_name WHERE ad_id=?", I2), q("SELECT name FROM anydesk_name WHERE ad_id=?", I1)
    return a == ("Ram Singh (Marg)", "Amir") and B.tell(con) == 0 and len(msgs()) == 2
T("the data step: nothing past is announced; rsc is Ram Singh's, Amir's own stay his", setup)
T("older visits known only from AnyDesk's list: the end is said to be missing", lambda: post([conn(d1, "15:04:00", I3)]).status_code == 200 and "end not recorded" in txt(page("?m=" + d1[:7])) and d1[:7] in page())
def quiet():
    B.now = lambda: D.datetime.combine(TODAY, D.time(23, 0)); con.execute("UPDATE anydesk_seen SET at=?", (d0 + " 21:00:00",)); a = "last heard at 21:00" in txt(page())
    json.dump(dict(at=d0 + "T22:58:00+05:30"), open(SEEN, "w")); return a and "last heard" not in txt(page())
T("a silent PC is said; its beat is enough", quiet)
def shut():
    OWNER[0] = False; r = [W.get("/finance/anydesk").status_code, W.post("/finance/anydesk/name", data=dict(id=I1, name="X")).status_code]; OWNER[0] = True; return r == [403, 403]
T("the owner's page only", shut)
T("a Marg file still goes to the Marg reader", lambda: W.post("/finance/api/marg-file", data=b"not a report", headers=dict(H, **{"X-Marg-Name": "x.XLS"})).get_json()["status"] == "REFUSED")
def card():
    import amir_page as P; return "/finance/anydesk" in P.owner_card(con)
T("the door on Amir's day page", card)
print("RESULT %d/%d" % (ok, n))
