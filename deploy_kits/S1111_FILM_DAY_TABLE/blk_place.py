

# ================================================================ S1111 (S622, 06-Dec-2026; the S620 plan K3d/K3c): the month card and
# 'so far' take only spans that START this month (a span across the 1st is its own muted line, counted with its own month); his
# wasted films shown beside them (the gaps already net of it, xray_film.spans); a link to his wastage on each size card; Income &
# costs: one information line a month, 'Films wasted -- n films . Rs X at this year's cost per film' (the money is in the bills).
def _s1111_waste_month(con, today):
    try:
        return XF.waste_sum(con, today.replace(day=1).isoformat(), today.isoformat())
    except Exception:                                                  # noqa: BLE001
        return {k: 0 for k in XF.SIZE_KEYS}


def _s1111_card_extra(con, today, straddle):
    """The month card's own lines: the span across the 1st (muted, its own month) and the films he wrote off this month."""
    out = []
    try:
        for s in straddle:
            used = sum(int(s["machine"].get(k) or 0) for k in XF.SIZE_KEYS)
            gaps = [(XF.SIZE_LABEL[k], int(s["gap"][k])) for k in XF.SIZE_KEYS if int(s["gap"][k]) != 0]
            out.append("<p class='xp-s'>%s &rarr; %s: %d used%s &mdash; counted with %s.</p>" % (
                _esc(_day_words(s["p"])), _esc(_day_words(s["end"])), used,
                (" &middot; gap " + " &middot; ".join("%s %+d" % (lab, v) for lab, v in gaps)) if gaps else " &middot; no gap",
                _esc(MONTHS[int(s["p"][5:7]) - 1])))
        w = _s1111_waste_month(con, today)
        if any(w.values()):
            out.append("<p class='xp-s'>Wasted this month (yours): %s &mdash; taken out of the gap.</p>"
                       % " &middot; ".join("%s %d" % (_esc(XF.SIZE_LABEL[k]), w[k]) for k in XF.SIZE_KEYS))
    except Exception:                                                  # noqa: BLE001 -- the card as before
        return ""
    return "".join(out)


def _s1111_wasted_cell(con, today):
    w = _s1111_waste_month(con, today)
    if not any(w.values()):
        return ""
    return " <span class='xp-s xp-blk'>wasted %s</span>" % " &middot; ".join("%d %s" % (w[k], _esc(XF.SIZE_LABEL[k])) for k in XF.SIZE_KEYS)


_s1111_size_card_was = _size_card


def _size_card(con, size, today):
    """S1111: the size card as before, with this month's wasted films of the size and a way to his wastage form."""
    h = _s1111_size_card_was(con, size, today)
    try:
        n = int(_s1111_waste_month(con, today).get(size) or 0)
        add = "<p class='xp-s'>%s<a href='%s?tab=film#xf-waste'>Write wasted films</a></p>" % (
            ("Wasted this month: %d &middot; " % n) if n else "", BASE)
        if h.endswith("</section>"):
            return h[:-len("</section>")] + add + "</section>"
    except Exception:                                                  # noqa: BLE001
        pass
    return h


_S1111_IC_MARK = "<div data-ic='lines'><p class='xp-s'>Reading the Scan App's bills&hellip;</p></div>"
_S1111_IC_JS = """<script>
(function(){
var el=[].slice.call(document.querySelectorAll('[data-s1111w]'));if(!el.length)return;
fetch('@FEED@?ym=@YM@',{credentials:'same-origin',cache:'no-store',headers:{'Accept':'application/json'}}).then(function(r){
 var ct=r.headers.get('Content-Type')||'';if(!r.ok||ct.indexOf('json')<0)throw new Error('no');return r.json();}).then(function(d){
 var fz=(d&&d.films_by_size)||{},rs={},bx={};Object.keys(fz).forEach(function(m){Object.keys(fz[m]).forEach(function(s){var q=fz[m][s];
  rs[s]=(rs[s]||0)+(+q.rs||0);bx[s]=(bx[s]||0)+(+q.boxes||0);});});
 var per={},lab=JSON.parse('@LAB@');Object.keys(lab).forEach(function(k){var s=lab[k];if(bx[s]>0)per[k]=rs[s]/(bx[s]*@PB@);});
 el.forEach(function(e){var w=JSON.parse(e.getAttribute('data-s1111w')),t=0,ok=true;Object.keys(w).forEach(function(k){if(!w[k])return;
  if(per[k]===undefined){ok=false;return;}t+=w[k]*per[k];});
  var c=e.querySelector('[data-s1111rs]');c.textContent=ok?XC.rs(t)+' at this year\\u2019s cost per film':'cost per film not read yet';});
}).catch(function(){el.forEach(function(e){e.querySelector('[data-s1111rs]').textContent='not read just now';});});
})();
</script>"""
_s1111_page_costs_was = page_costs


def page_costs(today, fy=None, msg="", posted=None, badbox=""):
    """S1111: Income & costs as before; under each month's costs, the films he wrote off that month (information only)."""
    resp = _s1111_page_costs_was(today, fy, msg, posted, badbox)
    try:
        html = resp.get_data(as_text=True)
        con = XF._db()
        XF._ensure(con)
        wb = XF.waste_by_day(con, "2000-01-01", today.isoformat())
        wm = {}
        for d, v in wb.items():
            t = wm.setdefault(d[:7], {k: 0 for k in XF.SIZE_KEYS})
            for k in XF.SIZE_KEYS:
                t[k] += int(v.get(k) or 0)
        parts = html.split("<details class='ic' data-ym='")
        changed = False
        for i in range(1, len(parts)):
            ym = parts[i][:7]
            w = wm.get(ym)
            if not w or not any(w.values()) or _S1111_IC_MARK not in parts[i]:
                continue
            n = sum(w.values())
            line = ("<div class='ic-l ic-mu' data-s1111w='%s'><span>Films wasted &mdash; %d film%s (%s) <span class='xp-s'>information "
                    "only: their money is already in the bills</span></span><span data-s1111rs>&hellip;</span></div>" % (
                        _esc(json.dumps(w)), n, "" if n == 1 else "s",
                        " &middot; ".join("%s %d" % (_esc(XF.SIZE_LABEL[k]), w[k]) for k in XF.SIZE_KEYS if w[k])))
            parts[i] = parts[i].replace(_S1111_IC_MARK, _S1111_IC_MARK + line, 1)
            changed = True
        if not changed:
            return resp
        html = "<details class='ic' data-ym='".join(parts)
        js = (_S1111_IC_JS.replace("@FEED@", SCANAPP_FY).replace("@YM@", today.isoformat()[:7])
              .replace("@LAB@", json.dumps(dict(XF.SIZE_LABEL)).replace("'", "\\'"))
              .replace("@PB@", str(int(XF._num_setting(con, "box.films")))))
        i = html.rfind("</body>")
        html = (html[:i] + js + html[i:]) if i >= 0 else html + js
        resp.set_data(html)
    except Exception as _ex_s1111:                                       # noqa: BLE001 -- the tab as before
        print("xray_place S1111 waste line NOT drawn: %s" % _ex_s1111, file=sys.stderr)
    return resp
