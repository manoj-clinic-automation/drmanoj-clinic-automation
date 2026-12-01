"""S1026 walk: python walk_s1026.py <dir with the five files> [<dir with the five FROM files>]
A made-up records module, no database, no network, no push. The control: run it on the FROM files -- it must go RED."""
import importlib.util, os, re, sys, types
from flask import Flask, Blueprint, Response, jsonify, request
D = sys.argv[1]; L = sys.argv[2] if len(sys.argv) > 2 else ""
res = []
def ok(name, cond):
    res.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name)
def rd(d, n):
    with open(os.path.join(d, n), encoding="utf-8") as fh:
        return fh.read()
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m
# ---------------------------------------------------------------- check_screens: the go door, the hook, the bar's button
fake = types.ModuleType("records")
fake.bp = Blueprint("records", "records"); fake.CP = "/finance/checks"; fake.P = "/finance/records"; fake.ANS_EN = {}
fake.check_items = lambda con: []; fake._floor_items = lambda con, u, items: items
ST = {"who": "alisha"}
fake._who = lambda u: (u or {}).get("user", ""); fake._db = lambda: object(); fake.setting = lambda con, k: ""
dm = types.ModuleType("desk_money"); dm.owner_logins = lambda con: ["manoj"]; sys.modules["desk_money"] = dm
cs = load("check_screens", os.path.join(D, "check_screens.py")); cs.attach(fake)
cs.api_mine = lambda: jsonify(ok=True, open=3, text="Check karein: X-ray photo 2 · Lab report 1 baaki")
cs._json_gate = lambda: ({"user": ST["who"], "roles": ["maker"]}, None)
PAGE = "<!doctype html><html><body><h1>x</h1></body></html>"
for rt in ("/finance/checks", "/finance/checks/", "/finance/slips/pending", "/finance/slips/desk", "/finance/twice", "/finance/bad"):
    fake.bp.add_url_rule(rt, "p" + str(abs(hash(rt))), (lambda rt=rt: Response(
        PAGE.replace("</body>", '<script src="/finance/checks/go.js" defer></script></body>') if request.args.get("tw") else PAGE,
        mimetype="text/html")), methods=["GET", "POST"])
fake.bp.add_url_rule("/finance/gz", "gz", lambda: Response(PAGE, mimetype="text/html", headers={"Content-Encoding": "gzip"}))
fake.bp.add_url_rule("/finance/js", "js", lambda: jsonify(a=1))
fake.bp.add_url_rule("/finance/e404", "e404", lambda: Response(PAGE, status=404, mimetype="text/html"))
fake.bp.add_url_rule("/finance/txt", "txt", lambda: Response(PAGE, mimetype="text/plain"))
app = Flask("w"); app.register_blueprint(fake.bp); c = app.test_client()
GO = '<script src="/finance/checks/go.js" defer></script>'; BAR = '<script src="/finance/checks/bar.js" defer></script>'
g = lambda u: c.get(u).get_data(as_text=True)
b = g("/finance/checks?go=first")
ok("01 Check karein ?go=first: the go tag once, before </body>", b.count(GO) == 1 and b.endswith(GO + "</body></html>"))
ok("02 Check karein/ ?go=kal: the go tag", GO in g("/finance/checks/?go=kal"))
b = g("/finance/slips/pending?t=xray&go=first")
ok("03 Report baaki ?t=xray&go=first: the go tag once (and the bar's)", b.count(GO) == 1 and BAR in b)
ok("04 no go: no go tag (Check karein, Report baaki)", GO not in g("/finance/checks") and GO not in g("/finance/slips/pending?t=xray"))
ok("05 an unknown go word: no go tag", GO not in g("/finance/checks?go=1") and GO not in g("/finance/checks?go=%3Cx%3E"))
ok("06 another page with go=first: no go tag, the bar as before", GO not in g("/finance/slips/desk?go=first") and BAR in g("/finance/slips/desk?go=first"))
ok("07 Check karein still carries no bar", BAR not in g("/finance/checks?go=first"))
ok("08 POST untouched", GO not in c.post("/finance/checks?go=first").get_data(as_text=True))
ok("09 HEAD untouched", GO not in c.head("/finance/checks?go=first").get_data(as_text=True))
ok("10 never twice", g("/finance/checks?go=first&tw=1").count(GO) == 1)
r = c.get("/finance/checks/go.js")
ok("11 go.js served as javascript, the block's own script", r.status_code == 200 and "javascript" in r.mimetype and r.get_data(as_text=True) == getattr(cs, "S1026_JS", None))
d = c.get("/finance/checks/api/bar").get_json()
ok("12 the bar's button opens at the item; the words as before", d.get("go") == "/finance/checks?go=first" and d["big"] == "Check karein: 3 kaam baaki" and d["btn"] == "Kholo ›" and d["bar"])
ST["who"] = "manoj"; ok("13 the owner: still no bar", c.get("/finance/checks/api/bar").get_json()["bar"] is False); ST["who"] = "alisha"
rules = {x.endpoint for x in app.url_map.iter_rules()}
ok("14 the old doors and the bar still there", {"records.s757_mine", "records.s757_answer", "records.s1022_bar", "records.s1022_bar_js"} <= rules)
T = getattr(cs, "S1026_TAG", GO); cs.S1026_TAG = "₹"; r = c.get("/finance/checks?go=first")
ok("15 a fault in the hook: the page as it was", r.status_code == 200 and r.get_data(as_text=True) == PAGE); cs.S1026_TAG = T
ok("16 gzip / JSON / 404 / text untouched", GO not in c.get("/finance/gz?go=first").get_data(as_text=True) and c.get("/finance/js?go=first").get_json() == {"a": 1}
   and GO not in g("/finance/e404?go=first") and GO not in g("/finance/txt?go=first"))
