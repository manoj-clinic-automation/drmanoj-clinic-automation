#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# walk_s1070.py · kit S1070_ORDERS_PAGE (K6) -- his real Purchase orders page (/finance/porders/flow, porders' own init -> order_flow's own
# route, S1005/S1014 wrappers and the purchase bar's hook) drawn on a COPY of the database through a test Flask app, old files and new.
#   python3 walk_s1070.py NEW_FINANCE_DIR COPY_DB --from OLD_FINANCE_DIR [--control]  -> "S1070 walk N/N" | "CONTROL: k of k went red as they must"
import hashlib, importlib, os, re, shutil, sqlite3, sys, tempfile

args = sys.argv[1:]
NEW, DB = args[0], args[1]
OLD = args[args.index("--from") + 1] if "--from" in args else None
CONTROL = "--control" in args
HERE = os.path.dirname(os.path.abspath(__file__))
res, must_red = [], {"W01", "W02", "W03"}
MODS = ("porders", "order_flow", "order_track", "order_judge", "order_sheet", "order_s778", "order_rules", "order_sheetcheck", "order_today",
        "order_road", "order_d1053", "order_d1053_msg", "porders_s454", "purchase_return", "stock_figure", "stock_record", "purchase_app", "med_names",
        "provisional_s781", "scan_register", "purchase_month_line", "purchase_bills_page", "purchase_check_page", "purchase_orders_page")


def ok(code, cond, what):
    res.append((code, bool(cond)))
    print(("ok   " if cond else "RED  ") + code + " " + what)


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def load(d):
    for m in [m for m in list(sys.modules) if m.split(".")[0] in MODS]:
        del sys.modules[m]
    sys.path[:] = [d] + [p for p in sys.path if p not in (NEW, OLD, HERE, "")]
    return importlib.import_module("porders"), importlib.import_module("order_flow")


def draw(d, dbp, url="/finance/porders/flow", fault=False):
    P, F = load(d)
    if fault:
        import purchase_orders_page as _O
        _O.dress = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("walk: a fault"))
    from flask import Flask
    app = Flask("w1070")
    app.secret_key = "w"
    c = sqlite3.connect(dbp, check_same_thread=False)
    c.row_factory = sqlite3.Row
    P._auth = lambda: (dict(user="walk", login="walk"), c, "owner", None)
    P.init(app, lambda: c, lambda *a, **k: (a[0] if a and callable(a[0]) else (lambda f: f)))
    F._auth = P._auth
    r = app.test_client().get(url)
    return F, r.status_code, r.get_data(as_text=True)


def count(h, t):
    return len(re.findall(t, h))


def scripts(h):
    return sorted(re.findall(r"<script\b.*?</script>", h, re.S))


tmp = tempfile.mkdtemp(prefix="w1070")
d_old, d_new = os.path.join(tmp, "o.db"), os.path.join(tmp, "n.db")
shutil.copyfile(DB, d_old)
shutil.copyfile(DB, d_new)
m0 = md5(DB)
_Fo, so, before = draw(OLD, d_old)
F, sn, after = draw(NEW, d_new)
if os.environ.get("S1070_SAVE"):
    open(os.environ["S1070_SAVE"], "w").write(after)
pos = lambda k: after.find(k)                                     # noqa: E731
try:
    OP = importlib.import_module("purchase_orders_page")
    loaded = OP.KIT == "S1070_ORDERS_PAGE"
except Exception as e:                                            # noqa: BLE001
    loaded = False
    print("NOTE the dress does not load: %r" % (e,))
ok("W01", so == sn == 200 and loaded and after.count('id="s1070"') == 1
   and 0 <= pos('id="s1060nav"') < pos('<details class="strip" open>') < pos('id="s937sheet"') < pos('id="s1005"') < pos('id="d1053steps"')
   < pos('id="s1070held"') < pos('id="s1070ret"') < pos('id="s1014"') < pos('id="s1070how"') < pos('id="s1033"'),
   "the order: bar . status line + states . today's order (sheet, system order, steps) . held . returns . the match")
