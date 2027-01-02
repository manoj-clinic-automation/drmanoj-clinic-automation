"""walk_s1816.py -- S1816_DESK_MONEY_ALWAYS (the parent, S831, 2-Jan-2027). The real slip desk and his Slip desk found in $FIN on a Flask app, on $DB
(a COPY of finance.db); nothing is pushed, nothing outside $DB is written. His opening of the plain desk lands where the money strip is; the staff's
desk is as it was and carries no money. Prints 'N of M green'. The live (old) files go red: the control."""
import datetime as dt, hashlib, inspect, os, re, sqlite3, sys
FIN, DB = os.environ["FIN"], os.environ["DB"]
sys.path[:0] = [FIN, os.path.join(os.path.dirname(FIN), "shared")]
os.environ.setdefault("EVCHK_LIVE_DB", "/nonexistent/live.db"); os.environ["ONCE_DB"] = DB + ".once"
WAS = "595851e7d3befcd3a99c0558df235304"; R = []
def ok(n, c, why=""):
    R.append(bool(c)); print(("green " if c else "RED   ") + n + ("" if c else "  " + re.sub(r"\d{5,}", "#", str(why))[:200]))
def db():
    c = sqlite3.connect(DB, timeout=30); c.row_factory = sqlite3.Row; return c
ME = {"u": "manoj"}
ROLES = {"manoj": ["checker"], "shavez": ["maker"], "reception": ["maker"]}
def req(*a, **k):
    return dict(user=ME["u"], role=ROLES[ME["u"]][0], roles=ROLES[ME["u"]]), None
from flask import Flask
app = Flask("w1816"); app.secret_key = "w"
import slip_log as SL
SL.init(app, db, req, lambda *a, **k: None, "slips")
import parchi_desk as PD, desk_place as DP, slip_balance as SB, desk_money as DM, slip_discount as SD
SB.PUSHER = DM.PUSHER = SD.PUSHER = lambda *a: (1, "")
cl = app.test_client(); D, H = "/finance/slips/desk", "/finance/slips/deskplace"
def get(u, p):
    ME["u"] = u; r = cl.get(p); return r.status_code, r.headers.get("Location") or "", r.get_data(as_text=True)
s, l, _ = get("manoj", D)
ok("his opening of the plain desk lands on his Slip desk", s == 302 and l.endswith(H), (s, l))
y = (SL._now().date() - dt.timedelta(days=1)).isoformat()
s, l, _ = get("manoj", D + "?bal=1&day=" + y)
ok("what the address asked goes along", s == 302 and l.endswith(H + "?bal=1&day=" + y), (s, l))
s, _, h = get("manoj", l[l.find("/finance"):] if l else D)
ok("there the money strip is drawn", s == 200 and 'id="mny"' in h and "deskplace/api/money" in h, s)
ok("and the day asked for is the day on the screen", s == 200 and ('"day": "%s"' % y in h or '"day":"%s"' % y in h) and 'id="mny"' in h, s)
s, _, h = get("manoj", D + "?plain=1")
ok("?plain=1 stays on the plain desk", s == 200 and 'id="desk"' in h and 'id="mny"' not in h, s)
for u in ("shavez", "reception"):
    s, l, h = get(u, D)
    ok("%s's desk is not moved and carries no money strip" % u, s == 200 and not l and 'id="desk"' in h and "deskplace/api/money" not in h and 'id="mny"' not in h, (s, l))
    ok("%s is refused his Slip desk and its money" % u, get(u, H)[0] == 403 and get(u, H + "/api/money")[0] == 403)
ME["u"] = "manoj"; j = cl.get(H + "/api/money").get_json(silent=True) or {}
ok("the money door answers him with the four amounts", j.get("ok") and j["money"]["total"] == j["money"]["consult"] + j["money"]["xray"] + j["money"]["proc"], str(j)[:80])
ok("the desk's own doors are not moved", (cl.get(D + "/api/state").get_json(silent=True) or {}).get("state") is not None)
ok("if his page cannot be drawn its link does not come round again", 'DESK + "?plain=1"' in inspect.getsource(DP.page))
css = DP._HEAD_CSS
ok("the head is finger size on an opened Fold", "@media(min-width:600px) and (max-width:1100px) and (any-pointer:coarse){.dp-head{" in css and "min-height:44px" in css and css.count("{") == css.count("}"))
ok("the Correct card ends above his way-back pill", "max-height:calc(100vh - 84px)" in PD.PAGE)
ok("nothing else in the desk's page is changed", hashlib.md5(PD.PAGE.replace("max-height:calc(100vh - 84px)", "max-height:calc(100vh - 16px)").encode()).hexdigest() == WAS)
print("%d of %d green" % (sum(R), len(R)))
