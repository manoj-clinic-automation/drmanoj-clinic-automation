

# ====================================================================================================== S1362_PROCROOM_ORDER_DEFAULTS
# S1362 (Scan App S711, 15-Dec-2026). The owner's FINAL 11:15 IST on mock-up v6 (canvas GdvJuByneS8KAXPteykjVG: Main . Order .
# Check . Consumption . Slip + the console note), his words 10:0x-11:15: "the same flow as the stationery page" for the procedure room
# -- Yuvika's challans are handwritten; consumption per procedure, set by him ONCE (pack size + what one procedure uses), then changed
# for a patient on the slip by him or Shavez; "make all pages in simple English only". Behind ONE switch, procroom.new_on (absent =
# OFF; his Switches card). One block, appended; nothing above it is changed. Absent or OFF, every screen is as before.
#  1 THE STOCK PAGE /procroom/stock (the owner always; Shavez while ON; /procroom shows it to the owner while ON, ?view=old the old
#    page): one table -- Item . Stock . Used a month . Lasts (in days under a month) . Reorder below . Order (- n +); the order list
#    (items running low already in it) -> "Make the order"; "Received without a challan"; the open orders; the links to the items to
#    fill and the challans to check.
#  2 THE ORDER PAGE /procroom/order/<id>: Item . Order . Came . Still to come; the message (no rates); the steps -- 1 send it (the
#    reception phone through Sanjeevni's door, kind 'procroom', or Copy / Print), 2 the challan came: check it, 3 it closes by itself
#    when the checked challans bring everything (a close for a refusal).
#  3 THE CHECK /procroom/check/<paper>?order=<id>: the scanned challan's photo and its lines -- filled in from the order (handwritten,
#    so nothing to read), each with where it goes; one Save (the desk's own save_lines) -> the order updated.
#  4 DEFAULTS PER PROCEDURE /procroom/defaults (the owner): every procedure on his rate list, its own items: the rate list's kit lines
#    (size x rolls, a choice, a tick) and any item he adds; the pack size once per item (a bottle of 100 ml); "filled in" or "only
#    when used"; "copy from another procedure".
#  5 THE SLIP'S ITEMS PANEL (Kal ke procedures / the desk's tap / Fill now, while ON): in simple English; a slip not yet saved starts
#    from his default for its procedure (instead of the last saved amounts); the items he added to a procedure are lines of their own;
#    a use in ml / g / m is taken off the stock through the pack size.
#  6 HIS COMMAND CONSOLE: GET /procroom/api/console -- an order made not sent, sent and waiting, SHORT, received in full today,
#    challans to check, stock nil / below reorder, items still to fill (the parent places the lines on his console).
K_S1362 = "S1362"
VERSION = "S1362"                                                     # noqa: F811
SWITCH_S1362 = "procroom.new_on"                                      # absent = OFF
DONE_HOW_S1362 = ("sent", "copied", "printed")
NONE_UNITS_S1362 = ("ml", "g", "m", "cm")                             # a use in these needs the item's pack size, else it cannot be said
PACK_UNITS_S1362 = ("ml", "g", "m", "cm", "piece", "tablet", "sheet")
RECV_SUPPLIER_S1362 = "Received without a challan"
S1362_DDL = (
    "CREATE TABLE IF NOT EXISTS proc_order(id INTEGER PRIMARY KEY, day TEXT NOT NULL, supplier TEXT NOT NULL DEFAULT '', "
    "by_whom TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT '', how TEXT NOT NULL DEFAULT 'made', text TEXT NOT NULL DEFAULT '', "
    "closed_at TEXT NOT NULL DEFAULT '', closed_by TEXT NOT NULL DEFAULT '', closed_why TEXT NOT NULL DEFAULT '', voided_at TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS proc_order_line(id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL, item_id INTEGER, "
    "name TEXT NOT NULL DEFAULT '', qty REAL NOT NULL, unit TEXT NOT NULL DEFAULT '')",
    "CREATE INDEX IF NOT EXISTS proc_order_line_o ON proc_order_line(order_id)",
    "CREATE TABLE IF NOT EXISTS proc_order_paper(id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL, bill_id INTEGER NOT NULL, "
    "bill_created_at TEXT NOT NULL DEFAULT '', by_whom TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT '', voided_at TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS proc_default(id INTEGER PRIMARY KEY, pkey TEXT NOT NULL, lkey TEXT NOT NULL, item_id INTEGER, "
    "name TEXT NOT NULL DEFAULT '', size TEXT NOT NULL DEFAULT '', qty REAL, unit TEXT NOT NULL DEFAULT '', how TEXT NOT NULL DEFAULT 'fill', "
    "by_whom TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT '', voided_at TEXT NOT NULL DEFAULT '')",
    "CREATE INDEX IF NOT EXISTS proc_default_p ON proc_default(pkey)",
    "CREATE TABLE IF NOT EXISTS proc_pack(item_id INTEGER PRIMARY KEY, qty REAL NOT NULL, unit TEXT NOT NULL DEFAULT '', "
    "by_whom TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT '')",
)


def s1362_ensure(db):
    for s in S1362_DDL:
        db.execute(s)
    db.commit()


def s1362_ensure_path(db_path):
    con = sqlite3.connect(db_path, timeout=3)
    try:
        s1362_ensure(con)
    finally:
        con.close()
    return "proc_order, proc_order_line, proc_order_paper, proc_default, proc_pack"


def s1362_on(db):
    return (_setting(db, SWITCH_S1362, "off") or "").strip().lower() == "on"


def s1362_ok(db, role=None):
    role = _role() if role is None else role
    return role == "owner" or (role == "manager" and s1362_on(db))


def _s1362_rows(db, sql, args=()):
    try:
        return [dict(r) for r in db.execute(sql, args)]
    except sqlite3.Error:
        return []


def _s1362_n(x):
    return "—" if x is None else _plain(round(float(x), 2))


# ---------------------------------------------------------------- pack sizes: a use in ml / g / m taken off the stock in packs
def s1362_packs(db):
    return {r["item_id"]: r for r in _s1362_rows(db, "SELECT * FROM proc_pack")}


def _s1362_pack(db, iid):
    try:
        c = g.get("_s1362_packs")
        if c is None:
            c = s1362_packs(db)
            g._s1362_packs = c
    except Exception:                                                # noqa: BLE001 -- outside a request
        c = s1362_packs(db)
    return c.get(iid)


_s1362_in_unit_was = _in_unit


def _in_unit(db, it, qty, unit):                                     # noqa: F811 -- S1362: a use in a pack's own unit
    try:
        if qty is not None and unit and unit != it.get("unit") and not (unit == "pair" and it.get("unit") == "box"):
            pk = _s1362_pack(db, it.get("id"))
            if pk and pk["qty"] and (pk["unit"] or "") == unit:
                return qty / pk["qty"]
            if unit in NONE_UNITS_S1362:
                return None
    except Exception as ex:                                          # noqa: BLE001
        print("procroom S1362 unit: %s" % ex, file=sys.stderr)
    return _s1362_in_unit_was(db, it, qty, unit)


# ---------------------------------------------------------------- 1 the stock page
GROUPS_S1362 = (("cast", "Casting"), ("dress", "Dressing & disposables"), ("inj", "Injections & lotions"))


def _s1362_grp(name):
    n = " " + norm(name) + " "
    if any(w in n for w in (" fibrecast ", " cast padding ", " roller ", " stockinet", " gypsona ", " pop ", " plaster ")):
        return "cast"
    if any(w in n for w in (" lox ", " anawin ", " betadine ", " savlon ", " histocal", " inj ", " vial ", " lotion ", " scrub ")):
        return "inj"
    return "dress"


def s1362_open_orders(db):
    return _s1362_rows(db, "SELECT * FROM proc_order WHERE closed_at='' AND voided_at='' ORDER BY id DESC")


def _s1362_papers(db, oid):
    out = []
    for p in _s1362_rows(db, "SELECT * FROM proc_order_paper WHERE order_id=? AND voided_at='' ORDER BY id", (oid,)):
        b = db.execute("SELECT * FROM bills WHERE id=?", (p["bill_id"],)).fetchone()
        if b is not None and (b["created_at"] or "") == (p["bill_created_at"] or ""):
            out.append(b)
    return out


def s1362_order_lines(db, o):
    """One order, line by line: ordered, came (the lines saved on the challans checked against it), still to come."""
    got = {}
    for b in _s1362_papers(db, o["id"]):
        for l in saved_lines(db, b):
            if l["item_id"]:
                got[l["item_id"]] = got.get(l["item_id"], 0) + (l["qty"] or 0)
    out = []
    for l in _s1362_rows(db, "SELECT * FROM proc_order_line WHERE order_id=? ORDER BY id", (o["id"],)):
        c = got.get(l["item_id"], 0) if l["item_id"] else 0
        out.append({"item_id": l["item_id"], "name": l["name"], "unit": l["unit"], "want": l["qty"], "came": c,
                    "left": max(0.0, round((l["qty"] or 0) - c, 3))})
    return out


def s1362_settle(db):
    """An open order whose checked challans brought every line closes by itself."""
    n = 0
    for o in s1362_open_orders(db):
        ls = s1362_order_lines(db, o)
        if ls and _s1362_papers(db, o["id"]) and all(l["left"] <= 0 for l in ls):
            db.execute("UPDATE proc_order SET closed_at=?, closed_by='auto', closed_why='everything came' WHERE id=? AND closed_at=''",
                       (_now(), o["id"]))
            _audit(db, "proc_order_closed", {"id": o["id"], "by": "auto"})
            n += 1
    if n:
        db.commit()
    return n


def s1362_fill_count(db):
    """Patient slips whose items are not saved yet: today's and the earlier days' (the same lists Fill now reads)."""
    n = 0
    try:
        v = morning_view(db, _today().isoformat())
        if v.get("ok"):
            n += len([s for s in v["todo"] if not s.get("saved")])
        n += sum(x["n"] for x in (open_days(db) or []))
    except Exception as ex:                                          # noqa: BLE001
        print("procroom S1362 fill count: %s" % ex, file=sys.stderr)
    return n


