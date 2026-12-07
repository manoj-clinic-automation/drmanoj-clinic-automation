# ====================================================================================================== S1153_PETROL_AAJ_KAL
# The owner's word 05:46 IST 07-Dec-2026 ('yes' to "Kab bhara? Aaj / Kal") and his 'final' 05:57 on the mock-up
# (https://claude.ai/artifact/FoSxh5mQJrAT9bbgzzJvTy, the Petrol artboard = the specification): on the staff bike / scooty screen
# (/rm/vehicles/log, S1124; reception's door S1150) petrol may be entered for TODAY or YESTERDAY -- two big buttons above "Kaunsi gaadi",
# Aaj chosen unless the page is opened with ?kab=kal (the morning card's "kal petrol"). The bike's morning meter is always today's.
# A saved 'kal' entry says so: "Scooty petrol Rs 200 — kal (06-12) ka — save ho gaya." Nothing else of the screen changes.
# The screen's template and words are RE-BOUND at load (two counted anchors; absent -> the screen as before) and page_staff is
# re-bound beside S1124's (its bytes untouched, F-2038); the S1124 / S1150 mounts pick up this page_staff at init.
# Also (seen in the live read of S1151, 06:0x): his table's per-unit line read 'Rs 0.00' -- now 'Rs 1.9 per km' or a dash, as the mock-up.
K10 = "S1153"
S1153_ANCHOR = '<div class=box><b>{{w.petrol}}</b>\n'
S1153_PLACE = ('<span style="display:block;margin:10px 0 4px;font-size:15px;font-weight:600">{{w.kab}}</span>'
               '<div class=kab1153><label><input type=radio name=kab value=aaj{{ " checked" if f.kab != "kal" }}> {{w.aaj}} · {{d_aaj}}</label>'
               '<label><input type=radio name=kab value=kal{{ " checked" if f.kab == "kal" }}> {{w.kal}} · {{d_kal}}</label></div>\n')
S1153_CSS_ANCHOR = '</style></head>'
S1153_CSS = ('.kab1153{display:grid;grid-template-columns:1fr 1fr;gap:8px}.kab1153 label{display:flex;align-items:center;justify-content:center;'
             'gap:6px;margin:0;min-height:50px;font-size:18px;font-weight:700;border-radius:10px;border:2px solid #1f3864;background:#fff;'
             'color:#1f3864}.kab1153 label:has(input:checked){background:#1f3864;color:#fff}'
             '.kab1153 input{display:inline;width:auto;min-height:0;margin:0;padding:0}')
STAFF_WORDS["en"].update(kab="When filled?", aaj="Today", kal="Yesterday", saved_f_kal="%s petrol %s — yesterday (%s) — saved.")
STAFF_WORDS["hi"].update(kab="Kab bhara?", aaj="Aaj", kal="Kal", saved_f_kal="%s petrol %s — kal (%s) ka — save ho gaya.")
S1153_PLACED = STAFF_TPL.count(S1153_ANCHOR) == 1 and STAFF_TPL.count(S1153_CSS_ANCHOR) == 1
if S1153_PLACED:
    STAFF_TPL = STAFF_TPL.replace(S1153_ANCHOR, S1153_ANCHOR + S1153_PLACE).replace(S1153_CSS_ANCHOR, S1153_CSS + S1153_CSS_ANCHOR)
# + the per-unit line of his table (S1151) as the mock-up wrote it: "Rs 1.9 per km"; a dash when there is nothing to divide.
S1153_PK_OLD = ('<td colspan=2 style="border-left:2px solid #EEF1F7">{{rpk(m.per.sc)}}</td><td colspan=3 style="border-left:2px solid #EEF1F7">'
                '{{rpk(m.per.bk)}}</td>')
S1153_PK_NEW = ('<td colspan=2 style="border-left:2px solid #EEF1F7">{{ (\'Rs %.1f per km\' % m.per.sc) if m.per.sc else \'—\' }}</td>'
                '<td colspan=3 style="border-left:2px solid #EEF1F7">{{ (\'Rs %.1f per km\' % m.per.bk) if m.per.bk else \'—\' }}</td>')
S1153_PK_PLACED = "S1151_TPL" in globals() and S1151_TPL.count(S1153_PK_OLD) == 1
if S1153_PK_PLACED:
    S1151_TPL = S1151_TPL.replace(S1153_PK_OLD, S1153_PK_NEW)
_page_staff_s1124 = page_staff


def _s1153_saved_word(w, name, rupees, day, today):
    if day and day != today:
        return w["saved_f_kal"] % (name, rs(rupees), dmy(day)[:5])
    return w["saved_f"] % (name, rs(rupees))


def page_staff():
    """S1124's staff screen, with petrol dated today or yesterday (Aaj / Kal); the meter stays today's."""
    if not S1153_PLACED:
        return _page_staff_s1124()
    db = AR.get_db()
    if not may_log(db):
        return "Yeh screen Dr sahab ke switch on karne par khulegi.", 403
    w = staff_words()
    two = _two(db)
    bike = next((v for v in two if v["km_source"] == "meter"), None)
    t0 = _today()
    today = t0.isoformat()
    kal = (t0 - datetime.timedelta(days=1)).isoformat()
    blank = {"meter": "", "vkey": "", "rupees": "", "kab": "aaj"}
    f = dict(blank, kab="kal" if (request.args.get("kab") or "").strip().lower() == "kal" else "aaj")
    msg, cls = "", ""
    sv = _int(request.args.get("saved") or "", 1)
    if request.method == "GET" and sv:
        r = db.execute("SELECT f.*, v.name FROM rm_vfuel f JOIN rm_vehicle v ON v.id=f.vehicle_id WHERE f.id=? AND f.voided_at=''", (sv,)).fetchone()
        if r is not None:
            msg, cls = _s1153_saved_word(w, r["name"], r["rupees"], r["day"], today) + (w["slip_on"] if r["slip_file"] else ""), "ok"
    if request.method == "POST":
        fm = request.form
        f = {k: (fm.get(k) or "").strip() for k in blank}
        f["kab"] = "kal" if f["kab"].lower() == "kal" else "aaj"
        fday = kal if f["kab"] == "kal" else today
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
                                 (v["id"], fday, rup, _who() or "?", _role(), _now())).lastrowid
                _audit(db, None, "vfuel_added", {"fuel": fid, "vehicle": v["vkey"], "day": fday, "rupees": rup, "by": "staff screen", "kab": f["kab"]})
                said.append(_s1153_saved_word(w, v["name"], rup, fday, today))
            if not said:
                raise Refused(w["nothing"])
            db.commit()
            if fm.get("go") == "scan" and fid:
                return redirect(url_for("s1124_scan", fid=fid))
            msg, cls = " ".join(said), "ok"
            f = dict(blank)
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
                                  d_aaj=dmy(today)[:5], d_kal=dmy(kal)[:5],
                                  owner_link=(url_for("s1120_vehicles") if _owner() or may_see(db) else ""))
# ==================================================================================================== S1153 end


