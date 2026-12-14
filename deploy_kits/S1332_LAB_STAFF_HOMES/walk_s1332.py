#!/usr/bin/env python3
"""walk_s1332.py -- S1332_LAB_STAFF_HOMES's walk on a made-up app (no data; a made-up att_core).
    python3 walk_s1332.py <dir holding bhawna_home.py [staff_home.py] portal.py> [--out DIR (writes the two pages for the browser walk)]
'RESULT S1332 n/14'. CONTROL: today's files (S1331's bhawna_home.py, no staff_home.py, S1321's portal.py) -> red."""
import datetime as dt, os, re, sys, tempfile, types
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [x for x in sys.path if os.path.abspath(x or ".") != _HERE]
D = sys.argv[1]
OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
TMP = tempfile.mkdtemp(prefix="w1332_")
os.environ["S1321_OFF"] = os.path.join(TMP, "off1321"); os.environ["S1332_OFF"] = os.path.join(TMP, "off1332")
ATT = os.path.join(TMP, "att"); os.makedirs(ATT)
open(os.path.join(ATT, "att_core.py"), "w").write(
    "import datetime as dt\n"
    "def compute_day(d):\n"
    "    f=dt.datetime(2026,12,14,10,48)\n"
    "    return {'present':[{'uid':1,'name':'SUKHVEER SINGH','first':f,'late':False},{'uid':2,'name':'Alisha','first':f,'late':True}],"
    "'absent':[{'uid':3,'name':'Ranjit Kumar'}]}\n")
os.environ["CONSOLE_ATT_DIR"] = ATT
sys.path.insert(0, D)
RES = []
def ok(n, c, why=""):
    RES.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:160]))
try:
    import flask
    import bhawna_home as bh
    app = flask.Flask("w1332")
    def cu():
        return {"user": flask.request.headers.get("X-U", ""), "role": ""}
    def req(*a, **k):
        return cu(), None
    PAGE = "<!doctype html><html><head><title>%s</title></head><body><main>X</main></body></html>"
    for p in ("/finance/lab/c", "/finance/lab", "/finance/slips/pending", "/finance/aaj", "/finance/petty"):
        app.add_url_rule(p, p, (lambda p=p: PAGE % p))
    app.add_url_rule("/finance/lab/api/x", "lx", lambda: flask.jsonify(ok=True))
    bh.init(app, lambda: None, req, cu)
    c = app.test_client()
    g = lambda p, u: c.get(p, headers={"X-U": u})
    r = g("/finance/mine", "sukhveer"); hs = r.get_data(as_text=True)
    ok("S1 Sukhveer's /finance/mine is his own home (lab card, off-time box, Report baaki; no place buttons)",
       r.status_code == 200 and "<title>Sukhveer</title>" in hs and '"offtime":true' in hs and '"report":true' in hs and '"places":false' in hs, r.status_code)
    r = g("/finance/mine", "ranjit"); hr = r.get_data(as_text=True)
    ok("S2 Ranjit's home: place buttons (Dr Bhatia /finance/lab/c, DTH lab /finance/lab/dth) and Subah ki list",
       r.status_code == 200 and "<title>Ranjit</title>" in hr and '"places":true' in hr and '"subah":true' in hr
       and 'href="/finance/lab/c"' in hr and 'href="/finance/lab/dth"' in hr, r.status_code)
    ok("S3 both read NK's staff_home route and post the off-time box to NK's door",
       "fetch('/finance/lab/api/staff_home'" in hs.replace('j(', "fetch(") and "/finance/lab/api/offtime" in hs)
    ok("S4 Dr Bhawna's home unchanged", "<title>Dr Bhawna</title>" in g("/finance/mine", "bhawna").get_data(as_text=True))
    hp = g("/finance/mine?as=ranjit", "manoj").get_data(as_text=True)
    ok("S5 the owner: her home as before; ?as=ranjit previews Ranjit's home",
       "<title>Dr Bhawna</title>" in g("/finance/mine", "manoj").get_data(as_text=True) and "<title>Ranjit</title>" in hp and "Preview of Ranjit" in hp)
    r = g("/finance/mine", "shavez")
    ok("S6 any other login: to the tile home", r.status_code == 302 and "tiles=1" in r.headers.get("Location", ""), r.status_code)
    j1 = g("/finance/mine/api", "sukhveer").get_json() or {}
    j2 = g("/finance/mine/api", "ranjit").get_json() or {}
    ok("S7 own attendance: Sukhveer in 10:48, Ranjit not in yet",
       (j1.get("att") or {}).get("at") == "10:48" and (j2.get("att") or {}).get("inn") is False, (j1.get("att"), j2.get("att")))
    ok("S8 the big Home bar on his lab / Report baaki / Aaj ka kaam pages",
       all("s1332bar" in g(p, "sukhveer").get_data(as_text=True) for p in ("/finance/lab/c", "/finance/slips/pending", "/finance/aaj")))
    ok("S9 no bar on JSON, on another login's page, or on Dr Bhawna's (hers stays)",
       "s1332bar" not in g("/finance/lab/api/x", "sukhveer").get_data(as_text=True)
       and "s1332bar" not in g("/finance/lab/c", "shavez").get_data(as_text=True)
       and "s1332bar" not in g("/finance/lab", "bhawna").get_data(as_text=True) and "s1321bar" in g("/finance/lab", "bhawna").get_data(as_text=True))
    ok("S10 his petty-book-like pages outside the list: no bar", "s1332bar" not in g("/finance/petty", "sukhveer").get_data(as_text=True))
    open(os.environ["S1332_OFF"], "w").close()
    r = g("/finance/mine", "sukhveer"); b = g("/finance/lab/c", "sukhveer").get_data(as_text=True)
    os.remove(os.environ["S1332_OFF"])
    ok("S11 the off file: tile home, no bar", r.status_code == 302 and "s1332bar" not in b, r.status_code)
    if OUT:
        os.makedirs(OUT, exist_ok=True)
        open(os.path.join(OUT, "sukhveer.html"), "w").write(hs); open(os.path.join(OUT, "ranjit.html"), "w").write(hr)
