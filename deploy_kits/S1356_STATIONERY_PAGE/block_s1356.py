# ============================================================================================== S1356_STATIONERY_PAGE
# S1356 (Scan App S711, 15-Dec-2026, the owner's 'build' 07:19 IST on mock-up v3 -- canvas WqiLTYFAqp3btu5QHHM8Xg; his issue:
# "stationary page is too long and issue links are hidden, adhoc issue is cumbersome, page needs a revamp"). Behind ONE switch,
# stationery.page_on (absent = OFF: the page and the screen exactly as before). Nothing is written by this block; every save goes
# through the posts above, unchanged.
#  1 THE OWNER'S PAGE /stationery: four buttons (Issue something . Monthly sets . Received . Demand order), four boxes (to order,
#    the monthly count, Variety unpaid, the statement), ONE stock list with tabs (All . Numbered . Printed . Regular . Lab stock .
#    Needs a look) and an Issue button on each row that has stock, then four folds, shut: This month (the count, the issues with
#    Void, the counts, the papers) . Variety Stationers (suppliers, to sort, NK, the account, the statement) . Received and new
#    prints . Settings (the many-items switch, the item list). Each fold is the old page's own part, its template cut from the
#    old template (each cut found exactly once, else the old page is served). /stationery?view=old is the old page, always.
#  2 THE ISSUE SCREEN (while stationery.many is ON too): "Stationery issue" -- Kisko issue kiya?, a search box, only the items in
#    stock (the ones that place got most in 180 days first), a tap adds one, − and + in the basket, ONE Save to S585's post (its
#    checks unchanged). ?item=<id> starts the basket with that item. "Purana screen" (?one=1) as before.
S1356 = "S1356"
VERSION = "S1356"                                                     # noqa: F811
PAGE_SWITCH_S1356 = "stationery.page_on"                              # absent = OFF


def _s1356_on(db):
    return (_setting(db, PAGE_SWITCH_S1356, "off") or "").strip().lower() == "on"


def _s1356_cut(t, a, b, with_b=True):
    if not t or t.count(a) != 1:
        raise ValueError("S1356 cut %r found %d times" % (a[:40], (t or "").count(a)))
    i = t.index(a)
    j = t.find(b, i + len(a))
    if j < 0:
        raise ValueError("S1356 cut end %r not found" % b[:40])
    return t[i:j + (len(b) if with_b else 0)]


def _s1356_parts():
    p = {}
    p["month"] = _s1356_cut(STOCK_TPL, "<div class=card><b>Count</b>", "{{flow_bottom}}", with_b=False)
    p["switch"] = _s1356_cut(STOCK_TPL, "<div class=card id=s585switch>", "</form></div>")
    src = S1214_STOCK_TPL or STOCK_TPL
    p["items"] = src[src.index("<div class=card id=s568items>"):] if src.count("<div class=card id=s568items>") == 1 else None
    if p["items"] is None:
        raise ValueError("S1356 cut: the item list")
    p["style"] = _s1356_cut(S1214_TOP_TPL, "<style>", "</style>")
    p["recv"] = _s1356_cut(S1214_TOP_TPL, "<section id=s1214recv>", "</section>")
    p["print"] = _s1356_cut(S1214_TOP_TPL, "<details class=add id=s1214printf>", "</details>")
    p["print_js"] = _s1356_cut(S1214_TOP_TPL, "<script>(function(){var s=document.getElementById('s1214pitem')", "</script>")
    return p


try:
    PARTS_S1356 = _s1356_parts()
except (ValueError, NameError, AttributeError) as _ex1356:
    PARTS_S1356 = None
    print("stationery S1356: the old page could not be cut (%s) -- the old page is served" % _ex1356, file=sys.stderr)