def s1362_stock(db):
    """The stock page's rows, grouped: stock now, used in the last 30 days, how long it lasts, the flag, the suggested order."""
    items = item_rows(db)
    byid = {i["id"]: i for i in items}
    uses = use_rows(db)
    st = stock_view(db, items, counted_rows(db), uses)
    since = (_today() - datetime.timedelta(days=30)).isoformat()
    used30 = {}
    for u in uses:
        it = byid.get(u["item_id"])
        if it is None or (u["day"] or "") < since:
            continue
        v = _in_unit(db, it, u["qty"], u["unit"])
        if v is not None:
            used30[it["id"]] = used30.get(it["id"], 0) + v
    on_order = {}
    for o in s1362_open_orders(db):
        for l in s1362_order_lines(db, o):
            if l["item_id"] and l["left"] > 0:
                on_order[l["item_id"]] = on_order.get(l["item_id"], 0) + l["left"]
    box = _box(db)
    rows = []
    for r in st:
        it = byid[r["id"]]
        s, u30 = r["stock"], used30.get(r["id"], 0)
        pk = _s1362_pack(db, r["id"])
        glv = _is_gloves(it) and box
        if s is None:
            sw = "not counted yet" if not r.get("count") else ("set the gloves box size" if _is_gloves(it) else "set its pack size (Defaults)")
        elif s <= 0:
            sw = "nil"
        elif glv:
            sw = gloves_word(s, box)
        else:
            sw = "%s %s" % (_s1362_n(s), it["unit"]) + ((" (%s %s)" % (_s1362_n(s * pk["qty"]), pk["unit"])) if (pk and pk["qty"]) else "")
        uw = "—"
        if u30:
            uw = pairs_word(u30 * box) if glv else ("%s %s" % (_s1362_n(u30), it["unit"]))
        lasts, days = "—", None
        if s is not None and s > 0 and u30 > 0:
            days = s / (u30 / 30.0)
            lasts = ("%d day%s" % (int(days), "" if int(days) == 1 else "s")) if days < 30 else ("%.1f months" % (days / 30.0))
        flag, sub = 0, ""
        if s is not None and s <= 0:
            flag, sub = 2, "stock nil"
        elif r.get("order"):
            flag, sub = 1, "below your reorder level"
        elif days is not None and days < 30:
            flag, sub = 1, "runs out within a month"
        sug = 0
        if flag and r["id"] not in on_order:
            if it["reorder"] is not None and s is not None:
                sug = max(1, int(math.ceil(2 * float(it["reorder"]) - max(0.0, s))))
            elif u30:
                sug = max(1, int(math.ceil(u30 - max(0.0, s or 0))))
            else:
                sug = 1
        rows.append({"id": r["id"], "name": it["name"], "unit": it["unit"], "grp": _s1362_grp(it["name"]), "stock": sw, "used": uw,
                     "lasts": lasts, "low": _s1362_n(it["reorder"]) if it["reorder"] is not None else "—", "flag": flag, "sub": sub,
                     "sug": sug, "on_order": _s1362_n(on_order[r["id"]]) if r["id"] in on_order else ""})
    groups = []
    for k, lab in GROUPS_S1362:
        gr = [x for x in rows if x["grp"] == k]
        gr.sort(key=lambda x: (-x["flag"], x["name"].lower()))
        if gr:
            groups.append({"name": lab, "rows": gr})
    return groups


S1362_CSS = """<style>
.s1362{font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#1C1C1A;max-width:1200px}
.s1362 h2{margin:0;font-size:26px}.s1362 .lead{font-size:14px;color:#5C5C57;margin:2px 0 12px}
.s1362 .wrap{display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start}
.s1362 .l{flex:999 1 620px;min-width:0;display:flex;flex-direction:column;gap:12px}
.s1362 .r{flex:1 1 340px;display:flex;flex-direction:column;gap:12px}
.s1362 .card2{background:#FFFFFF;border:1px solid #E2E2DC;border-radius:14px;padding:14px;display:flex;flex-direction:column;gap:8px}
.s1362 table{width:100%;border-collapse:collapse;font-size:15px}
.s1362 th{text-align:left;font-size:15px;font-weight:700;color:#2A2A27;padding:8px;background:none;border-bottom:1px solid #ECECE6}
.s1362 td{padding:9px 8px;border-top:1px solid #F0F0EA;vertical-align:middle}.s1362 .n{text-align:right;white-space:nowrap}
.s1362 .gh td{background:#F6F6F3;font-weight:700;font-size:14px;color:#5C5C57;text-transform:uppercase;letter-spacing:.04em}
.s1362 .sub{font-size:12px;color:#A14A06}.s1362 .s{font-size:13px;color:#5C5C57}
.s1362 .qb{width:36px;height:36px;border-radius:8px;border:1px solid #CFCFC8;background:#FFFFFF;font-size:18px;font-weight:700;cursor:pointer}
.s1362 .qv{display:inline-block;min-width:28px;text-align:center;font-weight:700}
.s1362 .b1{min-height:46px;border:0;border-radius:12px;background:#0F5F5F;color:#FFFFFF;font-size:15px;font-weight:600;cursor:pointer;padding:0 18px}
.s1362 .b1:disabled{background:#B5B9B9}.s1362 .bo{background:#C8792E}
.s1362 .b2{min-height:42px;border-radius:10px;border:1px solid #0F5F5F;background:#FFFFFF;color:#0F5F5F;font-size:14px;font-weight:600;cursor:pointer;padding:0 14px}
.s1362 .chip{display:inline-flex;align-items:center;min-height:40px;padding:0 14px;border-radius:10px;background:#FFF4E5;color:#8A4B0B;font-weight:700;text-decoration:none;font-size:14px}
.s1362 .chip.ok{background:#E8F4EC;color:#1E6B3A}.s1362 .lk{font-size:14px}
.s1362 input,.s1362 select{font:inherit;font-size:15px;min-height:40px;border:1px solid #CFCFC8;border-radius:8px;padding:0 8px;box-sizing:border-box}
.s1362 .msg{background:#E6F2EE;border-radius:14px;padding:12px 14px;font-size:14px;white-space:pre-line}
.s1362 .done{background:#E8F4EC;border:1px solid #A9D3B5;border-radius:14px;padding:14px 16px;display:flex;flex-direction:column;gap:6px;margin-bottom:14px}
.s1362 .done b{font-size:17px;color:#1E6B3A}.s1362 .st{font-size:14px;font-weight:700}
.s1362 .b3{display:flex;align-items:center;justify-content:center;min-height:42px;border-radius:10px;background:#C8792E;color:#FFFFFF;font-size:14px;font-weight:700;text-decoration:none}
@media print{body *{visibility:hidden}#s1362msg,#s1362msg *{visibility:visible}#s1362msg{position:absolute;left:0;top:0;width:100%}}
</style>"""

S1362_STOCK_TPL = S1362_CSS + """<div class=s1362 id=s1362stock>
<h2>Procedure room — stock</h2>
<p class=lead>Stock = the last count + what came − what the procedures used. {% if owner and not on %}<b style="color:#8A4B0B">Off for Shavez — you are seeing it first (Switches card).</b>{% endif %}</p>
<div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px">
{% if fill_n %}<a class=chip href="{{url_for('s637_morning')}}">Items to fill — {{fill_n}} slip{{'' if fill_n == 1 else 's'}} ›</a>{% else %}<span class="chip ok">Items of every slip filled ✓</span>{% endif %}
{% if waiting %}<a class=chip href="{{url_for('s1362_check', bid=waiting[0].id, order=guess or None)}}">Yuvika challan to check — {{waiting|length}} ›</a>{% endif %}
{% if owner %}<a class=lk style="align-self:center" href="{{url_for('s1362_defaults')}}">Defaults per procedure ›</a>
<a class=lk style="align-self:center" href="{{url_for('s634_page', view='old')}}">Counts, settings and the month's bills (the old page) ›</a>{% endif %}
</div>
<form method=post action="{{url_for('s1362_make')}}" id=s1362form>
<div class=wrap><div class=l><div class=card2 style="padding:4px 6px;overflow-x:auto">
<table style="min-width:640px"><tr><th>Item</th><th>Stock</th><th class=n>Used a month</th><th class=n>Lasts</th><th class=n>Reorder below</th><th style="text-align:center">Order</th></tr>
{% for g in groups %}<tr class=gh><td colspan=6>{{g.name}}</td></tr>
{% for r in g.rows %}<tr data-id="{{r.id}}" data-name="{{r.name}}" data-unit="{{r.unit}}"{% if r.sug %} style="background:#FFFBF5"{% endif %}>
<td><div style="font-weight:500">{{r.name}}</div>{% if r.sub %}<div class=sub>{{r.sub}}</div>{% endif %}{% if r.on_order %}<div class=s>on order: {{r.on_order}} still to come</div>{% endif %}</td>
<td style="{{'color:#A14A06;font-weight:600' if r.flag else ''}}">{{r.stock}}</td><td class=n>{{r.used}}</td><td class=n>{{r.lasts}}</td><td class=n>{{r.low}}</td>
<td style="text-align:center;white-space:nowrap"><button type=button class=qb data-d="-1" aria-label="Less">−</button> <span class=qv>{{r.sug or 0}}</span> <button type=button class=qb data-d="1" aria-label="More">+</button><input type=hidden name="q{{r.id}}" value="{{r.sug or ''}}"></td></tr>{% endfor %}{% endfor %}
</table></div></div>
<div class=r>
<div class=card2><span style="font-size:17px;font-weight:700">Order list — {{supplier}}</span>
<div id=s1362list class=s style="white-space:pre-line;font-size:14px;color:#1C1C1A"></div>
<button class="b1 bo" id=s1362make>Make the order</button>
<span class=s>Items running low are already in the list — change them with − and +. No rates are shown.</span></div>
</div></div></form>
<div class=wrap style="margin-top:12px"><div class=l>
{% if orders %}<div class=card2><span style="font-size:17px;font-weight:700">Open orders</span>
{% for o in orders %}<a class=lk href="{{url_for('s1362_order', oid=o.id)}}">{{o.day}} · {{o.n}} item{{'' if o.n == 1 else 's'}} · {{o.state}} ›</a>{% endfor %}</div>{% endif %}
</div><div class=r>
<form method=post action="{{url_for('s1362_received')}}" class=card2><span style="font-size:17px;font-weight:700">Received without a challan</span>
<span class=s>Something came without an order or a challan (from Sanjeevni or anyone) — enter it here and it is added to the stock. Dr Manoj sees it.</span>
{% for k in range(1, 4) %}<div style="display:flex;gap:6px;flex-wrap:wrap"><select name="i{{k}}" aria-label="Item" style="flex:1 1 200px"><option value="">— item —</option>{% for i in items %}<option value="{{i.id}}">{{i.name}}</option>{% endfor %}</select>
<input name="q{{k}}" inputmode=decimal placeholder="Qty" aria-label="Quantity" style="width:80px"></div>{% endfor %}
<input name=note placeholder="From whom (Sanjeevni, …)" aria-label="From whom">
<button class=b1>Save — add to stock</button></form>
</div></div>
</div>
<script>(function(){var F=document.getElementById('s1362form');if(!F)return;var L=document.getElementById('s1362list'),B=document.getElementById('s1362make');
function paint(){var out=[],n=0;Array.prototype.forEach.call(F.querySelectorAll('tr[data-id]'),function(tr){var q=parseInt(tr.querySelector('input').value||'0',10)||0;
tr.querySelector('.qv').textContent=q;tr.style.background=q?'#FFFBF5':'';if(q){n++;out.push(tr.getAttribute('data-name')+' — '+q+' '+tr.getAttribute('data-unit'));}});
L.textContent=out.length?out.join('\\n'):'Nothing yet — press + on an item.';B.disabled=!n;B.textContent=n?('Make the order — '+n+' item'+(n==1?'':'s')+' ›'):'Make the order';}
F.addEventListener('click',function(e){var b=e.target.closest?e.target.closest('.qb'):null;if(!b)return;var tr=b.closest('tr'),i=tr.querySelector('input');
var q=Math.max(0,(parseInt(i.value||'0',10)||0)+parseInt(b.getAttribute('data-d'),10));i.value=q?String(q):'';paint();});
F.addEventListener('submit',function(){B.disabled=true;B.textContent='Making the order…';});paint();})();</script>"""


def _s1362_gate():
    db = AR.get_db()
    if not s1362_ok(db):
        abort(403)
    s1362_ensure(db)
    return db


def _s1362_flow(name, back=None):
    return AR._flow(name, back or url_for("s1362_stock"))


def s1362_order_word(db, o):
    ls = s1362_order_lines(db, o)
    came = any(l["came"] for l in ls)
    left = len([l for l in ls if l["left"] > 0])
    if (o["how"] or "made") not in DONE_HOW_S1362:
        st = "made, not sent yet"
    elif came:
        st = "sent · %d still to come" % left
    else:
        st = "sent · waiting"
    return ls, st


