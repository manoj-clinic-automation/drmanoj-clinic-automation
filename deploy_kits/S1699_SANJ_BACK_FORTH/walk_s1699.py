"""S1699_SANJ_BACK_FORTH walk -- LIVE SHAPE: the real pharmacy modules mounted on a Flask app whose after_request is the parent's own
home_frame.owner_nav (S1694), signed in as the owner, on a COPY of finance.db behind a guard that refuses any other database.
env FIN (finance modules + html), DB (the copy), HF (home_frame.py). Exit 0 only all green. No patient data printed."""
import os, sys, re, sqlite3, tempfile, importlib.util
FIN, DBP, HF = os.environ["FIN"], os.environ["DB"], os.environ["HF"]
sys.path.insert(0, FIN); os.chdir(FIN)
os.environ["S1694_OFF"] = os.path.join(tempfile.mkdtemp(), "off")          # the switch file absent: the pill on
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
spec = importlib.util.spec_from_file_location("home_frame", HF); HFm = importlib.util.module_from_spec(spec); spec.loader.exec_module(HFm)
R = []
def ok(n, c, note=""):
    R.append((n, bool(c))); print("%-4s %s %s" % ("OK" if c else "RED", n, note))
app = Flask("walk"); app.secret_key = "walk"
def db():
    if "db" not in g:
        g.db = sqlite3.connect(DBP, timeout=30); g.db.row_factory = sqlite3.Row
    return g.db
@app.teardown_appcontext
def _close(e):
    c = g.pop("db", None)
    if c is not None: c.close()
USER = dict(user="manoj", role="owner", roles=["checker", "maker", "viewer", "owner", "admin"])
def require(*roles, **kw): return dict(USER), None
app.after_request(lambda resp: HFm.owner_nav(resp, request, lambda: "manoj"))
import importlib
for m in ("darpan_app", "darpan_kal", "sale_check", "section_count", "stockmatch", "stock_app", "sanjeevni_approvals"):
    try:
        mod = importlib.import_module(m)
        (mod.init(app, db, require) if m == "section_count" else mod.init(app, db, require, unit="medical"))
        print("     mounted", m)
    except Exception as ex:
        print("     NOT mounted", m, type(ex).__name__, str(ex)[:120])
for m in ("darpan_app", "darpan_kal", "sale_check", "section_count", "stockmatch", "stock_app", "sanjeevni_approvals"):
    ok("S1 %s carries S1699" % m, "S1699" in open(os.path.join(FIN, m + ".py"), encoding="utf-8").read())
PAGES = {"/finance/darpan/corrections": "darpan_corrections.html", "/finance/pipeline": "pipeline_status.html",
         "/finance/darpan/kal/month": "darpan_month.html", "/finance/darpan/kal/card": "darpan_cash_card.html",
         "/finance/salecheck": "sale_check.html", "/finance/stockmatch/count": "section_count.html", "/finance/stockmatch": "stockmatch.html",
         "/finance/approvals/old": os.path.join("finance_ui", "finance_approvals_old.html"),
         "/finance/stock/page/count": None, "/finance/stock/page/diffs": "stock_diffs.html"}
cl = app.test_client()
for p, f in PAGES.items():
    r = cl.get(p); h = r.get_data(as_text=True)
    if r.status_code in (301, 302):
        ok("W1 %s carries Back / Home / Forward" % p, False, "redirect %s" % r.headers.get("Location"))
        continue
    ok("W1 %s carries Back / Home / Forward" % p, r.status_code == 200 and h.count('id="s1694nav"') == 1, "%s %s" % (r.status_code, r.mimetype))
    if f and r.status_code == 200 and p != "/finance/stock/page/count":
        src = open(os.path.join(FIN, f), encoding="utf-8").read()
        bare = h.replace(HFm.OWNER_PILL + HFm.nav_js(), "", 1)
        if p == "/finance/stock/page/diffs":
            src = src.replace('<div class="wrap">', '<body>\n<div class="wrap">', 1)
        ok("W2 %s the page's own text unchanged" % p, bare == src, "%d vs %d" % (len(bare), len(src)))
r = cl.get("/finance/stock/page/count"); h = r.get_data(as_text=True)
ok("W3 the stock count page gains one <body>, its data still filled", h.lower().count("<body") == 1 and "__STOCK_DATA__" not in h, str(r.status_code))
ok("W4 a page that has a <body> is left as it is", (lambda t: sys.modules["stock_app"]._s1699_body(t) == t)("<html><body><div class=\"wrap\">x</div></body></html>")
   if hasattr(sys.modules.get("stock_app"), "_s1699_body") else False)
try:
    sqlite3.connect("/root/finance/finance.db"); ok("G1 the guard refuses a live database", False)
except sqlite3.OperationalError as ex:
    ok("G1 the guard refuses a live database", "walk guard" in str(ex))
red = [n for n, v in R if not v]
print("\n%d of %d green; red: %s" % (len(R) - len(red), len(R), red[:10]))
sys.exit(1 if red else 0)
