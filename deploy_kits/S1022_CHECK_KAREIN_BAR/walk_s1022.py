"""S1022 walk: python walk_s1022.py <check_screens.py> [<the live check_screens.py>] -- a made-up records module, no database, no network."""
import importlib.util, json, sys, types
from flask import Flask, Blueprint, Response, jsonify
path = sys.argv[1]
res = []
def ok(name, cond):
    res.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name)
fake = types.ModuleType("records")
fake.bp = Blueprint("records", "records"); fake.CP = "/finance/checks"; fake.P = "/finance/records"
fake.ANS_EN = {}
OTH = {"items": []}
fake.check_items = lambda con: OTH["items"]
fake._floor_items = lambda con, u, items: items
STATE = {"who": "shavez", "setting": "", "doctor": False}
fake._who = lambda u: (u or {}).get("user", "")
fake._db = lambda: object()
fake.setting = lambda con, k: STATE["setting"] if k == "checks.bar" else ""
dm = types.ModuleType("desk_money"); dm.owner_logins = lambda con: ["manoj"]; sys.modules["desk_money"] = dm
spec = importlib.util.spec_from_file_location("check_screens", path)
cs = importlib.util.module_from_spec(spec); sys.modules["check_screens"] = cs; spec.loader.exec_module(cs)
cs.attach(fake)
MINE = {"r": {"ok": True, "open": 4, "text": "Check karein: X-ray photo 2 · Lab report 1 · X-ray parchi 1 baaki"}, "deny": False}
def fake_mine():
    if MINE["deny"]:
        return (jsonify(ok=False, error="not_permitted"), 403)
    return jsonify(**MINE["r"])
def fake_gate():
    if MINE["deny"]:
        return None, (jsonify(ok=False), 403)
    return {"user": STATE["who"], "roles": ["checker"] if STATE["doctor"] else ["maker"]}, None
cs.api_mine = fake_mine; cs._json_gate = fake_gate
PAGE = "<!doctype html><html><body><h1>Parchi desk</h1></body></html>"
@fake.bp.route("/finance/slips/desk")
def desk(): return Response(PAGE, mimetype="text/html")
@fake.bp.route("/finance/aaj")
def aaj(): return Response(PAGE.replace("Parchi desk", "Aaj ka kaam"), mimetype="text/html")
@fake.bp.route("/finance/checks")
def ck(): return Response(PAGE, mimetype="text/html")
@fake.bp.route("/finance/records/xray-check2")
def xc(): return Response(PAGE, mimetype="text/html")
@fake.bp.route("/finance/j")
def j(): return jsonify(a=1)
@fake.bp.route("/finance/nobody")
def nb(): return Response("<p>part</p>", mimetype="text/html")
@fake.bp.route("/finance/gz")
def gz():
    r = Response(PAGE, mimetype="text/html"); r.headers["Content-Encoding"] = "gzip"; return r
