#!/usr/bin/env python3
"""walk_s1421.py <old dir> <new dir> <live finance dir> <live portal dir> <live register dir> <wa dir> -- old / new hold home_frame.py, calls_staff.py,
callback_clock.py, bhawna_home.py, reception_home.py; every other file is the live one, copied. Made-up sign-ins, patients (5xxxxxxxxx) and stores, a frozen
clock. Everybody but Alisha: every answer of the portal, the register and the finance app the same, byte for byte. 'RESULT S1421 n/18'."""
import datetime as dt, importlib.util, json, os, re, shutil, sqlite3, subprocess, sys, tempfile
sys.dont_write_bytecode = True
K = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, K)
import walk_s1401 as F, walk_s1402 as P, walk_s1405 as W
ME = "alisha"; D = dt.datetime

SLIP = '''import datetime as dt
MODE = {"x": 1}
def xray_pending(con):
    if not MODE["x"]: raise RuntimeError("no list")
    return [dict(day="2026-12-16", st="wait"), dict(day="2026-12-16", st="late"), dict(day="2026-12-16", st="mailed"), dict(day="2026-12-14", st="nomail")]
def blood_pending(con): return [dict(st="wait"), dict(st="later"), dict(st="late")], [], []
def pending_counts(con): return dict(blood=2, xray=3)
'''

def eve_dump(code, root, out):
    """Her evening and her taps, through the homes' own door."""
    app, who = F.app_of(code, root); import bhawna_home as B, reception_home as H, slip_log as S
    c = sqlite3.connect(root + "/f.db"); c.execute("CREATE TABLE docterz_export(kind,business_date)"); c.execute("INSERT INTO docterz_export VALUES('consultation','2026-12-16'),('followup','2026-12-15')"); c.commit(); c.close()
    cl = app.test_client(); r = {}; U = "/finance/mine/api"
    def at(h, m, day=16): B._now = lambda: D(2026, 12, day, h, m)
    def get(u=ME, q=""): who["u"] = u; return (cl.get(U + q).get_json(silent=True) or {}).get("evening", "-")
    def post(k, u=ME, q="", raw=None): who["u"] = u; x = cl.post(U + q, json={"tick": k}) if raw is None else cl.post(U, data=raw); return [x.status_code, (x.get_json(silent=True) or {}).get("ok")]
    def rows():
        c = sqlite3.connect(root + "/f.db")
        try: return c.execute("SELECT day,login,key,at FROM home_tick ORDER BY at,key").fetchall()
        except sqlite3.OperationalError: return None
        finally: c.close()
    at(16, 59); r["day"] = get(); r["early"] = post("tubes"); r["no_table"] = rows() is None
    at(17, 0); r["shaam"] = get(); r["tap"] = post("tubes"); at(17, 40); r["again"] = post("tubes"); r["tap2"] = post("charge"); r["after"] = get()
    r["bad"] = [post("salary"), post("tubes", "shivani"), post("tubes", "shavez"), post("tubes", "sukhveer"), post("tubes", "manoj", "?as=" + ME), post("tubes", ""), post("", raw="tick=tubes")]
    at(20, 0); r["night"] = get(); r["stmt"] = post("stmt"); r["owner"] = get("manoj", "?as=" + ME); r["shivani"] = get("shivani"); r["rows"] = rows()
    S.MODE["x"] = 0; r["nox"] = get(); S.MODE["x"] = 1
    at(11, 59, 20); r["sun_day"] = get(); at(12, 0, 20); r["sun"] = get(); at(13, 30, 20); r["sun_night"] = get()
    at(17, 0, 17); r["next_day"] = get(); r["page"] = H.page(ME); r["sh"] = H.page("shivani")
    json.dump(r, open(out, "w"))

def sub(args, env, out):
    if os.path.exists(out): os.remove(out)
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__)] + args, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", TZ="Asia/Kolkata", PYTHONHASHSEED="0", **env), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if p.returncode or not os.path.exists(out): raise RuntimeError(p.stdout.decode()[-500:])
    return json.load(open(out))

def line_dump(code, root, out):
    import fixture_s1400 as fx, walk_s948 as Z
    Z.CODE = code; sys.path.insert(0, code); app, cc = Z.build_app(root, root + "/console.db", root + "/inbox.db", fx.NOW)[:2]
    was = cc._CFG; cc._CFG = lambda k, d="": root + "/finance.db" if k == "FINANCE_DB_PATH" else was(k, d); cc._H["spam_phones"] = lambda: []
    x = app.test_client().get("/portal/console/staff/api/line", headers={"X-Test-User": ME, "X-Test-Role": "staff"}).get_json(silent=True)
    con = cc._H["console_conn"](); fu = cc.followup_list(con, cc.now_ist(None), fin_db=root + "/finance.db", inbox_path=root + "/inbox.db")
    json.dump([x, {b[0]: [sum(1 for z in b[3] if z.get("reached_today")), b[6 - 1] * 0 + sum(1 for z in b[3] if z.get("line_today")), len(b[3])] for b in fu["bands"]}], open(out, "w"))

