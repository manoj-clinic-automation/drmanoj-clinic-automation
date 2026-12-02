#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# walk_s1067.py · kit S1067_CHECK_COMPACT (K5) -- the real Purchase check page (purchase_app's own route) drawn on a COPY of the database
# through a test Flask app with the purchase bar's hook mounted; stand-in scans only where the scan app's database is out of reach.
#   python3 walk_s1065.py NEW_FINANCE_DIR COPY_DB --from OLD_FINANCE_DIR [--control]  -> "S1067 walk N/N" | "CONTROL: k of k went red as they must"
import datetime as dt, hashlib, importlib, os, re, shutil, sqlite3, subprocess, sys, tempfile

args = sys.argv[1:]
NEW, DB = args[0], args[1]
OLD = args[args.index("--from") + 1] if "--from" in args else None
CONTROL = "--control" in args
HERE = os.path.dirname(os.path.abspath(__file__))
res, must_red = [], {"W01", "W02"}
MODS = ("order_flow", "order_track", "order_judge", "order_sheet", "order_s778", "order_rules", "order_sheetcheck", "porders", "stock_figure",
        "stock_record", "purchase_app", "med_names", "provisional_s781", "scan_register", "purchase_month_line", "order_d1053_msg", "purchase_return",
        "purchase_bills_page", "purchase_check_page")
MON = dt.date.today().strftime("%Y-%m")
UNREAD = 374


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


def stand_ins():
    """No scan app here (the VM): ten made-up pharmacy scans of this month, one unreadable (it has an open rescan ask on the copy)."""
    import scan_register as SR, provisional_s781 as PV
    if SR.asset_scans() is not None:
        return False
    st, lines = {}, {}
    c0 = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    V = [r[0] for r in c0.execute("SELECT supplier FROM purchase_bill WHERE supplier IS NOT NULL GROUP BY supplier ORDER BY COUNT(*) DESC LIMIT 10")]
    c0.close()
    for i, v in enumerate(V):
        sid = 370 + i
        tot = 1000 + 100 * i
        st[sid] = dict(id=sid, stamp_no="B-%04d" % sid, vendor=v, bill_no="" if sid == UNREAD else "T%d" % (1000 + i),
                       bill_date="" if sid == UNREAD else MON + "-01", total_amount="" if sid == UNREAD else str(tot),
                       amount_p=None if sid == UNREAD else tot * 100, day=MON + "-01", month=MON, lane="pharmacy", status="captured",
                       kind="Pharmacy", ocr_status="done", dup_of=None)
        if sid != UNREAD:
            lines[sid] = [dict(name="ITEM %d" % i, pack="1x10", batch="B1", expiry="2028-01-31", qty=10.0, rate=tot / 10.0, amount=float(tot))]
    SR.asset_scans = lambda con=None: dict(st)

    class _A(object):
        def __init__(self, ids):
            self.lines, self.kind = {i: lines[i] for i in ids if i in lines}, {}
    PV.Assets = _A
    return True


def draw(d, dbp, month, fault=False):
    F = load(d)
    STAND = stand_ins()
    if fault:
        import purchase_check_page as _B
        _B.dress = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("walk: a fault"))
    import purchase_app as PA
    from flask import Flask
    app = Flask("w1067")
    app.secret_key = "w"
    app.register_blueprint(PA.bp, url_prefix="/finance/purchase")
    c = sqlite3.connect(dbp, check_same_thread=False)
    c.row_factory = sqlite3.Row
    PA._person = lambda *r: (dict(user="walk", roles=["checker"], role="checker"), None)
    PA._db = lambda: c
    F._auth = lambda: (dict(user="walk"), c, "owner", None)
    F.s1060_mount(app)
    h = app.test_client().get("/finance/purchase/page/check?month=" + month).get_data(as_text=True)
    return F, c, h, STAND


def txt(h):
    import html as _h
    return _h.unescape(" ".join(re.sub(r"<[^>]+>", " ", re.sub(r"<(style|script)[^>]*>.*?</\1>", "", h, flags=re.S)).split()))


ROW = r'<details( hidden)? id="s857r(\d)" class="row([^"]*)" data-row="\d"><summary><span class="l"><b>\d</b> (.*?)<span class="s749sub">.*?</span></span><span class="n">(.*?)</span></summary>'


def rows(h):
    return [(int(m.group(2)), bool(m.group(1)), m.group(3), m.group(4).strip(), re.sub(r"<[^>]+>", "", m.group(5)).strip()) for m in re.finditer(ROW, h, re.S)]


def body(h, n):
    i = h.find('id="s857r%d"' % n)
    return h[h.find("</summary>", i):h.find("</details>", h.find("</summary>", i))] if i >= 0 else None


