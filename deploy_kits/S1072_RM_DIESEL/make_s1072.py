#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1072.py -- S1072_RM_DIESEL: exact, counted edits on the FROM bytes -> the TO files.

    python3 -B make_s1072.py <from dir (the live assetapp)> <to dir>

FROM pins: rm.py 0ec209e5 (S1068) . asset_machine.py 7dbd5e0c . sorting_desk.py 22c8c3d0 (S1059). A miss stops the build.
His word 10:51 IST 02-Dec: "leave diesel to me and shavez for now" -- the refill screen is his and Shavez's; no reception door.
"""
import hashlib
import os
import sys

FROM, TO = sys.argv[1], sys.argv[2]
PINS = {"rm.py": "0ec209e5", "asset_machine.py": "7dbd5e0c", "sorting_desk.py": "22c8c3d0"}


def load(n):
    raw = open(os.path.join(FROM, n), "rb").read()
    if hashlib.md5(raw).hexdigest()[:8] != PINS[n]:
        sys.exit("STOP: %s is %s, not its FROM pin %s" % (n, hashlib.md5(raw).hexdigest()[:8], PINS[n]))
    return raw.decode("utf-8")


def edit(s, old, new, name):
    c = s.count(old)
    if c != 1:
        sys.exit("STOP: %s: %r found %d times" % (name, old[:70], c))
    return s.replace(old, new)


# ============================================================================================ sorting_desk.py: the two switches' states
sd = load("sorting_desk.py")
sd = edit(sd, '            ("rm.on", "Repair & maintenance for Shavez"),                               # S1059 (absent = OFF)\n',
          '            ("rm.on", "Repair & maintenance for Shavez"),                               # S1059 (absent = OFF)\n'
          '            ("rm.diesel_on", "Genset diesel for Shavez"),                               # S1072 (absent = OFF)\n', "sd SWITCHES")
sd = edit(sd, '            "bar.goto": (_setting(db, "bar.goto", "off") or "").strip().lower() == "on"}             # S838\n',
          '            "bar.goto": (_setting(db, "bar.goto", "off") or "").strip().lower() == "on",             # S838\n'
          '            "rm.on": (_setting(db, "rm.on", "off") or "").strip().lower() == "on",                   # S1072: S1059 never listed it (F)\n'
          '            "rm.diesel_on": (_setting(db, "rm.diesel_on", "off") or "").strip().lower() == "on"}     # S1072\n', "sd switch_states")

# ============================================================================================ asset_machine.py: one hook for R&M's folds
am = load("asset_machine.py")
am = edit(am, '    return Markup(top), Markup(folds)\n',
          '    return Markup(top), Markup(folds) + _s1072_folds(a)                # S1072: R&M\'s Service & repairs + Fuel folds (rm.py)\n', "am sections")
am = edit(am, '\nif __name__ == "__main__":\n', '''

# ---------------------------------------------------------------------------------------------- S1072_RM_DIESEL
def _s1072_folds(a):
    """rm.py's folds for this machine page (Service & repairs, and Fuel for the genset); '' without rm.py or on any error."""
    try:
        m = sys.modules.get("rm")
        if m is not None and getattr(m, "MOUNTED", False) and hasattr(m, "machine_folds"):
            return Markup(m.machine_folds(a))
    except Exception as ex:                                          # noqa: BLE001
        print("S1072 folds: %s" % ex, file=sys.stderr)
    return Markup("")


