# ====================================================================================================== S1120_VEHICLES_CORE
# V1 of S624_VEHICLES_RENEWALS_PLAN (his word "final" 10:52 IST 06-Dec-2026 on mock-up v2: Vehicles list + one vehicle's page).
# Five vehicles as machine records (Scooty, Bike, Wagon R, VW Vento, Kia Carnival -- the Nile out); everything counts from
# 01-12-2026, nothing earlier filled in. Km per vehicle from its own source: the scooty's tracker mail (the door is V3), the
# bike's morning meter (the staff screen is V2), a car's odometer noted at a refuel (optional). Fuel apart from repairs (as the
# genset's diesel); a service or repair is an ordinary R&M job with the vehicle as its machine. The papers (RC, insurance, PUC)
# are READ from the Renewals list (renewal_item, renewals_one's own rows -- Done and the scan link are V4); the battery is READ
# from the Batteries page (battery_place + battery_fit through batteries.place_view -- one record, shown in both places).
# New tables only (rm_vehicle, rm_vreading, rm_vfuel); nothing of the R&M section's own changes meaning -- its trades and places lists
# stay as they are (a vehicle's job: trade 'Machines & equipment', the vehicle its machine, place 'Vehicle').
K5 = "S1120"
VEH_FROM = "2026-12-01"
VEH_KEY = "rm.vehicles_s1120"
VEH_DDL = (
    "CREATE TABLE IF NOT EXISTS rm_vehicle(id INTEGER PRIMARY KEY, vkey TEXT NOT NULL UNIQUE, name TEXT NOT NULL, model TEXT NOT NULL DEFAULT '', "
    "last4 TEXT NOT NULL DEFAULT '', wheels TEXT NOT NULL DEFAULT 'car', km_source TEXT NOT NULL DEFAULT 'odometer', tracker_dev TEXT NOT NULL DEFAULT '', "
    "for_whom TEXT NOT NULL DEFAULT 'clinic', battery_place_id INTEGER, asset_id INTEGER, asset_created_at TEXT NOT NULL DEFAULT '', "
    "words TEXT NOT NULL DEFAULT '', sort INTEGER NOT NULL DEFAULT 0, active INTEGER NOT NULL DEFAULT 1, made_by TEXT, made_at TEXT)",
    "CREATE TABLE IF NOT EXISTS rm_vreading(id INTEGER PRIMARY KEY, vehicle_id INTEGER NOT NULL, day TEXT NOT NULL, meter REAL, km REAL, "
    "source TEXT NOT NULL, by_whom TEXT, by_role TEXT, at TEXT, voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '')",
    "CREATE UNIQUE INDEX IF NOT EXISTS rm_vreading_live ON rm_vreading(vehicle_id, day, source) WHERE voided_at=''",
    "CREATE TABLE IF NOT EXISTS rm_vfuel(id INTEGER PRIMARY KEY, vehicle_id INTEGER NOT NULL, day TEXT NOT NULL, rupees REAL NOT NULL, litres REAL, "
    "odometer REAL, slip_file TEXT NOT NULL DEFAULT '', by_whom TEXT, by_role TEXT, at TEXT, voided_at TEXT NOT NULL DEFAULT '', "
    "voided_by TEXT NOT NULL DEFAULT '')",
)
TABLES = TABLES + ("rm_vehicle", "rm_vreading", "rm_vfuel")
# (key, name, model, wheels, km source, for whom, the words that name it on the Renewals list, its battery place: seed key or name, sort)
VEHICLES = (
    ("scooty", "Scooty", "Honda Aviator", "two", "tracker", "clinic", r"\b(scooty|scooter|aviator)\b", "vehicles.scooty", 1),
    ("bike", "Bike", "TVS Star City", "two", "meter", "clinic", r"\b(bike|tvs|star city)\b", "Bike", 2),
    ("wagonr", "Wagon R", "", "car", "odometer", "mk", r"\bwagon\s*-?\s*r\b", "vehicles.wagon_r", 3),
    ("vento", "VW Vento", "", "car", "odometer", "mk", r"\bvento\b", "vehicles.vento", 4),
    ("carnival", "Kia Carnival", "", "car", "odometer", "mk", r"\b(carnival|kia)\b", "vehicles.carnival", 5),
)
PAPER_KINDS = (("rc", "RC", r"\b(rc|registration)\b"), ("ins", "Insurance", r"\binsurance\b"), ("puc", "PUC certificate", r"\b(puc|pollution)\b"))
KM_WORD = {"tracker": "the tracker mail", "meter": "the morning meter", "odometer": "the odometer at refuels"}
_ensure_s1059 = ensure


def ensure(db):
    """S1059's tables, then the vehicles' own (additive, idempotent)."""
    _ensure_s1059(db)
    for d in VEH_DDL:
        try:
            db.execute(d)
        except sqlite3.OperationalError as ex:
            if "already exists" not in str(ex).lower():
                raise
    db.commit()


def vtitle(v):
    return v["name"] + ((" — " + v["model"]) if v["model"] else "") + ((" …" + v["last4"]) if v["last4"] else "")


