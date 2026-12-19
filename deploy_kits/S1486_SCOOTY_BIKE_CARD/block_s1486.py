# ====================================================================================================== S1486_SCOOTY_BIKE_CARD
# The owner's 'Build' 10:29 IST 19-Dec-2026 on https://claude.ai/artifact/LD83Pc1qfG2kyczabUNGMk (the specification): the staff screen
# /rm/vehicles/log, the same for Shivani, Alisha, the reception login and Shavez (Roman Hinglish), English for the owner.
#   * heading "Scooty aur Bike"; the bike's morning meter alone with its own Save; saved = a green box with the reading and the time, 'Badlein' the same day;
#   * petrol by taps: Scooty / Bike buttons, 'Nahi bhara' or 'Haan, bhara', Aaj / Kal, Rs 100 / 200 / 300 / Aur; 'Aaj dono mein petrol nahi bhara' = one tap;
#   * 'Nahi bhara' is written by the morning card's OWN door (/finance/subah/api/answer, the parent's morning_entry.py: one writer), and the late / done words
#     are read from its card (/finance/subah/api/card) in the person's browser; a missed day still open on that card stands below with its date;
#   * a saved form answers with a redirect: a refresh never writes it a second time.
# It REPLACES S1124's page_staff + STAFF_TPL and S1153's re-binding of them (S1153's checks of the meter and the money are kept word for word).
K22 = "S1486"
STAFF_WORDS["en"].update(title="Scooty and Bike", petrol="Petrol", left="not told yet", late="late", no="Not filled", yes="Yes, filled", both="No petrol in either today",
                         ask="%s — petrol filled?", other="Other", change="Change", m_saved="Saved", all_done="Today's petrol is recorded",
                         net="Not saved. Tap again.", preview="Staff write this", past="%s · %s — petrol filled?", e_empty="Type the amount.")
STAFF_WORDS["hi"].update(title="Scooty aur Bike", petrol="Petrol", left="baaki", late="late", no="Nahi bhara", yes="Haan, bhara", both="Aaj dono mein petrol nahi bhara",
                         ask="%s mein petrol bhara?", other="Aur", change="Badlein", m_saved="Saved", all_done="Aaj ka petrol likh diya",
                         net="Save nahi hua — dobara dabaiye.", preview="Staff likhte hain", past="%s · %s — petrol bhara?", e_empty="Rupaye likhiye.")
