#!/usr/bin/env python3
"""walk_s1397.py <dir with the six files (+ home_foot.py)> <portal dir (its tile_grants.json only)> -- the real portal.py, staff_home.py,
shavez_home.py, bhawna_home.py as they run, with made-up sign-ins; no store read or written. 'RESULT S1397 n/12'. CONTROL (the files before) -> 3/12."""
import os, re, shutil, sys, tempfile, types
sys.dont_write_bytecode = True
F, PD = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
RES = []
def ok(n, f):
    try:
        c = f(); c, why = c if isinstance(c, tuple) else (c, "")
    except Exception as ex:                              # noqa: BLE001
        c, why = False, repr(ex)
    RES.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:240]))
T = tempfile.mkdtemp(prefix="s1397w_"); PP = os.path.join(T, "p"); os.makedirs(PP)
for n in ("tile_grants.json",):
    shutil.copy(os.path.join(PD, n), PP)
# the portal's other modules are NOT loaded (on the box they would open live stores): portal.py takes each as missing, as its own guards do
shutil.copy(os.path.join(F, "portal.py"), PP); os.environ["TILE_GRANTS_FILE"] = os.path.join(PP, "tile_grants.json")
sso = types.ModuleType("clinic_sso"); sso.COOKIE_NAME = "clinic_sso"; sso.clear_cookie_kwargs = lambda: {"path": "/"}; sso.cookie_kwargs = lambda: {"path": "/"}; sys.modules["clinic_sso"] = sso
cu = types.ModuleType("clinic_users"); cu.DEFAULT_STORE = os.path.join(T, "none.json"); sys.modules["clinic_users"] = cu; sys.modules["portal_config"] = types.ModuleType("portal_config")
for n in ("gspread",): sys.modules.setdefault(n, types.ModuleType(n))
sys.path[:0] = [PP, F]
import portal as m
ROLE = dict(shavez="manager", bhawna="doctor", manoj="doctor"); W = {"u": "shavez"}
m._usable = lambda: True; m._authed = lambda r: True; m._sso_ready = lambda: True; m._is_clinic_pc = lambda r: False
m._sso_user = lambda r: {"user": W["u"], "role": ROLE.get(W["u"], "staff"), "iat": 1}
for k in ("S1321_OFF", "S1332_OFF", "S1353_OFF"): setattr(m, k, os.path.join(T, k))
pc = m.app.test_client()
def old(u): W["u"] = u; r = pc.get("/portal?tiles=1"); return r.get_data(as_text=True) if r.status_code == 200 else "!!%d" % r.status_code
NEW = ("shavez", "sukhveer", "ranjit", "bhawna")
from flask import Flask
import bhawna_home as B, staff_home as S
app = Flask("w"); who = {"u": "shavez"}
for x, k in ((B, "OFF_FILE"), (S, "OFF_FILE"), (S, "OFF_S1353")): setattr(x, k, os.path.join(T, "o_" + k))
B.init(app, lambda: None, lambda *a, **k: None, lambda: {"user": who["u"]})
@app.route("/finance/physio")
def _ph(): return "<!doctype html><html><head><title>Physio</title></head><body><p>x</p></body></html>"
fc = app.test_client()
def home(u, q=""): who["u"] = u; r = fc.get("/finance/mine" + q); return r.get_data(as_text=True) if r.status_code == 200 else "!!%d" % r.status_code
ok("01 the new homes still open for their logins, /portal still leads there", lambda: all(home(u).rstrip().endswith("</html>") and "__FOOT__" not in home(u) for u in NEW) and all((W.update(u=u) or pc.get("/portal").headers.get("Location")) == "/finance/mine" for u in NEW))
ok("02 HIS CASE: every new home has Log out, going to the portal's own sign-out, asked once more on the button", lambda: all(h.count("id=s1397out") == 1 and "location.href='/portal/logout'" in h and "confirm(" not in h for h in map(home, NEW)))
ok("03 ... and still the way to the old tiles", lambda: all('href="/portal?tiles=1"' in h for h in map(home, NEW)))
ok("04 HIS CASE: the old tiles of every login with a new home have one way back to it, at the top", lambda: all((lambda t: t.count('id="s1397back"') == 1 and t.find('id="s1397back"') < t.find('class="topbar"') and 'href="/portal"' in t)(old(u)) for u in NEW))
ok("05 ... in the person's words", lambda: "Naya home" in old("shavez") and "My home" in old("bhawna"))
ok("06 a login without a new home, and the owner, see their tiles with no such line", lambda: all("s1397back" not in old(u) and not old(u).startswith("!!") for u in ("shivani", "alisha", "darpan", "manoj")))
def switched():
    open(m.S1353_OFF, "w").close(); a = old("shavez"); os.remove(m.S1353_OFF); return "s1397back" not in a and "s1397back" in old("shavez")
ok("07 a home that is switched off is not offered", switched)
ok("08 the owner's preview: Log out does not sign HIM out", lambda: all("id=s1397out" in h and "/portal/logout" not in h for h in (home("manoj", "?as=shavez"), home("manoj", "?as=sukhveer"), home("manoj"))))
ok("09 the owner's preview of a login without a home says so", lambda: (lambda h: "Shivani has no new home yet" in h and "Dr Bhawna" not in h)(home("manoj", "?as=shivani")) and "Dr Bhawna" in home("manoj", "?as=bhawna") and "<script" not in home("manoj", "?as=<script>x"))
def tile():
    t = old("manoj"); a = re.findall(r'<a class="tile" href="/finance/lab/activity"', t); g = t.find('id="groupGrid"')
    return len(a) == 1 and t.find('href="/finance/lab/activity"') < g and '<div class="kick">NK Pathology</div>' in t and all("/finance/lab/activity" not in old(u) for u in ("shavez", "shivani", "sukhveer", "darpan")), len(a)
ok("10 his portal: the tile 'Labmate activity', on its own, outside the folders; no staff login has it", tile)
ok("11 Dr Bhawna's home has it too, and her Physiotherapy page its way home", lambda: home("bhawna").count('href="/finance/lab/activity"') == 1 and ">Labmate activity<" in home("bhawna") and "s1321bar" in (who.update(u="bhawna") or fc.get("/finance/physio").get_data(as_text=True)))
def two():
    r = open(os.path.join(F, "staff_register.py"), encoding="utf-8").read(); l = open(os.path.join(F, "staff_ledger.py"), encoding="utf-8").read()
    return 'S1369_USERS = ("sukhveer", "ranjit", "bhawna")' in r and l.count('"https://followup.dr-manoj.in/portal"') == 1
ok("12 the register knows her login; the Staff Ledger's menu begins with the way back", two)
shutil.rmtree(T, ignore_errors=True)
print("RESULT S1397 %d/12" % sum(RES))
