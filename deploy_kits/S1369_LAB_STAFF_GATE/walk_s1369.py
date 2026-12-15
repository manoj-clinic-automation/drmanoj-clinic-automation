#!/usr/bin/env python3
"""walk_s1369.py -- S1369_LAB_STAFF_GATE's walk. finance_app.py is READ, never imported: its own gate functions are lifted out of the
source and run on a made-up app with NK Pathology's real lab modules, a made-up finance.db and an empty lab folder. No live data, no write.
    python3 walk_s1369.py <dir with finance_app.py slip_log.py staff_home.py shavez_home.py aaj_kaam.py aaj_seed.py staff_register.py + the lab_*.py>
'RESULT S1369 n/m'. CONTROL: the files before S1369 -> red. A page 'reached' = its own door answered (200/400/404, or 500/503: the lab
folder here is empty) -- not the portal, not 403."""
import ast, os, re, sqlite3, sys, tempfile, types
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [x for x in sys.path if os.path.abspath(x or ".") != _HERE]
sys.dont_write_bytecode = True
D = os.path.abspath(sys.argv[1])
TMP = tempfile.mkdtemp(prefix="w1369_")
os.makedirs(os.path.join(TMP, "lab"))
OFF = os.path.join(TMP, "off1369")
FDB = os.path.join(TMP, "finance.db")
os.environ.update(LAB_HOME=os.path.join(TMP, "lab"), LAB_DB=os.path.join(TMP, "lab", "lab.db"), FIN_DB=FDB, S1369_OFF=OFF,
                  LAB_KEYS=os.path.join(TMP, "none"), LAB_DELTA_SPAWN="0", LAB_PUSH_STUB=os.path.join(TMP, "push.txt"),
                  S1332_OFF=os.path.join(TMP, "o1"), S1353_OFF=os.path.join(TMP, "o2"), S1369_BAR_OFF=os.path.join(TMP, "o4"), S1321_OFF=os.path.join(TMP, "o3"), CONSOLE_ATT_DIR=TMP,
                  LAB_MASTERS_SRC=os.path.join(TMP, "none.json"))
sys.path.insert(0, D)
RES = []
def ok(n, c, why=""):
    RES.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:220]))

import flask
con = sqlite3.connect(FDB, check_same_thread=False); con.row_factory = sqlite3.Row
con.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
con.execute("CREATE TABLE unit_role (id INTEGER PRIMARY KEY, unit TEXT, username TEXT, role TEXT, active INTEGER DEFAULT 1)")
def setv(k, v):
    con.execute("INSERT OR REPLACE INTO setting (key,value) VALUES (?,?)", (k, v)); con.commit()
for k, v in (("darpan.owners", "manoj"), ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer"), ("lab.journey.on", "1"),
             ("lab.collect.on", "1"), ("lab.masters.logins", "bhawna"), ("lab.desk.logins", "bhawna"), ("lab.reception.on", "1"),
             ("lab.reception.logins", "shivani,alisha,shavez"), ("lab.backlog.logins", "shavez")):
    setv(k, v)
con.executemany("INSERT INTO unit_role (unit,username,role) VALUES (?,?,?)",
                [("medical", "manoj", "checker"), ("medical", "bhawna", "viewer"), ("medical", "shivani", "viewer"),
                 ("medical", "shavez", "viewer"), ("slips", "sukhveer", "viewer"), ("physio", "bhati", "viewer")])
con.commit()