J = cs.S1022_JS
ok("19 bar.js: under a page's header only when its tag asks (data-after); otherwise body's top as before",
   J.count("data-after") == 2 and 'b.style.zIndex="1";af.parentNode.insertBefore(b,af.nextSibling)' in J and "else document.body.insertBefore(b,document.body.firstChild);" in J and J.count("insertBefore(b,") == 2)
ok("19b the words over Aur sawaal no longer name WhatsApp", "pehle jaise. <a" in cs.STAFF_PAGE and "WhatsApp, X-ray file nahi aayi" not in cs.STAFF_PAGE)
S = getattr(cs, "S1026_JS", "")
ok("17 go.js reads no ID: only the go word from the address", "go=(first|kal)" in S and "clinic" not in S.lower())
if L:
    ok("18 check_screens: the live bytes, then the block", rd(D, "check_screens.py").startswith(rd(L, "check_screens.py")))
# ---------------------------------------------------------------- portal: the bar on the home
src = rd(D, "portal.py"); m = re.search(r"(# =+ S1026 .*?)\nif __name__ == \"__main__\":", src, re.S)
ok("20 portal: the S1026 block stands just before __main__", bool(m))
pa = Flask("p"); ns = {"app": pa, "request": request}
if m:
    exec(compile(m.group(1), "portal_block", "exec"), ns)
HOME = "<html><body><div>tiles</div></body></html>"
pa.add_url_rule("/portal", "home", lambda: HOME, methods=["GET", "POST"]); pa.add_url_rule("/portal/", "home2", lambda: HOME)
pa.add_url_rule("/portal/login", "login", lambda: HOME); pa.add_url_rule("/portal/r", "r", lambda: ("", 302, {"Location": "/portal/login"}))
pa.add_url_rule("/portal/forms", "forms", lambda: HOME)
pc = pa.test_client(); pg = lambda u: pc.get(u).get_data(as_text=True)
PB = '<script src="/finance/checks/bar.js" data-after=".topbar" defer></script>'
ok("21 portal home: the bar tag (under its header) once, before </body>", pg("/portal").count(PB) == 1 and pg("/portal").endswith(PB + "</body></html>") and PB in pg("/portal/"))
lg = pg("/portal/login")
ok("21b the sign-in page forgets the last bar (one line), and carries no bar", lg.count('sessionStorage.removeItem("ckbar1")') == 1 and "bar.js" not in lg)
ok("22 portal: other pages, POST, redirect untouched", "bar.js" not in pg("/portal/forms") and "ckbar1" not in pg("/portal/forms")
   and BAR not in pc.post("/portal").get_data(as_text=True) and pc.get("/portal/r").status_code == 302)
