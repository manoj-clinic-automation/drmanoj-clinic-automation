# ====================================================================================================== S1124_VEHICLE_STAFF_SCREEN
# V2 of S624_VEHICLES_RENEWALS_PLAN (mock-up v2 FINAL, board "Bike reading aur petrol"): the staff phone screen -- the bike's MORNING
# meter (any time of the day; a day may be skipped) and scooty / bike petrol (rupees, the slip scanned through the scan app's own scanner,
# scanner_widget.js used as the fuel page uses it -- never changed). Roman Hinglish for Shavez, English for the owner. Installed OFF:
# the switch rm.vehicles_staff_on (absent = OFF) -- one button on the owner's Vehicles page. Only today's date; one meter reading a day
# (a second one the same day replaces it, the old kept voided); a reading lower than an earlier day's, or 2,000 km past it, is refused.
# The scooty has no meter here -- its km come from the tracker mail (V3).
K6 = "S1124"
STAFF_SWITCH = "rm.vehicles_staff_on"
STAFF_JUMP = 2000

STAFF_WORDS = {
    "en": {"lang": "en", "title": "Bike reading and petrol", "off": "Staff screen OFF — Shavez sees it only after you switch it on (Vehicles page).",
           "sub": "The bike's morning reading — any time of the day. The scooty has no meter here — its km come from the tracker.",
           "meter": "Bike — morning meter", "meter_ph": "morning reading", "skip": "No reading taken? Leave it empty.",
           "petrol": "Petrol filled?", "which": "Which vehicle", "none": "— none —", "rupees": "Amount (Rs)", "rupees_ph": "e.g. 200",
           "save": "Save", "savescan": "Save, then scan the slip", "last": "Last", "nothing": "Nothing typed — fill the meter or the petrol.",
           "e_meter": "The meter reading must be a number.", "e_low": "The reading %s is lower than %s on %s.",
           "e_jump": "The reading %s is more than 2,000 km past %s on %s — check it.", "e_rupees": "Type the petrol amount (e.g. 200).",
           "e_which": "Choose the vehicle for the petrol.", "saved_m": "Bike reading %s saved.", "saved_f": "%s petrol %s saved.",
           "replaced": " (today's earlier reading %s replaced)", "slip_on": " Slip attached.", "scan_title": "Scan the petrol slip",
           "page": "Vehicles page"},
    "hi": {"lang": "hi", "title": "Bike reading aur petrol", "off": "Abhi OFF — Dr sahab ke switch se khulega",
           "sub": "Bike ki subah ki reading — din mein kabhi bhi likh sakte hain. Scooty ka meter nahi — woh tracker se aata hai.",
           "meter": "Bike — subah ka meter", "meter_ph": "subah ki reading", "skip": "Reading nahi li? khaali chhod dein — chalega.",
           "petrol": "Petrol bhara?", "which": "Kaunsi gaadi", "none": "— koi nahi —", "rupees": "Kitne rupaye", "rupees_ph": "jaise 200",
           "save": "Save", "savescan": "Save karke slip scan karein", "last": "Pichhla", "nothing": "Kuch likha nahi — meter ya petrol bharein.",
           "e_meter": "Meter ki reading number mein likhein.", "e_low": "Reading %s pichhli %s (%s) se kam hai — dobara dekhein.",
           "e_jump": "Reading %s pichhli %s (%s) se 2,000 km se zyada hai — dobara dekhein.", "e_rupees": "Petrol ke rupaye likhein (jaise 200).",
           "e_which": "Petrol kis gaadi mein bhara — chunein.", "saved_m": "Bike reading %s save ho gayi.", "saved_f": "%s petrol %s save ho gaya.",
           "replaced": " (aaj ki pichhli reading %s badal di)", "slip_on": " Slip lag gayi.", "scan_title": "Petrol slip scan karein",
           "page": "Gaadiyon ka page"},
}


def staff_on(db):
    return (_setting(db, STAFF_SWITCH, "off") or "").strip().lower() == "on"


def may_log(db, role=None):
    """The staff screen: the owner always; Shavez (manager) while rm.vehicles_staff_on is ON. Nobody else."""
    role = _role() if role is None else role
    return role == "owner" or (role == "manager" and staff_on(db))


def staff_words(role=None):
    role = _role() if role is None else role
    return STAFF_WORDS["en" if role == "owner" else "hi"]


def _two(db):
    """The two-wheelers the screen fills: the bike (meter + petrol) and the scooty (petrol only)."""
    return [v for v in vehicles(db, True) if v["wheels"] == "two"]


