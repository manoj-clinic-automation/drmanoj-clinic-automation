"""proc_place.py -- S1116_PROC_PLACE (the parent, S622, 06-Dec-2026; the S620 plan v1.1 K2 -- his OK 08:43 IST on mock-up v1.1:
"Procedures becomes one place (list . prices & consumables . procedure room)").

ONE owner page for procedures: https://followup.dr-manoj.in/finance/slips/proc -- three tabs under one header:

    List (opens)            his procedure list (clinic_lists.page('proc')), drawn inside, its own code; above it a month strip --
                            each month from 1-Oct-2026: procedures . fees . casts & slabs . ILI . dressings . Docterz only -- every
                            figure from clinic_lists' own rows_for() and summary(), the same reader as the list (never a second sum)
    Prices & consumables    the procedure half of his rate page (owner_sheets.page, kind proc), drawn inside, its own code; the
                            X-ray half is hidden here (it lives on X-rays > Prices)
    Procedure room          the Scan App's own tiles for the month (spent, procedure revenue, procedures done, Fibrecast in stock,
                            waiting for you, the morning screen) -- read IN HIS BROWSER from the Scan App's own page /scanapp/procroom
                            (#s831tiles, a[data-t]), as the X-rays page reads the Scan App's feed: no figure is worked out here, nothing
                            is read on the server; each tile opens the Procedure room at its place; a link card to Shavez's morning
                            screen (Yesterday's procedures). If the Scan App's page cannot be read, the card says so and links it.

Nothing is copied: each tab calls the page's own view in this same request (g.xp_inner set, the xray_place pattern). The old address
/finance/slips/lists/proc sends HIM here (clinic_lists' own check, his login only, the query kept). Inside the List tab the list's own
'<- Portal / Procedures / X-rays' line is hidden (the header carries Portal). A save on the Prices tab made without JavaScript comes back
to this tab (one after-request hook on the sheets' POST answers marked from=pp; owner_sheets.py is not changed).

Writes nothing; no table of its own; reads finance.db only through clinic_lists' own functions; reads no Scan App file or database.
Gate: clinic_lists' own owner test (the slips checker whose login is manoj). Every other login: 403.
Mounted by clinic_lists.init (its S1116 block, guarded) -- unit 'slips' by its path; finance_app.py is not changed.
No patient name, number or clinic ID in this file (F-185).
"""
import datetime as dt
import re
import sys
import urllib.parse

from flask import Blueprint, Response, g, jsonify, request

VERSION = "S1116-PROC-PLACE-1.0"
BASE = "/finance/slips/proc"
OWNER = "manoj"
TABS = (("list", "List"), ("prices", "Prices &amp; consumables"), ("room", "Procedure room"))
TAB_KEYS = tuple(t[0] for t in TABS)
LIST_OLD = "/finance/slips/lists/proc"
SHEETS = "/finance/clinic/sheets/"
SHEETS_OLD = "/finance/clinic/sheets?kind=proc"
ROOM = "/scanapp/procroom"
MORNING = "/scanapp/procroom/morning"
ROOM_FROM = "2026-04"                       # the procedure room's history starts April 2026 (expense only)
STRIP_MAX = 12                              # months on the strip, newest first (older months stay on the list's own month picker)
YM_RE = re.compile(r"^(20\d\d)-(0[1-9]|1[0-2])$")
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
          "December")
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")

bp = Blueprint("proc_place", __name__)
CL = None                                  # the clinic_lists module, handed in by its init


def init(app, cl_module):
    """Mount only; touches no database (F-303)."""
    global CL
    app.register_blueprint(bp)
    app.after_request(_sheets_back)
    CL = cl_module                         # set only once the page is mounted: the old address redirects only then
    return bp


def _owner():
    """True for the login manoj when clinic_lists' own gate lets him in, else False."""
    try:
        return CL._owner() is not None
    except Exception:                                                  # noqa: BLE001
        return False


