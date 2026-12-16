#!/usr/bin/env python3
"""walk_s1414.py <old dir> <new dir> <live finance dir> <home_frame.py> <finance.db to copy> -- old / new hold bhawna_home.py, staff_home.py and xray_name_guard.py; every other
file is the live one, copied. The homes: made-up sign-ins (walk_s1401.py). The photos: a private copy of the clinic's store, read once, deleted at the end; counts only.
'RESULT S1414 n/10'."""
import os, re, shutil, sqlite3, subprocess, sys, tempfile
sys.dont_write_bytecode = True
K = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, K)
import walk_s1401 as F
MINE = ("bhawna_home.py", "staff_home.py"); WHO = ("bhawna", "sukhveer", "ranjit"); REST = ("home_foot.py", "reception_home.py", "shavez_home.py"); UP = "2026-12-13"
def parts(p):
    s = open(p, encoding="utf-8").read(); i = s.index('HOME_HTML = r"""'); j = s.index('"""', i + 16); h = s[i:j]; s = s[:i] + s[j:]
    s = re.sub(r'""".*?"""', "", s, count=1, flags=re.S); return re.sub(r"(?m)^VERSION = .*$", "", s), h
def looks(b, s):
    return dict(approve="'Approve'),sure=0" in b and "'Sure? Approve'" in b and "Called" not in b, waits="'now '+x.corrected+', not printed again yet'" in b and "'अब '+x.corrected+', रिपोर्ट दोबारा नहीं छपी'" in s)
def tool(code, db, *a):
    e = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", TZ="Asia/Kolkata", S1412_OFF="/none", FINANCE_DB=db)
    t = subprocess.run([sys.executable, "-W", "ignore", "-B", code + "/xray_name_guard.py"] + list(a), env=e, cwd="/", stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.decode()
    m = re.search(r"GUARD (\d+) under .* certain (\d+) \. moved (\d+)", t); return [int(x) for x in m.groups()] if m else re.sub(r"\d{4,}", "#", t[-200:])
def files(db): return sqlite3.connect(db).execute("SELECT id, clinic_id, day, file_name, state FROM record_file ORDER BY id").fetchall()
def walk(old, new, fin, frame, live):
    R = []; T = tempfile.mkdtemp(prefix="s1414w_"); os.chmod(T, 0o700)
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
        g = "|%s|GET /finance/mine"
        ok("02 the three homes open, new, and a home left open renews itself; no page broken", all(b[g % u][0] == 200 and b[g % u][2] > 15000 and b[g % u] != a[g % u] and b[(g % u) + "/api"] != a[(g % u) + "/api"] for u in WHO)
           and "Traceback" not in say and not [k for k in b if b[k][0] >= 500 and a[k][0] < 500], say[-200:])
        P = {(w, f): parts(p + "/" + f) for w, p in (("o", old), ("n", new)) for f in MINE}
        ok("03 only the pages changed: the Python of both homes is the same", all(P["o", f][0] == P["n", f][0] for f in MINE))
        nb, ns = P["n", MINE[0]][1], P["n", MINE[1]][1]; z, q = looks(nb, ns), looks(P["o", MINE[0]][1], P["o", MINE[1]][1])
        ok("04 Dr Bhawna's button is Approve, saved at the second tap, to the same door", z["approve"] and nb.count("fetch(j.called_url") == 1 and nb.index("if(!sure)") < nb.index("fetch(j.called_url"), z)
        ok("05 a corrected value not yet printed is said on all three homes", z["waits"], z)
        ok("06 the lab staff's critical rows have no button and no door to approve", "called_url" not in ns and "Approve" not in ns)
        ok("07 control: the homes before -> both seen red", not any(q.values()), q)
        db = T + "/f.db"; s = sqlite3.connect("file:%s?mode=ro" % live, uri=True, timeout=30); dd = sqlite3.connect(db); s.backup(dd); dd.close(); s.close()
        for nme, src in (("po", old), ("pn", new)):
            os.makedirs(T + "/" + nme)
            for f in os.listdir(fin):
                if f.endswith(".py"): shutil.copy(fin + "/" + f, T + "/" + nme)
            shutil.copy(src + "/xray_name_guard.py", T + "/" + nme)
        was = files(db); span = ("--from", "2026-09-01", "--to", UP); o0, n0 = tool(T + "/po", db, "--list", *span), tool(T + "/pn", db, "--list", *span)
        ok("08 the older photos: %s under a wrong patient, %s certain (%s before this kit)" % (n0[0], n0[1], o0[1]), n0[0] == o0[0] == n0[1] >= o0[1] and files(db) == was, (o0, n0))
        m = tool(T + "/pn", db, "--move", *span); now = files(db); df = [(x, y) for x, y in zip(was, now) if x != y]
        ok("09 %s moved; no other photo touched, none lost; nothing left there" % m[2], m[2] == m[1] == len(df) and len(was) == len(now) and all(x[0] == y[0] and x[4] == y[4] == "ok" and x[1] != y[1] and x[2] <= UP for x, y in df)
           and tool(T + "/pn", db, "--list", *span)[0] == 0, m)
        tool(T + "/pn", db, "--back", "--to", UP); ok("10 --back puts these, and only these, back as they were", files(db) == was)
    except Exception as ex:                                         # noqa: BLE001
        ok("the walk ran", False, repr(ex))
    finally:
        shutil.rmtree(T, ignore_errors=True)
    print("RESULT S1414 %d/10" % sum(R))
if __name__ == "__main__":
    walk(*[os.path.abspath(x) for x in sys.argv[1:6]])
