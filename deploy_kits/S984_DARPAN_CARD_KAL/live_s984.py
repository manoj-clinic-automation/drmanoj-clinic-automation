"""live_s984.py -- kit S984: the card's OTHER fields on the real days of a COPY, old files vs new. Counts only.
   run <finance dir> <db copy> <out.json>   |   compare <old.json> <new.json>"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != HERE]
if sys.argv[1] == "compare":
    a, b = (json.load(open(p)) for p in sys.argv[2:4])
    d = [k for k in a if a.get(k) != b.get(k)]
    print("LIVE-SHAPE same=%s days=%d differ=%d" % (not d and set(a) == set(b), len(a), len(d))); sys.exit(0)
TGT, DBP, OUT = sys.argv[2:5]
sys.path.insert(0, TGT)
import sqlite3, flask, darpan_app as A                               # noqa: E401,E402
def con():
    c = sqlite3.connect("file:%s?mode=ro" % DBP, uri=True); c.row_factory = sqlite3.Row; return c
A._db = con; A._require = lambda *a, **k: ("manoj", None); A.ensure_schema = lambda c: None
app = flask.Flask("live_s984"); out = {}
for (iso,) in con().execute("SELECT business_date FROM day_entry WHERE unit='medical' ORDER BY business_date DESC LIMIT 45"):
    with app.test_request_context("/finance/darpan/api/card?date=" + iso):
        r = A.api_card(); r = r[0] if isinstance(r, tuple) else r; j = r.get_json()
    j.pop("net_cash_p", None); j.pop("kit_s984", None); u = j.pop("upi", {}) or {}
    j["upi_bills"] = u.get("bills"); out[iso] = j
json.dump(out, open(OUT, "w"), sort_keys=True, default=str)
print("RUN ok=1 days=%d" % len(out))