def walk(old, new, fin, por, reg, wa):
    R = []; T = tempfile.mkdtemp(prefix="s1421w_"); os.environ["S1400_WA_DIR"] = wa
    def ok(n, c, why=""):
        R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:500]))
    try:
        # ---- the portal and the register
        for d, s in (("po", old), ("pn", new)):
            os.makedirs(T + "/" + d); shutil.copy(por + "/portal.py", T + "/" + d); shutil.copy(reg + "/staff_register.py", T + "/" + d); shutil.copy(s + "/home_frame.py", T + "/" + d)
        r = T + "/r"; os.makedirs(r); shutil.copy(por + "/tile_grants.json", r)
        OF, NF = T + "/po/home_frame.py", T + "/pn/home_frame.py"; src = open(NF, encoding="utf-8").read(); who = lambda k: k.split("|")[1]
        A = {a: P.run(a, T + "/po", r, OF)[0] for a in ("portal", "staff_register")}; B = {a: P.run(a, T + "/pn", r, NF)[0] for a in A}
        for i, a in enumerate(A):
            n = sum(1 for k in A[a] if who(k) != ME); d = [k for k in A[a] if who(k) != ME and A[a][k] != B[a].get(k)]
            ok("0%d the %s: %d answers equal for everybody else, Shivani too" % (i + 1, a, n), not d and n > 700, d[:5])
        a, b, g, g0 = A["portal"], B["portal"], B["staff_register"], A["staff_register"]; hd = lambda x: dict(map(tuple, x[1])); u = "|%s|" % ME
        ok("03 her /portal opens her home; the old tiles one tap away, with the line back", a[u + "GET /portal"][0] == 200 and b[u + "GET /portal"][0] == 302 and hd(b[u + "GET /portal"])["Location"] == "/finance/mine" and b[u + "GET /portal?tiles=1"][0] == 200)
        ok("04 the way back on her pages in the portal and the register, none on the sign-in pages", b[u + "GET /portal/zz/html"][2] > a[u + "GET /portal/zz/html"][2] + 800 and g[u + "GET /register/zz/html"][2] > g0[u + "GET /register/zz/html"][2] + 800
           and b[u + "GET /portal/login"] == a[u + "GET /portal/login"] and g[u + "GET /register/login"] == g0[u + "GET /register/login"])
        o = "S1421|%s|" % ME; ok("05 her switch off: the portal and the register as they were", not [k for k in a if k.startswith(o) and a[k] != b[k]] and not [k for k in g if k.startswith(o) and g[k] != g0[k]])
        # ---- the finance app
        fo, fn = T + "/fo", T + "/fn"; r = T + "/f"; os.makedirs(r); F.make(r); open(r + "/stub/slip_log.py", "w").write(SLIP)
        for d, s in ((fo, old), (fn, new)):
            os.makedirs(d)
            for f in ("staff_home.py", "shavez_home.py", "home_foot.py"): shutil.copy(fin + "/" + f, d)
            for f in ("bhawna_home.py", "reception_home.py"): shutil.copy(s + "/" + f, d)
        x, _ = F.run(fo, OF, r, r + "/a.json"); y, _ = F.run(fn, NF, r, r + "/b.json"); HP = ("/finance/mine", "/finance/mine/api")
        def mine(k):                                                # her own answers; Shivani's home page and its counts carry the page's version (13 looks at them)
            z = k.split("|"); p = z[2].split(" ", 1)[-1].split("?")[0]
            return z[1] == ME or (p in HP and (z[1] == "shivani" or (z[1] == "manoj" and z[2].split("=")[-1] in (ME, "shivani"))))
        d = [k for k in x if not mine(k) and x[k] != y.get(k)]; n = sum(1 for k in x if not mine(k))
        ok("06 the finance app: %d answers equal for everybody else" % n, not d and n > 3000 and len(x) == len(y), d[:5])
        h = y[u + "GET /finance/mine"]; q = y["|manoj|GET /finance/mine?as=" + ME]
        ok("07 her home opens, full; the owner's ?as= the same page with his preview line; nobody else can ask for it", x[u + "GET /finance/mine"][0] == 302 and h[0] == 200 and h[2] > 20000 and q[0] == 200 and q[2] != h[2], (h[:1], q[:1]))
        ok("08 the way back on the pages she opens, once; not on her home; her switch off: as they were", all(y[u + "GET " + p][2] > x[u + "GET " + p][2] + 800 for p in ("/finance/slips", "/finance/slips/pending", "/finance/lab/r", "/finance/stockmatch", "/finance/petty", "/finance/returns/desk"))
           and not [k for k in x if k.startswith(o) and "/finance/mine" not in k and "GET-again /finance/stockmatch" not in k and x[k] != y[k]] and y[o + "GET /finance/mine"][0] == 302)
        # ---- her evening
        code = T + "/fa"; shutil.copytree(fn, code); e = sub(["eve", code, r, r + "/e.json"], dict(HOME_FRAME=NF, CONSOLE_ATT_DIR=r + "/att"), r + "/e.json")
        s = e["shaam"]
        ok("09 till 5 pm nothing of the evening; from 5 pm the X-rays of the morning and before, the blood reports; from 8 pm the closing", e["day"] == {"phase": "day"} and s == {"phase": "shaam", "ticks": {}, "xray": {"today": 2, "older": 1}, "blood": 2}
           and e["night"]["phase"] == "night" and e["night"]["docterz"] == {"consultation": True, "followup": False} and e["nox"]["xray"] is None and e["nox"]["blood"] == 2, (e["day"], s, e["night"], e["nox"]))
        ok("10 Sunday: the evening from 12:00, the closing from 1:30, no Docterz report; the next day starts clean", e["sun_day"] == {"phase": "day"} and e["sun"]["phase"] == "shaam" and e["sun_night"]["phase"] == "night" and "docterz" not in e["sun_night"] and e["next_day"]["ticks"] == {}, (e["sun"], e["sun_night"]))
        ok("11 a tap is kept once with its time, only hers, only from 5 pm; never from the owner's preview or another login", e["early"] == [200, False] and e["no_table"] and e["tap"] == e["again"] == e["tap2"] == e["stmt"] == [200, True] and e["after"]["ticks"] == {"tubes": "17:00", "charge": "17:40"}
           and e["bad"] == [[200, False], [200, False], [403, False], [403, False], [403, False], [403, False], [403, False]] and len(e["rows"]) == 3 and {z[1] for z in e["rows"]} == {ME} and e["owner"]["ticks"] == e["night"]["ticks"] | {"stmt": "20:00"}, (e["early"], e["bad"], e["rows"]))
        pg = e["page"]; hr = set(re.findall(r'href="(/[^"#?]*)', pg)); own = [z for z in hr if z.startswith(("/finance/approvals", "/finance/console", "/portal/console/staff/api", "/finance/darpan", "/portal/admin", "/finance/reports/aaj"))]
        ok("12 her page: nothing left to fill, no page that is not hers, no word of handing in the phones", "var EV=1;" in pg and not re.search(r"__[A-Z]+__", pg) and not own and len(hr) >= 25 and "Aur 7 page" in pg and "jama" not in pg.lower() and "Mobile phone charge karein" in pg, own)
        sh = e["sh"]; ok("13 Shivani: no evening, her page without Alisha's parts, her links as before", e["shivani"] == "-" and "var EV=0;" in sh and "var EV=1;" not in sh and "Aur 8 page" in sh
           and sorted(re.findall(r'href="([^"]*)', sh)) == sorted(re.findall(r'href="([^"]*)', page_of(old, fin, OF, r))))
        # ---- who calls whom
        r = T + "/c"; os.makedirs(r); W.build(r); O, N, L = W.run(por, old + "/calls_staff.py", r, wa), W.run(por, new + "/calls_staff.py", r, wa), W.run(por, new + "/calls_staff.py", r, wa, "late")
        U = ("shivani", "alisha", "shavez", "reception"); G = {z: N["groups " + z] for z in U}; ks = lambda z: [x["k"] for x in G[z] if x["k"] not in ("miss", "missed", "mnew", "mold", "back", "sent", "doc")]; gr = lambda z, k: next((x for x in G[z] if x["k"] == k), None)
        bands = lambda x: {w["band"] for _h, v in x["subs"] for w in v}; op = lambda z: {k for k in ("today", "grace", "overdue", "lapsed") if gr(z, k)}
        ok("14 who calls whom: Shivani and the reception mobile today and grace; Alisha grace, then overdue; Shavez lapsed; the others' folded with the caller's name", op("shivani") == op("reception") == {"today", "grace"} and op(ME) == {"grace", "overdue"} and op("shavez") == {"lapsed"}
           and all(bands(gr(z, k)) == {k} for z in U for k in op(z)) and [x["k"] for x in G[ME]].index("grace") < [x["k"] for x in G[ME]].index("overdue") and not gr(ME, "grace").get("fold") and gr(ME, "near")["hint"] == "Shivani" and gr(ME, "low")["hint"] == "Shavez"
           and gr("shavez", "odue")["hint"] == gr("shivani", "odue")["hint"] == "Alisha" and gr("shivani", "low")["hint"] == "Shavez", {z: [(x["k"], x["n"]) for x in G[z]] for z in U})
        dues = lambda n_: [[w["due"] for w in v if not w.get("tries")] for z in U for x in n_["groups " + z] for _h, v in x["subs"] if any(w["kind"] == "fu" for w in v)]
        ok("15 the newest first in every group, every row of every login once, morning and evening (the old page: the oldest first)", all(v == sorted(v, reverse=True) for v in dues(N) + dues(L)) and any(v != sorted(v, reverse=True) for v in dues(O)) and all(W.good(n_, z) for n_ in (N, L) for z in U)
           and all(O["api " + z][1]["tabs"] == N["api " + z][1]["tabs"] for z in U), [z for z in U if not W.good(N, z)])
        cd = T + "/cn"; shutil.copytree(por, cd, ignore=lambda _d, fs: [f for f in fs if not f.endswith(".py")]); shutil.copy(new + "/calls_staff.py", cd)
        ln, pgf = sub(["line", cd, r, r + "/l.json"], dict(RING_PORTAL_DIR=r, FINANCE_DB=r + "/finance.db", FINANCE_DIR=r), r + "/l.json"); v = lambda k: [ln[k]["reached"], ln[k]["called"], ln[k]["due"]]
        ok("16 the line on her home: grace %s, overdue %s = the owner's own Call Console" % (v("grace"), v("overdue")), v("grace") == pgf["grace"] and v("overdue") == pgf["overdue"] and v("lapsed") == pgf["lapsed"] and pgf["overdue"][2] > 0, (ln, pgf))
        def clock(f):
            s = importlib.util.spec_from_file_location("cb", f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); m.cfg = lambda k, d_="": d_; return m
        sp = clock(new + "/callback_clock.py").s1421_split; row = lambda b_, n_, k="fu": dict(kind=k, band=b_, name=n_); Z = [row("today", "a"), row("grace", "b"), row("overdue", "c"), row("lapsed", "d"), row("", "e", "missed")]
        t = lambda w: {z["name"]: list(l) for l, zs in sp(Z, w) for z in zs}; al = ["shivani", "alisha", "reception"]
        ok("17 'Call again due': overdue rings Alisha, lapsed Shavez, grace Shivani and after her Alisha; today's and a missed caller everyone, as before", t(al) == dict(a=al, b=["shivani", "reception"], c=["alisha", "reception"], d=["shavez"], e=al) and t(["alisha", "reception"])["b"] == ["alisha", "reception"]
           and t(["shivani", "reception"])["c"] == ["shivani", "reception"] and sum(len(zs) for _l, zs in sp(Z, al)) == 5, t(al))
        m1 = src.replace('    "alisha": dict(module="reception_home", off="S1421"', '    "alishaa": dict(module="reception_home", off="S1421"'); f = T + "/m1.py"; open(f, "w", encoding="utf-8").write(m1); m, _ = F.run(fn, f, T + "/f", T + "/f/m.json", "")
        cs = open(new + "/calls_staff.py", encoding="utf-8").read(); m2 = cs.replace('key=lambda r: r.get("due") or "", reverse=True)', 'key=lambda r: r.get("due") or "")'); q2 = W.run(por, (m2,), r, wa)
        ok("18 controls: her row taken out of the frame, the oldest first again -> both seen", m1 != src and m2 != cs and m[u + "GET /finance/mine"][0] == 302 and any(v_ != sorted(v_, reverse=True) for v_ in dues(q2)))
    except Exception as ex:                                         # noqa: BLE001
        import traceback; ok("the walk ran", False, repr(ex) + traceback.format_exc()[-300:])
    finally:
        shutil.rmtree(T, ignore_errors=True)
    print("RESULT S1421 %d/18" % sum(R))

def page_of(old, fin, frame, r):
    """Shivani's page out of the old file."""
    d = tempfile.mkdtemp(dir=r)
    for f in ("staff_home.py", "shavez_home.py", "home_foot.py"): shutil.copy(fin + "/" + f, d)
    for f in ("bhawna_home.py", "reception_home.py"): shutil.copy(old + "/" + f, d)
    c = "import sys; sys.path.insert(0, %r); sys.path.insert(0, %r); import bhawna_home, reception_home as H; sys.stdout.write(H.page('shivani'))" % (r + "/stub", d)
    return subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", c], env=dict(os.environ, HOME_FRAME=frame), stdout=subprocess.PIPE).stdout.decode()

if __name__ == "__main__":
    if sys.argv[1] == "eve": eve_dump(*sys.argv[2:5])
    elif sys.argv[1] == "line": line_dump(*sys.argv[2:5])
    else: walk(*[os.path.abspath(z) for z in sys.argv[1:7]])