if __name__ == "__main__":
''', "am helper")

# ============================================================================================ rm.py
rm = load("rm.py")
rm = edit(rm, 'K2 = "S1068"', 'K3 = "S1072"                  # S1072_RM_DIESEL: the genset diesel log (fuel -- never a repair)\nK2 = "S1068"', "rm K3")
rm = edit(rm, '''    "CREATE UNIQUE INDEX IF NOT EXISTS rm_renewal_live ON rm_renewal(job_id) WHERE voided_at=''",
)
TABLES = ("rm_job", "rm_job_paper", "rm_person", "rm_contact", "rm_msg", "rm_audit", "rm_renewal")''', '''    "CREATE UNIQUE INDEX IF NOT EXISTS rm_renewal_live ON rm_renewal(job_id) WHERE voided_at=''",
    # S1072: a diesel refill of a machine (the genset): fuel, NEVER a repair -- its own table, counted apart
    "CREATE TABLE IF NOT EXISTS rm_fuel(id INTEGER PRIMARY KEY, asset_id INTEGER NOT NULL, asset_created_at TEXT NOT NULL DEFAULT '', "
    "day TEXT NOT NULL, litres REAL NOT NULL, rupees REAL NOT NULL, tank_before INTEGER, tank_after INTEGER, source TEXT NOT NULL DEFAULT '', "
    "slip_file TEXT NOT NULL DEFAULT '', by_whom TEXT, by_role TEXT, at TEXT, voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '')",
)
TABLES = ("rm_job", "rm_job_paper", "rm_person", "rm_contact", "rm_msg", "rm_audit", "rm_renewal", "rm_fuel")''', "rm DDL")

FUEL = r'''

# ---------------------------------------------------------------------------------------------- S1072: the genset diesel log
DIESEL_SWITCH = "rm.diesel_on"
GENSET_KEY = "rm.genset_asset"
TANKS = (("0", "Khali"), ("25", "¼"), ("50", "½"), ("75", "¾"), ("100", "Full"))
TANK_WORD = {0: "Khali", 25: "¼", 50: "½", 75: "¾", 100: "Full"}
SOURCES = (("pump", "Petrol pump — jerry can"), ("drum", "Drum (ghar se)"), ("tanker", "Tanker / home delivery"))
SOURCE_WORD = dict(SOURCES)
SLIP_EXT = (".jpg", ".jpeg", ".png", ".webp", ".heic", ".pdf")
SLIP_MAX = 12 * 1024 * 1024


def diesel_on(db):
    return (_setting(db, DIESEL_SWITCH, "off") or "").strip().lower() == "on"


def may_fuel(db, role=None):
    """The refill screen: the owner always; Shavez (manager) while rm.diesel_on is ON. No reception door (his word, 02-Dec)."""
    role = _role() if role is None else role
    return role == "owner" or (role == "manager" and diesel_on(db))


def genset(db):
    """The machine the refill screen fills: the setting rm.genset_asset (laid by the installer from the first entries)."""
    v = str(_setting(db, GENSET_KEY, "") or "").strip()
    aid = _int(v, 1) if v else None
    if not aid:
        return None
    return db.execute("SELECT * FROM assets WHERE id=?", (aid,)).fetchone()


def tank_word(p):
    if p is None:
        return "—"
    return TANK_WORD.get(int(p), "%d%%" % int(p))


def fuel_rows(db, aid, start="", end="9999"):
    a = db.execute("SELECT created_at FROM assets WHERE id=?", (aid,)).fetchone()
    if a is None:
        return []
    return db.execute("SELECT * FROM rm_fuel WHERE asset_id=? AND asset_created_at=? AND voided_at='' AND day>=? AND day<? "
                      "ORDER BY day DESC, id DESC", (aid, a["created_at"] or "", start, end)).fetchall()


def fuel_months(rows):
    out = {}
    for r in rows:
        m = out.setdefault(r["day"][:7], {"ym": r["day"][:7], "n": 0, "litres": 0.0, "rupees": 0.0, "tanks": [], "slips": 0})
        m["n"] += 1
        m["litres"] += float(r["litres"])
        m["rupees"] += float(r["rupees"])
        m["tanks"].append("%s → %s" % (tank_word(r["tank_before"]), tank_word(r["tank_after"])))
        m["slips"] += 1 if r["slip_file"] else 0
    for m in out.values():
        m["rpl"] = (m["rupees"] / m["litres"]) if m["litres"] else None
        m["word"] = _ym_word(m["ym"])
    return sorted(out.values(), key=lambda m: m["ym"], reverse=True)


def fuel_total(db, start="", end="9999"):
    """All diesel (every machine) in a period: (rupees, litres, refills) -- shown APART, never in a repair total."""
    try:
        r = db.execute("SELECT COALESCE(SUM(rupees),0), COALESCE(SUM(litres),0), COUNT(*) FROM rm_fuel WHERE voided_at='' AND day>=? AND day<?",
                       (start, end)).fetchone()
        return float(r[0]), float(r[1]), int(r[2])
    except sqlite3.Error:
        return 0.0, 0.0, 0