def _s1356_reg():
    try:
        sw = sys.modules.get("switches")
        if sw is not None and hasattr(sw, "register"):
            sw.register(PAGE_SWITCH_S1356, "New stationery page", "Stock & procedure room",
                        "Your short Stationery page and the new issue screen (the issue screen needs 'many items' ON too).", "off")
    except Exception:                                                # noqa: BLE001
        pass


def _s1356_used30(db):
    since = (_today() - datetime.timedelta(days=30)).isoformat()
    out = {}
    for r in db.execute("SELECT item_id, SUM(qty) FROM stationery_move WHERE voided_at='' AND COALESCE(by_whom,'')<>? AND day>=? "
                        "GROUP BY item_id", (HISTORY_BY, since)).fetchall():
        out[r[0]] = r[1] or 0
    return out


def _s1356_lasts(stock, used):
    if stock is None or not used or used <= 0 or stock <= 0:
        return "—"
    return "%.1f mo" % (stock / used)


def s1356_rows(db, m):
    """One list from the model's four parts: kind (num . prn . reg . lab), name, where, stock, used a month, lasts, order at, the
    line under the name, flag (needs a look), and the item id when an Issue button belongs on the row."""
    n = _s1214_n
    q = lambda x: n(x) if x is not None else "—"                     # noqa: E731
    used30 = _s1356_used30(db)
    rows = []
    for r in m.get("num") or []:
        sub = r.get("books") or ""
        if not sub:
            sub = ("No. %s in use" % r["now"]) if r.get("now") is not None else (r.get("note") or "")
        rows.append({"kind": "num", "name": r["name"], "where": r["where"], "stock": q(r.get("rem")), "used": q(r.get("used")),
                     "lasts": ("%.1f mo" % r["lasts"]) if r.get("lasts") else "—", "low": q(r.get("low")), "sub": sub,
                     "flag": bool(r.get("is_low")), "iid": None})
    for r in m.get("cnt") or []:
        now, unit = r.get("now"), r.get("unit") or ""
        sub, flag = "", bool(r.get("is_low"))
        if r.get("never"):
            sub = "; ".join("received %s on %s" % (n(x["qty"]), x["day"]) for x in r.get("recv_only") or []) or "not counted yet"
        elif r.get("exp"):
            e = r["exp"]
            sub = "expected %s from the X-ray records" % (q(e.get("val")))
            if e.get("off"):
                sub += " · off by %s" % n(e["off"])
                flag = True
        rows.append({"kind": "prn", "name": r["name"], "where": r["where"], "stock": ("%s %s" % (q(now), unit)).strip() if now is not None else "—",
                     "used": q(r.get("used")), "lasts": _s1356_lasts(now, r.get("used")), "low": q(r.get("low")), "sub": sub, "flag": flag,
                     "iid": r["id"] if (now or 0) > 0 else None})
    for r in m.get("reg") or []:
        st, unit = r.get("stock"), r.get("unit") or ""
        u = used30.get(r["id"])
        out = st is not None and st <= 0
        rows.append({"kind": "reg", "name": r["name"], "where": "Main stock", "stock": ("%s %s" % (q(st), unit)).strip() if st is not None else "—",
                     "used": q(u) if u else "—", "lasts": _s1356_lasts(st, u), "low": q(r.get("low")), "sub": "stock nil" if out else "",
                     "flag": bool(r.get("is_low")) or out, "iid": r["id"] if (st or 0) > 0 else None})
    for r in m.get("shelf") or []:
        rows.append({"kind": "lab", "name": r["name"], "where": "Lab stock", "stock": ("%s %s" % (q(r.get("count")), r.get("unit") or "")).strip()
                     if r.get("count") is not None else "—", "used": q(r.get("used")), "lasts": "—", "low": "—",
                     "sub": "Sukhveer counts it each month", "flag": False, "iid": None})
    return rows