def s1362_stock_page():
    db = _s1362_gate()
    s1362_settle(db)
    orders = []
    for o in s1362_open_orders(db):
        ls, st = s1362_order_word(db, o)
        orders.append({"id": o["id"], "day": _dmy(o["day"])[:5], "n": len(ls), "state": st})
    sent = [o for o in s1362_open_orders(db) if (o["how"] or "made") in DONE_HOW_S1362]
    owner = _role() == "owner"
    return AR.page(S1362_STOCK_TPL, groups=s1362_stock(db), orders=orders, waiting=waiting_papers(db), guess=(sent[0]["id"] if sent else None),
                   fill_n=s1362_fill_count(db), items=[i for i in item_rows(db, ("active", "rare"))], supplier=SUPPLIER, owner=owner,
                   on=s1362_on(db), flow=AR._flow("Procedure room", url_for("s551_desk") if "s551_desk" in AR.app.view_functions else None))


def s1362_message(lines, day):
    body = "\n".join("%d. %s — %s %s" % (k, l["name"], _plain(l["qty"]), l["unit"]) for k, l in enumerate(lines, 1))
    return "Dr Manoj Agarwal Clinic — procedure room order\nDate - %s\n\n%s" % (_dmy(day), body)


def s1362_make_post():
    db = _s1362_gate()
    byid = {i["id"]: i for i in item_rows(db) if i["state"] != "retired"}
    lines = []
    for k, v in request.form.items():
        m = re.fullmatch(r"q(\d+)", k)
        q = _num(v)
        if m and q and q > 0 and int(m.group(1)) in byid:
            it = byid[int(m.group(1))]
            lines.append({"item_id": it["id"], "name": it["name"], "qty": q, "unit": it["unit"]})
    if not lines:
        flash("Nothing in the order — press + on an item first.")
        return redirect(url_for("s1362_stock"))
    lines.sort(key=lambda l: l["name"].lower())
    day = _today().isoformat()
    text = s1362_message(lines, day)
    same = db.execute("SELECT id FROM proc_order WHERE day=? AND text=? AND closed_at='' AND voided_at=''", (day, text)).fetchone()
    if same:
        return redirect(url_for("s1362_order", oid=same["id"]))
    oid = db.execute("INSERT INTO proc_order(day, supplier, by_whom, at, how, text) VALUES(?,?,?,?,'made',?)",
                     (day, SUPPLIER, _who(), _now(), text)).lastrowid
    for l in lines:
        db.execute("INSERT INTO proc_order_line(order_id, item_id, name, qty, unit) VALUES(?,?,?,?,?)", (oid, l["item_id"], l["name"], l["qty"], l["unit"]))
    _audit(db, "proc_order_made", {"id": oid, "lines": len(lines)})
    db.commit()
    return redirect(url_for("s1362_order", oid=oid))


def s1362_received_post():
    db = _s1362_gate()
    lines = []
    for k in range(1, 4):
        i, q = (request.form.get("i%d" % k) or "").strip(), _num(request.form.get("q%d" % k))
        if i or q is not None:
            lines.append({"item": i, "qty": q, "place": "proc"})
    try:
        if not lines:
            raise ValueError("Choose an item and type the quantity.")
        note = _clean(request.form.get("note"), 120)
        msg = add_slip(db, _today().isoformat(), RECV_SUPPLIER_S1362, ("from %s · " % note if note else "") + "entered by %s" % _who(), lines)
        db.commit()
        flash("Added to the stock — " + msg)
    except ValueError as e:
        db.rollback()
        flash(str(e) + " Nothing saved.")
    return redirect(url_for("s1362_stock"))


# ---------------------------------------------------------------- 2 the order page
S1362_ORDER_TPL = S1362_CSS + """<div class=s1362 id=s1362v data-order="{{o.id}}">
{% if checked %}<div class=done><b>Order updated ✓</b><span>{% for l in lines %}{{l.name}} — {{n(l.came)}} of {{n(l.want)}} came{% if l.left %}, <b style="color:#8A4B0B;font-size:14px">{{n(l.left)}} still to come</b>{% endif %}{{' · ' if not loop.last}}{% endfor %}</span>
<span class=s>The stock went up.{% if closed %} Everything came — the order closed by itself.{% else %} The order stays open until the rest comes.{% endif %}</span></div>{% endif %}
<h2>{% if closed %}Order closed{% elif o.how in done_how %}Order sent — waiting for it{% else %}Order made ✓{% endif %}</h2>
<p class=lead>{{o.supplier}} · {{day}} · {{o.by_whom}}{% if o.how == 'sent' %} · sent from the reception phone{% elif o.how in done_how %} · {{o.how}}{% endif %}{% if closed %} · {{o.closed_why or 'closed'}}{% endif %}</p>
<div class=wrap><div class=l>
<div class=card2 style="padding:4px 6px"><table><tr><th>Item</th><th class=n>Order</th><th class=n>Came</th><th class=n>Still to come</th></tr>
{% for l in lines %}<tr><td style="font-weight:500">{{l.name}}</td><td class=n>{{n(l.want)}} {{l.unit}}</td><td class=n>{{n(l.came)}}</td><td class=n{% if l.left %} style="color:#8A4B0B;font-weight:600"{% endif %}>{{n(l.left) if l.left else '0 ✓'}}</td></tr>{% endfor %}</table></div>
<div class=msg id=s1362msg>{{o.text}}</div>
{% if papers %}<div class=card2><span class=st>Challans checked against this order</span>{% for p in papers %}<a class=lk href="{{url_for('s1362_check', bid=p.id, order=o.id)}}">{{p.stamp}} · {{p.day}} — open the check again ›</a>{% endfor %}</div>{% endif %}
</div>
<div class=r>{% if not closed %}
<span style="font-size:16px;font-weight:700">What to do now</span>
<div class=card2><span class=st>1 · Send the order</span>
{% if send_to %}<button type=button class=b1 id=s1362send>Send from the reception phone</button>{% else %}<button type=button class=b1 disabled>Send from the reception phone</button><span class=s>No WhatsApp number for Yuvika on the Vendors page — Copy and send it.</span>{% endif %}
<div style="display:flex;gap:8px"><button type=button class=b2 id=s1362copy style="flex:1">Copy</button><button type=button class=b2 id=s1362print style="flex:1">Print</button></div>
<span class=s id=s1362said>WhatsApp goes from the reception phone to {{o.supplier}}. Rates are never sent.</span></div>
<div class=card2><span class=st>2 · The order came — scan Yuvika's challan</span><span class=s>Reception scans it. The challan is handwritten, so its lines come filled in from this order — check them against the photo, correct, then Save. The order updates.</span>
{% for p in waiting %}<a class=b3 href="{{url_for('s1362_check', bid=p.id, order=o.id)}}">Challan came — check it ({{p.stamp}} · {{p.day}}) ›</a>{% else %}<span class=s style="color:#8A8A85">No scanned challan waiting yet.</span>{% endfor %}</div>
<div class=card2><span class=st>3 · The order closes by itself</span><span class=s>When the checked challans bring every item, the order closes by itself. Anything short stays under 'Still to come'. The month's bill (WhatsApp photo) with rates stays on Dr Manoj's page.</span>
<form method=post action="{{url_for('s1362_close')}}" style="margin:4px 0 0"><input type=hidden name=id value="{{o.id}}">
<button style="background:none;border:0;padding:0;color:#5C5C57;font-size:12px;text-decoration:underline;cursor:pointer">Supplier refused? Close the order without the goods</button></form></div>
{% else %}<div class=card2><span class=s>Closed — kept in the history.</span></div>{% endif %}
<a class=lk href="{{url_for('s1362_stock')}}">‹ Procedure room — stock</a></div></div>
</div>
<script>(function(){var R=document.getElementById('s1362v');if(!R)return;var ID=R.getAttribute('data-order'),TXT={{o.text|tojson}},VEND={{o.supplier|tojson}},TO={{send_to|tojson}};
var said=document.getElementById('s1362said');function say(s){if(said)said.textContent=s;}
function mark(how){var fd=new FormData();fd.append('id',ID);fd.append('how',how);return fetch({{url_for('s1362_mark')|tojson}},{method:'POST',body:fd,credentials:'same-origin',headers:{'X-Requested-With':'fetch'}}).catch(function(){});}
var c=document.getElementById('s1362copy');if(c)c.addEventListener('click',function(){if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(TXT);}else{var t=document.createElement('textarea');t.value=TXT;document.body.appendChild(t);t.select();document.execCommand('copy');document.body.removeChild(t);}mark('copied');say('Copied — paste it in WhatsApp.');});
var p=document.getElementById('s1362print');if(p)p.addEventListener('click',function(){mark('printed');window.print();});
function poll(id,k){if(k>40)return;setTimeout(function(){fetch('/finance/api/supplier-msg/status?id='+id,{credentials:'same-origin'}).then(function(r){return r.json();}).then(function(j){
if(j.status==='sent'){say('Sent from the reception phone ✓');}else if(j.status==='failed'){say('The reception phone could not send it yet — it tries again; or Copy and send it.');poll(id,k+1);}else{poll(id,k+1);}}).catch(function(){poll(id,k+1);});},15000);}
var sb=document.getElementById('s1362send');if(sb)sb.addEventListener('click',function(){if(sb.disabled)return;sb.disabled=true;say('Sending…');
fetch('/finance/api/supplier-msg/queue',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-Requested-With':'fetch'},body:JSON.stringify({kind:'procroom',vendor:VEND,to:TO,text:TXT})})
.then(function(r){return r.json().catch(function(){return {ok:false,message:'('+r.status+')'};});}).then(function(j){if(j.ok){mark('sent');say('Queued for the reception phone — it goes out within a few minutes.');poll(j.id,0);}else{say('Not sent — Copy and send it. '+(j.message||j.error||''));sb.disabled=false;}})
.catch(function(){say('Not sent — Copy and send it.');sb.disabled=false;});});})();</script>"""


def _s1362_order_row(db, oid):
    o = db.execute("SELECT * FROM proc_order WHERE id=? AND voided_at=''", (oid,)).fetchone()
    if o is None:
        abort(404)
    return dict(o)


def s1362_order_view(oid):
    db = _s1362_gate()
    s1362_settle(db)
    o = _s1362_order_row(db, oid)
    closed = bool(o["closed_at"])
    papers = [{"id": b["id"], "stamp": _stamp(b), "day": _dmy(_pday(b))[:5]} for b in _s1362_papers(db, oid)]
    waiting = [] if closed else [dict(p, day=_dmy(p["day"])[:5]) for p in waiting_papers(db)]
    return AR.page(S1362_ORDER_TPL, o=o, lines=s1362_order_lines(db, o), closed=closed, day=_dmy(o["day"]), done_how=DONE_HOW_S1362,
                   send_to=_s1238_phone(db), papers=papers, waiting=waiting, checked=request.args.get("checked"),
                   n=_s1362_n, flow=_s1362_flow("Order"))


def s1362_mark_post():
    db = _s1362_gate()
    how = (request.form.get("how") or "").strip()
    oid = int(request.form.get("id") or 0) if str(request.form.get("id") or "").isdigit() else 0
    if how in DONE_HOW_S1362:
        rank = {"made": 0, "printed": 1, "copied": 2, "sent": 3}
        o = db.execute("SELECT how FROM proc_order WHERE id=?", (oid,)).fetchone()
        if o is not None and rank.get(how, 0) >= rank.get(o["how"] or "made", 0):
            db.execute("UPDATE proc_order SET how=? WHERE id=?", (how, oid))
            _audit(db, "proc_order_" + how, {"id": oid})
            db.commit()
    return jsonify(ok=True)