def _meter_bounds(db, v, day):
    before = db.execute("SELECT day, meter FROM rm_vreading WHERE vehicle_id=? AND source='meter' AND voided_at='' AND meter IS NOT NULL "
                        "AND day<? ORDER BY day DESC, id DESC LIMIT 1", (v["id"], day)).fetchone()
    after = db.execute("SELECT day, meter FROM rm_vreading WHERE vehicle_id=? AND source='meter' AND voided_at='' AND meter IS NOT NULL "
                       "AND day>? ORDER BY day, id LIMIT 1", (v["id"], day)).fetchone()
    return before, after


STAFF_TPL = """<!doctype html><html lang={{w.lang}}><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>{{w.title}}</title>
<style>body{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#F4F4F0;color:#1C1C1A}.w{max-width:440px;margin:0 auto;padding:14px}
h2{margin:4px 0}.sub{font-size:13px;color:#5A5A55}label{display:block;margin:10px 0 0;font-size:15px;font-weight:600}input,select{display:block;width:100%;box-sizing:border-box;font-size:17px;font-weight:400;padding:9px;margin-top:4px;border:1px solid #CFCFC8;border-radius:8px;background:#fff;min-height:44px}
.box{border-top:1px solid #DEDED8;margin-top:12px;padding-top:4px}
button{width:100%;font-size:18px;padding:12px;margin:14px 0 0;border:0;border-radius:10px;background:#1f3864;color:#fff;min-height:50px}button.alt{background:#fff;color:#1f3864;border:2px solid #1f3864}
.note{border-radius:8px;padding:10px 12px;margin:8px 0;font-size:15px}.ok{background:#E6F2EE;color:#0E5A45}.bad{background:#FDE8E1;color:#8F2D0E}.off{background:#FFF4E5;color:#8a4b00;font-size:13px}</style></head>
<body><div class=w>{% if not on %}<div class="note off">{{w.off}}</div>{% endif %}<h2>{{w.title}}</h2><p class=sub>{{w.sub}}</p>
{% if msg %}<div class="note {{cls}}">{{msg}}</div>{% endif %}
<form method=post>
{% if bike %}<label>{{w.meter}}<input name=meter inputmode=numeric value="{{f.meter}}" placeholder="{{w.meter_ph}}"></label><p class=sub>{{w.skip}}</p>{% endif %}
<div class=box><b>{{w.petrol}}</b>
<label>{{w.which}}<select name=vkey><option value="">{{w.none}}</option>{% for v in two %}<option value="{{v.vkey}}"{{' selected' if f.vkey==v.vkey}}>{{v.name}}</option>{% endfor %}</select></label>
<label>{{w.rupees}}<input name=rupees inputmode=numeric value="{{f.rupees}}" placeholder="{{w.rupees_ph}}"></label></div>
<button name=go value=save>{{w.save}}</button>
<button name=go value=scan class=alt>📷 {{w.savescan}}</button></form>
{% for l in last %}<p class=sub>{{w.last}}: {{l}}</p>{% endfor %}
{% if owner_link %}<p class=sub><a href="{{owner_link}}">{{w.page}} ›</a></p>{% endif %}</div></body></html>"""


