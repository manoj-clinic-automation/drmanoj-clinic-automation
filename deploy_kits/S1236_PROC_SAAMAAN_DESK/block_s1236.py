

# ====================================================================================================== S1236_PROC_SAAMAAN_DESK
# The owner, 17:51-17:59 IST 12-Dec-2026 ('Proc plan final, proceed'): a procedure's saamaan is filled the SAME DAY, by Shavez and by
# him -- from the slips desk (the parent's /finance/slips/desk), where the slip is made: each X-ray/Proc slip with a procedure gets a
# 'Saamaan' tap that opens Kal ke procedures on THAT slip alone (the same panel, the same Save, the same rules), and the desk's strip
# says 'Saamaan baaki N'. Kal ke procedures stays the next morning's catch-up; his Procedure room page gets 'Fill now'.
#   _day_arg          today is now a day the screen opens on (never a day after today)
#   morning_page      ?slip=<slip id> shows that slip alone (its ref the only one the Save writes); ?back=<a path on this site>
#   morning_save      a Save from one slip goes back to where it was opened (the desk), its words flashed as before
#   GET /procroom/morning/api/day?day=   {ok, slips: {slip id: 'todo' | 'filled'}, todo_n} -- read only; the owner, a manager while
#                     the screen is on for the staff (the same gate as /api/open)
#   GET /procroom/desk.js                 the desk's script (the parent's page includes it): the tap and the strip; nothing else
#   his page          'Fill now' above Start here: today's slips still to fill and the earlier days, each a link
# One block, appended; nothing above it is changed. Absent, everything is as before.
K_S1236 = "S1236"
_s1236_day_arg_was = _day_arg
_s1236_page_was = morning_page
_s1236_save_was = morning_save
_s1236_init_was = init
MORNING_TPL = MORNING_TPL.replace(
    '<h2 style="margin-bottom:4px">Kal ke procedures — {{dmy(v.day)}}, {{v.wd}}</h2>',
    '<h2 style="margin-bottom:4px">{% if v.only %}Saamaan — slip {{v.only}}{% else %}Kal ke procedures{% endif %} — {{dmy(v.day)}}, {{v.wd}}</h2>'
    '{% if v.only %}<p style="margin:0 0 8px"><a href="{{v.back or url_for(\'s637_morning\', day=v.day)}}">‹ Wapas</a></p>{% endif %}', 1)
MORNING_TPL = MORNING_TPL.replace(
    '<form method=post action="{{url_for(\'s637_save\')}}"><input type=hidden name=day value="{{v.day}}">',
    '<form method=post action="{{url_for(\'s637_save\')}}"><input type=hidden name=day value="{{v.day}}">'
    '{% if v.only %}<input type=hidden name=only value="{{v.only}}"><input type=hidden name=back value="{{v.back}}">{% endif %}', 1)
PAGE_TPL = PAGE_TPL.replace(
    '<section class=box id=s831start aria-labelledby=s831sh>',
    '{{ s1236_fillnow() if s1236_fillnow is defined else \'\' }}<section class=box id=s831start aria-labelledby=s831sh>', 1)


def _s1236_back(v):
    """A path on this site only (the desk, this app) -- never another site."""
    v = str(v or "")
    if v.startswith("/") and not v.startswith("//") and "\\" not in v and len(v) < 300 and not re.search(r"[\s<>\"']", v):
        return v
    return ""


def _day_arg(v):                                                     # noqa: F811 -- S1236: today too
    d = _iso_day(v) if v else None
    if d and d == _today().isoformat():
        return d
    return _s1236_day_arg_was(v)


def _s1236_only(day, sid):
    """The morning view of one day with one slip alone (None when that slip is not on the day)."""
    db = AR.get_db()
    v = morning_view(db, day)
    one = [s for s in v["todo"] if s["ref"] == "xp:%d" % sid]
    if not one:
        return None
    v = dict(v)
    v["todo"], v["skipped"], v["behind"] = one, [], []
    v["only"] = one[0]["no"]
    return v


