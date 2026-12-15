# ============================================================================================== S1357_STATIONERY_SHAVEZ_ORDER
# S1357 (Scan App S711, 15-Dec-2026, the owner's word 08:16 IST: "Shavez shd also see the 0 stock items; he shd be able to build new
# orders also"). Two things, re-bound here as every block above:
#  1 THE ISSUE SCREEN (S1356's, while stationery.page_on is ON): the items with no stock are listed below the ones in stock -- greyed,
#    "stock nil", not tapped for an issue -- with "Order banao ›" beside them and beside the title, for whoever may make an order.
#  2 THE DEMAND ORDER (S1215's page, its Keep -- Copy / Print / Send -- and Close): the owner always; a manager (Shavez) while the
#    switch stationery.order_on is ON (absent = OFF = the owner only, as before). His back link goes to the issue screen.
S1357 = "S1357"
VERSION = "S1357"                                                     # noqa: F811
ORDER_SWITCH_S1357 = "stationery.order_on"                            # absent = OFF


def s1357_order_ok(db=None, role=None):
    role = _role() if role is None else role
    if role == "owner":
        return True
    if role != "manager":
        return False
    db = db if db is not None else AR.get_db()
    return (_setting(db, ORDER_SWITCH_S1357, "off") or "").strip().lower() == "on"


def _s1357_cuts():
    t = S1356_ISSUE_TPL
    for a in ("{% if nil %}<div class=nil>Stock nil ({{nil}}) — yahan nahi dikhte</div>{% endif %}", "<h2>Stationery issue</h2>", "</style>"):
        if t.count(a) != 1:
            raise ValueError("S1357 cut %r found %d times" % (a[:40], t.count(a)))
    t = t.replace("</style>",
                  "#s1356i .top{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;margin:0 0 10px}\n"
                  "#s1356i .top h2{margin:0}\n"
                  "#s1356i a.ord{display:inline-flex;align-items:center;min-height:40px;padding:0 14px;border-radius:10px;border:1px solid #0F5F5F;"
                  "color:#0F5F5F;font-size:14px;font-weight:600;text-decoration:none;background:#FFFFFF}\n"
                  "#s1356i .nilh{display:flex;align-items:center;justify-content:space-between;gap:8px;margin:14px 0 8px}\n"
                  "#s1356i .nilh b{font-size:14px;font-weight:600;color:#3A3A36}\n"
                  "#s1356i .nilr{display:flex;align-items:center;justify-content:space-between;gap:8px;min-height:44px;padding:0 12px;margin:0 0 6px;"
                  "border-radius:10px;border:1px dashed #CFCFC8;background:#F4F4F1;color:#6B6B66;font-size:15px}\n"
                  "#s1356i .nilr span{font-size:12px;white-space:nowrap}\n</style>", 1)
    t = t.replace("<h2>Stationery issue</h2>",
                  "<div class=top><h2>Stationery issue</h2>{% if order_url %}<a class=ord href=\"{{order_url}}\">Order banao ›</a>{% endif %}</div>", 1)
    t = t.replace("{% if nil %}<div class=nil>Stock nil ({{nil}}) — yahan nahi dikhte</div>{% endif %}",
                  "{% if nil_rows %}<div id=s1357nil><div class=nilh><b>Stock nil ({{nil_rows|length}})</b>"
                  "{% if order_url %}<a class=ord href=\"{{order_url}}\">Order banao ›</a>{% endif %}</div>"
                  "{% for i in nil_rows %}<div class=nilr data-id=\"{{i.id}}\"><b style=\"font-weight:500\">{{i.name}}</b><span>stock nil</span></div>"
                  "{% endfor %}</div>{% endif %}", 1)
    o = ORDER_TPL_S1215
    a = "<p style=\"margin:0 0 4px\"><a href=\"{{url_for('s568_stock')}}\">‹ Stationery</a></p>"
    if o.count(a) != 1:
        raise ValueError("S1357 cut: the order page's back link")
    o = o.replace(a, "<p style=\"margin:0 0 4px\"><a href=\"{{back_url}}\">‹ Stationery</a></p>", 1)
    return t, o


