#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# walk_s1065.py · kit S1065_BILLS_PAGE (K4) -- the real Purchase bills page (purchase_app's own route) drawn on a COPY of the database
# through a test Flask app with the purchase bar's hook mounted; stand-in scans only where the scan app's database is out of reach.
#   python3 walk_s1065.py NEW_FINANCE_DIR COPY_DB --from OLD_FINANCE_DIR [--control]  -> "S1065 walk N/N" | "CONTROL: k of k went red as they must"
import datetime as dt, hashlib, importlib, os, re, shutil, sqlite3, subprocess, sys, tempfile

args = sys.argv[1:]
NEW, DB = args[0], args[1]
OLD = args[args.index("--from") + 1] if "--from" in args else None
CONTROL = "--control" in args
HERE = os.path.dirname(os.path.abspath(__file__))
res, must_red = [], {"W01", "W02", "W03"}
MODS = ("order_flow", "order_track", "order_judge", "order_sheet", "order_s778", "order_rules", "order_sheetcheck", "porders", "stock_figure",
        "stock_record", "purchase_app", "med_names", "provisional_s781", "scan_register", "purchase_month_line", "order_d1053_msg", "purchase_return",
        "purchase_bills_page")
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
        import purchase_bills_page as _B
        _B.dress = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("walk: a fault"))
    import purchase_app as PA
    from flask import Flask
    app = Flask("w1065")
    app.secret_key = "w"
    app.register_blueprint(PA.bp, url_prefix="/finance/purchase")
    c = sqlite3.connect(dbp, check_same_thread=False)
    c.row_factory = sqlite3.Row
    PA._person = lambda *r: (dict(user="walk", roles=["checker"], role="checker"), None)
    PA._db = lambda: c
    F._auth = lambda: (dict(user="walk"), c, "owner", None)
    F.s1060_mount(app)
    h = app.test_client().get("/finance/purchase/page/scans?month=" + month).get_data(as_text=True)
    return F, c, h, STAND


def txt(h):
    import html as _h
    return _h.unescape(" ".join(re.sub(r"<[^>]+>", " ", re.sub(r"<(style|script)[^>]*>.*?</\1>", "", h, flags=re.S)).split()))


tmp = tempfile.mkdtemp(prefix="w1065")
d_old, d_new = os.path.join(tmp, "o.db"), os.path.join(tmp, "n.db")
shutil.copyfile(DB, d_old)
shutil.copyfile(DB, d_new)
m0 = md5(DB)
Fo, co, before, _s = draw(OLD, d_old, MON)
F, cn, after, STAND = draw(NEW, d_new, MON)
try:
    BP = importlib.import_module("purchase_bills_page")
    ok("W01", BP.KIT == "S1065_BILLS_PAGE" and 's1065tp' in after, "the dress loads and the page carries it")
except Exception as e:                                            # noqa: BLE001
    BP = None
    ok("W01", False, "the dress loads: %r" % (e,))
if os.environ.get("S1065_SAVE"):
    open(os.environ["S1065_SAVE"], "w").write(after)
tb, ta = txt(before), txt(after)
print("BEFORE %d chars · AFTER %d chars" % (len(tb), len(ta)))
gone = ["The full list -- one row per Marg bill", "Your orders page:", "Provisional means the purchase register", "Not counted until you tap",
        "Each counts in the month from the day", "never here", "s440back"]
had = [g for g in gone if g in before]
left = [g for g in had if g in after]
ok("W02", had and not left and "s1060nav" in after and 's1064line' in after and after.count("<h1>Purchase bills: ") == 1,
   "the explanations cut (%d of %d found on the page, %d left) · the bar and the month line kept" % (len(had), len(gone), len(left)))
tiles = re.findall(r'data-s1065t="(\w+)"', after)
sec = re.findall(r'data-s1065p="(\w+)" hidden', after)
come_v = re.search(r'data-s1065t="come"[^>]*><span class="k">Still to come</span><span class="v">(\d+) orders?</span>', after)
come_rows = re.search(r'data-s1065p="come" hidden>(.*?)</div><div data|data-s1065p="come" hidden>(.*?)</div></div>', after, re.S)
crow = (come_rows.group(1) or come_rows.group(2) or "").count("<tr>") if come_rows else -1
scan_v = re.search(r'<span class="sub">(\d+) bills? read right, counted', after)
srow = re.search(r'data-s1065p="scan" hidden>(.*?)</div><div data', after, re.S)
srow_n = srow.group(1).split("<h3>")[0].count("<tr>") if srow else -1
ok("W03", tiles == ["marg", "scan", "both", "come"] and sec == ["marg", "scan", "both", "come"] and come_v and int(come_v.group(1)) == crow
   and scan_v and int(scan_v.group(1)) == srow_n,
   "the four tiles open their own lists; Still to come %s = %d rows; read right %s = %d rows" % (come_v and come_v.group(1), crow, scan_v and scan_v.group(1), srow_n))
