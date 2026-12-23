#!/usr/bin/env python3
"""walk_s1568.py <old dir> <new dir> <live finance dir> <home_frame.py> -- old / new hold shavez_home.py; every other file is the live one, copied.
Made-up sign-ins and stores (walk_s1401.py, from S1566), no live store, no patient. 'RESULT S1568 n/6'."""
import os, re, shutil, sys, tempfile
sys.dont_write_bytecode = True
K = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, K)
import walk_s1401 as F
MINE = ("shavez_home.py",); REST = ("home_foot.py", "bhawna_home.py", "staff_home.py", "reception_home.py", "darpan_home.py")
LINKS = ('<a href="/scanapp/ot/store"><span>OT store</span>', '<a href="/scanapp/ot/drums"><span>OT drums</span>')
def parts(p):
    s = open(p, encoding="utf-8").read(); i = s.index('HOME_HTML = r"""'); j = s.index('"""', i + 16); h = s[i:j]; s = s[:i] + s[j:]
    s = re.sub(r'""".*?"""', "", s, count=1, flags=re.S); return s, h
def walk(old, new, fin, frame):
    R = []; T = tempfile.mkdtemp(prefix="s1568w_")
    def ok(n, c, why=""):
        R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:300]))
    try:
        r = T + "/f"; os.makedirs(r); F.make(r); co, cn = T + "/co", T + "/cn"
        for d, s in ((co, old), (cn, new)):
            os.makedirs(d)
            for f in REST:
                if os.path.exists(fin + "/" + f): shutil.copy(fin + "/" + f, d)
            for f in MINE: shutil.copy(s + "/" + f, d)
        a, _ = F.run(co, frame, r, r + "/a.json"); b, say = F.run(cn, frame, r, r + "/b.json")
        def his(k):
            u, p = k.split("|")[1], k.split("|")[2]
            return "/finance/mine" in p and "/att" not in p and (u == "shavez" or (u == "manoj" and re.search(r"as=shavez$", p, re.I)))
        d = [k for k in a if a[k] != b.get(k) and not his(k)]; n = sum(1 for k in a if not his(k))
        ok("01 %d answers equal: every other login, page and switch" % n, not d and n > 3000 and len(a) == len(b), d[:6])
        g = "|shavez|GET /finance/mine"
        ok("02 his home opens and is new; nothing said, no page broken", b[g][0] == 200 and b[g] != a[g] and "Traceback" not in say
           and not [k for k in b if b[k][0] >= 500 and a[k][0] < 500], (b.get(g, [None])[0], say[-200:]))
        po, ho = parts(old + "/shavez_home.py"); pn, hn = parts(new + "/shavez_home.py")
        ok("03 only the page changed: the Python of the file is the same", po == pn)
        box = hn[hn.index("<h2>Assets &amp; papers</h2>"):]; box = box[:box.index("</div>")]
        ok("04 the Assets & papers box carries OT store and OT drums once each, after Repair & maintenance",
           all(hn.count(x) == 1 and x in box for x in LINKS) and box.index("/scanapp/rm/log") < box.index(LINKS[0]) < box.index(LINKS[1]))
        ok("05 nothing else on the page moved: the page before + the two lines = the page after",
           hn.replace("\n  " + LINKS[0] + "<span>ginti · kits</span></a>", "").replace("\n  " + LINKS[1] + "<span>bharein · autoclave</span></a>", "") == ho)
        ok("06 control: the file before carries neither link", not any(x in ho for x in LINKS))
    except Exception as ex:                                         # noqa: BLE001
        ok("the walk ran", False, repr(ex))
    finally:
        shutil.rmtree(T, ignore_errors=True)
    print("RESULT S1568 %d/6" % sum(R))
if __name__ == "__main__":
    walk(*[os.path.abspath(x) for x in sys.argv[1:5]])