def _num(v):
    """'20' / '20.5' / 'Rs 1,860' -> float > 0; anything else -> None (the staff screen says it in Hinglish)."""
    try:
        x = _amount(v)
    except Refused:
        return None
    return x if (x is not None and x > 0) else None


def _pct(v):
    s = str(v if v is not None else "").strip().rstrip("%").strip()
    if not s:
        return None
    x = _int(s, 0, 100)
    if x is None:
        raise Refused("Tank % 0 se 100 ke beech likhein.")
    return x


def _save_slip(f):
    import os as _os
    import uuid as _uuid
    if f is None or not (f.filename or "").strip():
        return ""
    ext = _os.path.splitext(f.filename.lower())[1]
    if ext not in SLIP_EXT:
        raise Refused("Slip ki photo ya PDF hi chalegi.")
    data = f.read(SLIP_MAX + 1)
    if not data:
        return ""
    if len(data) > SLIP_MAX:
        raise Refused("Slip ki file bahut badi hai (12 MB tak).")
    d = _os.path.join(AR.UPLOAD_DIR, "rm_fuel")
    _os.makedirs(d, exist_ok=True)
    name = "rm_fuel/%s%s" % (_uuid.uuid4().hex, ext)
    with open(_os.path.join(AR.UPLOAD_DIR, name), "wb") as fh:
        fh.write(data)
    return name


FUEL_TPL = """<!doctype html><html lang=hi><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Genset diesel</title>
<style>body{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#F4F4F0;color:#1C1C1A}.w{max-width:440px;margin:0 auto;padding:14px}
h2{margin:4px 0}.sub{font-size:13px;color:#5A5A55}label{display:block;margin:10px 0 0;font-size:15px}input,select{display:block;width:100%;box-sizing:border-box;font-size:17px;padding:9px;margin-top:4px;border:1px solid #CFCFC8;border-radius:8px;background:#fff}
.seg{display:flex;gap:6px;margin-top:6px}.seg label{flex:1;margin:0;text-align:center;border:1px solid #CFCFC8;border-radius:8px;padding:9px 0;background:#fff;font-size:16px}
.seg input{display:none}.seg label:has(input:checked){background:#0B5F5F;color:#fff;border-color:#0B5F5F}.lbl{margin:12px 0 0;font-size:15px}
button{width:100%;font-size:18px;padding:12px;margin:16px 0 6px;border:0;border-radius:10px;background:#0B5F5F;color:#fff}
.note{border-radius:8px;padding:10px 12px;margin:8px 0;font-size:15px}.ok{background:#E6F2EE;color:#0E5A45}.bad{background:#FDE8E1;color:#8F2D0E}</style></head>
<body><div class=w><h2>Genset diesel</h2><p class=sub>{{gname}} · tank bhara to yahan likhein</p>
{% if msg %}<div class="note {{cls}}">{{msg}}</div>{% endif %}
{% if not gid %}<div class="note bad">Genset abhi set nahi hai — Dr sahab ko batayein.</div>{% else %}
<form method=post enctype=multipart/form-data>
<label>Kab bhara? (date)<input type=date name=day value="{{f.day}}" max="{{today}}" required></label>
<label>Kitna litre<input name=litres inputmode=decimal value="{{f.litres}}" required></label>
<label>Kitne rupaye<input name=rupees inputmode=numeric value="{{f.rupees}}" required></label>
<div class=lbl>Bharne se PEHLE tank kitna tha?</div><div class=seg>{% for k, w in tanks %}<label><input type=radio name=before value="{{k}}"{{' checked' if f.before==k}}>{{w}}</label>{% endfor %}</div>
<label style="font-size:13px">ya % likhein:<input name=before_pct inputmode=numeric value="{{f.before_pct}}" style="width:90px;display:inline-block;margin-left:6px"> %</label>
<div class=lbl>Bharne ke BAAD</div><div class=seg>{% for k, w in tanks[1:] %}<label><input type=radio name=after value="{{k}}"{{' checked' if f.after==k}}>{{w}}</label>{% endfor %}</div>
<label>Kahan se (pump / drum)<select name=source><option value="">— chunein —</option>{% for k, w in sources %}<option value="{{k}}"{{' selected' if f.source==k}}>{{w}}</option>{% endfor %}</select></label>
<label>Fuel slip scan karein<input type=file name=slip accept="image/*,application/pdf" capture=environment></label>
<p class=sub>slip nahi hai? — bina slip bhi save hoga, "no slip" likha rahega</p>
<button>Save</button></form>{% endif %}
{% if last %}<p class=sub>Pichhla: {{last}}</p>{% endif %}
{% if owner_link %}<p class=sub><a href="{{owner_link}}">The genset's page — fuel by month</a></p>{% endif %}</div></body></html>"""