S1486_JS_WORDS = ("left", "late", "no", "yes", "both", "ask", "other", "all_done", "net", "preview", "past", "e_empty")
STAFF_TPL = """<!doctype html><html lang={{w.lang}}><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>{{w.title}}</title>
<style>body{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#F4F4F0;color:#1C1C1A}.w{max-width:440px;margin:0 auto;padding:14px 16px 28px;box-sizing:border-box}
[hidden]{display:none!important}.sub{font-size:13px;color:#5A5A55}h2{margin:2px 0 12px;font-size:24px}h3{margin:0 0 10px;font-size:19px}.lb{display:block;font-size:16px;font-weight:700;margin:0 0 6px}
.w button{font-family:inherit;font-size:17px;font-weight:700;min-height:50px;border-radius:10px;border:2px solid #1f3864;background:#fff;color:#1f3864;padding:6px;margin:0;width:100%;cursor:pointer}
.w button.on,.w button.p{background:#1f3864;color:#fff}.w input.t{font-size:18px;box-sizing:border-box;width:100%;min-height:50px;padding:0 12px;border:1px solid #8b8b84;border-radius:10px;background:#fff;color:#1C1C1A}
.mr{display:flex;gap:8px}.mr .t{flex:1 1 auto;min-width:0}.mr button{flex:0 0 88px}.ms{display:flex;align-items:center;gap:10px;border:2px solid #2F7A62;border-radius:10px;background:#E6F2EE;color:#0E5A45;padding:5px 7px 5px 14px}
.ms b{font-size:22px}.ms span{flex:1;font-size:15px;font-weight:700}.w .ms button{width:auto;min-height:44px;padding:0 12px;border:1px solid #0E5A45;color:#0E5A45;font-size:15px}
hr{border:0;border-top:1px solid #DEDED8;margin:16px 0}.g2{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:8px}.g4{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}
.w button.v{min-height:76px;border-radius:12px;font-size:20px}.w button.v small{display:block;font-size:14px;margin-top:4px;color:#A5281B}.w button.v.d{background:#E6F2EE;border-color:#2F7A62;color:#0E5A45}
.w button.v.d small{color:#0E5A45}.w button.v.n small{color:#5A5A55}.w button.v.on{background:#1f3864;border-color:#1f3864;color:#fff}.w button.v.on small{color:#fff}
.pn{background:#fff;border:1px solid #CFCFC8;border-radius:14px;padding:14px;margin-top:12px}.pn b.q{display:block;font-size:17px;margin:0 0 10px}.pn b.s{display:block;font-size:15px;margin:14px 0 6px}.w .mt{margin-top:10px}
.note{border-radius:10px;padding:11px 14px;margin:10px 0 0;font-size:16px}.ok{background:#E6F2EE;color:#0E5A45;font-weight:700}.bad{background:#FDE8E1;color:#8F2D0E}.off{background:#FFF4E5;color:#8a4b00;font-size:13px}</style></head>
<body><div class=w>{% if not on %}<div class="note off">{{w.off}}</div>{% endif %}<h2>{{w.title}}</h2>
{% if bike %}<label class=lb for=mt>{{w.meter}}</label>
{% if mr and not mbad %}<div class=ms id=ms><b>{{mr.n}}</b><span>✓ {{w.m_saved}} · {{mr.at}}</span><button type=button id=mc>{{w.change}}</button></div>{% endif %}
<form method=post id=mf action="{{self}}"{{' hidden' if mr and not mbad}}><div class=mr><input class=t id=mt name=meter inputmode=numeric autocomplete=off value="{{f.meter}}" placeholder="{{w.meter_ph}}" required><button class=p name=go value=meter>{{w.save}}</button></div></form>
{% if mbad %}<div class="note bad">{{mbad}}</div>{% endif %}<hr>{% endif %}
<h3>{{w.petrol}}</h3>{% if msg %}<div class="note {{cls}}" style="margin:0 0 10px">{{msg}}</div>{% endif %}
<div class=g2>{% for v in two %}<button type=button class="v n" data-veh="{{v.vkey}}">{{v.name}}<small>…</small></button>{% endfor %}</div>
<button type=button class=mt id=both hidden>{{w.both}}</button><div class="note bad" id=er hidden></div>
<div class=pn id=pn hidden><b class=q id=q></b><div class=g2><button type=button id=no>{{w.no}}</button><button type=button id=yes>{{w.yes}}</button></div>
<form method=post id=pf action="{{self}}" hidden><input type=hidden name=vkey id=fv><input type=hidden name=kab id=fk><b class=s>{{w.kab}}</b>
<div class=g2><button type=button data-kab=aaj>{{w.aaj}} · {{d_aaj}}</button><button type=button data-kab=kal>{{w.kal}} · {{d_kal}}</button></div><b class=s>{{w.rupees}}</b>
<div class=g4><button type=button data-rup=100>100</button><button type=button data-rup=200>200</button><button type=button data-rup=300>300</button><button type=button data-rup="">{{w.other}}</button></div>
<input class="t mt" name=rupees id=fr inputmode=numeric autocomplete=off placeholder="{{w.rupees_ph}}" aria-label="{{w.rupees}}" hidden>
<button class="p mt" name=go value=save>{{w.save}}</button><button class=mt name=go value=scan>{{w.savescan}}</button></form></div>
<div id=old></div><div class="note ok" id=all hidden>✓ {{w.all_done}}</div>
{% if owner_link %}<p class=sub><a href="{{owner_link}}">{{w.page}} ›</a></p>{% endif %}</div>
<script>(function(){var S={{st|tojson}},W=S.w,CARD=null,SEL='',FILL=false,KAB=S.kab,RS=S.rs;
function $(i){return document.getElementById(i);}function all(q){return Array.prototype.slice.call(document.querySelectorAll(q));}
var V=all('.w [data-veh]'),N={};V.forEach(function(b){N[b.dataset.veh]=b.firstChild.nodeValue;});
function ln(k,d){return ((CARD&&CARD.open&&CARD.on!==false&&CARD.lines)||[]).filter(function(x){return x.key===k&&x.day===(d||S.today);})[0];}
function say(k){var x=ln(k),w=(x&&x.words)||'',r=/^Rs [\\d,]+/.exec(w),t=/\\d\\d:\\d\\d/.exec(w);
 if(x&&x.done)return {d:1,t:'✓ '+(r?r[0]:W.no)+(t?' · '+t[0]:'')};if(S.fills[k])return {d:1,t:'✓ '+S.fills[k]};
 if(x)return {d:0,l:x.late,t:x.late?W.late:W.left};return {d:0,t:CARD===null?'…':''};}
function err(t){$('er').hidden=!t;$('er').textContent=t||'';}
function paint(){var done=0,can=0;V.forEach(function(b){var k=b.dataset.veh,s=say(k),on=SEL===k;done+=s.d;if(ln(k)&&!s.d)can++;b.className='v'+(on?' on':(s.d?' d':(s.l?'':' n')));b.setAttribute('aria-pressed',on);b.lastChild.textContent=s.t;});
 $('both').hidden=!!SEL||V.length<2||can<V.length;$('all').hidden=!!SEL||done<V.length;$('pn').hidden=!SEL;
 if(SEL){var x=ln(SEL,KAB==='kal'&&S.past?S.past:'');$('q').textContent=W.ask.replace('%s',N[SEL]);$('no').hidden=!x||x.done;$('yes').className=FILL?'on':'';$('pf').hidden=!FILL;$('fv').value=SEL;$('fk').value=KAB;
  all('#pf [data-kab]').forEach(function(b){b.className=b.dataset.kab===KAB?'on':'';});var q=['100','200','300'].indexOf(RS)<0;all('#pf [data-rup]').forEach(function(b){b.className=(q?b.dataset.rup==='':b.dataset.rup===RS)?'on':'';});
  $('fr').hidden=!q;if(!q)$('fr').value=RS;}
 var o=$('old');o.textContent='';if(!SEL)((CARD&&CARD.open&&CARD.on!==false&&CARD.lines)||[]).forEach(function(x){if(x.done||x.day===S.today||!N[x.key])return;var p=document.createElement('div');p.className='pn';
  var b=document.createElement('b');b.className='q';b.textContent=W.past.replace('%s',N[x.key]).replace('%s',x.day.slice(8)+'-'+x.day.slice(5,7));p.appendChild(b);var g=document.createElement('div');g.className='g2';
  var n=document.createElement('button');n.type='button';n.textContent=W.no;n.onclick=function(){nahi([[x.key,x.day]],n);};g.appendChild(n);
  if(x.day===S.yday){var y=document.createElement('button');y.type='button';y.textContent=W.yes;y.onclick=function(){SEL=x.key;FILL=true;KAB='kal';RS='200';S.past=x.day;err('');paint();$('pn').scrollIntoView({block:'center'});};g.appendChild(y);}
  p.appendChild(g);o.appendChild(p);});}
function load(){return fetch('/finance/subah/api/card'+(S.own?'?as=reception':''),{credentials:'same-origin'}).then(function(r){return r.ok?r.json():null;}).catch(function(){return null;}).then(function(d){CARD=(d&&d.ok&&d.card)||false;paint();});}
var BUSY=false;
function nahi(L,b){if(BUSY)return;err('');if(S.own){err(W.preview);return;}BUSY=true;b.disabled=true;var bad='';
 (function next(i){if(i>=L.length){BUSY=false;b.disabled=false;if(!bad){SEL='';FILL=false;KAB='aaj';S.past='';}err(bad);load();return;}
  fetch('/finance/subah/api/answer',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({line:L[i][0],day:L[i][1],answer:'nahi'})})
   .then(function(r){return r.json();}).catch(function(){return null;}).then(function(x){if(!(x&&(x.ok||x.error==='already_done')))bad=(x&&x.message)||W.net;next(i+1);});})(0);}
V.forEach(function(b){b.onclick=function(){var k=b.dataset.veh;err('');if(SEL===k)SEL='';else{SEL=k;FILL=!(ln(k)&&!ln(k).done)&&CARD!==null;KAB=S.kab;RS='200';S.past='';}paint();};});
$('both').onclick=function(){nahi(V.map(function(b){return [b.dataset.veh,S.today];}),$('both'));};
$('no').onclick=function(){nahi([[SEL,KAB==='kal'&&S.past?S.past:S.today]],$('no'));};$('yes').onclick=function(){FILL=true;err('');paint();};
all('#pf [data-kab]').forEach(function(b){b.onclick=function(){KAB=b.dataset.kab;paint();};});
all('#pf [data-rup]').forEach(function(b){b.onclick=function(){RS=b.dataset.rup;if(!RS){$('fr').value='';}paint();if(!RS)$('fr').focus();};});
$('fr').oninput=function(){err('');};var SENT=false;$('pf').onsubmit=function(){if(SENT)return false;if(!$('fr').value.trim()){err(W.e_empty);return false;}SENT=true;return true;};
if($('mf')){var MS=false;$('mf').onsubmit=function(){if(MS)return false;MS=true;return true;};}
window.addEventListener('pageshow',function(e){SENT=false;MS=false;if(e.persisted)load();});
if($('mc'))$('mc').onclick=function(){$('ms').hidden=true;$('mf').hidden=false;$('mt').focus();};
if(S.sel&&N[S.sel]){SEL=S.sel;FILL=!!S.fill;if(FILL&&['100','200','300'].indexOf(RS)<0)$('fr').value=RS;}paint();load().then(function(){var x=SEL&&!FILL&&ln(SEL);if(x&&x.done){SEL='';paint();}});})();</script></body></html>"""