def _esc(s):
    return (str(s if s is not None else "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))


def _mname(ym):
    return "%s %s" % (MONTHS[int(ym[5:7]) - 1], ym[:4])


def _ym_shift(ym, k):
    n = int(ym[:4]) * 12 + int(ym[5:7]) - 1 + k
    return "%04d-%02d" % (n // 12, n % 12 + 1)


_ICON = {
    "back": '<path d="M15 18l-6-6 6-6"></path>',
    "proc": '<path d="M4 20l6-6M14 4l6 6M9 15l-3-3 8-8 3 3z"></path><path d="M12 7l5 5"></path>',
    "list": '<path d="M8 6h13M8 12h13M8 18h13"></path><circle cx="4" cy="6" r="1"></circle><circle cx="4" cy="12" r="1"></circle>'
            '<circle cx="4" cy="18" r="1"></circle>',
    "prices": '<path d="M20 12l-8 8-9-9V3h8z"></path><circle cx="7.5" cy="7.5" r="1.5"></circle>',
    "room": '<rect x="3" y="7" width="18" height="13" rx="2"></rect><path d="M8 7V4h8v3M12 11v6M9 14h6"></path>',
}


def _svg(name, size=16, sw=2):
    return ('<svg width="%d" height="%d" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="%s" stroke-linecap="round" '
            'stroke-linejoin="round" aria-hidden="true">%s</svg>' % (size, size, sw, _ICON[name]))


# the header drawn over every tab -- the X-rays page's look (S992) and the Slip desk's (S1110)
_HEAD_CSS = """<style>
.pp-head{background:#fff;border:1px solid #d5dde4;border-radius:12px;box-shadow:0 1px 3px rgba(20,40,60,.08);padding:8px 10px;
 display:flex;flex-wrap:wrap;align-items:center;gap:8px 16px;margin:0 0 12px;font-family:"Segoe UI",system-ui,-apple-system,sans-serif;
 line-height:1.4;color:#14181c}
.pp-head a.pp-back{display:inline-flex;align-items:center;gap:6px;min-height:38px;padding:0 14px 0 10px;background:#14456e;color:#fff;
 border-radius:19px;font-size:15px;font-weight:700;text-decoration:none;box-shadow:0 1px 2px rgba(20,69,110,.35)}
.pp-head a.pp-back:hover{background:#0b2d4a}
.pp-head .pp-ttl{display:flex;align-items:center;gap:10px;flex:1 1 auto}
.pp-head .pp-ic{display:inline-flex;width:36px;height:36px;border-radius:10px;background:#e3edf6;color:#14456e;align-items:center;justify-content:center;flex:none}
.pp-head .pp-h1{font-size:20px;font-weight:800;color:#14456e;line-height:1.1;margin:0}
.pp-head .pp-sub{font-size:12px;color:#3c464e;margin:0}
.pp-head nav{display:flex;flex-wrap:wrap;gap:4px;background:#eef2f6;padding:4px;border-radius:12px}
.pp-head nav a{display:inline-flex;align-items:center;gap:6px;min-height:34px;padding:0 12px;font-size:14px;color:#14181c;text-decoration:none;border-radius:9px}
.pp-head nav a:hover{background:#dde6ee}
.pp-head nav a.on{background:#14456e;color:#fff;font-weight:700}
.pp-head svg{flex:none}
.pp-strip{background:#fff;border:1px solid #d5dde4;border-radius:12px;padding:8px 10px;margin:0 0 12px;overflow-x:auto;
 font-family:"Segoe UI",system-ui,-apple-system,sans-serif}
.pp-strip table{border-collapse:collapse;width:100%;min-width:640px;font-size:14px;font-variant-numeric:tabular-nums}
.pp-strip th,.pp-strip td{padding:5px 8px;border-bottom:1px solid #e3e8ec;text-align:right;white-space:nowrap}
.pp-strip th{font-size:12px;color:#3c464e;font-weight:600}
.pp-strip th:first-child,.pp-strip td:first-child{text-align:left}
.pp-strip tr.on td{background:#e3edf6;font-weight:700}
.pp-strip a{color:#14456e}
.pp-strip .mut{color:#3c464e;font-size:12px;margin:4px 0 0}
</style>"""
_LIST_CSS = "<style>p.nav{display:none!important}</style>"                      # the list's own Portal / Procedures / X-rays line
_PRICES_CSS = "<style>#sec-xray{display:none!important}</style>"                # the X-ray half lives on X-rays > Prices


def _today():
    try:
        return CL._today()
    except Exception:                                                  # noqa: BLE001
        return dt.date.today()


def _head(here, today):
    tabs = "".join("<a class='%s' href='%s?tab=%s'%s>%s%s</a>" % ("on" if k == here else "", BASE, k,
                                                               " aria-current='page'" if k == here else "", _svg(k), label)
                   for k, label in TABS)
    return ("<div class='pp-head'><a class='pp-back' href='/portal'>%sPortal</a>"
            "<div class='pp-ttl'><span class='pp-ic'>%s</span><div><p class='pp-h1'>Procedures</p>"
            "<p class='pp-sub'>List &middot; prices &amp; consumables &middot; procedure room &middot; %s %d %s %d</p></div></div>"
            "<nav aria-label='Procedures tabs'>%s</nav></div>"
            % (_svg("back", 18, 2.4), _svg("proc", 22), DAYS[today.weekday()], today.day, MONTHS[today.month - 1], today.year,
               tabs))


_BODY_RE = re.compile(r"<body[^>]*>", re.I)
_H1_RE = re.compile(r"\s*<h1[^>]*>.*?</h1>", re.I | re.S)
_TITLE_RE = re.compile(r"<title>.*?</title>", re.I | re.S)


def _framed(html, here, today, base=None, css="", after=""):
    """Another page's own HTML with the Procedures header in place of its title (its first <h1> right after <body>)."""
    m = _BODY_RE.search(html)
    if m is None:
        return None
    rest = html[m.end():]
    h = _H1_RE.match(rest)
    if h is not None:
        rest = rest[h.end():]
    head = html[:m.start()]
    extra = (("<base href='%s'>" % base) if (base and "<base " not in head.lower()) else "") + _HEAD_CSS + css
    i = head.lower().find("<head>")
    head = (head[:i + 6] + extra + head[i + 6:]) if i >= 0 else (head + extra)
    head = _TITLE_RE.sub("<title>Procedures</title>", head, count=1)
    return head + m.group(0) + _head(here, today) + after + rest


def _inner(fn, *a):
    """Calls another page's own view with g.xp_inner set. (html, code) for a drawn page, or (None, response) for anything
    else (a refusal, a redirect), which is passed on as it is."""
    was = getattr(g, "xp_inner", False)
    g.xp_inner = True
    try:
        rv = fn(*a)
    finally:
        g.xp_inner = was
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


def _own(here, today, body, code=200):
    try:
        rv = CL._shell("Procedures", body)
        html = rv.get_data(as_text=True)
    except Exception:                                                  # noqa: BLE001
        html = "<!doctype html><html lang='en'><head><meta charset='utf-8'><title>Procedures</title></head><body>%s</body></html>" % body
    out = _framed(html, here, today) if here else None
    return Response(out if out is not None else html, status=code, mimetype="text/html", headers={"Cache-Control": "no-store"})


def _cannot(here, today, what, old):
    return _own(here, today, "<div class='card'><h2>This tab could not be drawn</h2><p>%s is not answering inside the Procedures page "
                             "just now. Open it on its own page: <a class='btn' href='%s'>%s</a></p></div>"
                % (_esc(what), _esc(old), _esc(what)))


# ============================================================================================ the month strip (List tab)
def strip_rows(con, today):
    """[(ym, summary)] newest first, from 1-Oct-2026 -- clinic_lists' own rows_for() and summary() per month."""
    out = []
    ym, lo = today.isoformat()[:7], CL.FROM[:7]
    while ym >= lo and len(out) < STRIP_MAX:
        first, last = CL.month_days(ym)
        d0, d1 = max(first, CL._d(CL.FROM)), min(last, today)
        rows = CL.rows_for(con, "proc", d0.isoformat(), d1.isoformat())
        out.append((ym, CL.summary(rows, "proc")))
        ym = _ym_shift(ym, -1)
    return out


def strip_html(con, today):
    try:
        rows = strip_rows(con, today)
    except Exception:                                                  # noqa: BLE001 -- the list below stands on its own
        return ""
    if not rows:
        return ""
    m = (request.args.get("m") or "").strip()
    typed = any((request.args.get(k) or "").strip() for k in ("q", "f", "t"))
    this = today.isoformat()[:7]
    on = "" if typed else (m if (YM_RE.match(m) and CL.FROM[:7] <= m <= this) else this)   # as clinic_lists._args falls back
    th = ("Month", "Procedures", "Fees", "Casts &amp; slabs", "ILI", "Dressings", "Docterz only")
    body = []
    for ym, s in rows:
        k = s["kinds"]
        cells = ["<a href='%s?tab=list&amp;m=%s'>%s</a>" % (BASE, ym, _esc(_mname(ym) + (" (so far)" if ym == today.isoformat()[:7] else ""))),
                 "%d" % s["n"], CL.rs(s["amt"]), "%d" % k["cast"][0], "%d" % k["ili"][0], "%d" % k["dress"][0], "%d" % k["dz"][0]]
        body.append("<tr%s>%s</tr>" % (" class='on'" if ym == on else "", "".join("<td>%s</td>" % c for c in cells)))
    return ("<div class='pp-strip'><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table>"
            "<p class='mut'>Month by month from the same slips as the list below; a month opens it. Fees include the Docterz-only "
            "charges, as the list's own total does.</p></div>" % ("".join("<th>%s</th>" % h for h in th), "".join(body)))


# ============================================================================================ the Procedure room tab
_ROOM_CSS = """<style>
.pr-tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px;margin:8px 0}
.pr-tiles a{display:flex;flex-direction:column;gap:3px;padding:12px 14px;border-radius:12px;border:1px solid #d5dde4;background:#fff;
 color:#14181c;text-decoration:none;min-height:44px}
.pr-tiles a:hover{border-color:#14456e}
.pr-tiles .tl{font-size:13px;color:#3c464e;font-weight:600}.pr-tiles .tb{font-size:22px;font-weight:800;font-variant-numeric:tabular-nums}
.pr-tiles .ts{font-size:13px;color:#3c464e}
.pr-tiles .fib{display:grid;grid-template-columns:auto auto;gap:2px 12px;font-size:15px}
.pr-tiles .fib b{text-align:right}.pr-tiles .fib b.red{color:#9c2a20}
.pr-wait{color:#3c464e}.pr-bad{background:#fff1cc;border-left:6px solid #8a5a00;padding:8px 10px}
a.pr-card{display:block;border:2px solid #14456e;border-radius:10px;padding:10px 14px;text-decoration:none;color:#14181c;background:#fffdf7}
a.pr-card b{color:#14456e;font-size:17px}
</style>"""

_ROOM_JS = """<script>
(function(){
 var box=document.getElementById('pr-tiles'),msg=document.getElementById('pr-msg'),mo=document.getElementById('pr-morning');
 var ROOM='@ROOM@',YM='@YM@';
 var done=false;
 function fail(){if(done)return;done=true;box.style.display='none';msg.className='pr-bad';
  msg.textContent='The Procedure room\\u2019s figures could not be read just now (you may need to sign in to the Scan App) \\u2014 open it on its own page (the button below).';}
 function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e;}
 function txt(a,s){var n=a.querySelector(s);return n?n.textContent.replace(/\\s+/g,' ').trim():'';}
 var ac=(typeof AbortController!=='undefined')?new AbortController():null,tm=setTimeout(function(){if(ac)ac.abort();fail();},12000);
 fetch(ROOM+'?ym='+YM,{credentials:'same-origin',cache:'no-store',headers:{'Accept':'text/html'},signal:ac?ac.signal:undefined}).then(function(r){
  if(!r.ok)throw new Error('http '+r.status);return r.text();}).then(function(t){
  var d=new DOMParser().parseFromString(t,'text/html'),nav=d.getElementById('s831tiles');
  if(done)return;var ts=nav?nav.querySelectorAll('a[data-t]'):[];if(!ts.length){fail();return;}
  clearTimeout(tm);done=true;
  var used=d.getElementById('s831mo'),uy=used?(used.getAttribute('value')||''):'';
  if(/^\\d{4}-\\d{2}$/.test(uy)&&uy!==YM){var hd=document.getElementById('pr-h');
   var MN=['January','February','March','April','May','June','July','August','September','October','November','December'];
   if(hd)hd.textContent='Procedure room \\u2014 '+MN[+uy.slice(5)-1]+' '+uy.slice(0,4)+' (the month the Scan App shows just now)';}
  box.textContent='';
  Array.prototype.forEach.call(ts,function(a){
   var k=a.getAttribute('data-t')||'',h=a.getAttribute('href')||'',o=el('a');
   o.href=ROOM+'?ym='+YM+(h.charAt(0)==='#'?h:'');o.setAttribute('data-t',k);
   o.appendChild(el('span','tl',txt(a,'.tl')));
   if(k==='fib'){var g=el('span','fib');Array.prototype.forEach.call(a.querySelectorAll('[data-fib]'),function(f){
     g.appendChild(el('span','',f.getAttribute('data-fib')));var b=el('b',f.classList.contains('red')?'red':'',f.textContent.trim());g.appendChild(b);});
    o.appendChild(g);}else{o.appendChild(el('span','tb',txt(a,'.tb')));}
   var s=a.querySelectorAll('.ts');if(s.length)o.appendChild(el('span','ts',s[s.length-1].textContent.replace(/\\s+/g,' ').trim()));
   box.appendChild(o);
   if(k==='morning'&&mo){mo.textContent=(txt(a,'.tb')||'\\u2014')+' \\u00b7 '+(s.length?s[s.length-1].textContent.replace(/\\s+/g,' ').trim():'');}
  });
  msg.textContent='';msg.className='';
 }).catch(fail);
})();
</script>"""


def _room_ym(today):
    ym = (request.args.get("ym") or "").strip()
    this = today.isoformat()[:7]
    return ym if (YM_RE.match(ym) and ROOM_FROM <= ym <= this) else this


def room_body(today):
    ym = _room_ym(today)
    this = today.isoformat()[:7]
    opts, m = [], this
    while m >= ROOM_FROM:
        opts.append("<option value='%s'%s>%s</option>" % (m, " selected" if m == ym else "", _mname(m)))
        m = _ym_shift(m, -1)
    return (_ROOM_CSS +
            "<div class='card'><h2 id='pr-h'>Procedure room &mdash; %s</h2>"
            "<form method='get' action='%s' class='row'><input type='hidden' name='tab' value='room'>"
            "<label for='pr-ym'>Month <select id='pr-ym' name='ym' onchange='this.form.submit()'>%s</select></label>"
            "<noscript><button class='mini' type='submit'>Show</button></noscript></form>"
            "<p id='pr-msg' class='pr-wait'>Reading the Procedure room&hellip;</p>"
            "<div id='pr-tiles' class='pr-tiles' aria-live='polite'></div>"
            "<noscript><p class='pr-bad'>This card needs JavaScript; open the Procedure room below.</p></noscript>"
            "<p class='mut'>The Scan App&rsquo;s own figures, read from its Procedure room page as you open this tab &mdash; each tile "
            "opens it at that place. Nothing is worked out here.</p>"
            "<p><a class='btn' href='%s?ym=%s'>Open the Procedure room</a></p></div>"
            "<div class='card'><a class='pr-card' href='%s'><b>Yesterday&rsquo;s procedures</b> &mdash; Shavez&rsquo;s morning "
            "screen (what each procedure used)<br><span class='mut' id='pr-morning'></span></a></div>"
            % (_esc(_mname(ym)), BASE, "".join(opts), ROOM, ym, MORNING) +
            _ROOM_JS.replace("@ROOM@", ROOM).replace("@YM@", ym))


# ============================================================================================ the route
@bp.route(BASE)
def page():
    today = _today()
    if not _owner():
        return _own("", today, "<div class='card'><h2>Not permitted</h2><p>This page is Dr Manoj's alone.</p></div>", 403)
    tab = (request.args.get("tab") or "list").strip().lower()
    if tab not in TAB_KEYS:
        tab = "list"
    if tab == "room":
        return _own("room", today, room_body(today))
    if tab == "list":
        html, code = _inner(CL.page, "proc")
        if html is None:
            return code
        try:
            strip = strip_html(CL._db(), today)
        except Exception:                                              # noqa: BLE001
            strip = ""
        out = _framed(html, "list", today, css=_LIST_CSS, after=strip)
        return Response(out, status=200, mimetype="text/html", headers={"Cache-Control": "no-store"}) if out else \
            _cannot("list", today, "The procedure list", LIST_OLD)
    OS = sys.modules.get("owner_sheets")
    if OS is None or getattr(OS, "_db", None) is None:
        return _cannot("prices", today, "Procedures & prices", SHEETS_OLD)
    html, code = _inner(OS.page)
    if html is None:
        return code
    html = html.replace("<input type='hidden' name='from' value='xp'>", "<input type='hidden' name='from' value='pp'>")
    out = _framed(html, "prices", today, base=SHEETS, css=_PRICES_CSS)
    return Response(out, status=200, mimetype="text/html", headers={"Cache-Control": "no-store"}) if out else \
        _cannot("prices", today, "Procedures & prices", SHEETS_OLD)


def _sheets_back(resp):
    """A save on the Prices tab made without JavaScript (owner_sheets answers with a redirect to its own page): back to this tab,
    its message kept. Only POSTs to the sheets marked from=pp, only redirects; everything else passes untouched."""
    try:
        if (request.method == "POST" and request.path.startswith(SHEETS) and resp.status_code in (301, 302, 303)
                and (request.values.get("from") or "") == "pp" and CL is not None):
            loc = resp.headers.get("Location") or ""
            sp = urllib.parse.urlsplit(loc)
            if sp.netloc or not sp.path.startswith(SHEETS.rstrip("/")):   # only the sheets' own answer -- never the gate's sign-in
                return resp
            q = dict(urllib.parse.parse_qsl(sp.query))
            keep = [("tab", "prices"), ("kind", "proc")] + [(k, q[k]) for k in ("m", "c") if q.get(k)]
            resp.headers["Location"] = BASE + "?" + urllib.parse.urlencode(keep)
    except Exception:                                                  # noqa: BLE001 -- the sheets' own answer stands
        pass
    return resp


@bp.route(BASE + "/api/healthz")
def healthz():
    OS = sys.modules.get("owner_sheets")
    return jsonify(ok=True, kit="S1116", version=VERSION, tabs=list(TAB_KEYS), owner_only=True, clinic_lists=CL is not None,
                   owner_sheets=bool(OS is not None and getattr(OS, "_db", None) is not None), room_feed=ROOM)

