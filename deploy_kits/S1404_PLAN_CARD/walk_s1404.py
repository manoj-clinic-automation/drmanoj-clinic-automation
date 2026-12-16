#!/usr/bin/env python3
"""walk_s1404.py <old dir> <new dir> -- each holds owner_console.py and owner_console.html, new also cleanup_plan.py. A made-up finance app and an empty
made-up database; no live store. 'RESULT S1404 n/16'."""
import datetime as dt, difflib, importlib, json, os, shutil, sqlite3, subprocess, sys, tempfile
sys.dont_write_bytecode = True
T0 = dt.datetime(2026, 12, 17, 7, 15)

def app_of(code, root):
    """The console's own init on a bare app: (client, who, rules, module) -- run in its own process."""
    sys.path.insert(0, code)
    from flask import Flask, jsonify
    import owner_console as OC
    app, who = Flask("w"), {"u": "manoj"}
    def db(): return sqlite3.connect(root + "/f.db")
    def req(*r, unit=None): return ({"user": who["u"]}, None) if who["u"] == "manoj" else (None, (jsonify(ok=False), 403))
    OC.init(app, db, req, unit="packs")
    return app.test_client(), who, sorted("%s %s" % (r.rule, ",".join(sorted(r.methods))) for r in app.url_map.iter_rules())

def dump(code, root, out):
    cl, who, rules = app_of(code, root); R = {"rules": rules}
    R["page"] = cl.get("/finance/console").get_data(as_text=True)
    if os.path.exists(code + "/cleanup_plan.py") and "/finance/console/api/plan GET,HEAD,OPTIONS" in rules:
        import cleanup_plan as C
        C.now = lambda: T0
        U = "/finance/console/api/plan"; J = lambda r: [r.status_code, r.get_json(silent=True)]; post = lambda b: J(cl.post(U, json=b))
        R["get"] = J(cl.get(U)); R["js"] = [cl.get("/finance/console/plan.js").status_code, cl.get("/finance/console/plan.js").mimetype]
        for n in ("shavez", "shivani", ""):
            who["u"] = n; R["no " + n] = [cl.get(U).status_code, cl.post(U, json=dict(act="hold", id="p6")).status_code, cl.get("/finance/console/plan.js").status_code]
        who["u"] = "manoj"
        for k, b in (("first", dict(act="first", id="p9")), ("unfirst", dict(act="unfirst", id="p9")), ("hold", dict(act="hold", id="p6")), ("hold2", dict(act="hold", id="p6")), ("unhold", dict(act="unhold", id="p6")), ("note", dict(act="note", id="p7", text=" make it  <b>short</b> ")),
                     ("nonote", dict(act="note", id="p7", text="")), ("done", dict(act="done", id="p5", kit="S1")), ("done2", dict(act="done", id="p5")), ("firstdone", dict(act="first", id="p5")), ("undone", dict(act="undone", id="p5")), ("none", dict(act="hold", id="zz")),
                     ("bad", dict(act="drop", id="p6")), ("badid", dict(act="hold", id="p6' OR 1=1")), ("set", dict(act="set", id="p8", fields=dict(day="2026-12-22", need="your eye"))), ("setbad", dict(act="set", id="p8", fields=dict(state="done"))), ("setday", dict(act="set", id="p8", fields=dict(day="tomorrow"))),
                     ("new", dict(act="set", id="x1", fields=dict(project="nk", day="2027-01-05", what="Made up"))), ("newbad", dict(act="set", id="x2", fields=dict(what="Made up"))), ("project", dict(act="project", project="sanj", line="2 of 14")), ("noproject", dict(act="project", project="zz", line="x"))):
            R[k] = post(b)
        R["form"] = J(cl.post(U, data={"act": "hold", "id": "p6"})); R["end"] = J(cl.get(U))
        c = sqlite3.connect(root + "/f.db"); R["log"] = c.execute("SELECT by_whom, step, act FROM plan_log ORDER BY id").fetchall(); c.close()
    json.dump(R, open(out, "w"))