try:
    src = open(os.path.join(D, "finance_app.py"), encoding="utf-8").read()
    want_f = {"_gate", "roles_for", "_unit_for_path", "_s1369_lab_pass", "_tok_ok"}
    want_v = {"PUBLIC_PATHS", "IDENTITY_ONLY_PATHS", "SSO_ROLE_MAP", "FINANCE_ROLES", "S1369_OFF"}
    keep = []
    for n in ast.parse(src).body:
        if isinstance(n, ast.FunctionDef) and n.name in want_f:
            keep.append(n)
        elif isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in want_v for t in n.targets):
            keep.append(n)
    app = flask.Flask("w1369")
    def cu():
        return {"user": flask.request.headers.get("X-U", ""), "role": "staff"}
    ns = {"app": app, "os": os, "sys": sys, "request": flask.request, "redirect": flask.redirect, "jsonify": flask.jsonify,
          "db": lambda: con, "current_user": cu, "ALLOW_HEADER_AUTH": False, "CRON_TOKEN": "", "MARG_TOKEN": "", "RENEWALS_TOKEN": "",
          "PORTAL_LOGIN": "/portal", "CLINIC_UNIT": "clinic", "UNIT": "medical", "CLINIC_NAME": "Clinic", "__name__": "w1369gate"}
    ns.setdefault("hmac", __import__("hmac"))
    fa = types.ModuleType("finance_app"); fa.current_user = cu; sys.modules["finance_app"] = fa
    exec(compile(ast.Module(body=keep, type_ignores=[]), "finance_app.py", "exec"), ns)
    import contextlib, io
    with contextlib.redirect_stderr(io.StringIO()) as er, contextlib.redirect_stdout(io.StringIO()):
        import lab_door
        lab_door.init(app, lambda: con)
    for p in ("/finance/approvals", "/finance/darpan/kal", "/finance/stock", "/finance/labour"):
        app.add_url_rule(p, p, lambda: "PHARMACY")
    c = app.test_client()
    def st(p, u, m="GET"):
        with contextlib.redirect_stderr(io.StringIO()):
            try:
                r = c.open(p, method=m, headers={"X-U": u} if u else {}, **({"json": {}} if m == "POST" else {}))
            except Exception as ex:                      # noqa: BLE001 -- past the gate, the empty lab folder
                return "500 %s" % type(ex).__name__
        return "PORTAL" if r.status_code == 302 and r.headers.get("Location", "").rstrip("/").endswith("/portal") else str(r.status_code)
    inn = lambda s: s != "PORTAL" and s[:3] in ("200", "400", "404", "500", "503")
    HIS = ("/finance/lab/pending", "/finance/lab/pending?tab=rep", "/finance/lab/subah", "/finance/lab/subah/discharge", "/finance/lab/api/staff_home")
    g = {(u, p): st(p, u) for u in ("sukhveer", "ranjit") for p in HIS}
    ok("G1 Sukhveer and Ranjit reach their lab pages and the home's lab list", all(inn(x) for x in g.values()), g)
    g = {(p, u): st(p, u, "POST") for u in ("sukhveer", "ranjit") for p in ("/finance/lab/api/offtime", "/finance/lab/subah/api", "/finance/lab/j/api")}
    ok("G2 their taps reach NK's doors (off-time box, morning list, OK / Not OK)", all(inn(x) for x in g.values()), g)
    OTH = ("/finance/lab/desk", "/finance/lab/masters", "/finance/lab/fix", "/finance/lab/payments", "/finance/lab/balances", "/finance/lab/statement",
           "/finance/lab/activity", "/finance/lab/alerts", "/finance/lab/backlog", "/finance/lab/r", "/finance/lab/discharge")
    g = {p: st(p, "sukhveer") for p in OTH}
    g.update({p: st(p, "sukhveer", "POST") for p in ("/finance/lab/fix/api", "/finance/lab/masters/api", "/finance/lab/report/api", "/finance/lab/api/activity_mark")})
    ok("G3 every other lab page keeps its own door: 403 for Sukhveer (Dr Bhawna's, the owner's, reception's)", all(x == "403" for x in g.values()), g)
    g = {p: st(p, "sukhveer") for p in ("/finance/approvals", "/finance/darpan/kal", "/finance/stock", "/finance/labour")}
    ok("G4 no pharmacy page opens to him", all(x == "PORTAL" for x in g.values()), g)
    g = {u: st("/finance/lab/pending", u) for u in ("bhati", "awdhesh", "nobody", "")}
    ok("G5 a login NK does not name, or none at all: the portal, as before", all(x == "PORTAL" for x in g.values()), g)
    g = (st("/finance/lab/dth", "sandeep"), st("/finance/lab/c", "vikky"), st("/finance/lab/c", "surendra"), st("/finance/lab/desk", "sandeep"))
    ok("G6 the DTH and centre staff reach their own page, and only that", inn(g[0]) and inn(g[1]) and inn(g[2]) and g[3] == "403", g)
    g = (st("/finance/lab/desk", "bhawna"), st("/finance/lab/r", "shivani"), st("/finance/lab/pending", "manoj"), st("/finance/lab/pending", "shivani"), st("/finance/approvals", "shivani"))
    ok("G7 Dr Bhawna, reception and the owner exactly as before", inn(g[0]) and inn(g[1]) and inn(g[2]) and g[3] == "403" and g[4] == "200", g)
    setv("lab.staff.on", "0"); a = st("/finance/lab/pending", "sukhveer"); setv("lab.staff.on", "1")
    open(OFF, "w").close(); b = st("/finance/lab/pending", "sukhveer"); os.remove(OFF); d = st("/finance/lab/pending", "sukhveer")
    ok("G8 NK's switch off, or the off file: the portal again; back on: in", a == "PORTAL" and b == "PORTAL" and inn(d), (a, b, d))
