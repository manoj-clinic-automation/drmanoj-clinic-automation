#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1077.py -- S1077_FUEL_PAGE: exact, counted edits on rm.py's FROM bytes -> the TO file.

    python3 -B make_s1077.py <from dir (the live assetapp)> <to dir>

FROM pin: rm.py 62da0552 (S1072). His word 12:13 IST 02-Dec on /rm/fuel: "ONLY % NEEDED FOR TANK FUEL BEFORE AND AFTER, CHOOSE FILE -
GIVE SCAN OPTION HERE IN ADDITION, USE ENGLISH FOR ME". scanner_widget.js is USED (read only), never changed.
"""
import hashlib
import os
import sys

FROM, TO = sys.argv[1], sys.argv[2]
PINS = {"rm.py": "62da0552"}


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


def region(s, start, end, new, name):
    a, b = s.count(start), s.count(end)
    if a != 1 or b != 1:
        sys.exit("STOP: %s: start %d, end %d" % (name, a, b))
    i, j = s.index(start), s.index(end)
    if j <= i:
        sys.exit("STOP: %s: end before start" % name)
    return s[:i] + new + s[j:]


rm = load("rm.py")
rm = edit(rm, 'K3 = "S1072"', 'K4 = "S1077"                  # S1077_FUEL_PAGE: tank % only, a scan for the slip, English for the owner\nK3 = "S1072"', "K4")
rm = edit(rm, '''def tank_word(p):
    if p is None:
        return "—"
    return TANK_WORD.get(int(p), "%d%%" % int(p))''', '''def tank_word(p):
    if p is None:
        return "—"
    return "%d%%" % int(p)                                            # S1077: the tank in % only (his word)''', "tank_word")

NEW = r'''def _pct(v, word="Tank % 0 se 100 ke beech likhein."):
    s = str(v if v is not None else "").strip().rstrip("%").strip()
    if not s:
        return None
    x = _int(s, 0, 100)
    if x is None:
        raise Refused(word)
    return x


# S1077: the refill screen's words -- English for the owner (his word 12:13 02-Dec), Roman Hinglish for Shavez
FUEL_WORDS = {
    "en": {"lang": "en", "sub": "log a refill here", "day": "Date filled", "litres": "Litres", "rupees": "Amount (Rs)",
           "before": "Tank before the refill (%)", "after": "Tank after the refill (%)", "source": "Where from", "choose": "— choose —",
           "sources": (("pump", "Petrol pump — jerry can"), ("drum", "Drum (from home)"), ("tanker", "Tanker / home delivery")),
           "file": "Fuel slip — choose a file (photo / PDF)", "noslip": "No slip? It saves without one, marked “no slip”.",
           "save": "Save", "savescan": "Save, then scan the slip", "last": "Last", "pehle": "before", "baad": "after", "noslipw": "no slip",
           "notset": "The genset is not set yet.", "page": "The genset's page — fuel by month",
           "saved": "Saved — %s L, %s, %s.", "slip_on": " Slip attached.",
           "e_future": "A date ahead of today cannot be taken.", "e_litres": "Enter the litres (for example 20).",
           "e_rupees": "Enter the amount (for example 1860).", "e_pct": "Tank % must be between 0 and 100.",
           "e_before": "Enter the tank % before the refill.", "e_after": "Enter the tank % after the refill.",
           "e_type": "Only a photo or a PDF can be the slip.", "e_big": "The slip file is too big (up to 12 MB).",
           "scan_title": "Scan the fuel slip"},
    "hi": {"lang": "hi", "sub": "tank bhara to yahan likhein", "day": "Kab bhara? (date)", "litres": "Kitna litre", "rupees": "Kitne rupaye",
           "before": "Bharne se PEHLE tank kitna tha (%)", "after": "Bharne ke BAAD tank (%)", "source": "Kahan se (pump / drum)",
           "choose": "— chunein —", "sources": SOURCES,
           "file": "Fuel slip — file chunein (photo / PDF)", "noslip": "slip nahi hai? — bina slip bhi save hoga, “no slip” likha rahega",
           "save": "Save", "savescan": "Save karke slip scan karein", "last": "Pichhla", "pehle": "pehle", "baad": "baad",
           "noslipw": "no slip", "notset": "Genset abhi set nahi hai — Dr sahab ko batayein.", "page": "Genset ka page — mahine ka fuel",
           "saved": "Save ho gaya — %s L, %s, %s.", "slip_on": " Slip lag gayi.",
           "e_future": "Aage ki date nahi chalegi.", "e_litres": "Litre sahi likhein (jaise 20).", "e_rupees": "Rupaye sahi likhein (jaise 1860).",
           "e_pct": "Tank % 0 se 100 ke beech likhein.", "e_before": "Bharne se pehle tank kitne % tha — likhein.",
           "e_after": "Bharne ke baad tank kitne % hai — likhein.", "e_type": "Slip ki photo ya PDF hi chalegi.",
           "e_big": "Slip ki file bahut badi hai (12 MB tak).", "scan_title": "Fuel slip scan karein"},
}


def fuel_words(role=None):
    role = _role() if role is None else role
    return FUEL_WORDS["en" if role == "owner" else "hi"]


def _save_slip(f, w=None):
    import os as _os
    import uuid as _uuid
    w = w or FUEL_WORDS["hi"]
    if f is None or not (f.filename or "").strip():
        return ""
    ext = _os.path.splitext(f.filename.lower())[1]
    if ext not in SLIP_EXT:
        raise Refused(w["e_type"])
    data = f.read(SLIP_MAX + 1)
    if not data:
        return ""
    if len(data) > SLIP_MAX:
        raise Refused(w["e_big"])
    d = _os.path.join(AR.UPLOAD_DIR, "rm_fuel")
    _os.makedirs(d, exist_ok=True)
    name = "rm_fuel/%s%s" % (_uuid.uuid4().hex, ext)
    with open(_os.path.join(AR.UPLOAD_DIR, name), "wb") as fh:
        fh.write(data)
    return name


FUEL_TPL = """<!doctype html><html lang={{w.lang}}><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Genset diesel</title>
<style>body{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#F4F4F0;color:#1C1C1A}.w{max-width:440px;margin:0 auto;padding:14px}
h2{margin:4px 0}.sub{font-size:13px;color:#5A5A55}label{display:block;margin:10px 0 0;font-size:15px}input,select{display:block;width:100%;box-sizing:border-box;font-size:17px;padding:9px;margin-top:4px;border:1px solid #CFCFC8;border-radius:8px;background:#fff}
.two{display:flex;gap:10px}.two label{flex:1}
button{width:100%;font-size:18px;padding:12px;margin:14px 0 0;border:0;border-radius:10px;background:#0B5F5F;color:#fff}button.alt{background:#fff;color:#0B5F5F;border:2px solid #0B5F5F}
.note{border-radius:8px;padding:10px 12px;margin:8px 0;font-size:15px}.ok{background:#E6F2EE;color:#0E5A45}.bad{background:#FDE8E1;color:#8F2D0E}</style></head>
<body><div class=w><h2>Genset diesel</h2><p class=sub>{{gname}} · {{w.sub}}</p>
{% if msg %}<div class="note {{cls}}">{{msg}}</div>{% endif %}
{% if not gid %}<div class="note bad">{{w.notset}}</div>{% else %}
<form method=post enctype=multipart/form-data>
<label>{{w.day}}<input type=date name=day value="{{f.day}}" max="{{today}}" required></label>
<div class=two><label>{{w.litres}}<input name=litres inputmode=decimal value="{{f.litres}}" required></label>
<label>{{w.rupees}}<input name=rupees inputmode=numeric value="{{f.rupees}}" required></label></div>
<div class=two><label>{{w.before}}<input name=before_pct type=number min=0 max=100 step=1 inputmode=numeric value="{{f.before_pct}}" required></label>
<label>{{w.after}}<input name=after_pct type=number min=0 max=100 step=1 inputmode=numeric value="{{f.after_pct}}" required></label></div>
<label>{{w.source}}<select name=source><option value="">{{w.choose}}</option>{% for k, x in w.sources %}<option value="{{k}}"{{' selected' if f.source==k}}>{{x}}</option>{% endfor %}</select></label>
<label>{{w.file}}<input type=file name=slip accept="image/*,application/pdf"></label>
<p class=sub>{{w.noslip}}</p>
<button name=go value=save>{{w.save}}</button>
<button name=go value=scan class=alt>📷 {{w.savescan}}</button></form>{% endif %}
{% if last %}<p class=sub>{{w.last}}: {{last}}</p>{% endif %}
{% if owner_link %}<p class=sub><a href="{{owner_link}}">{{w.page}}</a></p>{% endif %}</div></body></html>"""

FUEL_BLANK = {"day": "", "litres": "", "rupees": "", "before_pct": "", "after_pct": "", "source": ""}


def _may_slip(db, r):
    """A refill's slip may be added later by the owner, or by the person who entered it, while it has none."""
    return r is not None and not r["voided_at"] and not r["slip_file"] and (_owner() or (r["by_whom"] or "") == (_who() or "?"))


def page_fuel():
    db = AR.get_db()
    if not may_fuel(db):
        return "Yeh screen Dr sahab ke switch on karne par khulegi.", 403
    w = fuel_words()
    g0 = genset(db)
    today = _today()
    f = dict(FUEL_BLANK, day=today.isoformat())
    msg, cls = "", ""
    sv = _int(request.args.get("saved") or "", 1)
    if request.method == "GET" and sv:                                    # back from the slip scan (or a Save)
        r = db.execute("SELECT * FROM rm_fuel WHERE id=? AND voided_at=''", (sv,)).fetchone()
        if r is not None:
            msg, cls = (w["saved"] % ("%g" % r["litres"], rs(r["rupees"]), dmy(r["day"]))) + (w["slip_on"] if r["slip_file"] else ""), "ok"
    if request.method == "POST" and g0 is not None:
        fm = request.form
        f.update({k: (fm.get(k) or "").strip() for k in FUEL_BLANK})
        try:
            day = iso(f["day"]) or today.isoformat()
            if day > today.isoformat():
                raise Refused(w["e_future"])
            lit = _num(f["litres"])
            if not lit or lit > 1000:
                raise Refused(w["e_litres"])
            rup = _num(f["rupees"])
            if not rup or rup > 1000000:
                raise Refused(w["e_rupees"])
            before = _pct(f["before_pct"], w["e_pct"])
            if before is None:
                raise Refused(w["e_before"])
            after = _pct(f["after_pct"], w["e_pct"])
            if after is None:
                raise Refused(w["e_after"])
            src = f["source"] if f["source"] in SOURCE_WORD else ""
            slip = _save_slip(request.files.get("slip"), w)
            fid = db.execute("INSERT INTO rm_fuel(asset_id, asset_created_at, day, litres, rupees, tank_before, tank_after, source, slip_file, "
                             "by_whom, by_role, at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                             (g0["id"], g0["created_at"] or "", day, lit, rup, before, after, src, slip, _who() or "?", _role(), _now())).lastrowid
            _audit(db, None, "fuel_added", {"fuel": fid, "asset": g0["id"], "day": day, "litres": lit, "rupees": rup, "slip": bool(slip)})
            db.commit()
            if fm.get("go") == "scan" and not slip:
                return redirect(url_for("s1077_scan", fid=fid))
            msg, cls = (w["saved"] % (("%g" % lit), rs(rup), dmy(day))) + (w["slip_on"] if slip else ""), "ok"
            f = dict(FUEL_BLANK, day=today.isoformat())
        except Refused as e:
            db.rollback()
            msg, cls = str(e), "bad"
    last = ""
    if g0 is not None:
        lr = fuel_rows(db, g0["id"])
        if lr:
            r = lr[0]
            last = "%s · %g L · %s · %s %s → %s %s%s" % (dmy(r["day"]), r["litres"], rs(r["rupees"]), w["pehle"], tank_word(r["tank_before"]),
                                                       w["baad"], tank_word(r["tank_after"]), "" if r["slip_file"] else " · " + w["noslipw"])
    return render_template_string(FUEL_TPL, f=f, w=w, msg=msg, cls=cls, today=today.isoformat(), last=last,
                                  gid=g0["id"] if g0 is not None else None, gname=(g0["name"] if g0 is not None else ""),
                                  owner_link=(url_for("asset_view", aid=g0["id"]) if (g0 is not None and _role() in ("owner", "manager")) else ""))


def fuel_scan(fid):
    """The slip of a refill just saved, through the scan app's own scanner (scanner_widget.js, used as the asset pages use it)."""
    db = AR.get_db()
    r = db.execute("SELECT * FROM rm_fuel WHERE id=?", (fid,)).fetchone()
    if not may_fuel(db) or r is None:
        abort(404)
    if not _may_slip(db, r):
        return redirect(url_for("s1072_fuel") + "?saved=%d" % fid)
    w = fuel_words()
    cfg = {"title": w["scan_title"], "uploadUrl": url_for("s1077_slip", fid=fid), "fileField": "file", "uploadFields": {},
           "nameBase": "Diesel_slip_" + (r["day"] or ""), "backUrl": url_for("s1072_fuel") + "?saved=%d" % fid,
           "allowIdCard": False, "allowBatch": False}
    widget_url = url_for("scanner_widget_js") + "?v=" + str(AR._widget_version())
    return AR.page(AR.SCAN_TPL, config=cfg, widget_url=widget_url)


def fuel_slip_add(fid):
    """The scanner's upload (or any later slip) for a refill with none: kept as the refill's slip."""
    db = AR.get_db()
    r = db.execute("SELECT * FROM rm_fuel WHERE id=?", (fid,)).fetchone()
    if not may_fuel(db) or r is None:
        abort(404)
    back = url_for("s1072_fuel") + "?saved=%d" % fid
    if not _may_slip(db, r):
        return redirect(back)
    try:
        name = _save_slip(request.files.get("file"), fuel_words())
    except Refused:
        return redirect(back)
    if name:
        n = db.execute("UPDATE rm_fuel SET slip_file=? WHERE id=? AND slip_file='' AND voided_at=''", (name, fid)).rowcount
        if n:
            _audit(db, None, "fuel_slip_added", {"fuel": fid})
        db.commit()
    return redirect(back)


'''
rm = region(rm, "def _pct(v):\n", "def fuel_slip(fid):\n", NEW, "fuel block")
rm = edit(rm, '''    app.add_url_rule("/rm/fuel/<int:fid>/void", "s1072_void", cr(_gate(_owner_only(fuel_void))), methods=["POST"])''',
          '''    app.add_url_rule("/rm/fuel/<int:fid>/void", "s1072_void", cr(_gate(_owner_only(fuel_void))), methods=["POST"])
    app.add_url_rule("/rm/fuel/<int:fid>/scan", "s1077_scan", cr(fuel_scan))                                   # S1077: the slip by the scanner
    app.add_url_rule("/rm/fuel/<int:fid>/slip", "s1077_slip", cr(fuel_slip_add), methods=["POST"])''', "mount")

os.makedirs(TO, exist_ok=True)
raw = rm.encode("utf-8")
open(os.path.join(TO, "rm.py"), "wb").write(raw)
print("%-18s %s -> %s" % ("rm.py", PINS["rm.py"], hashlib.md5(raw).hexdigest()[:8]))
