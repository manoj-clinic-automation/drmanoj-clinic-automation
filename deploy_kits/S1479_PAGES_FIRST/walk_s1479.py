#!/usr/bin/env python3
"""walk_s1479.py <kit dir> <old freshness_page.py> -- the recorder on this machine with a made-up busy program and a made-up holder of a made-up database's lock;
the page's new door with made-up logins. No real store. 'RESULT S1479 n/9'."""
import importlib.util, json, os, re, shutil, sqlite3, subprocess, sys, tempfile, threading, http.server
sys.dont_write_bytecode = True

def load(p, n):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

def walk(kit, old):
    R = []; T = tempfile.mkdtemp(prefix="s1479w_")
    def ok(n, c, why=""): R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:300]))
    try:
        db = T + "/f.db"; c = sqlite3.connect(db); c.execute("CREATE TABLE a(x)"); c.commit(); c.close()
        open(T + "/burner_x.py", "w").write("import time\nt=time.time()\nwhile time.time()-t<3: pass\n")
        open(T + "/holder_x.py", "w").write("import sqlite3,time\nc=sqlite3.connect(%r,isolation_level=None);time.sleep(1);c.execute('BEGIN IMMEDIATE');time.sleep(1.5);c.execute('COMMIT');time.sleep(1)\n" % db)
        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(s): s.send_response(200); s.end_headers(); s.wfile.write(b"ok")
            def log_message(s, *a): pass
        sv = http.server.HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=sv.serve_forever, daemon=True).start()
        ps = [subprocess.Popen([sys.executable, T + "/burner_x.py", "--token=SECRETWORD"]), subprocess.Popen([sys.executable, T + "/holder_x.py"])]
        e = dict(os.environ, FINANCE_DB=db, MARK_WATCH_URL="http://127.0.0.1:%d/" % sv.server_port, MARK_WATCH_OUT=T + "/o.json")
        p = subprocess.run([sys.executable, "-B", kit + "/mark_watch.py", "--now", "--marks", "1", "--span", "5"], env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT); [x.wait() for x in ps]; sv.shutdown()
        raw = open(T + "/o.json").read(); m = json.loads(raw)["marks"][0]; cpu = {x[0]: x[1] for x in m["cpu"]}; lk = dict(m["locks"])
        ok("01 the busy program is named with its processor time", 0.5 < cpu.get("burner_x.py", 0) < 4, (m, p.stdout))
        ok("02 the one who holds the database's write lock is named, with how long", 1.2 < lk.get("holder_x.py", 0) < 4, m["locks"])
        ok("03 no argument of any program is kept", "SECRETWORD" not in raw and "token" not in raw)
        ok("04 the health address is timed; the recorder itself is light", m["health_max"] is not None and m["health_bad"] == 0 and cpu.get("mark_watch.py", 0) < 1.0, (m["health_max"], cpu.get("mark_watch.py")))
        M = load(kit + "/mark_watch.py", "mw"); f = T + "/k.json"
        for i in range(M.KEEP + 5): M.keep(f, dict(at=str(i)))
        ok("05 the file does not grow without end", len(json.load(open(f))["marks"]) == M.KEEP and json.load(open(f))["marks"][-1]["at"] == str(M.KEEP + 4))
        ok("06 names: a web server by its app, a job by its file, nothing else", M.name_of(["/usr/bin/python3", "-m", "gunicorn", "--workers", "2", "--bind", "127.0.0.1:8106", "finance_app:app"], "python3") == "web:finance_app" and
           M.name_of(["/root/wa/venv/bin/python3", "/root/wa/venv/bin/gunicorn", "--chdir", "/root/portal", "-w", "2", "-b", "127.0.0.1:8099", "portal:app"], "gunicorn") == "web:portal" and M.name_of(["sh", "-c", "curl secret"], "sh") == "sh" and M.name_of(["python3", "-B", "/root/a/job.py", "x"], "python3") == "job.py")
        q = subprocess.run([sys.executable, "-B", kit + "/mark_watch.py", "--until", "2026-01-01 10:00"], env=e, timeout=20).returncode
        ok("07 past its end it stops at once", q == 0)
        from flask import Flask, Response
        def app_of(path, n):
            os.environ["MARK_WATCH_OUT"] = T + "/o.json"; os.environ["FRESHNESS_HTML"] = T + "/fr.html"; open(T + "/fr.html", "w").write("<html><body>table</body></html>"); os.utime(T + "/fr.html", (1.0e9, 1.0e9))
            who = {"r": "checker"}; P = load(path, n); a = Flask(n); P.init(a, lambda *r: (dict(user="x"), None) if who["r"] in r else (None, Response("no", 403))); return a.test_client(), who
        (a, wa), (b, wb) = app_of(old, "fo"), app_of(kit + "/freshness_page.py", "fn")
        z = b.get("/finance/freshness?marks=1"); wb["r"] = "maker"; no = b.get("/finance/freshness?marks=1").status_code; wb["r"] = "checker"
        cut = lambda t: re.sub(r"\([0-9.]+ days ago\)", "", t.get_data(as_text=True))
        ok("08 the owner's door gives the recorder's file; nobody else gets it", z.status_code == 200 and z.get_json()["marks"][0]["cpu"] and no == 403, (z.status_code, no))
        ok("09 the page itself as it was", cut(a.get("/finance/freshness")) == cut(b.get("/finance/freshness")) and b.get("/finance/freshness").status_code == 200)
    except Exception as ex:                                         # noqa: BLE001
        import traceback; ok("the walk ran", False, repr(ex) + traceback.format_exc()[-300:])
    finally: shutil.rmtree(T, ignore_errors=True)
    print("RESULT S1479 %d/9" % sum(R))

if __name__ == "__main__": walk(*[os.path.abspath(x) for x in sys.argv[1:3]])
