#!/usr/bin/env python3
"""walk_s1805.py <folder of the finance files> -- S1805 on made-up data.  The porders_s454.py before it is the control (red)."""
import ast, collections, datetime as dt, os, re, sqlite3, sys, types
R = os.path.abspath(sys.argv[1]); os.chdir(R); sys.path.insert(0, R); sys.dont_write_bytecode = True
bad = n_ = 0
def ck(what, f):
    global bad, n_
    try: ok = bool(f())
    except Exception as e: ok = False; what += "  (%r)" % (e,)
    n_ += 1; bad += (not ok); print("%s  %s" % ("ok  " if ok else "FAIL", what))
src = open("porders_s454.py", encoding="utf-8").read(); body = ast.parse(src).body
n = collections.Counter(x.name for x in body if isinstance(x, (ast.FunctionDef, ast.ClassDef)))
ck("W01 every function of porders_s454.py is written once", lambda: max(n.values()) == 1)
def words():
    k = []
    for x in body:
        d = x.value if isinstance(x, ast.Assign) and getattr(x.targets[0], "id", "") == "T" else x.value.args[0] if isinstance(x, ast.Expr) and isinstance(x.value, ast.Call) and ast.unparse(x.value.func) == "T.update" else None
        if d is not None: k += [z.value for z in d.keys]
    return len(k) > 200 and len(k) == len(set(k))
ck("W02 one text a word, none given twice", words)
import porders_s454 as S, order_sheet as OS, order_s778 as S7, order_flow as OF, order_rules as OR
from flask import Flask
app = Flask("w"); S.init(app); P = S.P
ck("W03 its 65 doors are all there", lambda: sum(1 for r in app.url_map.iter_rules() if r.endpoint.startswith("porders_s454.")) == 65)
ck("W04 what the other files call is there", lambda: not [x for x in """home counts scan_lines credit_lines s736_view s736_plan s736_raise rescan_list _s619_via _s619_ot nums_text shell L esc rs T P bp month_class _auth_page _auth_api intake who
   s736_model billkaam_page late_page order_list supplier_page phone_card _sq _tel _done_today""".split() if not hasattr(S, x)])
ck("W05 the hooks on the other files are set, each once", lambda: [f.__module__ for f in (OS.entries, OS.order_supplier, OS.cron_pass, OS.whatsapp_all, OR.needs_you_lines, S7.red_lines, S7.red_box, S7.na_button, S7.card_extra, OF._rline_btns, OF._rrow_acts, OF.rec_act, OF.owner_body)] == ["porders_s454"] * 13)
# ---- the server's rescan asks, on made-up scans
NOW = dt.datetime(2026, 12, 20, 12); old = dt.datetime(2026, 12, 19, 9)
row = lambda i, kind: dict(id=i, kind=kind, status="captured", lane="pharmacy", at=old, stamp_no="B-%d" % i, created_at="2026-12-19 09:00:00")
S._s736_reason = lambda f, sid, r, sq: "blurred"; S._s736_month = lambda *a: "2026-12"; S.month_class = lambda con, m: "counted"; S._s736_accepted = lambda *a: False; S._sq_ = S._sq; S._sq = lambda: types.SimpleNamespace()
def plan():
    f = dict(ok=True, rows={i: row(i, k) for i, k in ((1, "Pharmacy"), (2, "Estimate"), (3, "Summary"), (4, "Stock voucher"), (5, "Estimate"), (6, "Estimate"))}, kids={6}, picked=set(), dup=set(), final=set(), reading={}, link={}, parent={},
             asks=[dict(id=50, asset_bill_id=5, asked_by="server"), dict(id=60, asset_bill_id=6, asked_by="server"), dict(id=70, asset_bill_id=5, asked_by="shavez")])
    p = S.s736_plan(None, NOW, f); return [x["scan"] for x in p["ask"]] == [1] and sorted(p["withdraw"]) == [50, 60]