def morning_page():                                                  # noqa: F811 -- S1236: ?slip= one slip alone
    sid = request.args.get("slip") or ""
    if not sid.isdigit():
        return _s1236_page_was()
    gate = _staff_gate()
    if gate is not None:
        return gate
    day = _day_arg(request.args.get("day"))
    v = _s1236_only(day, int(sid))
    back = _s1236_back(request.args.get("back"))
    if v is None:
        return AR.page("<h2>Saamaan</h2><p class=muted>Yeh slip is din ke procedure slips mein nahi mili (ya Docterz mein nahi hai).</p>"
                       "{% if back %}<p><a href=\"{{back}}\">‹ Wapas</a></p>{% endif %}", back=back,
                       flow=AR._flow("Saamaan", back or url_for("s637_morning")))
    v["back"] = back
    return AR.page(MORNING_TPL, v=v, owner=_role() == "owner", dmy=_dmy, plain=_plain,
                   flow=AR._flow("Saamaan — slip %s" % v["only"], back or url_for("s637_morning", day=day)))


def morning_save():                                                  # noqa: F811 -- S1236: back to where one slip was opened
    only = request.form.get("only") or ""
    if not only:
        return _s1236_save_was()
    gate = _staff_gate()
    if gate is not None:
        return gate
    db = AR.get_db()
    day = _day_arg(request.form.get("day"))
    back = _s1236_back(request.form.get("back"))
    try:
        msg = save_morning(db, day, request.form)
        db.commit()
        ok = True
    except ValueError as e:
        db.rollback()
        msg, ok = str(e) + " Kuch save nahi hua.", False
    flash(msg)
    if ok and back:
        return redirect(back)
    sid = "".join(x for x in (request.form.getlist("refs") or [""])[0].split(":")[-1:] if x.isdigit())
    return redirect(url_for("s637_morning", day=day, slip=sid or None, back=back or None))


def day_door():
    """GET /procroom/morning/api/day?day= -- read only: each procedure slip of the day, 'todo' or 'filled' ('nahi hua' left out)."""
    try:
        u = AR.current_user()
    except Exception:                                                # noqa: BLE001
        u = None
    if not u:
        return _open_json({"ok": False, "why": "signed out"}, 401)
    role = u["role"] or ""
    if role not in ("owner", "manager"):
        return _open_json({"ok": False, "why": "refused"}, 403)
    db = AR.get_db()
    if role != "owner" and not morning_on(db):
        return _open_json({"ok": False, "why": "off for the staff"})
    d = _iso_day(request.args.get("day") or "") or _today().isoformat()
    if d > _today().isoformat():
        return _open_json({"ok": True, "day": d, "slips": {}, "todo_n": 0})
    v = morning_view(db, d)
    if not v["ok"]:
        return _open_json({"ok": False, "why": "slip book not read"}, 503)
    slips = {s["ref"].split(":")[1]: ("filled" if s["saved"] else "todo") for s in v["todo"]}
    return _open_json({"ok": True, "day": d, "slips": slips, "todo_n": sum(1 for x in slips.values() if x == "todo")})


