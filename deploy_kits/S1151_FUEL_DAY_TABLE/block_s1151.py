# ====================================================================================================== S1151_FUEL_DAY_TABLE
# The owner's word 05:22 IST 07-Dec-2026 ("I need to see scooty bike genset fuel and odometer in one single table") and his 'ok' 05:46 on
# mock-up v1 (https://claude.ai/artifact/FoSxh5mQJrAT9bbgzzJvTy, the Main artboard = the specification). On HIS Vehicles page, at the top,
# under the page's own Month: one row a day from 01-12-2026 (or the month's first day) to today --
#   Scooty: petrol (Rs, a slip link) . km (the tracker mail; it arrives next day)
#   Bike:   petrol (Rs, a slip link) . the morning meter . km (this reading less the one before it)
#   Genset: diesel litres . Rs (a slip link) . tank before -> after
#   Entered by (every name on that day's entries)
# a day with a reading missing (the bike's meter not noted, the scooty's tracker mail not come -- before today) shaded amber; then the
# month's totals and the cost per km / per litre. READ ONLY: rm_vfuel . rm_vreading . rm_fuel, voided rows left out; nothing written.
# The cars stay on their own pages. No genset hour meter (his word 06-Dec, S638). Owner only -- Shavez's and reception's pages unchanged.
# The page's template is RE-BOUND at load (one counted anchor; absent -> the page as before) -- no walked byte replaced (F-2038).
K9 = "S1151"
S1151_ANCHOR = '{% if not rows %}<div class="note amber">The vehicles are not set up yet'
S1151_PLACE = '{% if s1151_table is defined %}{{ s1151_table(ym) }}{% endif %}\n'


def _s1151_d(s):
    try:
        return datetime.date.fromisoformat(s[:10])
    except (TypeError, ValueError):
        return None


def s1151_model(db, ym):
    """The table's rows and totals for one month (read only)."""
    start, end = _ym_bounds(ym)
    start = max(start, VEH_FROM)
    today = _today()
    stop = min(end, (today + datetime.timedelta(days=1)).isoformat())          # today included
    two = _two(db)
    sc = next((v for v in two if v["km_source"] == "tracker"), None)
    bk = next((v for v in two if v["km_source"] == "meter"), None)
    g0 = genset(db)

    def vf(v):
        out = {}
        if v is None:
            return out
        for f in db.execute("SELECT * FROM rm_vfuel WHERE vehicle_id=? AND voided_at='' AND day>=? AND day<? ORDER BY day, id",
                            (v["id"], start, stop)).fetchall():
            out.setdefault(f["day"], []).append(f)
        return out

    sc_f, bk_f = vf(sc), vf(bk)
    tr, first = {}, None
    if sc is not None:
        tr = {r["day"]: r for r in db.execute("SELECT * FROM rm_vreading WHERE vehicle_id=? AND source='tracker' AND voided_at='' "
                                              "AND day>=? AND day<?", (sc["id"], start, stop)).fetchall()}
        first = db.execute("SELECT MIN(day) FROM rm_vreading WHERE vehicle_id=? AND source='tracker' AND voided_at=''", (sc["id"],)).fetchone()[0]
    mt, prev = {}, None
    if bk is not None:
        for r in db.execute("SELECT * FROM rm_vreading WHERE vehicle_id=? AND source='meter' AND voided_at='' AND meter IS NOT NULL "
                            "AND day>=? AND day<? ORDER BY day, id", (bk["id"], start, stop)).fetchall():
            mt[r["day"]] = r
        p = db.execute("SELECT meter FROM rm_vreading WHERE vehicle_id=? AND source='meter' AND voided_at='' AND meter IS NOT NULL "
                       "AND day<? ORDER BY day DESC, id DESC LIMIT 1", (bk["id"], start)).fetchone()
        prev = float(p[0]) if p is not None else None
    gf = {}
    if g0 is not None:
        for r in reversed(fuel_rows(db, g0["id"], start, stop)):
            gf.setdefault(r["day"], []).append(r)
    rows = []
    tot = {"sc_rs": 0.0, "sc_km": 0.0, "bk_rs": 0.0, "bk_km": 0.0, "g_l": 0.0, "g_rs": 0.0, "g_n": 0}
    d = _s1151_d(start)
    while d is not None and d.isoformat() < stop:
        k = d.isoformat()
        past = d < today
        r = {"day": k, "dname": "%s %s" % (d.strftime("%a"), d.strftime("%d-%m")), "sc_fuel": sc_f.get(k, []), "bk_fuel": bk_f.get(k, []),
             "g_fuel": gf.get(k, []), "sc_km": "—", "sc_flag": False, "bk_meter": "—", "bk_km": "—", "bk_flag": False}
        t = tr.get(k)
        if t is not None and t["km"] is not None:
            r["sc_km"] = "%g" % t["km"]
            tot["sc_km"] += float(t["km"])
        elif sc is not None and first and k >= first and past:
            r["sc_flag"] = True
        m = mt.get(k)
        if m is not None:
            r["bk_meter"] = format(int(round(float(m["meter"]))), ",")
            if prev is not None and float(m["meter"]) >= prev:
                km = float(m["meter"]) - prev
                r["bk_km"] = "%g" % km
                tot["bk_km"] += km
            prev = float(m["meter"])
        elif bk is not None and past:
            r["bk_flag"] = True
        for f in r["sc_fuel"]:
            tot["sc_rs"] += float(f["rupees"])
        for f in r["bk_fuel"]:
            tot["bk_rs"] += float(f["rupees"])
        for f in r["g_fuel"]:
            tot["g_l"] += float(f["litres"])
            tot["g_rs"] += float(f["rupees"])
            tot["g_n"] += 1
        r["g_tank"] = "; ".join("%s → %s" % (tank_word(f["tank_before"]), tank_word(f["tank_after"])) for f in r["g_fuel"]) or "—"
        names = [f["by_whom"] for f in r["sc_fuel"] + r["bk_fuel"] + r["g_fuel"]] + ([m["by_whom"]] if m is not None else [])
        seen = []
        for n in names:
            if n and n not in seen:
                seen.append(n)
        r["by"] = ", ".join(seen)
        r["amber"] = r["sc_flag"] or r["bk_flag"]
        rows.append(r)
        d += datetime.timedelta(days=1)
    per = {"sc": (tot["sc_rs"] / tot["sc_km"]) if tot["sc_km"] else None, "bk": (tot["bk_rs"] / tot["bk_km"]) if tot["bk_km"] else None,
           "g": (tot["g_rs"] / tot["g_l"]) if tot["g_l"] else None}
    cur = ym == today.strftime("%Y-%m")
    return {"rows": rows, "tot": tot, "per": per, "label": ("%s so far" % _ym_word(ym).split(" ")[0]) if cur else ("%s total" % _ym_word(ym)),
            "has": {"sc": sc is not None, "bk": bk is not None, "g": g0 is not None}}


