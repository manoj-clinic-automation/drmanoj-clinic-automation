"""side_po.py FOLDER ASSETS OUT.json NOW PART(pages|doors|fail|live) -- every screen and door of porders_s454.py on a copy of the night's database, the clock stopped."""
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
USER = {"u": "manoj"}; ROLE = {"manoj": ["checker"], "shavez": ["maker"], "alisha": ["maker"], "shivani": ["maker"], "darpan": ["maker"], "amir": ["viewer"], "bhati": ["viewer"]}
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
import porders_s454 as S, order_sheet as OS
c = app.test_client(); O = {}; T = {}; P = "/finance/porders"; DAY = time.strftime("%Y-%m-%d")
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
        if t.startswith(("purchase_order", "order_", "scan_rescan", "s454", "s708", "s711", "s740", "supplier_msg", "setting", "purchase_audit", "purchase_scan_", "porder", "ortho", "carry")): O["db:%s:%s" % (k, t)] = [n(re.sub(r"(<t>', '1\.1', )[\d.]+", r"\1s", n(repr(tuple(r)[1:] if t == "purchase_audit" else tuple(r))))) for r in x.execute('SELECT * FROM "%s"' % t)]
    x.close()
q = lambda s: [r for r in sqlite3.connect(DB).execute(s).fetchall()]
def sup():
    with app.test_request_context(P + "/"): return [e["sn"] for e in OS.entries(db())], sorted({l["supplier_norm"] for l in OS.old_lines(db())})
def pages(tag, who=("manoj", "shavez", "alisha", "darpan", "bhati"), short=False):
    es, olds = sup(); from urllib.parse import quote
    for u in who:
        USER["u"] = u; t = tag + u + " "
        for p in ("", "?old=1", "/s454/order", "/s454/order?all=1", "/s454/order/whatsapp", "/s454/old", "/s454/maal", "/s454/scan", "/s454/credit", "/s454/q", "/s454/q?nobill=1", "/s454/purana/2026-09", "/s454/scans", "/s454/rescan", "/s454/late",
                  "/s454/track", "/s454/billkaam", "/s454/billkaam?all=scan", "/s454/billkaam?all=q", "/s454/abnahi", "/s454/short", "/api/reception_card", "/api/s454/state", "/s454/sheet.pdf", "/s454/marg.pdf", "/flow", "/s454/maal/%d" % q("SELECT MAX(id) FROM purchase_order")[0][0]): (not short or p in ("", "/s454/order", "/s454/order/whatsapp", "/s454/billkaam", "/s454/late", "/s454/scan", "/s454/track", "/api/reception_card")) and call(t + p, p)
        for sn in (es[:1] + olds[:1] if short else es[:6] + olds[:4] + ["NOBODY"]): call(t + "sup " + sn, "/s454/order/" + quote(sn, safe="")); call(t + "edit " + sn, "/s454/order/" + quote(sn, safe="") + "?edit=1")
def facts(tag):
    fn(tag + "model", lambda cx: {k: v for k, v in S.s736_model(cx).items()}); fn(tag + "scan", S.scan_lines); fn(tag + "scan parked", lambda cx: S.scan_lines(cx, "parked", "2026-09")); fn(tag + "rows", S._s619_rows); fn(tag + "counts", S.counts)
    def plan(cx):
        p = S.s736_plan(cx); return dict(ok=p["ok"], ask=p["ask"], esc=p["escalated"], wd=sorted(p["withdraw"]))
    fn(tag + "plan", plan); fn(tag + "needs", lambda cx: __import__("order_rules").needs_you_lines(cx)); fn(tag + "view", S.s736_view); fn(tag + "red", lambda cx: __import__("order_s778").red_lines(cx)); fn(tag + "entries", lambda cx: OS.entries(cx))