def page_staff():
    db = AR.get_db()
    if not may_log(db):
        return "Yeh screen Dr sahab ke switch on karne par khulegi.", 403
    w = staff_words()
    two = _two(db)
    bike = next((v for v in two if v["km_source"] == "meter"), None)
    today = _today().isoformat()
    f = {"meter": "", "vkey": "", "rupees": ""}
    msg, cls = "", ""
    sv = _int(request.args.get("saved") or "", 1)
    if request.method == "GET" and sv:
        r = db.execute("SELECT f.*, v.name FROM rm_vfuel f JOIN rm_vehicle v ON v.id=f.vehicle_id WHERE f.id=? AND f.voided_at=''", (sv,)).fetchone()
        if r is not None:
            msg, cls = (w["saved_f"] % (r["name"], rs(r["rupees"]))) + (w["slip_on"] if r["slip_file"] else ""), "ok"
    if request.method == "POST":
        fm = request.form
        f = {k: (fm.get(k) or "").strip() for k in f}
        try:
            said, fid = [], None
            if f["meter"] and bike is not None:
                try:
                    mt = float(f["meter"].replace(",", ""))
                except ValueError:
                    raise Refused(w["e_meter"])
                if mt < 0 or mt > 9999999:
                    raise Refused(w["e_meter"])
                b0, a0 = _meter_bounds(db, bike, today)
                if b0 is not None and mt < float(b0["meter"]):
                    raise Refused(w["e_low"] % ("%g" % mt, "%g" % b0["meter"], dmy(b0["day"])))
                if b0 is not None and mt > float(b0["meter"]) + STAFF_JUMP:
                    raise Refused(w["e_jump"] % ("%g" % mt, "%g" % b0["meter"], dmy(b0["day"])))
                old = db.execute("SELECT * FROM rm_vreading WHERE vehicle_id=? AND day=? AND source='meter' AND voided_at=''", (bike["id"], today)).fetchone()
                if old is not None:
                    db.execute("UPDATE rm_vreading SET voided_at=?, voided_by=? WHERE id=?", (_now(), _who() or "?", old["id"]))
                rid = db.execute("INSERT INTO rm_vreading(vehicle_id, day, meter, source, by_whom, by_role, at) VALUES(?,?,?,'meter',?,?,?)",
                                 (bike["id"], today, mt, _who() or "?", _role(), _now())).lastrowid
                _audit(db, None, "vmeter_added", {"reading": rid, "vehicle": bike["vkey"], "day": today, "meter": mt,
                                                  "replaced": old["id"] if old is not None else None})
                said.append((w["saved_m"] % ("%g" % mt)) + ((w["replaced"] % ("%g" % old["meter"])) if old is not None else ""))
            if f["vkey"] or f["rupees"]:
                v = next((x for x in two if x["vkey"] == f["vkey"]), None)
                if v is None:
                    raise Refused(w["e_which"])
                rup = _num(f["rupees"])
                if not rup or rup > 100000:
                    raise Refused(w["e_rupees"])
                fid = db.execute("INSERT INTO rm_vfuel(vehicle_id, day, rupees, slip_file, by_whom, by_role, at) VALUES(?,?,?,'',?,?,?)",
                                 (v["id"], today, rup, _who() or "?", _role(), _now())).lastrowid
                _audit(db, None, "vfuel_added", {"fuel": fid, "vehicle": v["vkey"], "day": today, "rupees": rup, "by": "staff screen"})
                said.append(w["saved_f"] % (v["name"], rs(rup)))
            if not said:
                raise Refused(w["nothing"])
            db.commit()
            if fm.get("go") == "scan" and fid:
                return redirect(url_for("s1124_scan", fid=fid))
            msg, cls = " ".join(said), "ok"
            f = {"meter": "", "vkey": "", "rupees": ""}
        except Refused as e:
            db.rollback()
            msg, cls = str(e), "bad"
    last = []
    if bike is not None:
        r = db.execute("SELECT day, meter FROM rm_vreading WHERE vehicle_id=? AND source='meter' AND voided_at='' ORDER BY day DESC, id DESC LIMIT 1",
                       (bike["id"],)).fetchone()
        if r is not None:
            last.append("%s %s · %s" % (bike["name"], "%g" % r["meter"], dmy(r["day"])))
    r = db.execute("SELECT f.day, f.rupees, f.slip_file, v.name FROM rm_vfuel f JOIN rm_vehicle v ON v.id=f.vehicle_id WHERE v.wheels='two' "
                   "AND f.voided_at='' ORDER BY f.day DESC, f.id DESC LIMIT 1").fetchone()
    if r is not None:
        last.append("%s petrol %s · %s%s" % (r["name"], rs(r["rupees"]), dmy(r["day"]), "" if r["slip_file"] else " · no slip"))
    return render_template_string(STAFF_TPL, w=w, f=f, msg=msg, cls=cls, two=two, bike=bike, last=last, on=staff_on(db),
                                  owner_link=(url_for("s1120_vehicles") if _owner() or may_see(db) else ""))


def _may_vslip(r):
    return r is not None and not r["voided_at"] and not r["slip_file"] and (_owner() or (r["by_whom"] or "") == (_who() or "?"))


def staff_scan(fid):
    db = AR.get_db()
    r = db.execute("SELECT * FROM rm_vfuel WHERE id=?", (fid,)).fetchone()
    if not may_log(db) or r is None:
        abort(404)
    back = url_for("s1124_log") + "?saved=%d" % fid
    if not _may_vslip(r):
        return redirect(back)
    w = staff_words()
    cfg = {"title": w["scan_title"], "uploadUrl": url_for("s1124_slipadd", fid=fid), "fileField": "file", "uploadFields": {},
           "nameBase": "Petrol_slip_" + (r["day"] or ""), "backUrl": back, "allowIdCard": False, "allowBatch": False}
    widget_url = url_for("scanner_widget_js") + "?v=" + str(AR._widget_version())
    return AR.page(AR.SCAN_TPL, config=cfg, widget_url=widget_url)


