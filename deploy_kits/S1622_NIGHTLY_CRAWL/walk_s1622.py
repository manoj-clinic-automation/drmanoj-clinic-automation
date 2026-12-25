#!/usr/bin/env python3
"""walk_s1622.py -- S1622_NIGHTLY_CRAWL's walk on a made-up root (never the server's files, never the server). Usage: walk_s1622.py <dir
holding the finance files to walk>. Made-up page code in the live shapes the crawl reads (fetch with and without a method, a form's
action and method, a link, a slash redirect, an address built at run time, a whole-segment placeholder, a constant, a comment, the
petrol page's action="{{self}}"); a made-up server (Flask, on this machine, http) with the finance app's gate shape (a cron token or a
redirect to the portal) and a gated register app. Proves: the right findings and only those; ONLY OPTIONS ever reached the server and no
page ran; the token never printed or kept; the doctor's 'crawl' check turns the report into findings and closes them when fixed.
Prints PASS/FAIL lines and RESULT S1622 n/m. The control: the live files (no page_crawl.py) go red."""
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading

D = os.path.abspath(sys.argv[1])
W = tempfile.mkdtemp(prefix="walk1622_")
N, OK = [0], [0]


def t(name, cond, why=""):
    N[0] += 1
    OK[0] += 1 if cond else 0
    print("%s %02d %s%s" % ("PASS" if cond else "FAIL", N[0], name, "" if cond else ("  -- " + str(why)[:220])))


def fin():
    print("RESULT S1622 %d/%d" % (OK[0], N[0]))
    shutil.rmtree(W, ignore_errors=True)
    sys.exit(0)


TOK = "walk-" + "k3y" * 9
R = os.path.join(W, "root")
os.makedirs(os.path.join(R, "finance"))
os.makedirs(os.path.join(R, "register"))
open(os.path.join(R, "finance", "pages.py"), "w").write(r'''
PAGE = """<script>
fetch('/finance/x/save',{method:'POST',body:b});
fetch('/finance/x/gone',{method:'POST'});
fetch('/finance/x/plain');
fetch('/finance/x/'+id);
fetch(`/finance/x/item/${id}`,{method:'POST'});
location.href='/finance/x/slash';
const API="/finance/x/base-only";
// fetch('/finance/x/commented-js');
</script>
<form method="post" action="/finance/x/getonly"><button>Save</button></form>
<form method=post id=pf action="{{self}}" hidden></form>
<a href="/finance/x/page">ok</a> <a href="/finance/x/nolink">gone</a>
"""
# fetch('/finance/x/commented-py')
F = '<form method="post" action="/finance/x/door/%s">' % door
G = '<a href="/finance/x/glued%s">' % tail
''')
open(os.path.join(R, "register", "reg.html"), "w").write("".join('<a href="/register/r%d">r</a>\n' % i for i in range(6)))
open(os.path.join(R, "finance", "walk_ignore.py"), "w").write("fetch('/finance/x/never-read',{method:'POST'})")
unit = os.path.join(W, "clinic-finance.service")
open(unit, "w").write("[Service]\nEnvironment=FINANCE_DB=/x\nEnvironment=FINANCE_CRON_TOKEN=%s\n" % TOK)

try:
    from flask import Flask, redirect, request
    from werkzeug.serving import make_server
except ImportError as ex:
    t("flask is here for the made-up server", False, ex)
    fin()
app = Flask("made_up")
SEEN, RAN = [], []


@app.before_request
def gate():
    SEEN.append((request.method, request.path, request.headers.get("X-Finance-Cron") == TOK))
    if request.path.startswith("/finance") and request.headers.get("X-Finance-Cron") != TOK:
        return redirect("/portal/login")
    if request.path.startswith("/register"):
        return redirect("/register/login")


def view(*a, **k):
    RAN.append(request.path)
    return "ran"


for rule, meth in (("/finance/x/save", ["POST"]), ("/finance/x/plain", ["GET"]), ("/finance/x/item/<int:i>", ["POST"]), ("/finance/x/slash/", ["GET"]),
                   ("/finance/x/getonly", ["GET"]), ("/finance/x/page", ["GET"]), ("/finance/x/door/<any(act,new):d>", ["POST"])):
    app.add_url_rule(rule, rule, view, methods=meth)
