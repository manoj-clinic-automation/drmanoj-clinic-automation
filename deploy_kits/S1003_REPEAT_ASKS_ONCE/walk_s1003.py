"""walk_s1003 -- kit S1003_REPEAT_ASKS_ONCE. The desk page rendered from a COPY of the database (read through Flask, nothing
written), checked for the repeat question's words and the Save gate; then -- where node and jsdom are here -- the page's own
script driven by taps in a browser engine (walk_s1003_browser.js). Prints pass / fail and counts only.
Usage: walk_s1003.py <codedir> <db> <tag> [scratch dir]"""
import os, shutil, sqlite3, subprocess, sys, tempfile
code, dbsrc, side = sys.argv[1], sys.argv[2], sys.argv[3]
tmpd = sys.argv[4] if len(sys.argv) > 4 else tempfile.mkdtemp()
here = os.path.dirname(os.path.abspath(__file__))
os.environ.update(TZ="Asia/Kolkata")
sys.path.insert(0, code)
os.chdir(code)
work = os.path.join(tmpd, "walk1003_%s.db" % side)
_s = sqlite3.connect("file:%s?mode=ro" % os.path.abspath(dbsrc), uri=True)
con = sqlite3.connect(work, check_same_thread=False)
_s.backup(con)
_s.close()
con.row_factory = sqlite3.Row
res = []


def ok(name, cond):
    res.append((name, bool(cond)))
    print("%s  %s" % ("PASS" if cond else "FAIL", name))


try:
    from flask import Flask
    import parchi_desk as PD
    app = Flask("walk1003")
    app.secret_key = "walk"
    who = {"u": {"user": "shavez", "roles": ["maker"]}}
    PD.init(app, lambda: con, lambda *a, **kw: (who["u"], None), None, "slips")
    cl = app.test_client()
    pg = cl.get("/finance/slips/desk").get_data(as_text=True)
    ok("the desk page renders", "xp_go" in pg and "X-ray / Proc" in pg)
    ok("the repeat question's words are on the page", "dono taraf ka %s hua?" in pg and "Haan — Left + Right" in pg
       and "Ek hi tha — doosri hatao" in pg and "Yeh line do baar hai — do baar hua?" in pg and "Haan — do baar" in pg)
    ok("Save waits for the answer", "Save (pehle upar jawab dein)" in pg and "g.disabled=wait" in pg)
    who["u"] = {"user": "manoj", "roles": ["checker"]}
    pe = cl.get("/finance/slips/desk").get_data(as_text=True)
    ok("the owner's English words are there too", "was the %s done on both sides?" in pe and "Save (answer above first)" in pe)
    page = os.path.join(tmpd, "walk1003_%s.html" % side)
    with open(page, "w") as fh:
        fh.write(pg)
    import json as _json
    tl = PD.tiles(con)
    nm = [x["n"] for x in tl]
    one = lambda f: next((x["n"] for x in tl if f(x) and nm.count(x["n"]) == 1), "")
    pickf = os.path.join(tmpd, "walk1003_%s.json" % side)
    with open(pickf, "w") as fh:
        _json.dump({"sided": one(lambda x: x["s"] == 1 and x["k"] == "xray"), "flat": one(lambda x: x["s"] == 0)}, fh)
    node = shutil.which("node")
    js = os.path.join(here, "walk_s1003_browser.js")
    pagee = os.path.join(tmpd, "walk1003_%s_eng.html" % side)
    with open(pagee, "w") as fh:
        fh.write(pe)
    if node and os.environ.get("NODE_PATH") and os.path.isdir(os.path.join(os.environ["NODE_PATH"], "jsdom")):
        for pp, tg in ((page, side), (pagee, side + "-eng")):
            out = subprocess.run([node, js, pp, tg, pickf], capture_output=True, text=True, timeout=90).stdout
            got = 0
            for line in out.splitlines():
                if line.startswith(("PASS", "FAIL")):
                    print("   browser %s %s" % (tg, line))
                    res.append(("browser %s: %s" % (tg, line[6:]), line.startswith("PASS")))
                    got += 1
            if not got:
                res.append(("browser %s: ran" % tg, False))
    else:
        print("   (no node + jsdom here: the browser part runs on the device VM)")
    os.remove(page)
    os.remove(pagee)
    os.remove(pickf)
except Exception as ex:                                   # noqa: BLE001
    import traceback
    traceback.print_exc()
    ok("the walk ran (%s: %s)" % (type(ex).__name__, str(ex)[:80]), False)
n = sum(1 for _n, v in res if v)
print("RESULT %s %d/%d" % (side, n, len(res)))
con.close()
os.remove(work)