try:
    S1357_ISSUE_TPL, S1357_ORDER_TPL = _s1357_cuts()
except (ValueError, NameError) as _ex1357:
    S1357_ISSUE_TPL = S1357_ORDER_TPL = None
    print("stationery S1357: the templates could not be cut (%s) -- S1356's screen and the owner-only order page are served" % _ex1357,
          file=sys.stderr)


def _s1357_order_url(db):
    try:
        return url_for("stationery_order") if ("stationery_order" in AR.app.view_functions and s1357_order_ok(db)) else ""
    except Exception:                                                # noqa: BLE001
        return ""


_s1357_many_page_old = many_page


def many_page(db, ok, flow):                                          # noqa: F811  (S1357: re-bound -- the stock-nil items and Order banao)
    if S1357_ISSUE_TPL is None or not _s1356_on(db):
        return _s1357_many_page_old(db, ok, flow)
    try:
        items = item_rows(db, active_only=True)
        book = stock_book(db) if ok else {}
        often = _s1356_often(db) if ok else {}
        rows, nil_rows = [], []
        for i in items:
            st = book.get(i["id"], {"stock": 0.0})["stock"]
            if st is None or st <= 0:
                nil_rows.append({"id": i["id"], "name": i["name"]})
                continue
            rows.append({"id": i["id"], "name": i["name"], "unit": i["unit"], "stock": st, "often": json.dumps(often.get(i["id"], {}))})
        if isinstance(flow, dict):
            flow = dict(flow, name="Stationery issue")
        return AR.page(S1357_ISSUE_TPL, ok=ok, off=OFF_LINE, rows=rows, nil_rows=nil_rows, places=PLACES,
                       q=lambda x: _plain(x) if x is not None else "—", order_url=_s1357_order_url(db), flow=flow)
    except Exception as ex:                                          # noqa: BLE001
        print("stationery S1357: the issue screen failed (%r) -- S1356's screen is served" % ex, file=sys.stderr)
        return _s1357_many_page_old(db, ok, flow)


def s1357_order_page():
    """S1215's demand order page with its back link by role (the owner: the Stationery page; Shavez: the issue screen)."""
    db = AR.get_db()
    if not s1357_order_ok(db):
        abort(403)
    if S1357_ORDER_TPL is None:
        return s1215_order_page()
    back = url_for("s568_stock") if _role() == "owner" else url_for("s568_issue")
    rows = s1215_order_rows(db)
    return AR.page(ORDER_ROW_S1215 + S1357_ORDER_TPL, rows=rows, low_n=len([r for r in rows if r["is_low"]]), kept=s1215_kept(db),
                   send_vendor=S1235_VENDOR, send_to=supplier_phone(db, _skey(S1235_VENDOR)),
                   head=ORDER_HEAD_S1215, day=_today().strftime("%d-%m-%Y"), n=lambda x: _s1214_n(x) if x is not None else "—",
                   back_url=back, flow=AR._flow("Demand order", back))


def s1357_keep_post():
    if not s1357_order_ok():
        abort(403)
    return s1215_keep_post()


def s1357_close_post():
    if not s1357_order_ok():
        abort(403)
    return s1215_close_post()


def _s1357_reg():
    try:
        sw = sys.modules.get("switches")
        if sw is not None and hasattr(sw, "register"):
            sw.register(ORDER_SWITCH_S1357, "Demand orders for Shavez", "Stock & procedure room",
                        "Shavez makes, sends and closes stationery demand orders (you always can).", "off")
    except Exception:                                                # noqa: BLE001
        pass


_s1357_init_old = init


def init(ar):                                                         # noqa: F811  (S1357: re-bound -- the whole mount, then the order doors opened to the manager)
    v = _s1357_init_old(ar)
    vf = ar.app.view_functions
    if all(k in vf for k in ("stationery_order", "s1215_keep", "s1215_close")):
        vf["stationery_order"] = ar.checker_required(s1357_order_page)
        vf["s1215_keep"] = ar.checker_required(s1357_keep_post)
        vf["s1215_close"] = ar.checker_required(s1357_close_post)
    else:
        print("stationery S1357: the order routes are not mounted -- left as before", file=sys.stderr)
    _s1357_reg()
    return v
