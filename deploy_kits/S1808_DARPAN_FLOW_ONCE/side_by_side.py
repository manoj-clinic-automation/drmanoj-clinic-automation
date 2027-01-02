"""side_df.py FOLDER ASSETS OUT.json NOW PART(pages|doors|fail|live) -- every screen and door of darpan_kal.py and order_flow.py on a copy of the night's database, the clock stopped."""
import sys, os, json, re, sqlite3, time
R, AS, OUT, NOW, PART = sys.argv[1:6]; os.chdir(R); sys.path[:0] = [R, R + "/spine"]; DB = R + "/finance.db"
os.environ.update(SPINE_DB=R + "/spine/spine.db", FINANCE_DB=DB, ASSETS_DB=AS, ORDER_BOOK_LOCK=R + "/book.lock", ORDER_PUSH_NONE="1", PHONE_CHECK_DB=DB)
import datetime as _dt, socket, flask, werkzeug.test, sqlite3.dbapi2
if NOW != "now":
    RD, RDD = _dt.datetime, _dt.date; FIX = RD.fromisoformat(NOW)
    class FD(RD):
        @classmethod
        def now(cls, tz=None): return cls(FIX.year, FIX.month, FIX.day, FIX.hour, FIX.minute, FIX.second) if tz is None else cls.fromtimestamp(FIX.timestamp(), tz)
        @classmethod
        def today(cls): return cls.now()
    class FDD(RDD):
        @classmethod
        def today(cls): return cls(FIX.year, FIX.month, FIX.day)
    _dt.datetime, _dt.date = FD, FDD
def _shut(self, a): raise OSError("the walk speaks to nobody")
socket.socket.connect = _shut; socket.socket.connect_ex = lambda self, a: 111
import threading; threading.Thread.start = lambda self: self.run()               # what runs behind a page runs in it: the same order every time
import subprocess; subprocess.Popen = lambda *a, **k: 1 / 0
from flask import Flask, g
USER = {"u": "manoj"}; ROLE = {"manoj": ["checker"], "shavez": ["maker"], "alisha": ["maker"], "shivani": ["maker"], "darpan": ["maker"], "amir": ["viewer"], "bhawna": ["viewer"], "bhati": ["viewer"]}
app = Flask("x")
def db():
    if "cx" not in g: g.cx = sqlite3.connect(DB, timeout=30); g.cx.row_factory = sqlite3.Row
    return g.cx
@app.teardown_appcontext
def bye(e):
    c = g.pop("cx", None)
    if c: c.close()
def req(*roles, unit=None):
    r = ROLE[USER["u"]]
    if roles and not set(roles) & set(r): return None, (json.dumps(dict(ok=False, error="role")), 403)
    return dict(user=USER["u"], username=USER["u"], name=USER["u"], roles=r), None
import purchase_app as PA, porders as PO
PA.init(app, db, req, unit="medical", assets_db=AS, marg_token="tok"); PO.init(app, db, req)
import darpan_kal as DK
DK.init(app, db, req, unit="medical")
if "/finance/approvals" not in [str(r) for r in app.url_map.iter_rules()]:         # the Sanjeevni Hub is a FILE answer with a tag: S1061 / S1063 stand on that
    _h = [f for f in ("sanjeevni_approvals.html", "approvals.html", "finance_ui/approvals.html", "darpan_month.html") if os.path.exists(R + "/" + f)][0]; app.add_url_rule("/finance/approvals", "hubfile", lambda: flask.send_file(R + "/" + _h))
if not os.path.exists(DK.CARD_JS): open(DK.CARD_JS, "w").write("//made up\n")
import porders_s454 as S, order_sheet as OS, order_flow as OF
c = app.test_client(); O = {}; T = {}; P = ""; DAY = time.strftime("%Y-%m-%d")
def n(t):
    t = re.sub(r"\b(?:91)?[6-9]\d{9}\b", "<m>", t)
    t = re.sub(DAY + r"[T ]\d\d:\d\d(:\d\d(\.\d+)?)?", "<t>", t)
    t = re.sub(r"built \d\d:\d\d \d\d-\d\d-\d{4}", "built <t>", t)
    if NOW == "now": t = re.sub(r"(s=\d*&amp;t=|\bt=)\d+", r"\1<t>", t)
    return t
