

# ================================================================ S1150 (S641, 07-Dec-2026; mock-up v6 FINAL): INSIDE AAJ KA KAAM the person's
# own morning lines sit at the very top ("Sabse pehle -- Subah ki entry"), drawn in the person's browser from the card's own door
# (/finance/subah/api/card, S1145) -- nothing counted twice, nothing locked: the list below is exactly as before. The page is the
# same file; one small script is added to what this module serves. THE SEVEN OLD LINES doing the card's job default to OFF in the seed
# (his panel shows them off with their switch; nothing is saved, so the two panels stay unedited and a later kit's new line still
# arrives ON; a panel he has saved keeps his own switches). A fault here: Aaj ka kaam as before, and said.
S1150_OFF = ("reception.xray_film_count", "shavez.xray_film_count", "alisha.counter_sheet", "rec.docterz_morning", "alisha.xray_photo",
             "alisha.check_blood", "shavez.procroom_morning")
_s1150_seed_was = seed_people


def seed_people():
    """S1150: the seed's people, the seven lines the morning card now does switched off by default."""
    out = _s1150_seed_was()
    for p in out:
        for ln in p.get("lines") or []:
            if ln.get("id") in S1150_OFF:
                ln["on"] = False
    return out
S1150_JS = r"""<script>/* S1150 */(function(){
var L=document.getElementById('list');if(!L||document.getElementById('s1150box'))return;
var q=new URLSearchParams(location.search).get('as')||'',M={shivani:'reception',alisha:'reception',reception:'reception',shavez:'shavez'};
fetch('/finance/subah/api/card'+(q?('?as='+encodeURIComponent(M[q]||q)):''),{credentials:'same-origin',cache:'no-store'})
.then(function(r){return r.ok?r.json():null;}).then(function(j){
 var c=j&&j.ok&&j.card;if(!c||!c.open||!c.on||!c.lines||!c.lines.length)return;
 var left=c.total-c.done,b=document.createElement('div');b.id='s1150box';
 b.style.cssText='background:#fff;border:2px solid #0B5F5F;border-radius:12px;padding:10px 12px;margin:0 0 12px';
 var h=document.createElement('div');h.style.cssText='font-weight:700;font-size:17px;color:#0B5F5F;margin-bottom:6px';
 h.textContent='Sabse pehle — Subah ki entry'+(left?(' · '+left+' baaki'):' ✓');b.appendChild(h);
 c.lines.forEach(function(s){var d=document.createElement('div');d.style.cssText='padding:4px 0;font-size:15px;border-top:1px solid #eef2f4;'+(s.done?'color:#2e8b57':(s.late?'color:#c0392b;font-weight:600':''));
  d.textContent=(s.done?'✓ ':(s.late?'! ':'○ '))+s.hi+(s.done&&s.words?(' — '+s.words):(s.done?'':(' · '+(s.carried?s.day.split('-').reverse().slice(0,2).join('-'):(s.due+' tak')))));b.appendChild(d);});
 c.lines.forEach(function(s,i){if(s.done||!s.fetch)return;fetch(s.fetch,{credentials:'same-origin'}).then(function(r){return r.ok?r.json():null;}).then(function(k){
  if(!k||k.open!==0)return;fetch('/finance/subah/api/seen',{method:'POST',headers:{'Content-Type':'application/json'},credentials:'same-origin',body:JSON.stringify({day:s.day,line:s.key,open:0})}).catch(function(){});
  var row=b.children[i+1];if(row){row.textContent='\u2713 '+s.hi;row.style.color='#2e8b57';}left--;h.textContent='Sabse pehle \u2014 Subah ki entry'+(left?(' \u00b7 '+left+' baaki'):' \u2713');}).catch(function(){});});
 var a=document.createElement('a');a.href='/finance/subah';a.textContent='Subah ki entry kholiye →';
 a.style.cssText='display:inline-block;margin-top:8px;padding:8px 12px;border-radius:8px;background:#0B5F5F;color:#fff;text-decoration:none;font-weight:600';
 b.appendChild(a);var t=document.getElementById('alldone')||L;t.parentNode.insertBefore(b,t);
}).catch(function(){});})();</script>"""
_s1150_init_was = init


def init(app, db_getter, require_fn, current_user_fn):
    """Mount only; touches no database (F-303). S1150: everything before, then the morning box on the list page."""
    import sys as _sys_s1150                                           # noqa: PLC0415
    out = _s1150_init_was(app, db_getter, require_fn, current_user_fn)
    try:
        vf = app.view_functions.get("aaj_kaam.aaj_page")
        if vf is None:
            raise RuntimeError("aaj_kaam.aaj_page not found")

        def _s1150_page(*a, **k):
            r = vf(*a, **k)
            try:
                if getattr(r, "status_code", 0) == 200 and getattr(r, "mimetype", "") == "text/html":
                    html = r.get_data(as_text=True)
                    if html.count("</body>") == 1 and "/* S1150 */" not in html:
                        r.set_data(html.replace("</body>", S1150_JS + "</body>", 1))
            except Exception:                                          # noqa: BLE001 -- the page as it was
                pass
            return r
        _s1150_page.__name__ = vf.__name__
        app.view_functions["aaj_kaam.aaj_page"] = _s1150_page
        print("aaj_kaam morning box S1150", file=_sys_s1150.stderr)
    except Exception as _ex_s1150:                                     # noqa: BLE001 -- Aaj ka kaam as it was, and said
        print("aaj_kaam morning box NOT added S1150: %s" % _ex_s1150, file=_sys_s1150.stderr)
    return out
