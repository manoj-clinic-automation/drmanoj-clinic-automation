#!/usr/bin/env python3
"""walk_s1401.py <old finance dir> <new finance dir> <home_frame.py> -- the four homes' files as they were against the files on the common frame: the
same made-up finance app, the same logins, the same pages; every status, header and byte compared. No real store, no patient. 'RESULT S1401 n/16'."""
import hashlib, json, os, shutil, subprocess, sys, tempfile
sys.dont_write_bytecode = True
LOGINS = ("bhawna", "sukhveer", "ranjit", "shavez", "darpan", "manoj", "alisha", "shivani", "sandeep", "surendra", "")   # S1566: + the DTH lab's two
OFFS = ("", "S1321", "S1332", "S1353", "S1369_BAR", "S1403", "S1421", "S1476")
PAGES = ["/finance/lab/r", "/finance/lab/desk", "/finance/slips/pending", "/finance/slips", "/finance/aaj", "/finance/petty", "/finance/physio/book",
         "/finance/darpan/kal", "/finance/darpan/kal/card", "/finance/returns/desk", "/finance/returns/desk/", "/finance/stockmatch", "/finance/stockmatch/count",
         "/finance/mine/att", "/finance/own/portalhome", "/finance/lab/portalhome", "/finance/lab/hasbar", "/finance/lab/nobody", "/finance/lab/json", "/finance/lab/404",
         "/finance/lab/stream", "/finance/lab/upper", "/finance/lab/file", "/finance/title", "/finance/empty", "/other/page", "/finance/checks/api/bar", "/finance/mine",
         "/finance/mine/api", "/finance/mine/x"]
AS = ["shavez", "sukhveer", "ranjit", "bhawna", "shivani", "alisha", "darpan", "sandeep", "%3Cb%3Ex", "", "SHAVEZ"]

def app_of(code, root):
    sys.path.insert(0, root + "/stub"); sys.path.insert(0, code)
    import datetime as dt, sqlite3
    from flask import Flask, Response, jsonify, make_response, request, send_file
    app = Flask("w"); who = {"u": ""}
    def db():
        c = sqlite3.connect(root + "/f.db"); c.row_factory = sqlite3.Row; return c
    app.after_request(lambda r: (r.set_data(r.get_data(as_text=True).replace("</body>", "<!--early--></body>")), r)[1] if r.mimetype == "text/html" and not r.direct_passthrough and not r.is_streamed else r)
    import bhawna_home as B
    B.init(app, db, None, lambda: {"user": who["u"]} if who["u"] else None)
    app.after_request(lambda r: (r.set_data(r.get_data(as_text=True).replace("</body>", "<!--late--></body>")), r)[1] if r.mimetype == "text/html" and not r.direct_passthrough and not r.is_streamed else r)
    NOW = dt.datetime(2026, 12, 16, 10, 5); B._now = lambda: NOW
    import staff_home as S
    S._now = lambda: NOW
    try: import shavez_home as H                                    # his old file read the clock itself
    except Exception: H = None
    if hasattr(H, "dt"): H.dt = type("D", (), {"datetime": type("T", (), {"now": staticmethod(lambda: NOW)})})
    P = "<!doctype html><html><head><title>%s</title></head><body class='a'>page %s</body></html>"
    def any_(p=""):
        p = "/" + p
        if p.startswith("/finance/stockmatch") or p == "/finance/lab/file": return send_file(root + "/page.html", conditional=True, max_age=60)
        if p == "/finance/checks/api/bar": return jsonify(ok=True, open=7, bar=True)
        if p.endswith("portalhome"): return P % ("x", "<a>Portal Home</a>")
        if p.endswith("hasbar"): return P % ("x", "<i id=s1321bar></i>")
        if p.endswith("nobody"): return "<p>no such tag</p>"
        if p.endswith("json"): return jsonify(a=1)
        if p.endswith("404"): return make_response(P % ("x", "404"), 404)
        if p.endswith("stream"): return Response((x for x in (P % ("x", "s"))), mimetype="text/html")
        if p.endswith("upper"): return "<HTML><TITLE>Up</TITLE><BODY ID=q>UP</BODY></HTML>"
        if p.endswith("empty"): return ""
        if p.endswith("title"): return P % ("  Bills &amp; \n vendor's <b>\"payments\"</b> " + "long " * 20, "t")
        return P % ("T " + p, p)
    app.add_url_rule("/<path:p>", "any", any_, methods=["GET", "POST"])
    return app, who