S1356_PAGE_TPL = """<style>
#s1356{font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#1C1C1A;max-width:1180px}
#s1356 h1{margin:0 0 12px;font-size:26px}
#s1356 .btns{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 14px}
#s1356 .btns a{display:inline-flex;align-items:center;min-height:44px;padding:0 16px;border-radius:10px;border:1px solid #CFCFC8;background:#FFFFFF;color:#1C1C1A;font-weight:500;font-size:15px;text-decoration:none}
#s1356 .btns a.pri{background:#0F5F5F;border-color:#0F5F5F;color:#FFFFFF;font-weight:600}
#s1356 .boxes{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px;margin:0 0 14px}
#s1356 .box{background:#FFFFFF;border:1px solid #E2E2DC;border-radius:12px;padding:10px 14px;display:flex;flex-direction:column;gap:2px}
#s1356 .box.amb{background:#FFF7ED;border-color:#F2D3AE}
#s1356 .box .k{font-size:12px;color:#5C5C57}#s1356 .box .v{font-size:18px;font-weight:600}#s1356 .box .s{font-size:12px;color:#5C5C57}
#s1356 .stock{background:#FFFFFF;border:1px solid #E2E2DC;border-radius:14px;margin:0 0 14px}
#s1356 .sh{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;padding:12px 14px;border-bottom:1px solid #ECECE6}
#s1356 .sh h2{margin:0;font-size:18px}
#s1356 .tabs{display:flex;flex-wrap:wrap;gap:6px}
#s1356 .tabs button{min-height:36px;padding:0 12px;border-radius:999px;border:1px solid #CFCFC8;background:#FFFFFF;color:#1C1C1A;font-size:13px;font-weight:500;cursor:pointer}
#s1356 .tabs button.on{background:#0F5F5F;border-color:#0F5F5F;color:#FFFFFF}
#s1356 table.st{width:100%;border-collapse:collapse;font-size:14px;min-width:720px}
#s1356 table.st th{text-align:left;color:#5C5C57;font-size:12px;font-weight:500;padding:8px;background:none;border-bottom:1px solid #ECECE6}
#s1356 table.st td{padding:8px;border-top:1px solid #F0F0EA;vertical-align:top}
#s1356 table.st .r{text-align:right;font-variant-numeric:tabular-nums}
#s1356 table.st .sub{font-size:12px;color:#5C5C57}#s1356 table.st .sub.f{color:#A14A06}
#s1356 a.iss{display:inline-flex;align-items:center;min-height:34px;padding:0 12px;border-radius:8px;border:1px solid #0F5F5F;color:#0F5F5F;font-size:13px;font-weight:600;text-decoration:none}
#s1356 details.fold{background:#FFFFFF;border:1px solid #E2E2DC;border-radius:12px;margin:0 0 10px}
#s1356 details.fold>summary{cursor:pointer;padding:14px 16px;font-size:15px;list-style:none}
#s1356 details.fold>summary::-webkit-details-marker{display:none}
#s1356 details.fold>summary b{margin-right:8px}#s1356 details.fold>summary span{color:#5C5C57;font-size:14px}
#s1356 details.fold>summary:before{content:'\\203A';display:inline-block;margin-right:10px;transition:transform .15s}
#s1356 details.fold[open]>summary:before{transform:rotate(90deg)}
#s1356 details.fold>.in{padding:0 12px 12px}
</style>
<div id=s1356>
<h1>Stationery</h1>
<div class=btns><a class=pri href="{{u.issue}}">Issue something</a>{% if u.sets %}<a href="{{u.sets}}">Monthly sets</a>{% endif %}<a href="#s1356recv" data-open=s1356recv>Received</a>{% if u.order %}<a href="{{u.order}}">Demand order</a>{% endif %}</div>
<div class=boxes>
<div class=box><span class=k>To order</span><span class=v>{{m.low_n}} item{{'' if m.low_n == 1 else 's'}}</span><span class=s>at or below their level</span></div>
<div class=box><span class=k>Monthly count</span><span class=v>{{m.next_count}}</span><span class=s>Sukhveer · last {{m.last_count or 'not yet'}}</span></div>
<div class="box{{' amb' if b.late}}"><span class=k>Variety Stationers — unpaid</span><span class=v>{{b.unpaid}}</span><span class=s>{{b.unpaid_sub}}</span></div>
<div class=box><span class=k>{{b.st_k}}</span><span class=v>{{b.st_v}}</span><a class=s href="#s1356acct" data-open=s1356acct>{{b.st_s}}</a></div>
</div>
<div class=stock id=s1356stock>
<div class=sh><h2>Stock</h2><div class=tabs role=group aria-label="Show">{% for k, w in tabs %}<button type=button data-k="{{k}}"{% if loop.first %} class=on{% endif %}>{{w}}</button>{% endfor %}</div></div>
<div style="overflow-x:auto"><table class=st>
<tr><th>Item</th><th>Where</th><th class=r>In stock</th><th class=r>Used a month</th><th class=r>Lasts</th><th class=r>Order at</th><th></th></tr>
{% for r in rows %}<tr data-kind="{{r.kind}}" data-flag="{{1 if r.flag else 0}}"><td><div style="font-weight:500">{{r.name}}</div>{% if r.sub %}<div class="sub{{' f' if r.flag}}">{{r.sub}}</div>{% endif %}</td>
<td style="color:#5C5C57">{{r.where}}</td><td class=r><b>{{r.stock}}</b></td><td class=r>{{r.used}}</td><td class=r>{{r.lasts}}</td><td class=r style="color:#5C5C57">{{r.low}}</td>
<td class=r>{% if r.iid %}<a class=iss href="{{u.issue}}?item={{r.iid}}">Issue</a>{% endif %}</td></tr>
{% endfor %}{% if not rows %}<tr><td colspan=7 style="color:#5C5C57">No item on the list yet — Settings below.</td></tr>{% endif %}
<tr id=s1356none style="display:none"><td colspan=7 style="color:#5C5C57">Nothing here.</td></tr>
</table></div></div>
<details class=fold id=s1356month><summary><b>This month</b><span>{{inv.issues|length}} issued · {{inv.counts|length}} count{{'' if inv.counts|length == 1 else 's'}} · count the main stock · Void</span></summary><div class=in>{{p_month}}</div></details>
<details class=fold id=s1356acct><summary><b>Variety Stationers — account and statement</b><span>{{b.acct_s}}</span></summary><div class=in>{{flow_top}}{{flow_bottom}}</div></details>
<details class=fold id=s1356recv><summary><b>Received and new prints</b><span>received {{m.recvs|length}} · prints {{m.prints|length}}</span></summary><div class=in>{{p_recv}}</div></details>
<details class=fold id=s1356set><summary><b>Settings</b><span>the item list · many items on one screen · the old full page</span></summary><div class=in>{{p_set}}
<p style="margin:10px 4px 0;font-size:14px">Opening stock, adding an item of each kind, the Lab shelf: <a href="{{u.old}}">the old full page ›</a></p></div></details>
</div>
<script>(function(){var w=document.getElementById('s1356');if(!w)return;
var tb=w.querySelectorAll('.tabs button'),tr=w.querySelectorAll('table.st tr[data-kind]'),no=document.getElementById('s1356none');
function show(k){var n=0;Array.prototype.forEach.call(tr,function(r){var ok=k==='all'||(k==='flag'?r.getAttribute('data-flag')==='1':r.getAttribute('data-kind')===k);r.style.display=ok?'':'none';if(ok)n++;});
if(no)no.style.display=n?'none':'';Array.prototype.forEach.call(tb,function(b){b.classList.toggle('on',b.getAttribute('data-k')===k);});}
Array.prototype.forEach.call(tb,function(b){b.addEventListener('click',function(){show(b.getAttribute('data-k'));});});
function openTo(id){var e=id&&document.getElementById(id);if(!e)return;var d=e.closest?e.closest('details'):null;while(d){d.open=true;d=d.parentElement&&d.parentElement.closest?d.parentElement.closest('details'):null;}
if(e.tagName==='DETAILS')e.open=true;setTimeout(function(){e.scrollIntoView({block:'start'});},0);}
Array.prototype.forEach.call(w.querySelectorAll('a[data-open]'),function(a){a.addEventListener('click',function(ev){ev.preventDefault();openTo(a.getAttribute('data-open'));history.replaceState(null,'','#'+a.getAttribute('data-open'));});});
if(location.hash.length>1){try{openTo(decodeURIComponent(location.hash.slice(1)));}catch(e){}}})();</script>"""

