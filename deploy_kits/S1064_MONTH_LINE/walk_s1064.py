#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# walk_s1064.py · kit S1064_MONTH_LINE (K2) on a COPY of the database and a test Flask app.
#   python3 walk_s1064.py NEW_FINANCE_DIR COPY_DB --from OLD_FINANCE_DIR [--control]  -> "S1064 walk N/N" | "CONTROL: k of k went red as they must"
import datetime as dt, hashlib, importlib, os, re, sqlite3, sys

args = sys.argv[1:]
NEW, DB = args[0], args[1]
OLD = args[args.index("--from") + 1] if "--from" in args else None
CONTROL = "--control" in args
HERE = os.path.dirname(os.path.abspath(__file__))
res, must_red = [], {"W01", "W03", "W06"}
MODS = ("order_flow", "order_track", "order_judge", "order_sheet", "order_s778", "order_rules", "order_sheetcheck", "porders", "stock_figure",
        "stock_record", "purchase_app", "med_names", "provisional_s781", "scan_register", "purchase_month_line", "order_d1053_msg", "purchase_return")


def ok(code, cond, what):
    res.append((code, bool(cond)))
    print(("ok   " if cond else "RED  ") + code + " " + what)


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def load(d):
    for m in [m for m in list(sys.modules) if m.split(".")[0] in MODS]:
        del sys.modules[m]
    sys.path[:] = [d] + [p for p in sys.path if p not in (NEW, OLD, HERE, "")]
    return importlib.import_module("order_flow")


def stand_in():
    """No spine in reach (the VM): the walk's stand-in rate (as S1057's walk)."""
    try:
        import order_sheetcheck as SC, order_rules as OR
        SC._pace(None, ["X"], dt.date.today())
        return False
    except Exception:                                             # noqa: BLE001
        pass
    import order_sheetcheck as SC, order_rules as OR

    def _p(con2, items, day):
        out = {}
        since = (day - dt.timedelta(days=30)).isoformat()
        for it in items:
            pk = con.execute("SELECT pack FROM stock_of_record WHERE item=?", (it,)).fetchone()
            pk = int(pk[0] or 1) if pk else 1
            r = con.execute("SELECT SUM(CASE WHEN is_return THEN -1 ELSE 1 END*(COALESCE(qty_strips,0)*?+COALESCE(qty_loose,0))) FROM mi_sale_line "
                            "WHERE item_name=? AND bill_date>=?", (pk, it, since)).fetchone()
            out[SC.norm(it)] = dict(rate_per_day=float(r[0] or 0) / 30.0)
        return out
    SC._pace = _p
    OR.cover_days = lambda con2, r, single_source, today=None: OR.cover_days_before_s644(con2, r, single_source)
    return True


con = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
con.row_factory = sqlite3.Row
m0 = md5(DB)
F = load(NEW)
try:
    ML = importlib.import_module("purchase_month_line")
    ok("W01", getattr(ML, "KIT", "") == "S1064_MONTH_LINE" and hasattr(F, "s1064_dress"), "the month line and its hook load")
except Exception as e:                                            # noqa: BLE001
    ML = None
    ok("W01", False, "the month line loads: %r" % (e,))
line = ML.html(con) if ML else ""
name = dt.date.today().strftime("%B")
txt = re.sub(r"<style>.*?</style>", "", line, flags=re.S)
plain = re.sub(r"<[^>]+>", " ", re.sub(r"<span class=\"box\">.*?</span></details>", "</details>", txt, flags=re.S))
print("LINE " + " ".join(plain.split()))
reach = con.execute("SELECT MAX(bill_date) FROM purchase_bill").fetchone()[0]
ok("W02", txt.startswith('<div id="s1064line"><b class="m">%s so far:</b>' % name) and ("Marg reaches %s" % dt.date.fromisoformat(reach).strftime("%d-%b")) in plain
   and txt.count("<details>") == txt.count("</details>") and md5(DB) == m0,
   "the line reads the month and Marg's reach; every part that opens is whole; the copy unchanged")
from flask import Flask                                           # noqa: E402
app = Flask("w1064")
HUB = ('<!doctype html><html><head><title>Marg Purchases</title></head><body><h1>Marg Purchases</h1><table><tr><th>Month</th>'
       '<th>Status</th></tr><tr><td>November 2026</td><td>FINAL</td></tr></table></body></html>')
P = {"/finance/purchase/page/hub": HUB, "/finance/purchase/page/check": "<html><body><h1>check</h1></body></html>",
     "/finance/purchase/page/scans": "<html><body><h1>bills</h1></body></html>", "/finance/porders/flow": "<html><body><h1>flow</h1></body></html>",
     "/finance/approvals": "<html><body><h1>hub2</h1></body></html>"}
