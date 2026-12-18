#!/usr/bin/env python3
"""walk_s1476.py <old home_frame.py> <kit dir> <live finance dir> <live portal dir> <live register dir> [<a COPY of finance.db>]
Everybody but Darpan: every answer of the portal, the register and the finance app the same, byte for byte, the old frame against the new (S1401's and S1402's
made-up apps, carried here). Darpan: his home, its preview, the way back on every page he opens, the old bar when his home is switched off. The page's one
answer read from a COPY of the live database with the live readers (nothing is saved, nothing is sent). 'RESULT S1476 n/14' (13 without the copy)."""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile, types
sys.dont_write_bytecode = True
K = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, K)
import walk_s1401 as F, walk_s1402 as P
ME = "darpan"; HOMES = ("bhawna_home.py", "staff_home.py", "shavez_home.py", "reception_home.py", "home_foot.py")
PARTS = ("cash", "ginti", "claims", "asks", "wapsi", "ghar", "order", "ortho", "bechiye")


def live(fin, kit, db, out):
    """The page's one answer from a copy of the live database, with the live readers."""
    import datetime as dt
    sys.path.insert(0, fin); sys.path.insert(0, kit)
    c = sqlite3.connect(db); c.row_factory = sqlite3.Row
    b = types.ModuleType("bhawna_home"); b._db = lambda: c; sys.modules["bhawna_home"] = b
    import darpan_home as H, darpan_kal as Q
    n = c.execute("SELECT COUNT(*) FROM darpan_kal_day").fetchone()[0]; t = dt.date.today(); a = H.api(ME, t)
    json.dump(dict(a=a, mine=[d["date"] for d in Q.s1370_mine(c)], same=n == c.execute("SELECT COUNT(*) FROM darpan_kal_day").fetchone()[0]), open(out, "w"), default=str)


