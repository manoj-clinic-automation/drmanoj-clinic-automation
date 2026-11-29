# ============================================================================================ Today
# S992 (D1133): the refined Today -- row 1 the two film cards (status chip, the big films-left number, a level bar, days left and
# spare boxes, the WhatsApp pill when due) and the month card (span 2: the month from the 1st, a four-figure strip); row 2 Needs you
# (amber, a count badge, each line with its pill) and the month so far, with the net after ALL costs and the two eye openers -- the
# real cost of one X-ray and the break-even -- worked in his browser from the Scan App's bills (its read-only feed) and his own
# running costs (My X-ray costs on Income & costs). The figures themselves are S987's, drawn as before.
_UI_CSS = """<style>
.xp-g1{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px;margin:0 0 12px}
.xp-g2{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:12px;margin:0 0 12px;align-items:start}
.xp-card{background:#fff;border:1px solid #d5dde4;border-radius:12px;box-shadow:0 1px 3px rgba(20,40,60,.08);padding:12px 14px;
 display:flex;flex-direction:column;gap:6px;font-size:15px;line-height:1.4;margin:0 0 12px;min-width:0}
.xp-g1>.xp-card,.xp-g2>.xp-card{margin:0}
.xp-card p{margin:0}
.xp-span2{grid-column:span 2}
.xp-ch{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}
.xp-cht{display:flex;align-items:center;gap:8px}
.xp-cht h2,.xp-cht h3{margin:0;font-size:16px;color:#14456e}.xp-cht h3{font-size:15px}
.xp-cht h3.xp-mo{font-size:14px;letter-spacing:.03em}
.xp-ti{display:inline-flex;width:30px;height:30px;border-radius:8px;background:#e3edf6;color:#14456e;align-items:center;justify-content:center;flex:none}
.xp-ti.amb{background:#fbe7b5;color:#8a5a00}.xp-ti.grn{background:#e3f1e0;color:#2c6e2f}
.xp-chip{display:inline-flex;align-items:center;gap:4px;font-size:12px;font-weight:700;padding:3px 9px;border-radius:12px;white-space:nowrap}
.xp-chip.ok{color:#2c6e2f;background:#e3f1e0}.xp-chip.bad{color:#8c2f2f;background:#f7e1df}.xp-chip.mut{color:#3c464e;background:#eef2f6}
.xp-big{font-size:30px;line-height:1;font-weight:700}
.xp-m{color:#3c464e}.xp-s{font-size:12px;color:#3c464e;font-weight:400}.xp-14{font-size:14px}
.xp-bar{height:6px;background:#e8edf1;border-radius:3px;overflow:hidden}.xp-bar>i{display:block;height:6px;background:#2c6e2f}
.xp-bar.bad>i{background:#8c2f2f}
.xp-strip{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;background:#f5f8fa;border-radius:8px;padding:8px 10px}
.xp-k{font-size:12px;color:#3c464e}.xp-v{font-size:22px;font-weight:800}.xp-v.red{color:#8c2f2f;font-size:16px;padding-top:4px}
.xp-v.grn{color:#2c6e2f;font-size:16px;padding-top:4px}
.xp-pill{display:inline-flex;align-items:center;gap:4px;min-height:30px;padding:0 10px 0 12px;border:1px solid #14456e;color:#14456e;
 background:#fff;border-radius:15px;font-size:13px;font-weight:700;text-decoration:none;white-space:nowrap;cursor:pointer;font-family:inherit;line-height:1.2}
.xp-pill:hover{background:#eef4fa}
.xp-pill.amb{border-color:#8a5a00;color:#8a5a00}.xp-pill.amb:hover{background:#fff3d6}
.xp-pill.solid{background:#14456e;color:#fff}.xp-pill.solid:hover{background:#0b2d4a}
.xp-pill.sm{min-height:26px;font-size:12px;padding:0 8px 0 10px;border-radius:13px;margin-top:2px}
.xp-pill.wa{background:#2c6e2f;border-color:#2c6e2f;color:#fff;min-height:32px;padding:0 12px;border-radius:16px;gap:6px}
.xp-pill.wa:hover{background:#235a26}
.xp-needs{background:#fff8e6;border-color:#e2c27a}
.xp-badge{font-size:12px;font-weight:700;color:#fff;background:#8a5a00;padding:1px 8px;border-radius:10px}
.xp-nl{display:flex;justify-content:space-between;align-items:center;gap:10px;padding:6px 0;border-top:1px solid #efdcaa;font-size:14px}
.xp-nl>span{font-weight:600}
.xp-five{display:grid;grid-template-columns:repeat(5,minmax(0,auto));justify-content:space-between;gap:6px 14px}
.xp-v20{font-size:20px;font-weight:800}
.xp-hl2{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.xp-hl{display:flex;align-items:center;gap:10px;border-radius:10px;padding:8px 10px}.xp-hl svg{flex:none}
.xp-hl.amb{background:#fff3d6;border:1px solid #e2c27a}.xp-hl.grn{background:#e3f1e0;border:1px solid #a9cfa3}
.xp-hl.amb .xp-v{color:#8a5a00}.xp-hl.grn .xp-v{color:#2c6e2f}
.xp-blk{display:block}
.xp-pos{color:#2c6e2f}.xp-neg{color:#8c2f2f}
.xp-foot{margin:0 0 6px;font-size:12px;color:#3c464e}
.xp-tg{font-size:11px;background:#eef2f6;padding:0 5px;border-radius:4px;font-weight:400;color:#14181c;white-space:nowrap}
.xp-tg.y{background:#fff3d6}
@media (max-width:760px){.xp-span2{grid-column:auto}.xp-g2{grid-template-columns:1fr}.xp-five{grid-template-columns:1fr 1fr}
 .xp-hl2{grid-template-columns:1fr}.xp-strip{grid-template-columns:1fr 1fr}}
</style>"""