nb = len(re.findall(r'target="_blank" rel="noopener">Open the paper</a>', before))
na = len(re.findall(r'target="_blank" rel="noopener">Open the paper</a>', after))
nv = len(re.findall(r'class="lnk s1065b" href="/finance/purchase/api/s738/scan/\d+" onclick="s1065v\(this,event\)">Show scan</a>', after))
ok("W04", na == 0 and nv == nb, "every scan opens on the page: %d new-tab links -> %d Show scan, %d new-tab left" % (nb, nv, na))
hd = re.search(r'Scans with no Marg bill: (\d+)</h2>', after)
cards = re.findall(r'<div class="s1065c"><div class="a">([^<]*)</div><div class="b">(.*?)</div>(.*?)</div>', after)
wait = [c for c in cards if "not in Marg yet" in c[1] and "Amir&#x27;s next visit" in c[1] and "Show scan" in c[2]]
unr = [c for c in cards if c[0].startswith("B-%04d" % UNREAD)]
for c in cards[:2] + unr:
    print("CARD " + txt(c[0] + " | " + c[1] + " | " + c[2]))
ok("W05", ((hd and int(hd.group(1)) == len(cards) and "What it is" not in after.split("s454scans")[1][:600]) or (not hd and not cards)) and
   (not unr or ("unreadable" in unr[0][1] and "Show scan" in unr[0][2])) and len(wait) >= len(cards) - len(unr) - 1,
   "one card per scan (%s = %d cards; %d waiting for Amir's next visit; unreadable: %s)" % (hd and hd.group(1), len(cards), len(wait), bool(unr)))
ok("W06", after.count('id="s923rs"') == 1 and '<details class="s1065d"><summary>Reads-right tolerance</summary><div class="tol">' in after
   and after.count("<script>function s1065tile") == 1 and md5(DB) == m0,
   "the tolerance folded and whole; the script once; the copy unchanged")
try:
    _F, _c, h2, _s2 = draw(NEW, d_new, MON, fault=True)
    ok("W07", "s1065" not in h2 and "s1064line" in h2 and "s1060nav" in h2 and txt(h2) == txt(before),
       "a fault in the dress: the page exactly as before, with its bar and month line")
except Exception as e:                                            # noqa: BLE001
    ok("W07", False, "a fault: %r" % (e,))
F = load(NEW)
try:
    hub = '<html><body><h1>Purchase bills: December 2026</h1><div class="sum"><div class="tile"><span class="k">In Marg</span></div></div></body></html>'
    ok("W08", F.s1060_insert(hub, "/finance/purchase/page/check") .count("s1065") == 0 and F.s1060_insert(hub, "/finance/porders/flow").count("s1065") == 0,
       "the other purchase pages are not touched")
except Exception as e:                                            # noqa: BLE001
    ok("W08", False, "other pages: %r" % (e,))
try:
    prev = (dt.date.today().replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m")
    Fp, cp, pb, _x = draw(OLD, d_old, prev)
    Fp, cp, pa, _x = draw(NEW, d_new, prev)
    vb, va = pb.count('class="bl s738v"'), pa.count('class="bl s738v"')
    ok("W09", va == vb and pa.count("<h1>Purchase bills: ") == 1 and "Purchase bills: " in pa and 's1065tp' in pa, "%s (Marg's bills in): %d bills with their viewer, before %d; the tiles dressed" % (prev, va, vb))
except Exception as e:                                            # noqa: BLE001
    ok("W09", False, "the month before: %r" % (e,))
try:
    import purchase_bills_page as B
    f = dict(days={"B-0001": "2026-12-01"}, rescan={"B-0002": dict(id=2, at="2026-12-01T20:41:13", reason="cut")}, ids={"B-0001": 1, "B-0002": 2})
    snip = ('<div class="card" id="s454scans"><h2 style="margin:0;font-size:16px">Scans with no Marg bill: 3</h2><table><tr><td>x</td></tr></table>'
            '<details><summary>each scan</summary><div class="bl"><div class="a">B-0001 · Waiting for Marg&#x27;s entry</div><div class="b">D1 · N1 · ₹5</div></div>'
            '<div class="bl"><div class="a">B-0002 · To be named by reception (no number, no amount)</div><div class="b">D2 · no number · no amount</div></div>'
            '<div class="bl"><div class="a">B-0003 · Is this the bill?</div><div class="b">D3 · N3 · ₹7</div></div></details></div>')
    t = txt(B._cards(snip, f))
    print("BY HAND " + t)
    ok("W10", "B-0001 · D1 · N1 · ₹5 bill scanned 01-12 · not in Marg yet · Amir's next visit Show scan" in t
       and "B-0002 · D2 · no number · no amount bill scanned — unreadable, rescan asked 01-12 · reception rescans it Show scan" in t
       and "B-0003 · D3 · N3 · ₹7 Is this the bill?" in t and t.count("Show scan") == 2,
       "by hand: the words for waiting · unreadable · any other state, and Show scan only where the scan is known")
except Exception as e:                                            # noqa: BLE001
    ok("W10", False, "by hand: %r" % (e,))
try:
    js = re.search(r"<script>(function s1065tile.*?)</script>", after, re.S)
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
    print("S1065 walk %d/%d" % (g, n))