except Exception as ex:                                  # noqa: BLE001
    ok("SETUP", False, "%s: %s" % (type(ex).__name__, ex))
try:
    po = open(os.path.join(D, "portal.py"), encoding="utf-8").read()
    m = re.search(r"\n# =+ S1332 .*?app\.view_functions\[\"home\"\] = _s1332_home\n", po, re.S)
    ok("S12 portal: one S1332 block, after S1321's, before __main__",
       m is not None and po.count("S1332_USERS = ") == 1 and po.find("S1321_USERS") < m.start() < po.find('if __name__ == "__main__":'))
    if m:
        who = {"u": ""}
        fa = types.SimpleNamespace(view_functions={"home": lambda: "TILES"})
        class Rq:
            args = {}
        ns = {"app": fa, "request": Rq, "os": os, "redirect": lambda u: "REDIRECT " + u, "_sso_ready": lambda: True,
              "_sso_user": lambda r: {"user": who["u"]}}
        exec(m.group(0).replace("/root/finance/_off/S1332", os.environ["S1332_OFF"]), ns)
        h = fa.view_functions["home"]
        who["u"] = "Ranjit"; a1 = h(); who["u"] = "sukhveer"; a2 = h(); who["u"] = "shavez"; a3 = h()
        Rq.args = {"tiles": "1"}; who["u"] = "ranjit"; a4 = h(); Rq.args = {}
        ok("S13 portal: sukhveer / ranjit -> /finance/mine; others and ?tiles=1 -> the tiles",
           a1 == a2 == "REDIRECT /finance/mine" and a3 == a4 == "TILES", (a1, a2, a3, a4))
        open(os.environ["S1332_OFF"], "w").close(); who["u"] = "ranjit"; a5 = h(); os.remove(os.environ["S1332_OFF"])
        ok("S14 portal: the off file -> the tiles", a5 == "TILES", a5)
    else:
        ok("S13 portal block runs", False); ok("S14 portal off", False)
except Exception as ex:                                  # noqa: BLE001
    ok("SETUP2", False, "%s: %s" % (type(ex).__name__, ex))
print("RESULT S1332 %d/%d" % (sum(RES), len(RES)))