for i, (pth, h) in enumerate(P.items()):
    app.add_url_rule(pth, "p%d" % i, (lambda h=h: h))
F._auth = lambda: (dict(user="walk"), con, "owner", None)
try:
    F.s1060_mount(app)
    c = app.test_client()
    got = {p: c.get(p).get_data(as_text=True) for p in P}
    lines = [re.search(r'<div id="s1064line">.*?</div>(?=<h1>|$|<)', got[p], re.S) for p in list(P)[:3]]
    three = all(got[p].count('id="s1064line"') == 1 and got[p].index('id="s1064line"') > got[p].index("</nav>") for p in list(P)[:3])
    none = all('s1064line' not in got[p] and 's1060nav' in got[p] for p in list(P)[3:])
    ok("W03", three and none, "the line once under the bar on hub / check / bills; the other bar pages carry the bar only")
    seg = [g[g.index('id="s1064line"'):g.index("</div>", g.index('id="s1064line"'))] for g in (got[p] for p in list(P)[:3])]
    ok("W04", len(set(seg)) == 1, "the same words on all three pages")
    hub = got["/finance/purchase/page/hub"]
    mon = dt.date.today().strftime("%B %Y")
    ok("W05", "<h1>Purchase hub</h1>" in hub and "<title>Purchase hub" in hub and hub.count(">%s<" % mon) == 1 and "Marg Purchases" not in hub,
       "the hub is named Purchase hub and carries %s's row once" % mon)
    keep = ML.html
    ML.html = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("walk: a fault"))
    g2 = c.get("/finance/purchase/page/check")
    ML.html = keep
    ok("W07", g2.status_code == 200 and "s1060nav" in g2.get_data(as_text=True) and "s1064line" not in g2.get_data(as_text=True),
       "a fault in the line: the page with its bar, no line")
except Exception as e:                                            # noqa: BLE001
    ok("W03", False, "the pages: %r" % (e,))
# W06 -- the day strip's "Your word -- out of stock" keeps only what the flow still reads out of stock
STAND = stand_in()
try:
    DM = importlib.import_module("order_d1053_msg")
    import order_s778 as S7
    rows = list(S7.na_rows(con, ("asked",)))
    kept = DM._s1064_still_oos(con, rows)
    G = F.groups(con, dt.datetime.now(), with_bills=False)
    st = {}
    for g in ("late", "way", "arr", "gap", "done"):
        for r in G[g]:
            for l in r["lines"]:
                st.setdefault(F._norm(l["item"]), set()).add(l["state"] if l["state"] != "settled" else "settled:" + str(l["how"])[:14])
    dropped = [r["item"] for r in rows if r not in kept]
    for it in dropped:
        print("DROPPED %s: %s" % (it, sorted(st.get(F._norm(it)) or [])))
    good = all("oos" not in (st.get(F._norm(it)) or set()) for it in dropped) and all(r in rows for r in kept)
    ok("W06", good and len(kept) <= len(rows), "the strip's out-of-stock list: %d asked -> %d still out of stock (%s)" % (len(rows), len(kept), ", ".join(r["item"] for r in kept) or "none"))
except Exception as e:                                            # noqa: BLE001
    ok("W06", False, "the strip's list: %r" % (e,))
# W08 -- by hand: a medicine with one line out of stock and one settled stays; settled only goes; not on any order stays
try:
    DM = importlib.import_module("order_d1053_msg")
    import order_flow as _OFm
    keepg = _OFm.groups
    L = lambda it, st, how="": dict(item=it, state=st, how=how)
    _OFm.groups = lambda c, now, **k: dict(late=[], way=[], arr=[], done=[], gap=[dict(lines=[L("AAA", "oos"), L("AAA", "settled", "not needed now — x"),
                                                                                   L("BBB", "settled", "came later, on bill 1 · 01-12")])])
    kk = DM._s1064_still_oos(con, [dict(item="AAA"), dict(item="BBB"), dict(item="CCC")])
    _OFm.groups = keepg
    ok("W08", [r["item"] for r in kk] == ["AAA", "CCC"], "by hand: still out of stock anywhere stays · settled only goes · on no order stays")
except Exception as e:                                            # noqa: BLE001
    ok("W08", False, "by hand: %r" % (e,))
print("NOTE pace: %s" % ("the walk's stand-in (no spine in reach)" if STAND else "the engine's own rate"))
n, g = len(res), sum(1 for _c, v in res if v)
if CONTROL:
    reds = sorted({cc for cc, v in res if not v and cc in must_red})
    print("CONTROL: %d of %d went red as they must" % (len(reds), len(must_red)) if len(reds) == len(must_red) else "CONTROL: only %s of %s went red" % (reds, sorted(must_red)))
else:
    print("S1064 walk %d/%d" % (g, n))
