#!/usr/bin/env python3
"""walk_s1652.py -- S1652_ONCE_ONLY_SAVE on a loopback Flask app with stand-in money doors at the real covered paths, and a made-up
save_once.db. The real pages' forms (petty_book, physio_book, clinic_money, slip_log, parchi_desk) are read only for their actions.
    walk_s1652.py <dir with once_save.py + doctor_core.py> <dir with the live finance files (petty_book.py ...)>
Last line: RESULT S1652 n/m."""
import importlib, json, os, re, shutil, sqlite3, sys, tempfile
D, FD = (os.path.abspath(x) for x in sys.argv[1:3])
W = tempfile.mkdtemp(prefix="w1651_"); res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  -- " + str(w)[:300]))
def fin():
    shutil.rmtree(W, ignore_errors=True); print("RESULT S1652 %d/%d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)
os.environ["ONCE_DB"] = os.path.join(W, "save_once.db"); os.environ["ONCE_OFF"] = os.path.join(W, "OFF")
sys.path.insert(0, D)
try:
    O = importlib.import_module("once_save")
except Exception as ex:                                              # noqa: BLE001
    ok("once_save.py is there", False, ex); fin()
from flask import Flask, jsonify, redirect, request
app = Flask("w1651"); app.logger.disabled = True; ROWS = []; PLAN = {}
@app.route("/finance/petty/save", methods=["POST"])
def petty():
    if PLAN.get("raise"):
        ROWS.append(("petty", dict(request.form))); raise RuntimeError("planted")
    ROWS.append(("petty", dict(request.form))); return redirect("/finance/petty?saved=%d" % len(ROWS), code=303)
@app.route("/finance/slips/desk/api/save", methods=["POST"])
def desk():
    if PLAN.get("busy"):
        PLAN["busy"] -= 1; return jsonify(ok=False, error="busy, press again"), 503
    ROWS.append(("desk", request.get_json())); return jsonify(ok=True, no=1000 + len(ROWS))
@app.route("/finance/petty/void/<int:i>", methods=["POST"])
def notcovered(i):
    ROWS.append(("void", i)); return jsonify(ok=True)
@app.route("/finance/petty")
def page():
    return ('<html><body><form method="post" action="/finance/petty/save"><input name="amt"></form>'
            '<form method=POST action=\'/finance/petty/void/3\'></form><form action="/finance/petty/save"></form>'
            '<form method="post"></form><script>var t=\'<form method="post" action="/finance/petty/save">\';</script></body></html>')
@app.route("/finance/slips/desk")
def deskpage():
    return '<html><body><script>fetch("/finance/slips/desk/api/save")</script></body></html>'
O.init(app, lambda: "shivani")
C = app.test_client()
def n(kind):
    return len([r for r in ROWS if r[0] == kind])
K1 = "k" * 24
r1 = C.post("/finance/petty/save", data={"amt": "200", "_once": K1}); r2 = C.post("/finance/petty/save", data={"amt": "200", "_once": K1})
ok("O01 a form sent twice with one key -> one entry, the same redirect back, marked replayed",
   n("petty") == 1 and r1.status_code == r2.status_code == 303 and r1.headers["Location"] == r2.headers["Location"] and r2.headers.get("X-Once") == "replayed",
   (n("petty"), r1.status_code, r2.status_code, r2.headers))
r3 = C.post("/finance/petty/save", data={"amt": "500", "_once": K1})
ok("O02 the same key with other details -> 409 in words, nothing written", r3.status_code == 409 and n("petty") == 1 and "पहले ही" in r3.get_data(as_text=True))
C.post("/finance/petty/save", data={"amt": "200"}); C.post("/finance/petty/save", data={"amt": "200"})
ok("O03 no key, twice -> two entries (today's behaviour, old pages work)", n("petty") == 3)
K2 = "J" * 20; b = {"slip": 18527, "fee": 300}
j1 = C.post("/finance/slips/desk/api/save", json=b, headers={"X-Once": K2}); j2 = C.post("/finance/slips/desk/api/save", json=b, headers={"X-Once": K2})
ok("O04 a fetch sent twice with one X-Once -> one entry, byte-equal JSON back", n("desk") == 1 and j1.get_data() == j2.get_data() and j2.headers.get("X-Once") == "replayed",
   (n("desk"), j1.get_data(), j2.get_data()))
PLAN["busy"] = 1; K3 = "B" * 20
j3 = C.post("/finance/slips/desk/api/save", json=b, headers={"X-Once": K3}); j4 = C.post("/finance/slips/desk/api/save", json=b, headers={"X-Once": K3})
ok("O05 a designed busy 503 frees its key -> the one retry runs afresh, one entry", j3.status_code == 503 and j4.status_code == 200 and n("desk") == 2, (j3.status_code, j4.status_code, n("desk")))
PLAN["raise"] = True; K4 = "R" * 20; app.testing = False
e1 = C.post("/finance/petty/save", data={"amt": "50", "_once": K4}); PLAN["raise"] = False
e2 = C.post("/finance/petty/save", data={"amt": "50", "_once": K4})
ok("O06 a save that crashed after writing -> the second send is NOT run (409 'half-way'), one entry", e1.status_code == 500 and e2.status_code == 409
   and n("petty") == 4 and e2.headers.get("X-Once") == "half", (e1.status_code, e2.status_code, n("petty"), e2.headers.get("X-Once")))
c = sqlite3.connect(os.environ["ONCE_DB"]); c.execute("INSERT INTO save_once (key, login, path, body_hash, taken_at) VALUES (?,?,?,?,?)",
                                                      ("G" * 20, "alisha", "/finance/petty/save", "x", O.ist())); c.commit(); c.close()
g = C.post("/finance/petty/save", data={"amt": "50", "_once": "G" * 20})
ok("O07 a first run still going (under 30 s) -> 409 'wait and look', other details -> 'other'", g.status_code == 409 and g.headers.get("X-Once") == "other")
import hashlib
hb = O.body_hash.__code__ and None
c = sqlite3.connect(os.environ["ONCE_DB"]); c.execute("UPDATE save_once SET body_hash=(SELECT body_hash FROM save_once WHERE key=?) WHERE key=?", (K4, "G" * 20)); c.commit(); c.close()
g2 = C.post("/finance/petty/save", data={"amt": "50", "_once": "G" * 20})
ok("O08 ... the same details while it is going -> 409 'going'", g2.status_code == 409 and g2.headers.get("X-Once") == "going", g2.headers.get("X-Once"))
v1 = C.post("/finance/petty/void/3", data={"_once": "V" * 20}); v2 = C.post("/finance/petty/void/3", data={"_once": "V" * 20})
ok("O09 a door not on the list is never keyed (two runs)", n("void") == 2)
ok("O10 a key of the wrong shape is ignored (runs as today)", C.post("/finance/petty/save", data={"amt": "1", "_once": "short"}).status_code == 303 and n("petty") == 5)
open(os.environ["ONCE_OFF"], "w").close()
C.post("/finance/petty/save", data={"amt": "200", "_once": K1})
ok("O11 the switch off -> the key is not read (runs as today)", n("petty") == 6)
os.remove(os.environ["ONCE_OFF"])
p = C.get("/finance/petty").get_data(as_text=True)
ok("O12 the page's POST form to a covered door gains a hidden _once; a GET form, an uncovered door and a self-post elsewhere do not",
   p.count('name="_once"') == 1 and re.search(r'action="/finance/petty/save"><input type="hidden" name="_once" value="[A-Za-z0-9_-]{20,}">', p), p[:400])
p2 = C.get("/finance/petty").get_data(as_text=True)
ok("O12b a form written inside a script's text is left alone", "var t='<form method=\"post\" action=\"/finance/petty/save\">';" in p, p[-200:])
ok("O13 each render a new key (F5 is a new save)", re.findall(r'_once" value="([^"]+)"', p)[0] != re.findall(r'_once" value="([^"]+)"', p2)[0])
dp = C.get("/finance/slips/desk").get_data(as_text=True)
ok("O14 the desk page gains the fetch wrapper once, right after <body>", dp.count('id="s1652once"') == 1 and dp.find("s1652once") < dp.find("fetch(\"/finance/slips/desk"))
ok("O15 the page carries the pattern the server uses", "slips\\/desk\\/api" in dp and "petty" in dp)
for path, want in (("/finance/petty/count", 1), ("/finance/physio/book/home/pay", 1), ("/finance/clinic/money/2026-12-26/float", 1), ("/finance/physio/received/2026-12-26", 1),
                   ("/finance/slips/desk/api/blood", 1), ("/finance/slips/blood", 1), ("/finance/slips/desk/api/find", 0), ("/finance/petty/void/3", 0), ("/finance/lab/j/api", 0),
                   ("/finance/slips/blood/outcome", 0)):
    ok("O16 covered(%s) == %d" % (path, want), O.covered(path) == bool(want))
acts = set()
for f in ("petty_book.py", "physio_book.py", "clinic_money.py", "slip_log.py", "parchi_desk.py"):
    acts |= set(re.findall(r'''action=["']?(/finance/[A-Za-z0-9_/<>%.-]*)''', open(os.path.join(FD, f), encoding="utf-8").read()))
cov = sorted(a for a in acts if O.covered(re.sub(r"%[sd]|<[^>]+>", "2026-12-26", a)))
ok("O17 the live pages' own form actions reach the covered list (petty save/count/opening, physio slip/pay, the day's money, the slip pages)",
   len(cov) >= 6 and any("petty/save" in a for a in cov) and any("pending/new" in a for a in cov), cov)
s = O.stats(os.environ["ONCE_DB"], O.ist())
ok("O18 stats: today's keys, the replays caught, the half-way row named by login and page only", s["keys"] >= 5 and s["replays"] >= 4 and s["half"] == [] , s)
c = sqlite3.connect(os.environ["ONCE_DB"]); c.execute("UPDATE save_once SET taken_at=datetime(taken_at,'-10 minutes') WHERE key=?", (K4,)); c.commit(); c.close()
s = O.stats(os.environ["ONCE_DB"], O.ist())
ok("O19 a half-way row over 5 minutes is listed, with no details", len(s["half"]) == 1 and s["half"][0]["login"] == "shivani" and "amt" not in json.dumps(s), s)
os.environ["DOCTOR_ONCE_DB"] = os.environ["ONCE_DB"]
DC = importlib.import_module("doctor_core")
ok("O20 the doctor carries 'once'", hasattr(DC, "check_once") and ("once", DC.check_once) in DC.CHECKS)
if hasattr(DC, "check_once"):
    items, _ = DC.check_once(DC.now())
    ok("O21 'once': the half-way save is S2 for the parent, naming the login and page", [i["severity"] for i in items] == ["S2"] and "shivani /finance/petty/save" in items[0]["evidence"], items)
    os.environ["DOCTOR_ONCE_DB"] = os.path.join(W, "none.db")
    ok("O22 'once' before the first keyed save -> nothing", DC.check_once(DC.now())[0] == [])
ok("O23 doctor_core mounts once_save at its init", "once_save.init(app, _who)" in open(os.path.join(D, "doctor_core.py"), encoding="utf-8").read())
ok("O24 the card names it", "once:'Saves sent twice'" in open(os.path.join(D, "doctor_core.py"), encoding="utf-8").read())
fin()