def _cardh(icon, title, tag="h3", tone="", extra="", cls=""):
    return ("<div class='xp-cht'><span class='xp-ti%s'>%s</span><%s%s>%s</%s>%s</div>"
            % ((" " + tone) if tone else "", _svg(icon, 18), tag, (" class='%s'" % cls) if cls else "", title, tag, extra))


def _level(con, size, st):
    """The level bar: films left against the fullest the machine has been counted just after a box went in (else the most ever counted)."""
    rs = st.get("readings") or []
    loads = [float(r.get("left") or 0) for r in rs if r.get("load")]
    top = max(loads) if loads else (max(float(r.get("left") or 0) for r in rs) if rs else None)
    try:
        top = float(top or 0)
    except (TypeError, ValueError):
        top = 0
    if st["left"] is None or top <= 0:
        return None
    return max(0, min(100, int(round(st["left"] * 100.0 / top))))


def _size_card(con, size, today):
    st = XF.size_state(con, size, today)
    lab = XF.SIZE_LABEL[size]
    if st["due"]:
        chip = "<span class='xp-chip bad'>%sOrder now</span>" % _svg("bang", 13, 3)
    elif st["left"] is not None:
        chip = "<span class='xp-chip ok'>%sNo order needed</span>" % _svg("tick", 13, 3)
    else:
        chip = "<span class='xp-chip mut'>Not counted yet</span>"
    out = ["<section class='xp-card' aria-label='%s film'><div class='xp-ch'>%s%s</div>" % (_esc(lab), _cardh("film2", "%s film" % _esc(lab)), chip)]
    if st["left"] is None:
        out.append("<p class='sz'><b>No morning count yet</b></p>")
    else:
        out.append("<p class='sz'><b class='xp-big'>%s</b> <span class='xp-m'>films left in the machine</span></p>" % _num(st["left"]))
        lv = _level(con, size, st)
        if lv is not None:
            out.append("<div class='xp-bar%s' title='Films left against a full box'><i style='width:%d%%'></i></div>"
                       % (" bad" if st["due"] else "", lv))
    bits = []
    if st["days"] is not None:
        bits.append("About <b>%d day%s</b> left" % (int(st["days"]), "" if int(st["days"]) == 1 else "s"))
    elif st["why"] == "little":
        bits.append("Too few mornings counted to say the days left")
    elif st["why"] == "nouse":
        bits.append("No films used in the last 30 days")
    sp = st["spare"]
    if sp < 0:
        bits.append(_esc(XF.spare_words(sp, "en")))
    elif sp > 0:
        bits.append("%s spare box%s" % (_num(sp), "" if sp == 1 else "es"))
    else:
        bits.append("no spare box")
    line = "<p class='xp-14'>%s</p>" % " &middot; ".join(bits)
    if st["due"]:
        link, _r = XF.wa_order_link(con, size)
        if link:
            out.append("<div class='xp-ch'>%s<a class='xp-pill wa' href='%s' target='_blank' rel='noopener'>%sSend the order on "
                       "WhatsApp</a></div>" % (line, _esc(link), _svg("send", 14, 2.2)))
        else:
            out.append(line)
            out.append("<p class='xp-s'>No films supplier number yet &mdash; add it under Film &amp; stock.</p>")
    else:
        out.append(line)
    out.append("</section>")
    return "".join(out)


