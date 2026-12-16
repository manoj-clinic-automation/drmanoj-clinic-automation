#!/usr/bin/env python3
"""walk_s1403.py <old dir> <new dir> <live finance dir> <live portal dir> <live register dir> <wa dir> -- old / new hold home_frame.py, calls_staff.py,
portal_push.py (new also reception_home.py); every other file is the live one, copied. Made-up sign-ins, made-up calls (numbers 5xxxxxxxxx that belong to
nobody), no live store. Everybody but Shivani: every answer of the portal, the register and the finance app the same, byte for byte. 'RESULT S1403 n/18'."""
import datetime as dt, json, os, re, shutil, sqlite3, subprocess, sys, tempfile
sys.dont_write_bytecode = True
K = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, K)
import walk_s1400 as C, walk_s1401 as F, walk_s1402 as P
ME = "shivani"; LINE = "/portal/console/staff/api/line"

def line_dump(code, root, out):
    """The staff console's line and lists, from the made-up stores."""
    import fixture_s1400 as fx, walk_s948 as W
    W.CODE = code; sys.path.insert(0, code)
    app, cc = W.build_app(root, root + "/console.db", root + "/inbox.db", fx.NOW)[:2]
    was = cc._CFG; miss = {}; cc._CFG = lambda k, d="": miss.get(k) or (root + "/finance.db" if k == "FINANCE_DB_PATH" else was(k, d))
    cc._H["spam_phones"] = lambda: []
    os.environ["CALLS_FRESH_OFF"] = root + "/off"; import calls_fresh; calls_fresh.CALLS_DB, calls_fresh.OFF = root + "/calls.db", root + "/off"
    cl = app.test_client(); r = {}
    def get(k, u, user, role="staff"):
        x = cl.get(u, headers={"X-Test-User": user, "X-Test-Role": role}); r[k] = [x.status_code, x.get_json(silent=True), x.headers.get("Cache-Control"), len(x.get_data())]
    get("lists", "/portal/console/staff/api/lists", ME)
    get("page", "/portal/console/staff", ME)
    get("me", LINE, ME); get("her", LINE, "alisha"); get("other", LINE, "amir"); get("none", LINE, ""); get("owner", LINE + "?as=" + ME, "manoj", "doctor"); get("owner_bad", LINE + "?as=amir", "manoj", "doctor")
    import calls_staff as S
    if hasattr(S, "follow_line"):
        con = cc._H["console_conn"](); fu = cc.followup_list(con, cc.now_ist(None), fin_db=root + "/finance.db", inbox_path=root + "/inbox.db")
        r["page_says"] = [fu["today"], fu["fl"]["grace"]]
        n = [0]; w0 = cc.followup_list
        def count(*a, **k): n[0] += 1; return w0(*a, **k)
        cc.followup_list = count; get("again", LINE, ME); r["reads"] = n[0]
        S._LINE[1] = None; get("fresh", LINE, ME); r["reads2"] = n[0]
        cc.followup_list = lambda *a, **k: {"found": False, "bands": []}; S._LINE[1] = None; get("unread", LINE, ME)
        con.close()
    json.dump(r, open(out, "w"), default=str)

def lines(code, root, wa):
    out = root + "/l.json"
    if os.path.exists(out): os.remove(out)
    e = dict(os.environ, RING_PORTAL_DIR=root, FINANCE_DB=root + "/finance.db", FINANCE_DIR=root, S1400_WA_DIR=wa, PYTHONDONTWRITEBYTECODE="1", TZ="Asia/Kolkata", PYTHONHASHSEED="0")
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "line", code, root, out], env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if p.returncode or not os.path.exists(out): raise RuntimeError(p.stdout.decode()[-400:])
    return json.load(open(out))

