#!/usr/bin/env python3
"""walk_s1700.py -- S1700_BARS_EVERY_LOGIN (the parent, S804): every staff login gets a bar (finance, portal, register); the owner keeps his pill;
the named bars unchanged; the switch.   walk_s1700.py <home_frame.py>     Last line: RESULT walk_s1700 n/m"""
import importlib.util, os, shutil, sys, tempfile
HF = os.path.abspath(sys.argv[1]); W = tempfile.mkdtemp(prefix="w1700_"); res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  -- " + str(w)[:200]))
def fin():
    shutil.rmtree(W, ignore_errors=True); print("RESULT walk_s1700 %d/%d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)
os.environ["S1694_OFF"] = os.path.join(W, "OFF_S1694"); os.environ["HOME_FRAME_REFUSED"] = os.path.join(W, "refused.log")
for k in ("S1618", "S1403", "S1421", "S1353", "S1476", "S1332", "S1321", "S1533", "S1661", "S1369_BAR"):
    os.environ[k + "_OFF"] = os.path.join(W, "never_" + k)
s = importlib.util.spec_from_file_location("hf1700", HF); H = importlib.util.module_from_spec(s); s.loader.exec_module(H)
ok("F01 the fallback is there", hasattr(H, "_fallback"))
if not hasattr(H, "_fallback"):
    fin()
from flask import Flask, request
WHO = {"u": ""}
PAGE = "<html><head><title>Amir ka kaam</title></head><body><h1>x</h1></body></html>"
apps = {}
for name, rules in (("finance", ("/finance/amir", "/finance/lab/c", "/finance/stock/page/amir", "/finance/mine")), ("portal", ("/portal/console/staff", "/portal/")), ("register", ("/", "/me", "/register/login"))):
    a = Flask("w1700" + name)
    for r in rules:
        a.add_url_rule(r, r, lambda: PAGE)
    a.after_request(lambda resp, n=name: H.after(resp, request, lambda: WHO["u"], n))
    apps[name] = a.test_client()
def get(app, u, p):
    WHO["u"] = u; return apps[app].get(p).get_data(as_text=True)
t = get("finance", "amir", "/finance/amir")
ok("F02 Amir: Wapas, Home, Aage and his name on his page", "s1700bar" in t and "Wapas" in t and "Aage" in t and ">Amir<" in t, t[:300])
ok("F03 Amir: the stock page too", "s1700bar" in get("finance", "amir", "/finance/stock/page/amir"))
t = get("finance", "vikky", "/finance/lab/c")
ok("F04 Vikky: the lab's green bar with Wapas", "s1332bar" in t and "Wapas" in t)
ok("F05 Vikky on the register: the lab bar", "s1332bar" in get("register", "vikky", "/me"))
for u in ("reception", "bhati", "awdhesh", "arjundev", "newperson"):
    ok("F06 %s: a bar in finance" % u, "s1700bar" in get("finance", u, "/finance/amir"))
ok("F07 lab staff on the portal: a bar", "s1700bar" in get("portal", "sukhveer", "/portal/console/staff"))
ok("F08 Shavez keeps his own bar (no second)", "s1353bar" in get("finance", "shavez", "/finance/amir") and "s1700bar" not in get("finance", "shavez", "/finance/amir"))
t = get("finance", "manoj", "/finance/amir")
ok("F09 the owner: his pill, no staff bar", 'id="s1694nav"' in t and "s1700bar" not in t)
ok("F10 nobody signed in: nothing", "s1700bar" not in get("finance", "", "/finance/amir") and "s1694" not in get("finance", "", "/finance/amir"))
ok("F11 not on a home or the sign-in page", "s1700bar" not in get("finance", "amir", "/finance/mine") and "s1700bar" not in get("register", "amir", "/register/login") and "s1700bar" not in get("portal", "amir", "/portal/"))
ok("F12 the register's pages for a new login", "s1700bar" in get("register", "awdhesh", "/me"))
open(os.environ["S1694_OFF"], "w").close()
ok("F13 switched off: Amir as before (no bar)", "s1700bar" not in get("finance", "amir", "/finance/amir"))
fin()