def dump(code, root, out, offs):
    app, who = app_of(code, root); cl = app.test_client(); res = {}
    def put(k, r):
        h = sorted((a, b) for a, b in r.headers if a not in ("Date", "Expires")); b = r.get_data(); res[k] = [r.status_code, h, len(b), hashlib.md5(b).hexdigest()]
    for o in offs.split(","):
        for n in OFFS[1:]: os.environ[n + "_OFF"] = root + "/off_" + n
        for n in OFFS[1:]:
            if os.path.exists(root + "/off_" + n): os.remove(root + "/off_" + n)
        if o: open(root + "/off_" + o, "w").close()
        for m in ("staff_home", "bhawna_home"):                     # the old files took their switches' paths at import
            M = sys.modules[m]
            for a, n in (("OFF_FILE", "S1321" if m == "bhawna_home" else "S1332"), ("OFF_S1353", "S1353"), ("OFF_BAR", "S1369_BAR")):
                if hasattr(M, a): setattr(M, a, root + "/off_" + n)
        for u in LOGINS:
            who["u"] = u
            for p in PAGES:
                r = cl.get(p); put("%s|%s|GET %s" % (o, u, p), r); tag = r.headers.get("ETag") or '"x"'
                put("%s|%s|GET-again %s" % (o, u, p), cl.get(p, headers={"If-None-Match": tag, "If-Modified-Since": "Wed, 16 Dec 2099 00:00:00 GMT"}))
            for p in ("/finance/lab/r", "/finance/petty", "/finance/checks/api/bar"): put("%s|%s|POST %s" % (o, u, p), cl.post(p))
            put("%s|%s|HEAD" % (o, u), cl.head("/finance/lab/r"))
            for a in AS:
                for p in ("/finance/mine", "/finance/mine/api", "/finance/lab/r"): put("%s|%s|GET %s?as=%s" % (o, u, p, a), cl.get(p + "?as=" + a))
    json.dump(res, open(out, "w"))

def make(root):
    import sqlite3
    os.makedirs(root + "/stub"); os.makedirs(root + "/att")
    open(root + "/page.html", "w").write("<!doctype html><html><head><title>Stock milaan</title></head><body>file page</body></html>"); os.utime(root + "/page.html", (1.79e9, 1.79e9))
    open(root + "/stub/petty_book.py", "w").write("def figures(con): return {'hand_p': 12345}\n")
    open(root + "/att/att_core.py", "w").write("import datetime as d\ndef r(n,h,m,l=0): return dict(name=n, first=d.datetime(2026,12,16,h,m), late=bool(l), late_min=l)\n"
        "def compute_day(t): return dict(present=[r('Shavez Alpha',9,40,40), r('Ranjeet Beta',9,16), r('Made Up',8,1), r('Made Two',8,3)], absent=[dict(name='Sukhveer Gamma')])\n")
    c = sqlite3.connect(root + "/f.db")
    c.executescript("CREATE TABLE petty_entry(entry_date,at,void_at); INSERT INTO petty_entry VALUES('2026-12-15','2026-12-15 19:00','');"
        "CREATE TABLE darpan_kal_day(business_date,handed_p,unit,handed_to,received_at); INSERT INTO darpan_kal_day VALUES('2026-12-14',500000,'medical','dr_bhawna',''),('2026-12-15',700000,'medical','dr_manoj','');"
        "CREATE TABLE slip(series,day,state); INSERT INTO slip VALUES('opd','2026-12-16','ok'),('opd','2026-12-16','ok'),('xp','2026-12-16','ok');"
        "CREATE TABLE online_booking(appt_at); CREATE TABLE physio_session(day,voided_at); INSERT INTO physio_session VALUES('2026-12-16','');"); c.commit(); c.close()

def run(code, frame, root, out, offs=",".join(OFFS)):
    e = dict(os.environ, HOME_FRAME=frame, CONSOLE_ATT_DIR=root + "/att", PYTHONDONTWRITEBYTECODE="1", TZ="Asia/Kolkata", PYTHONHASHSEED="0")
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "dump", code, root, out, offs], env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if p.returncode: raise RuntimeError(p.stdout.decode()[-500:])
    return json.load(open(out)), p.stdout.decode()

MUT = (("Ranjit given Shavez's look", '"ranjit": _LAB', '"ranjit": dict(_LAB, look="dark_plain")'),
       ("a switch not heard", 'return os.path.exists(os.environ.get(name', 'return False and os.path.exists(os.environ.get(name'),
       ("a bar drawn twice", 'if bar["id"] in html or any(x in html', 'if any(x in html'),
       ("a bar inside the framed cash card", 'and not path.startswith(bar.get("skip") or ("\\n",))', ''),
       ("the file pages left without their bar", 'if resp.direct_passthrough and path.rstrip("/") in bar.get("files", ()):', 'if False:'),
       ("the browser's old copy let through", 'req.environ.pop("HTTP_IF_NONE_MATCH", None)', 'pass'),
       ("reception's red bar back on Dr Bhawna's pages", 'if quiet and BARS', 'if False and BARS'),
       ("anyone may preview a home", 'a if lg == OWNER else ""', 'a'))