def _s1153_saved_word(w, name, rupees, day, today):
    if day and day != today:
        return w["saved_f_kal"] % (name, rs(rupees), dmy(day)[:5])
    return w["saved_f"] % (name, rs(rupees))


def page_staff():
    """The staff screen (S1486): the bike's meter of today; petrol dated today or yesterday. 'Nahi bhara' goes to the morning card's own door."""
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
    msg, cls, mbad, fill = "", "", "", False
    pick = (request.args.get("v") or "").strip()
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
        at_meter = False
        try:
            said, fid = False, None
            if f["meter"] and bike is not None:
                at_meter = True
                try:
                    mt = float(f["meter"].replace(",", ""))
                except ValueError:
                    raise Refused(w["e_meter"])
                if not 0 <= mt <= 9999999:                            # 'nan' and 'inf' are refused with the rest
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
                said, at_meter = True, False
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
                said = True
            if not said:
                raise Refused(w["nothing"])
            db.commit()
            if fm.get("go") == "scan" and fid:
                return redirect(url_for("s1124_scan", fid=fid))
            return redirect(url_for("s1124_log") + ("?saved=%d" % fid if fid else ""))
        except Refused as e:
            db.rollback()
            if at_meter:
                mbad = str(e)
            else:
                msg, cls, pick, fill = str(e), "bad", f["vkey"], True
    mr = None
    if bike is not None:
        r = db.execute("SELECT meter, at FROM rm_vreading WHERE vehicle_id=? AND day=? AND source='meter' AND voided_at=''", (bike["id"], today)).fetchone()
        if r is not None:
            mr = {"n": rs(r["meter"]).replace("Rs ", ""), "at": str(r["at"] or "")[11:16]}
            f["meter"] = f["meter"] or "%d" % r["meter"]
    fills = {}
    for r in db.execute("SELECT v.vkey, SUM(f.rupees) AS s, MAX(f.at) AS at FROM rm_vfuel f JOIN rm_vehicle v ON v.id=f.vehicle_id "
                        "WHERE v.wheels='two' AND f.day=? AND f.voided_at='' GROUP BY v.vkey", (today,)):
        fills[r["vkey"]] = "%s · %s" % (rs(r["s"]), str(r["at"] or "")[11:16])
    st = {"w": {k: w[k] for k in S1486_JS_WORDS}, "own": _role() == "owner", "today": today, "yday": kal, "past": "", "sel": pick, "fill": fill,
          "kab": f["kab"], "rs": f["rupees"] or "200", "fills": fills}
    return render_template_string(STAFF_TPL, w=w, f=f, msg=msg, cls=cls, mbad=mbad, mr=mr, two=two, bike=bike, st=st, on=staff_on(db), self=url_for("s1124_log"),
                                  d_aaj=dmy(today)[:5], d_kal=dmy(kal)[:5], owner_link=(url_for("s1120_vehicles") if _owner() or may_see(db) else ""))


