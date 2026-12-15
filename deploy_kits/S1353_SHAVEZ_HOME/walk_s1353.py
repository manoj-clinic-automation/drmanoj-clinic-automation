#!/usr/bin/env python3
"""walk_s1353.py -- S1353_SHAVEZ_HOME's walk on a made-up app and a made-up database (no real data; a made-up att_core).
    python3 walk_s1353.py <dir holding bhawna_home.py staff_home.py [shavez_home.py] portal.py> [--out DIR]
'RESULT S1353 n/16'. CONTROL: today's files (S1332's staff_home.py, S1332's portal.py, no shavez_home.py) -> red."""
import datetime as dt, os, re, sqlite3, subprocess, sys, tempfile
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [x for x in sys.path if os.path.abspath(x or ".") != _HERE]
D = sys.argv[1]
OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
TMP = tempfile.mkdtemp(prefix="w1353_")
for k in ("S1321_OFF", "S1332_OFF", "S1353_OFF"):
    os.environ[k] = os.path.join(TMP, k.lower())
ATT = os.path.join(TMP, "att"); os.makedirs(ATT)
open(os.path.join(ATT, "att_core.py"), "w").write(
    "import datetime as dt\n"
    "def compute_day(d):\n"
    "    f=dt.datetime(2026,12,15,9,41)\n"
    "    return {'present':[{'uid':1,'name':'SHAVEZ KHAN','first':f,'late':False},{'uid':2,'name':'SUKHVEER SINGH','first':f,'late':True}],"
    "'absent':[{'uid':3,'name':'Ranjit Kumar'},{'uid':4,'name':'Test Person'}]}\n")
os.environ["CONSOLE_ATT_DIR"] = ATT
TODAY = dt.date.today().isoformat()
DB = os.path.join(TMP, "f.db")
con = sqlite3.connect(DB, check_same_thread=False)
con.executescript(
    "CREATE TABLE slip(id INTEGER PRIMARY KEY, series TEXT, day TEXT, state TEXT);"
    "CREATE TABLE surg_case(id INTEGER PRIMARY KEY, stage TEXT, admit_date TEXT, discharge_date TEXT, voided_at TEXT, backfill INTEGER);"
    "CREATE TABLE online_booking(id INTEGER PRIMARY KEY, appt_at TEXT);"
    "CREATE TABLE physio_session(id INTEGER PRIMARY KEY, day TEXT, voided_at TEXT);")
for s, d, st in [("opd", TODAY, "ok")] * 3 + [("xp", TODAY, "ok")] * 2 + [("opd", TODAY, "void"), ("opd", "2026-01-01", "ok")]:
    con.execute("INSERT INTO slip(series,day,state) VALUES (?,?,?)", (s, d, st))
con.executemany("INSERT INTO surg_case(stage,admit_date,discharge_date,voided_at,backfill) VALUES (?,?,?,?,?)",
                [("admitted", TODAY, "", "", 0), ("discharged", "2026-11-01", "2026-11-03", "", 0), ("planned", "", "", "", 0),
                 ("admitted", TODAY, "", "2026-12-01", 0), ("operated", "2026-11-01", "", "", 1)])
con.executemany("INSERT INTO online_booking(appt_at) VALUES (?)", [(TODAY + " 10:30",), ("2026-01-01 10:00",)])
con.executemany("INSERT INTO physio_session(day,voided_at) VALUES (?,?)", [(TODAY, ""), (TODAY, None), (TODAY, "x"), ("2026-01-01", "")])
con.commit()
sys.path.insert(0, D)
RES = []
def ok(n, c, why=""):
    RES.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:200]))
