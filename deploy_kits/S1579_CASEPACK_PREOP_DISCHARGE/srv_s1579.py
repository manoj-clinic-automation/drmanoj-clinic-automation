import sys, sqlite3
sys.path.insert(0, "/home/claude/s765/kit")
from flask import Flask, g, Response
import ot_library as L
app = Flask("finance_app"); PAGE = sys.argv[1]; DB = sys.argv[2]; MODE = {"lib": sys.argv[4] if len(sys.argv) > 4 else "on"}
@app.teardown_appcontext
def _c(e=None):
    c = g.pop("c", None)
    if c: c.close()
def db():
    if "c" not in g: g.c = sqlite3.connect(DB)
    return g.c
L.init(app, db, lambda *a, **k: ({"user": "manoj"}, None), lambda: {"user": "manoj", "role": "doctor"})
if MODE["lib"] == "off":
    app.view_functions["ot_library.s1575_state"] = lambda: (Response("no", status=503))
@app.route("/portal/casepack")
def p():
    return Response(open(PAGE, encoding="utf-8").read(), mimetype="text/html")
app.run(port=int(sys.argv[3]))