def staff_slip_add(fid):
    db = AR.get_db()
    r = db.execute("SELECT * FROM rm_vfuel WHERE id=?", (fid,)).fetchone()
    if not may_log(db) or r is None:
        abort(404)
    back = url_for("s1124_log") + "?saved=%d" % fid
    if not _may_vslip(r):
        return redirect(back)
    try:
        name = _save_slip(request.files.get("file"), FUEL_WORDS["en" if _owner() else "hi"])
    except Refused:
        return redirect(back)
    if name:
        if db.execute("UPDATE rm_vfuel SET slip_file=? WHERE id=? AND slip_file='' AND voided_at=''", (name, fid)).rowcount:
            _audit(db, None, "vfuel_slip_added", {"fuel": fid})
        db.commit()
    return redirect(back)


def post_staff_switch():
    db = AR.get_db()
    on = (request.form.get("on") or "") == "1"
    db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (STAFF_SWITCH, "on" if on else "off"))
    _audit(db, None, "vehicles_staff_switch", {"on": on})
    db.commit()
    flash("Saved — the staff screen is %s." % ("ON: Shavez can open it" if on else "OFF"))
    return redirect(url_for("s1120_vehicles"))


def _staff_box():
    """The Vehicles page's line about the staff screen: the owner's switch, or Shavez's door while it is on."""
    try:
        db = AR.get_db()
        u = url_for("s1124_log")
        if _owner():
            on = staff_on(db)
            return Markup(render_template_string(
                """<div class=box style="margin:12px 0"><b>Staff phone screen</b> <span class=sub>— the bike's morning meter, scooty / bike petrol, the slip</span>
<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-top:6px"><span class="bdg {{'ok' if on else 'amber'}}">{{'ON — Shavez can open it' if on else 'OFF — Shavez cannot open it yet'}}</span>
<form method=post action="{{url_for('s1124_switch')}}" style="margin:0"><input type=hidden name=on value="{{'0' if on else '1'}}"><button class=btn>{{'Switch off' if on else 'Switch on'}}</button></form>
<a class=btn href="{{u}}">Open the screen ›</a></div><div class=sub style="margin-top:4px">Its address for his phone: https://followup.dr-manoj.in/scanapp/rm/vehicles/log</div></div>""", on=on, u=u))
        if staff_on(db) and _role() == "manager":
            return Markup('<div class=box style="margin:12px 0"><a class=btn href="%s">Bike reading aur petrol likhein ›</a></div>' % u)
    except Exception as ex:                                          # noqa: BLE001
        print("S1124 staff box: %s" % ex, file=sys.stderr)
    return Markup("")


_vctx_s1120 = _vctx


def _vctx():
    c = _vctx_s1120()
    c["staff_box"] = _staff_box()
    return c


_menu_s1059 = menu_items


def menu_items(role):
    """The bar: S1059's 'Repair & maintenance', and for Shavez while the staff screen is on, 'Bike reading aur petrol'."""
    out = list(_menu_s1059(role))
    try:
        if role == "manager" and staff_on(AR.get_db()):
            out.append(("s1124_log", "Bike reading aur petrol", url_for("s1124_log")))
    except Exception:                                                # noqa: BLE001
        pass
    return out


_init_s1120 = init


def init(ar):
    """S1120's mount, then the staff screen (only when R&M mounted)."""
    v = _init_s1120(ar)
    if not MOUNTED:
        return v
    app, cr = ar.app, ar.checker_required
    try:
        app.add_url_rule("/rm/vehicles/log", "s1124_log", cr(page_staff), methods=["GET", "POST"])        # owner / Shavez; gated inside
        app.add_url_rule("/rm/vehicles/fuel/<int:fid>/scan", "s1124_scan", cr(staff_scan))
        app.add_url_rule("/rm/vehicles/fuel/<int:fid>/slipadd", "s1124_slipadd", cr(staff_slip_add), methods=["POST"])
        app.add_url_rule("/rm/vehicles/staffswitch", "s1124_switch", cr(_owner_only(post_staff_switch)), methods=["POST"])
    except Exception as ex:                                          # noqa: BLE001
        print("S1124 staff screen NOT mounted: %s" % ex, file=sys.stderr)
    return v
# ==================================================================================================== S1124 end


