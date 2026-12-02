#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# walk_s1073.py · kit S1073_STOCK_LIST (K7) -- his real Stock check page (stock_check's own route, the purchase bar's hook through porders'
# init) drawn through a test Flask app, old files and new. The page only: no /api door is called (the record is never read or rebuilt here).
#   python3 walk_s1073.py NEW_FINANCE_DIR COPY_DB --from OLD_FINANCE_DIR [--control]  -> "S1073 walk N/N" | "CONTROL: k of k went red as they must"
import hashlib, importlib, os, re, shutil, sqlite3, sys, tempfile

args = sys.argv[1:]
NEW, DB = args[0], args[1]
OLD = args[args.index("--from") + 1] if "--from" in args else None
CONTROL = "--control" in args
HERE = os.path.dirname(os.path.abspath(__file__))
res, must_red = [], {"W01", "W02", "W03"}
MODS = ("porders", "order_flow", "order_track", "order_judge", "order_sheet", "order_s778", "order_rules", "order_sheetcheck", "order_today",
        "order_road", "order_d1053", "order_d1053_msg", "porders_s454", "purchase_return", "stock_figure", "stock_record", "stock_check", "purchase_app",
        "med_names", "provisional_s781", "scan_register", "purchase_month_line", "purchase_bills_page", "purchase_check_page", "purchase_orders_page",
        "stock_list_page")
SECTIONS = ("band1", "band2", "band3", "counts", "look", "behind", "cons", "arrived", "noshelf", "countonly", "agree")


def ok(code, cond, what):
    res.append((code, bool(cond)))
    print(("ok   " if cond else "RED  ") + code + " " + what)


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def load(d):
    for m in [m for m in list(sys.modules) if m.split(".")[0] in MODS]:
        del sys.modules[m]
    sys.path[:] = [d] + [p for p in sys.path if p not in (NEW, OLD, HERE, "")]
    return importlib.import_module("porders"), importlib.import_module("order_flow"), importlib.import_module("stock_check")


def draw(d, dbp, url="/finance/stockcheck/", fault=False):
    P, F, SC = load(d)
    if fault:
        import stock_list_page as _L
        _L.dress = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("walk: a fault"))
    from flask import Flask
    app = Flask("w1073")
    app.secret_key = "w"
    c = sqlite3.connect(dbp, check_same_thread=False)
    c.row_factory = sqlite3.Row
    P._auth = lambda: (dict(user="walk", login="walk"), c, "owner", None)
    P.init(app, lambda: c, lambda *a, **k: (a[0] if a and callable(a[0]) else (lambda f: f)))
    SC.init(app, lambda: c, lambda *roles: (dict(user="walk", login="walk", roles=["checker"], role="checker"), None))
    r = app.test_client().get(url)
    return F, r.status_code, r.get_data(as_text=True)


tmp = tempfile.mkdtemp(prefix="w1073")
d_old, d_new = os.path.join(tmp, "o.db"), os.path.join(tmp, "n.db")
shutil.copyfile(DB, d_old)
shutil.copyfile(DB, d_new)
m0 = md5(DB)
_Fo, so, before = draw(OLD, d_old)
F, sn, after = draw(NEW, d_new)
pos = after.find
try:
    SL = importlib.import_module("stock_list_page")
    loaded = SL.KIT == "S1073_STOCK_LIST"
except Exception as e:                                            # noqa: BLE001
    loaded, SL = False, None
    print("NOTE the dress does not load: %r" % (e,))
ok("W01", so == sn == 200 and loaded and after.count('id="s1073list"') == 1 and '<div class="wrap s1073">' in after
   and 0 <= pos('id="s1060nav"') < pos('id="intro"') < pos('id="s1073list"') < pos('id="s1073h1"') < pos('id="s1073h2"') < pos('id="s1073h3"') < pos('id="s1073h4"') < pos('<div id="desk">'),
   "the Stock list after the title, then the four group lines (Yours to do . Waiting on Amir / others . Need a look . For reference)")
back = '<a class="back" href="/finance/approvals">← Sanjeevni Hub</a>'
ok("W02", back in before and back not in after and md5(DB) == m0, "the old Hub link gone (the bar carries the Hub and Back); the copy unchanged")
# nothing moved: the new page less the dress's three insertions and its wrapper class is the old page less the Hub link, byte for byte
strip = after
if SL is not None:
    strip = strip.replace(SL.LIST + SL.HEADS, "", 1).replace(SL.CSS + SL.JS, "", 1).replace('<div class="wrap s1073">', '<div class="wrap">', 1)
ok("W03", strip == before.replace(back, "", 1), "nothing of the page moved or changed: the page's own markup and scripts byte-equal under the dress")
names = [s for s in SECTIONS if ('id="%s"' % s) in before or ("id=\"%s\"" % s) in before or ("id=\\'%s\\'" % s) in before or ("'%s'" % s) in before]
ok("W04", len(names) == len(SECTIONS) and all(("#%s" % s) in (SL.CSS if SL else "") for s in SECTIONS if s not in ("band2", "counts", "cons", "agree"))
   and "#desk>*" in (SL.CSS if SL else "") and "#body>*" in (SL.CSS if SL else ""),
   "every section the page draws (%d) is named by a group's fold rule" % len(names))
try:
    _F2, s2, h2 = draw(NEW, d_new, fault=True)
    ok("W05", s2 == 200 and h2 == before, "a fault in the dress: the page exactly as before (byte-equal)")
except Exception as e:                                            # noqa: BLE001
    ok("W05", False, "a fault: %r" % (e,))
try:
    pg = "<html><body><div>x</div></body></html>"
    cut = before.replace('<div id="body"></div>', '<div id="bodyx"></div>')
    ok("W06", SL.dress(after) == after and SL.dress(cut) == cut and SL.dress(pg) == pg and F.s1060_insert(pg, "/finance/purchase/page/hub").count("s1073") == 0
       and F.s1060_insert(pg, "/finance/porders/flow").count("s1073") == 0, "dressed once only; a marker not found = the page as it was; the other purchase pages not touched")
except Exception as e:                                            # noqa: BLE001
    ok("W06", False, "the dress: %r" % (e,))
shutil.rmtree(tmp, ignore_errors=True)
print("NOTE page %d -> %d bytes; the Stock list and the groups are drawn in the browser from the page's own rows (jsdom walk in the kit)" % (len(before), len(after)))
n, g = len(res), sum(1 for _c, v in res if v)
if CONTROL:
    reds = sorted({cc for cc, v in res if not v and cc in must_red})
    print("CONTROL: %d of %d went red as they must" % (len(reds), len(must_red)) if len(reds) == len(must_red) else "CONTROL: only %s of %s went red" % (reds, sorted(must_red)))
else:
    print("S1073 walk %d/%d" % (g, n))
