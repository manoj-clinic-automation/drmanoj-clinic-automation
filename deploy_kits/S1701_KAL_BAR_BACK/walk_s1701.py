"""S1701_KAL_BAR_BACK walk -- LIVE SHAPE: the real darpan_kal mounted on a Flask app whose after_request is the parent's own home_frame.after
(bars, owner pill), signed in as Dr Bhawna, Darpan and the owner in turn, on a COPY of finance.db behind a guard. env FIN, DB, HOME_FRAME."""
import os, sys, sqlite3, tempfile, importlib.util
FIN, DBP, HF = os.environ["FIN"], os.environ["DB"], os.environ["HOME_FRAME"]
sys.path.insert(0, FIN); os.chdir(FIN)
_real = sqlite3.connect
_OK = [os.path.realpath(FIN), os.path.realpath(tempfile.gettempdir()), os.path.realpath(os.path.dirname(DBP))]
def _guard(db, *a, **k):
    s = str(db); p = s[5:].split("?")[0] if s.startswith("file:") else s
    rp = os.path.realpath(p) if p not in ("", ":memory:") else ""
    if rp and not any(rp == d or rp.startswith(d + os.sep) for d in _OK):
        raise sqlite3.OperationalError("walk guard: %s is not the walk's copy" % p)
    return _real(db, *a, **k)
sqlite3.connect = _guard
from flask import Flask, g, request
import home_foot
HFm = home_foot.frame()
R = []
def ok(n, c, note=""):
    R.append((n, bool(c))); print("%-4s %s %s" % ("OK" if c else "RED", n, note))
ok("S0 the parent's home_frame read through home_foot (S1694: nav_pair)", HFm is not None and hasattr(HFm, "nav_pair"))
WAY_BACK = ("s1694b", "s1694nav", "&#8592;", "&larr;", "\u2190", "class='back'", 'class="back"')     # the parent's login_walk rule, S1694
CUR = ["bhawna"]
app = Flask("walk"); app.secret_key = "walk"
def db():
    if "db" not in g:
        g.db = sqlite3.connect(DBP, timeout=30); g.db.row_factory = sqlite3.Row
    return g.db
@app.teardown_appcontext
def _close(e):
    c = g.pop("db", None)
    if c is not None: c.close()
def require(*roles, **kw):
    return dict(user=CUR[0], role="checker", roles=["checker", "maker", "viewer"]), None
app.after_request(lambda resp: HFm.after(resp, request, lambda: CUR[0], "finance"))
import darpan_kal
darpan_kal.init(app, db, require, unit="medical")
ok("S1 darpan_kal carries S1701", hasattr(darpan_kal, "_s1701_nav"))
cl = app.test_client()
for who in ("bhawna", "darpan"):
    CUR[0] = who
    r = cl.get("/finance/darpan/kal"); h = r.get_data(as_text=True)
    if r.status_code != 200:
        ok("W1 %s: Kal ka hisaab opens" % who, False, str(r.status_code) + " " + h[:120]); continue
    bar = h[h.find('<div id="s1323bar"'):h.find("</div>", h.find('<div id="s1323bar"'))]
    ok("W1 %s: a way back on the page (the walk's own rule)" % who, any(x in h for x in WAY_BACK))
    ok("W2 %s: Back and Forward inside Kal's own green bar, once" % who, bar.count('class="s1694b"') == 1 and bar.count('class="s1694f"') == 1 and h.count('class="s1694b"') == 1, str(h.count('class="s1694b"')))
    ok("W3 %s: the trail script once, Portal home kept" % who, h.count('id="s1694js"') == 1 and 'id="s1323home"' in h)
CUR[0] = "manoj"
r = cl.get("/finance/darpan/kal"); h = r.get_data(as_text=True)
ok("W4 the owner: his pill alone (no second Back in the bar)", r.status_code == 200 and h.count('id="s1694nav"') == 1 and h.count('class="s1694b"') == 1, str(h.count('class="s1694b"')))
os.environ["S1694_OFF"] = FIN                                       # the parent's switch file present (any existing path): S1694 off
CUR[0] = "bhawna"
h = cl.get("/finance/darpan/kal").get_data(as_text=True)
del os.environ["S1694_OFF"]
ok("W5 S1694 switched off: the bar exactly as before (no Back)", 'class="s1694b"' not in h and 'id="s1323home"' in h)
try:
    sqlite3.connect("/root/finance/finance.db"); ok("G1 the guard refuses a live database", False)
except sqlite3.OperationalError as ex:
    ok("G1 the guard refuses a live database", "walk guard" in str(ex))
red = [n for n, v in R if not v]
print("\n%d of %d green; red: %s" % (len(R) - len(red), len(R), red[:10]))
sys.exit(1 if red else 0)