def api_dump(code, root, out):
    """reception_home.api on made-up stores: her punch, the slips, the lab's home collections (the lab's own reader, opened read only)."""
    sys.path.insert(0, root + "/stub"); sys.path.insert(0, code); import bhawna_home as B, reception_home as H
    def db(): c = sqlite3.connect(root + "/f.db"); c.row_factory = sqlite3.Row; return c
    B._db = db; import lab_collect as L
    today = dt.date(2026, 12, 16); L.J.today = lambda: today.isoformat(); L.J.LAB_DB = root + "/lab.db"
    open(root + "/lab.db", "a").close(); c = L.J.con(root + "/lab.db")
    if not c.execute("SELECT 1 FROM sqlite_master WHERE name='lab_booking'").fetchone():
        c.execute("CREATE TABLE lab_booking (%s)" % ", ".join(L.W.BK_COLS))
    cols = [r[1] for r in c.execute("PRAGMA table_info(lab_booking)")]
    need = {r[1] for r in c.execute("PRAGMA table_info(lab_booking)") if r[3] and r[4] is None}
    for i, (day, slot, st) in enumerate([("2026-12-16", "home", "open"), ("2026-12-16", "home", "open"), ("2026-12-16", "lab", "open"), ("2026-12-16", "home", "done"), ("2026-12-14", "home", "open"), ("2026-12-17", "home", "open"), ("2026-11-01", "home", "open")]):
        v = {k: "" for k in need}; v.update(day=day, slot=slot, state=st); v.pop("id", None); v = {k: x for k, x in v.items() if k in cols}
        c.execute("INSERT INTO lab_booking (%s) VALUES (%s)" % (",".join(v), ",".join("?" * len(v))), list(v.values()))
    c.commit(); c.close(); import hashlib; h = lambda: hashlib.md5(open(root + "/lab.db", "rb").read()).hexdigest(); a = h()
    r = H.api(ME, today); r["_same"] = a == h(); L.J.LAB_DB = root + "/nothing.db"; r2 = H.api(ME, today); r["_no_lab"] = r2["home_collection"]; r["_made"] = os.path.exists(root + "/nothing.db")
    r["_page"] = H.page(ME); r["_prev"] = H.page(ME, True); json.dump(r, open(out, "w"))