def call(k, u, **kw):
    post = kw.pop("post", 0); t0 = time.time()
    try:
        r = (c.post if post else c.get)(P + u, **kw); b = r.get_data()
        O[k] = "%d %s %s" % (r.status_code, r.headers.get("Location", ""), n(b.decode("utf-8")) if "pdf" not in (r.mimetype or "") else "pdf %d" % (len(b) // 400))
    except Exception as e: O[k] = "RAISED %r" % e
    T[k] = round(time.time() - t0, 2)
def fn(k, f):
    with app.test_request_context(P + "/"):
        try: r = f(db())
        except Exception as e: r = "RAISED %r" % e
        O["fn:" + k] = n(json.dumps(r, ensure_ascii=False, default=lambda o: sorted(map(str, o)) if isinstance(o, set) else str(o), sort_keys=True))
def dump(k):
    x = sqlite3.connect(DB)
    for (t,) in x.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
        if t.startswith(("purchase_order", "order_", "scan_rescan", "s454", "s708", "s711", "s740", "supplier_msg", "setting", "purchase_audit", "purchase_scan_", "porder", "ortho", "carry", "darpan_", "cash_", "pos_", "bank_standin", "day_", "s1327", "marg_hand", "item_alias", "med_names")): O["db:%s:%s" % (k, t)] = [n(re.sub(r"(<t>', '1\.1', )[\d.]+", r"\1s", n(repr(tuple(r)[1:] if t == "purchase_audit" else tuple(r))))) for r in x.execute('SELECT * FROM "%s"' % t)]
    x.close()
q = lambda s: [r for r in sqlite3.connect(DB).execute(s).fetchall()]
K = "/finance/darpan/kal"; F = "/finance/porders"; NOWD = _dt.datetime.now(); D0 = NOWD.date()
DAYS = [(D0 - _dt.timedelta(days=i)).isoformat() for i in range(0, 6)] + ["2026-12-26", "2026-08-20", "junk"]
def pages(tag, who=("manoj", "darpan", "shavez", "alisha", "bhawna", "amir"), short=False):
    for u in who:
        USER["u"] = u; t = tag + u + " "
        for p in ("", "/" + DAYS[1], "/api/day", "/api/mine", "/api/pending", "/month", "/api/month", "/api/owner", "/api/order", "/api/order/flow", "/order/sheet", "/api/order/items?q=meg", "/api/order/book/find?q=meg", "/api/order/look", "/card", "/cash_card.js", "/api/s1328/card", "/api/s1328/asks"):
            if not short or p in ("/api/day", "/api/order", "/api/order/look"): call(t + "kal" + p, K + p)
        for d in DAYS[1:3] if short else DAYS: call(t + "day " + d, K + "/api/day?date=" + d)
        for p in ("/flow", "/flow?rec=1", "/api/flow/items?q=meg", "/api/flow/dealers?q=ke", "", "/s454/order", "/api/today", "/api/preturn"):
            if not short or p in ("/flow", "", "/s454/order"): call(t + "flow" + p, F + p)
        for p in ("/finance/purchase/page/hub", "/finance/purchase/page/check", "/finance/purchase/page/scans", "/finance/purchase/page/pay", "/finance/purchase/page/pay/2026-12", "/finance/stockcheck/", "/finance/approvals", "/finance/purchase/page/book"):
            if not short or p.endswith(("check", "scans", "approvals", "hub", "stockcheck/")): call(t + p, p, headers={"If-None-Match": '"x"', "If-Modified-Since": "Sat, 01 Jan 2028 00:00:00 GMT"})
def facts(tag):
    now = NOWD
    for mth in (None, "2026-12"): fn(tag + "groups %s" % mth, lambda cx: OF.groups(cx, now, month=mth))
    fn(tag + "groups nb", lambda cx: OF.groups(cx, now, with_bills=False)); fn(tag + "line", lambda cx: OF.needs_you_line(cx, now)); fn(tag + "hub", lambda cx: [__import__("order_track").owner_line(cx, now), __import__("order_s778").owner_lines(cx)])
    its = [r[0] for r in q("SELECT DISTINCT item FROM purchase_line ORDER BY id DESC LIMIT 60")]; fn(tag + "other", lambda cx: [OF._other_dealer(cx, x, sn) for x in its for sn in ("KEDAR PHARMACEUTICAL", "", None)])
    for who in (("owner", "dr_manoj"), ("staff", None), ("recipient", "dr_bhawna")): fn(tag + "tab " + who[0], lambda cx: DK._s485_payload(cx, who)); fn(tag + "ortho", DK._ortho_short_safe); fn(tag + "orders", DK._orders_today_safe)
facts("0 ")
if not PART.startswith("fail"): pages("1 ", ("manoj", "darpan", "alisha", "bhawna") if PART == "live" else ("manoj", "darpan", "shavez", "alisha", "bhawna", "amir"))
dump("1")
if PART == "doors":
    J = lambda k, p, **b: call(k, p, post=1, json=b)
    for d in DAYS[:5]: USER["u"] = "darpan"; J("handover " + d, K + "/api/handover", date=d, handed_p=500000, handed_to="dr_bhawna", reason=(None, "other", DK.REASONS[0], list(DK.REASONS)[-1], "x")[DAYS.index(d)], reason_note="walk"); USER["u"] = "bhawna"; J("count " + d, K + "/api/log", entries=[dict(date=d, amount_p=490000)], date=d, amount_p=490000); J("count2 " + d, K + "/api/log", entries=[dict(date=d, amount_p=490000)])
    fn("log", lambda cx: [DK._log_one(cx, dict(user=u), w, d, a, "dr_bhawna") for d in DAYS[:7] + ["2027-02-01"] for u, w in (("bhawna", ("recipient", "dr_bhawna")), ("manoj", ("owner", "dr_manoj")), ("x", ("recipient", "dr_manoj"))) for a in (None, 480000, -5, 470000)])
    fn("undo received", lambda cx: (cx.execute("UPDATE darpan_kal_day SET received_at=NULL, received_by=NULL WHERE business_date>='2026-12-20'"), cx.commit(), 1)[-1])
    fn("log2", lambda cx: ([DK._log_one(cx, dict(user="bhawna"), ("recipient", "dr_bhawna"), d, a, "dr_bhawna") for d in DAYS[:7] for a in (-5, 470000, None)], cx.commit())[0]); USER["u"] = "bhawna"; J("received", K + "/api/received", dates=DAYS[:3], date=DAYS[1])
    for u in ("darpan", "manoj", "alisha"):
        USER["u"] = u; tb = json.loads(O["fn:0 tab staff"]); bk = (tb.get("book") or {}); J(u + " decide", K + "/api/order/d1053", do="decide", id=1, answer="later"); J(u + " bad", K + "/api/order/d1053", do="x")
        for do in ("qty", "remove", "tick", "add"): J(u + " sys " + do, K + "/api/order/sys", do=do, item="MEG QCS", delta=1, sn="KEDAR PHARMACEUTICAL")
        for do in ("cover", "due", "tick", "xline", "xok"): J(u + " x " + do, K + "/api/order/x", do=do, line=1, line_id=449, answer="ok")
        for do in ("qty", "add", "oos", "remove"): J(u + " book " + do, K + "/api/order/book", do=do, line_id=449, item="MEG QCS", delta=1, sn="KEDAR PHARMACEUTICAL")
        L = [(dd.get("sn") or dd.get("supplier_norm"), l) for dd in (bk.get("dealers") or []) for l in (dd.get("lines") or [])][:4]; lk = tb.get("look") or {}; ll = [l for dd in (lk.get("dealers") or lk.get("groups") or [lk]) for l in (dd.get("lines") or dd.get("rows") or [])][:4]
        for (sn_, l), do in zip(L, ("qty", "oos", "remove", "add")): J(u + " bookL " + do, K + "/api/order/book", **dict({k: v for k, v in l.items() if not isinstance(v, (list, dict))}, do=do, sn=sn_, delta=1))
        for l, do in zip(ll, ("keep", "qty", "remove", "undo")): J(u + " lookL " + do, K + "/api/order/look", **dict({k: v for k, v in l.items() if not isinstance(v, (list, dict))}, do=do, delta=1, day=lk.get("day"), at=lk.get("at")))
        for (pid, it, sn_), (pp, kw) in zip([(r[0], (json.loads(r[2] or "[]") or [{}])[0].get("item"), r[1]) for r in q("SELECT id, supplier_norm, lines FROM order_proposal WHERE day<='%s' ORDER BY (status='open') DESC, id DESC LIMIT 5" % D0)], (("hold", dict(hold=True)), ("hold", dict(hold=False)), ("qty", dict(dir=1)), ("qty", dict(dir=-1)), ("pakka", dict(all=True)))): J(u + " list " + pp, K + "/api/order/" + pp, pid=pid, item=it, supplier_norm=sn_, **kw)
        for do in ("keep", "qty", "undo", "remove"): J(u + " look " + do, K + "/api/order/look", do=do, line_id=449, delta=1)
        J(u + " ortho", K + "/api/ortho", action="yes", items=[]); J(u + " pos", K + "/api/pos-total", date=DAYS[1], amount_p=10000); J(u + " pos decide", K + "/api/pos-total/decide", date=DAYS[1], do="confirm"); J(u + " owner decide", K + "/api/owner/decide", date=DAYS[2], decision="accept")
        J(u + " remind", K + "/api/s1328/remind", date=DAYS[1]); J(u + " notrec", K + "/api/s1328/not_received", date=DAYS[1]); J(u + " hold", K + "/api/order/hold", id=1, item="MEG QCS", hold=True); J(u + " pakka", K + "/api/order/pakka", sn="KEDAR PHARMACEUTICAL")
        J(u + " final", K + "/api/order/d1053", do="final"); J(u + " sys final", K + "/api/order/sys", do="final")
        o = q("SELECT id, (SELECT MIN(id) FROM purchase_order_line l WHERE l.order_id=o.id) FROM purchase_order o ORDER BY (status='sent') DESC, id DESC LIMIT 4")
        for i, do in enumerate(("called", "refused", "oosrow", "again", "oos", "sub", "fly")): J(u + " rec " + do, F + "/api/flow/rec", do=do, oid=o[i % 4][0], lid=o[i % 4][1])
        G = json.loads(O["fn:0 groups None"]); sh = G.get("_s926") or []; run = [x for k in ("late", "way", "arr", "gap") for x in (G.get(k) or [])]
        if u == "manoj":
            for i, do in enumerate(("same", "two", "sub_by", "sub_by_ok", "sub_by_return", "other2", "again_sh", "wait2", "not_now", "stop", "undo_tap", "came", "again", "oos", "close", "wait", "other", "drop", "sub_ok", "sub_return")):
                for x in sh[i % 3::3][:3] if len(sh) > 8 else sh: J(u + " act %s %s" % (do, x["key"]), F + "/api/flow/act", do=do, oid=x["oid"], lid=x["lid"], na=(x.get("na") or {}).get("id"), item=x["item"], sn=x["sn"], sub_item="MEG QCS", to_sn="YUVIKA SURGICALS", note="w")
            for x in run[:4]: J(u + " act chase %s" % x["id"], F + "/api/flow/act", do="chase", oid=x["id"])
        else: J(u + " act chase", F + "/api/flow/act", do="chase", oid=o[0][0])
        for i, x in enumerate(run[:6]): J(u + " rec2 %s" % x["id"], F + "/api/flow/rec", do=("oosrow", "called", "oos", "sub", "again", "refused")[i], oid=x["id"], lid=x["lines"][0].get("id") or x["lines"][0].get("lid"))
        J(u + " scan", F + "/api/flow/scan", scan=500, do="aside", why="w"); J(u + " scanset", F + "/api/flow/scanset", rs=2, pct=1); J(u + " claim", K + "/api/claim-answer", id=1, answer="x"); J(u + " retans", K + "/api/return-answer", date=DAYS[1], bill="x", answer="other"); dump(u)
    facts("2 "); pages("2 ", ("manoj", "darpan", "alisha", "bhawna"))
if PART.startswith("fail"):
    import order_today, order_road, order_sheetcheck, order_day_watch, darpan_book, look_first, order_d1053, purchase_return, order_due_book, purchase_month_line, purchase_bills_page, purchase_check_page, purchase_orders_page, stock_list_page, order_rules, order_sheet, order_judge
    boom = lambda *a, **k: 1 / 0
    for name, mod, at in (("one list", order_d1053, "darpan_payload"), ("sys", order_today, "payload"), ("road", order_road, "tab_state"), ("road ensure", order_road, "ensure"), ("check", order_sheetcheck, "tab"), ("check on", order_sheetcheck, "on"), ("hold", order_day_watch, "box"), ("book", darpan_book, "tab"), ("look", look_first, "card"), ("ret owner", purchase_return, "insert_owner"),
                          ("ret rec", purchase_return, "insert_reception"), ("due", order_due_book, "regroup"), ("ml", purchase_month_line, "html"), ("bp", purchase_bills_page, "dress"), ("cp", purchase_check_page, "dress"), ("op", purchase_orders_page, "dress"), ("sl", stock_list_page, "dress"), ("day", order_rules, "day_summary"), ("newest", order_sheet, "newest_sheet"),
                          ("judge", order_judge, "judge"), ("mine", DK, "s1370_mine"), ("counted", DK, "s1327_counted"), ("bar", OF, "s1060_bar"), ("short", OF, "shortages"), ("intake", S, "intake"))[int(PART[4:] or 0) - 1::4]:
        was = getattr(mod, at); setattr(mod, at, boom); pages("F " + name + " ", ("manoj", "darpan", "alisha"), True); facts("F " + name + " "); setattr(mod, at, was)
json.dump(dict(O=O, T=T), open(OUT, "w"), ensure_ascii=False)
print(len(O), "answers; raised", sum(isinstance(v, str) and v.startswith(("RAISED", '"RAISED')) for v in O.values()), "| 200s", sum(isinstance(v, str) and v.startswith("200") for v in O.values()), "| 500s", [k for k, v in O.items() if isinstance(v, str) and v.startswith("500")][:5], "| slowest", sorted(((v, k) for k, v in T.items()), reverse=True)[:2])