def _xr_counts(con, CL, d0, d1):
    """(X-rays, films on the slips) from the slips for d0..d1 -- either None when it cannot be read (S987's own reading)."""
    n = sl = None
    if CL is not None:
        try:
            n = CL.summary(CL.rows_for(con, "xray", d0, d1), "xray")["n"]
        except Exception:                                              # noqa: BLE001
            n = None
    try:
        sf = XF.slip_films(con, d0, d1)
        sl = sum(int(sf.get(k) or 0) for k in XF.SIZE_KEYS)
    except Exception:                                                  # noqa: BLE001
        sl = None
    return n, sl


def _strip(n, sl, ma, gap_html):
    def cell(k, v, cls="xp-v"):
        return "<div><p class='xp-k'>%s</p><p class='%s'>%s</p></div>" % (k, cls, v)
    return ("<div class='xp-strip'>%s%s%s%s</div>"
            % (cell("X-rays", "&mdash;" if n is None else "%d" % n),
               cell("Films on the slips", "&mdash;" if sl is None else "%d" % sl),
               cell("Used by the machine", "&mdash;" if ma is None else "%d" % ma), gap_html))


def _month_card(con, today, CL):
    """S987's rule, drawn as the refined card (D1133): the month from the 1st. X-rays and films on the slips from the 1st (the slips
    hold every day); the machine only between two morning counts -- every counted span that ends this month, added up. The gap of
    a late count still waiting for the next morning's count is held back, as the film log holds it (log_spans)."""
    sp, ds = XF.log_spans(con, today)
    ym = today.isoformat()[:7]
    first = today.replace(day=1)
    f0 = first.isoformat()
    mon = _esc(MONTHS[today.month - 1].upper())
    ms = [x for x in sp if x["end"][:7] == ym]
    not_in = today.weekday() != 6 and (not ds or ds[-1] != today.isoformat())
    out = ["<section class='xp-card xp-span2' aria-label='The month from the 1st'>"]
    notes = []
    if not ms:
        y = (today - dt.timedelta(days=1)).isoformat()
        out.append(_cardh("cal", "%s FROM THE 1ST" % mon, cls="xp-mo"))
        n = sl = None
        if y >= f0:
            n, sl = _xr_counts(con, CL, f0, y)
            notes.append("X-rays and films on the slips to %s." % _esc(_day_words(y)))
        out.append(_strip(n, sl, None, "<div><p class='xp-k'>Gap</p><p class='xp-v grn'>&mdash;</p></div>"))
        mine = [d for d in ds if d[:7] == ym]
        if mine:
            notes.append("Counted from %s; the films are compared with the slips from the next morning's count."
                         % _esc(_day_words(mine[0])))
        else:
            notes.append("No morning counted this month yet.")
        if not_in:
            notes.append("Today's morning count is not in yet.")
        out.append("<p class='xp-s'>%s</p></section>" % " ".join(notes))
        return "".join(out)
    d1 = ms[-1]["end"]
    p0 = ms[0]["p"]
    out.append(_cardh("cal", "%s &middot; %s TO %s" % (mon, _esc(_day_words(f0).upper()), _esc(_day_words(d1).upper())),
                      cls="xp-mo"))
    n, sl1 = _xr_counts(con, CL, f0, d1)
    sl = {k: sum(int(x["slips"].get(k) or 0) for x in ms) for k in XF.SIZE_KEYS}
    ma = {k: sum(int(x["machine"].get(k) or 0) for x in ms) for k in XF.SIZE_KEYS}
    closed = [x for x in ms if not x.get("pending")]
    gap = {k: sum(int(x["gap"].get(k) or 0) for x in closed) for k in XF.SIZE_KEYS}
    gaps = [(XF.SIZE_LABEL[k], gap[k]) for k in XF.SIZE_KEYS if gap[k] != 0]
    upto = (" to %s" % _day_words(closed[-1]["end"])) if (closed and len(closed) < len(ms)) else ""
    if not closed:
        gcell = "<div><p class='xp-k'>Gap</p><p class='xp-v grn'>&mdash;</p></div>"
    elif gaps:
        gcell = ("<div><p class='xp-k'>Gap%s</p><p class='xp-v red'>%s</p></div>"
                 % (_esc(upto), _esc(" · ".join("%s %+d" % (lab, v) for lab, v in gaps))))
    else:
        gcell = "<div><p class='xp-k'>Gap%s</p><p class='xp-v grn'>None &mdash; slips and machine agree</p></div>" % _esc(upto)
    out.append(_strip(n, sl1, sum(ma.values()), gcell))
    span_sl = sum(sl.values())
    if p0 > f0:
        notes.append("From %s, the first morning counted this month &mdash; the machine is counted only from then (films on the "
                     "slips from then: %d)." % (_esc(_day_words(p0)), span_sl))
    elif p0 < f0 and ms[0].get("late"):
        notes.append("The machine from %s &mdash; a late count joined the counts across the 1st (films on the slips over the same "
                     "mornings: %d)." % (_esc(_day_words(p0)), span_sl))
    elif p0 < f0:
        notes.append("The machine from %s, the last count before the 1st (films on the slips over the same mornings: %d)."
                     % (_esc(_day_words(p0)), span_sl))
    if len(closed) < len(ms):
        notes.append("The newest count was late &mdash; its gap is held back and told with the next morning's count; the machine "
                     "figure includes the late count.")
    s = ms[-1]
    who = XF.name_of(s.get("by"))
    at = str(s.get("at") or "")[11:16]
    if who:
        notes.append("Last counted by %s%s on %s." % (_esc(who), (" at " + _esc(at)) if at else "", _esc(_day_words(s["q"]))))
    if not_in:
        notes.append("Today's morning count is not in yet.")
    if notes:
        out.append("<p class='xp-s'>%s</p>" % " ".join(notes))
    out.append("</section>")
    return "".join(out)