def walk(old, new, frame):
    R = []; root = tempfile.mkdtemp(prefix="s1401w_")
    def ok(n, c, why=""):
        R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:300]))
    try:
        make(root); src = open(frame, encoding="utf-8").read()
        a, _ = run(old, frame, root, root + "/a.json"); b, say = run(new, frame, root, root + "/b.json")
        diff = [k for k in a if a[k] != b.get(k)]
        ok("01 %d answers equal: eight logins, %d pages, the five switches, the owner's previews -- status, headers, bytes" % (len(a), len(PAGES)), not diff and len(a) == len(b), diff[:6])
        g = lambda k: a[k]
        ok("02 what was compared is real: homes of 10 KB and more, bars drawn, switches heard", all(g("|%s|GET /finance/mine" % u)[2] > 9000 for u in ("bhawna", "sukhveer", "ranjit", "shavez"))
           and g("|shavez|GET /finance/slips")[2] > 1800 + g("|manoj|GET /finance/slips")[2] and g("|darpan|GET /finance/stockmatch")[2] > 400 + g("|manoj|GET /finance/stockmatch")[2]
           and g("S1353|shavez|GET /finance/mine")[0] == 302 and g("S1321|bhawna|GET /finance/petty") != g("|bhawna|GET /finance/petty"), "")
        for i, (n, x, y) in enumerate(MUT):
            if src.count(x) != 1: ok("%02d control: %s" % (i + 3, n), False, "the line is not there (%d)" % src.count(x)); continue
            f = root + "/mut%d.py" % i; open(f, "w", encoding="utf-8").write(src.replace(x, y)); m, _ = run(new, f, root, root + "/m.json")
            ok("%02d control: %s -> seen" % (i + 3, n), any(a[k] != m.get(k) for k in a), "NOT seen")
        n, say = run(new, root + "/none.py", root, root + "/n.json", "")
        ok("11 no frame: his home sends to the old tiles, pages plain, nothing broken, said once", n["|shavez|GET /finance/mine"][0] == 302 and n["|bhawna|GET /finance/mine"][0] == 302 and n["|shavez|GET /finance/slips"][3] == n["|manoj|GET /finance/slips"][3]
           and not [k for k in n if n[k][0] >= 500] and say.count("NOT loaded") == 1, say[-200:])
        f = root + "/bad.py"; open(f, "w").write("raise ValueError('x')\n"); n, say = run(new, f, root, root + "/n.json", "")
        ok("12 a faulty frame: the same", n["|shavez|GET /finance/mine"][0] == 302 and not [k for k in n if n[k][0] >= 500] and say.count("NOT loaded") == 1)
        d = root + "/nd"; shutil.copytree(new, d); open(d + "/shavez_home.py", "w").write("raise ValueError('x')\n"); n, _ = run(d, frame, root, root + "/n.json", "")
        ok("13 his page faulty: he gets the old tiles, the others their homes", n["|shavez|GET /finance/mine"][0] == 302 and n["|ranjit|GET /finance/mine"] == a["|ranjit|GET /finance/mine"] and n["|shavez|GET /finance/mine/api"][0] == 503)
        f = root + "/help.py"; open(f, "w", encoding="utf-8").write(src.replace('lang="hi", help=""', 'lang="hi", help="/finance/help/x"').replace('lang="en", help=""', 'lang="en", help="/finance/help/y"'))
        n, _ = run(new, f, root, root + "/n.json", ""); k = "|%s|GET /finance/mine"
        ok("14 the place for Help: a home with a Help page gets one more button, every other page the same", all(150 < n[k % u][2] - a[k % u][2] < 420 for u in ("bhawna", "sukhveer", "ranjit", "shavez")) and
           not [x for x in n if x.startswith("|") and "/finance/mine" not in x and n[x] != a[x]], [n[k % u][2] - a[k % u][2] for u in ("bhawna", "shavez")])
        import glob, re as _re
        t = "".join(open(x, encoding="utf-8").read() for x in (new + "/bhawna_home.py", new + "/staff_home.py", new + "/shavez_home.py"))
        ok("15 no bar, foot or hook is written in the homes' files any more", not _re.search(r"position:sticky;top:0|z-index:9999|_bar_hook|_s1397_foot|s1397out", t))
        ok("16 the frame reads no cookie, no database, no network", not _re.search(r"cookie\b(?!;)|sqlite|urllib|requests", _re.sub(r'""".*?"""', "", src, flags=_re.S)))
    except Exception as ex:                                         # noqa: BLE001
        ok("the walk ran", False, repr(ex))
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print("RESULT S1401 %d/16" % sum(R))

if __name__ == "__main__":
    dump(*sys.argv[2:6]) if sys.argv[1] == "dump" else walk(*[os.path.abspath(x) for x in sys.argv[1:4]])
