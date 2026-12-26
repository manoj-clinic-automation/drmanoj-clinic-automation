#!/usr/bin/env python3
"""walk_s1659.py -- S1659_ONCE_COVER: once_save.cover() on a loopback Flask app with a made-up 'Sanjeevni' door and a made-up save_once.db.
    walk_s1659.py <dir with once_save.py>        Last line: RESULT walk_s1659 n/m."""
import importlib, os, re, shutil, subprocess, sys, tempfile
D = os.path.abspath(sys.argv[1]); W = tempfile.mkdtemp(prefix="w1659_"); res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  -- " + str(w)[:300]))
os.environ["ONCE_DB"] = os.path.join(W, "save_once.db"); os.environ["ONCE_OFF"] = os.path.join(W, "OFF")
sys.path.insert(0, D)
O = importlib.import_module("once_save")
ok("H01 cover() is there", hasattr(O, "cover"))
if not hasattr(O, "cover"):
    shutil.rmtree(W, ignore_errors=True); print("RESULT walk_s1659 %d/%d" % (sum(res), len(res))); sys.exit(1)
from flask import Flask, jsonify, request
app = Flask("w1659"); app.logger.disabled = True; ROWS = []
@app.route("/finance/hub/cash/day-entry", methods=["POST"])
def cash():
    ROWS.append(dict(request.form) or request.get_json()); return jsonify(ok=True, n=len(ROWS))
@app.route("/finance/hub/cash/other", methods=["POST"])
def other():
    ROWS.append("other"); return jsonify(ok=True)
@app.route("/finance/hub/cash")
def page():
    return '<html><body><form method="post" action="/finance/hub/cash/day-entry"><input name="amt"></form></body></html>'
@app.route("/finance/hub/fetchpage")
def fpage():
    return '<html><body><script src="x.js"></script><p>saves through /finance/hub/cash/day-entry by fetch</p></body></html>'
@app.route("/finance/hub/plain")
def plain():
    return '<html><body><form method="post" action="/finance/hub/cash/other"></form></body></html>'
O.init(app, lambda: "darpan")
c = app.test_client()
ok("H02 before cover(): the door is not covered, a key changes nothing (two posts, two rows)",
   not O.covered("/finance/hub/cash/day-entry") and
   c.post("/finance/hub/cash/day-entry", data={"amt": "5", "_once": "A" * 20}).status_code == 200 and
   c.post("/finance/hub/cash/day-entry", data={"amt": "5", "_once": "A" * 20}).status_code == 200 and len(ROWS) == 2, ROWS)
ok("H03 a bad pattern is refused, nothing added", O.cover("/finance/hub/x") is False and O.cover(r"^(?P<a>x)$") is False and O.EXTRA == [])
ok("H04 cover() takes an anchored pattern and its mark", O.cover(r"^/finance/hub/cash/day-entry$", marks=("/finance/hub/cash/day-entry",), owner="sanj") is True)
O.cover(r"^/finance/hub/cash/day-entry$", marks=("/finance/hub/cash/day-entry",), owner="sanj")
ok("H05 the same pattern twice counts once", len(O.EXTRA) == 1 and O.MARKS.count("/finance/hub/cash/day-entry") == 1, O.EXTRA)
ok("H06 now covered; the parent's own doors still covered; others not",
   O.covered("/finance/hub/cash/day-entry") and O.covered("/finance/petty/save") and not O.covered("/finance/hub/cash/other"))
del ROWS[:]
r1 = c.post("/finance/hub/cash/day-entry", data={"amt": "7", "_once": "B" * 20})
r2 = c.post("/finance/hub/cash/day-entry", data={"amt": "7", "_once": "B" * 20})
ok("H07 a form sent twice with its key is written once; the second gets the first answer back (X-Once: replayed)",
   len(ROWS) == 1 and r2.headers.get("X-Once") == "replayed" and r2.get_json() == r1.get_json(), (ROWS, r2.headers.get("X-Once")))
r3 = c.post("/finance/hub/cash/day-entry", json={"amt": 9}, headers={"X-Once": "C" * 20})
r4 = c.post("/finance/hub/cash/day-entry", json={"amt": 9}, headers={"X-Once": "C" * 20})
ok("H08 a fetch sent twice with X-Once is written once", len(ROWS) == 2 and r4.headers.get("X-Once") == "replayed", ROWS)
r5 = c.post("/finance/hub/cash/day-entry", json={"amt": 10}, headers={"X-Once": "C" * 20})
ok("H09 the same key with other details: 409, nothing written", r5.status_code == 409 and len(ROWS) == 2)
c.post("/finance/hub/cash/day-entry", data={"amt": "11"}); c.post("/finance/hub/cash/day-entry", data={"amt": "11"})
ok("H10 without a key, as before (two posts, two rows)", len(ROWS) == 4)
pg = c.get("/finance/hub/cash").get_data(as_text=True)
ok("H11 the covered page's form gains its hidden key", re.search(r'action="/finance/hub/cash/day-entry"><input type="hidden" name="_once" value="[\w-]{20,}"', pg), pg[:300])
fp = c.get("/finance/hub/fetchpage").get_data(as_text=True)
m = re.search(r"var R=/(.*?)/;function k", fp)
ok("H12 a page carrying the mark gains the fetch wrapper, which knows the new door and the parent's", m and "hub" in m.group(1) and "petty" in m.group(1), fp[:300])
pl = c.get("/finance/hub/plain").get_data(as_text=True)
ok("H13 a page saving to an uncovered door is untouched", "_once" not in pl and "s1652once" not in pl, pl)
node = shutil.which("node")
if node and m:
    js = ("var R=/%s/; var a=['/finance/hub/cash/day-entry','/finance/petty/save','/finance/slips/desk/api/save'],b=['/finance/hub/cash/other','/finance/x'];"
          "console.log(a.every(function(x){return R.test(x)}) && !b.some(function(x){return R.test(x)}) ? 'JSOK' : 'JSBAD')") % m.group(1)
    out = subprocess.run([node, "-e", js], capture_output=True, text=True, timeout=30).stdout
    ok("H14 the browser's regular expression reads it (node)", "JSOK" in out, out)
else:
    ok("H14 the browser's regular expression reads it (checked by Python's reading of the same text)", m and re.compile(m.group(1).replace("\\/", "/")).match("/finance/hub/cash/day-entry"))
shutil.rmtree(W, ignore_errors=True)
print("RESULT walk_s1659 %d/%d" % (sum(res), len(res)))