def _needs(con, today, CL, OS, fb):
    rows = []
    if fb["ok"] and fb["waiting"]:
        n = fb["waiting"]
        rows.append(("%d scanned film bill%s %s waiting in the sorting desk &mdash; %s not accepted there yet"
                     % (n, "" if n == 1 else "s", "is" if n == 1 else "are", "it is" if n == 1 else "they are"),
                     SCANAPP_DESK, "Open the sorting desk"))
    if OS is not None:
        try:
            ns = [r for r in OS.services(con, "xray") if r["active"] and r["status"] == "approved"
                  and r.get("film") is not None and not (r["film"][0] or "")]
            if ns:
                rows.append(("%d X-ray kind%s %s no film size set &mdash; %s films are not counted"
                             % (len(ns), "" if len(ns) == 1 else "s", "has" if len(ns) == 1 else "have",
                                "its" if len(ns) == 1 else "their"),
                             "%s?tab=prices&kind=xray" % BASE, "Set films per X-ray"))
        except Exception:                                              # noqa: BLE001
            pass
    if CL is not None:
        try:
            d0 = (today - dt.timedelta(days=PHOTO_LOOK_DAYS)).isoformat()
            old = (today - dt.timedelta(days=PHOTO_OLD_DAYS)).isoformat()
            pm = CL.photo_map(con, d0, today.isoformat(), today) or {}
            n = sum(1 for (day, _cid), v in pm.items() if day < old and v[0] == "pending")
            if n:
                rows.append(("%d X-ray%s older than %d days %s no photo filed yet"
                             % (n, "" if n == 1 else "s", PHOTO_OLD_DAYS, "has" if n == 1 else "have"),
                             "%s?tab=list&nf=1&f=%s&t=%s" % (BASE, d0, (today - dt.timedelta(days=PHOTO_OLD_DAYS + 1)).isoformat()),
                             "See them in the X-ray list"))
        except Exception:                                              # noqa: BLE001
            pass
    if not rows:
        return ("<section class='xp-card' aria-label='Needs you'>%s<p class='okc'>Nothing needs you.</p></section>"
                % _cardh("tick", "Needs you", "h2", "grn"))
    out = ["<section class='xp-card xp-needs remind' aria-label='Needs you'>%s"
           % _cardh("warn", "Needs you", "h2", "amb", "<span class='xp-badge'>%d</span>" % len(rows))]
    for words, href, link in rows:
        out.append("<div class='xp-nl'><span class='hl'>%s</span><a class='xp-pill amb' href='%s'>%s%s</a></div>"
                   % (words, _esc(href), link, _svg("next", 14, 2.6)))
    out.append("</section>")
    return "".join(out)