def walk(old, kit, fin, por, reg, db=None):
    R = []; T = tempfile.mkdtemp(prefix="s1476w_")
    def ok(n, c, why=""):
        R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:400]))
    try:
        os.makedirs(T + "/po"); os.makedirs(T + "/r"); shutil.copy(por + "/portal.py", T + "/po"); shutil.copy(reg + "/staff_register.py", T + "/po"); shutil.copy(por + "/tile_grants.json", T + "/r")
        os.environ["PORTAL_FORMS_DIR"] = T + "/r"
        OF, NF = T + "/old_frame.py", T + "/new_frame.py"; shutil.copy(old, OF); shutil.copy(kit + "/home_frame.py", NF); src = open(NF, encoding="utf-8").read(); who = lambda k: k.split("|")[1]
        A = {a: P.run(a, T + "/po", T + "/r", OF)[0] for a in ("portal", "staff_register")}; B = {a: P.run(a, T + "/po", T + "/r", NF)[0] for a in A}
        for i, a in enumerate(A):
            n = sum(1 for k in A[a] if who(k) != ME); d = [k for k in A[a] if who(k) != ME and A[a][k] != B[a].get(k)]
            ok("0%d the %s: %d answers equal for everybody else" % (i + 1, a, n), not d and n > 700, d[:5])
        a, b, g0, g = A["portal"], B["portal"], A["staff_register"], B["staff_register"]; hd = lambda x: dict(map(tuple, x[1])); u = "|%s|" % ME; o = "S1476" + u
        ok("03 his /portal opens his home; the old tiles one tap away, with the line back", a[u + "GET /portal"][0] == 200 and b[u + "GET /portal"][0] == 302 and hd(b[u + "GET /portal"])["Location"] == "/finance/mine"
           and b[u + "GET /portal?tiles=1"][0] == 200 and 300 < b[u + "GET /portal?tiles=1"][2] - a[u + "GET /portal?tiles=1"][2] < 1200, (b[u + "GET /portal"][:2], b[u + "GET /portal?tiles=1"][2], a[u + "GET /portal?tiles=1"][2]))
        ok("04 the way back on his pages in the portal and the register, none on the sign-in pages", b[u + "GET /portal/zz/html"][2] > a[u + "GET /portal/zz/html"][2] + 800 and g[u + "GET /register/zz/html"][2] > g0[u + "GET /register/zz/html"][2] + 800
           and b[u + "GET /portal/login"] == a[u + "GET /portal/login"] and g[u + "GET /register/login"] == g0[u + "GET /register/login"])
        ok("05 his home switched off: the portal and the register as they were", not [k for k in a if k.startswith(o) and a[k] != b[k]] and not [k for k in g if k.startswith(o) and g[k] != g0[k]] and any(k.startswith(o) for k in a))
        # ---- the finance app
        f, r = T + "/f", T + "/fr"; os.makedirs(f); os.makedirs(r); F.make(r)
        for n in HOMES: shutil.copy(fin + "/" + n, f)
        f0 = T + "/f0"; shutil.copytree(f, f0); shutil.copy(kit + "/darpan_home.py", f)
        x, _ = F.run(f0, OF, r, r + "/a.json"); y, say = F.run(f, NF, r, r + "/b.json")
        mine = lambda k: who(k) == ME or (who(k) == "manoj" and k.endswith("?as=darpan") and "/finance/mine" in k)
        d = [k for k in x if not mine(k) and x[k] != y.get(k)]; n = sum(1 for k in x if not mine(k)); ok("06 the finance app: %d answers equal for everybody else" % n, not d and n > 3000 and len(x) == len(y), d[:5])
        h = y[u + "GET /finance/mine"]; q = y["|manoj|GET /finance/mine?as=" + ME]; z = y["|shivani|GET /finance/mine?as=" + ME]
        ok("07 his home opens, whole; the owner's ?as= the same page with his preview line; nobody else can ask for it", x[u + "GET /finance/mine"][0] == 302 and h[0] == 200 and h[2] > 25000 and q[0] == 200 and q[2] > h[2] + 1000 and z == x["|shivani|GET /finance/mine?as=" + ME], (h[:1] + h[2:], q[2]))
        ok("08 a reader that is not there: his answer still comes (the made-up store has none of them)", y[u + "GET /finance/mine/api"][0] == 200, y[u + "GET /finance/mine/api"])
        L = lambda t, k, p: t[k + "GET " + p][2]
        ok("09 the way back on every finance page he opens, once; not on his home, not in the framed card", all(L(y, u, p) > L(x, "|manoj|", p) + 800 for p in ("/finance/slips", "/finance/aaj", "/finance/returns/desk", "/finance/stockmatch", "/finance/stockmatch/count"))
           and y[u + "GET /finance/darpan/kal/card"] == x[u + "GET /finance/darpan/kal/card"] and y[u + "GET /finance/lab/json"] == x[u + "GET /finance/lab/json"])
        ok("10 his home switched off: the old tiles, and the old bar on the three pages as it was", not [k for k in x if k.startswith(o) and "/finance/mine/api" not in k and x[k] != y[k]] and y[o + "GET /finance/mine"][0] == 302 and L(y, o, "/finance/stockmatch") > L(y, o, "/finance/slips"), [k for k in x if k.startswith(o) and x[k] != y[k]][:5])
        os.environ["HOME_FRAME"] = NF; c = "import sys; sys.path.insert(0,%r); import darpan_home as H; sys.stdout.write(H.page('darpan', %%s))" % f
        pg, pv = [subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", c % w], env=dict(os.environ, HOME_FRAME=NF, PYTHONIOENCODING="utf-8"), stdout=subprocess.PIPE).stdout.decode("utf-8") for w in ("False", "True")]
        hr = set(re.findall(r'''(?:href="|href:'|')(/(?:finance|portal|scanapp|register)[^"'?#]*)''', pg)); bad = [z_ for z_ in hr if z_.startswith(("/finance/approvals", "/finance/console", "/finance/packs", "/portal/admin", "/finance/darpan/kal/api/received", "/finance/darpan/kal/api/owner"))]
        ok("11 the page: nothing left to fill, no page or door that is not his, the phone alert's line on his own only", not re.search(r"__[A-Z]+__", pg + pv) and not bad and "/portal/push/lab.js" in pg and "/portal/push/lab.js" not in pv and "s1407pv" in pv and "s1407pv" not in pg and len(hr) > 14, (bad, len(hr)))
        for i, (n, s, t) in enumerate((("his row taken out of the frame", '    "darpan": dict(module="darpan_home"', '    "darpann": dict(module="darpan_home"'), ("the old bar lost when his home is off", 'if bar is not None and "before" in bar and off(bar["off"]):', 'if False:'))):
            if src.count(s) != 1: ok("%d control: %s" % (12 + i, n), False, "the line is not there"); continue
            m = T + "/m%d.py" % i; open(m, "w", encoding="utf-8").write(src.replace(s, t)); v, _ = F.run(f, m, r, r + "/m.json", ",S1476"); ok("%d control: %s -> seen" % (12 + i, n), any(v[k] != y.get(k) for k in v))
        if db:
            out = T + "/l.json"; p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "live", fin, kit, db, out], env=dict(os.environ, HOME_FRAME=NF, TZ="Asia/Kolkata"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            j = json.load(open(out)) if os.path.exists(out) else {}; e = j.get("a") or {}; cs = e.get("cash") or {}
            asked = [d_["date"] for d_ in cs.get("old", []) + [cs.get("kal", {})] if d_.get("kind") == "new"]
            ok("14 from a copy of the live database: all nine parts read, every day not yet entered is asked, nothing written", not e.get("fail", 1) and all(k in e for k in PARTS) and set(asked) <= set(j.get("mine", [])) and (len(asked) == len(j.get("mine", [])) or len(j["mine"]) > 8) and j.get("same"),
               (e.get("fail"), asked, j.get("mine"), p.stdout.decode()[-300:]))
    except Exception as ex:                                         # noqa: BLE001
        import traceback; ok("the walk ran", False, repr(ex) + traceback.format_exc()[-300:])
    finally:
        shutil.rmtree(T, ignore_errors=True)
    print("RESULT S1476 %d/%d" % (sum(R), 14 if db else 13))


if __name__ == "__main__":
    live(*sys.argv[2:6]) if sys.argv[1] == "live" else walk(*[os.path.abspath(x) for x in sys.argv[1:]])
