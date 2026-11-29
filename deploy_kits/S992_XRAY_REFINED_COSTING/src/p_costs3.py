def page_costs(today, fy=None, msg="", posted=None, badbox=""):
    """S988 (D1124) refined by S992 (D1133): the tab 'Income & costs'. The year from April, month by month (closed rows, the running
    month open): income from the X-ray list's own figures, drawn here; costs ALL IN ONE PLACE -- the Scan App's bills read in his
    browser from its read-only feed (never summed a second time here) beside his own running costs (My X-ray costs), variable and
    fixed, with the real cost per X-ray and the break-even. Net = income - all costs; the running net adds the months up from the
    first month the X-ray list holds. Below: his settings, then the Scan App's own X-ray costs page, closed."""
    CL = _mod("clinic_lists")
    con = XF._db()
    fb = film_bills(today)
    this = today.isoformat()[:7]
    fy_now = _fy_of(today)
    fy0 = _fy_of(dt.date.fromisoformat(CL.FROM)) if CL is not None else fy_now
    try:
        fy = int(fy)
    except (TypeError, ValueError):
        fy = fy_now
    if fy < fy0 or fy > fy_now:
        fy = fy_now
    start = "%04d-%02d" % (fy, FY_START)
    end = min(_ym_add(start, 11), this)
    months, m = [], start
    while m <= end:
        months.append(m)
        m = _ym_add(m, 1)
    inc, err = {}, set()
    if CL is not None:
        for m in months:
            try:
                inc[m] = income_month(con, CL, m, today)
            except Exception:                                          # noqa: BLE001
                inc[m] = None
                err.add(m)
    have = [m for m in months if inc.get(m)]
    model = cost_model(con, CL, months, today, inc=inc, err=err)
    S = cost_settings(con)
    out = [_UI_CSS, _IC_CSS]
    if msg == "saved":
        out.append("<p class='xc-msg ok'>Saved &mdash; every month now uses your costs.</p>")
    elif msg == "same":
        out.append("<p class='xc-msg ok'>Nothing changed &mdash; your costs are as they were.</p>")
    elif msg == "bad":
        out.append("<p class='xc-msg bad'>Not saved &mdash; %s was not understood. What you typed is kept below. Numbers only (commas "
                   "are fine); months like Jul 2023; years 1 to 30; interest 0 to 30 %%; a new item needs its name, price, month and "
                   "years.</p>" % (("<b>%s</b>" % _esc(badbox)) if badbox else "a figure"))
    elif msg == "busy":
        out.append("<p class='xc-msg bad'>Not saved &mdash; the clinic's records were busy for a moment. What you typed is kept below; "
                   "press Save again.</p>")
    if fy0 < fy_now:
        opts = "".join("<option value='%d'%s>April %d to March %d</option>" % (y, " selected" if y == fy else "", y, y + 1)
                       for y in range(fy_now, fy0 - 1, -1))
        out.append("<form class='xp-card' method='get' action='%s'><input type='hidden' name='tab' value='costs'>"
                   "<label>Year <select name='fy' onchange='this.form.submit()'>%s</select></label> "
                   "<noscript><button class='xp-pill'>Show</button></noscript></form>" % (BASE, opts))
    out.append("<p id='ic-warn' class='xc-msg bad' hidden>The Scan App's bills could not be read just now &mdash; the cost columns "
               "are empty. The Scan App's own X-ray costs page below still opens.</p>")
    if not S.get("saved"):
        out.append("<p class='xc-msg ok'>Your running costs are still the starting figures from the design &mdash; check them once "
                   "under <a href='#my-costs'>My X-ray costs</a> below and press Save.</p>")
    tot_n = sum(inc[m]["n"] for m in have)
    tot_p = sum(inc[m]["income_p"] for m in have)
    head = "This year so far" if fy == fy_now else "The year"
    span = "%s to %s %s" % (MONTHS[FY_START - 1], MONTHS[int(end[5:7]) - 1], end[:4])
    note = ""
    if CL is not None and have and have[0] > start:
        note = ("<p class='xp-s'>X-rays and income from %s, when the X-ray list begins; costs from April. Net and the cost per X-ray "
                "count the same months on both sides (from %s).</p>" % (_esc(_day_words(CL.FROM)), _esc(MONTHS[int(have[0][5:7]) - 1])))

    def cell(k, v, attrs=""):
        return "<div><p class='xp-k'>%s</p><p class='xp-v20'%s>%s</p></div>" % (k, attrs, v)
    out.append("<section class='xp-card' aria-label='%s'><div class='ic-year'>%s%s%s%s%s%s</div>%s"
               "<p class='xp-s' data-ic='ysince'></p></section>"
               % (head, _cardh("cal", "%s<br><span class='xp-s'>%s</span>" % (head, _esc(span)), "h2"),
                  cell("X-rays", "<b>%d</b>" % tot_n), cell("Income", "<b>%s</b>" % _rs(tot_p)),
                  cell("Costs (all)", "&hellip;", " data-ic='ytot'"), cell("Net", "&hellip;", " data-ic='ynet'"),
                  cell("Cost per X-ray", "&hellip;", " data-ic='yper'"), note))
    out.append("<section class='xp-card' aria-label='Month by month'><div class='xp-ch'>%s"
               "<span class='xp-s'>Tap a month to open it &middot; &ldquo;Running net&rdquo; adds the months up "
               "from %s</span></div><div class='ic-hd'><span>Month</span><span class='ic-x'>X-rays</span><span>Income</span>"
               "<span>Costs</span><span>Net</span><span class='ic-x'>Per X-ray</span><span class='ic-x'>Running net</span></div>"
               % (_cardh("list", "Month by month", "h2"), _esc(MONTHS[int((have[0] if have else start)[5:7]) - 1])))
    for m in reversed(months):
        e = inc.get(m)
        nm = _month_name(m, today)
        out.append("<details class='ic' data-ym='%s' data-inc='%s'%s><summary><span class='ic-row'><span class='ic-mo'>%s</span>"
                   "<span class='ic-x'>%s</span><span>%s</span><span data-ic='cost'>&hellip;</span><span data-ic='net'>%s</span>"
                   "<span class='ic-x' data-ic='per'>%s</span><span class='ic-x' data-ic='run'>%s</span></span></summary><div class='ic-in'>"
                   % (m, "err" if m in err else ("" if e is None else e["income_p"]), " open" if m == end else "", _esc(nm),
                      "&mdash;" if e is None else "%d" % e["n"], "&mdash;" if e is None else _rs(e["income_p"]),
                      "&hellip;" if e is not None else "&mdash;", "&hellip;" if (e is not None and e["n"]) else "&mdash;",
                      "&hellip;" if e is not None else "&mdash;"))
        out.append("<div><p class='ic-inc'>Income</p>")
        if m in err:
            out.append("<p class='gapc'>This month's income could not be read just now &mdash; open the X-ray list.</p>")
        elif e is None:
            out.append("<p class='xp-s'>The X-ray list begins on %s &mdash; no income is read for this month.</p>"
                       % _esc(_day_words(CL.FROM) if CL is not None else "its first day"))
        else:
            out.append("<div class='ic-l'><span>X-ray fees on the slips</span><span>%s</span></div>" % _rs(e["slips_p"]))
            out.append("<div class='ic-l'><span>Billed in Docterz only (no slip) &middot; %d</span><span>%s</span></div>"
                       % (e["dz_n"], _rs(e["dz_p"])))
            if e["radd_p"]:
                out.append("<div class='ic-l'><span>Cancelled after billing (radd), still billed in Docterz &middot; %d</span>"
                           "<span>&minus; %s</span></div>" % (e["radd_n"], _rs(e["radd_p"])))
            if e["disc_p"] or e["free"]:
                bits = []
                if e["disc_p"]:
                    bits.append("discounts %s" % _rs(e["disc_p"]))
                if e["free"]:
                    bits.append("%d free" % e["free"])
                out.append("<div class='ic-l ic-mu'><span>Already taken off the fees: %s</span><span></span></div>" % _esc(" · ".join(bits)))
            out.append("<div class='ic-l'><b>Income</b><b>%s</b></div>" % _rs(e["income_p"]))
            out.append("<p style='margin-top:6px'><a class='xp-pill' href='%s?tab=list&amp;m=%s'>Open %s's X-ray list%s</a></p>"
                       % (BASE, m, _esc(MONTHS[int(m[5:7]) - 1]), _svg("next", 14, 2.6)))
        out.append("</div><div><p class='ic-cost'>Costs <span class='xp-s'>&mdash; all in one place &middot; <span class='xp-tg'>bill"
                   "</span> from the Scan App &middot; <span class='xp-tg y'>yours</span> set below</span></p>"
                   "<div data-ic='lines'><p class='xp-s'>Reading the Scan App's bills&hellip;</p></div>")
        if m == this and fb["ok"] and fb["waiting"]:
            n = fb["waiting"]
            out.append("<p class='gapc'>%d film bill%s waiting in the sorting desk &mdash; not in these costs yet. "
                       "<a class='xp-pill amb' href='%s'>Open it%s</a></p>" % (n, "" if n == 1 else "s", SCANAPP_DESK, _svg("next", 14, 2.6)))
        out.append("</div></div></details>")
    out.append("</section>")
    out.append(_cost_form(S, msg, posted))
    out.append("<details class='xp-card'><summary><span class='xp-ti'>%s</span><b>The Scan App's own X-ray costs page</b> <span class='xp-s'>(every film bill, "
               "service, batteries &mdash; marks are set there)</span><span class='xp-pill' style='margin-left:auto'>Show it%s</span>"
               "</summary><p class='xp-s'>Film bills come in by themselves when staff scan them. <a class='xp-pill' href='%s' "
               "target='_blank' rel='noopener'>Open it on its own page%s</a></p>"
               "<iframe src='%s' title='X-ray costs' loading='lazy' style='width:100%%;height:1600px;border:1px solid #8a9aa6;"
               "border-radius:8px;background:#fff'></iframe></details>"
               % (_svg("film2", 18), _svg("down", 14, 2.6), SCANAPP_XRAY, _svg("next", 14, 2.6), SCANAPP_XRAY))
    out.append("<p class='xp-foot'>Income: your X-ray slips and Docterz, the same figures as the X-ray list. Bills: the Scan App's own "
               "figures, never a second sum. Running costs: from &ldquo;My X-ray costs&rdquo;.</p>")
    out.append(_cm_json(model))
    out.append(_COST_JS_CORE + _IC_JS.replace("@FEED@", SCANAPP_FY).replace("@YM@", end))
    return _own_page("costs", today, "".join(out))