def page_fuel():
    db = AR.get_db()
    if not may_fuel(db):
        return "Yeh screen Dr sahab ke switch on karne par khulegi.", 403
    g0 = genset(db)
    today = _today()
    f = {"day": today.isoformat(), "litres": "", "rupees": "", "before": "", "before_pct": "", "after": "", "source": ""}
    msg, cls = "", ""
    if request.method == "POST" and g0 is not None:
        fm = request.form
        f.update({k: (fm.get(k) or "").strip() for k in f})
        try:
            day = iso(f["day"]) or today.isoformat()
            if day > today.isoformat():
                raise Refused("Aage ki date nahi chalegi.")
            lit = _num(f["litres"])
            if not lit or lit > 1000:
                raise Refused("Litre sahi likhein (jaise 20).")
            rup = _num(f["rupees"])
            if not rup or rup > 1000000:
                raise Refused("Rupaye sahi likhein (jaise 1860).")
            before = _pct(f["before_pct"]) if f["before_pct"] else (_pct(f["before"]) if f["before"] else None)
            if before is None:
                raise Refused("Bharne se pehle tank kitna tha — chunein ya % likhein.")
            after = _pct(f["after"]) if f["after"] else None
            if after is None:
                raise Refused("Bharne ke baad tank kitna hai — chunein.")
            src = f["source"] if f["source"] in SOURCE_WORD else ""
            slip = _save_slip(request.files.get("slip"))
            fid = db.execute("INSERT INTO rm_fuel(asset_id, asset_created_at, day, litres, rupees, tank_before, tank_after, source, slip_file, "
                             "by_whom, by_role, at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                             (g0["id"], g0["created_at"] or "", day, lit, rup, before, after, src, slip, _who() or "?", _role(), _now())).lastrowid
            _audit(db, None, "fuel_added", {"fuel": fid, "asset": g0["id"], "day": day, "litres": lit, "rupees": rup, "slip": bool(slip)})
            db.commit()
            msg, cls = "Save ho gaya — %s L, %s, %s." % (("%g" % lit), rs(rup), dmy(day)), "ok"
            f = {"day": today.isoformat(), "litres": "", "rupees": "", "before": "", "before_pct": "", "after": "", "source": ""}
        except Refused as e:
            db.rollback()
            msg, cls = str(e), "bad"
    last = ""
    if g0 is not None:
        lr = fuel_rows(db, g0["id"])
        if lr:
            r = lr[0]
            last = "%s · %g L · %s · pehle %s → baad %s%s" % (dmy(r["day"]), r["litres"], rs(r["rupees"]), tank_word(r["tank_before"]),
                                                            tank_word(r["tank_after"]), "" if r["slip_file"] else " · no slip")
    return render_template_string(FUEL_TPL, f=f, msg=msg, cls=cls, tanks=TANKS, sources=SOURCES, today=today.isoformat(), last=last,
                                  gid=g0["id"] if g0 is not None else None, gname=(g0["name"] if g0 is not None else ""),
                                  owner_link=(url_for("asset_view", aid=g0["id"]) if (g0 is not None and _role() in ("owner", "manager")) else ""))


def fuel_slip(fid):
    import os as _os
    from flask import send_file
    db = AR.get_db()
    r = db.execute("SELECT * FROM rm_fuel WHERE id=?", (fid,)).fetchone()
    if r is None or not r["slip_file"] or ".." in r["slip_file"]:
        abort(404)
    p = _os.path.join(AR.UPLOAD_DIR, r["slip_file"])
    if not _os.path.isfile(p):
        abort(404)
    return send_file(p)


def fuel_void(fid):
    db = AR.get_db()
    r = db.execute("SELECT * FROM rm_fuel WHERE id=? AND voided_at=''", (fid,)).fetchone()
    if r is None:
        abort(404)
    db.execute("UPDATE rm_fuel SET voided_at=?, voided_by=? WHERE id=? AND voided_at=''", (_now(), _who() or "owner", fid))
    _audit(db, None, "fuel_voided", {"fuel": fid})
    db.commit()
    flash("Refill of %s voided (kept on record)." % dmy(r["day"]))
    return redirect(url_for("asset_view", aid=r["asset_id"]))


FOLDS_TPL = """<details class=card id=s1072service open><summary style="cursor:pointer;font-weight:600">Service &amp; repairs <span class=muted style="font-weight:400">— {{jobs|length}} job{{'' if jobs|length==1 else 's'}} · {{rs(jtotal)}}</span> <a href="{{url_for('s1059_rm')}}" style="font-weight:400;font-size:13px">the R&amp;M section ›</a></summary>
{% if up %}<p class=muted style="margin:6px 0">{{up.title}} every {{up.every}} months · last {{dmy(up.last)}} · next <b>{{dmy(up.due)}}</b></p>{% endif %}
<table style="width:100%;border-collapse:collapse;font-size:14px"><tr><th style="text-align:left">Date</th><th style="text-align:left">Job</th><th style="text-align:left">Who</th><th style="text-align:left">Amount</th><th style="text-align:left">State</th></tr>
{% for v in jobs %}<tr><td>{{dmy(v.j.work_date) or '—'}}</td><td><a href="{{url_for('s1059_job', jid=v.j.id)}}">{{v.title}}</a>{% for l, b in v.papers %} · {{stamp(b)}}{% endfor %}</td><td>{{v.person.name if v.person else '—'}}</td><td>{{rs(v.spend)}}</td><td>{{'Paid' if v.paid else 'Unpaid'}}</td></tr>
{% else %}<tr><td colspan=5 class=muted>No R&amp;M job on this machine yet.</td></tr>{% endfor %}</table></details>
{% if fuel_shown %}<details class=card id=s1072fuel open><summary style="cursor:pointer;font-weight:600">Fuel — by month <span class=muted style="font-weight:400">— diesel this FY {{rs(fy_rs)}} · {{'%g' % fy_l}} L · tank now {{tank_now}}</span></summary>
<p class=muted style="margin:6px 0">litres · rupees · Rs per litre · refills · tank before → after. Diesel is a running cost, not a repair: counted here as fuel, apart from the R&amp;M jobs' total.</p>
<table style="width:100%;border-collapse:collapse;font-size:14px"><tr><th style="text-align:left">Month</th><th style="text-align:left">Refills</th><th style="text-align:left">Litres</th><th style="text-align:left">Rupees</th><th style="text-align:left">Rs / L</th><th style="text-align:left">Tank before → after</th><th style="text-align:left">Slips</th></tr>
{% for m in months %}<tr><td>{{m.word}}</td><td>{{m.n}}</td><td>{{'%g' % m.litres}}</td><td>{{rs(m.rupees)}}</td><td>{{rs(m.rpl) if m.rpl else '—'}}</td><td>{{m.tanks|join(', ')}}</td><td>{{m.slips}}</td></tr>
{% else %}<tr><td colspan=7 class=muted>No refill logged yet.</td></tr>{% endfor %}</table>
<p style="margin:10px 0 4px"><b>Every refill</b> {% if fuel_link %}<a class="btn small" href="{{fuel_link}}">+ Refill</a>{% endif %}</p>
<table style="width:100%;border-collapse:collapse;font-size:14px"><tr><th style="text-align:left">Date</th><th style="text-align:left">Litres</th><th style="text-align:left">Rupees</th><th style="text-align:left">Before → after</th><th style="text-align:left">From</th><th style="text-align:left">Slip</th><th style="text-align:left">Entered by</th><th></th></tr>
{% for r in rows %}<tr><td>{{dmy(r.day)}}</td><td>{{'%g' % r.litres}}</td><td>{{rs(r.rupees)}}</td><td>{{tw(r.tank_before)}} → {{tw(r.tank_after)}}</td><td>{{srcw.get(r.source, '—')}}</td>
<td>{% if r.slip_file %}<a href="{{url_for('s1072_slip', fid=r.id)}}" target=_blank>slip</a>{% else %}no slip{% endif %}</td><td>{{r.by_whom}}</td>
<td>{% if owner %}<form method=post action="{{url_for('s1072_void', fid=r.id)}}" style="margin:0" onsubmit="return confirm('Void this refill? It is kept on record, out of every total.')"><button class="btn small">void</button></form>{% endif %}</td></tr>
{% else %}<tr><td colspan=8 class=muted>None yet.</td></tr>{% endfor %}</table></details>{% endif %}"""


def machine_folds(a):
    """For the machine page (asset_machine's S1072 hook): Service & repairs (this machine's R&M jobs) and, for the genset or any
    machine with a refill, Fuel by month and every refill. '' for anyone who may not see R&M."""
    db = AR.get_db()
    owner = _owner()
    if not may_see(db):
        return ""
    jl = [v for v in jobs(db, owner) if v["j"]["asset_id"] == a["id"] and (v["j"]["asset_created_at"] or "") == (a["created_at"] or "")]
    ups = [u for u in upkeep(db, owner, jl)]
    g0 = genset(db)
    rows = fuel_rows(db, a["id"])
    fuel_shown = bool(rows) or (g0 is not None and g0["id"] == a["id"])
    if not jl and not fuel_shown:
        return ""
    t = _today()
    fy = datetime.date(t.year if t.month >= 4 else t.year - 1, 4, 1).isoformat()
    fyr = [r for r in rows if r["day"] >= fy]
    return render_template_string(FOLDS_TPL, jobs=jl, jtotal=sum(v["spend"] for v in jl), up=(ups[0] if ups else None), rs=rs, dmy=dmy, stamp=_stamp,
                                  fuel_shown=fuel_shown, months=fuel_months(rows), rows=rows, tw=tank_word, srcw=SOURCE_WORD, owner=owner,
                                  fy_rs=sum(float(r["rupees"]) for r in fyr), fy_l=sum(float(r["litres"]) for r in fyr),
                                  tank_now=(tank_word(rows[0]["tank_after"]) if rows else "—"),
                                  fuel_link=(url_for("s1072_fuel") if may_fuel(db) else ""))


def setup_genset(db):
    """The installer's data step: rm.genset_asset from the first entries' record ('... asset N ...'), once; never overwritten."""
    if str(_setting(db, GENSET_KEY, "") or "").strip():
        return "genset already set (machine %s)" % _setting(db, GENSET_KEY, "")
    v = str(_setting(db, FIRST_KEY, "") or "")
    m = re.search(r"\basset (\d+)\b", v)
    if not m:
        return "genset NOT set: the first entries' record names no machine -- nothing written"
    aid = int(m.group(1))
    a = db.execute("SELECT id, name FROM assets WHERE id=?", (aid,)).fetchone()
    if a is None or "genset" not in (a["name"] or "").lower():
        return "genset NOT set: machine %d is not the genset -- nothing written" % aid
    db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (GENSET_KEY, str(aid)))
    _audit(db, None, "genset_set", {"asset": aid})
    return "genset set: machine %d (%s)" % (aid, a["name"])
