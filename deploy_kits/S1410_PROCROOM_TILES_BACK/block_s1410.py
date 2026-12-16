# ============================================================================================== S1410_PROCROOM_TILES_BACK
# S1410 (Scan App S713, 16-Dec-2026). The owner, 14:06 IST: the procedure room's top section "was showing me in a good way in tiles useful
# information, which it is not showing now"; his "build" 14:10. Cause: S1362 put ONE page for him and Shavez in the old page's place, and
# the tiles (money) were left out for both. One block, appended; nothing above it is edited.
#  1 His page (his login only): the same six tiles on top -- spent, revenue, procedures done, Fibrecast in stock, waiting, morning
#    screen -- and, under the stock, the financial year month by month, folded. Shavez's page: nothing added, no rupee on it.
#  2 The figures are page_model's own rules without the per-patient rows (the walk holds the two equal). Any fault: the page without tiles.
#  3 A challan whose rates have not come yet is said on the tile and in the month (it counts Rs 0 until Yuvika's month photo).
#  4 The old page's own month links and its Show button (?ym= / ?fy=) open the old page again, not this one.
K_S1410 = "S1410"


def s1410_model(db):
    """The tiles and the year, for this month. No per-patient row is read into it."""
    today = _today()
    this = today.strftime("%Y-%m")
    fy0 = fy_of(today)
    months = fy_months(fy0, this)
    items = item_rows(db)
    allrows = counted_rows(db)
    floor = morning_from(db)
    wp = _s1406_waiting_was(db)
    wph = [p for p in photo_rows(db, None) if not p["checked_at"] or _s1137_unsaved(db, p)]
    fs = fin_span(max(floor, months[0] + "-01"), min(today.isoformat(), _month_end(months[-1])))
    fsm = {}
    for s in (fs or []):
        fsm.setdefault(s["day"][:7], []).append(s)
    rows = []
    for mo in months:
        here = [d for d in allrows if d["mo"] == mo and d["place"] == "proc"]
        bought = sum(d["amt"] or 0 for d in here if d["amt"] is not None)
        x = {"ym": mo, "label": _mlabel(mo), "short": _mlabel(mo).split(" ")[0], "bought": bought, "nch": len({_slip_key(d) for d in here}),
             "norate": len({_slip_key(d) for d in here if d["amt"] is None}), "procs": None, "ili": None, "other": None, "less": None,
             "cast_n": 0, "ili_n": 0, "other_n": 0}
        if mo >= floor[:7] and fs is not None:
            its = [i for s in fsm.get(mo, []) for i in s["items"]]
            x["procs"] = len(its)
            x["cast_n"] = len([i for i in its if i["grp"] == "cast"])
            x["ili_n"] = len([i for i in its if i["grp"] == "ili"])
            x["other_n"] = len(its) - x["cast_n"] - x["ili_n"]
            x["ili"] = sum(i["fee"] for i in its if i["grp"] == "ili")
            x["other"] = sum(i["fee"] for i in its if i["grp"] != "ili")
            x["less"] = x["ili"] + x["other"] - bought
        rows.append(x)
    known = [x for x in rows if x["procs"] is not None]
    year = {"bought": sum(x["bought"] for x in rows)}
    for k in ("procs", "ili", "other", "less"):
        year[k] = sum(x[k] for x in known) if known else None
    byid = {i["id"]: i for i in items}
    fib = []
    for s in stock_view(db, items, allrows, use_rows(db)):
        it = byid.get(s["id"]) or {}
        nm = it.get("name") or ""
        if norm(nm).startswith("fibrecast") and it.get("state") == "active":
            fib.append({"size": re.sub(r"(?i)^\s*fibre\s*cast(\s+bandage)?\s*", "", nm).strip() or nm, "red": bool(s["order"]), "counted": s["count"] is not None,
                        "word": ("%s roll%s" % (_plain(s["stock"]), "" if s["stock"] == 1 else "s")) if s["stock"] is not None else "—"})
    od = open_days(db)
    if od is None:
        mo_n, mo_w = None, "the slip book could not be read"
    else:
        mo_n = sum(x["n"] for x in od)
        mo_w = "nothing to fill" if not mo_n else (("patient slips of %s to fill" % _dmy(od[0]["day"])[:5]) if len(od) == 1 else
                                                   ("patient slips of %d days to fill" % len(od)))
    if not morning_on(db):
        mo_w += " · off for the staff"
    ww = " · ".join((["%d dealer challan%s" % (len(wp), "" if len(wp) == 1 else "s")] if wp else []) +
                    (["%d photo%s" % (len(wph), "" if len(wph) == 1 else "s")] if wph else [])) or "nothing waiting"
    return {"ym": this, "fy": fy0, "months": rows, "year": year, "cur": rows[-1], "book_ok": fs is not None, "floor": floor, "fib": fib,
            "fib_counted": any(f["counted"] for f in fib), "wait_n": len(wp) + len(wph), "wait_words": ww, "mo": {"n": mo_n, "words": mo_w}}