_IC_JS = """<script>
(function(){
var rs=XC.rs;
function cls(el,v){el.className=el.className.replace(/ ?ic-(pos|neg)/g,'')+(Math.round(v)<0?' ic-neg':' ic-pos');}
function fail(){document.getElementById('ic-warn').hidden=false;
 [].forEach.call(document.querySelectorAll('[data-ic=cost],[data-ic=net],[data-ic=per],[data-ic=run],[data-ic=ytot],[data-ic=ynet],[data-ic=yper]'),function(e){e.innerHTML='&mdash;';});
 [].forEach.call(document.querySelectorAll('[data-ic=lines]'),function(e){e.innerHTML='<p class="xp-s">Not read just now.</p>';});}
fetch('@FEED@?ym=@YM@',{credentials:'same-origin',cache:'no-store',headers:{'Accept':'application/json'}}).then(function(r){
 var ct=r.headers.get('Content-Type')||'';if(!r.ok||ct.indexOf('json')<0)throw new Error('no');return r.json();}).then(function(d){
 if(!d||!d.ok||!d.rows)throw new Error('no');var by={};d.rows.forEach(function(x){by[x.ym]=x;});var fz=d.films_by_size||{};
 var rows=[].slice.call(document.querySelectorAll('details.ic')).reverse(),run=null,ytot=0,ysince=0,yinc=0,yn=0,started=false,broke=false;
 rows.forEach(function(el){var ym=el.getAttribute('data-ym'),c=by[ym],ip=el.getAttribute('data-inc');
  var q=function(k){return el.querySelector('[data-ic='+k+']');};
  var ce=q('cost'),ne=q('net'),pe=q('per'),re=q('run'),le=q('lines');
  var o=c?XC.month(ym,c):null;
  if(!o){ce.innerHTML='&mdash;';pe.innerHTML='&mdash;';le.innerHTML='<p class="xp-s">'+(c?'The Scan App\\u2019s figures for this month are incomplete just now.':'The Scan App has no figures for this month.')+'</p>';
   if(ip!==''&&ip!==null){ne.innerHTML='&mdash;';re.innerHTML='&mdash;';broke=true;}return;}
  ytot+=o.A;ce.textContent=rs(o.A);pe.innerHTML=o.n?rs(o.per):'&mdash;';le.innerHTML=XC.lines(o,fz[ym]);
  if(ip==='err'){ne.innerHTML='&mdash;';re.innerHTML='&mdash;';broke=true;return;}
  if(ip===''||ip===null){return;}
  var inc=parseInt(ip,10)/100,net=inc-o.A;started=true;ysince+=o.A;yinc+=inc;yn+=o.n;run=(run||0)+net;
  ne.textContent=rs(net);cls(ne,net);if(broke){re.innerHTML='&mdash;';}else{re.textContent=rs(run);cls(re,run);}});
 var yt=document.querySelector('[data-ic=ytot]'),ynE=document.querySelector('[data-ic=ynet]'),yp=document.querySelector('[data-ic=yper]'),ys=document.querySelector('[data-ic=ysince]');
 yt.textContent=rs(ytot);
 if(started){var yv=yinc-ysince;ynE.textContent=rs(yv);cls(ynE,yv);yp.innerHTML=yn?rs(ysince/yn):'&mdash;';
  if(broke)ys.textContent='A month could not be read \\u2014 net leaves that month out.';
  else if(Math.abs(ysince-ytot)>=1)ys.textContent='Costs (all) counts every month from April; '+rs(ysince)+' of it falls in the months with income.';}
 else{ynE.innerHTML='&mdash;';yp.innerHTML='&mdash;';}
}).catch(fail);
})();
</script>"""