except Exception as ex:                                  # noqa: BLE001
    ok("SETUP gate", False, "%s: %s" % (type(ex).__name__, ex))

try:
    s = open(os.path.join(D, "slip_log.py"), encoding="utf-8").read()
    m = re.search(r'@bp\.route\("/finance/slips/api/pending-blood"\)\n(def api_pending_blood\(\):\n(?:    .*\n|\n)+?)\n\n', s)
    if not m:
        ok("B1 the blood count door", False, "absent")
    else:
        asked = []
        app2 = flask.Flask("b")
        ns2 = {"_require": lambda *r, **k: (asked.append((r, k)) or ({"user": "x"}, None)), "UNIT": "slips", "_db": lambda: None, "jsonify": flask.jsonify,
               "pending_counts": lambda con: {"blood": 4, "blood_red": 1, "xray": 9}}
        exec(m.group(1), ns2)
        with app2.test_request_context("/"):
            j = ns2["api_pending_blood"]().get_json()
        ok("B1 the blood count door: for the page's own roles, blood only; the doctors' counts door still the checkers'",
           j == {"ok": True, "blood": 4, "blood_red": 1} and set(asked[0][0]) == {"maker", "checker", "viewer"} and asked[0][1] == {"unit": "slips"}
           and re.search(r'pending-counts"\)\ndef api_pending_counts\(\):\n.*\n    u, err = _require\("checker", unit=UNIT\)', s) is not None, (j, asked))
except Exception as ex:                                  # noqa: BLE001
    ok("SETUP slips", False, "%s: %s" % (type(ex).__name__, ex))

try:
    import staff_home as sh
    app3 = flask.Flask("h"); who = {"u": ""}
    pg = os.path.join(TMP, "count.html"); open(pg, "w").write("<!doctype html><html><head><title>Stock count</title></head><body><main>C</main></body></html>")
    app3.add_url_rule("/finance/stockmatch/count", "cnt", lambda: flask.send_file(pg))
    app3.add_url_rule("/finance/other/file", "of", lambda: flask.send_file(pg))
    app3.add_url_rule("/finance/purchase/page/x", "px", lambda: "<html><body>P</body></html>")
    app3.add_url_rule("/finance/stockmatch", "sm", lambda: flask.send_file(pg))
    app3.add_url_rule("/finance/returns/desk", "rd", lambda: "<html><body><div class=steps></div></body></html>")
    sh.init(app3, lambda: who["u"])
    c3 = app3.test_client()
    with app3.test_request_context("/"):
        h = sh.page("sukhveer").get_data(as_text=True); r = sh.page("ranjit").get_data(as_text=True)
    ok("H1 the home: the lab link is the staff's own list, never Dr Bhawna's desk; the blood count door", all(
        'id=deskl href="/finance/lab/pending"' in x and 'href="/finance/lab/desk"' not in x for x in (h, r)) and "/finance/slips/api/pending-blood" in h and "pending-counts" not in h)
    ok("H2 the home says when the lab list did not come, and a patient row never opens Dr Bhawna's report check",
       "abhi nahi aayi" in h and "function rh(u)" in h and "a.href=rh(r.url)" in h)
    ok("H2b parts switched off for him are not drawn, and the tick is counted from his own list", "[hidden]{display:none!important}" in h and "/finance/aaj/api/list" in h and "/finance/aaj/api/line" not in h)
    who["u"] = "shavez"
    a = c3.get("/finance/stockmatch/count"); t = a.get_data(as_text=True); o = c3.get("/finance/other/file").get_data(as_text=True); p = c3.get("/finance/purchase/page/x").get_data(as_text=True)
    import shavez_home
    ok("H3 (F-2204) Shavez's stock count page has his '<- Portal' bar, not on its print; other files untouched; other pages as before",
       shavez_home.BAR_ID in t and "@media print" in t and "<main>C</main>" in t and a.headers.get("ETag") is None and shavez_home.BAR_ID not in o and shavez_home.BAR_ID in p, (a.status_code, len(t)))
    raw = open(pg).read(); who["u"] = "amir"
    ok("H4 another login's count page: untouched", c3.get("/finance/stockmatch/count").get_data(as_text=True) == raw)
    who["u"] = "darpan"; T = {p: c3.get(p) for p in ("/finance/stockmatch", "/finance/stockmatch/count", "/finance/returns/desk", "/finance/purchase/page/x")}
    X = {p: r.get_data(as_text=True) for p, r in T.items()}
    ok("D1 Darpan: '<- Portal' on Stock milaan, its count page and the Vaapsi Desk (its step line below the bar), never on paper, and nowhere else",
       all('id="s1369bar"' in X[p] and 'href="/portal"' in X[p] and "@media print" in X[p] for p in list(X)[:3]) and "top:56px" in X["/finance/returns/desk"]
       and "s1369bar" not in X["/finance/purchase/page/x"], {p: len(v) for p, v in X.items()})
    r = c3.get("/finance/stockmatch/count", headers={"If-Modified-Since": "Thu, 31 Dec 2037 00:00:00 GMT"})
    ok("D2 a browser holding the old copy is sent the page whole, with the bar", r.status_code == 200 and "s1369bar" in r.get_data(as_text=True) and r.headers.get("Cache-Control") == "no-store", r.status_code)
    open(os.environ["S1369_BAR_OFF"], "w").close(); t = c3.get("/finance/stockmatch").get_data(as_text=True); os.remove(os.environ["S1369_BAR_OFF"])
    ok("D3 the off file: Darpan's pages exactly as sent", t == raw)
