#!/usr/bin/env python3
"""walk_s1665.py -- S1665_APPROVALS_PAGE_TEXT. Static: the finance_app.py given carries the one change. Live-shape: a loopback Flask
app with the REAL once_save.py (the dir given) mounted as the finance app mounts it, S1663's day-entry cover line, and a made-up
finance_approvals.html carrying the real page's mark: the route in S1665's shape is dressed (the once script in the page); the
old send_file shape is not (why the kit exists). Nothing live is touched; a temp dir only.
    walk_s1665.py <finance_app.py> <dir with once_save.py> [<finance_approvals.html>]      Last line: RESULT walk_s1665 n/m."""
import importlib, os, py_compile, re, shutil, sys, tempfile
FA, D = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
HTML = os.path.abspath(sys.argv[3]) if len(sys.argv) > 3 else ""
W = tempfile.mkdtemp(prefix="w1665_"); res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  -- " + str(w)[:300]))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import patch_s1665 as P
t = open(FA, encoding="utf-8").read()
ok("W01 finance_app.py carries the S1665 block exactly once", t.count(P.NEW) == 1, t.count(P.NEW))
ok("W02 finance_app.py no longer send_file's finance_approvals.html", P.OLD not in t)
ok("W03 the block answers through app.response_class, text/html, no-cache",
   'app.response_class(body, mimetype="text/html")' in t and 'r.headers["Cache-Control"] = "no-cache"' in t)
try:
    py_compile.compile(FA, cfile=os.path.join(W, "fa.pyc"), doraise=True); ok("W04 finance_app.py compiles", True)
except Exception as ex:
    ok("W04 finance_app.py compiles", False, ex)
ok("W05 the patcher reads the patched file as patched", P.check(t))
if HTML and os.path.exists(HTML):
    h = open(HTML, encoding="utf-8", errors="replace").read()
    ok("W06 the live finance_approvals.html carries the day-entry mark (so the dress adds the once script)", "/finance/sanjeevni/api/day-entry" in h)
# ---- live shape: the real once_save on a loopback app, both route shapes side by side
os.environ["ONCE_DB"] = os.path.join(W, "save_once.db"); os.environ["ONCE_OFF"] = os.path.join(W, "OFF")
sys.path.insert(0, D); O = importlib.import_module("once_save")
from flask import Flask, send_file
UI = os.path.join(W, "finance_ui"); os.makedirs(UI)
PAGE = ("<!doctype html><html><head><title>t</title></head><body><h1>Approvals</h1>"
        "<script>function s869Post(u,b){return fetch(u,{method:'POST',body:JSON.stringify(b)})}"
        "s869Post(\"/finance/sanjeevni/api/day-entry\",{a:1});</script></body></html>")
open(os.path.join(UI, "finance_approvals.html"), "w", encoding="utf-8").write(PAGE)
app = Flask("w1665"); app.logger.disabled = True
ok("W07 S1663's cover line is accepted by this once_save",
   O.cover(r"^/finance/sanjeevni/api/day-entry(?:/remove)?$", marks=("/finance/sanjeevni/api/day-entry",), owner="sanj"))
O.init(app, lambda: "manoj")
@app.route("/finance/approvals")
def page_new():                                                      # the S1665 shape, verbatim from patch_s1665.NEW
    with open(os.path.join(UI, "finance_approvals.html"), "rb") as fh:
        body = fh.read()
    r = app.response_class(body, mimetype="text/html")
    r.headers["Cache-Control"] = "no-cache"
    return r
@app.route("/finance/approvals-old")
def page_old():                                                      # the live shape before S1665 (the control's essence)
    return send_file(os.path.join(UI, "finance_approvals.html"))
c = app.test_client()
a = c.get("/finance/approvals"); b = c.get("/finance/approvals-old")
ok("W08 the S1665 shape answers 200 text/html", a.status_code == 200 and a.mimetype == "text/html", (a.status_code, a.mimetype))
ok("W09 ... and the page comes DRESSED: the once script is in it", 'id="s1652once"' in a.get_data(as_text=True))
ok("W10 ... with the day-entry door in the fetch wrapper's pattern", "sanjeevni" in a.get_data(as_text=True) and "day-entry" in O.js_pattern())
ok("W11 ... the page's own words untouched (the title, the heading, the saving script)",
   all(s in a.get_data(as_text=True) for s in ("<title>t</title>", "<h1>Approvals</h1>", "s869Post")))
ok("W12 ... Content-Length matches the dressed body", int(a.headers.get("Content-Length", "-1")) == len(a.get_data()))
ok("W13 ... Cache-Control no-cache", a.headers.get("Cache-Control") == "no-cache")
ok("W14 the send_file shape answers 200 but is NOT dressed (the fault S1665 removes)",
   b.status_code == 200 and 'id="s1652once"' not in b.get_data(as_text=True))
ok("W15 a second GET of the S1665 shape is dressed again (fresh key each time, no caching in the process)",
   'id="s1652once"' in c.get("/finance/approvals").get_data(as_text=True))
shutil.rmtree(W, ignore_errors=True)
print("RESULT walk_s1665 %d/%d" % (sum(res), len(res)))
sys.exit(0 if all(res) else 1)
