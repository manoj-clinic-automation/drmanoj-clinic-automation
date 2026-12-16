#!/usr/bin/env python3
"""walk_s1411.py <old dir> <new dir> <live finance dir> <home_frame.py> -- old / new hold reception_home.py and shavez_home.py; every other file is the live one,
copied. Made-up sign-ins and stores (walk_s1401.py), no live store. 'RESULT S1411 n/8'."""
import collections, os, re, shutil, sys, tempfile
sys.dont_write_bytecode = True
K = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, K)
import walk_s1401 as F
MINE = ("reception_home.py", "shavez_home.py"); TWO = ("shivani", "shavez"); REST = ("home_foot.py", "bhawna_home.py", "staff_home.py")
def parts(p):
    s = open(p, encoding="utf-8").read(); i = s.index('HOME_HTML = r"""'); j = s.index('"""', i + 16); h = s[i:j]; s = s[:i] + s[j:]
    s = re.sub(r'""".*?"""', "", s, count=1, flags=re.S); return re.sub(r"(?m)^VERSION = .*$", "", s), h
def looks(rc, sz):
    return dict(button=all(x.count("'Tick karein'") == 3 and "'Ho gaya'" not in x and "w.appendChild(el('span','s am','baaki'));t.style.cssText" in x for x in (rc, sz)),
                late="lt===o1?'(late)':" in rc and "lt?(lt+' late')" not in rc, colour=".k1{background:#DDF1F4" in rc and ".k1{background:#FBECEA" not in rc)
def walk(old, new, fin, frame):
    R = []; T = tempfile.mkdtemp(prefix="s1411w_")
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
            return "/finance/mine" in p and "/att" not in p and (u in TWO or (u == "manoj" and re.search(r"as=(shivani|shavez)$", p, re.I)))
        d = [k for k in a if a[k] != b.get(k) and not his(k)]; n = sum(1 for k in a if not his(k))
        ok("01 %d answers equal: every other login, page and switch" % n, not d and n > 3000 and len(a) == len(b), d[:6])
        g = "|%s|GET /finance/mine"
        ok("02 both homes open, new, and a home left open renews itself; nothing said, no page broken", all(b[g % u][0] == 200 and b[g % u][2] > 20000 and b[g % u] != a[g % u] and b[(g % u) + "/api"] != a[(g % u) + "/api"] for u in TWO)
           and "Traceback" not in say and not [k for k in b if b[k][0] >= 500 and a[k][0] < 500], say[-200:])
        P = {(w, f): parts(p + "/" + f) for w, p in (("o", old), ("n", new)) for f in MINE}
        ok("03 only the pages changed: the Python of both files is the same", all(P["o", f][0] == P["n", f][0] for f in MINE))
        z = looks(P["n", MINE[0]][1], P["n", MINE[1]][1]); q = looks(P["o", MINE[0]][1], P["o", MINE[1]][1])
        ok("04 a waiting tick says baaki; its button says Tick karein", z["button"], z)
        ok("05 a late line is said once", z["late"], z)
        ok("06 the morning card has its own colour", z["colour"], z)
        ok("07 the tick goes to the same door, after two taps", all(P["n", f][1].count("'/finance/aaj/api/tick'") == 1 and "Pakka?" in P["n", f][1] for f in MINE))
        ok("08 control: the files before -> each of these seen red", not any(q.values()), q)
    except Exception as ex:                                         # noqa: BLE001
        ok("the walk ran", False, repr(ex))
    finally:
        shutil.rmtree(T, ignore_errors=True)
    print("RESULT S1411 %d/8" % sum(R))
if __name__ == "__main__":
    walk(*[os.path.abspath(x) for x in sys.argv[1:5]])