def void_s1486(db_path, dry=False):
    """The data step, once: the bike's meter reading of 08-12-2026 leaves every page and count (voided, its row kept). His word 10:18 IST 19-Dec-2026."""
    db = sqlite3.connect(db_path, timeout=20)
    db.row_factory = sqlite3.Row
    try:
        rows = db.execute("SELECT r.id, r.meter FROM rm_vreading r JOIN rm_vehicle v ON v.id=r.vehicle_id WHERE v.vkey='bike' AND r.day='2026-12-08' "
                          "AND r.source='meter' AND r.voided_at=''").fetchall()
        if not rows:
            return "bike reading of 08-12-2026: none live -- nothing written"
        if len(rows) != 1:
            return "STOP: %d live bike readings of 08-12-2026" % len(rows)
        if dry:
            return "bike reading of 08-12-2026: 1 to void"
        db.execute("UPDATE rm_vreading SET voided_at=?, voided_by='owner (S1486)' WHERE id=? AND voided_at=''", (_now(), rows[0]["id"]))
        _audit(db, None, "vmeter_voided", {"reading": rows[0]["id"], "day": "2026-12-08", "meter": rows[0]["meter"], "by": "S1486, the owner's word"})
        db.commit()
        return "bike reading of 08-12-2026: voided (id %d)" % rows[0]["id"]
    finally:
        db.close()