def _month_so_far(con, today, CL):
    ym = today.isoformat()[:7]
    first = today.replace(day=1)
    cells = []
    if CL is not None:
        try:
            s = CL.summary(CL.rows_for(con, "xray", first.isoformat(), today.isoformat()), "xray")
            cells.append(("X-rays", "%d" % s["n"]))
            e = None
            try:
                e = income_month(con, CL, ym, today)                   # the same income as Income & costs (radd lines out)
            except Exception:                                          # noqa: BLE001
                e = None
            if e is not None and e["radd_p"]:
                cells.append(("X-ray income", "%s <span class='xp-s xp-blk'>after %s cancelled</span>"
                              % (_rs(e["income_p"]), _rs(e["radd_p"]))))
            elif e is not None:
                cells.append(("X-ray income", _rs(e["income_p"])))
            else:
                cells.append(("X-ray fees", _rs(s["amt"])))
        except Exception:                                              # noqa: BLE001
            pass
    sp, _ds = XF.log_spans(con, today)
    used = {k: 0 for k in XF.SIZE_KEYS}
    for x in sp:
        if x["end"][:7] == ym:
            for k in XF.SIZE_KEYS:
                used[k] += int(x["machine"].get(k) or 0)
    cells.append(("Films used", " &middot; ".join("%d <span class='xp-s'>%s</span>" % (used[k], _esc(XF.SIZE_LABEL[k]))
                                                                              for k in XF.SIZE_KEYS)))
    try:
        cells.append(("Days with a gap", "%d" % XF.month_log(con, ym, today)["gapdays"]))
    except Exception:                                                  # noqa: BLE001
        pass
    grid = "".join("<div><p class='xp-k'>%s</p><p class='xp-v20'>%s</p></div>" % (k, v) for k, v in cells)
    grid += ("<div><p class='xp-k'>Net after all costs</p><p class='xp-v20' data-xc='net'>&hellip;</p>"
             "<a class='xp-pill sm' href='%s?tab=costs'>Income &amp; costs%s</a></div>" % (BASE, _svg("next", 12, 2.6)))
    tiles = ("<div class='xp-hl2'><div class='xp-hl amb'>%s<div><p class='xp-k'>Real cost of one X-ray</p><p class='xp-v' data-xc='per'>"
             "&hellip;</p></div></div><div class='xp-hl grn'>%s<div><p class='xp-k'>Break-even</p><p class='xp-v' data-xc='be'>&hellip;"
             "</p></div></div></div><p class='xp-s' data-xc='note' hidden></p>"
             % (_svg("costs", 22, 2, "#8a5a00"), _svg("trend", 22, 2, "#2c6e2f")))
    return ("<section class='xp-card' aria-label='%s so far'>%s<div class='xp-five'>%s</div>%s</section>"
            % (MONTHS[today.month - 1], _cardh("trend", "%s so far" % MONTHS[today.month - 1], "h2", "grn"), grid, tiles))