HS = ""
try:
    import flask
    import bhawna_home as bh
    app = flask.Flask("w1353")
    def cu():
        return {"user": flask.request.headers.get("X-U", ""), "role": ""}
    def req(*a, **k):
        return cu(), None
    PAGE = "<!doctype html><html><head><title>%s</title></head><body class=x><main>X</main></body></html>"
    for p in ("/finance/lab/c", "/finance/slips", "/finance/aaj", "/finance/darpan/kal/card", "/finance/petty"):
        app.add_url_rule(p, p, (lambda p=p: PAGE % ("Page " + p)))
    app.add_url_rule("/finance/lab/api/x", "lx", lambda: flask.jsonify(ok=True))
    bh.init(app, lambda: con, req, cu)
    c = app.test_client()
    g = lambda p, u: c.get(p, headers={"X-U": u})
    r = g("/finance/mine", "shavez"); HS = r.get_data(as_text=True)
    doors = ("/finance/checks/api/bar", "/finance/aaj/api/list", "/finance/packs/api/checklist", "/portal/console/api/mycard?span=today",
             "/finance/lab/api/balance_line", "/finance/lab/api/adhoore", "/finance/clinic/check/api/mine", "/portal/review-counts", "/scanapp/rm/api/tile")
    ok("W1 Shavez's /finance/mine is his own home, asking each door", r.status_code == 200 and "<title>Shavez</title>" in HS
       and all(d in HS for d in doors), [d for d in doors if d not in HS] or r.status_code)
    ok("W2 the injected Check karein bar is not drawn on his home (his strip replaces it); no Call Tracker on it",
       "window.__ckbar=1" in HS and "call-tracker" not in HS.lower() and "Call Tracker" not in HS)
    ok("W3 the page carries no clinic number or phone-like figure", not re.search(r"\d{10}", HS) and not re.search(r"C-\d{4}", HS))
    j = g("/finance/mine/api", "shavez").get_json() or {}
    cn = j.get("counts") or {}
    ok("W4 his counts: slips OPD 3 / X-ray-Proc 2 (void and old left out), IPD 1, online 1, Bhati 2 (voided left out)",
       cn.get("slips") == {"opd": 3, "xp": 2} and cn.get("ipd_in") == 1 and cn.get("online_today") == 1 and cn.get("physio_today") == 2, cn)
    ok("W5 his own punch 09:41 and the staff in today 2 of 4", (j.get("att") or {}).get("at") == "09:41"
       and (j.get("staff") or {}).get("n_in") == 2 and (j.get("staff") or {}).get("total") == 4, (j.get("att"), j.get("staff")))
    b = g("/finance/slips", "shavez").get_data(as_text=True)
    ok("W6 the '<- Portal' bar (with the page's title) and 'Upar' on any finance page he opens",
       "s1353bar" in b and "&#8592; Portal" in b and "Page /finance/slips" in b and "s1353up" in b
       and b.find("s1353bar") > b.find("<body") and b.find("s1353bar") < b.find("<main>"))
    ok("W7 no bar on his home, on JSON, on a framed page, nor twice",
       "s1353bar" not in HS and "s1353bar" not in g("/finance/lab/api/x", "shavez").get_data(as_text=True)
       and "s1353bar" not in g("/finance/darpan/kal/card", "shavez").get_data(as_text=True) and b.count('id="s1353bar"') == 1)
    hs1 = g("/finance/mine", "sukhveer").get_data(as_text=True); hr = g("/finance/mine", "ranjit").get_data(as_text=True)
    ok("W8 Sukhveer's and Ranjit's homes and their green Home bar as before; no Shavez bar for them",
       "<title>Sukhveer</title>" in hs1 and '"offtime":true' in hs1 and "<title>Ranjit</title>" in hr and '"places":true' in hr
       and "s1332bar" in g("/finance/lab/c", "sukhveer").get_data(as_text=True) and "s1353bar" not in g("/finance/slips", "sukhveer").get_data(as_text=True))
    ok("W9 Dr Bhawna's home as before; another login gets the tile home and no bar",
       "<title>Dr Bhawna</title>" in g("/finance/mine", "bhawna").get_data(as_text=True)
       and g("/finance/mine", "alisha").status_code == 302 and "s1353bar" not in g("/finance/slips", "alisha").get_data(as_text=True))
    hp = g("/finance/mine?as=shavez", "manoj").get_data(as_text=True)
    ok("W10 the owner's preview ?as=shavez", "<title>Shavez</title>" in hp and "Preview of Shavez" in hp)
    open(os.environ["S1353_OFF"], "w").close()
    r1 = g("/finance/mine", "shavez"); b1 = g("/finance/slips", "shavez").get_data(as_text=True); r2 = g("/finance/mine", "sukhveer")
    os.remove(os.environ["S1353_OFF"])
    ok("W11 his off file: his tile home and no bar; the lab staff untouched", r1.status_code == 302 and "tiles=1" in r1.headers.get("Location", "")
       and "s1353bar" not in b1 and r2.status_code == 200, r1.status_code)
    sys.modules["shavez_home"] = None
    r3 = g("/finance/mine", "shavez"); b3 = g("/finance/slips", "shavez").get_data(as_text=True); r4 = g("/finance/mine", "ranjit")
    del sys.modules["shavez_home"]
    ok("W12 shavez_home.py missing: his tile home, no bar; the others as before", r3.status_code == 302 and "s1353bar" not in b3 and r4.status_code == 200, r3.status_code)
    if OUT:
        os.makedirs(OUT, exist_ok=True); open(os.path.join(OUT, "shavez.html"), "w").write(HS)