def s1362_close_post():
    db = _s1362_gate()
    oid = int(request.form.get("id") or 0) if str(request.form.get("id") or "").isdigit() else 0
    n = db.execute("UPDATE proc_order SET closed_at=?, closed_by=?, closed_why='closed without the goods' WHERE id=? AND closed_at=''",
                   (_now(), _who(), oid)).rowcount
    if n:
        _audit(db, "proc_order_closed", {"id": oid, "by": _who(), "why": "refused"})
        db.commit()
        flash("Order closed without the goods — kept in the history.")
    return redirect(url_for("s1362_order", oid=oid) if oid else url_for("s1362_stock"))


# ---------------------------------------------------------------- 3 the check of a scanned challan
S1362_CHECK_TPL = S1362_CSS + """<div class=s1362 id=s1362chk>
<a class=lk href="{{back_url}}">‹ {{back_word}}</a>
<h2 style="margin-top:6px">The order came — check {{supplier}}'s challan</h2>
<p class=lead>{{b.stamp}} · scanned {{b.day}}{% if o %} · order of {{o_day}}{% endif %}. {% if filled %}The challan is handwritten, so its lines are filled in from the order —{% else %}Its lines are below —{% endif %} look at the photo and correct the quantities, then Save. Rates are set on the month's bill.</p>
{% if not counts %}<div class=card2 style="background:#FFF4E5;border-color:#EBD3A6"><span>{{why}}</span></div>{% endif %}
<form method=post action="{{url_for('s1362_check_save')}}" id=s1362cf><input type=hidden name=bid value="{{b.id}}"><input type=hidden name=order value="{{o.id if o else ''}}">
<div class=wrap><div class=l><div class=card2 style="padding:4px 6px;overflow-x:auto"><table style="min-width:600px"><tr><th>Item (our list)</th><th class=n>Qty</th><th>Goes to</th><th>Ordered</th></tr>
{% for l in lines %}<tr{% if l.blank %} class=s1362add style="display:none"{% endif %}><td><select name="r{{loop.index}}_item" aria-label="Item" style="width:100%"><option value="">— not on this challan —</option>
{% for i in items %}<option value="{{i.id}}"{{' selected' if l.item == i.id|string}}>{{i.name}}</option>{% endfor %}<option value="ask"{{' selected' if l.item == 'ask'}}>Not on the list (type the name)</option>{% if owner %}<option value="new">Add a new item to the list (type the name)</option>{% endif %}</select>
<input name="r{{loop.index}}_name" value="{{l.name if l.item in ('ask', 'new') else ''}}" placeholder="Name, when not on the list" aria-label="Name" style="width:100%;margin-top:4px;{{'' if l.item in ('ask', 'new') else 'display:none'}}" class=s1362nm></td>
<td class=n><input name="r{{loop.index}}_qty" value="{{l.qty}}" inputmode=decimal aria-label="Quantity" style="width:76px;text-align:center;font-weight:600"></td>
<td><select name="r{{loop.index}}_place" aria-label="Goes to">{% for k, w in places %}<option value="{{k}}"{{' selected' if l.place == k}}>{{w}}</option>{% endfor %}</select></td>
<td class=s>{{l.ord}}</td></tr>{% endfor %}</table>
<button type=button class=b2 id=s1362addl style="margin:8px">+ Add a line</button></div></div>
<div class=r><div class=card2><span class=st>Photo of the challan</span>
{% if img %}<a href="{{file}}" target=_blank rel=noopener><img src="{{file}}" alt="The scanned challan" style="width:100%;border-radius:10px;border:1px solid #E2E2DC"></a>{% elif file %}<iframe src="{{file}}" title="The scanned challan" style="width:100%;height:420px;border:1px solid #E2E2DC;border-radius:10px"></iframe><a class=lk href="{{file}}" target=_blank rel=noopener>Open the scan ›</a>{% else %}<span class=s>No photo stored with this paper.</span>{% endif %}
<a class=lk href="{{paper}}">The paper on the desk ›</a></div>
<button class=b1 id=s1362save>Correct — Save</button>
<span class=s>These lines go into the stock and the order. A line left on "not on this challan" or with no quantity counts nothing.</span></div></div></form>
</div>
<script>(function(){var F=document.getElementById('s1362cf');if(!F)return;
F.addEventListener('change',function(e){var s=e.target;if(!s.name||!/_item$/.test(s.name))return;var nm=s.parentNode.querySelector('.s1362nm');if(nm)nm.style.display=(s.value==='ask'||s.value==='new')?'':'none';});
var a=document.getElementById('s1362addl');if(a)a.addEventListener('click',function(){var r=F.querySelector('tr.s1362add');if(r){r.classList.remove('s1362add');r.style.display='';}if(!F.querySelector('tr.s1362add'))a.style.display='none';});
F.addEventListener('submit',function(){var b=document.getElementById('s1362save');if(b){b.disabled=true;b.textContent='Saving…';}});})();</script>"""


def s1362_check(bid):
    db = _s1362_gate()
    b = db.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
    if b is None:
        abort(404)
    oid = request.args.get("order") or ""
    o = None
    if str(oid).isdigit():
        r = db.execute("SELECT * FROM proc_order WHERE id=? AND voided_at=''", (int(oid),)).fetchone()
        o = dict(r) if r else None
    items = [i for i in item_rows(db) if i["state"] in ("active", "rare")]
    saved = saved_lines(db, b)
    ol = {l["item_id"]: l for l in s1362_order_lines(db, o)} if o else {}
    lines, filled = [], False
    if saved:
        for l in saved:
            lines.append({"item": str(l["item_id"]) if l["item_id"] else ("ask" if l["ask"] else ""), "name": l["name"], "qty": _plain(l["qty"]),
                          "place": l["place"], "iid": l["item_id"]})
    elif o:
        filled = True
        for l in s1362_order_lines(db, o):
            if l["left"] > 0:
                lines.append({"item": str(l["item_id"] or ""), "name": l["name"], "qty": _plain(l["left"]), "place": "proc", "iid": l["item_id"]})
    else:
        try:
            p = panel(db, b, _reading_of(db, b))
            for l in p["lines"]:
                if l.get("item") or l.get("name"):
                    lines.append({"item": l["item"] if l["item"] not in ("free",) else "", "name": l["name"], "qty": l["qty"], "place": l["place"],
                                  "iid": int(l["item"]) if str(l["item"]).isdigit() else None})
        except Exception as ex:                                      # noqa: BLE001
            print("procroom S1362 check panel: %s" % ex, file=sys.stderr)
    for l in lines:
        x = ol.get(l["iid"])
        l["ord"] = ("%s ordered" % _s1362_n(x["want"]) + (" · %s still to come" % _s1362_n(x["left"]) if x["left"] else " ✓")) if x else ("not in the order" if o else "")
        l["blank"] = False
    for _k in range(6):
        lines.append({"item": "", "name": "", "qty": "", "place": "proc", "ord": "", "blank": True})
    ok, why = paper_counts(db, b)
    orig = (b["source_orig"] or "") if "source_orig" in b.keys() else ""
    has_file = bool(b["source_stored"]) if "source_stored" in b.keys() else False
    back_url = url_for("s1362_order", oid=o["id"]) if o else url_for("s1362_stock")
    return AR.page(S1362_CHECK_TPL, b={"id": b["id"], "stamp": _stamp(b), "day": _dmy(_pday(b))}, o=o, o_day=_dmy(o["day"]) if o else "",
                   lines=lines, filled=filled, items=items, places=PLACES, owner=_role() == "owner", counts=ok,
                   why=("This paper does not count in the Procedure room now: %s. Sort it on the desk first." % why) if not ok else "",
                   file=url_for("bill_file", bid=b["id"]) if has_file else "", img=orig.lower().rsplit(".", 1)[-1] in ("jpg", "jpeg", "png", "webp"),
                   paper=_href(b["id"]), supplier=SUPPLIER, back_url=back_url, back_word=("Order %s" % _dmy(o["day"])[:5]) if o else "Procedure room — stock",
                   flow=_s1362_flow("Check the challan", back_url))


def s1362_check_save():
    db = _s1362_gate()
    bid = int(request.form.get("bid") or 0) if str(request.form.get("bid") or "").isdigit() else 0
    b = db.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
    if b is None:
        abort(404)
    oid = request.form.get("order") or ""
    o = None
    if str(oid).isdigit():
        r = db.execute("SELECT * FROM proc_order WHERE id=? AND voided_at=''", (int(oid),)).fetchone()
        o = dict(r) if r else None
    lines, no = [], 0
    for k in range(1, 80):
        sel = (request.form.get("r%d_item" % k) or "").strip()
        if not sel:
            continue
        q = _num(request.form.get("r%d_qty" % k))
        if q is None or q <= 0:
            continue                                                 # not came: counts nothing
        no += 1
        lines.append({"no": no, "item": sel, "name": _clean(request.form.get("r%d_name" % k), 120), "qty": q,
                      "place": (request.form.get("r%d_place" % k) or "proc").strip(), "unit": "", "brand": ""})
    back = url_for("s1362_check", bid=bid, order=o["id"] if o else None)
    try:
        if not lines and not saved_lines(db, b):
            raise ValueError("Type the quantity of at least one line.")
        msgs = save_lines(db, b, lines, who=_who(), owner=_role() == "owner")
        if o is not None and not db.execute("SELECT 1 FROM proc_order_paper WHERE order_id=? AND bill_id=? AND voided_at=''", (o["id"], bid)).fetchone():
            db.execute("UPDATE proc_order_paper SET voided_at=? WHERE bill_id=? AND voided_at=''", (_now(), bid))     # one order per challan
            db.execute("INSERT INTO proc_order_paper(order_id, bill_id, bill_created_at, by_whom, at) VALUES(?,?,?,?,?)",
                       (o["id"], bid, b["created_at"] or "", _who(), _now()))
            _audit(db, "proc_order_paper", {"order": o["id"], "bill": bid})
        db.commit()
    except ValueError as e:
        db.rollback()
        flash(str(e) + " Nothing saved.")
        return redirect(back)
    s1362_settle(db)
    flash(" ".join(msgs) if msgs else "Saved.")
    if o is not None:
        return redirect(url_for("s1362_order", oid=o["id"], checked=bid))
    return redirect(url_for("s1362_stock"))


# ---------------------------------------------------------------- 4 defaults per procedure (the owner)
def s1362_services():
    """His procedures from the rate list (finance.db owner_service, READ ONLY): [{id, name, grp, pkey}] -- [] when unreadable."""
    con = _fin()
    if con is None:
        return []
    try:
        rows = _fin_rows(con, "SELECT id, name, grp FROM owner_service WHERE kind='proc' AND active=1 ORDER BY grp, name")
    finally:
        con.close()
    for r in rows:
        r["pkey"] = norm(r["name"])
        r["grp"] = (r["grp"] or "").strip() or "Other"
    return rows


def s1362_kit(sv, usable):
    """The rate list's kit lines of one procedure -- exactly as the slip's panel builds them (fin_day)."""
    con = _fin()
    if con is None:
        return []
    try:
        kr = _fin_rows(con, "SELECT id, item, qty, unit, ask, sizes FROM owner_service_item WHERE service_id=? ORDER BY id", (sv["id"],))
        g1 = _grp_of(sv["name"], sv["grp"])
        if not kr and g1 == "ili":
            kr = ili_kit(con)
        return kit_lines(kr, usable, extra_d600=(g1 == "cast"))
    finally:
        con.close()


