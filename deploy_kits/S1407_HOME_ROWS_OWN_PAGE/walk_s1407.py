#!/usr/bin/env python3
"""walk_s1407.py <old dir> <new dir> <live finance dir> <home_frame.py> -- old / new hold home_foot.py, reception_home.py, shavez_home.py; every other file is
the live one, copied. Made-up sign-ins and stores (walk_s1401.py), no live store. 'RESULT S1407 n/12'."""
import json, os, re, shutil, subprocess, sys, tempfile
sys.dont_write_bytecode = True
K = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, K)
import walk_s1401 as F
MINE = ("home_foot.py", "reception_home.py", "shavez_home.py"); TWO = ("shivani", "shavez")

PAGES = """import json, sys
sys.path.insert(0, sys.argv[1]); import home_foot as H, reception_home as R, shavez_home as S
o = dict(shivani=R.page("shivani"), shavez=S.page("shavez"), shivani_pv=R.page("shivani", True), shavez_pv=S.page("shavez", True), doors=getattr(H, "doors", dict)(),
         foot=[H.foot(l, p, "/portal?tiles=1", h) for l in ("hi", "en") for p in (False, True) for h in ("", "/x")], v=[R.VERSION, S.VERSION])
json.dump(o, open(sys.argv[2], "w"))"""

def pages(code, frame, out):
    e = dict(os.environ, HOME_FRAME=frame, PYTHONDONTWRITEBYTECODE="1", TZ="Asia/Kolkata")
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", PAGES, code, out], env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if p.returncode: raise RuntimeError(p.stdout.decode()[-400:])
    return json.load(open(out))

def rows_ok(p, want):
    """The rows of one set of pages open their own pages."""
    sv, sz = p["shivani"], p["shavez"]; dj = json.dumps(want)
    return [bool(want) and all("var D=" + dj in p[k] for k in ("shivani", "shavez", "shivani_pv", "shavez_pv")),
            "dr(s.key)" in sv and "sh(D[s.key],'/finance/subah')" in sz and "'am'),'/finance/subah')" not in sv + sz,
            "'reception.order_arrival':'/finance/porders/s454/late'" in sv and "'reception.bill_scan':'/finance/porders/s454/scan'" in sv,
            all(p[k].count('src="/portal/push/lab.js"') == 1 and "s1407pv" not in p[k] for k in TWO) and all("/portal/push/lab.js" not in p[k + "_pv"] and p[k + "_pv"].count("id=s1407pv") == 1 for k in TWO),
            all("if(AS)return;j('/finance/checks/api/bar')" in p[k] and "Pakka?" in p[k] for k in TWO)]

def walk(old, new, fin, frame):
    R = []; T = tempfile.mkdtemp(prefix="s1407w_")
    def ok(n, c, why=""):
        R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:300]))
    try:
        r = T + "/f"; os.makedirs(r); F.make(r); co, cn = T + "/co", T + "/cn"
        for d, s in ((co, old), (cn, new)):
            os.makedirs(d)
            for f in ("bhawna_home.py", "staff_home.py"): shutil.copy(fin + "/" + f, d)
            for f in MINE: shutil.copy(s + "/" + f, d)
        a, _ = F.run(co, frame, r, r + "/a.json"); b, say = F.run(cn, frame, r, r + "/b.json")
        his = lambda k: k.split("|")[2] == "GET /finance/mine" and k.split("|")[1] in TWO or k.split("|")[2] == "GET-again /finance/mine" and k.split("|")[1] in TWO or \
            re.match(r"GET /finance/mine(/api)?(\?as=.*)?$", k.split("|")[2]) and (k.split("|")[1] in TWO or (k.split("|")[1] == "manoj" and k.lower().endswith(tuple("as=" + x for x in TWO)))) or \
            k.split("|")[2] == "GET-again /finance/mine/api" and k.split("|")[1] in TWO
        d = [k for k in a if a[k] != b.get(k) and not his(k)]; n = sum(1 for k in a if not his(k))
        ok("01 %d answers equal: every other login, page and switch" % n, not d and n > 3000 and len(a) == len(b), d[:6])
        g = "|%s|GET /finance/mine"
        ok("02 both homes open and are the new ones; a home left open renews itself (its version moved)", all(b[g % u][0] == 200 and b[g % u][2] > 20000 and b[g % u] != a[g % u] and b[(g % u) + "/api"] != a[(g % u) + "/api"] for u in TWO))
        ok("03 nothing said on the error stream, no page broken", "Traceback" not in say and "NOT loaded" not in say and not [k for k in b if b[k][0] >= 500 and a[k][0] < 500], say[-200:])
        for d in (co, cn): shutil.copy(fin + "/morning_entry.py", d)
        x, y = pages(co, frame, r + "/x.json"), pages(cn, frame, r + "/y.json")
        sys.path.insert(0, cn); import morning_entry as M
        want = {l["key"]: l["door"] for l in M.LINES}; want["blood"] = "/finance/slips/pending?t=blood"
        ok("04 each of the %d morning lines has its own page, as the live list names it" % len(want), y["doors"] == want and len(want) >= 10, y["doors"])
        z = rows_ok(y, want)
        ok("05 the rows: the morning lines, the late order and the bill scan each on their own page", z[0] and z[1] and z[2], z)
        po = open(fin + "/porders_s454.py", encoding="utf-8").read(); ak = open(fin + "/aaj_kaam.py", encoding="utf-8").read(); sl = open(fin + "/slip_log.py", encoding="utf-8").read()
        ok("06 those pages are there: late orders, bills to scan, Report baaki's blood list; the tick's own door takes an id", '"/s454/late")' in po and '"/s454/scan")' in po and 'tabs = [("blood"' in sl
           and '"/finance/aaj/api/tick", methods=["POST"]' in ak and 'did = str(body.get("id")' in ak)
        ok("07 the phone alert: once on her and his own page, never in the owner's preview", z[3], z)
        ok("08 the preview does not ask their own-name doors; a tick there only says so", z[4] and "Preview only" in y["shivani_pv"], z)
        ok("09 no word left to fill; Staff Ledger in his Staff box; versions moved", not any(re.search(r"__[A-Z]+__", y[k]) for k in ("shivani", "shavez", "shivani_pv", "shavez_pv")) and '<a href="/ledger">' in y["shavez"] and y["v"] == ["S1407", "S1407"], y["v"])
        ok("10 the foot of every home the same", x["foot"] == y["foot"] and len(set(y["foot"])) >= 6)
        ok("11 control: the files before -> every one of these seen red", not any(rows_ok(x, want)), rows_ok(x, want))
        os.remove(cn + "/morning_entry.py"); q = pages(cn, frame, r + "/q.json")
        ok("12 the list of doors unreadable: the homes still open, the rows go to the morning card", q["doors"] == {} and "var D={}" in q["shivani"] and len(q["shavez"]) > 20000)
    except Exception as ex:                                         # noqa: BLE001
        ok("the walk ran", False, repr(ex))
    finally:
        shutil.rmtree(T, ignore_errors=True)
    print("RESULT S1407 %d/12" % sum(R))

if __name__ == "__main__":
    walk(*[os.path.abspath(x) for x in sys.argv[1:5]])