except Exception as ex:                                  # noqa: BLE001
    ok("SETUP home", False, "%s: %s" % (type(ex).__name__, ex))
try:
    import datetime as dt
    ks = open(os.path.join(D, "aaj_kaam.py"), encoding="utf-8").read()
    fs = [n for n in ast.parse(ks).body if isinstance(n, ast.FunctionDef) and n.name in ("_name_day", "_fill", "_door", "dm")]
    cs = [n for n in ast.parse(ks).body if isinstance(n, ast.Assign) and any(getattr(x, "id", "") in ("DAY_RE", "MON") for x in n.targets)]
    import aaj_seed
    n4 = {"re": re, "dt": dt, "SEED": aaj_seed}
    exec(compile(ast.Module(body=cs + fs, type_ignores=[]), "aaj_kaam.py", "exec"), n4)
    nd, T0 = n4["_name_day"], dt.date(2026, 12, 15)
    hi = next(x["hi"] for p in aaj_seed.PEOPLE if p["key"] == "darpan" for x in p["lines"] if x["id"] == "darpan.cash_handover")
    g = [nd("darpan.cash_handover", hi, s, T0).replace("\u2011", "-") for s in ("2026-12-10", "2026-12-14", None)]
    d = n4["_fill"](aaj_seed.ENGINE["darpan.cash_handover"]["door"], "2026-12-10")
    ok("D4 Darpan's cash line names the pending day and opens it; yesterday keeps its words; another line is never touched",
       g == ["10-Dec ka cash: kitna diya aur kisko diya, likhiye", hi, hi] and d == "/finance/darpan/kal/2026-12-10"
       and nd("darpan.spot_count", "Kal ka x", "2026-12-10", T0) == "Kal ka x" and 'text=_name_day(ln["id"], text, st["since"], rd.today)' in ks, (g, d))
except Exception as ex:                                  # noqa: BLE001
    ok("D4 Darpan's cash line", False, "%s: %s" % (type(ex).__name__, ex))
try:
    rs = open(os.path.join(D, "staff_register.py"), encoding="utf-8").read()
    m = re.search(r"\n# =+ S1369_LAB_STAFF_GATE .*?\n    return resp\n", rs, re.S)
    if m is None or rs.count("S1369_USERS = ") != 1 or m.start() > rs.index('\nif __name__ == "__main__":'):
        ok("R1 Meri attendance: the Home bar", False, "no block")
    else:
        app4 = flask.Flask("r"); w4 = {"u": ""}
        for p in ("/register/me", "/register/login"):
            app4.add_url_rule(p, p, lambda: "<html><body><h1>M</h1></body></html>")
        exec(m.group(0), {"app": app4, "os": os, "request": flask.request, "current_user": lambda r: {"user": w4["u"]}})
        c4 = app4.test_client(); G = {}
        for u in ("sukhveer", "ranjit", "shavez", "alisha", ""):
            w4["u"] = u; G[u] = "s1332bar" in c4.get("/register/me").get_data(as_text=True)
        w4["u"] = "sukhveer"; lg = "s1332bar" in c4.get("/register/login").get_data(as_text=True)
        ok("R1 Meri attendance: the Home bar for Sukhveer and Ranjit only, never on the login page",
           G == {"sukhveer": True, "ranjit": True, "shavez": False, "alisha": False, "": False} and not lg, (G, lg))
except Exception as ex:                                  # noqa: BLE001
    ok("R1 Meri attendance: the Home bar", False, "%s: %s" % (type(ex).__name__, ex))
import shutil
con.close(); shutil.rmtree(TMP, ignore_errors=True)
print("RESULT S1369 %d/%d" % (sum(RES), len(RES)))