def vehicles(db, owner):
    """The five, in their order. Shavez (a manager): the two-wheelers only -- the cars are Dr Manoj's own."""
    try:
        rows = db.execute("SELECT * FROM rm_vehicle WHERE active=1 ORDER BY sort, id").fetchall()
    except sqlite3.Error:
        return []
    return [v for v in rows if owner or (v["for_whom"] or "") != "mk"]


def vehicle_by_key(db, vkey, owner):
    return next((v for v in vehicles(db, owner) if v["vkey"] == vkey), None)


def vmachine(db, v):
    return machine(db, v["asset_id"], v["asset_created_at"]) if v["asset_id"] else None


def _ym_bounds(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    a = datetime.date(y, m, 1)
    b = datetime.date(y + (m == 12), 1 if m == 12 else m + 1, 1)
    return a.isoformat(), b.isoformat()


def _ym_list():
    t = _today().strftime("%Y-%m")
    out, ym = [], VEH_FROM[:7]
    while ym <= t:
        out.append(ym)
        ym = (datetime.date(int(ym[:4]), int(ym[5:7]), 28) + datetime.timedelta(days=4)).strftime("%Y-%m")
    return out or [VEH_FROM[:7]]


def _pick_ym(v):
    ys = _ym_list()
    return v if v in ys else ys[-1]


def vfuel_rows(db, vid, start="", end="9999"):
    return db.execute("SELECT * FROM rm_vfuel WHERE vehicle_id=? AND voided_at='' AND day>=? AND day<? ORDER BY day, id",
                      (vid, max(start, VEH_FROM), end)).fetchall()


def _points(db, v):
    """The vehicle's odometer points [(day, reading)] by its own source: the bike's meter readings, or a car's odometer at refuels."""
    if v["km_source"] == "meter":
        rows = db.execute("SELECT day, meter FROM rm_vreading WHERE vehicle_id=? AND source='meter' AND voided_at='' AND meter IS NOT NULL "
                          "AND day>=? ORDER BY day, id", (v["id"], VEH_FROM)).fetchall()
    else:
        rows = db.execute("SELECT day, odometer FROM rm_vfuel WHERE vehicle_id=? AND voided_at='' AND odometer IS NOT NULL AND day>=? "
                          "ORDER BY day, id", (v["id"], VEH_FROM)).fetchall()
    return [(r[0], float(r[1])) for r in rows]


def km_of(db, v, start, end):
    """(km, note). Tracker: the day's km summed. Meter / odometer: the last reading in the period less the last one before it (or the
    period's first); none where nothing was noted; a reading that goes DOWN gives no km and a quiet word -- never a guess."""
    if v["km_source"] == "tracker":
        r = db.execute("SELECT COALESCE(SUM(km),0), COUNT(*) FROM rm_vreading WHERE vehicle_id=? AND source='tracker' AND voided_at='' "
                       "AND day>=? AND day<?", (v["id"], max(start, VEH_FROM), end)).fetchone()
        return (float(r[0]) if r[1] else None), ("" if r[1] else "no tracker mail yet")
    pts = _points(db, v)
    inside = [p for p in pts if start <= p[0] < end]
    if not inside:
        return None, ("no meter reading yet" if v["km_source"] == "meter" else "no odometer noted at a refuel")
    before = [p for p in pts if p[0] < start]
    base = before[-1][1] if before else inside[0][1]
    km = inside[-1][1] - base
    if km < 0 or any(b[1] < a[1] for a, b in zip(pts, pts[1:])):
        return None, "a reading is lower than the one before it -- check the entries"
    return km, ""


def _paper_rows(db, v):
    """The vehicle's papers on the Renewals list (open rows naming it), by kind: [(key, word, rows)]. Read only (V4 links them)."""
    try:
        items = db.execute("SELECT * FROM renewal_item WHERE closed=0 ORDER BY expires_on, id").fetchall()
    except sqlite3.Error:
        return [(k, w, []) for k, w, _r in PAPER_KINDS]
    mine = [r for r in items if re.search(v["words"] or r"(?!)", (r["what"] or "") + " " + (r["note"] or ""), re.I)]
    return [(k, w, [r for r in mine if re.search(rx, r["what"] or "", re.I)]) for k, w, rx in PAPER_KINDS]


def _paper_state(r):
    try:
        d = (datetime.date.fromisoformat(r["expires_on"][:10]) - _today()).days
    except (TypeError, ValueError):
        return None, "none"
    rem = int(r["remind_days"] or 45)
    return d, ("red" if d < 0 else ("amber" if d <= rem else "ok"))


def papers(db, v):
    out = []
    for k, w, rows in _paper_rows(db, v):
        if rows:
            r = rows[0]
            d, st = _paper_state(r)
            out.append({"key": k, "word": w, "row": r, "till": r["expires_on"], "days": d, "state": st, "more": len(rows) - 1})
        else:
            out.append({"key": k, "word": w, "row": None, "till": None, "days": None, "state": "none", "more": 0})
    return out


def battery(db, v):
    """The Batteries page's own view of the vehicle's place (batteries.place_view) -- read only. None when it cannot be read."""
    bm = sys.modules.get("batteries")
    if bm is None or not hasattr(bm, "place_view") or not v["battery_place_id"]:
        return None
    try:
        p = db.execute("SELECT * FROM battery_place WHERE id=? AND active=1", (v["battery_place_id"],)).fetchone()
        if p is None:
            return None
        pv = bm.place_view(db, dict(p))
        cur = pv.get("cur") or {}
        till = pv.get("till")
        return {"pid": p["id"], "battery": pv.get("battery") or "—", "fitted": pv.get("fitted"), "till": till,
                "months": cur.get("warranty_months"), "supplier": (cur.get("supplier") or p["supplier"] or ""),
                "in_warranty": bool(till and till >= _today()), "badge": (pv.get("badge") or ("", ""))[0], "recorded": bool(cur)}
    except Exception as ex:                                          # noqa: BLE001
        print("S1120 battery: %s" % ex, file=sys.stderr)
        return None


def vjobs(db, v, owner):
    a = vmachine(db, v)
    if a is None:
        return [], []
    jl = [x for x in jobs(db, owner) if x["j"]["asset_id"] == a["id"] and (x["j"]["asset_created_at"] or "") == (a["created_at"] or "")]
    return jl, upkeep(db, owner, jl)


def vsummary(db, v, ym, owner):
    start, end = _ym_bounds(ym)
    fl = vfuel_rows(db, v["id"], start, end)
    fuel = sum(float(r["rupees"]) for r in fl)
    km, knote = km_of(db, v, start, end)
    jl, up = vjobs(db, v, owner)
    t = _today()
    fy = datetime.date(t.year if t.month >= 4 else t.year - 1, 4, 1).isoformat()
    svc = [x for x in jl if x["j"]["repeat_months"] or "service" in (x["title"] or "").lower()]
    return {"v": v, "title": vtitle(v), "km": km, "knote": knote, "fuel": fuel, "fuel_n": len(fl),
            "rpk": (fuel / km) if (km and fuel) else None, "jobs": jl, "up": (up[0] if up else None),
            "month_jobs": sum(x["spend"] for x in jl if start <= (x["j"]["work_date"] or "") < end),
            "year_jobs": sum(x["spend"] for x in jl if (x["j"]["work_date"] or "") >= fy),
            "last_service": max((x["j"]["work_date"] or "" for x in svc), default=""),
            "entered": {"tracker": "tracker km · staff fuel", "meter": "staff, morning meter", "odometer": "you, at refuels"}.get(v["km_source"], ""),
            "machine": vmachine(db, v)}


def _rpk(x):
    return ("Rs %.2f" % x) if x is not None else "—"


VEH_TPL = CSS + """<div id=rm1059>
<p style="margin:0 0 2px"><a href="{{url_for('s1059_rm')}}">‹ Repair &amp; Maintenance</a></p>
<h2 style="margin:0 0 4px">Repair &amp; maintenance — Vehicles</h2>
<p class=muted style="margin:0 0 10px">One place for the vehicles: running, fuel, service and repairs{% if is_owner %}, the three papers (RC, insurance, PUC) and the battery{% endif %}. Everything counts from <b>01-12-2026</b>; nothing earlier is filled in.</p>
""" + FLASH + """
<form class=filters method=get><span>Month:</span><select name=ym onchange="this.form.submit()">{% for y in yms %}<option value="{{y}}"{{' selected' if y==ym}}>{{ymw(y)}}</option>{% endfor %}</select></form>
{% if not rows %}<div class="note amber">The vehicles are not set up yet (their first entries come with the installer).</div>{% endif %}
<div class=two style="grid-template-columns:repeat(auto-fit,minmax(340px,1fr))">
{% for s in rows %}<div class=box style="margin:0"><div style="display:flex;justify-content:space-between;gap:8px;align-items:baseline"><b style="font-size:16px">{{s.title}}</b><a class=btn href="{{url_for('s1120_vehicle', vkey=s.v.vkey)}}">Open →</a></div>
<div style="font-size:14px;margin-top:6px">{{ymw(ym)}}: {% if s.v.km_source != 'odometer' %}<b>{{km(s.km)}}</b> ({{kmw[s.v.km_source]}}){% if s.knote %} <span class=sub>— {{s.knote}}</span>{% endif %} · fuel <b>{{rs(s.fuel)}}</b>{% else %}fuel <b>{{rs(s.fuel)}}</b> (you enter) · <b>{{km(s.km)}}</b> between refuels, where you wrote the odometer{% endif %} · <b>{{rpk(s.rpk)}}/km</b></div>
<div style="font-size:14px;margin-top:4px">Service: last {{dmy(s.last_service) or '—'}} · next <b>{{dmy(s.up.due) if s.up else '—'}}</b> · repairs this year {{rs(s.year_jobs)}}</div>
{% if is_owner %}<div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:6px">{% for p in s.papers %}<span class="bdg {{ {'ok':'ok','amber':'amber','red':'amber','none':'none'}[p.state] }}"{% if p.state=='red' %} style="background:#FDE8E1;color:#8F2D0E"{% endif %}>{{p.word if p.key!='puc' else 'PUC'}} · {{dmy(p.till) or 'not on the list'}}</span>{% endfor %}</div>
<div class=sub style="margin-top:4px">Battery: {% if s.bat and s.bat.recorded %}{{s.bat.battery}} · fitted {{dmy(s.bat.fitted.isoformat()) if s.bat.fitted else '—'}}{% if s.bat.months %} · warranty {{s.bat.months}} months{% endif %}{% if s.bat.supplier %} · {{s.bat.supplier}}{% endif %}{% elif s.bat %}not recorded yet on the Batteries page{% else %}—{% endif %}</div>{% endif %}
</div>{% endfor %}
{% if is_owner and cars %}<div class=box style="margin:0;border-style:dashed"><b>Add for a car (yours only)</b>
<form class=job method=post action="{{url_for('s1120_add')}}" enctype=multipart/form-data style="margin-top:8px">
<label>Car<select name=vkey>{% for c in cars %}<option value="{{c.vkey}}">{{c.name}}</option>{% endfor %}</select></label>
<label>What<select name=what><option value=fuel>Fuel</option><option value=service>Service</option><option value=repair>Repair</option></select></label>
<label>Date<input type=date name=day value="{{today}}" min="{{vfrom}}" max="{{today}}" required></label>
<label>Rs<input name=rupees inputmode=decimal placeholder="Rs" required></label>
<label>Odometer (optional)<input name=odometer inputmode=numeric placeholder="skip if not noted"></label>
<label>Fuel slip (optional)<input type=file name=slip accept="image/*,application/pdf"></label>
<div class=full><button class=btn style="background:#0B5F5F;color:#fff">Save</button> <span class=sub>A service or repair opens its job card, where its bill (scanned on the desk) is joined. Chips: green valid · amber inside its reminder time · red expired · grey no paper yet.</span></div></form></div>{% endif %}
</div>
<section style="margin-top:16px"><div class=gh><h3>{{ymw(ym)}} — side by side</h3><span class=sub>fuel apart from repairs (as the genset's diesel)</span></div><div class=scroll>
<table><tr><th>Vehicle</th><th>Km</th><th>Fuel</th><th>Rs/km</th><th>Service &amp; repairs</th><th>Entered by</th></tr>
{% for s in rows %}<tr><td><a href="{{url_for('s1120_vehicle', vkey=s.v.vkey)}}">{{s.v.name}}</a></td><td>{{km(s.km)}}</td><td>{{rs(s.fuel)}}</td><td>{{rpk(s.rpk)}}</td><td>{{rs(s.month_jobs)}}</td><td>{{s.entered}}</td></tr>{% endfor %}</table></div></section>
<p class=sub>A repair is an ordinary R&amp;M job with the vehicle as its machine.{% if not is_owner %} The cars are Dr Manoj's own and are not shown here.{% endif %}</p>
</div>"""

VONE_TPL = CSS + STATE + """<div id=rm1059>
<p style="margin:0 0 2px"><a href="{{url_for('s1120_vehicles', ym=ym)}}">‹ Vehicles</a></p>
<h2 style="margin:0 0 4px">{{s.title}}</h2>
<p class=muted style="margin:0 0 10px">Km from {{kmw[v.km_source]}}{% if v.km_source=='meter' %} (any time of the day; a day may be skipped — when a tracker is fitted, its mail takes over){% elif v.km_source=='odometer' %}, when noted{% endif %}. From 01-12-2026.</p>
""" + FLASH + """
<form class=filters method=get><span>Month:</span><select name=ym onchange="this.form.submit()">{% for y in yms %}<option value="{{y}}"{{' selected' if y==ym}}>{{ymw(y)}}</option>{% endfor %}</select></form>
{% if is_owner %}<div class=two style="grid-template-columns:1fr 1fr">
<div class=box><b>Papers</b>
<table style="margin-top:6px"><tr><th>Paper</th><th>Valid till</th><th>Scan</th><th></th></tr>
{% for p in s.papers %}<tr{% if p.state=='amber' %} style="background:#FFF4E5"{% elif p.state=='red' %} style="background:#FDE8E1"{% endif %}><td>{{p.word}}</td>
<td>{% if p.till %}{{dmy(p.till)}}{% if p.days is not none %} · {{p.days}} day{{'' if p.days in (1,-1) else 's'}}{% if p.days < 0 %} ago{% endif %}{% endif %}{% if p.more %}<div class=sub>{{p.more}} more row{{'' if p.more==1 else 's'}} on the list name it</div>{% endif %}{% else %}<span class=sub>not on the Renewals list</span>{% endif %}</td>
<td class=sub>not on file yet</td><td><a href="{{url_for('renewals')}}">Renewals ›</a></td></tr>{% endfor %}</table>
<div class=sub style="margin-top:6px">The dates are the Renewals list's own rows. Its “Done ✓” and the paper's scan come with the next step.</div></div>
<div class=box><b>Battery</b>{% if s.bat and s.bat.recorded %}
<div style="font-size:14px;margin-top:6px">{{s.bat.battery}} · fitted <b>{{dmy(s.bat.fitted.isoformat()) if s.bat.fitted else '—'}}</b>{% if s.bat.months %} · warranty <b>{{s.bat.months}} months</b>{% if s.bat.till %} (to {{dmy(s.bat.till.isoformat())[3:]}}){% endif %}{% endif %}</div>
{% if s.bat.supplier %}<div style="font-size:14px">From {{s.bat.supplier}}</div>{% endif %}
<div style="font-size:14px">Status: <b style="color:{{'#1f6b3a' if s.bat.in_warranty else '#4A4A45'}}">{{'in warranty' if s.bat.in_warranty else (s.bat.badge or 'recorded')}}</b></div>
{% elif s.bat %}<div class=sub style="margin-top:6px">No battery recorded yet for this place.</div>{% else %}<div class=sub style="margin-top:6px">—</div>{% endif %}
{% if s.bat %}<div class=sub style="margin-top:6px">Read from the <a href="{{url_for('s571_place', pid=s.bat.pid)}}">Batteries page</a> — one record, shown in both places; a new battery is fitted there as today.</div>{% endif %}</div>
</div>{% endif %}
<section><div class=gh><h3>Running &amp; fuel — {{ymw(ym)}}</h3><span class=sub>from 01-12-2026</span></div>
<div class=tot style="padding:0 16px"><div><b>{{km(s.km)}}</b>Km this month</div><div><b>{{rs(s.fuel)}}</b>Fuel · {{s.fuel_n}} fill{{'' if s.fuel_n==1 else 's'}}</div><div><b>{{rpk(s.rpk)}}</b>Rs per km</div><div><b>{{dmy(last_word) or '—'}}</b>{{last_label}}</div></div>
{% if s.knote %}<p class=sub style="margin:0 16px 8px">{{s.knote}}</p>{% endif %}
<div class=scroll><table><tr><th>Date</th><th>{{col_km}}</th><th>Fuel</th><th>By</th><th>Check</th><th></th></tr>
{% for d in days %}<tr><td>{{dmy(d.day)[:5]}}</td><td>{{d.km}}</td><td>{% for f in d.fuel %}<div>{{rs(f.rupees)}}{% if f.litres %} · {{'%g' % f.litres}} L{% endif %}{% if f.slip_file %} · <a href="{{url_for('s1120_slip', fid=f.id)}}" target=_blank>slip</a>{% endif %}</div>{% else %}—{% endfor %}</td>
<td>{{d.by}}</td><td style="color:#8a4b00">{{d.check}}</td><td>{% if is_owner %}{% for f in d.fuel %}<form method=post action="{{url_for('s1120_void', fid=f.id)}}" style="margin:0" onsubmit="return confirm('Void this fuel entry? It is kept on record, out of every total.')"><button class="btn" style="font-size:12px;padding:2px 8px">void</button></form>{% endfor %}{% endif %}</td></tr>
{% else %}<tr><td colspan=6 class=muted>Nothing entered for this month yet.</td></tr>{% endfor %}</table></div>
<p class=sub style="margin:8px 16px">{% if v.km_source=='tracker' %}Km come from the tracker mail your Apps Script reads (its door is the next step); a day with no tracker mail is a quiet amber word, never an alarm.{% elif v.km_source=='meter' %}The bike's km come from the meter staff write each morning (their phone screen is the next step).{% else %}A car's km come from the odometer you note at a refuel; none where skipped.{% endif %}</p></section>
<section><div class=gh><h3>Service &amp; repairs</h3>{% if s.machine %}<a class=sub href="{{url_for('asset_view', aid=s.machine.id)}}">its machine page ›</a>{% endif %}</div><div class=scroll>
<table><tr><th>Date</th><th>What</th><th>Amount</th><th>State</th></tr>
{% for x in s.jobs %}<tr><td>{{dmy(x.j.work_date) or '—'}}</td><td><a href="{{url_for('s1059_job', jid=x.j.id)}}">{{x.title}}</a>{% for l, b in x.papers %} · {{b.stamp_no or ('#%d' % b.id)}}{% endfor %}</td><td>{{rs(x.spend)}}</td><td>{{state(x)}}</td></tr>
{% else %}<tr><td colspan=4 class=muted>No service or repair recorded from 01-12-2026 yet.</td></tr>{% endfor %}</table></div>
<p style="margin:8px 16px;font-size:14px">Next service: <b>{{dmy(s.up.due) if s.up else '—'}}</b> — one item on Renewals, every 6 months; a service entered here moves the date by itself.</p></section>
</div>"""


def _vctx():
    c = _ctx()
    c.update(km=lambda x: ("%s km" % format(int(round(x)), ",")) if x is not None else "—", rpk=_rpk, ymw=_ym_word, kmw=KM_WORD,
             vfrom=VEH_FROM)
    return c


def page_vehicles():
    db = AR.get_db()
    owner = _owner()
    ym = _pick_ym(request.args.get("ym") or "")
    rows = []
    for v in vehicles(db, owner):
        s = vsummary(db, v, ym, owner)
        if owner:
            s.update(papers=papers(db, v), bat=battery(db, v))
        rows.append(s)
    return AR.page(VEH_TPL, rows=rows, ym=ym, yms=_ym_list(), cars=[v for v in vehicles(db, owner) if v["wheels"] == "car"] if owner else [],
                   **_vctx())


def _day_rows(db, v, ym):
    start, end = _ym_bounds(ym)
    start = max(start, VEH_FROM)
    stop = min(end, _today().isoformat())
    fuel = {}
    for f in vfuel_rows(db, v["id"], start, end):
        fuel.setdefault(f["day"], []).append(f)
    out = []
    if v["km_source"] == "tracker":
        tr = {r["day"]: r for r in db.execute("SELECT * FROM rm_vreading WHERE vehicle_id=? AND source='tracker' AND voided_at='' AND day>=? AND day<?",
                                              (v["id"], start, end)).fetchall()}
        first = db.execute("SELECT MIN(day) FROM rm_vreading WHERE vehicle_id=? AND source='tracker' AND voided_at=''", (v["id"],)).fetchone()[0]
        d = datetime.date.fromisoformat(start)
        while d.isoformat() < stop:
            k = d.isoformat()
            t = tr.get(k)
            if t is not None or k in fuel or (first and k >= first):
                out.append({"day": k, "km": ("%g" % t["km"]) if t is not None else "—", "fuel": fuel.get(k, []),
                            "by": ", ".join(sorted({f["by_whom"] or "" for f in fuel.get(k, [])})),
                            "check": "" if (t is not None or not first or k < first) else "no tracker mail that day"})
            d += datetime.timedelta(days=1)
        return out
    rd = {}
    if v["km_source"] == "meter":
        for r in db.execute("SELECT * FROM rm_vreading WHERE vehicle_id=? AND source='meter' AND voided_at='' AND day>=? AND day<?",
                            (v["id"], start, end)).fetchall():
            rd[r["day"]] = r
    for k in sorted(set(rd) | set(fuel)):
        fl = fuel.get(k, [])
        if v["km_source"] == "meter":
            kmv = ("%g" % rd[k]["meter"]) if k in rd and rd[k]["meter"] is not None else "—"
            by = ", ".join(sorted({x for x in [rd[k]["by_whom"] if k in rd else ""] + [f["by_whom"] or "" for f in fl] if x}))
        else:
            odo = [f["odometer"] for f in fl if f["odometer"] is not None]
            kmv = ("odometer %g" % odo[-1]) if odo else "—"
            by = ", ".join(sorted({f["by_whom"] or "" for f in fl if f["by_whom"]}))
        out.append({"day": k, "km": kmv, "fuel": fl, "by": by, "check": ""})
    return out


def page_vehicle(vkey):
    db = AR.get_db()
    owner = _owner()
    v = vehicle_by_key(db, vkey, owner)
    if v is None:
        abort(404)
    ym = _pick_ym(request.args.get("ym") or "")
    s = vsummary(db, v, ym, owner)
    if owner:
        s.update(papers=papers(db, v), bat=battery(db, v))
    if v["km_source"] == "tracker":
        lw = db.execute("SELECT MAX(day) FROM rm_vreading WHERE vehicle_id=? AND source='tracker' AND voided_at=''", (v["id"],)).fetchone()[0]
        ll, ck = "Last tracker mail", "Km (tracker)"
    elif v["km_source"] == "meter":
        lw = db.execute("SELECT MAX(day) FROM rm_vreading WHERE vehicle_id=? AND source='meter' AND voided_at=''", (v["id"],)).fetchone()[0]
        ll, ck = "Last meter reading", "Meter (morning)"
    else:
        pts = _points(db, v)
        lw = pts[-1][0] if pts else ""
        ll, ck = "Last odometer noted", "Odometer"
    return AR.page(VONE_TPL, v=v, s=s, ym=ym, yms=_ym_list(), days=_day_rows(db, v, ym), last_word=lw or "", last_label=ll, col_km=ck,
                   **_vctx())


def _num_or_none(v, what):
    s = str(v or "").strip()
    if not s:
        return None
    x = _amount(s)
    if x is None or x <= 0:
        raise Refused("The %s must be a number above 0." % what)
    return x


def post_vadd():
    """'Add for a car' (the owner only): Fuel -> a fuel row (rupees, an optional odometer and slip); Service / Repair -> an ordinary R&M
    job with the car as its machine (a service repeats every 6 months and moves the Renewals item; the job card takes its bill)."""
    db = AR.get_db()
    f = request.form
    back = url_for("s1120_vehicles")
    try:
        v = vehicle_by_key(db, f.get("vkey") or "", True)
        if v is None or v["wheels"] != "car":
            raise Refused("Choose one of the cars.")
        what = f.get("what") or ""
        if what not in ("fuel", "service", "repair"):
            raise Refused("Choose Fuel, Service or Repair.")
        day = iso(f.get("day"))
        if not day:
            raise Refused("Type the date.")
        if day > _today().isoformat():
            raise Refused("A date ahead of today cannot be taken.")
        if day < VEH_FROM:
            raise Refused("Entries start on 01-12-2026 — nothing earlier is filled in.")
        rup = _num_or_none(f.get("rupees"), "amount")
        if rup is None:
            raise Refused("Type the amount in Rs.")
        odo = _num_or_none(f.get("odometer"), "odometer")
        if what == "fuel":
            if odo is not None:
                for d0, o0 in _points(db, v):
                    if (d0 <= day and o0 > odo) or (d0 > day and o0 < odo):
                        raise Refused("The odometer %g does not fit the one noted on %s (%g)." % (odo, dmy(d0), o0))
            slip = _save_slip(request.files.get("slip"), FUEL_WORDS["en"])
            fid = db.execute("INSERT INTO rm_vfuel(vehicle_id, day, rupees, odometer, slip_file, by_whom, by_role, at) VALUES(?,?,?,?,?,?,?,?)",
                             (v["id"], day, rup, odo, slip, _who() or "?", _role(), _now())).lastrowid
            _audit(db, None, "vfuel_added", {"fuel": fid, "vehicle": v["vkey"], "day": day, "rupees": rup, "odometer": odo, "slip": bool(slip)})
            db.commit()
            flash("Saved — %s fuel %s on %s%s." % (v["name"], rs(rup), dmy(day), (", odometer %g" % odo) if odo is not None else ""))
            return redirect(url_for("s1120_vehicle", vkey=v["vkey"], ym=day[:7]))
        a = vmachine(db, v)
        if a is None:
            raise Refused("%s has no machine record yet." % v["name"])
        prev = None
        if what == "service":
            again = {r[0] for r in db.execute("SELECT again_of FROM rm_job WHERE voided_at='' AND again_of IS NOT NULL")}
            r = db.execute("SELECT id FROM rm_job WHERE voided_at='' AND asset_id=? AND asset_created_at=? AND repeat_months IS NOT NULL "
                           "AND work_date IS NOT NULL ORDER BY work_date DESC, id DESC", (a["id"], a["created_at"] or "")).fetchall()
            prev = next((x[0] for x in r if x[0] not in again), None)
        fields = {"title": "%s %s" % (v["name"], what), "trade": "machine", "place": "Vehicle", "work_date": day, "asset_id": a["id"],
                  "asset_created_at": a["created_at"] or "", "for_whom": v["for_whom"] or "mk", "final_amount": rup,
                  "repeat_months": 6 if what == "service" else None, "note": ("odometer %g" % odo) if odo is not None else ""}
        jid = make_job(db, fields, True, again_of=prev)
        sync_safe(db)
        db.commit()
        _state(db)
        flash("Job %s made — %s %s, %s. Join its bill here when it is scanned." % (job_no(jid), v["name"], what, rs(rup)))
        return redirect(url_for("s1059_job", jid=jid))
    except Refused as e:
        db.rollback()
        flash(str(e))
        return redirect(back)


def vfuel_slip(fid):
    import os as _os
    from flask import send_file
    db = AR.get_db()
    r = db.execute("SELECT f.*, v.for_whom FROM rm_vfuel f JOIN rm_vehicle v ON v.id=f.vehicle_id WHERE f.id=?", (fid,)).fetchone()
    if r is None or not r["slip_file"] or ".." in r["slip_file"] or (not _owner() and (r["for_whom"] or "") == "mk"):
        abort(404)
    p = _os.path.join(AR.UPLOAD_DIR, r["slip_file"])
    if not _os.path.isfile(p):
        abort(404)
    return send_file(p)


def vfuel_void(fid):
    db = AR.get_db()
    r = db.execute("SELECT f.*, v.vkey FROM rm_vfuel f JOIN rm_vehicle v ON v.id=f.vehicle_id WHERE f.id=? AND f.voided_at=''", (fid,)).fetchone()
    if r is None:
        abort(404)
    db.execute("UPDATE rm_vfuel SET voided_at=?, voided_by=? WHERE id=? AND voided_at=''", (_now(), _who() or "owner", fid))
    _audit(db, None, "vfuel_voided", {"fuel": fid})
    db.commit()
    flash("Fuel entry of %s voided (kept on record)." % dmy(r["day"]))
    return redirect(url_for("s1120_vehicle", vkey=r["vkey"], ym=r["day"][:7]))


# ---------------------------------------------------------------------------------------------- the first entries (data step)
def _last4_of(db, words):
    """The vehicle's last four from its own Renewals rows (renewals_one masks a registration to '…NNNN'): one value, or ''."""
    try:
        rows = db.execute("SELECT what FROM renewal_item").fetchall()
    except sqlite3.Error:
        return ""
    got = {m for r in rows if re.search(words, r[0] or "", re.I) for m in re.findall(r"…\s*(\d{4})\b", r[0] or "")}
    return got.pop() if len(got) == 1 else ""


def _battery_place(db, key):
    try:
        if key.startswith("vehicles."):
            r = db.execute("SELECT id FROM battery_place WHERE seed_key=? AND active=1", (key,)).fetchall()
        else:
            r = db.execute("SELECT id FROM battery_place WHERE grp='vehicles' AND name=? AND active=1", (key,)).fetchall()
    except sqlite3.Error:
        return None
    return r[0][0] if len(r) == 1 else None


def seed_vehicles(db_path, dry=False):
    """Once per vehicle (idempotent; done-key rm.vehicles_s1120): each of the five gets a machine record (category Other -- never
    'Vehicle', which would make the Batteries page add a second place) and its rm_vehicle row: its battery place, its last four from its
    own Renewals rows. Cars on the Personal entity, hidden from staff; the two-wheelers on the clinic's. Returns one line."""
    ar = AR
    if ar is None:
        return "vehicles NOT set up: the scan app is not loaded -- nothing written"
    import os
    if os.path.realpath(ar.DB_PATH) != os.path.realpath(db_path):
        return "vehicles NOT set up: the app's database is not %s -- nothing written" % db_path
    db0 = sqlite3.connect(db_path, timeout=20)
    try:
        ensure(db0)
    finally:
        db0.close()
    u = None
    with ar.app.test_request_context("/rm/vehicles/first"):
        adb = ar.get_db()
        u = adb.execute("SELECT * FROM users WHERE role='owner' AND active=1 ORDER BY id LIMIT 1").fetchone()
        if u is None:
            return "vehicles NOT set up: no owner login on this database -- nothing written"
        g.user = {"id": u["id"], "username": u["username"], "role": "owner", "display_name": "S1120 first entries (his word 10:52 06-Dec)"}
        made, have, bats, l4s = [], [], 0, 0
        try:
            adb.execute("BEGIN IMMEDIATE")
            for (k, name, model, wheels, ks, fw, words, bkey, srt) in VEHICLES:
                if adb.execute("SELECT 1 FROM rm_vehicle WHERE vkey=?", (k,)).fetchone():
                    have.append(name)
                    continue
                l4 = _last4_of(adb, words)
                bp = _battery_place(adb, bkey)
                bats += 1 if bp else 0
                l4s += 1 if l4 else 0
                made.append(name)
                if dry:
                    continue
                ent_name = "Personal" if fw == "mk" else "Dr Manoj Clinic"
                ent = adb.execute("SELECT id FROM entities WHERE name=?", (ent_name,)).fetchone()
                loc = ar.entity_default_location_id(ent_name)
                if loc is None:
                    raise Refused("no location on this database")
                aname = name + ((" — " + model) if model else "") + ((" …" + l4) if l4 else "")
                aid = adb.execute("INSERT INTO assets(name, location_id, category, status, contract_type, notes, hidden, created_by, entity_id, kind) "
                                  "VALUES(?,?,'Other','Active','None',?,?,?,?,'Asset')",
                                  (aname, loc, "A vehicle -- its R&M page: Repair & maintenance > Vehicles. Made by S1120 (his word 10:52 06-Dec-2026).",
                                   1 if fw == "mk" else 0, u["id"], ent[0] if ent else None)).lastrowid
                ac = adb.execute("SELECT created_at FROM assets WHERE id=?", (aid,)).fetchone()[0] or ""
                adb.execute("INSERT INTO rm_vehicle(vkey, name, model, last4, wheels, km_source, tracker_dev, for_whom, battery_place_id, asset_id, "
                            "asset_created_at, words, sort, made_by, made_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                            (k, name, model, l4, wheels, ks, l4 if ks == "tracker" else "", fw, bp, aid, ac, words, srt, "S1120", _now()))
                _audit(adb, None, "vehicle_made", {"vehicle": k, "asset": aid, "battery_place": bp, "last4": bool(l4)})
            if not dry and made:
                adb.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (VEH_KEY, "%s %d made" % (_now(), len(made))))
            if dry:
                adb.rollback()
            else:
                adb.commit()
        except Exception as ex:                                      # noqa: BLE001
            adb.rollback()
            return "vehicles NOT set up: %s -- nothing written" % (str(ex)[:160] or type(ex).__name__)
        bits = []
        for v in vehicles(adb, True):
            n = sum(1 for p in papers(adb, v) if p["row"] is not None)
            bits.append("%s %d/3" % (v["name"], n))
        return "vehicles: %s%d made%s . already there %d . battery places linked %d . last four found %d%s" % (
            "DRY (nothing written) " if dry else "", len(made), (" (" + ", ".join(made) + ")") if made else "", len(have), bats, l4s,
            (" . papers on Renewals: " + ", ".join(bits)) if bits else "")


# ---------------------------------------------------------------------------------------------- the mount
_init_s1059 = init


def init(ar):
    """S1059's mount, then the vehicles' pages (only when S1059 mounted)."""
    v = _init_s1059(ar)
    if not MOUNTED:
        return v
    app, cr = ar.app, ar.checker_required
    try:
        app.add_url_rule("/rm/vehicles", "s1120_vehicles", cr(_gate(page_vehicles)))
        app.add_url_rule("/rm/vehicles/add", "s1120_add", cr(_gate(_owner_only(post_vadd))), methods=["POST"])
        app.add_url_rule("/rm/vehicles/fuel/slip/<int:fid>", "s1120_slip", cr(_gate(vfuel_slip)))
        app.add_url_rule("/rm/vehicles/fuel/<int:fid>/void", "s1120_void", cr(_gate(_owner_only(vfuel_void))), methods=["POST"])
        app.add_url_rule("/rm/vehicles/<vkey>", "s1120_vehicle", cr(_gate(page_vehicle)))
    except Exception as ex:                                          # noqa: BLE001
        print("S1120 vehicles NOT mounted: %s" % ex, file=sys.stderr)
    return v
# ==================================================================================================== S1120 end