S1151_TPL = """<section id=s1151 style="margin:0 0 14px"><div class=gh><h3>Fuel &amp; readings — {{ymw(ym)}}</h3><span class=sub>one row a day</span></div>
<p class=sub style="margin:0 16px 8px">One row a day, from 01-12-2026. Scooty km from the tracker mail (it arrives next day) · bike from the morning meter · genset tank before → after.</p>
<div class=scroll style="overflow-x:auto"><table style="border-collapse:collapse;width:100%;font-size:14px">
<tr style="background:#EEF1F7;color:#1f3864;font-size:12px;text-transform:uppercase;letter-spacing:.04em"><th rowspan=2 style="text-align:left;vertical-align:bottom">Date</th>
<th colspan=2 style="text-align:center;border-left:2px solid #C9D2E3">Scooty</th><th colspan=3 style="text-align:center;border-left:2px solid #C9D2E3">Bike</th>
<th colspan=3 style="text-align:center;border-left:2px solid #C9D2E3">Genset</th><th rowspan=2 style="text-align:left;vertical-align:bottom;border-left:2px solid #C9D2E3">Entered by</th></tr>
<tr style="background:#EEF1F7;color:#4A4A45;font-size:12px"><th style="text-align:right;border-left:2px solid #C9D2E3">Petrol</th><th style="text-align:right">Km</th>
<th style="text-align:right;border-left:2px solid #C9D2E3">Petrol</th><th style="text-align:right">Meter</th><th style="text-align:right">Km</th>
<th style="text-align:right;border-left:2px solid #C9D2E3">Diesel</th><th style="text-align:right">Rs</th><th style="text-align:right">Tank</th></tr>
{% for r in m.rows %}<tr{% if r.amber %} style="background:#FFF4E5"{% endif %}><td style="white-space:nowrap">{{r.dname}}</td>
<td style="text-align:right;border-left:2px solid #EEF1F7;white-space:nowrap">{% for f in r.sc_fuel %}<div>{{rs(f.rupees)}}{% if f.slip_file %} · <a href="{{url_for('s1120_slip', fid=f.id)}}" target=_blank>slip</a>{% endif %}</div>{% else %}—{% endfor %}</td>
<td style="text-align:right{% if r.sc_flag %};color:#8a4b00{% endif %}">{{'no mail' if r.sc_flag else r.sc_km}}</td>
<td style="text-align:right;border-left:2px solid #EEF1F7;white-space:nowrap">{% for f in r.bk_fuel %}<div>{{rs(f.rupees)}}{% if f.slip_file %} · <a href="{{url_for('s1120_slip', fid=f.id)}}" target=_blank>slip</a>{% endif %}</div>{% else %}—{% endfor %}</td>
<td style="text-align:right{% if r.bk_flag %};color:#8a4b00{% endif %}">{{'not noted' if r.bk_flag else r.bk_meter}}</td><td style="text-align:right">{{r.bk_km}}</td>
<td style="text-align:right;border-left:2px solid #EEF1F7;white-space:nowrap">{% for f in r.g_fuel %}<div>{{'%g' % f.litres}} L</div>{% else %}—{% endfor %}</td>
<td style="text-align:right;white-space:nowrap">{% for f in r.g_fuel %}<div>{{rs(f.rupees)}}{% if f.slip_file %} · <a href="{{url_for('s1072_slip', fid=f.id)}}" target=_blank>slip</a>{% endif %}</div>{% else %}—{% endfor %}</td>
<td style="text-align:right;white-space:nowrap">{{r.g_tank}}</td><td style="border-left:2px solid #EEF1F7">{{r.by}}</td></tr>
{% else %}<tr><td colspan=10 class=muted>Nothing for this month yet.</td></tr>{% endfor %}
<tr style="background:#F4F6FA;font-weight:700;border-top:2px solid #1f3864"><td>{{m.label}}</td><td style="text-align:right;border-left:2px solid #EEF1F7">{{rs(m.tot.sc_rs)}}</td><td style="text-align:right">{{km(m.tot.sc_km)}}</td>
<td style="text-align:right;border-left:2px solid #EEF1F7">{{rs(m.tot.bk_rs)}}</td><td style="text-align:right">—</td><td style="text-align:right">{{km(m.tot.bk_km)}}</td>
<td style="text-align:right;border-left:2px solid #EEF1F7">{{'%g' % m.tot.g_l}} L</td><td style="text-align:right">{{rs(m.tot.g_rs)}}</td><td style="text-align:right">{{m.tot.g_n}} refill{{'' if m.tot.g_n == 1 else 's'}}</td><td style="border-left:2px solid #EEF1F7"></td></tr>
<tr style="color:#4A4A45;font-size:13px"><td>Per unit</td><td colspan=2 style="border-left:2px solid #EEF1F7">{{rpk(m.per.sc)}}</td><td colspan=3 style="border-left:2px solid #EEF1F7">{{rpk(m.per.bk)}}</td>
<td colspan=3 style="border-left:2px solid #EEF1F7">{{('Rs %.0f per litre' % m.per.g) if m.per.g else '—'}}</td><td style="border-left:2px solid #EEF1F7"></td></tr>
</table></div>
<p class=sub style="margin:6px 16px 0"><span style="display:inline-block;width:12px;height:12px;background:#FFF4E5;border:1px solid #E8C99A;vertical-align:-1px"></span> a day with a reading missing · a “slip” link beside an amount opens its slip · the cars (Wagon R, Vento, Carnival) stay on their own pages</p></section>
"""


def s1151_table(ym):
    """The table as page markup -- the owner only; '' for anyone else or on any fault (the page then shows as before)."""
    try:
        if not _owner():
            return Markup("")
        db = AR.get_db()
        return Markup(render_template_string(S1151_TPL, m=s1151_model(db, ym), ym=ym, **_vctx_s1151()))
    except Exception as ex:                                          # noqa: BLE001
        print("S1151 table: %s" % ex, file=sys.stderr)
        return Markup("")


S1151_PLACED = VEH_TPL.count(S1151_ANCHOR) == 1
if S1151_PLACED:
    VEH_TPL = VEH_TPL.replace(S1151_ANCHOR, S1151_PLACE + S1151_ANCHOR)
_vctx_s1151 = _vctx


def _vctx():
    c = _vctx_s1151()
    c["s1151_table"] = s1151_table
    return c
# ==================================================================================================== S1151 end


