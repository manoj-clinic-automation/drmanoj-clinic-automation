#!/usr/bin/env python3
"""walk_s1417.py <old dir> <new dir> <live finance dir> <home_frame.py> -- old / new hold reception_home.py; every other file is the live one,
copied. Made-up sign-ins and stores (walk_s1401.py), no live store. 'RESULT S1417 n/7'."""
import collections, os, re, shutil, sys, tempfile
sys.dont_write_bytecode = True
K = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, K)
import walk_s1401 as F
MINE = ("reception_home.py",); TWO = ("shivani",); REST = ("home_foot.py", "bhawna_home.py", "staff_home.py", "shavez_home.py")
def parts(p):
    s = open(p, encoding="utf-8").read(); i = s.index('HOME_HTML = r"""'); j = s.index('"""', i + 16); h = s[i:j]; s = s[:i] + s[j:]
    s = re.sub(r'""".*?"""', "", s, count=1, flags=re.S); return re.sub(r"(?m)^VERSION = .*$", "", s), h
def looks(h):
    return dict(banner="['return',pr,'am']" in h and "pr=Number(d.credit||0)" in h, step=h.count("if(pr)step('4 \u00b7 Purchase return'") == 1 and "sh(d.url_credit,P+'credit')" in h)
def walk(old, new, fin, frame):
    R = []; T = tempfile.mkdtemp(prefix="s1417w_")
    def ok(n, c, why=""):
        R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:300]))
    try:
        r = T + "/f"; os.makedirs(r); F.make(r); co, cn = T + "/co", T + "/cn"
        for d, s in ((co, old), (cn, new)):
            os.makedirs(d)
            for f in REST: shutil.copy(fin + "/" + f, d)
            for f in MINE: shutil.copy(s + "/" + f, d)
        a, _ = F.run(co, frame, r, r + "/a.json"); b, say = F.run(cn, frame, r, r + "/b.json")
        def his(k):
            u, p = k.split("|")[1], k.split("|")[2]
            return "/finance/mine" in p and "/att" not in p and (u in TWO or (u == "manoj" and re.search(r"as=shivani$", p, re.I)))
        d = [k for k in a if a[k] != b.get(k) and not his(k)]; n = sum(1 for k in a if not his(k))
        ok("01 %d answers equal: every other login, page and switch" % n, not d and n > 3000 and len(a) == len(b), d[:6])
        g = "|%s|GET /finance/mine"
        ok("02 her home opens, new, and a home left open renews itself; nothing said, no page broken", all(b[g % u][0] == 200 and b[g % u][2] > 20000 and b[g % u] != a[g % u] and b[(g % u) + "/api"] != a[(g % u) + "/api"] for u in TWO)
           and "Traceback" not in say and not [k for k in b if b[k][0] >= 500 and a[k][0] < 500], say[-200:])
        P = {(w, f): parts(p + "/" + f) for w, p in (("o", old), ("n", new)) for f in MINE}
        ok("03 only the pages changed: the Python of the file is the same", all(P["o", f][0] == P["n", f][0] for f in MINE))
        o, n = P["o", MINE[0]][1], P["n", MINE[0]][1]; z, q = looks(n), looks(o)
        ok("04 the order card counts the purchase returns, and has their step and door", all(z.values()), z)
        ok("05 nothing is said when there are none, or while Sanjeevni's count is missing", "if(!p[1])return;" in n and "d.credit" not in n[n.index("var nul=["):n.index("].some(", n.index("var nul=["))])
        a1 = [x for x in o.split("\n") if x not in n.split("\n")]
        ok("06 two lines of the page changed and one is new: every other line as before", len(a1) == 2 and len(n.split("\n")) == len(o.split("\n")) + 1, len(a1))
        ok("07 control: the file before -> seen red", not any(q.values()), q)
    except Exception as ex:                                         # noqa: BLE001
        ok("the walk ran", False, repr(ex))
    finally:
        shutil.rmtree(T, ignore_errors=True)
    print("RESULT S1417 %d/7" % sum(R))
if __name__ == "__main__":
    walk(*[os.path.abspath(x) for x in sys.argv[1:5]])