if m:
    ns["S1026_PORTAL_TAG"] = "₹"; r = pc.get("/portal"); ok("23 portal: a fault in the hook, the home as it was", r.status_code == 200 and r.get_data(as_text=True) == HOME)
if L:
    ok("24 portal: the live bytes with only the block put in", src.replace(m.group(1) + "\n", "", 1) == rd(L, "portal.py") if m else False)
# ---------------------------------------------------------------- the pushes: no ID in any link, each opens at the item
os.environ["XN_STATE"] = "/nonexistent/x"; sys.path.insert(0, D)
nu = load("xray_photo_nudge_w", os.path.join(D, "xray_photo_nudge.py"))
got = []
nu.send(nu.cards(2, 1, 5), pusher=lambda w, p: (got.append(p["url"]), (1, 0))[1])
ok("30 15:00/18:00 push: Report baaki's X-ray list at the item", got and set(got) == {"/finance/slips/pending?t=xray&go=first"})
dmx = load("xray_day_messages_w", os.path.join(D, "xray_day_messages.py"))
seen = {}
def fake_run(mode, dry=False, pusher=None):
    return dmx.send({"staff": ("t", "b"), "owner": ("t", "b")}, pusher=lambda w, p: (seen.setdefault((mode, w), p["url"]), (1, 0))[1])
CAP = {}
def cap_run(mode, dry=False, pusher=None):
    CAP.update(mode=mode, dry=dry, pusher=pusher); return 7
real_before = getattr(dmx, "_s1026_run_before", None); dmx._s1026_run_before = cap_run
PU = object(); rv = dmx.run("evening", dry=True, pusher=PU) if real_before else None
ok("36 the day messages' run passes mode, dry and pusher through and returns the original's answer",
   rv == 7 and CAP == {"mode": "evening", "dry": True, "pusher": PU} and real_before is not None and real_before.__name__ == "run")
dmx._s1026_run_before = fake_run
for mo in ("morning", "evening"):
    try:
        dmx.run(mo)
    except Exception as e:                                # noqa: BLE001
        seen[(mo, "err")] = repr(e)
stf = [w for w in dmx.RECEPTION][:1]; own = [w for w in dmx.OWNER][:1]
ok("31 09:30 staff message: Check karein at the Kal ki X-ray card", stf and seen.get(("morning", stf[0])) == "/finance/checks?go=kal")
ok("32 19:00 staff message: Report baaki's X-ray list at the item", stf and seen.get(("evening", stf[0])) == "/finance/slips/pending?t=xray&go=first")
ok("33 his message: his X-ray check page as before", own and seen.get(("morning", own[0])) == "/finance/records/xray-check")
allu = got + list(seen.values())
ok("34 no digit in any push link (no patient ID)", allu and not any(re.search(r"\d", u) for u in allu))
for n in ("xray_photo_nudge.py", "xray_day_messages.py"):
    t = rd(D, n); ok("35 %s: the block before __main__, __main__ last" % n, "S1026" in t and t.index("S1026") < t.index('if __name__ == "__main__":') and t.count('if __name__ == "__main__":') == 1)
# ---------------------------------------------------------------- his console line
oc = rd(D, "owner_console.py")
ok("40 console: the Check karein line opens at the item", oc.count('href="/finance/checks?go=first", link="Check karein")') == 1 and 'href="/finance/checks", link="Check karein")' not in oc)
if L:
    a, b2 = rd(L, "owner_console.py").splitlines(), oc.splitlines()
    ok("41 console: only that one line changed", len(a) == len(b2) and sum(1 for x, y in zip(a, b2) if x != y) == 1)
bad = sum(1 for _, x in res if not x)
print("RESULT %d/%d %s" % (len(res) - bad, len(res), "GREEN" if not bad else "RED"))
sys.exit(1 if bad else 0)