TABS_S1356 = (("all", "All"), ("num", "Numbered"), ("prn", "Printed"), ("reg", "Regular"), ("lab", "Lab stock"), ("flag", "Needs a look"))


def _s1356_boxes(ctx):
    f = ctx["f"]
    box = (f.get("acc") or {}).get("box") or {}
    amt, nr = box.get("unpaid_clinic") or (0, 0)
    od = box.get("oldest_days")
    b = {"unpaid": rs(amt) + ((" + %d line%s" % (nr, "" if nr == 1 else "s")) if nr else ""), "late": bool(od and od > 60)}
    if not amt and not nr:
        b["unpaid"], b["unpaid_sub"] = "Nothing unpaid", ""
    else:
        b["unpaid_sub"] = ("without a rate · " if nr else "") + ("oldest %d days" % od if od is not None else "")
    if f.get("prev_first") and f.get("prev_pending"):
        b["st_k"], b["st_v"] = "%s statement" % AR._month_label(f["prev"]), "Ready to make"
        b["st_s"] = "%d lines on %d papers ›" % (len(f["prev_pending"]), len(f.get("prev_pending_papers") or []))
    elif f.get("pending"):
        b["st_k"], b["st_v"] = "This month's statement", "Lines waiting"
        b["st_s"] = "%d lines on %d papers ›" % (len(f["pending"]), len(f.get("pending_papers") or []))
    else:
        b["st_k"], b["st_v"], b["st_s"] = "Monthly statement", "Nothing waiting", "the account ›"
    b["acct_s"] = "%s unpaid · %d to sort" % (b["unpaid"], len(f.get("to_sort") or []))
    return b