def s1362_defaults(db, pkey=None):
    """{pkey: {lkey: row}} -- his live defaults (one procedure when pkey is given)."""
    out = {}
    sql, args = "SELECT * FROM proc_default WHERE voided_at=''", ()
    if pkey is not None:
        sql, args = sql + " AND pkey=?", (pkey,)
    for r in _s1362_rows(db, sql + " ORDER BY id", args):
        out.setdefault(r["pkey"], {})[r["lkey"]] = r
    return out


def _s1362_kind(l):
    if l["ask"] == "size_qty" and l["sizes"]:
        return "size"
    if l["ask"] == "one_of":
        return "choice"
    return "tick"


def _s1362_unit(db, iid, byid):
    """The unit a default is kept in: the pack's (ml, g, m) when the item has one, else the item's own (gloves: pairs)."""
    it = byid.get(iid) or {}
    if _is_gloves(it):
        return "pair"
    pk = _s1362_pack(db, iid) if iid else None
    return (pk["unit"] if (pk and pk["qty"] and pk["unit"]) else it.get("unit") or "piece")


def _s1362_pack_word(db, iid, byid):
    it = byid.get(iid)
    if not it:
        return None
    if _is_gloves(it):
        return {"of": it["unit"], "qty": _plain(_box(db)) if _box(db) else "", "unit": "pairs", "gloves": True}
    pk = _s1362_pack(db, iid)
    return {"of": it["unit"], "qty": _plain(pk["qty"]) if pk else "", "unit": (pk["unit"] if pk else ""), "gloves": False}


S1362_DEF_TPL = S1362_CSS + """<div class=s1362 id=s1362def>
<a class=lk href="{{url_for('s1362_stock')}}">‹ Procedure room — stock</a>
<h2 style="margin-top:6px">Defaults per procedure</h2>
<p class=lead>You set each procedure once. Every patient slip with that procedure starts with these items. You or Shavez change them for that patient on the slip — the stock follows what was saved.</p>
{% if not svs %}<div class=card2><span>Your rate list could not be read just now — open this page again in a little while.</span></div>{% else %}
<div class=wrap><div class=r style="flex:1 1 280px;max-width:340px"><div class=card2 style="padding:8px;gap:2px">
<span class=s style="padding:4px 8px">{{svs|length}} procedures from your rate list · {{n_set}} set</span>
{% for g in groups %}<div style="font-size:13px;font-weight:700;color:#5C5C57;padding:10px 8px 4px;text-transform:uppercase;letter-spacing:.04em">{{g.name}}</div>
{% for p in g.procs %}<a href="{{url_for('s1362_defaults', p=p.id)}}" style="display:flex;justify-content:space-between;gap:8px;align-items:center;min-height:44px;padding:0 12px;border-radius:10px;text-decoration:none;{{'background:#0F5F5F;color:#FFFFFF' if p.id == cur.id else 'color:#1C1C1A'}}"><span>{{p.name}}</span><span style="font-size:12px;font-weight:600;color:{{'#FFFFFF' if p.id == cur.id else ('#1E6B3A' if p.set else '#8A4B0B')}}">{{'Set' if p.set else 'Not set'}}</span></a>{% endfor %}{% endfor %}
</div></div>
<div class=l style="flex:999 1 640px">
<form method=post action="{{url_for('s1362_defaults_copy')}}" class=card2 style="flex-direction:row;flex-wrap:wrap;justify-content:space-between;align-items:center">
<div><div style="font-size:19px;font-weight:700">{{cur.name}}</div><div class=s>{{cur.note}}</div></div><input type=hidden name=p value="{{cur.id}}">
<div style="display:flex;gap:6px"><select name=from aria-label="Copy from"><option value="">Copy from another procedure…</option>{% for p in svs %}{% if p.id != cur.id %}<option value="{{p.id}}">{{p.name}}{{' (set)' if p.set else ''}}</option>{% endif %}{% endfor %}</select><button class=b2>Copy</button></div></form>
<form method=post action="{{url_for('s1362_defaults_save')}}" class=card2 style="padding:4px 6px;overflow-x:auto"><input type=hidden name=p value="{{cur.id}}">
<table style="min-width:680px"><tr><th>Item</th><th>Default for this procedure</th><th>Pack size</th><th>On the slip</th><th>Remove</th></tr>
{% for r in rows %}<tr><td><div style="font-weight:500">{{r.name}}</div>{% if r.hint %}<div class=sub>{{r.hint}}</div>{% endif %}<input type=hidden name="r{{loop.index}}_lkey" value="{{r.lkey}}">
{% if r.pick %}<select name="r{{loop.index}}_iid" aria-label="Which product" style="margin-top:4px;max-width:260px"><option value="">— choose the product —</option>{% for i in r.pick %}<option value="{{i.id}}"{{' selected' if i.id == r.iid}}>{{i.name}}</option>{% endfor %}</select>{% endif %}</td>
<td style="white-space:nowrap">{% if r.kind == 'size' %}<select name="r{{loop.index}}_size" aria-label="Size"><option value="">—</option>{% for z in r.sizes %}<option{{' selected' if z == r.size}}>{{z}}</option>{% endfor %}</select> × {% elif r.kind == 'choice' %}<select name="r{{loop.index}}_size" aria-label="Which one"><option value="">—</option>{% for z in r.sizes %}<option{{' selected' if z == r.size}}>{{z}}</option>{% endfor %}</select>{% endif %}
{% if r.kind != 'choice' %}<input name="r{{loop.index}}_qty" value="{{r.qty}}" placeholder="—" inputmode=decimal aria-label="Default amount" style="width:70px;text-align:center;font-weight:600"> <span class=s>{{r.unit}}</span>{% endif %}</td>
<td style="white-space:nowrap">{% if r.pack %}<span class=s>{{r.pack.of}} of</span> <input name="pk{{r.iid}}_q" value="{{r.pack.qty}}" placeholder="—" inputmode=decimal aria-label="Pack size" style="width:64px;text-align:center">
{% if r.pack.gloves %}<span class=s>pairs</span>{% else %}<select name="pk{{r.iid}}_u" aria-label="Pack unit"><option value="">—</option>{% for u in pack_units %}<option{{' selected' if u == r.pack.unit}}>{{u}}</option>{% endfor %}</select>{% endif %}{% else %}<span class=s>—</span>{% endif %}</td>
<td><select name="r{{loop.index}}_how" aria-label="On the slip"><option value=fill>Filled in — can be changed</option><option value=only{{' selected' if r.how == 'only'}}>Only when used — added on the slip</option></select></td>
<td style="text-align:center">{% if r.extra %}<input type=checkbox name="r{{loop.index}}_rm" value=1 aria-label="Remove" style="width:22px;height:22px;min-height:0">{% else %}<span class=s title="From your rate list — leave it blank to fill nothing">—</span>{% endif %}</td></tr>{% endfor %}
</table>
<details style="padding:8px"><summary style="cursor:pointer;color:#0F5F5F;font-weight:600">+ Add an item</summary>
{% for k in range(1, 4) %}<div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:6px"><select name="a{{k}}_item" aria-label="Item" style="flex:1 1 240px"><option value="">— item —</option>{% for i in addable %}<option value="{{i.id}}">{{i.name}}</option>{% endfor %}</select>
<input name="a{{k}}_qty" placeholder="Amount" inputmode=decimal aria-label="Amount" style="width:90px"><select name="a{{k}}_how" aria-label="On the slip"><option value=fill>Filled in</option><option value=only>Only when used</option></select></div>{% endfor %}
<div class=s style="margin-top:6px">The amount is in the item's pack unit when it has one (ml, g, m), else in its own unit. Set the pack size after adding, and Save again.</div></details>
<div style="display:flex;justify-content:flex-end;padding:8px"><button class=b1>Save {{cur.name}}</button></div></form>
<div class=card2 style="font-size:14px;color:#3A3A36"><b style="font-size:15px">How it works</b><span>Pack size is kept once per item and shared by every procedure (Betadine lotion: a bottle of 100 ml). The list of procedures is your rate list — a new procedure there shows here as "Not set". Until a procedure is set, its slip starts as it does today (the last saved amounts). Once it is set, its gloves come from its own list too (add Examination gloves in pairs). Stock used = what is saved on each patient slip.</span></div>
</div></div>{% endif %}
</div>"""


def s1362_def_model(db, sid=None):
    svs = s1362_services()
    dflt = s1362_defaults(db)
    for s in svs:
        s["set"] = s["pkey"] in dflt
    if not svs:
        return {"svs": []}
    cur = next((s for s in svs if sid is not None and s["id"] == sid), svs[0])
    items = item_rows(db)
    byid = {i["id"]: i for i in items}
    usable = [i for i in items if i["state"] in ("active", "rare")]
    d = dflt.get(cur["pkey"], {})
    rows, seen = [], set()
    for l in s1362_kit(cur, usable):
        lk = "kit:" + norm(l["item"])
        if lk in seen:
            continue
        seen.add(lk)
        kind, r = _s1362_kind(l), d.get(lk) or {}
        iid = (l.get("item_id") or r.get("item_id")) if kind == "tick" else None
        row = {"lkey": lk, "name": l["item"], "kind": kind, "extra": False, "how": r.get("how") or "fill", "size": r.get("size") or "",
               "qty": _plain(r.get("qty")) if r.get("qty") is not None else "", "hint": "", "iid": iid, "pick": []}
        if kind == "size":
            row["sizes"] = [z["size"] for z in l["sizes"]]
            it = byid.get(next((z["item_id"] for z in l["sizes"] if z["item_id"]), None)) or {}
            row["unit"], row["pack"] = (it.get("unit") or "roll"), None
        elif kind == "choice":
            row["sizes"] = [c["name"] for c in l["choices"]]
            row["unit"], row["pack"], row["hint"] = "", None, "One of these"
        else:
            row["sizes"] = []
            row["unit"] = _s1362_unit(db, iid, byid) if iid else (l.get("unit") or "piece")
            row["pack"] = _s1362_pack_word(db, iid, byid) if iid else None
            if not l.get("item_id"):                                 # the rate list's name fits no one product (Stockinette: 2" or 3"):
                w0 = (_words(l["item"]) or [""])[0]                  # he picks which product of his list it is
                row["pick"] = sorted(usable, key=lambda i: (w0 not in _words(i["name"]), i["name"].lower()))
                row["hint"] = "Which product on your stock list?" if not iid else ""
        rows.append(row)
    for lk, r in d.items():
        if not lk.startswith("item:") or not str(r["item_id"] or "").isdigit():
            continue
        it = byid.get(r["item_id"])
        if it is None:
            continue
        rows.append({"lkey": lk, "name": it["name"], "kind": "extra", "extra": True, "how": r["how"], "size": "",
                     "qty": _plain(r["qty"]) if r["qty"] is not None else "", "hint": "", "iid": it["id"], "sizes": [],
                     "unit": _s1362_unit(db, it["id"], byid), "pack": _s1362_pack_word(db, it["id"], byid)})
    taken = {r["iid"] for r in rows if r["extra"]}
    groups = []
    for s in svs:
        if not groups or groups[-1]["name"] != s["grp"]:
            groups.append({"name": s["grp"], "procs": []})
        groups[-1]["procs"].append(s)
    note = "Set once — changed on the slip when a patient needs different"
    g1 = _grp_of(cur["name"], cur["grp"])
    return {"svs": svs, "cur": dict(cur, note=note, g1=g1), "rows": rows, "groups": groups, "n_set": len([s for s in svs if s["set"]]),
            "addable": [i for i in usable if i["id"] not in taken]}


