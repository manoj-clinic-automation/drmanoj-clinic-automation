import sys, sqlite3, json
sys.path.insert(0, "/home/claude/s765/k5"); sys.path.insert(1, "/home/claude/s765/kit")
from flask import Flask, g, Response, jsonify
import ot_library as L
app = Flask("finance_app"); PAGE = sys.argv[1]; DB = sys.argv[2]; MODE = sys.argv[4] if len(sys.argv) > 4 else "on"
@app.teardown_appcontext
def _c(e=None):
    c = g.pop("c", None)
    if c: c.close()
def db():
    if "c" not in g: g.c = sqlite3.connect(DB)
    return g.c
_c0 = sqlite3.connect(DB)
if not _c0.execute("SELECT 1 FROM sqlite_master WHERE name='otl_item'").fetchone():
    _c0.executescript(L.SCHEMA); L._seed(_c0)
    _c0.execute("UPDATE otl_item SET generic='tazobactum Piperacillin 4.5', brand_tpa='Vintaz 4.5', brand_package='Vintaz 4.5' WHERE name='Vintaz P 4.5'")   # his 03:32 edit, as live
    _c0.commit()
_c0.close()
L.init(app, db, lambda *a, **k: ({"user": "manoj"}, None), lambda: {"user": "manoj", "role": "doctor"})
@app.route("/portal/casepack")
def p():
    return Response(open(PAGE, encoding="utf-8").read(), mimetype="text/html")
@app.route("/scanapp/ot/store/api/counts")
def counts():
    if MODE == "off": return Response("no", status=502)
    c = sqlite3.connect(DB); ids = {r[1]: r[0] for r in c.execute("SELECT id,name FROM otl_item")}
    made = [("Syringe 10 ml", 3, "2027-02-28"), ("IV set", 25, ""), ("Avil", 9, ""), ("Betadine scrub", 0, ""), ("Butrum 2 mg", 2, "")]
    return jsonify(ok=True, version="S1577", library_version=1, own=[{"key": "ots:1", "name": "K-wire 1.6", "cat": "K-wire", "have": 20, "nearest_expiry": "", "place": "x"}],
                   items=[{"item_id": ids[n], "name": n, "unit": "piece", "have": h, "nearest_expiry": e, "places": ["box A"], "lines": [{}]} for n, h, e in made])
app.run(port=int(sys.argv[3]))
