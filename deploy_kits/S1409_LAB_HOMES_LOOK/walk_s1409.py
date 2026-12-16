#!/usr/bin/env python3
"""walk_s1409.py <old dir> <new dir> <live finance dir> <home_frame.py> -- old / new hold bhawna_home.py and staff_home.py; every other file is the live one,
copied. Made-up sign-ins and stores (walk_s1401.py), no live store. 'RESULT S1409 n/10'."""
import collections, os, re, shutil, sys, tempfile
sys.dont_write_bytecode = True
K = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, K)
import walk_s1401 as F
MINE = ("bhawna_home.py", "staff_home.py"); WHO = ("bhawna", "sukhveer", "ranjit"); REST = ("home_foot.py", "shavez_home.py", "reception_home.py")
def parts(p):
    """(the Python of a file without its first docstring, version line and page; its page)"""
    s = open(p, encoding="utf-8").read(); i = s.index('HOME_HTML = r"""'); j = s.index('"""', i + 16); h = s[i:j]; s = s[:i] + s[j:]
    s = re.sub(r'""".*?"""', "", s, count=1, flags=re.S); return re.sub(r"(?m)^VERSION = .*$", "", s), h
def sizes(h): return collections.Counter(re.findall(r"font-size:(\d+(?:\.\d+)?px)", h))
def looks(b, s):
    """What the owner's list asks, read in the two pages."""
    lab = s[s.index("function step("):s.index("$('offt').onclick")]; t = b + s
    return dict(colours=not re.search("#5B6661|#3B4642|#161C1A|#F4F6F5", t) and all(x in b and x in s for x in ("#101C19", "#2C3A36", "#E3EBE8", "#9E2318", "#FBDDD8", "#6B4200", "#FFEFCB", "#17487F", "#D5E5F8", "#1B5E38", "#D9EFE2", "#A9BAB3")),
                rows=all(x.count("if(r.strip_line){var q=strip(") == 1 and ".rows .pt+.pt{border-top:1px solid #A9BAB3}" in x and "'#'+" in x for x in (b, s)) and "x.strip_line" in b,
                dates=all("function nd(s,field)" in x and "nd(r.due,true)" in x for x in (b, s)) and "agl(nd(x.text))" in b,
                sugar="var sg=j.sugar||{}" in b and "'Today so far',sg.today" in b and "if(sv.length)" in b,
                words="print balance" in lab and "OK balance" in lab and "'Pehle se balance · '" in lab and "'pehle se'" in lab and "'Subah ki list: '+d.subah.n+' balance'" in lab and "baaki \\u00b7" not in lab and "kal se'" not in lab
                and ">Centres</a>" in s and "Dr Bhatia" not in s,
                doctor=all("[agl(r.tests),r.doctor||''].filter(Boolean)" in x for x in (b, s)), critical="(d.critical||[]).forEach" in s and "if(ch.firstChild)b.insertBefore(ch,cn.nextSibling)" in s and "'Critical value'" in s,
                agilus=all("replace(/\\bSRL\\b/g,'Agilus')" in x and x.count("agl(") >= 6 for x in (b, s)))

def walk(old, new, fin, frame):
    R = []; T = tempfile.mkdtemp(prefix="s1409w_")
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
            return "/finance/mine" in p and "/att" not in p and (u in WHO or u == "manoj")
        d = [k for k in a if a[k] != b.get(k) and not his(k)]; n = sum(1 for k in a if not his(k))
        ok("01 %d answers equal: every other login, page and switch" % n, not d and n > 3000 and len(a) == len(b), d[:6])
        o = [k for k in a if k.split("|")[1] == "manoj" and re.search(r"as=(shavez|shivani|SHAVEZ)$", k) and a[k] != b[k]]
        ok("02 the owner's previews of the other homes are equal too", not o, o[:5])
        g = "|%s|GET /finance/mine"
        ok("03 the three homes open, new, and a home left open renews itself (its version moved); nothing said, no page broken", all(b[g % u][0] == 200 and b[g % u][2] > 12000 and b[g % u] != a[g % u] and b[(g % u) + "/api"] != a[(g % u) + "/api"] for u in WHO)
           and "Traceback" not in say and not [k for k in b if b[k][0] >= 500 and a[k][0] < 500], say[-200:])
        P = {(w, f): parts(p + "/" + f) for w, p in (("o", old), ("n", new)) for f in MINE}
        ok("04 only the pages changed: the Python of both files is the same", all(P["o", f][0] == P["n", f][0] for f in MINE))
        x = {f: (sizes(P["o", f][1]) - sizes(P["n", f][1]), sizes(P["n", f][1]) - sizes(P["o", f][1])) for f in MINE}
        ok("05 no text size changed: every size that was there is there; new ones only on the new lines", not any(v[0] for v in x.values()) and sum(x["staff_home.py"][1].values()) == 4 and sum(x["bhawna_home.py"][1].values()) == 6, x)
        nb, ns = P["n", MINE[0]][1], P["n", MINE[1]][1]; z = looks(nb, ns)
        ok("06 the colours, the rows, the dates", z["colours"] and z["rows"] and z["dates"], z)
        ok("07 the sugar boxes only when the numbers come; the words; Agilus; the doctor on a row; the critical values on the lab staff's homes", z["sugar"] and z["words"] and z["agilus"] and z["doctor"] and z["critical"], z)
        hid = [m for h in (nb, ns) for m in re.findall(r"(?:var |,)(?:agl|nd|dd|tag|strip|lateTag|MN)=", h) if m != "var MN="]
        ok("08 no helper hidden behind a local name", not hid, hid)
        ok("09 the words the page fills in are the same ones", set(re.findall(r"__[A-Z_]+__", nb + ns)) == set(re.findall(r"__[A-Z_]+__", P["o", MINE[0]][1] + P["o", MINE[1]][1])))
        q = looks(P["o", MINE[0]][1], P["o", MINE[1]][1])
        ok("10 control: the files before -> each of these seen red", not any(q.values()), q)
    except Exception as ex:                                         # noqa: BLE001
        ok("the walk ran", False, repr(ex))
    finally:
        shutil.rmtree(T, ignore_errors=True)
    print("RESULT S1409 %d/10" % sum(R))

if __name__ == "__main__":
    walk(*[os.path.abspath(x) for x in sys.argv[1:5]])