except Exception as ex:                                  # noqa: BLE001
    ok("SETUP", False, "%s: %s" % (type(ex).__name__, ex))
try:
    sc = re.findall(r"<script>(.*?)</script>", HS, re.S)
    jf = os.path.join(TMP, "p.js"); open(jf, "w").write("\n;\n".join(sc))
    import shutil
    if shutil.which("node"):
        rc = subprocess.run(["node", "--check", jf], capture_output=True, text=True, timeout=60)
        ok("W13 the page's scripts parse (node --check)", len(sc) >= 3 and rc.returncode == 0, rc.stderr[:200] or len(sc))
    else:                                                # no node on this machine: the browser walk ran offline (walk_s1353_js.js)
        ok("W13 the page's scripts are there (node not on this machine; parsed offline)", len(sc) >= 3 and all(x.count("{") == x.count("}") for x in sc), len(sc))
except Exception as ex:                                  # noqa: BLE001
    ok("W13 scripts", False, ex)
try:
    import flask
    po = open(os.path.join(D, "portal.py"), encoding="utf-8").read()
    m = re.search(r"\n# =+ S1353 .*?\n    return resp\n", po, re.S)
    ok("W14 portal: one S1353 block, after S1332's, before __main__",
       m is not None and po.count("S1353_USERS = ") == 1 and po.find("S1332_USERS") < m.start() < po.find('if __name__ == "__main__":'))
    pa = flask.Flask("w1353p")
    PG = "<!doctype html><html><head><title>Call Console</title></head><body><h1>C</h1></body></html>"
    pa.add_url_rule("/portal", "home", lambda: "TILES")
    pa.add_url_rule("/portal/console", "con", lambda: PG)
    pa.add_url_rule("/portal/login", "login", lambda: PG)
    pa.add_url_rule("/portal/api/j", "pj", lambda: flask.jsonify(ok=True))
    who = {"u": ""}
    ns = {"app": pa, "request": flask.request, "os": os, "re": re, "redirect": flask.redirect, "_sso_ready": lambda: True,
          "_sso_user": lambda r: {"user": who["u"]}}
    exec(m.group(0).replace("/root/finance/_off/S1353", os.environ["S1353_OFF"]), ns)
    pc = pa.test_client()
    def gg(p, u):
        who["u"] = u; return pc.get(p)
    a1 = gg("/portal", "Shavez"); a2 = gg("/portal?tiles=1", "shavez"); a3 = gg("/portal", "alisha")
    ok("W15 portal: shavez -> /finance/mine; ?tiles=1 and other logins -> as before",
       a1.status_code == 302 and a1.headers.get("Location", "").endswith("/finance/mine") and a2.get_data(as_text=True) == "TILES"
       and a3.get_data(as_text=True) == "TILES", (a1.status_code, a1.headers.get("Location")))
    c1 = gg("/portal/console", "shavez").get_data(as_text=True)
    open(os.environ["S1353_OFF"], "w").close(); c4 = gg("/portal/console", "shavez").get_data(as_text=True); a4 = gg("/portal", "shavez")
    os.remove(os.environ["S1353_OFF"])
    ok("W16 portal pages: his bar on /portal/console; none on login, JSON, for others, or with the off file (which also keeps his tiles)",
       "s1353bar" in c1 and "Call Console" in c1 and "s1353bar" not in gg("/portal/login", "shavez").get_data(as_text=True)
       and "s1353bar" not in gg("/portal/api/j", "shavez").get_data(as_text=True) and "s1353bar" not in gg("/portal/console", "alisha").get_data(as_text=True)
       and "s1353bar" not in c4 and a4.get_data(as_text=True) == "TILES")
except Exception as ex:                                  # noqa: BLE001
    ok("SETUP2", False, "%s: %s" % (type(ex).__name__, ex))
print("RESULT S1353 %d/%d" % (sum(RES), len(RES)))