tmp = tempfile.mkdtemp(prefix="w1067")
d_old, d_new = os.path.join(tmp, "o.db"), os.path.join(tmp, "n.db")
shutil.copyfile(DB, d_old)
shutil.copyfile(DB, d_new)
m0 = md5(DB)
for MONTH in (MON, (dt.date.today().replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m")):
    tag = "" if MONTH == MON else "b"
    Fo, co, before, _s = draw(OLD, d_old, MONTH)
    F, cn, after, STAND = draw(NEW, d_new, MONTH)
    if os.environ.get("S1067_SAVE") and not tag:
        open(os.environ["S1067_SAVE"], "w").write(after)
    rb, ra = rows(before), rows(after)
    print("MONTH %s: " % MONTH + " | ".join("%d %s=%s%s" % (n, nm, c, " (hidden)" if hd else "") for n, hd, cl, nm, c in ra))
    try:
        CP = importlib.import_module("purchase_check_page")
        ok("W01" + tag, CP.KIT == "S1067_CHECK_COMPACT" and ('id="s1067z"' in after or not any(hd for _n, hd, *_r in ra)) and len(ra) == 8,
           "%s: the dress loads; the page carries its one line; all 8 rows still on the page" % MONTH)
    except Exception as e:                                        # noqa: BLE001
        CP = None
        ok("W01" + tag, False, "the dress loads: %r" % (e,))
    hid = [n for n, hd, *_r in ra if hd]
    line = re.search(r'<div id="s1067z">Nothing open in: (.*?)</div>', after, re.S)
    named = [int(x) for x in re.findall(r's1067show\((\d),this\)', line.group(1))] if line else []
    zero_ok = all(CP.zero(c, cl) for n, hd, cl, nm, c in ra if hd) if CP else False
    open_ok = all((not CP.zero(c, cl)) or n == 8 for n, hd, cl, nm, c in ra if not hd) if CP else False
    ok("W02" + tag, hid and named == hid and zero_ok and open_ok and 8 not in hid,
       "%s: hidden %s = the rows with nothing open = the one line's names; row 8 stays" % (MONTH, hid))
    same = all(body(before, n) == body(after, n) for n in range(1, 9))
    ok("W03" + tag, same and "s440back" not in after and "s1060nav" in after and "s1064line" in after and md5(DB) == m0,
       "%s: every row's own words unchanged; the old BACK bar gone; the bar and the month line kept; the copy unchanged" % MONTH)
try:
    _F, _c, h2, _s2 = draw(NEW, d_new, MON, fault=True)
    _Fo, _co, b2, _so = draw(OLD, d_old, MON)
    ok("W04", "s1067" not in h2 and rows(h2) == rows(b2) and ('id="s440bar"' in h2) == ('id="s440bar"' in b2), "a fault in the dress: the page as before (rows, the old bar)")
except Exception as e:                                            # noqa: BLE001
    ok("W04", False, "a fault: %r" % (e,))
F = load(NEW)
try:
    import purchase_check_page as CP
    z = [CP.zero(x, "") for x in ("0", "none", "0 / 0", "77 / 77", "1", "20 awaited", "1 pending · 2 to answer", "76 / 77", "2 open")]
    syn = "<html><body>" + "".join('<details id="s857r%d" class="row" data-row="%d"><summary><span class="l"><b>%d</b> R%d<span class="s749sub">x</span></span>'
                                   '<span class="n">0</span></summary><ul><li>Nothing here.</li></ul></details>' % (i, i, i, i) for i in range(1, 9)) + "</body></html>"
    hs = [n for n, hd, *_r in rows(CP.dress(syn)) if hd]
    ok("W05", z == [True] * 4 + [False] * 5 and not CP.zero("0", " s857open") and hs == [1, 2, 3, 4, 5, 6, 7], "by hand: 0 / none / all matched are quiet; anything else, or a row the page marks open, stays; row 8 stays even at 0")
except Exception as e:                                            # noqa: BLE001
    ok("W05", False, "by hand: %r" % (e,))
try:
    pg = '<html><body><details id="s857r1" class="row" data-row="1"><summary>x</summary></details></body></html>'
    ok("W06", F.s1060_insert(pg, "/finance/purchase/page/scans").count("s1067") == 0 and F.s1060_insert(pg, "/finance/porders/flow").count("s1067") == 0,
       "the other purchase pages are not touched")
except Exception as e:                                            # noqa: BLE001
    ok("W06", False, "other pages: %r" % (e,))
try:
    js = re.search(r"<script>(function s1067show.*?)</script>", after, re.S)
    t = os.path.join(tmp, "s.js")
    open(t, "w").write(js.group(1) if js else "(")
    r = subprocess.run(["node", "--check", t], capture_output=True, text=True, timeout=30)
    print("NOTE the page script parses (node): %s" % ("yes" if r.returncode == 0 else "NO " + r.stderr[:160]))
except (OSError, subprocess.SubprocessError):
    print("NOTE the page script: no node here")
shutil.rmtree(tmp, ignore_errors=True)
print("NOTE scans: %s" % ("the walk's ten stand-in scans (no scan app here)" if STAND else "the scan app's own"))
n, g = len(res), sum(1 for _c, v in res if v)
if CONTROL:
    reds = sorted({cc for cc, v in res if not v and cc in must_red})
    print("CONTROL: %d of %d went red as they must" % (len(reds), len(must_red)) if len(reds) == len(must_red) else "CONTROL: only %s of %s went red" % (reds, sorted(must_red)))
else:
    print("S1067 walk %d/%d" % (g, n))