import logging
logging.getLogger("werkzeug").setLevel(logging.ERROR)
srv = make_server("127.0.0.1", 0, app)
port = srv.server_port
threading.Thread(target=srv.serve_forever, daemon=True).start()

os.environ.update(CRAWL_ROOTS=os.pathsep.join([os.path.join(R, "finance"), os.path.join(R, "register")]), CRAWL_OUT=os.path.join(W, "crawl.json"),
                  CRAWL_OFF=os.path.join(W, "OFF"), CRAWL_SCHEME="http", CRAWL_CONNECT="127.0.0.1:%d" % port, CRAWL_UNIT=unit, CRAWL_NAP="0",
                  CRAWL_NOW="2026-12-26 05:40:00", TZ="Asia/Kolkata")
sys.path.insert(0, D)
try:
    import page_crawl as pc
except Exception as ex:                                              # noqa: BLE001 -- the control lands here
    t("page_crawl.py imports from the walked folder", False, ex)
    fin()
t("page_crawl.py imports from the walked folder", True)

uses, skipped, lint, n = pc.extract()
ad = {a: m for (m, a) in uses}
t("a page's uses are read: fetch, form, link, location", all(a in ad for a in ("/finance/x/save", "/finance/x/getonly", "/finance/x/page", "/finance/x/slash")), sorted(ad))
t("fetch with method POST -> POST; fetch('/x') alone -> GET", ad.get("/finance/x/save") == "POST" and ad.get("/finance/x/plain") == "GET", ad)
t("a form's method is read from its own tag", ad.get("/finance/x/getonly") == "POST", ad)
t("a whole-segment placeholder becomes 1", "/finance/x/item/1" in ad and "/finance/x/door/1" in ad, sorted(ad))
t("an address built at run time is skipped, never guessed", not any(a.startswith("/finance/x/glued") for a in ad) and skipped["built"] >= 2, skipped)
t("a bare constant, a comment and a walk file are not uses", not any(k in ad for k in ("/finance/x/base-only", "/finance/x/commented-js", "/finance/x/commented-py",
                                                                                      "/finance/x/never-read")), sorted(ad))
t("the petrol page's action=\"{{self}}\" is found", len(lint) == 1 and lint[0].endswith("pages.py:13"), lint)

r = subprocess.run([sys.executable, "-B", os.path.join(D, "page_crawl.py"), "--run"], capture_output=True, text=True, env=os.environ, timeout=120)
d = json.load(open(os.environ["CRAWL_OUT"]))
mis = {(x["method"], x["addr"]) for x in d["missing"]}
wro = {(x["method"], x["addr"]) for x in d["wrong"]}
t("missing: the save to /gone (POST) and the link /nolink (GET), nothing else", mis == {("POST", "/finance/x/gone"), ("GET", "/finance/x/nolink")}, mis)
t("wrong way: the form that POSTs to a GET-only address (the petrol shape), nothing else", wro == {("POST", "/finance/x/getonly")}, wro)
t("a placeholder whose filler the route refuses is not called missing", ("POST", "/finance/x/door/1") not in mis and d["skipped"].get("placeholder 404") == 1, d["skipped"])
t("the slash redirect is followed: /slash judged, not missing", ("GET", "/finance/x/slash") not in mis and "/finance/x/slash" not in str(d["not_judged"]), d["not_judged"])
t("a gated app is NOT JUDGED, never green: /register 6", d["not_judged"].get("register") == 6 and d["per_app"].get("register") == 6, d["not_judged"])
t("ONLY OPTIONS reached the server", SEEN and {m for m, _p, _k in SEEN} == {"OPTIONS"}, {m for m, _p, _k in SEEN})
t("no page ran (Flask answered OPTIONS from its table)", RAN == [], RAN)
t("the finance gate was passed by the token; the other apps were never sent it", all(k for _m, p, k in SEEN if p.startswith("/finance"))
  and not any(k for _m, p, k in SEEN if not p.startswith("/finance")))
blob = r.stdout + r.stderr + open(os.environ["CRAWL_OUT"]).read()
t("the token is never printed or kept", TOK not in blob and d["token"] is True)
t("the run says itself in one line", r.stdout.startswith("CRAWL ") and "missing 2" in r.stdout and "wrong way 1" in r.stdout, r.stdout[:300])

