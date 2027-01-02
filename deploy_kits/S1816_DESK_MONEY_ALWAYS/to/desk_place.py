"""desk_place.py -- S1110_PATIENTS_FOLDER (the parent, S622, 06-Dec-2026; the S620 plan K1 -- his rulings 08:33 IST and his OK 08:43 IST
on mock-up v1.1: "one tile for the slip desk and the check"; "I don't like Hindi names in my portal").

ONE owner page for the slip desk and its check: https://followup.dr-manoj.in/finance/slips/deskplace -- three tabs under one header:

    Slips (opens)  the parchi desk -- OPD, X-ray/Proc and Blood on one page (parchi_desk.page), drawn inside, its own code
    Check          his X-ray photos & lab reports page (check_screens.owner_page), drawn inside, its own code
    Reports pending  slip_log's Report baaki page, drawn inside (S1467; until then a link that left the desk with no way back)

Nothing is copied: each tab calls the page's own view in this same request and draws it under one header (the xray_place pattern,
g.xp_inner set during the call). On the Slips tab the desk's own '<- Menu' link is hidden, its title reads 'Slips' (its links to
Check karein still open the staff queue they count); on the Check tab the page's own '<- Patient records' link is hidden. Nothing else of
either page changes. Writes nothing; no table of its own; reads only through the two pages' own code.

S1467 (S735, 18-Dec-2026; his 14:47 "there is no way back to the slip desk from there"): Reports pending is the third tab, in English for him (the
staff page keeps its words); his own opening of /finance/slips/pending, from any link or after a tap there, lands on this tab. Every other login: as it was.

S1549 (S755, 22-Dec-2026; his 16:09 "in my slips desk only, not of staff ... how much consultation money is there, how much X-ray money is there, how
much procedure money is there, and its total"): a money strip at the top of the Slips tab, for the day on the screen, from the slips themselves. It is
drawn by THIS page only, and its door /finance/slips/deskplace/api/money is his login's alone: the staff's /finance/slips/desk carries nothing of it.

The tab key is ?desk=slips|check|pending -- not 'tab', which the check page reads for its own inner tabs. The desk's own ?day= and ?lab= pass
through to it unchanged.

Gate: the login manoj ONLY (the desk's own gate first -- slips maker/checker -- then the login name). Every other login: 403. The old
addresses /finance/slips/desk and /finance/records/xray-check stay live (staff and the slips menu use them). S1816 (S831, 2-Jan-2027): HIS opening of
/finance/slips/desk lands here, with what the address asked (?day= ?bal= ?disc= ?lab=), so the money strip is never missing; ?plain=1 stays there.
Mounted by parchi_desk.init (its S1110 block, guarded) -- unit 'slips' by its path; finance_app.py is not changed.
No patient name, number or clinic ID in this file (F-185).
"""
import re
import sqlite3
import sys

from flask import Blueprint, Response, g, jsonify, redirect, request

VERSION = "S1816-DESK-PLACE-1.3"
BASE = "/finance/slips/deskplace"
OWNER = "manoj"
TABS = (("slips", "Slips"), ("check", "Check"), ("pending", "Reports pending"))
TAB_KEYS = tuple(t[0] for t in TABS)
PENDING = "/finance/slips/pending"
DESK = "/finance/slips/desk"
CHECK_OLD = "/finance/records/xray-check"

bp = Blueprint("desk_place", __name__)
PD = None                                  # the parchi_desk module, handed in by its init


def init(app, pd_module):
    """Mount only; touches no database (F-303)."""
    global PD
    app.register_blueprint(bp)
    PD = pd_module
    return bp


def _owner():
    """True for the login manoj when the desk's own gate lets him in, else False."""
    try:
        u, err = PD._gate()
    except Exception:                                                  # noqa: BLE001
        return False
    return (not err) and bool(u) and str(u.get("user") or "") == OWNER