DESK_JS = r"""(function(){var lx=document.getElementById('lx');if(!lx)return;var ds=document.getElementById('day');
var strip=document.createElement('div');strip.id='s1236strip';strip.style.cssText='margin:6px 0;font-weight:700;color:#8a4b00';
var miss=document.getElementById('missing');if(miss&&miss.parentNode){miss.parentNode.insertBefore(strip,miss.nextSibling);}
var st={},dayNow='',tmr=null;function dv(){return (ds&&ds.value)||'';}
function paint(){Array.prototype.forEach.call(lx.querySelectorAll('.lr[data-sid]'),function(r){var sid=r.getAttribute('data-sid'),s=st[sid],a=r.querySelector('a.s1236');
if(!s){if(a){a.parentNode.removeChild(a);}return;}
if(!a){a=document.createElement('a');a.className='s1236';a.style.cssText='display:inline-block;margin:4px 0 0 0;padding:6px 12px;border-radius:8px;font-weight:700;text-decoration:none;font-size:14px';var t=r.querySelector('.t')||r;t.appendChild(document.createElement('br'));t.appendChild(a);}
a.href='/scanapp/procroom/morning?day='+encodeURIComponent(dayNow)+'&slip='+encodeURIComponent(sid)+'&back='+encodeURIComponent('/finance/slips/desk?day='+dayNow);
if(s==='filled'){a.textContent='Saamaan ✓';a.style.background='#e7f4ea';a.style.color='#1e6b3a';}else{a.textContent='Saamaan';a.style.background='#fff4e5';a.style.color='#8a4b00';}});}
function load(){var d=dv();fetch('/scanapp/procroom/morning/api/day'+(d?'?day='+encodeURIComponent(d):''),{credentials:'same-origin'}).then(function(r){return r.json();}).then(function(j){
if(!j||!j.ok){st={};strip.textContent='';paint();return;}st=j.slips||{};dayNow=j.day||d;strip.textContent=j.todo_n?('Saamaan baaki '+j.todo_n):'';paint();}).catch(function(){});}
function soon(){clearTimeout(tmr);tmr=setTimeout(load,1200);}
try{new MutationObserver(function(){paint();soon();}).observe(lx,{childList:true});}catch(e){}
if(ds){ds.addEventListener('change',soon);}
document.addEventListener('visibilitychange',function(){if(!document.hidden){load();}});
load();setInterval(load,60000);})();"""


def desk_js():
    from flask import Response
    r = Response(DESK_JS, mimetype="application/javascript")
    r.headers["Cache-Control"] = "no-cache"
    return r


def _s1236_fillnow():
    """His page: today's procedure slips still to fill, and the earlier days -- each a link to the same screen. '' when nothing waits."""
    from markupsafe import Markup, escape
    try:
        db = AR.get_db()
        d = _today().isoformat()
        v = morning_view(db, d)
        rows = [s for s in v["todo"] if not s["saved"]] if v["ok"] else []
        od = open_days(db) or []
    except Exception as ex:                                          # noqa: BLE001
        print("S1236 fill now: %s" % ex, file=sys.stderr)
        return Markup("")
    if not rows and not od:
        return Markup("")
    back = url_for("s634_page") if "s634_page" in AR.app.view_functions else ""
    h = ['<section class=box id=s1236fill aria-labelledby=s1236h><h3 id=s1236h>Fill now — the saamaan of the procedures</h3>']
    if rows:
        h.append('<div style="font-size:14px;margin:0 0 6px">Today:</div><div style="display:flex;flex-wrap:wrap;gap:8px">')
        for s in rows:
            h.append('<a class="btn small" href="%s">Slip %s · %s</a>' % (escape(url_for("s637_morning", day=d, slip=s["ref"].split(":")[1], back=back or None)),
                                                                        escape(s["no"]), escape(" + ".join(s["procs"]))))
        h.append('</div>')
    if od:
        h.append('<div style="font-size:14px;margin:8px 0 0">Earlier days: %s</div>' % " · ".join(
            '<a href="%s">%s (%d)</a>' % (escape(url_for("s637_morning", day=x["day"])), escape(_dmy(x["day"])[:5]), x["n"]) for x in od))
    h.append('<div class=muted style="font-size:13px;margin-top:6px">The same panel Shavez fills on the slips desk (Saamaan) and on Kal ke procedures.</div></section>')
    return Markup("".join(h))


def init(ar):                                                        # noqa: F811 -- S1236: the doors, the desk's script, Fill now
    v = _s1236_init_old(ar)
    ar.app.add_url_rule("/procroom/morning/api/day", "s1236_day", day_door)
    ar.app.add_url_rule("/procroom/desk.js", "s1236_js", desk_js)
    ar.app.jinja_env.globals["s1236_fillnow"] = _s1236_fillnow
    return v


_s1236_init_old = _s1236_init_was