'''
rm = edit(rm, '''

def _gate(fn):''', FUEL + '''

def _gate(fn):''', "rm fuel block")
# the R&M page's diesel tile; his view's diesel tile and by-month column
rm = edit(rm, '''<div><b>{{tot.next_word}}</b>Upkeep due next{% if tot.next_sub %} · {{tot.next_sub}}{% endif %}</div></div>''',
          '''<div><b>{{tot.next_word}}</b>Upkeep due next{% if tot.next_sub %} · {{tot.next_sub}}{% endif %}</div>
{% if tot.diesel is not none %}<div><b>{{rs(tot.diesel[0])}}</b>Genset diesel ({{tot.this_word}}) · {{'%g' % tot.diesel[1]}} L{% if tot.gen_href %} · <a href="{{tot.gen_href}}">fuel by month</a>{% endif %}<div class=sub>fuel — apart from the repairs</div></div>{% endif %}</div>''', "rm main tile")
rm = edit(rm, '''           "next_word": dmy(up[0]["due"]) if up else "—", "next_sub": up[0]["title"] if up else ""}''',
          '''           "next_word": dmy(up[0]["due"]) if up else "—", "next_sub": up[0]["title"] if up else ""}
    g0 = genset(db)                                                   # S1072: the month's diesel, apart
    if g0 is not None:
        _d = fuel_total(db, this + "-01", (t.replace(day=28) + datetime.timedelta(days=4)).replace(day=1).isoformat())
        tot.update(diesel=(_d[0], _d[1]), gen_href=url_for("asset_view", aid=g0["id"]))
    else:
        tot.update(diesel=None, gen_href="")''', "rm main tot")
rm = edit(rm, '''<div><b>{{t.overdue}}</b>Upkeep overdue{% if t.next %}<div class=sub>next: {{t.next}}</div>{% endif %}</div></div>
<p class=sub>Genset diesel is shown apart once its log starts (fuel, not a repair).</p>''',
          '''<div><b>{{t.overdue}}</b>Upkeep overdue{% if t.next %}<div class=sub>next: {{t.next}}</div>{% endif %}</div>