def s1410_tiles():
    """For the page: the model for the owner, None for anyone else or on any fault."""
    try:
        return s1410_model(AR.get_db()) if _role() == "owner" else None
    except Exception as ex:                                          # noqa: BLE001 -- the page opens without its tiles
        print("procroom S1410 tiles: %s" % ex, file=sys.stderr)
        return None


S1410_TOP = """{% set m = s1410_tiles() if s1410_tiles is defined else none %}{% if m %}
<style>
#s1410t{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:0 0 14px}
#s1410t a{display:flex;flex-direction:column;gap:4px;padding:14px 16px;border-radius:12px;text-decoration:none;color:#1f2733;border:1px solid #e3e6ea;background:#fff;min-height:44px}
#s1410t a:hover{border-color:#1d5fa8}#s1410t .tl{font-size:13px;font-weight:600;color:#4a5361;text-transform:uppercase}
#s1410t .tb{font-size:26px;font-weight:700}#s1410t .ts{font-size:13px;color:#4a5361}#s1410t .red{color:#b42318}
#s1410y{background:#fff;border:1px solid #E2E2DC;border-radius:14px;margin-top:12px}#s1410y>summary{cursor:pointer;font-size:17px;font-weight:700;padding:14px}
#s1410y .in{padding:0 14px 14px;overflow-x:auto}#s1410y table{min-width:640px}#s1410y tr.yr td{font-weight:700;border-top:2px solid #c9ced6}
</style>
{% set mlink = url_for('s634_page', view='old', ym=m.ym) ~ '#m' ~ m.ym %}
<nav id=s1410t aria-label="At a glance">
<a href="{{mlink}}" data-t=spent style="background:#eef4fb;border-color:#c8d9ee"><span class=tl>Spent this month</span><span class=tb>{{s1410_rs(m.cur.bought)}}</span><span class=ts>{{m.cur.nch}} dealer challan{{'' if m.cur.nch == 1 else 's'}} counted{% if m.cur.norate %} · rates still to come on {{m.cur.norate}}{% endif %}</span></a>
<a href="{{mlink}}" data-t=rev style="background:#eefaf2;border-color:#c5e8d0"><span class=tl>Procedure revenue</span>{% if m.cur.procs is not none %}<span class=tb>{{s1410_rs(m.cur.ili + m.cur.other)}}</span><span class=ts>ILI {{s1410_rs(m.cur.ili)}} · others {{s1410_rs(m.cur.other)}}</span>{% else %}<span class=tb>—</span><span class=ts>{{'the slip book could not be read' if not m.book_ok else 'not counted yet'}}</span>{% endif %}</a>
<a href="{{mlink}}" data-t=done><span class=tl>Procedures done</span><span class=tb>{{m.cur.procs if m.cur.procs is not none else '—'}}</span><span class=ts>{{m.cur.cast_n}} casts / slabs · {{m.cur.ili_n}} ILI · {{m.cur.other_n}} other</span></a>
<a href="#s1362form" data-t=fib style="background:#fff7f2;border-color:#f5cdb5"><span class=tl style="color:#9a3412">Fibrecast in stock today</span>
<span style="display:grid;grid-template-columns:auto auto;gap:2px 12px;font-size:16px;align-items:baseline">{% for f in m.fib %}<span>{{f.size}}</span><span style="text-align:right;font-weight:700" class="{{'red' if f.red}}" data-fib="{{f.size}}">{{f.word}}</span>{% endfor %}</span>
<span class=ts style="color:#9a3412">{% if not m.fib_counted %}after your first count · {% endif %}a size under its reorder level turns red</span></a>
<a href="{{url_for('s1362_check', bid=waiting[0].id, order=guess or None) if waiting else url_for('s634_page', view='old') ~ '#s831start'}}" data-t=wait style="background:#fffbeb;border-color:#f3e0a6"><span class=tl style="color:#92400e">Waiting for you</span><span class=tb>{{m.wait_n}}</span><span class=ts style="color:#92400e">{{m.wait_words}}</span></a>
<a href="{{url_for('s637_morning')}}" data-t=morning><span class=tl>Morning screen</span><span class=tb>{{m.mo.n if m.mo.n is not none else '—'}}</span><span class=ts>{{m.mo.words}}</span></a>
</nav>{% endif %}
"""
S1410_YEAR = """{% if m %}<details id=s1410y><summary>Expenses and revenue — financial year {{m.fy}}-{{'%02d' % ((m.fy + 1) % 100)}}</summary><div class=in>
<table><tr><th>Month</th><th class=n>Bought ₹</th><th class=n>Procedures</th><th class=n>ILI revenue ₹</th><th class=n>Other procedures ₹</th><th class=n>Revenue less bought ₹</th></tr>
{% for x in m.months|reverse %}<tr data-ym="{{x.ym}}"><td><a class=lk href="{{url_for('s634_page', view='old', ym=x.ym)}}#m{{x.ym}}">{{x.short}} ›</a>{% if x.norate %}<div class=sub>rates still to come on {{x.norate}} challan{{'' if x.norate == 1 else 's'}}</div>{% endif %}</td><td class=n>{{s1410_n(x.bought)}}</td><td class=n>{{x.procs if x.procs is not none else '—'}}</td><td class=n>{{s1410_n(x.ili)}}</td><td class=n>{{s1410_n(x.other)}}</td><td class=n>{{s1410_n(x.less)}}</td></tr>{% endfor %}
<tr class=yr id=s1410yr><td>Year so far</td><td class=n>{{s1410_n(m.year.bought)}}</td><td class=n>{{m.year.procs if m.year.procs is not none else '—'}}</td><td class=n>{{s1410_n(m.year.ili)}}</td><td class=n>{{s1410_n(m.year.other)}}</td><td class=n>{{s1410_n(m.year.less)}}</td></tr></table>
<p class=s style="margin:8px 0 0">Procedures and revenue are counted from {{s1410_dmy(m.floor)}}, when the morning screen began. Open a month to see what was bought and each procedure done.</p></div></details>{% endif %}
"""
_S1410_A = """<div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px">
{% if fill_n %}"""
_S1410_B = """<div class=wrap style="margin-top:12px"><div class=l>
{% if orders %}"""
if S1362_STOCK_TPL.count(_S1410_A) == 1 and S1362_STOCK_TPL.count(_S1410_B) == 1:
    S1362_STOCK_TPL = S1362_STOCK_TPL.replace(_S1410_A, S1410_TOP + _S1410_A).replace(_S1410_B, S1410_YEAR + _S1410_B)

_s1410_init_was = init


def init(ar):                                                        # noqa: F811 -- S1410: the tiles' words; ?ym= / ?fy= = the old page
    v = _s1410_init_was(ar)
    try:
        ar.app.jinja_env.globals.update(s1410_tiles=s1410_tiles, s1410_rs=rs, s1410_n=_n, s1410_dmy=_dmy)
        vf = ar.app.view_functions
        if "s1362_stock" in vf and "s634_page" in vf and not getattr(ar, "_s1410_page", False):
            was, old = vf["s634_page"], ar.owner_required(page_view)

            def s1410_page(*a, **k):
                if request.args.get("ym") or request.args.get("fy"):
                    return old(*a, **k)                              # the old page's own links: a month, a financial year
                return was(*a, **k)
            vf["s634_page"], ar._s1410_page = s1410_page, True
    except Exception as ex:                                          # noqa: BLE001
        print("procroom S1410: not mounted -- %s" % ex, file=sys.stderr)
    return v