def walk(old, new, fin, por, reg, wa):
    R = []; T = tempfile.mkdtemp(prefix="s1403w_")
    def ok(n, c, why=""):
        R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:300]))
    try:
        # ---- the portal and the register: the live files, the old frame against the new
        for d in ("po", "pn"): os.makedirs(T + "/" + d)
        for d, s in (("po", old), ("pn", new)):
            shutil.copy(por + "/portal.py", T + "/" + d); shutil.copy(reg + "/staff_register.py", T + "/" + d); shutil.copy(s + "/home_frame.py", T + "/" + d)
        r = T + "/r"; os.makedirs(r); shutil.copy(por + "/tile_grants.json", r)
        OF, NF = T + "/po/home_frame.py", T + "/pn/home_frame.py"; src = open(NF, encoding="utf-8").read()
        A = {a: P.run(a, T + "/po", r, OF)[0] for a in ("portal", "staff_register")}; B = {a: P.run(a, T + "/pn", r, NF)[0] for a in A}
        who = lambda k: k.split("|")[1]; oth = {a: [k for k in A[a] if who(k) != ME and A[a][k] != B[a].get(k)] for a in A}
        n = {a: sum(1 for k in A[a] if who(k) != ME) for a in A}
        ok("01 the portal: %d answers equal for everybody else" % n["portal"], not oth["portal"] and n["portal"] > 1000, oth["portal"][:5])
        ok("02 the staff register: %d answers equal for everybody else" % n["staff_register"], not oth["staff_register"] and n["staff_register"] > 700, oth["staff_register"][:5])
        a, b, g = A["portal"], B["portal"], B["staff_register"]; hd = lambda x: dict(map(tuple, x[1]))
        ok("03 her /portal opens her home; her old tiles stay one tap away, with the line back", a["|%s|GET /portal" % ME][0] == 200 and b["|%s|GET /portal" % ME][0] == 302 and hd(b["|%s|GET /portal" % ME])["Location"] == "/finance/mine"
           and b["|%s|GET /portal?tiles=1" % ME][0] == 200 and b["|%s|GET /portal?tiles=1" % ME][2] > a["|%s|GET /portal?tiles=1" % ME][2] + 300)
        bar = lambda d, u: d[u % ME][2]
        ok("04 the way back on her pages in the portal and the register, none on the sign-in pages", bar(b, "|%s|GET /portal/zz/html") > bar(a, "|%s|GET /portal/zz/html") + 800 and bar(g, "|%s|GET /register/zz/html") > 1000
           and b["|%s|GET /portal/login" % ME] == a["|%s|GET /portal/login" % ME] and g["|%s|GET /register/login" % ME] == A["staff_register"]["|%s|GET /register/login" % ME])
        ok("05 her switch off: the portal and the register as they were", not [k for k in a if k.startswith("S1403|%s|" % ME) and a[k] != b[k]] and not [k for k in g if k.startswith("S1403|%s|" % ME) and g[k] != A["staff_register"][k]])
        # ---- the finance app
        fo, fn = T + "/fo", T + "/fn"; r = T + "/f"; os.makedirs(r); F.make(r)
        for d in (fo, fn):
            os.makedirs(d)
            for f in ("bhawna_home.py", "staff_home.py", "shavez_home.py", "home_foot.py"): shutil.copy(fin + "/" + f, d)
        shutil.copy(new + "/reception_home.py", fn)
        x, _ = F.run(fo, OF, r, r + "/a.json"); y, _ = F.run(fn, NF, r, r + "/b.json")
        mine = lambda k: who(k) == ME or k.split("|")[1:] in [["manoj", "GET %s?as=%s" % (p, ME)] for p in ("/finance/mine", "/finance/mine/api")]
        d = [k for k in x if not mine(k) and x[k] != y.get(k)]; n = sum(1 for k in x if not mine(k))
        ok("06 the finance app: %d answers equal for everybody else" % n, not d and n > 3000 and len(x) == len(y), d[:5])
        h = y["|%s|GET /finance/mine" % ME]; o = y["|manoj|GET /finance/mine?as=%s" % ME]
        ok("07 her home opens at /finance/mine, full; the owner's ?as= shows the same page with his preview line; nobody else can ask for it", h[0] == 200 and h[2] > 20000 and o[0] == 200 and o[2] != h[2] and
           all(y["|%s|GET /finance/mine?as=%s" % (u, ME)] == y["|%s|GET /finance/mine" % u] for u in ("alisha", "shavez", "darpan")))
        ok("08 the way back on every finance page she opens, once, also on the two file pages; not on her home, not in the cash card", all(y["|%s|GET %s" % (ME, p)][2] > x["|%s|GET %s" % (ME, p)][2] + 800 for p in
           ("/finance/slips", "/finance/lab/r", "/finance/stockmatch", "/finance/stockmatch/count", "/finance/petty", "/finance/returns/desk")) and y["|%s|GET /finance/darpan/kal/card" % ME] == x["|%s|GET /finance/darpan/kal/card" % ME])
        ok("09 her switch off: the old tiles, the finance pages as they were", y["S1403|%s|GET /finance/mine" % ME][0] == 302 and not [k for k in x if k.startswith("S1403|%s|" % ME) and "/finance/mine" not in k and "GET-again /finance/stockmatch" not in k and x[k] != y[k]], [y["S1403|%s|GET /finance/mine" % ME][0], [k for k in x if k.startswith("S1403|%s|" % ME) and x[k] != y[k]]])
        for i, (nm, s, t) in enumerate((("her row in the table gone", '    "shivani": dict(module="reception_home"', '    "shivanii": dict(module="reception_home"'), ("her page given to Alisha", '    "shivani": dict(module="reception_home"', '    "alisha": dict(module="reception_home"'))):
            f = T + "/m%d.py" % i; open(f, "w", encoding="utf-8").write(src.replace(s, t)); m, _ = F.run(fn, f, r, r + "/m.json", "")
            ok("%d control: %s -> seen" % (10 + i, nm), src.count(s) == 1 and any(m[k] != y[k] for k in m), "NOT seen")
        out = r + "/api.json"; code = T + "/fa"; shutil.copytree(fn, code)
        for f in os.listdir(fin):
            if f.startswith("lab_") and f.endswith(".py"): shutil.copy(fin + "/" + f, code)
        e = dict(os.environ, HOME_FRAME=NF, CONSOLE_ATT_DIR=r + "/att", PYTHONDONTWRITEBYTECODE="1", TZ="Asia/Kolkata")
        p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "api", code, r, out], env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        q = json.load(open(out)) if not p.returncode else {"_why": p.stdout.decode()[-300:]}
        ok("12 her counts: two OPD and one X-ray slip, two home collections today and one late; the lab's store not written, and absent = not shown", q.get("home_collection") == {"today": 2, "older": 1} and (q.get("counts") or {}).get("slips") == {"opd": 2, "xp": 1}
           and q["_same"] and q["_no_lab"] is None and not q["_made"] and q["yesterday"] == "2026-12-15", {k: v for k, v in q.items() if k not in ("_page", "_prev")})
        pg = q.get("_page", ""); hr = set(re.findall(r'href="(/[^"#?]*)', pg))
        own = [z for z in hr if z.startswith(("/finance/approvals", "/finance/console", "/portal/console/staff/api", "/finance/darpan", "/portal/admin"))]
        ok("13 the page: no word left to fill, no owner's page on it, %d doors, its version" % len(hr), pg and not re.search(r"__[A-Z]+__", pg) and not own and len(hr) >= 25 and "S1403" in pg and "Yeh sirf preview hai" in q["_prev"], own)
        # ---- the follow-up line
        r = T + "/c"; os.makedirs(r); os.environ["S1400_WA_DIR"] = wa; C.build(r); open(r + "/finance_patient_match.py", "w").write("import hashlib\ndef salt(): return 'salt'\ndef fingerprint(m,s): return hashlib.sha256(('%s|%s'%(s,m)).encode()).hexdigest()[:32]\n")
        for d, s in (("co", old), ("cn", new)):
            shutil.copytree(por, T + "/" + d, ignore=lambda _d, fs: [f for f in fs if not f.endswith(".py")]); shutil.copy(s + "/calls_staff.py", T + "/" + d); shutil.copy(s + "/portal_push.py", T + "/" + d)
        u, v = lines(T + "/co", r, wa), lines(T + "/cn", r, wa)
        ok("14 her Call Console and its lists unchanged (%d and %d bytes)" % (v["page"][3], v["lists"][3]), u["lists"][1:] == v["lists"][1:] and u["page"] == v["page"] and v["lists"][0] == 200 and v["page"][3] > 5000)
        t, gr = v["page_says"]; m = v["me"][1] or {}
        ok("15 the line says what the owner's page says: today %s/%s/%s, grace %s/%s/%s" % (t["reached"], t["called"], t["due"], gr["rt"], gr["ct"], gr["n"]), v["me"][0] == 200 and m["today"] == {"reached": t["reached"], "called": t["called"], "due": t["due"]}
           and m["grace"] == {"reached": gr["rt"], "called": gr["ct"], "due": gr["n"]} and gr["n"] > 0 and re.match(r"^\d\d:\d\d$", m["at"]) and v["me"][2] == "no-store", m)
        ok("16 who may ask: her, Alisha, the owner with ?as=; nobody else (%s %s %s)" % (v["other"][0], v["none"][0], v["owner_bad"][0]), v["her"][0] == 200 and v["owner"][0] == 200 and v["other"][0] == 403 and v["none"][0] in (302, 401, 403) and v["owner_bad"][0] == 404)
        ok("17 kept one minute; a list that cannot be read is said so, never zeros", v["reads"] == 0 and v["reads2"] == 1 and v["unread"][0] == 503 and v["unread"][1] == {"ok": False}, [v["reads"], v["reads2"], v["unread"]])
        o, w = (open(z + "/portal_push.py", encoding="utf-8").read() for z in (old, new)); L1, L2 = o.split("\n"), w.split("\n")
        add = [l for l in L2 if l not in L1]; gone = [l for l in L1 if l not in L2]
        ok("18 the phone alert: two lines of the bar's script touched, the lab's words the same", len(add) == 2 and len(gone) == 1 and "st.lab||st.agent" in add[0] and "S1403" in add[1] and "pushCard" in add[1], [len(add), len(gone)])
    except Exception as ex:                                         # noqa: BLE001
        ok("the walk ran", False, repr(ex))
    finally:
        shutil.rmtree(T, ignore_errors=True)
    print("RESULT S1403 %d/18" % sum(R))

if __name__ == "__main__":
    if sys.argv[1] == "line": line_dump(*sys.argv[2:5])
    elif sys.argv[1] == "api": api_dump(*sys.argv[2:5])
    else: walk(*[os.path.abspath(x) for x in sys.argv[1:7]])