def go(code, root):
    out = root + "/o.json"
    for f in (out, root + "/f.db"):
        if os.path.exists(f): os.remove(f)
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "dump", code, root, out], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", TZ="Asia/Kolkata"))
    if p.returncode: raise RuntimeError(p.stdout.decode()[-400:])
    return json.load(open(out)), p.stdout.decode()

def walk(old, new):
    R = []; T = tempfile.mkdtemp(prefix="s1404w_")
    def ok(n, c, why=""):
        R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:300]))
    try:
        a, _ = go(old, T); b, _ = go(new, T)
        d = [x for x in difflib.ndiff(a["page"].split("\n"), b["page"].split("\n")) if x[:1] in "+-"]
        ok("01 the console's page: two lines added, not one changed", len(d) == 2 and all(x[0] == "+" for x in d) and "plan.js" in d[1], d[:3])
        ok("02 its doors: the same, and three more", set(b["rules"]) - set(a["rules"]) == {"/finance/console/api/plan GET,HEAD,OPTIONS", "/finance/console/api/plan OPTIONS,POST", "/finance/console/plan.js GET,HEAD,OPTIONS"} and not set(a["rules"]) - set(b["rules"]))
        x, y = (open(z + "/owner_console.py", encoding="utf-8").read().split("\n") for z in (old, new)); d = [l for l in difflib.ndiff(x, y) if l[:1] in "+-"]
        ok("03 owner_console.py: five lines added, not one changed", len(d) == 5 and all(l[0] == "+" for l in d), len(d))
        g = b["get"][1]; ids = lambda k, z=None: [s["id"] for s in (z or g)[k]]
        ok("04 the plan as it stands: 5 of 19 done; Shivani's console page and Alisha's home wait for him; the next in order", b["get"][0] == 200 and (g["done_n"], g["total_n"]) == (5, 19) and ids("waiting") == ["p4b", "p5"] and ids("next")[:4] == ["p1b", "p6", "p7", "p8"] and
           g["projects"][0]["line"] == "5 of 19" and len(g["others"]) == 5 and len(g["done"]) == 6 and b["js"] == [200, "application/javascript"], [ids("waiting"), ids("next")[:4], g["done_n"], g["total_n"], len(g["others"]), len(g["done"])])
        ok("05 his login alone: nobody else reads, changes or loads it", all(b["no " + n] == [403, 403, 403] for n in ("shavez", "shivani", "")))
        ok("06 Do first and back", ids("next", b["first"][1])[0] == "p9" and ids("next", b["unfirst"][1]) == ids("next"))
        ok("07 Hold and off hold; a second Hold is refused in words", ids("hold", b["hold"][1]) == ["p6"] and "p6" not in ids("next", b["hold"][1]) and b["hold2"][0] == 400 and "waiting to be done" in b["hold2"][1]["error"] and ids("next", b["unhold"][1]) == ids("next"))
        n = [s for s in b["note"][1]["next"] if s["id"] == "p7"][0]
        ok("08 his note is kept as he wrote it, and taken away when emptied", n["note"] == "make it <b>short</b>" and n["note_at"] and [s for s in b["nonote"][1]["next"] if s["id"] == "p7"][0]["note"] == "")
        ok("09 done and undone: the count moves, once", b["done"][1]["done_n"] == 6 and b["done2"][1]["done_n"] == 6 and b["firstdone"][0] == 400 and b["undone"][1]["done_n"] == 5)
        ok("10 what is not a step, a button or a date is refused, nothing written", all(b[k][0] == 400 and b[k][1]["error"] for k in ("none", "bad", "badid", "setbad", "setday", "newbad", "noproject", "form")), [b[k] for k in ("none", "bad", "badid", "setbad", "setday", "newbad", "noproject", "form")])
        e = b["end"][1]; p8 = [s for s in e["waiting"] + e["next"] if s["id"] == "p8"][0]
        ok("11 a session moves a step, adds one, writes a project's line; its time of change is kept", p8["day"] == "2026-12-22" and p8["need"] == "your eye" and "x1" in ids("others", e) and e["projects"][1]["line"] == "2 of 14" and e["projects"][1]["updated_at"] == "2026-12-17 07:15:00")
        ok("12 every change is in the log with who made it (%d lines)" % len(b["log"]), len(b["log"]) == 12 and b["log"][0][2] == "seed" and all(l[0] == "manoj" for l in b["log"][1:]), b["log"])
        sys.path.insert(0, new); import cleanup_plan as C
        f = T + "/m.db"; got = []; push = lambda to, m: (got.append((to, m)), (1, 0))[1]; C.PUSH_OFF = T + "/off"
        dead = C.morning(f, pusher=lambda *z: (0, 1), t=T0); one = C.morning(f, pusher=push, t=T0); two = C.morning(f, pusher=push, t=T0); open(C.PUSH_OFF, "w").close(); off = C.morning(f, pusher=push, t=T0 + dt.timedelta(days=1)); os.remove(C.PUSH_OFF); nxt = C.morning(f, pusher=push, t=T0 + dt.timedelta(days=1))
        m = got[0][1]; print("     " + m["title"] + " | " + m["body"])
        ok("13 the morning line: to him, once a day; one that reached no phone is tried again; the switch is heard", len(got) == 2 and got[0][0] == "manoj" and m["title"] == "Clean-up plan · 5 of 19 done" and m["body"].startswith("Today: ") and "Needs you: " in m["body"] and m["body"].endswith("14 left.") and
           m["url"] == "/finance/console#s-plan" and (dead, two, off) == ("sent to 0, failed 1", "told already today", "off") and nxt.startswith("sent to 1"), [dead, one, two, off, nxt, m["body"]])
        env = dict(os.environ, PLAN_FINANCE_DB=T + "/c.db", PYTHONDONTWRITEBYTECODE="1"); run = lambda *z: subprocess.run([sys.executable, "-B", new + "/cleanup_plan.py"] + list(z), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        u, v, w = run("--done", "p1b", "--kit", "S1404"), run("--done", "p1b", "--kit", "S1404"), run("--done", "nope")
        ok("14 an install marks its own step, once; a wrong name is said", b"6 of 19 done" in u.stdout and b"already" in v.stdout and b"6 of 19 done" in v.stdout and w.returncode == 1 and b"no such step" in w.stdout, [u.stdout, v.stdout, w.stdout])
        q = T + "/bad"; shutil.copytree(new, q, ignore=shutil.ignore_patterns("__pycache__")); open(q + "/cleanup_plan.py", "w").write("raise ValueError('x')\n"); z, say = go(q, T)
        ok("15 the card's file faulty: the console stands as before, said once", z["rules"] == a["rules"] and say.count("cleanup_plan NOT mounted") == 1, say[-200:])
        s = open(new + "/cleanup_plan.py", encoding="utf-8").read(); A, B = 's["day"] <= soon', 's["day"] < soon[:4]'
        open(q + "/cleanup_plan.py", "w", encoding="utf-8").write(s.replace(A, B)); z, _ = go(q, T)
        ok("16 control: 'waiting for you' broken -> seen", s.count(A) == 1 and ids("waiting", z["get"][1]) != ["p4b", "p5"])
    except Exception as ex:                                         # noqa: BLE001
        ok("the walk ran", False, repr(ex))
    finally:
        shutil.rmtree(T, ignore_errors=True)
    print("RESULT S1404 %d/16" % sum(R))

if __name__ == "__main__":
    dump(*sys.argv[2:5]) if sys.argv[1] == "dump" else walk(*[os.path.abspath(x) for x in sys.argv[1:3]])