ck("W06 a paper that is no bill is never asked again; the server's own ask on it is withdrawn, a person's stays", plan)
# ---- the lists
con = sqlite3.connect(":memory:"); con.row_factory = sqlite3.Row; con.execute("CREATE TABLE s454_paper_missing (bill_id INTEGER)")
po = types.SimpleNamespace(scan_work=lambda c: dict(scan=[dict(bill_id=9, vendor="ALPHA", vendor_norm="ALPHA", bill_no="1", bill_date="2026-12-10", amount_p=100, month="2026-12")]), S441=None, _db=lambda: con)
S._po = lambda: po; S._want = lambda *a: True; S.intake = lambda v, **k: "/i?v=" + v
ORD = lambda i: dict(id=i, vendor="ALPHA", status="received", created_at="2026-12-1%d" % i, received_at="2026-12-15"); OS.awaiting_scan = lambda c: {"ALPHA": [ORD(1), ORD(2)]}
import order_due_book as DB_; DB_.on = lambda c: True; DB_.book_at = lambda c, now: now; DB_.tap_only = lambda c: {2}
ck("W07 a received order's line stays only when its goods came on reception's tap alone", lambda: [(x["kind"], x.get("order_id")) for x in S.scan_lines(con)] == [("marg", None), ("recv", 2)])
def stale():
    DB_.tap_only = lambda c: 1 / 0
    try: return len(S.scan_lines(con)) == 3
    finally: DB_.tap_only = lambda c: {2}
ck("W08 without the book every line stays", stale)
# ---- a card, a line
import order_d1053 as D53
E = dict(sn="A", vendor="ALPHA", lines=[1], state="pending", has_phone=True, phone="", wa="", sources=[])
S7.card_extra = lambda c, en, e: "<i>OLD</i>"
def card():
    with app.test_request_context(P):
        from flask import g
        x = S._card(False, E); g.s778_con = con; y = S._card(False, E)
        return "OLD" not in x and y == x.replace('</div></div><div class="two">', '</div><i>OLD</i></div><div class="two">', 1)
ck("W09 a card carries its old lines while the order page is drawn", card)
def chips():
    from flask import g
    D53.live = lambda c: True
    with app.test_request_context(P):
        a = S._s619_remove_chips(False, "b"); g.d1053_con = con; b = S._s619_remove_chips(False, "b"); c = S._s619_remove_chips(True, "b"); D53.live = lambda c: False; d = S._s619_remove_chips(False, "b")
    return bool(a) and b == "" and bool(c) and bool(d)
ck("W10 while Darpan decides, reception has no remove button; the doctor keeps it", chips)
# ---- the pages from their parts
S._auth_page = lambda: (dict(_en=False, user="alisha"), con, "sender", "alisha", None)
MARK = S.S778_MARK
def parts(**k):
    from flask import g
    S._order_page = lambda u, c, login: (("<x>" if g.s778_con is con and g.d1053_con is con else "<no>") + MARK + "</x>", 200, {}); S._op_red_box = k.get("red") or (lambda c, en, p: p + "1"); S._op_sent = lambda c, en, p: p + "2"
    S._d541 = lambda: types.SimpleNamespace(returns_html=lambda c, en: "R"); import reception_book as RB; RB.on = lambda c: bool(k.get("rb")); RB.page = lambda *a: k.get("rb")
    with app.test_request_context(P): return S.order_list()
ck("W11 Order karna hai: the page, then its parts in their order; a part that fails is left out", lambda: parts()[0] == "<x>" + MARK + "R</x>12" and parts(red=lambda *a: 1 / 0)[0] == "<x>" + MARK + "R</x>2" and parts(rb=("BOOK", 200, {}))[0] == "BOOK")
def strip():
    S._s618_doer = lambda c, l: l == "alisha"; S._s921_on = lambda c: True; OF.rec_body = lambda c, now: "STRIP"
    a = [S._s921_strip(con, *x) for x in (("sender", "alisha"), ("sender", "shavez"), ("owner", "manoj"))]; OF.rec_body = lambda c, now: 1 / 0
    return a == ["STRIP", "", ""] and S._s921_strip(con, "sender", "alisha") == ""
ck("W12 the purchase flow's strip is reception's alone; a fault leaves the home its own rows", strip)
def model():
    S._s736_facts = lambda c: dict(link={}, rows={}, reading={}, parent={}, ok=True); S.rescan_list = lambda c: dict(asks=[]); S.scan_lines = lambda c: [1, 2]; S.questions = lambda c: []; S._s618_owner_logins = lambda c: set(); S._scan_meta = lambda x: {}
    sr = types.SimpleNamespace(s740_model=lambda c: dict(questions=[1]), s750_reception_asks=lambda c: [1, 2, 3]); S._s736_sr = lambda: sr; vs = types.SimpleNamespace(reception_lines=lambda c: [1]); S._s973_vs = lambda: vs
    a = S.s736_model(con)["n"]; sr.s740_model = lambda c: 1 / 0; m = S.s736_model(con)
    return a == 2 + 1 + 3 + 1 and m["n"] == 6 and m["q740"] == [] and len(m["s750"]) == 3
ck("W13 Aaj ka bill kaam counts every group; one that cannot be read leaves the others", model)
print("RESULT %d/%d" % (n_ - bad, n_)); sys.exit(1 if bad else 0)
