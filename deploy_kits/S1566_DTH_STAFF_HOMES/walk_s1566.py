#!/usr/bin/env python3
"""walk_s1566.py <old home_frame.py> <old staff_home.py> <old tile_grants.json> <kit dir> <live finance dir> <live portal dir> <live register dir>
S1566_DTH_STAFF_HOMES (NK S759, 23-Dec-2026): Sandeep and Surendra get the lab staff's own home in a DTH-only form. Everybody else: every answer of the
portal, the register and the finance app the same, byte for byte (S1401's and S1402's made-up apps, carried here); Sukhveer's and Ranjit's homes the same
but for the hidden DTH card. The two: /portal opens their home; the home has the DTH lab, Subah ki list and their pending page, no NK lab card, no
Scan Purchase, no Forms; their tiles lose Scan Purchase and Forms. Two controls. No real store, no patient. 'RESULT S1566 n/12'."""
import json, os, re, shutil, subprocess, sys, tempfile
sys.dont_write_bytecode = True
K = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, K)
import walk_s1401 as F, walk_s1402 as P
ME = ("sandeep", "surendra"); LAB = ("sukhveer", "ranjit")
HOMES = ("bhawna_home.py", "staff_home.py", "shavez_home.py", "reception_home.py", "darpan_home.py", "home_foot.py")


def render(fin_dir, frame, login, preview=False):
    c = "import sys; sys.path.insert(0,%r); import staff_home as H; sys.stdout.write(H.page(%r, %s))" % (fin_dir, login, preview)
    return subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", c], env=dict(os.environ, HOME_FRAME=frame, PYTHONIOENCODING="utf-8"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.decode("utf-8")


def strip_new(h):
    """The new lab-staff page less what S1566 added: it must be the old page."""
    h = re.sub(r'<div class="card lab" id=dthc hidden>.*?</div>\n\n', "", h, flags=re.S)
    for a, b in ((' id=nkc', ''), (' id=scan', ''), (' id=forms', ''), (' id=attc', ''), (',"dth":false', ''), (',"dth":true', '')):
        h = h.replace(a, b)
    return re.sub(r"if\(CFG\.dth\)\{[^\n]*\n", "", h)