os.environ["DOCTOR_DB"] = os.path.join(W, "finance.db")
os.environ["DOCTOR_CRAWL"] = os.environ["CRAWL_OUT"]
os.environ["DOCTOR_NOW"] = "2026-12-26 06:00:00"
for k in ("DOCTOR_ERRORS", "DOCTOR_FRESH", "DOCTOR_DLOG", "DOCTOR_DSTAT", "DOCTOR_WSTATE", "DOCTOR_CERT", "DOCTOR_ATT"):
    os.environ[k] = os.path.join(W, "absent_" + k)
try:
    import doctor_core as dc
except Exception as ex:                                              # noqa: BLE001
    t("doctor_core.py imports", False, ex)
    fin()
t("doctor_core carries the crawl check", any(k == "crawl" for k, _ in dc.CHECKS) and "crawl:'Pages and their addresses'" in dc.JS)
con = sqlite3.connect(os.environ["DOCTOR_DB"])
said = dc.run_all(con)
t("the doctor's run: the crawl read, the absent sources blind, nothing crashed", "crawl 0/0/0" not in said and "crawl BLIND" not in said and "FAILED" not in said, said)
f = {r["key"]: r for r in dc.rows(con, "\"check\"='crawl'")}
t("the save to a missing address: S1", f.get("POST /finance/x/gone", {}).get("severity") == "S1", f.keys())
t("the link to a missing address: S2", f.get("GET /finance/x/nolink", {}).get("severity") == "S2")
t("the petrol shape (a POST the address refuses): S1, saying what it takes", f.get("POST /finance/x/getonly", {}).get("severity") == "S1"
  and "takes GET" in f["POST /finance/x/getonly"]["evidence"], f.get("POST /finance/x/getonly"))
t("the reserved-name address: S1", any(k.startswith("reserved ") and v["severity"] == "S1" for k, v in f.items()), f.keys())
t("the app it could not judge: S3", f.get("not judged register", {}).get("severity") == "S3", f.keys())
t("nothing else from the crawl", len(f) == 5, sorted(f))
t("the evidence names the page's code, never the token", all(TOK not in v["evidence"] for v in f.values()) and "pages.py:" in f["POST /finance/x/gone"]["evidence"])

open(os.path.join(R, "finance", "pages.py"), "w").write("<a href=\"/finance/x/page\">ok</a> fetch('/finance/x/save',{method:'POST'});\n")
open(os.path.join(R, "register", "reg.html"), "w").write("")
os.environ["CRAWL_NOW"] = "2026-12-27 05:40:00"
subprocess.run([sys.executable, "-B", os.path.join(D, "page_crawl.py"), "--run"], capture_output=True, text=True, env=os.environ, timeout=120)
os.environ["DOCTOR_NOW"] = "2026-12-27 06:00:00"
dc.run_all(con)
st = {r["key"]: r["state"] for r in dc.rows(con, "\"check\"='crawl'")}
t("the pages fixed: every crawl finding closes itself the next night", st and all(v == "fixed" for v in st.values()), st)
open(os.environ["CRAWL_OFF"], "w").close()
r = subprocess.run([sys.executable, "-B", os.path.join(D, "page_crawl.py"), "--run"], capture_output=True, text=True, env=os.environ, timeout=60)
t("the off switch: nothing asked, it says so", "off" in r.stdout, r.stdout)
os.remove(os.environ["CRAWL_OFF"])
os.environ["CRAWL_UNIT"] = os.path.join(W, "no-unit")
n0 = len(SEEN)
subprocess.run([sys.executable, "-B", os.path.join(D, "page_crawl.py"), "--run"], capture_output=True, text=True, env=os.environ, timeout=60)
d2 = json.load(open(os.environ["CRAWL_OUT"]))
t("without the token it says so (token false), and finance is not judged", d2["token"] is False and d2["not_judged"].get("finance", 0) >= 1, (d2["token"], d2["not_judged"]))
c = open(os.path.join(D, "doctor_core.py"), encoding="utf-8").read()
t("doctor_core keeps the S1621 checks", all(("(\"%s\", check_" % k) in c for k in ("errors", "freshness", "services", "watchman", "certs", "attendance", "phone",
                                                                                 "pharmacy-data", "crawl")))
srv.shutdown()
con.close()
fin()