_s1356_stock_page_old = stock_page


def stock_page():                                                     # noqa: F811  (S1356: re-bound -- the new page behind its switch)
    _s1356_reg()
    db = AR.get_db()
    if PARTS_S1356 is None or request.args.get("view") == "old" or not _s1356_on(db):
        return _s1356_stock_page_old()
    try:
        ym = _ym()
        m = s1214_model(db)
        inv = inventory(db, ym)
        ctx = flow_ctx(db, ym)
        n = lambda x: _s1214_n(x) if x is not None else "—"          # noqa: E731
        qf = lambda x: _plain(x) if x is not None else "—"            # noqa: E731
        p = PARTS_S1356
        p_month = Markup(render_template_string(p["month"], inv=inv, q=qf, dmy=_dmy, href=_href))
        p_recv = Markup(render_template_string(p["style"] + "<div id=s1214>" + p["recv"] + "<section><h2 style=\"font-size:17px\">A new print of a numbered item</h2>"
                                               + p["print"] + "</section></div>" + p["print_js"], m=m, n=n, wheres=WHERES_S1214))
        p_set = Markup(render_template_string(p["switch"] + p["items"], many=many_on(db), inv=inv, units=UNITS, plain=_plain,
                                              kindsel=_s1214_kindsel(s1214_meta(db))))
        u = {"issue": url_for("s568_issue"), "sets": url_for("stationery_sets") if "stationery_sets" in AR.app.view_functions else "",
             "order": m.get("order_url") or "", "old": url_for("s568_stock", view="old")}
        return AR.page(S1356_PAGE_TPL, m=m, inv=inv, rows=s1356_rows(db, m), tabs=TABS_S1356, b=_s1356_boxes(ctx), u=u,
                       p_month=p_month, p_recv=p_recv, p_set=p_set, flow_top=flow_top(db, ym, ctx), flow_bottom=flow_bottom(db, ym, ctx),
                       flow=AR._flow("Stationery", url_for("s551_desk") if "s551_desk" in AR.app.view_functions else url_for("bills_list")))
    except Exception as ex:                                          # noqa: BLE001
        print("stationery S1356: the new page failed (%r) -- the old page is served" % ex, file=sys.stderr)
        return _s1356_stock_page_old()