def s1362_defaults_page():
    db = AR.get_db()
    s1362_ensure(db)
    p = request.args.get("p") or ""
    m = s1362_def_model(db, int(p) if p.isdigit() else None)
    return AR.page(S1362_DEF_TPL, pack_units=PACK_UNITS_S1362, flow=_s1362_flow("Defaults per procedure"), **m)


def s1362_defaults_write(db, cur, form, who):
    """One Save of one procedure's defaults: the packs first, then the rows (the old ones voided, kept). Returns the count kept."""
    items = item_rows(db)
    byid = {i["id"]: i for i in items}
    usable = [i for i in items if i["state"] in ("active", "rare")]
    kit = {("kit:" + norm(l["item"])): l for l in s1362_kit(cur, usable)}
    now = _now()
    for k in list(form.keys()):
        m = re.fullmatch(r"pk(\d+)_q", k)
        if not m or int(m.group(1)) not in byid:
            continue
        iid, q = int(m.group(1)), _num(form.get(k))
        if q is not None and q <= 0:
            raise ValueError("%s: a pack size is above zero." % byid[iid]["name"])
        if _is_gloves(byid[iid]):
            if q is not None:
                db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('proc.gloves_box', ?)", (_plain(q),))
            continue
        u = (form.get("pk%d_u" % iid) or "").strip()
        if q is None:
            db.execute("DELETE FROM proc_pack WHERE item_id=?", (iid,))
            continue
        if u not in PACK_UNITS_S1362:
            raise ValueError("%s: choose the pack's unit (ml, g, m …)." % byid[iid]["name"])
        db.execute("INSERT OR REPLACE INTO proc_pack(item_id, qty, unit, by_whom, at) VALUES(?,?,?,?,?)", (iid, q, u, who, now))
    try:
        g._s1362_packs = None
    except Exception:                                                # noqa: BLE001
        pass
    keep = []
    for k in range(1, 300):
        lk = (form.get("r%d_lkey" % k) or "").strip()
        if not lk:
            continue
        if form.get("r%d_rm" % k):
            continue
        how = "only" if (form.get("r%d_how" % k) or "") == "only" else "fill"
        size = _clean(form.get("r%d_size" % k), 60)
        q = _num(form.get("r%d_qty" % k))
        if q is not None and q < 0:
            raise ValueError("An amount cannot be below zero.")
        if lk in kit:
            l = kit[lk]
            kind = _s1362_kind(l)
            if kind == "size":
                if size and size not in [z["size"] for z in l["sizes"]]:
                    raise ValueError("%s: that size is not on the list." % l["item"])
                if q and not size:
                    raise ValueError("%s: choose the size." % l["item"])
                z = next((z for z in l["sizes"] if z["size"] == size), None)
                iid = z["item_id"] if z else None
                unit = (byid.get(iid) or {}).get("unit", "")
                if not (q or how == "only"):
                    continue
                keep.append((lk, iid, l["item"], size, q, unit, how))
            elif kind == "choice":
                if size and size not in [c["name"] for c in l["choices"]]:
                    raise ValueError("%s: that one is not on the list." % l["item"])
                c = next((c for c in l["choices"] if c["name"] == size), None)
                if not (size or how == "only"):
                    continue
                keep.append((lk, c["item_id"] if c else None, l["item"], size, 1 if size else None, (byid.get(c["item_id"]) or {}).get("unit", "") if c else "", how))
            else:
                iid = l.get("item_id")
                pick = (form.get("r%d_iid" % k) or "").strip()
                if not iid and pick.isdigit() and int(pick) in byid:
                    iid = int(pick)
                if not (q or how == "only"):
                    continue
                keep.append((lk, iid, l["item"], "", q, _s1362_unit(db, iid, byid) if iid else "piece", how))
        elif lk.startswith("item:") and lk[5:].isdigit() and int(lk[5:]) in byid:
            iid = int(lk[5:])
            keep.append((lk, iid, byid[iid]["name"], "", q, _s1362_unit(db, iid, byid), how))
    for k in range(1, 4):
        sel = (form.get("a%d_item" % k) or "").strip()
        if not sel:
            continue
        if not sel.isdigit() or int(sel) not in byid:
            raise ValueError("Choose the item to add from the list.")
        iid, q = int(sel), _num(form.get("a%d_qty" % k))
        how = "only" if (form.get("a%d_how" % k) or "") == "only" else "fill"
        if q is not None and q < 0:
            raise ValueError("An amount cannot be below zero.")
        lk = "item:%d" % iid
        keep = [x for x in keep if x[0] != lk]
        keep.append((lk, iid, byid[iid]["name"], "", q, _s1362_unit(db, iid, byid), how))
    db.execute("UPDATE proc_default SET voided_at=? WHERE pkey=? AND voided_at=''", (now, cur["pkey"]))
    for (lk, iid, name, size, q, unit, how) in keep:
        db.execute("INSERT INTO proc_default(pkey, lkey, item_id, name, size, qty, unit, how, by_whom, at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                   (cur["pkey"], lk, iid, _clean(name, 120), size, q, unit, how, who, now))
    _audit(db, "proc_default_saved", {"proc": cur["name"][:60], "rows": len(keep)})
    return len(keep)


def s1362_defaults_save():
    db = AR.get_db()
    s1362_ensure(db)
    p = request.form.get("p") or ""
    cur = next((s for s in s1362_services() if p.isdigit() and s["id"] == int(p)), None)
    if cur is None:
        flash("That procedure is not on your rate list now.")
        return redirect(url_for("s1362_defaults"))
    try:
        n = s1362_defaults_write(db, cur, request.form, _who())
        db.commit()
        flash("Saved — %s: %d item%s." % (cur["name"], n, "" if n == 1 else "s") if n else
              "Saved — %s has no defaults now; its slip starts as before (the last saved amounts)." % cur["name"])
    except ValueError as e:
        db.rollback()
        flash(str(e) + " Nothing saved.")
    return redirect(url_for("s1362_defaults", p=cur["id"]))


def s1362_defaults_copy():
    db = AR.get_db()
    s1362_ensure(db)
    svs = s1362_services()
    p, f = request.form.get("p") or "", request.form.get("from") or ""
    cur = next((s for s in svs if p.isdigit() and s["id"] == int(p)), None)
    src = next((s for s in svs if f.isdigit() and s["id"] == int(f)), None)
    if cur is None:
        return redirect(url_for("s1362_defaults"))
    if src is None:
        flash("Choose the procedure to copy from.")
        return redirect(url_for("s1362_defaults", p=cur["id"]))
    rows = list(s1362_defaults(db, src["pkey"]).get(src["pkey"], {}).values())
    if not rows:
        flash("%s has no defaults yet — nothing to copy." % src["name"])
        return redirect(url_for("s1362_defaults", p=cur["id"]))
    usable = [i for i in item_rows(db) if i["state"] in ("active", "rare")]
    kit = {("kit:" + norm(l["item"])) for l in s1362_kit(cur, usable)}
    now = _now()
    db.execute("UPDATE proc_default SET voided_at=? WHERE pkey=? AND voided_at=''", (now, cur["pkey"]))
    n = 0
    for r in rows:
        if r["lkey"].startswith("kit:") and r["lkey"] not in kit:
            continue
        db.execute("INSERT INTO proc_default(pkey, lkey, item_id, name, size, qty, unit, how, by_whom, at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                   (cur["pkey"], r["lkey"], r["item_id"], r["name"], r["size"], r["qty"], r["unit"], r["how"], _who(), now))
        n += 1
    _audit(db, "proc_default_copied", {"to": cur["name"][:60], "from": src["name"][:60], "rows": n})
    db.commit()
    flash("Copied %d item%s from %s — check them and Save." % (n, "" if n == 1 else "s", src["name"]))
    return redirect(url_for("s1362_defaults", p=cur["id"]))


# ---------------------------------------------------------------- 5 the slip's items panel: his defaults, simple English
def _s1362_pk(proc):
    return norm(str(proc or "").split(" — ")[0])


_s1362_morning_view_was = morning_view


def morning_view(db, day):                                           # noqa: F811 -- S1362: the defaults, while ON
    v = _s1362_morning_view_was(db, day)
    try:
        if not s1362_on(db):
            return v
        s1362_ensure(db)
        dflt = s1362_defaults(db)
        byid = {i["id"]: i for i in item_rows(db)}
        for s in v.get("todo") or []:
            pks = [_s1362_pk(p) for p in s["procs"]]
            us, ul = saved_use(db, s["ref"])
            s["dlines"], s["dset"] = [], [p for p, k in zip(s["procs"], pks) if k in dflt]
            for l in s["kit"]:
                pk = l["kitkey"].split("|")[0]
                r = (dflt.get(pk) or {}).get("kit:" + l["kitkey"].split("|", 1)[-1]) if pk in dflt else None
                l["dq"], l["du"] = "", ""
                eff = l.get("item_id") or (r["item_id"] if r is not None else None)
                if r is not None and r["unit"] and r["unit"] not in ("", (byid.get(eff) or {}).get("unit")) and _s1362_kind(l) == "tick":
                    l["du"] = r["unit"]                              # a tick kept in ml / m: an amount on the slip
                    l["dq"] = _plain(r["qty"]) if (r["how"] == "fill" and r["qty"] is not None) else ""
                if us is None and pk in dflt:
                    if r is None or r["how"] == "only":
                        l["size"], l["qty"], l["on"], l["choice"] = "", "", False, ""
                    else:
                        l["size"] = r["size"] or ""
                        l["qty"] = _plain(r["qty"]) if r["qty"] is not None else ""
                        l["on"] = bool(r["qty"])
                        l["choice"] = r["size"] or ""
                elif us is not None and l["du"]:
                    u = next((u for u in ul if u["lkey"] == l["key"]), None)
                    l["dq"] = _plain(u["qty"]) if u else ""
            saved_d = {u["lkey"]: u for u in ul if u["src"] == "default"}
            for idx, pk in enumerate(pks, 1):
                for lk, r in (dflt.get(pk) or {}).items():
                    if not lk.startswith("item:") or r["item_id"] not in byid:
                        continue
                    key = "p%d_d%s" % (idx, lk[5:])
                    if us is not None:
                        u = saved_d.get(key)
                        q = _plain(u["qty"]) if u else ""
                    else:
                        q = _plain(r["qty"]) if (r["how"] == "fill" and r["qty"] is not None) else ""
                    s["dlines"].append({"key": key, "name": byid[r["item_id"]]["name"], "qty": q, "unit": r["unit"] or byid[r["item_id"]]["unit"],
                                        "proc": s["procs"][idx - 1] if len(pks) > 1 else "", "only": r["how"] == "only"})
            s["gloves"] = sum(gloves_pairs(db, g1) for g1, k in zip(s["grps"], pks) if k not in dflt)
        v["s1362"] = True
    except Exception as ex:                                          # noqa: BLE001 -- the old screen stands
        print("procroom S1362 morning: %s" % ex, file=sys.stderr)
        v.pop("s1362", None)
    return v


_s1362_save_morning_was = save_morning


def save_morning(db, day, form, who=None):                           # noqa: F811 -- S1362: the defaults' lines, while ON
    if not s1362_on(db):
        return _s1362_save_morning_was(db, day, form, who)
    s1362_ensure(db)
    who = _who() if who is None else who
    items = item_rows(db)
    byid = {i["id"]: i for i in items}
    usable = [i for i in items if i["state"] in ("active", "rare")]
    fd = fin_day(day, usable)
    if not fd["ok"]:
        raise ValueError("The slip book could not be read just now — Save again in a little while.")
    dflt = s1362_defaults(db)
    gl, _b = prematch("Examination gloves", usable)
    now = _now()
    n_slips, n_lines = 0, 0
    shown = set(x for x in (form.getlist("refs") if hasattr(form, "getlist") else (form.get("refs") or [])) if x)
    newer = []
    for s in fd["slips"]:
        if s["confirmed"] is False:
            continue
        if s["ref"] not in shown:
            if saved_use(db, s["ref"])[0] is None:
                newer.append(s["no"])
            continue
        pre = "u%s_" % s["ref"].split(":")[1]
        pks = [_s1362_pk(p) for p in s["procs"]]
        lines = []
        for l in s["kit"]:
            f = pre + l["key"]
            pk = l["kitkey"].split("|")[0]
            r = (dflt.get(pk) or {}).get("kit:" + l["kitkey"].split("|", 1)[-1])
            if l["ask"] == "size_qty" and l["sizes"]:
                size = (form.get(f + "_s") or "").strip()
                q = _num(form.get(f + "_q"))
                if q is not None and q < 0:
                    raise ValueError("Slip %d: %s — type a right number." % (s["no"], l["item"]))
                if q and size:
                    sz = next((x for x in l["sizes"] if x["size"] == size), None)
                    if sz is None:
                        raise ValueError("Slip %d: %s — that size is not on the list." % (s["no"], l["item"]))
                    lines.append((sz["item_id"], l["item"], size, q, (byid.get(sz["item_id"]) or {}).get("unit", ""), "kit", l["kitkey"], l["key"]))
                elif q and not size:
                    raise ValueError("Slip %d: %s — choose the size." % (s["no"], l["item"]))
            elif l["ask"] == "one_of":
                ch = (form.get(f + "_o") or "").strip()
                if ch:
                    c = next((x for x in l["choices"] if x["name"] == ch), None)
                    if c is None:
                        raise ValueError("Slip %d: %s — that one is not on the list." % (s["no"], l["item"]))
                    lines.append((c["item_id"], ch, ch, 1, (byid.get(c["item_id"]) or {}).get("unit", ""), "kit", l["kitkey"], l["key"]))
            elif (f + "_a") in form:                                 # a tick kept as an amount (ml / m) by his default
                q = _num(form.get(f + "_a"))
                if q is not None and q < 0:
                    raise ValueError("Slip %d: %s — type a right number." % (s["no"], l["item"]))
                iid = l.get("item_id") or (r["item_id"] if r is not None else None)
                unit = (r["unit"] if r is not None else "") or (byid.get(iid) or {}).get("unit", "piece")
                if q:
                    lines.append((iid, l["item"], "", q, unit, "kit", l["kitkey"], l["key"]))
            else:
                if form.get(f + "_c"):
                    iid = l.get("item_id") or (r["item_id"] if r is not None else None)
                    q, unit = 1, (byid.get(iid) or {}).get("unit", "piece")
                    if r is not None and r["qty"] and r["unit"] == unit:
                        q = r["qty"]
                    lines.append((iid, l["item"], "", q, unit, "kit", l["kitkey"], l["key"]))
        for idx, pk in enumerate(pks, 1):
            for lk, r in (dflt.get(pk) or {}).items():
                if not lk.startswith("item:") or r["item_id"] not in byid:
                    continue
                key = "p%d_d%s" % (idx, lk[5:])
                q = _num(form.get(pre + key + "_q"))
                if q is not None and q < 0:
                    raise ValueError("Slip %d: %s — type a right number." % (s["no"], byid[r["item_id"]]["name"]))
                if q:
                    lines.append((r["item_id"], byid[r["item_id"]]["name"], "", q, r["unit"] or byid[r["item_id"]]["unit"], "default", pk + "|" + lk, key))
        for k in range(1, 4):
            sel = (form.get("%sa%d_i" % (pre, k)) or "").strip()
            q = _num(form.get("%sa%d_q" % (pre, k)))
            if not sel and q is None:
                continue
            if not sel.isdigit() or int(sel) not in byid:
                raise ValueError("Slip %d: choose the added item from the list." % s["no"])
            if q is None or q <= 0:
                raise ValueError("Slip %d: %s — type how many." % (s["no"], byid[int(sel)]["name"]))
            lines.append((int(sel), byid[int(sel)]["name"], "", q, byid[int(sel)]["unit"], "added", "", "a%d" % k))
        pairs = sum(gloves_pairs(db, g1) for g1, k in zip(s["grps"], pks) if k not in dflt)
        if pairs and gl is not None:
            lines.append((gl["id"], gl["name"], "", pairs, "pair", "gloves", "", "gloves"))
        old, oldl = saved_use(db, s["ref"])
        ok_ = lambda x: (x[0] or 0, norm(x[1]), x[2], "%.4f" % float(x[3]), x[5], x[7])    # noqa: E731
        if old is not None and sorted(ok_((u["item_id"], u["name"], u["size"], u["qty"], u["unit"], u["src"], u["kitkey"], u["lkey"])) for u in oldl) == sorted(ok_(x) for x in lines):
            continue
        if old is not None:
            db.execute("UPDATE proc_use_slip SET voided_at=?, voided_by=? WHERE id=?", (now, who, old["id"]))
            db.execute("UPDATE proc_use SET voided_at=? WHERE use_slip_id=?", (now, old["id"]))
        sid = db.execute("INSERT INTO proc_use_slip(slip_ref, slip_no, day, procs, grp, by_whom, at) VALUES(?,?,?,?,?,?,?)",
                         (s["ref"], s["no"], day, " + ".join(s["procs"])[:200], ",".join(s["grps"]), who, now)).lastrowid
        for (iid, name, size, q, unit, src, kk, lk) in lines:
            db.execute("INSERT INTO proc_use(use_slip_id, day, item_id, name, size, qty, unit, src, kitkey, lkey) VALUES(?,?,?,?,?,?,?,?,?,?)",
                       (sid, day, iid, _clean(name, 120), size, q, unit, src, kk, lk))
        n_slips += 1
        n_lines += len(lines)
    _audit(db, "proc_use_saved", {"day": day, "slips": n_slips, "lines": n_lines, "s1362": True})
    tail = (" A new slip %s has come — open the page again." % ", ".join(str(x) for x in newer)) if newer else ""
    if not n_slips:
        return "Nothing changed." + tail
    return "Saved — %d slip%s, %d item%s." % (n_slips, "" if n_slips == 1 else "s", n_lines, "" if n_lines == 1 else "s") + tail


S1362_MORNING_EN = """<style>
#s637 .sc{background:#fff;border:1px solid #dedede;border-radius:10px;padding:12px 16px;margin:0 0 10px}
#s637 .sc h3{margin:0;font-size:17px}#s637 .ln{display:flex;flex-wrap:wrap;gap:10px 22px;align-items:center;font-size:15px;margin-top:8px}
#s637 .ln label{display:inline-flex;gap:6px;align-items:center;margin:0;font-weight:normal}#s637 .ln input[type=checkbox]{width:auto;margin:0}
#s637 .ln input.q{width:58px;min-height:40px;text-align:center;font-weight:600}#s637 .ln select{min-height:40px}
#s637 .skip{background:#ececE6;border:1px dashed #bdbdb5;border-radius:10px;padding:10px 16px;margin:0 0 10px;color:#4a4a45}
#s637 .ok{color:#0e5a45}#s637 .muted{color:#4a4a45}#s637 .dl{background:#F6F6F3;border-radius:8px;padding:4px 10px}
</style>
<div id=s637>
{% if v.only %}<h2 style="margin-bottom:4px">Items used — slip {{v.only}}</h2><p style="margin:0 0 8px"><a href="{{v.back or url_for('s637_morning', day=v.day)}}">‹ Back</a></p>
{% else %}<h2 style="margin-bottom:4px">Procedures of {{dmy(v.day)}}</h2>{% endif %}
{% if not v.ok %}<p class=muted>The slip book could not be read just now. Open it again in a little while.</p>
{% else %}
<p class=muted style="margin-top:0">{% if not v.only %}{% if v.arrived %}Slips also in Docterz: <b>{{v.todo|length}}</b> · not in Docterz (not done): <b>{{v.skipped|length}}</b>. {% else %}Docterz's report has not come yet — every procedure slip is shown. {% endif %}{% endif %}
Each slip is filled in from Dr Manoj's default for its procedure (or, where none is set, from the last time). Change only what was different for this patient.</p>
{% if v.behind and not v.only %}<p style="margin:0 0 10px">Earlier days: {% for b in v.behind %}<a href="{{url_for('s637_morning', day=b.day)}}">{{dmy(b.day)[:5]}} ({{b.n}})</a>{{' · ' if not loop.last}}{% endfor %}</p>{% endif %}
<form method=post action="{{url_for('s637_save')}}"><input type=hidden name=day value="{{v.day}}">
{% if v.only %}<input type=hidden name=only value="{{v.only}}"><input type=hidden name=back value="{{v.back}}">{% endif %}
{% for s in v.todo %}{% set pre = 'u' ~ s.ref.split(':')[1] ~ '_' %}<input type=hidden name=refs value="{{s.ref}}"><div class=sc data-slip="{{s.no}}">
<div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px;align-items:baseline"><h3>Slip {{s.no}} · {{s.procs|join(' + ')}}</h3><span class=muted style="font-size:13px">{{s.name}}{% if s.last4 %} · ID …{{s.last4}}{% endif %}</span></div>
{% if s.saved %}<div class=ok style="font-size:13px">Saved — {{s.saved.by_whom}}, {{s.saved.at[11:16]}}</div>{% elif s.dset %}<div class=muted style="font-size:13px">Filled in from the default.</div>{% endif %}
{% if s.kit or s.dlines %}<div class=ln>{% for l in s.kit %}{% set f = pre ~ l.key %}
{% if l.proc and (loop.first or s.kit[loop.index0 - 1].proc != l.proc) %}<span style="flex-basis:100%;font-weight:600;font-size:13px">{{l.proc}}</span>{% endif %}
{% if l.ask == 'size_qty' and l.sizes %}<label>{{l.item}}<select name="{{f}}_s" aria-label="Size"><option value="">—</option>{% for z in l.sizes %}<option value="{{z.size}}"{{' selected' if z.size == l.size}}>{{z.size}}</option>{% endfor %}</select>×<input class=q name="{{f}}_q" value="{{l.qty}}" inputmode=decimal aria-label="How many"></label>
{% elif l.ask == 'one_of' %}<label>{{l.item}}<select name="{{f}}_o"><option value="">—</option>{% for c in l.choices %}<option value="{{c.name}}"{{' selected' if c.name == l.choice}}>{{c.name}}</option>{% endfor %}</select></label>
{% elif l.du %}<label>{{l.item}}<input class=q name="{{f}}_a" value="{{l.dq}}" inputmode=decimal aria-label="How much"> {{l.du}}</label>
{% else %}<label><input type=checkbox name="{{f}}_c" value=1{{' checked' if l.on}}> {{l.item}}</label>{% endif %}
{% endfor %}
{% for d in s.dlines %}{% if d.proc and (loop.first or s.dlines[loop.index0 - 1].proc != d.proc) %}<span style="flex-basis:100%;font-weight:600;font-size:13px">{{d.proc}}</span>{% endif %}<label class=dl>{{d.name}}<input class=q name="{{pre}}{{d.key}}_q" value="{{d.qty}}" inputmode=decimal aria-label="How much" placeholder="{{'0' if d.only else ''}}"> {{d.unit}}{% if d.only %} <span class=muted style="font-size:12px">(only when used)</span>{% endif %}</label>{% endfor %}
</div>{% else %}<div class=muted style="font-size:14px;margin-top:6px">No set items for this procedure.</div>{% endif %}
<details style="margin-top:6px"><summary style="font-size:14px;cursor:pointer">+ Add an item</summary><div class=ln>{% for k in range(1, 4) %}{% set a = s.added[k-1] if s.added|length >= k else none %}
<label><select name="{{pre}}a{{k}}_i"><option value="">—</option>{% for i in v.products %}<option value="{{i.id}}"{{' selected' if a and a.item_id == i.id}}>{{i.name}}</option>{% endfor %}</select>×<input class=q name="{{pre}}a{{k}}_q" value="{{plain(a.qty) if a else ''}}" inputmode=decimal aria-label="How many"></label>{% endfor %}</div></details>
{% if s.gloves %}<div class=muted style="font-size:13px;margin-top:6px">Gloves: {{plain(s.gloves)}} pair{{'' if s.gloves == 1 else 's'}} added by themselves (Dr Manoj's rule)</div>{% endif %}
</div>{% endfor %}
{% for s in v.skipped %}<div class=skip>Slip {{s.no}} · {{s.procs|join(' + ')}} — not in Docterz, so taken as not done. Nothing to do.</div>{% endfor %}
{% if not v.todo and not v.skipped %}<p class=muted>No procedure slip on this day.</p>{% endif %}
{% if v.todo %}<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px"><span class=muted style="font-size:13px">What you did not change is saved as it is. One Save.</span><button class=btn style="padding:12px 28px;font-size:16px">Save</button></div>{% endif %}
</form>{% endif %}
</div>"""
MORNING_TPL = "{% if v.s1362 %}" + S1362_MORNING_EN + "{% else %}" + MORNING_TPL + "{% endif %}"


S1362_PAGE_WORDS = (("Saamaan — slip", "Items used — slip"), ("<h2>Saamaan</h2>", "<h2>Items used</h2>"),
                    ("Yeh slip is din ke procedure slips mein nahi mili (ya Docterz mein nahi hai).", "This slip is not among the day's procedure slips (or it is not in Docterz)."),
                    ("‹ Wapas", "‹ Back"), ("Kal ke procedures", "Procedures"))
_s1362_morning_page_was = morning_page


def morning_page():                                                  # noqa: F811 -- S1362: the page's own words in English while ON
    resp = _s1362_morning_page_was()
    try:
        if isinstance(resp, str) and s1362_on(AR.get_db()):
            for a, b in S1362_PAGE_WORDS:
                resp = resp.replace(a, b)
    except Exception:                                                # noqa: BLE001
        pass
    return resp


_s1362_morning_save_was = morning_save


def morning_save():                                                  # noqa: F811 -- S1362: S637's and S1236's Save in English while ON
    db = AR.get_db()
    if not s1362_on(db):
        return _s1362_morning_save_was()
    gate = _staff_gate()
    if gate is not None:
        return gate
    only = request.form.get("only") or ""
    day = _day_arg(request.form.get("day"))
    back = _s1236_back(request.form.get("back"))
    try:
        msg = save_morning(db, day, request.form)
        db.commit()
        ok = True
    except ValueError as e:
        db.rollback()
        msg, ok = str(e) + " Nothing was saved.", False
    if only:
        flash(msg)
        if ok and back:
            return redirect(back)
        sid = "".join(x for x in (request.form.getlist("refs") or [""])[0].split(":")[-1:] if x.isdigit())
        return redirect(url_for("s637_morning", day=day, slip=sid or None, back=back or None))
    go = day
    if ok:
        try:
            od = open_days(db)
        except Exception:                                            # noqa: BLE001
            od = None
        if od and not any(x["day"] == day for x in od):
            go = od[0]["day"]
            msg += " This day is done. Now fill the procedures of %s (%d left)." % (_dmy(go)[:5], sum(x["n"] for x in od))
        elif od == []:
            msg += " This day is done — every day is filled."
    flash(msg)
    return redirect(url_for("s637_morning", day=go))


def s1362_desk_js():
    """S1236's desk script, its words in English while ON."""
    from flask import Response
    js = DESK_JS
    try:
        if s1362_on(AR.get_db()):
            js = js.replace("'Saamaan ✓'", "'Items ✓'").replace("a.textContent='Saamaan'", "a.textContent='Items'").replace("'Saamaan baaki '", "'Items to fill: '")
    except Exception:                                                # noqa: BLE001
        pass
    r = Response(js, mimetype="application/javascript")
    r.headers["Cache-Control"] = "no-cache"
    return r


# ---------------------------------------------------------------- 6 his command console
def s1362_console_lines(db):
    s1362_ensure(db)
    s1362_settle(db)
    out = []
    today = _today().isoformat()
    for o in s1362_open_orders(db):
        ls = s1362_order_lines(db, o)
        url = url_for("s1362_order", oid=o["id"])
        d = _dmy(o["day"])[:5]
        came, short = [l for l in ls if l["came"]], [l for l in ls if l["left"] > 0]
        if came and short:
            out.append({"level": "flag", "url": url, "text": "Procedure room SHORT — %s (order %s)" % (
                "; ".join("%s: %s of %s came" % (l["name"], _s1362_n(l["came"]), _s1362_n(l["want"])) for l in short[:3]), d)})
        elif (o["how"] or "made") not in DONE_HOW_S1362:
            out.append({"level": "flag", "url": url, "text": "Procedure room order %s made, not sent yet — %d item%s" % (d, len(ls), "" if len(ls) == 1 else "s")})
        else:
            out.append({"level": "info", "url": url, "text": "Procedure room order sent %s — %s, %d item%s, waiting" % (d, o["supplier"], len(ls), "" if len(ls) == 1 else "s")})
    for o in _s1362_rows(db, "SELECT * FROM proc_order WHERE closed_at LIKE ? AND closed_by='auto'", (today + "%",)):
        out.append({"level": "info", "url": url_for("s1362_order", oid=o["id"]), "text": "Procedure room order %s received in full" % _dmy(o["day"])[:5]})
    ws = waiting_papers(db)
    if ws:
        out.append({"level": "flag", "url": url_for("s1362_check", bid=ws[0]["id"]), "text": "Procedure room: %d scanned challan%s to check" % (len(ws), "" if len(ws) == 1 else "s")})
    nil, low = [], []
    for gr in s1362_stock(db):
        for r in gr["rows"]:
            if r["flag"] == 2:
                nil.append(r["name"])
            elif r["sub"] == "below your reorder level":
                low.append(r["name"])
    if nil:
        out.append({"level": "flag", "url": url_for("s1362_stock"), "text": "Procedure room stock nil — %s" % ", ".join(nil[:4]) + (" +%d" % (len(nil) - 4) if len(nil) > 4 else "")})
    if low:
        out.append({"level": "info", "url": url_for("s1362_stock"), "text": "Procedure room below reorder — %s" % ", ".join(low[:4]) + (" +%d" % (len(low) - 4) if len(low) > 4 else "")})
    fn = s1362_fill_count(db)
    if fn:
        out.append({"level": "flag", "url": url_for("s637_morning"), "text": "Procedure room: items still to fill on %d patient slip%s" % (fn, "" if fn == 1 else "s")})
    since = (_today() - datetime.timedelta(days=1)).isoformat()
    for s in _s1362_rows(db, "SELECT * FROM proc_slip WHERE supplier=? AND voided_at='' AND day>=? ORDER BY id", (RECV_SUPPLIER_S1362, since)):
        n = len(_s1362_rows(db, "SELECT id FROM proc_line WHERE slip_id=? AND voided_at=''", (s["id"],)))
        out.append({"level": "info", "url": url_for("s1362_stock"), "text": "Procedure room: received without a challan %s — %d item%s (%s)" % (
            _dmy(s["day"])[:5], n, "" if n == 1 else "s", s["note"][:60])})
    return out


def s1362_console():
    db = AR.get_db()
    if _role() != "owner":
        abort(403)
    try:
        return jsonify(ok=True, lines=s1362_console_lines(db))
    except Exception as ex:                                          # noqa: BLE001
        return jsonify(ok=False, error=repr(ex)[:200], lines=[])


# ---------------------------------------------------------------- the mount
_s1362_menu_was = menu_items


def menu_items(role):                                                # noqa: F811 -- S1362: Shavez reaches the stock page while ON
    out = _s1362_menu_was(role)
    try:
        if s1362_on(AR.get_db()):
            out = [(k, "Procedures — items used" if lab == "Kal ke procedures" else lab, u) for (k, lab, u) in out]
        if role == "manager" and s1362_on(AR.get_db()):
            out.append(("s1362_stock", "Procedure room stock", url_for("s1362_stock")))
    except Exception:                                                # noqa: BLE001
        pass
    return out


def _s1362_reg():
    try:
        sw = sys.modules.get("switches")
        if sw is not None and hasattr(sw, "register"):
            sw.register(SWITCH_S1362, "New procedure room pages", "Stock & procedure room",
                        "The stock page with orders to Yuvika, the challan check, your defaults per procedure on every slip, all in English; Shavez too.", "off")
    except Exception:                                                # noqa: BLE001
        pass


_s1362_init_was = init


def init(ar):                                                        # noqa: F811 -- S1362: the new doors; /procroom while ON
    v = _s1362_init_was(ar)
    app, vf = ar.app, ar.app.view_functions
    try:
        s1362_ensure_path(ar.DB_PATH) if hasattr(ar, "DB_PATH") else None
    except Exception as ex:                                          # noqa: BLE001
        print("procroom S1362 tables: %s" % ex, file=sys.stderr)
    if "s634_page" in vf and "s637_morning" in vf:
        old_page = vf["s634_page"]

        def s1362_page(*a, **k):
            try:
                if request.args.get("view") != "old" and s1362_on(ar.get_db()):
                    return s1362_stock_page()
            except Exception as ex:                                  # noqa: BLE001 -- any fault: the old page
                print("procroom S1362 page: %s" % ex, file=sys.stderr)
            return old_page(*a, **k)
        vf["s634_page"] = ar.owner_required(s1362_page)
        app.add_url_rule("/procroom/stock", "s1362_stock", ar.checker_required(s1362_stock_page))
        app.add_url_rule("/procroom/order/make", "s1362_make", ar.checker_required(s1362_make_post), methods=["POST"])
        app.add_url_rule("/procroom/order/<int:oid>", "s1362_order", ar.checker_required(s1362_order_view))
        app.add_url_rule("/procroom/order/mark", "s1362_mark", ar.checker_required(s1362_mark_post), methods=["POST"])
        app.add_url_rule("/procroom/order/close", "s1362_close", ar.checker_required(s1362_close_post), methods=["POST"])
        app.add_url_rule("/procroom/check/<int:bid>", "s1362_check", ar.checker_required(s1362_check))
        app.add_url_rule("/procroom/check/save", "s1362_check_save", ar.checker_required(s1362_check_save), methods=["POST"])
        app.add_url_rule("/procroom/received", "s1362_received", ar.checker_required(s1362_received_post), methods=["POST"])
        app.add_url_rule("/procroom/defaults", "s1362_defaults", ar.owner_required(s1362_defaults_page))
        app.add_url_rule("/procroom/defaults/save", "s1362_defaults_save", ar.owner_required(s1362_defaults_save), methods=["POST"])
        app.add_url_rule("/procroom/defaults/copy", "s1362_defaults_copy", ar.owner_required(s1362_defaults_copy), methods=["POST"])
        app.add_url_rule("/procroom/api/console", "s1362_console", ar.checker_required(s1362_console))
        if "s1236_js" in vf:
            vf["s1236_js"] = s1362_desk_js
    else:
        print("procroom S1362: the procedure room is not mounted -- left as before", file=sys.stderr)
    _s1362_reg()
    return v
