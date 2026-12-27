#!/usr/bin/env python3
"""walk_s1694.py -- S1694_BACK_FORTH (the parent, S804, 27-Dec-2026): home_frame's Back / Home / Forward on a loopback Flask app (owner / staff /
lab staff / Dr Bhawna / his tiles / JSON / POST / the switch) and the login walk's way-back test. The page script's taps (Back to the screen before,
Forward only when there is one, Back from the first screen goes home, inside a frame no pill) were walked in a real browser at the build, 19/19.
    walk_s1694.py <home_frame.py> <login_walk.py>        Last line: RESULT walk_s1694 n/m."""
import importlib.util, os, shutil, sys, tempfile
HF, LW = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
W = tempfile.mkdtemp(prefix="w1694_"); res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  -- " + str(w)[:200]))
def fin():
    shutil.rmtree(W, ignore_errors=True); print("RESULT walk_s1694 %d/%d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)
os.environ["S1694_OFF"] = os.path.join(W, "OFF_S1694"); os.environ["HOME_FRAME_REFUSED"] = os.path.join(W, "refused.log")
for k in ("S1618", "S1403", "S1421", "S1353", "S1476", "S1332", "S1321", "S1533", "S1661", "S1369_BAR"):
    os.environ[k + "_OFF"] = os.path.join(W, "never_" + k)
s = importlib.util.spec_from_file_location("hf1694", HF); H = importlib.util.module_from_spec(s); s.loader.exec_module(H)
ok("N01 the strip is there", hasattr(H, "owner_nav") and hasattr(H, "nav_js"))
if not hasattr(H, "owner_nav"):
    fin()
ok("N02 the script carries no second closing tag", H.nav_js().lower().count("</script") == 1)
from flask import Flask, jsonify, request
app = Flask("w1694"); WHO = {"u": "manoj"}
PAGE = "<html><head><title>Morning match</title></head><body><h1>x</h1></body></html>"
for rule in ("/finance/x", "/finance/lab", "/portal", "/portal/console", "/finance/physio"):
    app.add_url_rule(rule, rule, lambda: PAGE)
app.add_url_rule("/finance/j", "j", lambda: jsonify(ok=True))
app.add_url_rule("/finance/p", "p", lambda: PAGE, methods=["POST"])
app.after_request(lambda r: H.after(r, request, lambda: WHO["u"], "finance" if request.path.startswith("/finance") else "portal"))
c = app.test_client()
def get(u, p):
    WHO["u"] = u; return c.get(p).get_data(as_text=True)
t = get("manoj", "/finance/x")
ok("N03 his page: Back, Home and Forward in one pill, once", t.count('id="s1694nav"') == 1 and "s1694b" in t and "s1694f" in t and "Home</a>" in t, t[:300])
ok("N04 his page: the trail script once", t.count('id="s1694js"') == 1)
ok("N05 Forward starts hidden", 'class="s1694f" role="button" style="' in t and "display:none" in t.split('class="s1694f"')[1][:400])
ok("N06 his pop-up answers still there (S1661)", 'id="s1661dlg"' in t)
ok("N07 his portal pages too", 'id="s1694nav"' in get("manoj", "/portal/console"))
ok("N08 not on his tiles", 'id="s1694nav"' not in get("manoj", "/portal"))
WHO["u"] = "manoj"
ok("N09 JSON untouched", c.get("/finance/j").get_json() == {"ok": True})
ok("N10 a save's answer untouched", 's1694' not in c.post("/finance/p").get_data(as_text=True))
t = get("shavez", "/finance/x")
ok("N11 Shavez: Wapas, Home, Aage in his own bar", "s1353bar" in t and "Wapas" in t and "Aage" in t and 'aria-label="Home"' in t, t[:300])
ok("N12 Shavez: no owner pill", 'id="s1694nav"' not in t)
t = get("sukhveer", "/finance/lab")
ok("N13 lab staff: Wapas on the green bar", "s1332bar" in t and "Wapas" in t)
t = get("bhawna", "/finance/physio")
ok("N14 Dr Bhawna: Back in English", "s1321bar" in t and "&#8249; Back" in t)
open(os.environ["S1694_OFF"], "w").close()
t = get("manoj", "/finance/x"); t2 = get("shavez", "/finance/x")
ok("N15 switched off: no pill, Shavez's old Portal button back", 's1694' not in t and "&#8592; Portal" in t2 and 's1694' not in t2)
os.remove(os.environ["S1694_OFF"])
s = importlib.util.spec_from_file_location("lw1694", LW); L = importlib.util.module_from_spec(s); s.loader.exec_module(L)
ok("N16 the walk asks for a way back", hasattr(L, "has_way_back"))
if hasattr(L, "has_way_back"):
    ok("N17 the strip counts", L.has_way_back(get("manoj", "/finance/x")))
    ok("N18 a page's own back link counts", L.has_way_back("<a class='back' href='/finance/aaj'>x</a>"))
    ok("N19 a bare page does not", not L.has_way_back(PAGE))
fin()