S1356_ISSUE_TPL = """<style>
#s1356i{max-width:560px;box-sizing:border-box;font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#1C1C1A}
#s1356i h2{margin:0 0 10px;font-size:22px}
#s1356i .h{font-size:14px;font-weight:600;color:#3A3A36;margin:12px 0 8px}
#s1356i .pl{display:flex;flex-wrap:wrap;gap:6px}
#s1356i .pl label{position:relative;margin:0}
#s1356i .pl input{position:absolute;opacity:0;width:1px;height:1px;margin:0}
#s1356i .pl span{display:inline-flex;align-items:center;min-height:42px;padding:0 14px;border-radius:999px;border:1px solid #CFCFC8;background:#FFFFFF;font-size:15px;font-weight:500;cursor:pointer;user-select:none}
#s1356i .pl input:checked+span{background:#0F5F5F;border-color:#0F5F5F;color:#FFFFFF}
#s1356i .pl input:focus-visible+span{outline:2px solid #0F5F5F;outline-offset:2px}
#s1356i .srch{display:block;width:100%;box-sizing:border-box;min-height:46px;font-size:16px;padding:0 12px;border:1px solid #CFCFC8;border-radius:10px;max-width:none}
#s1356i .hint{font-size:12px;color:#5C5C57;margin:6px 2px 8px}
#s1356i .it{display:flex;width:100%;align-items:center;justify-content:space-between;gap:8px;min-height:50px;padding:0 12px;margin:0 0 6px;border-radius:10px;border:1px solid #E2E2DC;background:#FFFFFF;font-size:15px;color:#1C1C1A;text-align:left;cursor:pointer}
#s1356i .it.on{border-color:#0F5F5F;background:#E6F2F2}
#s1356i .it b{font-weight:500}#s1356i .it span{font-size:12px;color:#5C5C57;white-space:nowrap}
#s1356i .nil{font-size:12px;color:#5C5C57;margin:4px 2px 10px}
#s1356i .foot{position:sticky;bottom:0;background:#FFFFFF;border-top:1px solid #E2E2DC;padding:10px 0 6px;margin-top:6px}
#s1356i .bk{display:flex;align-items:center;gap:8px;margin:0 0 8px}
#s1356i .bk b{flex:1;font-size:14px;font-weight:500;min-width:0;overflow-wrap:anywhere}
#s1356i .bk button{width:44px;height:44px;min-height:44px;padding:0;border-radius:8px;border:1px solid #CFCFC8;background:#FFFFFF;color:#1C1C1A;font-size:20px;font-weight:600}
#s1356i .bk input{width:52px;max-width:52px;min-height:44px;margin:0;padding:2px;text-align:center;font-size:17px;font-weight:600}
#s1356i .none{font-size:14px;color:#5C5C57;margin:0 0 8px}
#s1356i .save{display:block;width:100%;min-height:52px;border:0;border-radius:12px;background:#0F5F5F;color:#FFFFFF;font-size:16px;font-weight:600}
#s1356i .save:disabled{background:#9AA5A5}
</style>
<div id=s1356i>
<h2>Stationery issue</h2>
{% if not ok %}<div class=card><p style="font-size:17px">{{off}}</p></div>{% else %}
<form method=post action="{{url_for('s585_issue_many')}}" id=s1356f autocomplete=off>
<div class=h style="margin-top:0">1 · Kisko issue kiya?</div>
<div class=pl role=radiogroup aria-label="Kisko issue kiya">{% for k, w in places %}<label><input type=radio name=place value="{{k}}"><span>{{w}}</span></label>{% endfor %}</div>
<div class=h>2 · Kya issue kiya? — item tap karo</div>
<input type=search class=srch id=s1356q placeholder="Item dhoondo — register, copy, A4…" aria-label="Item dhoondo">
<div class=hint id=s1356hint>Sirf jo stock mein hai, wahi dikhta hai</div>
<div id=s1356list>{% for i in rows %}<button type=button class=it data-id="{{i.id}}" data-name="{{i.name}}" data-often='{{i.often}}'><b>{{i.name}}</b><span>stock {{q(i.stock)}} {{i.unit}}</span></button>
{% endfor %}</div>
{% if nil %}<div class=nil>Stock nil ({{nil}}) — yahan nahi dikhte</div>{% endif %}{% if not rows %}<p class=none>Stock mein abhi kuch nahi hai.</p>{% endif %}
<div class=foot><div id=s1356bk></div><p class=none id=s1356none>Abhi kuch nahi chuna — upar se tap karo.</p>
<button class=save id=s1356save disabled>Pehle chuno: kisko issue kiya</button></div>
</form>
<p style="margin:10px 2px 0;font-size:13px;color:#5C5C57">Ek-ek item dena ho to: <a href="{{url_for('s568_issue', one=1)}}">purana screen</a></p>
<script>(function(){var f=document.getElementById('s1356f');if(!f)return;
var L=document.getElementById('s1356list'),B=document.getElementById('s1356bk'),N=document.getElementById('s1356none'),S=document.getElementById('s1356save'),Q=document.getElementById('s1356q'),H=document.getElementById('s1356hint');
var items=Array.prototype.slice.call(L.querySelectorAll('.it'));
function val(i){var s=String(i.value||'').replace(/,/g,'').trim();if(!s)return 0;var v=Number(s);return (isFinite(v)&&v>=0)?v:NaN;}
function place(){var p=f.querySelector('input[name=place]:checked');return p?{k:p.value,w:p.nextElementSibling.textContent}:null;}
function row(id){return B.querySelector('.bk[data-id="'+id+'"]');}
function upd(){var p=place(),rs=Array.prototype.slice.call(B.querySelectorAll('.bk')),n=0,bad=false;
rs.forEach(function(r){var v=val(r.querySelector('input'));if(isNaN(v))bad=true;else if(v>0)n++;});
items.forEach(function(b){b.classList.toggle('on',!!row(b.getAttribute('data-id')));});
N.style.display=rs.length?'none':'';var ok=!!p&&n>0&&!bad;S.disabled=!ok;
S.textContent=bad?'Number theek karo':(!p?'Pehle chuno: kisko issue kiya':(n?('Save karo — '+n+' item, '+p.w):'Save karo'));}
function add(id,name,q){var r=row(id);if(r){var i=r.querySelector('input'),v=val(i);i.value=String((isNaN(v)?0:v)+(q||1));upd();return;}
r=document.createElement('div');r.className='bk';r.setAttribute('data-id',id);
var b=document.createElement('b');b.textContent=name;var m=document.createElement('button');m.type='button';m.textContent='\\u2212';m.setAttribute('aria-label','Kam karo');
var i=document.createElement('input');i.name='q'+id;i.inputMode='decimal';i.value=String(q||1);i.setAttribute('aria-label',name+': kitna');
var pl=document.createElement('button');pl.type='button';pl.textContent='+';pl.setAttribute('aria-label','Zyada karo');
m.addEventListener('click',function(){var v=val(i);v=(isNaN(v)?0:v)-1;if(v<=0){r.parentNode.removeChild(r);}else{i.value=String(v);}upd();});
pl.addEventListener('click',function(){var v=val(i);i.value=String((isNaN(v)?0:v)+1);upd();});
i.addEventListener('input',upd);r.appendChild(b);r.appendChild(m);r.appendChild(i);r.appendChild(pl);B.appendChild(r);upd();}
items.forEach(function(b){b.addEventListener('click',function(){add(b.getAttribute('data-id'),b.getAttribute('data-name'),1);});});
function order(){var p=place(),q=String(Q.value||'').trim().toLowerCase(),k=p?p.k:'';var sc=items.map(function(b,ix){var o={};try{o=JSON.parse(b.getAttribute('data-often')||'{}');}catch(e){}return {b:b,ix:ix,s:(!q&&k&&o[k])?o[k]:0};});
sc.sort(function(a,c){return (c.s-a.s)||(a.ix-c.ix);});var fav=0;sc.forEach(function(x){L.appendChild(x.b);var nm=x.b.getAttribute('data-name').toLowerCase();x.b.style.display=(!q||nm.indexOf(q)>=0)?'':'none';if(x.s>0)fav++;});
H.textContent=(fav&&p)?(p.w+' ko aksar jaata hai — sabse upar'):'Sirf jo stock mein hai, wahi dikhta hai';}
f.addEventListener('change',function(e){if(e.target&&e.target.name==='place'){order();upd();}});Q.addEventListener('input',order);
f.addEventListener('submit',function(e){if(S.disabled||f.getAttribute('data-sent')){e.preventDefault();return;}f.setAttribute('data-sent','1');S.disabled=true;S.textContent='Save ho raha hai…';});
window.addEventListener('pageshow',function(){f.removeAttribute('data-sent');upd();});
var pre=new URLSearchParams(location.search).get('item');if(pre){var b=items.filter(function(x){return x.getAttribute('data-id')===pre;})[0];if(b)add(pre,b.getAttribute('data-name'),1);}
order();upd();})();</script>{% endif %}
</div>"""

