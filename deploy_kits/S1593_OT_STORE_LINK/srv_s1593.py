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
OWN = [{"key": "ots:1", "name": "K-wire 1.6", "cat": "\u0907\u092e\u094d\u092a\u094d\u0932\u093e\u0902\u091f \u0914\u0930 K-wire", "have": 20, "nearest_expiry": "", "place": "x"},
       {"key": "ots:16", "name": "Kitapill (ketamine) vial", "cat": "\u0926\u0935\u093e \u0914\u0930 \u0907\u0902\u091c\u0947\u0915\u094d\u0936\u0928", "have": 2, "nearest_expiry": "2026-12", "place": ""},
       {"key": "ots:88", "name": "Ethilon 3338P (1)", "cat": "\u091f\u093e\u0901\u0915\u0947", "have": 4, "nearest_expiry": "", "place": ""},
       {"key": "ots:42", "name": "DNS 500 ml", "cat": "IV \u092b\u093c\u094d\u0932\u0942\u0907\u0921", "have": 6, "nearest_expiry": "", "place": ""},
       {"key": "ots:148", "name": "Gloves ortho No.7.5", "cat": "\u0926\u0938\u094d\u0924\u093e\u0928\u0947, \u092e\u093e\u0938\u094d\u0915, \u0915\u0948\u092a", "have": 10, "nearest_expiry": "", "place": ""}]
@app.route("/scanapp/ot/store/api/counts")
def counts():
    if MODE == "off": return Response("no", status=502)
    c = sqlite3.connect(DB); ids = {r[1]: r[0] for r in c.execute("SELECT id,name FROM otl_item")}
    made = [("Syringe 10 ml", 3, "2027-02-28"), ("IV set", 25, ""), ("Avil", 9, ""), ("Betadine scrub", 0, ""), ("Butrum 2 mg", 2, "")]
    return jsonify(ok=True, version="S1577", library_version=1, own=OWN,
                   items=[{"item_id": ids[n], "name": n, "unit": "piece", "have": h, "nearest_expiry": e, "places": ["box A"], "lines": [{}]} for n, h, e in made])
app.run(port=int(sys.argv[3]))