fn("differs", lambda cx: [PO._s440_differs(a, b, m) for a in (None, 0, 100, 5000, 5150, 99000) for b in (-500, 0, 100, 5000, 99100) for m in ("2026-12", "2026-08", None)])
facts("0 "); pages("1 ", ("manoj", "shavez", "alisha", "darpan") if PART == "live" else ("manoj", "shavez", "alisha", "darpan", "bhati")); fn("cron", lambda cx: OS.cron_pass(cx, "walk")); dump("1")
if PART == "doors":
    J = lambda k, p, **b: call(k, p, post=1, json=b)
    for u in ("alisha", "manoj"):
        USER["u"] = u; es, olds = sup(); E = es[0] if es else "X"; E2 = es[1] if len(es) > 1 else E
        ln = json.loads(O["fn:0 entries"]); l0 = (ln[0]["lines"][0] if ln else dict(src="sheet", ref="1", item="X")); b = dict(src=l0["src"], ref=l0["ref"], item=l0["item"])
        J(u + " qty", "/api/s454/qty", delta=1, **b); J(u + " remove", "/api/s454/qty", remove=1, reason="not_now", **b); J(u + " raise", "/api/d1053/raise", sn=E, **b); J(u + " raise order", "/api/d1053/raise", oid=q("SELECT MAX(id) FROM purchase_order")[0][0])
        J(u + " na", "/api/s778/na", sn=E, **b); J(u + " again", "/api/s778/again", kind="late", ref="209:1"); J(u + " na_answer", "/api/s778/na_answer", id=17, answer="stop"); J(u + " na_undo", "/api/s778/na_undo", id=16); J(u + " dealer_ok", "/api/s778/dealer_ok", sn=E, item=l0["item"]); J(u + " move", "/api/s778/move", **b)
        J(u + " reorder", "/api/s454/reorder", line=(q("SELECT id FROM order_sheet_line WHERE state='old' ORDER BY id DESC LIMIT 1") or [(1,)])[0][0]); J(u + " call", "/api/s454/call", sn=E); J(u + " ordered", "/api/s454/ordered", sn=E2)
        J(u + " wa bad", "/api/s454/whatsapp", sns=["X"]); J(u + " wa", "/api/s454/whatsapp", sns=sup()[0]); J(u + " later", "/api/s454/later", order=q("SELECT MAX(id) FROM purchase_order")[0][0])
        o = q("SELECT id, (SELECT MIN(id) FROM purchase_order_line l WHERE l.order_id=o.id) FROM purchase_order o WHERE status='sent' ORDER BY id DESC LIMIT 2")
        for oid, lid in o[:1]: J(u + " arrive", "/api/s454/arrive", order=oid, lines=[dict(id=lid, came=1)], all=False); J(u + " arrive all", "/api/s454/arrive", order=oid, all=True)
        qs = json.loads(O["fn:0 model"]).get("q740") or []
        for i, x in enumerate(qs[:2]): J(u + " wapsi %d" % i, "/api/s740/wapsi", bill=x["bill_id"], yes=bool(i % 2))
        J(u + " wapsi bad", "/api/s740/wapsi", bill="x"); J(u + " wapsi none", "/api/s740/wapsi", bill=1, yes=True)
        sc = [r[0] for r in q("SELECT asset_bill_id FROM purchase_scan_link ORDER BY bill_id DESC LIMIT 3")]
        J(u + " rescan", "/api/s454/rescan", asset_bill_id=sc[0], reason="blurred"); J(u + " rescan wd", "/api/s454/rescan/withdraw", id=q("SELECT MAX(id) FROM scan_rescan_ask")[0][0])
        bills = [r[0] for r in q("SELECT id FROM purchase_bill WHERE month='2026-12' AND id NOT IN (SELECT bill_id FROM purchase_scan_link) ORDER BY id LIMIT 2")]; J(u + " missing", "/api/s454/paper_missing", bills=bills)
        mq = json.loads(O["fn:0 model"]).get("q") or []
        for x in mq[:2]: J(u + " confirm", "/api/s454/confirm", scan=x["scan"], bill=x["bill"], yes=True)
        J(u + " bill", "/api/d1053/bill", id=(q("SELECT MAX(id) FROM order_d1053_billq") or [(1,)])[0][0], act="keep"); J(u + " bill back", "/api/d1053/bill", id=1, act="returned"); call(u + " bill page", "/d1053/bill/500"); J(u + " setting", "/api/s454/setting", key="porders.simple", value="1")
        J(u + " clinic", "/api/s909/clinic_number", number="12"); J(u + " test", "/api/s454/test_send")
        J(u + " rec", "/api/flow/rec", do="again", oid=1); J(u + " rec raise", "/api/flow/rec", do="raise", oid=q("SELECT MAX(id) FROM purchase_order")[0][0]); dump(u)
        fn("cron " + u, lambda cx: {k: v for k, v in OS.cron_pass(cx, "walk").items()}); pages(u + " after ", ("manoj", "alisha")); facts(u + " after ")
if PART == "fail":
    import order_s778, order_d1053, order_d1053_msg, reception_book, order_flow, order_due_book, voucher_scan, scan_register, order_track, phone_check
    boom = lambda *a, **k: 1 / 0
    for name, mod, at in (("s7 red", order_s778, "ok_html"), ("s7 extra", order_s778, "wrong_dealer" if hasattr(order_s778, "wrong_dealer") else "wrong_count"), ("d live", order_d1053, "live"), ("d locked", order_d1053, "locked"), ("d sent", order_d1053, "sent_html"), ("msg", order_d1053_msg, "returns_html"),
                          ("rb", reception_book, "page"), ("rb on", reception_book, "on"), ("rec", order_flow, "rec_body"), ("due", order_due_book, "tap_only"), ("vs", voucher_scan, "reception_lines"), ("link", voucher_scan, "intake_link"), ("q740", scan_register, "s740_model"), ("sync", scan_register, "s740_sync"),
                          ("s750", scan_register, "s750_reception_asks"), ("late", order_track, "late_orders"), ("phone", phone_check, "card_block")):
        was = getattr(mod, at); setattr(mod, at, boom); pages("F " + name + " ", ("manoj", "alisha"), True); facts("F " + name + " "); setattr(mod, at, was)
json.dump(dict(O=O, T=T), open(OUT, "w"), ensure_ascii=False)
print(len(O), "answers; raised", sum(isinstance(v, str) and v.startswith(("RAISED", '"RAISED')) for v in O.values()), "| 200s", sum(isinstance(v, str) and v.startswith("200") for v in O.values()), "| cards", len(json.loads(O["fn:0 entries"])), "| slowest", sorted(((v, k) for k, v in T.items()), reverse=True)[:2])