@fake.bp.route("/finance/e404")
def e404(): return Response(PAGE, status=404, mimetype="text/html")
@fake.bp.route("/finance/post", methods=["POST"])
def post(): return Response(PAGE, mimetype="text/html")
@fake.bp.route("/finance/twice")
def twice(): return Response(PAGE.replace("</body>", '<script src="/finance/checks/bar.js" defer></script></body>'), mimetype="text/html")
@fake.bp.route("/finance/bad")
def bad(): return Response(PAGE, mimetype="text/html")
@fake.bp.route("/finance/txt")
def txt(): return Response(PAGE, mimetype="text/plain")
app = Flask("w"); app.register_blueprint(fake.bp)
@app.route("/portal")
def portal(): return Response(PAGE, mimetype="text/html")
c = app.test_client()
TAG = '<script src="/finance/checks/bar.js" defer></script>'
g = lambda u: c.get(u).get_data(as_text=True)
ok("01 staff page gets the tag once, before </body>", g("/finance/slips/desk").count(TAG) == 1 and g("/finance/slips/desk").endswith(TAG + "</body></html>"))
ok("02 Aaj ka kaam gets the tag", TAG in g("/finance/aaj"))
ok("03 Check karein itself: no tag", TAG not in g("/finance/checks"))
ok("04 his X-ray check page: no tag", TAG not in g("/finance/records/xray-check2"))
ok("05 JSON untouched", c.get("/finance/j").get_json() == {"a": 1})
ok("06 page with no </body> untouched", g("/finance/nobody") == "<p>part</p>")
ok("07 gzip untouched", TAG not in c.get("/finance/gz").get_data(as_text=True))
ok("08 404 untouched", TAG not in g("/finance/e404"))
ok("09 POST untouched", TAG not in c.post("/finance/post").get_data(as_text=True))
ok("10 never twice", g("/finance/twice").count(TAG) == 1)
ok("11 outside /finance/: untouched", TAG not in g("/portal"))
r = c.get("/finance/checks/bar.js")
ok("12 bar.js served as javascript, the block's own script", r.status_code == 200 and "javascript" in r.mimetype and r.get_data(as_text=True) == cs.S1022_JS and "__ckbar" in cs.S1022_JS)
a = lambda: c.get("/finance/checks/api/bar").get_json()
d = a(); ok("13 staff, 4 open: bar on, Hindi words", d["bar"] and d["big"] == "Check karein: 4 kaam baaki" and d["small"] == "X-ray photo 2 · Lab report 1 · X-ray parchi 1" and d["btn"] == "Kholo ›" and d["go"] == "/finance/checks")
STATE["who"] = "Manoj"; ok("14 the owner: no bar", a()["bar"] is False); STATE["who"] = "shavez"
MINE["r"] = {"ok": True, "open": 0, "text": ""}; ok("15 nothing open: no bar", a()["bar"] is False)
MINE["r"] = {"ok": True, "open": 2, "text": "Check karein: 2 X-ray photos"}; STATE["doctor"] = True
d = a(); ok("16 a doctor: English words", d["bar"] and d["big"] == "Check karein: 2 open" and d["btn"] == "Open ›" and d["small"] == "2 X-ray photos"); STATE["doctor"] = False
MINE["deny"] = True; d = a(); ok("17 no Check karein door: ok false, no bar", d["ok"] is False and d["bar"] is False); MINE["deny"] = False
STATE["setting"] = "off"; ok("18 switch checks.bar=off: no bar", a()["bar"] is False); STATE["setting"] = ""
cs.api_mine = lambda: 1 / 0; d = c.get("/finance/checks/api/bar"); ok("19 a fault in api/mine: 200, no bar", d.status_code == 200 and d.get_json()["bar"] is False); cs.api_mine = fake_mine
rules = {r.endpoint for r in app.url_map.iter_rules()}
ok("20 the old doors still there", {"records.s757_mine", "records.s757_answer", "records.s757_owner", "records.s1022_bar"} <= rules)
ok("24 HEAD untouched", TAG not in c.head("/finance/slips/desk").get_data(as_text=True))
CALLS = {"n": 0}
def counted():
    CALLS["n"] += 1; return fake_mine()
cs.api_mine = counted; STATE["who"] = "manoj"; a(); STATE["who"] = "shavez"; STATE["setting"] = "off"; a(); STATE["setting"] = ""
ok("25 the owner and the switch never run api/mine", CALLS["n"] == 0); a(); ok("26 staff run it once", CALLS["n"] == 1); cs.api_mine = fake_mine
MINE["r"] = {"ok": True, "open": 4, "text": "Check karein: X-ray photo 2 · Lab report 1 · X-ray parchi 1 baaki"}
OTH["items"] = [{"kind": "blood_noreport"}, {"kind": "xray_file"}, {"kind": "whatsapp"}]
d = a(); ok("27 reception's older items counted (not the X-ray files)", d["open"] == 6 and d["small"].endswith(" · Aur sawaal 2") and d["big"] == "Check karein: 6 kaam baaki")
MINE["r"] = {"ok": True, "open": 0, "text": ""}; d = a(); ok("28 only older items: the bar still on", d["bar"] and d["open"] == 2 and d["small"] == "Aur sawaal 2")
fake.check_items = lambda con: 1 / 0; d = a(); ok("29 a fault in the older list: the screens' count alone", d["open"] == 0 and d["bar"] is False)
fake.check_items = lambda con: OTH["items"]; OTH["items"] = []
MINE["r"] = {"ok": True, "open": 4, "text": "Check karein: X-ray photo 2 · Lab report 1 · X-ray parchi 1 baaki"}
ok("22 text/plain with </body> untouched", TAG not in g("/finance/txt"))
cs.S1022_TAG = "\u20b9"; r = c.get("/finance/slips/desk"); ok("23 a fault in the hook: the page as it was", r.status_code == 200 and r.get_data(as_text=True) == PAGE); cs.S1022_TAG = TAG
src = open(path, encoding="utf-8").read()
ok("21 the file above the block is the live bytes", src.startswith(open(sys.argv[2], encoding="utf-8").read()) if len(sys.argv) > 2 else True)
bad = sum(1 for _, x in res if not x)
print("RESULT %d/%d %s" % (len(res) - bad, len(res), "GREEN" if not bad else "RED"))
sys.exit(1 if bad else 0)