<div><b>{{rs(t.diesel_rs)}}</b>Genset diesel, {{pword}}<div class=sub>{{'%g' % t.diesel_l}} L · shown apart — fuel, not a repair</div></div></div>''', "rm view tile")
rm = edit(rm, '''    for k in ("clinic", "mk", "nk"):
        tt[k] = sum(v["spend"] for v in rows if v["j"]["for_whom"] == k)''', '''    for k in ("clinic", "mk", "nk"):
        tt[k] = sum(v["spend"] for v in rows if v["j"]["for_whom"] == k)
    _d = fuel_total(db, start, end)                                   # S1072: diesel apart
    tt["diesel_rs"], tt["diesel_l"] = _d[0], _d[1]''', "rm view tt")
# mount: the refill screen (owner; Shavez while rm.diesel_on is ON), the slip, the void
rm = edit(rm, '''    app.add_url_rule("/rm/view", "s1059_view", cr(_gate(_owner_only(page_view))))''', '''    app.add_url_rule("/rm/view", "s1059_view", cr(_gate(_owner_only(page_view))))
    app.add_url_rule("/rm/fuel", "s1072_fuel", cr(page_fuel), methods=["GET", "POST"])     # S1072: owner / Shavez; gated inside (may_fuel)
    app.add_url_rule("/rm/fuel/slip/<int:fid>", "s1072_slip", cr(_gate(fuel_slip)))
    app.add_url_rule("/rm/fuel/<int:fid>/void", "s1072_void", cr(_gate(_owner_only(fuel_void))), methods=["POST"])
''', "rm mount")
rm = edit(rm, '''    elif len(sys.argv) >= 3 and sys.argv[1] == "--sync":''', '''    elif len(sys.argv) >= 3 and sys.argv[1] == "--genset":
        c = sqlite3.connect(sys.argv[2], timeout=20)
        c.row_factory = sqlite3.Row
        try:
            ensure(c)
            print(setup_genset(c))
            c.commit()
        finally:
            c.close()
    elif len(sys.argv) >= 3 and sys.argv[1] == "--sync":''', "rm cli")

os.makedirs(TO, exist_ok=True)
for n, s in (("sorting_desk.py", sd), ("asset_machine.py", am), ("rm.py", rm)):
    raw = s.encode("utf-8")
    open(os.path.join(TO, n), "wb").write(raw)
    print("%-18s %s -> %s" % (n, PINS[n], hashlib.md5(raw).hexdigest()[:8]))