_s1356_many_page_old = many_page


def _s1356_often(db):
    since = (_today() - datetime.timedelta(days=180)).isoformat()
    out = {}
    for r in db.execute("SELECT item_id, place, COUNT(*) FROM stationery_move WHERE voided_at='' AND COALESCE(by_whom,'')<>? AND day>=? "
                        "GROUP BY item_id, place", (HISTORY_BY, since)).fetchall():
        out.setdefault(r[0], {})[r[1]] = r[2]
    return out


def many_page(db, ok, flow):                                          # noqa: F811  (S1356: re-bound -- the new screen behind its switch)
    if not _s1356_on(db):
        return _s1356_many_page_old(db, ok, flow)
    try:
        items = item_rows(db, active_only=True)
        book = stock_book(db) if ok else {}
        often = _s1356_often(db) if ok else {}
        rows, nil = [], 0
        for i in items:
            st = book.get(i["id"], {"stock": 0.0})["stock"]
            if st is None or st <= 0:
                nil += 1
                continue
            rows.append({"id": i["id"], "name": i["name"], "unit": i["unit"], "stock": st, "often": json.dumps(often.get(i["id"], {}))})
        if isinstance(flow, dict):
            flow = dict(flow, name="Stationery issue")
        return AR.page(S1356_ISSUE_TPL, ok=ok, off=OFF_LINE, rows=rows, nil=nil, places=PLACES, q=lambda x: _plain(x) if x is not None else "—",
                       flow=flow)
    except Exception as ex:                                          # noqa: BLE001
        print("stationery S1356: the new issue screen failed (%r) -- the old screen is served" % ex, file=sys.stderr)
        return _s1356_many_page_old(db, ok, flow)


_s1356_init_old = init


def init(ar):                                                         # noqa: F811  (S1356: re-bound -- the whole mount, then the switch's words)
    v = _s1356_init_old(ar)
    _s1356_reg()
    return v