def walk(old_frame, old_staff, old_tiles, kit, fin, por, reg):
    R = []; T = tempfile.mkdtemp(prefix="s1566w_")
    def ok(n, c, why=""):
        R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:400]))
    try:
        who = lambda k: k.split("|")[1]
        os.makedirs(T + "/po"); os.makedirs(T + "/r0"); os.makedirs(T + "/r1")
        shutil.copy(por + "/portal.py", T + "/po"); shutil.copy(reg + "/staff_register.py", T + "/po")
        shutil.copy(old_tiles, T + "/r0/tile_grants.json"); shutil.copy(kit + "/tile_grants.json", T + "/r1/tile_grants.json")
        os.environ["PORTAL_FORMS_DIR"] = T + "/r0"
        OF, NF = T + "/old_frame.py", T + "/new_frame.py"; shutil.copy(old_frame, OF); shutil.copy(kit + "/home_frame.py", NF)
        A = {a: P.run(a, T + "/po", T + "/r0", OF)[0] for a in ("portal", "staff_register")}
        B = {a: P.run(a, T + "/po", T + "/r1", NF)[0] for a in A}
        for i, a in enumerate(A):
            n = sum(1 for k in A[a] if who(k) not in ME); d = [k for k in A[a] if who(k) not in ME and A[a][k] != B[a].get(k)]
            ok("0%d the %s: %d answers equal for everybody else" % (i + 1, a, n), not d and n > 700 and len(A[a]) == len(B[a]), d[:5])
        a, b = A["portal"], B["portal"]; hd = lambda x: dict(map(tuple, x[1]))
        ok("03 their /portal opens their own home (the tiles before); the old tiles still one tap away",
           all(a["|%s|GET /portal" % u][0] == 200 and b["|%s|GET /portal" % u][0] == 302 and hd(b["|%s|GET /portal" % u]).get("Location") == "/finance/mine"
               and b["|%s|GET /portal?tiles=1" % u][0] == 200 for u in ME), [(b["|%s|GET /portal" % u][:1]) for u in ME])
        g0, g1 = json.load(open(old_tiles)), json.load(open(kit + "/tile_grants.json"))
        dif = [k for k in set(g0["users"]) | set(g1["users"]) if g0["users"].get(k) != g1["users"].get(k)]
        ok("04 the tiles: Scan Purchase and Forms & Downloads masked for the two, nothing else in the file changed",
           sorted(dif) == sorted(ME) and all(set(g1["users"][u]["mask"]) - set(g0["users"][u]["mask"]) == {"Scan Purchase", "Forms & Downloads"} and g1["users"][u].get("extra") == g0["users"][u].get("extra") for u in ME)
           and {k: v for k, v in g0.items() if k != "users"} == {k: v for k, v in g1.items() if k != "users"}, dif)
        # ---- the finance app
        f0, f1, r = T + "/f0", T + "/f1", T + "/fr"; os.makedirs(f0); os.makedirs(r); F.make(r)
        for n in HOMES:
            shutil.copy(fin + "/" + n, f0)
        shutil.copy(old_staff, f0 + "/staff_home.py"); shutil.copytree(f0, f1); shutil.copy(kit + "/staff_home.py", f1 + "/staff_home.py")
        x, _ = F.run(f0, OF, r, r + "/a.json"); y, _ = F.run(f1, NF, r, r + "/b.json")
        theirs = lambda k: who(k) in ME or (k.split("|")[2].startswith(("GET /finance/mine", "GET-again /finance/mine")) and (who(k) in LAB or any(("as=" + u) in k for u in ME + LAB)))
        d = [k for k in x if not theirs(k) and x[k] != y.get(k)]; n = sum(1 for k in x if not theirs(k))
        ok("05 the finance app: %d answers equal for everybody else" % n, not d and n > 3000 and len(x) == len(y), d[:5])
        same = [u for u in LAB if strip_new(render(f1, NF, u)) == render(f0, OF, u)]
        ok("06 Sukhveer's and Ranjit's homes: the old page, but for the DTH card hidden in it", same == list(LAB) and all('"dth":false' in render(f1, NF, u) for u in LAB), same)
        h = {u: y["|%s|GET /finance/mine" % u] for u in ME}
        ok("07 their home opens (the old tiles before), whole", all(x["|%s|GET /finance/mine" % u][0] == 302 and h[u][0] == 200 and h[u][2] > 9000 for u in ME), {u: h[u][:1] + h[u][2:3] for u in ME})
        pg = {u: render(f1, NF, u) for u in ME}; pv = render(f1, NF, "sandeep", True)
        ok("08 the page: DTH work only -- the DTH lab and their pending page (Subah ki list held); the NK lab card, Scan Purchase, Forms and the way to the old tiles gone; nothing left to fill",
           all('"places":false,"subah":false,"report":false,"offtime":false,"dth":true' in pg[u] and 'href="/finance/lab/dth"' in pg[u] and 'href="/finance/lab/pending"' in pg[u]
               and "$('nkc').hidden=true" in pg[u] and "$('scan').hidden=true" in pg[u] and "$('forms').hidden=true" in pg[u] and not re.search(r"__[A-Z]+__", pg[u]) and "/portal?tiles=1" not in pg[u] for u in ME) and all("/portal?tiles=1" in render(f1, NF, u) for u in LAB)
           and ">Sandeep <" in pg["sandeep"] and ">Surendra <" in pg["surendra"] and "Preview of Sandeep" in pv, [u for u in ME if '"dth":true' not in pg[u]])
        L = lambda t, u, p: t["|%s|GET %s" % (u, p)][2]
        ok("09 the way home on the lab pages they open, as Ranjit has it", all(L(y, u, p) > L(x, u, p) + 400 for u in ME for p in ("/finance/aaj", "/finance/lab/r"))
           and all(L(y, u, "/finance/aaj") == L(y, "ranjit", "/finance/aaj") for u in ME), [(u, L(x, u, "/finance/aaj"), L(y, u, "/finance/aaj")) for u in ME])
        ok("10 the owner's ?as=sandeep shows his home; nobody else may ask for it", y["|manoj|GET /finance/mine?as=sandeep"][0] == 200 and y["|shivani|GET /finance/mine?as=sandeep"] == x["|shivani|GET /finance/mine?as=sandeep"])
        src = open(NF, encoding="utf-8").read()
        s1, t1 = '    "sandeep": dict(module="staff_home"', '    "sandeepx": dict(module="staff_home"'
        if src.count(s1) == 1:
            m = T + "/m1.py"; open(m, "w", encoding="utf-8").write(src.replace(s1, t1)); v, _ = F.run(f1, m, r, r + "/m.json")
            ok("11 control: Sandeep's row out of the frame -> seen", v["|sandeep|GET /finance/mine"][0] != 200)
        else:
            ok("11 control: the row is not there", False)
        st = open(f1 + "/staff_home.py", encoding="utf-8").read(); s2 = '"offtime": False, "dth": True},\n    "surendra"'
        if st.count(s2) == 1:
            f2 = T + "/f2"; shutil.copytree(f1, f2); open(f2 + "/staff_home.py", "w", encoding="utf-8").write(st.replace(s2, '"offtime": False},\n    "surendra"'))
            ok("12 control: Sandeep's DTH flag lost -> seen", '"dth":true' not in render(f2, NF, "sandeep") and '"dth":true' in render(f2, NF, "surendra"))
        else:
            ok("12 control: the flag is not there", False)
    except Exception as ex:                                         # noqa: BLE001
        import traceback; ok("the walk ran", False, repr(ex) + traceback.format_exc()[-400:])
    finally:
        shutil.rmtree(T, ignore_errors=True)
    print("RESULT S1566 %d/12" % sum(R))


if __name__ == "__main__":
    walk(*[os.path.abspath(x) for x in sys.argv[1:8]])
