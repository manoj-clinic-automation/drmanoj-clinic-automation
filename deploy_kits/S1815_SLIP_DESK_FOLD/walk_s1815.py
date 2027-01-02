"""walk_s1815.py -- S1815_SLIP_DESK_FOLD (the parent, S831, 2-Jan-2027). The real slip desk found in $FIN on a Flask app, on $DB (a COPY of
finance.db); nothing is pushed, nothing outside $DB is written. It proves (a) the opened Fold's layout is in the page every login gets, (b) with the
S1815 pieces taken out the page is yesterday's byte for byte -- so a PC and a closed phone cannot have changed, (c) the desk's doors still answer.
Prints 'N of M green'. The live (old) file goes red: the control."""
import datetime as dt, hashlib, os, re, sqlite3, sys
FIN, DB = os.environ["FIN"], os.environ["DB"]
sys.path[:0] = [FIN, os.path.join(os.path.dirname(FIN), "shared")]
os.environ.setdefault("EVCHK_LIVE_DB", "/nonexistent/live.db"); os.environ["ONCE_DB"] = DB + ".once"
WAS = "6f32ccea42478bd81783633f380b1e4f"
R = []
def ok(n, c, why=""):
    R.append(bool(c)); print(("green " if c else "RED   ") + n + ("" if c else "  " + re.sub(r"\d{10}", "#", str(why))[:200]))
def db():
    c = sqlite3.connect(DB, timeout=30); c.row_factory = sqlite3.Row; return c
ME = {"u": "manoj"}
ROLES = {"manoj": ["checker"], "shavez": ["maker"], "reception": ["maker"]}
def req(*a, **k):
    return dict(user=ME["u"], role=ROLES[ME["u"]][0], roles=ROLES[ME["u"]]), None
from flask import Flask
app = Flask("w1815"); app.secret_key = "w"
import slip_log as SL
SL.init(app, db, req, lambda *a, **k: None, "slips")
import parchi_desk as PD, slip_balance as SB, desk_money as DM, slip_discount as SD
SB.PUSHER = DM.PUSHER = SD.PUSHER = lambda *a: (1, "")
cl = app.test_client(); P = PD.PAGE
T = " and (any-pointer:coarse)"; OF = "(min-width:600px) and (max-width:1100px)" + T
i, j = P.find("/* ---- S1815:"), P.find("</style></head><body>")
css = P[i:j] if 0 <= i < j else ""
body = css[css.find("*/") + 2:] if css else ""
def top(s):
    out, d, cur = [], 0, ""
    for ch in s:
        cur += ch
        if ch == "{": d += 1
        elif ch == "}":
            d -= 1
            if d == 0: out.append(cur.strip()); cur = ""
    return out, d, cur.strip()
rules, depth, rest = top(body)
ok("the Fold's block is in the page", bool(css))
ok("its braces close", bool(css) and depth == 0 and rest == "", (depth, rest[:40]))
ok("outside a touch screen it only hides the card's head", bool(rules) and [r for r in rules if not r.startswith("@media")] == [".fh{display:none}"])
ok("every other rule needs a touch screen 600 to 1100px wide", len(rules) >= 4 and all(r.split("{")[0].endswith(T) and "min-width:" in r.split("{")[0] and re.search(r"max-width:(1100|799)px", r.split("{")[0]) for r in rules if r.startswith("@media")))
ok("its first block is the script's own OF", OF + "{" in body and "OF=window.matchMedia('" + OF + "')" in P)
ok("the PC columns open for a touch screen from 600px", "@media(min-width:761px),(min-width:600px)" + T + "{" in P and "WQ=window.matchMedia('(min-width:761px),(min-width:600px)" + T + "')" in P)
small = [int(x) for x in re.findall(r"min-height:(\d+)px", body)]
ok("no finger target under 40px is set", bool(small) and min(small) >= 40, small and min(small))
ok("the Correct card has a name and its own Close", 'class="fh"' in P and "q('.cx').addEventListener('click',function(){fixOpen(id);})" in P)
ok("the lists are a screen high on the Fold", "if(OF.matches){e.style.maxHeight=Math.max(320,window.innerHeight-110)+'px';return;}" in P)
q = P
for a, b in ((css, ""), (",(min-width:600px) and (max-width:1420px)" + T, ""), (",(min-width:600px) and (max-width:1240px)" + T, ""),
             ("OF=window.matchMedia('" + OF + "'),", ""), ("   /* S1815: OF = an opened Fold */", ""), (",(min-width:600px)" + T, ""),
             (" if(OF.matches){e.style.maxHeight=Math.max(320,window.innerHeight-110)+'px';return;}\n", ""),
             ("""<div class="fh"><b>'+esc(w('renum')+' '+o.no+' · '+(cname||cid))+'</b><button type="button" class="cx">'+esc(w('fixc'))+'</button></div>""", ""),
             ("q('.cx').addEventListener('click',function(){fixOpen(id);});", "")):
    q = q.replace(a, b) if a else q
ok("with those pieces out, the page is the one before, byte for byte", css and hashlib.md5(q.encode()).hexdigest() == WAS, hashlib.md5(q.encode()).hexdigest())
for u in ("manoj", "shavez", "reception"):
    ME["u"] = u; r = cl.get("/finance/slips/desk"); h = r.get_data(as_text=True)
    ok("the page answers %s, with the Fold's block" % u, r.status_code == 200 and "S1815: an opened Fold" in h and "__" not in re.findall(r"<style>(.*?)</style>", h, re.S)[0], r.status_code)
    s = cl.get("/finance/slips/desk/api/state").get_json(silent=True) or {}
    ok("the desk's state answers %s" % u, bool(s.get("state")) and "opd" in s["state"] and "xp" in s["state"], str(s)[:80])
print("%d of %d green" % (sum(R), len(R)))