def page_today(today):
    con = XF._db()
    XF._ensure(con)
    try:
        XF.sync_purchases(con)                                          # as the film log does on every open
    except Exception:                                                  # noqa: BLE001
        pass
    CL, OS = _mod("clinic_lists"), _mod("owner_sheets")
    fb = film_bills(today)
    body = [_UI_CSS, "<div class='xp-g1'>"]
    for size in XF.SIZE_KEYS:
        body.append(_size_card(con, size, today))
    body.append(_month_card(con, today, CL))
    body.append("</div><div class='xp-g2'>")
    body.append(_needs(con, today, CL, OS, fb))
    body.append(_month_so_far(con, today, CL))
    body.append("</div>")
    body.append("<p class='xp-foot'>Staff pages stay as they are: Shavez's morning film count and the staff X-ray list. "
                "Only your side is one place.</p>")
    ym = today.isoformat()[:7]
    model = {"m": {}, "set": False}
    try:
        model = cost_model(con, CL, [ym], today)
    except Exception:                                                  # noqa: BLE001
        model = {"m": {}, "set": False, "err": True}
    body.append(_cm_json(model))
    body.append(_COST_JS_CORE + _TODAY_JS.replace("@FEED@", SCANAPP_FY).replace("@YM@", ym))
    return _own_page("today", today, "".join(body))


_TODAY_JS = """<script>
(function(){
var el=function(k){return document.querySelector('[data-xc='+k+']');};
function none(why){['net','per','be'].forEach(function(k){el(k).innerHTML='&mdash;';});var n=el('note');n.textContent=why;n.hidden=false;}
var m=CM.m['@YM@'];
if(CM.err||!m){none('The costs could not be worked out just now \\u2014 see Income & costs.');return;}
if(m.inc===null||m.inc==='err'||!m.n){none(m.inc==='err'?'This month\\u2019s income could not be read just now.':'No X-ray income this month yet.');return;}
fetch('@FEED@?ym=@YM@',{credentials:'same-origin',cache:'no-store',headers:{'Accept':'application/json'}}).then(function(r){
 var ct=r.headers.get('Content-Type')||'';if(!r.ok||ct.indexOf('json')<0)throw new Error('no');return r.json();}).then(function(d){
 if(!d||!d.ok||!d.rows)throw new Error('no');var c=null;d.rows.forEach(function(x){if(x.ym==='@YM@')c=x;});
 if(!c){none('The Scan App has no bills for this month yet.');return;}
 var o=XC.month('@YM@',c);if(!o){none('The Scan App\\u2019s bills for this month are incomplete just now.');return;}var net=o.inc-o.A;var ne=el('net');ne.textContent=XC.rs(net);ne.className+=Math.round(net)<0?' xp-neg':' xp-pos';
 el('per').innerHTML=XC.rs(o.per)+' <span class="xp-s xp-blk">of an average fee '+XC.rs(o.fee)+'</span>';
 el('be').innerHTML=XC.beShort(o);
 var nt=(m.notes||[]).slice();if(!CM.saved)nt.push('Worked with the starting figures \\u2014 check them once under My X-ray costs on Income & costs.');
 if(nt.length){var n=el('note');n.textContent=nt.join(' ');n.hidden=false;}
}).catch(function(){none('The Scan App\\u2019s bills could not be read just now \\u2014 see Income & costs.');});
})();
</script>"""