def _esc(s):
    return (str(s if s is not None else "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))


_ICON = {
    "back": '<path d="M15 18l-6-6 6-6"></path>',
    "desk": '<rect x="5" y="4" width="14" height="17" rx="2"></rect><path d="M9 4V3h6v1M9 9h6M9 13h6M9 17h4"></path>',
    "slips": '<path d="M6 3h9l4 4v14H6z"></path><path d="M15 3v4h4M9 12h7M9 16h7"></path>',
    "check": '<rect x="3" y="5" width="18" height="14" rx="2"></rect><circle cx="9" cy="11" r="2"></circle><path d="M21 17l-5-5-9 7"></path>',
    "pend": '<circle cx="12" cy="12" r="9"></circle><path d="M12 7v5l3 2"></path>',
}


def _svg(name, size=16, sw=2):
    return ('<svg width="%d" height="%d" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="%s" stroke-linecap="round" '
            'stroke-linejoin="round" aria-hidden="true">%s</svg>' % (size, size, sw, _ICON[name]))


# the header drawn over both tabs -- the X-rays page's look (S992): white card, Portal a solid pill, the tabs a segmented control
_HEAD_CSS = """<style>
.dp-head{background:#fff;border:1px solid #d5dde4;border-radius:12px;box-shadow:0 1px 3px rgba(20,40,60,.08);padding:8px 10px;
 display:flex;flex-wrap:wrap;align-items:center;gap:8px 16px;margin:10px 12px 12px;font-family:"Segoe UI",system-ui,-apple-system,sans-serif;
 line-height:1.4;color:#14181c}
.dp-head a.dp-back{display:inline-flex;align-items:center;gap:6px;min-height:38px;padding:0 14px 0 10px;background:#14456e;color:#fff;
 border-radius:19px;font-size:15px;font-weight:700;text-decoration:none;box-shadow:0 1px 2px rgba(20,69,110,.35)}
.dp-head a.dp-back:hover{background:#0b2d4a}
.dp-head .dp-ttl{display:flex;align-items:center;gap:10px;flex:1 1 auto}
.dp-head .dp-ic{display:inline-flex;width:36px;height:36px;border-radius:10px;background:#e3edf6;color:#14456e;align-items:center;justify-content:center;flex:none}
.dp-head .dp-h1{font-size:20px;font-weight:800;color:#14456e;line-height:1.1;margin:0}
.dp-head .dp-sub{font-size:12px;color:#3c464e;margin:0}
.dp-head nav{display:flex;flex-wrap:wrap;gap:4px;background:#eef2f6;padding:4px;border-radius:12px}
.dp-head nav a{display:inline-flex;align-items:center;gap:6px;min-height:34px;padding:0 12px;font-size:14px;color:#14181c;text-decoration:none;border-radius:9px}
.dp-head nav a:hover{background:#dde6ee}
.dp-head nav a.on{background:#14456e;color:#fff;font-weight:700}
.dp-head svg{flex:none}
header.top #back{display:none}
.wrap>a.bk{display:none}
@media(min-width:761px){.dp-head{margin:8px 10px 10px;padding:6px 10px;gap:6px 10px}.dp-head .dp-sub,.dp-head .dp-ic{display:none}.dp-head .dp-ttl{flex:0 0 auto}}
@media(min-width:600px) and (max-width:1100px) and (any-pointer:coarse){.dp-head{margin:8px 8px 8px;padding:8px;gap:8px}.dp-head .dp-sub,.dp-head .dp-ic{display:none}.dp-head .dp-ttl{flex:0 0 auto}.dp-head a.dp-back,.dp-head nav a{min-height:44px}.dp-head nav a{padding:0 11px}}
@media(min-width:600px) and (max-width:799px) and (any-pointer:coarse){.dp-head .dp-ttl{display:none}}
</style>"""


def _head(here):
    tabs = "".join("<a class='%s' href='%s?desk=%s'%s>%s%s</a>" % ("on" if k == here else "", BASE, k,
                                                               " aria-current='page'" if k == here else "", _svg("pend" if k == "pending" else k), label)
                   for k, label in TABS)
    return ("<div class='dp-head'><a class='dp-back' href='/portal'>%sPortal</a>"
            "<div class='dp-ttl'><span class='dp-ic'>%s</span><div><p class='dp-h1'>Slip desk</p>"
            "<p class='dp-sub'>Slips (OPD &middot; X-ray/Proc &middot; Blood) &middot; Check (X-ray photos &amp; lab reports) &middot; Reports pending</p></div></div>"
            "<nav aria-label='Slip desk tabs'>%s</nav></div>"
            % (_svg("back", 18, 2.4), _svg("desk", 22), tabs))


_BODY_RE = re.compile(r"<body[^>]*>", re.I)
_TITLE_RE = re.compile(r"<title>.*?</title>", re.I | re.S)


def _framed(html, here):
    """Another page's own HTML with the Slip desk header put in right after <body> and the header's style in <head>."""
    m = _BODY_RE.search(html)
    if m is None:
        return None
    head = html[:m.start()]
    i = head.lower().rfind("</head>")
    head = (head[:i] + _HEAD_CSS + head[i:]) if i >= 0 else (head + _HEAD_CSS)
    head = _TITLE_RE.sub("<title>%s</title>" % {"slips": "Slip desk", "check": "Slip desk &middot; Check"}.get(here, "Slip desk &middot; Reports pending"), head, count=1)
    return head + m.group(0) + _head(here) + html[m.end():]


def _inner(fn, *a):
    """Calls another page's own view with g.xp_inner set. (html, code) for a drawn page, or (None, response) for anything
    else (a refusal, a redirect), which is passed on as it is."""
    g.xp_inner = True
    try:
        rv = fn(*a)
    finally:
        g.xp_inner = False
    code = 200
    if isinstance(rv, tuple):
        rv, code = rv[0], (rv[1] if len(rv) > 1 else 200)
    if isinstance(rv, Response):
        if code == 200 and rv.status_code == 200 and (rv.mimetype or "") == "text/html" and not rv.direct_passthrough:
            return rv.get_data(as_text=True), 200
        return None, ((rv, code) if code != 200 and rv.status_code == 200 else rv)
    if code != 200:
        return None, (rv, code)
    return str(rv), 200


def _shell(body, code):
    try:
        html = PD._SL()._shell("Slip desk", body, "en")
    except Exception:                                                  # noqa: BLE001
        html = "<!doctype html><html lang='en'><head><meta charset='utf-8'><title>Slip desk</title></head><body>%s</body></html>" % body
    return Response(html, status=code, mimetype="text/html")


def _cannot(what, old):
    return _shell("<div class='card'><h2>This tab could not be drawn</h2><p>%s is not answering inside the Slip desk just now. "
                  "Open it on its own page: <a class='btn' href='%s'>%s</a></p></div>" % (_esc(what), _esc(old), _esc(what)), 200)


def _slips_dress(html):
    """The desk inside its tab: its title 'Slips'. Nothing else -- its links to Check karein still open the staff queue they count
    (cold review SHOULD 7: the Check tab is his photos page, not that queue)."""
    html = html.replace('<h1 id="ttl">Parchi desk</h1>', '<h1 id="ttl">Slips</h1>', 1)
    return html.replace('<div id="msg" aria-live="polite"></div>', _MONEY_HTML + '<div id="msg" aria-live="polite"></div>', 1)   # S1549


# ---- S1549: his money strip -- consultation, X-ray, procedure and the total of the day on the screen, from the slips
def day_money(con, day):
    """Paise and counts of one day's live slips. Pure read.
    X-ray / procedure: each line's charge less its discount or part refund (slip_item.discount_p holds both).
    Consultation: a slip carries no amount, so it is Docterz's own amount for that patient once an export holds it, and the usual fee until
    then; money given back in cash is taken off always (Docterz is not changed for it), a plain discount only while Docterz has not shown it.
    A slip cancelled, void or missing, or with a refund / radd waiting for approval, counts nothing."""
    def rows(sql, *a):
        cur = con.execute(sql, a)
        names = [c[0] for c in cur.description]
        return [dict(zip(names, r)) for r in cur.fetchall()]

    def maybe(sql, *a):                                                # a table or column not made yet: nothing of that kind
        try:
            return rows(sql, *a)
        except sqlite3.OperationalError as ex:
            if "no such" not in str(ex):
                raise
            return []
    gone = {r["slip_id"] for r in maybe("SELECT slip_id FROM slip_adjust WHERE kind='cancel' AND state IN ('pending','approved')")}
    slips = [s for s in rows("SELECT id, series, clinic_id FROM slip WHERE day=? AND state='ok' ORDER BY slip_no", day) if s["id"] not in gone]
    opd = [s for s in slips if s["series"] == "opd"]
    xp = {s["id"] for s in slips if s["series"] == "xp"}
    fee = int(PD._SL().usual_fee(con, day) or 0)
    billed = {}
    for r in maybe("SELECT clinic_id, amount_p FROM clinic_day_line WHERE business_date=? AND section='consult' AND amount_p>0 ORDER BY sn", day):
        if r["clinic_id"]:
            billed.setdefault(str(r["clinic_id"]), []).append(int(r["amount_p"]))
    off = {}
    for r in maybe("SELECT a.* FROM slip_adjust a JOIN slip s ON s.id=a.slip_id WHERE s.day=? AND a.item_id IS NULL AND a.kind='discount' "
                   "AND a.state IN ('pending','approved')", day):
        off.setdefault(r["slip_id"], []).append((int(r["amount_p"] or 0), r.get("refund_t") == "cash"))
    out = dict(consult=0, xray=0, proc=0, n_consult=len(opd), n_xray=0, n_proc=0, fee_p=fee, unpriced=0)
    for s in opd:
        got = billed.get(str(s["clinic_id"] or ""))
        amt = got.pop(0) if got else fee
        for p, cash in off.get(s["id"], ()):
            if cash or amt >= fee:
                amt -= p
        out["consult"] += max(amt, 0)
    for it in rows("SELECT i.slip_id, i.kind, i.price_p, i.discount_p FROM slip_item i JOIN slip s ON s.id=i.slip_id WHERE s.day=? AND s.state='ok'", day):
        if it["slip_id"] in xp:
            out[it["kind"]] += int(it["price_p"] or 0) - int(it["discount_p"] or 0)
            out["n_" + it["kind"]] += 1
            out["unpriced"] += 0 if it["price_p"] else 1
    out["total"] = out["consult"] + out["xray"] + out["proc"]
    return out


@bp.route(BASE + "/api/money")
def api_money():
    if not _owner():
        return jsonify(ok=False, err="Not permitted"), 403
    SL = PD._SL()
    day = PD._day_arg(request.args.get("day")) or SL._today()
    out = jsonify(ok=True, day=day, day_word={"Aaj": "today", "Kal": "yesterday"}.get(SL._day_word(day), SL._day_word(day)), money=day_money(PD._db(), day))
    out.headers["Cache-Control"] = "no-store"
    return out


_MONEY_HTML = """<style>
#mny{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:1px;background:#b9c6cf;border:1px solid #b9c6cf;border-radius:10px;overflow:hidden;margin:0 0 10px}
#mny>div{background:#fff;padding:7px 12px;min-width:0}#mny span{display:block;font-size:13px;color:#3c464e}#mny b{display:block;font-size:20px;line-height:1.25;font-variant-numeric:tabular-nums;color:#17232c}
#mny .t{background:#eaf2f8}#mny p{grid-column:1/-1;margin:0;background:#fff;padding:4px 12px;font-size:13px;color:#7a4b00}#mny p:empty{display:none}
@media(max-width:560px){#mny{grid-template-columns:repeat(2,minmax(0,1fr))}}
</style><section id="mny" aria-label="Money of the day, from the slips"><div><span id="mny-lc">Consultation</span><b id="mny-c">&ndash;</b></div>
<div><span id="mny-lx">X-ray</span><b id="mny-x">&ndash;</b></div><div><span id="mny-lp">Procedure</span><b id="mny-p">&ndash;</b></div>
<div class="t"><span id="mny-lt">Total</span><b id="mny-t">&ndash;</b></div><p id="mny-n" role="status"></p></section>
<script>(function(){
var day='',seq=0,tm=null,seen='',real=window.fetch,F=function(){return real.apply(window,arguments);};
function $(i){return document.getElementById(i);}
function rs(p){return '\u20b9'+(p/100).toLocaleString('en-IN',{maximumFractionDigits:2});}
function load(){var me=++seq,d=day;F('/finance/slips/deskplace/api/money'+(d?'?day='+encodeURIComponent(d):''),{credentials:'same-origin',cache:'no-store'})
 .then(function(r){if(!r.ok)throw 0;return r.json();}).then(function(j){if(me!==seq||!j.ok)return;var m=j.money;
 $('mny-lc').textContent='Consultation \u00b7 '+m.n_consult;$('mny-lx').textContent='X-ray \u00b7 '+m.n_xray;$('mny-lp').textContent='Procedure \u00b7 '+m.n_proc;
 $('mny-lt').textContent='Total \u00b7 '+j.day_word;$('mny-c').textContent=rs(m.consult);$('mny-x').textContent=rs(m.xray);$('mny-p').textContent=rs(m.proc);$('mny-t').textContent=rs(m.total);
 $('mny-n').textContent=m.unpriced?m.unpriced+' line'+(m.unpriced>1?'s have':' has')+' no charge written, so not counted':'';})
 .catch(function(){if(me===seq){seen='';$('mny-n').textContent='These amounts could not be refreshed just now.';}});}
function soon(){clearTimeout(tm);tm=setTimeout(load,150);}
window.fetch=function(u,o){var p=F.apply(null,arguments);try{var s=String(u&&u.url||u);if(s.indexOf('/finance/slips/desk/api/')>=0){
 var q=/api\/state\?day=([0-9-]+)/.exec(s);
 if(q)p.then(function(r){return r.clone().text();}).then(function(t){var k=q[1]+t;if(k!==seen||q[1]!==day){seen=k;day=q[1];soon();}}).catch(function(){});
 else if(o&&String(o.method||'').toUpperCase()==='POST')p.then(soon,function(){});}}catch(e){}return p;};
load();setInterval(function(){if(!document.hidden)load();},60000);
})();</script>"""


# ---- S1467: Report baaki inside the third tab, its words in English (the page is the staff's, in their words; he only reads it)
_PEND_STYLE = ("<style>header.top{display:none}main{max-width:1000px;padding:0 12px 24px}.menu.tabs{flex-direction:row}body{font-size:15px}.tabs a.mi{min-height:44px;padding:6px 14px;font-size:16px}"
               ".lrow{padding-top:5px;padding-bottom:5px}</style></head>")
_D = r"(\d\d-[A-Z][a-z]{2})"
_PEND_WORDS = (
    (r">(\d+) baaki<", r">\1 pending<"), (r"(\d) · (\d+) der<", r"\1 · \2 late<"), (r">baaki<", ">pending<"), (r">photo baaki<", ">photo pending<"), (r">der ho gayi<", ">late<"),
    (r">baad mein — %s tak<" % _D, r">put off till \1<"), (r">mail bheja (\S+), nahi aaya — dobara bhejein<", r">lab mailed at \1, not come — reception to mail again<"),
    (r">mail bheja (\S+) — aane ka intezaar<", r">lab mailed at \1, waiting for it<"), (r">photo mil gayi — file ho rahi hai<", ">photo has come, being filed<"),
    (r">(\S+) ko daali, file nahi hui — naam / folder dekhein<", r">put in at \1 but not filed — check the name / folder<"), (r">(\S+) ko daali — file hone ka intezaar<", r">put in at \1, waiting to be filed<"),
    (r">X-ray nahi hua — (.{1,40}?) ne (.{1,20}?) likha \(Check karein\)<", r">X-ray not done — written by \1, \2<"),
    (r">naam nahi<", ">no name<"), (r">Blood report baaki<", ">Blood reports pending<"), (r">Koi report baaki nahi\. ", ">No report is pending. "),
    (r">X-ray photo baaki<", ">X-ray photos pending<"), (r">Koi photo baaki nahi\. ", ">No photo is pending. "),
    (r"Photo &quot;X-ray test&quot; folder mein, naam mein clinic ID ke saath\.|Photo \"X-ray test\" folder mein, naam mein clinic ID ke saath\.", 'The photo goes in the "X-ray test" folder, with the clinic ID in its name.'),
    (r">parchi (\d+)<", r">slip \1<"), (r" · parchi (\d+)<", r" · slip \1<"), (r"Check karein par (?:'|&#39;|&#x27;)X-ray nahi hua(?:'|&#39;|&#x27;) likha \(2 din\)", "Answered 'X-ray not done' (last 2 days)"),
    (r"X-ray hua tha aur photo hai to \"Photo daal di\" dabaiye — kaam phir khul jayega\. Sahi hai to \"X-ray nahi hua\"\.", "Reception can open any of these again if the X-ray was taken."),
    (r">Report aayi, ID nahi likha<", ">Reports that came with no clinic ID<"), (r">ID nahi likha<", ">no ID written<"),
    (r"Lab ne mail mein clinic ID nahi likha, aur naam se pakka nahi hua\. Mareez chunein — report us line par jud jayegi\.", "The lab wrote no clinic ID and the name alone does not settle it. Reception picks the patient and the report joins that record."),
    (r">Report aayi, test likha nahi tha<", ">Reports that came with no blood slip<"),
    (r'Walk-in tha to "Test hua tha"; report par ID galat ho to "ID galat" \(Check karein mein theek karein\)\.', "A walk-in test, or a wrong ID on the report. Reception answers which."),
    (r">Report par naam alag<", ">A different name on the report<"), (r">report par: ", ">on the report: "),
    (r'Lab ki report par naam, is ID ke naam se nahi milta\. Wahi mareez ho to "Wahi mareez"; nahi to "ID galat" aur lab ko sahi ID batayein\.', "The name on the report is not this clinic ID's name. Reception answers which is right."),
    (r">Aa gayi \(kal aur aaj\)<", ">Came yesterday and today<"), (r" · naam se juda<", " · placed by the name<"),
    (r"Report kis ki hai\? · (\d+)<", r"Whose report is it? · \1<"), (r"Report par naam aur lab ki likhi ID alag mareez ke hain\. Batane tak report kisi ke record mein nahi jaati\.",
                                                                         "The name on the report and the ID the lab wrote are two different patients. Reception says whose it is; until then it goes into nobody's record."),
    (r" · lab ne ID (\S+) likhi, jo (.{1,60}?) ki hai<", r" · the lab wrote ID \1, which is \2<"), (r" · lab ne ID (\S+) likhi thi<", r" · the lab had written ID \1<"),
    (r">Sahi mareez par daali gayi · (\d+)<", r">Put on the right patient · \1<"),
)


def _pending_dress(html):
    """His Reports pending: the staff page's own header off, its inner links kept on this tab, its words in English."""
    html = html.replace("</head>", _PEND_STYLE, 1).replace('<html lang="hi">', '<html lang="en">', 1).replace("<h1>Report baaki</h1>", "<h1>Reports pending</h1>", 1)
    html = html.replace('href="%s?t=' % PENDING, 'href="%s?desk=pending&amp;t=' % BASE)
    i = html.find("<main>")
    head, body = html[:i], html[i:]
    try:
        out = body
        for a, b in _PEND_WORDS:
            out = re.sub(a, b, out)
    except re.error:                                                   # the staff's words rather than no page
        out = body
    return head + out


@bp.before_app_request
def _s1467_pending_lands_here():
    """His own opening of the staff page -- a console link, or the answer after a tap -- lands on his tab, where the way back is. No one else's."""
    if request.path != PENDING or request.method != "GET":
        return None
    try:
        if not _owner():
            return None
        from urllib.parse import urlencode                             # noqa: PLC0415
        return redirect(BASE + "?" + urlencode([("desk", "pending")] + [(k, v) for k, v in request.args.items() if k not in ("desk", "go")]), code=302)
    except Exception:                                                  # noqa: BLE001 -- the page as it was
        return None


@bp.before_app_request
def _s1816_desk_lands_here():
    """His own opening of the plain desk -- a console line, a phone alert, a saved address -- lands on his Slip desk, its question kept. No one else's."""
    if request.path != DESK or request.method != "GET" or request.args.get("plain"):
        return None
    try:
        if not _owner():
            return None
        from urllib.parse import urlencode                             # noqa: PLC0415
        q = urlencode([(k, v) for k, v in request.args.items(multi=True) if k != "desk"])
        return redirect(BASE + ("?" + q if q else ""), code=302)
    except Exception:                                                  # noqa: BLE001 -- the page as it was
        return None


@bp.route(BASE)
def page():
    if not _owner():
        return _shell("<div class='card'><h2>Not permitted</h2><p>This page is Dr Manoj's alone.</p></div>", 403)
    tab = (request.args.get("desk") or "slips").strip().lower()
    if tab not in TAB_KEYS:
        tab = "slips"
    if tab == "slips":
        html, code = _inner(PD.page)
        if html is None:
            return code
        out = _framed(_slips_dress(html), "slips")
        return Response(out, status=200, mimetype="text/html") if out else _cannot("The slip desk", DESK + "?plain=1")
    if tab == "pending":
        html, code = _inner(PD._SL().pending_page)
        if html is None:
            return code
        out = _framed(_pending_dress(html), "pending")
        return Response(out, status=200, mimetype="text/html") if out else _shell("<div class='card'><h2>This tab could not be drawn</h2></div>", 200)
    CS = sys.modules.get("check_screens")
    if CS is None or getattr(CS, "R", None) is None:
        return _cannot("X-ray photos & lab reports", CHECK_OLD)
    html, code = _inner(CS.owner_page)
    if html is None:
        return code
    out = _framed(html, "check")
    return Response(out, status=200, mimetype="text/html") if out else _cannot("X-ray photos & lab reports", CHECK_OLD)


@bp.route(BASE + "/api/healthz")
def healthz():
    CS = sys.modules.get("check_screens")
    return jsonify(ok=True, kit="S1110", version=VERSION, tabs=list(TAB_KEYS), owner_only=True, desk=PD is not None,
                   check=bool(CS is not None and getattr(CS, "R", None) is not None))