g_b, g_a = count(before, r'<details class="grp"'), count(after, r'<details class="grp"')
ok("W02", g_a == g_b > 0 and count(after, r'<details class="grp" open>') == 0 and count(after, r'<details class="strip" open>') == count(before, r'<details class="strip" open>'),
   "every state its own folded section (%d, none open); the status line as before" % g_a)
ok("W03", "← BACK</a>" in before and "← BACK</a>" not in after and "Reception's screen" in after and md5(DB) == m0,
   "the old BACK link gone; Reception's screen link kept; the copy unchanged")
txt = lambda h: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(style|script)\b.*?</\1>", "", h, flags=re.S)))   # noqa: E731
lost = [t for t in ("<button", "onclick=", "<table", "<input", "<select", "<textarea") if count(before, t) != count(after, t)]
lost += ["<a "] if count(after, "<a ") != count(before, "<a ") - 1 else []   # the BACK link alone goes
sb, sa = scripts(before), scripts(after)
ok("W04", not lost and all(s in sa for s in sb) and len(sa) == len(sb) + 1 and count(after, "<details") == count(before, "<details") + 3,
   "nothing lost: every button, tap, table, link and script of the page kept (scripts %d + 1, folds + 3)" % len(sb))
words_b, words_a = sorted(txt(before).split()), txt(after).split()
extra = set(words_a) - set(words_b)
ok("W05", all(w in words_a for w in set(words_b) - {"←", "BACK"}) and extra <= {"Held", "items", "(out", "of", "stock)", "—", "yours", "only", "Returns", "to",
   "dealers", "How", "the", "system's", "list", "matched", "Darpan's", "order"}, "the page's own words all still there; only the three fold titles added")
i_how, i_s = after.find('<div id="s1033"'), after.find("var root=document.getElementById(\"s1033\")")
i_ret, i_rs = after.find('<div id="s1014"'), after.find('const U="/finance/porders/api/preturn"')
ok("W06", 0 <= i_how < i_s and 0 <= i_ret < i_rs and after.find('id="s1005"') < after.find('var root=document.getElementById("s1005")'),
   "each section's script still follows its own div (s1005, s1033, s1014)")
try:
    _F2, s2, h2 = draw(NEW, d_new, fault=True)
    ok("W07", s2 == 200 and h2 == before, "a fault in the dress: the page exactly as before (byte-equal)")
except Exception as e:                                            # noqa: BLE001
    ok("W07", False, "a fault: %r" % (e,))
_F3, s3, h3 = draw(NEW, d_new, "/finance/porders/flow?rec=1")
_F4, s4, h4 = draw(OLD, d_old, "/finance/porders/flow?rec=1")
ok("W08", s3 == 200 and h3 == h4 and "s1070" not in h3, "his preview of reception's strip (?rec=1) untouched")
_P, F = load(NEW)
try:
    import purchase_orders_page as OP                                 # noqa: E402
    cut = before.replace('<div id="s1014"', '<div id="s1014x"')
    pg = "<html><body><div>x</div></body></html>"
    ok("W09", OP.dress(after) == after and OP.dress(cut) == cut and F.s1060_insert(pg, "/finance/purchase/page/hub").count("s1070") == 0
       and F.s1060_insert(pg, "/finance/purchase/page/check").count("s1070") == 0,
       "dressed once only; a block not found = the page as it was; the other purchase pages not touched")
except Exception as e:                                            # noqa: BLE001
    ok("W09", False, "the dress: %r" % (e,))
shutil.rmtree(tmp, ignore_errors=True)
print("NOTE page %d -> %d bytes; states %d; held/returns/match folds drawn in the browser (jsdom walk in the kit's README)" % (len(before), len(after), g_a))
n, g = len(res), sum(1 for _c, v in res if v)
if CONTROL:
    reds = sorted({cc for cc, v in res if not v and cc in must_red})
    print("CONTROL: %d of %d went red as they must" % (len(reds), len(must_red)) if len(reds) == len(must_red) else "CONTROL: only %s of %s went red" % (reds, sorted(must_red)))
else:
    print("S1070 walk %d/%d" % (g, n))
