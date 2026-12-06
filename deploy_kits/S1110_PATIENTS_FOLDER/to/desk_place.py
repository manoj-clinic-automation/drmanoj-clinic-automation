"""desk_place.py -- S1110_PATIENTS_FOLDER (the parent, S622, 06-Dec-2026; the S620 plan K1 -- his rulings 08:33 IST and his OK 08:43 IST
on mock-up v1.1: "one tile for the slip desk and the check"; "I don't like Hindi names in my portal").

ONE owner page for the slip desk and its check: https://followup.dr-manoj.in/finance/slips/deskplace -- two tabs under one header:

    Slips (opens)  the parchi desk -- OPD, X-ray/Proc and Blood on one page (parchi_desk.page), drawn inside, its own code
    Check          his X-ray photos & lab reports page (check_screens.owner_page), drawn inside, its own code
and one link beside the tabs: Reports pending (/finance/slips/pending, slip_log's page, unchanged).

Nothing is copied: each tab calls the page's own view in this same request and draws it under one header (the xray_place pattern,
g.xp_inner set during the call). On the Slips tab the desk's own '<- Menu' link is hidden, its title reads 'Slips' (its links to
Check karein still open the staff queue they count); on the Check tab the page's own '<- Patient records' link is hidden. Nothing else of
either page changes. Writes nothing; no table of its own; reads only through the two pages' own code.

The tab key is ?desk=slips|check -- not 'tab', which the check page reads for its own inner tabs. The desk's own ?day= and ?lab= pass
through to it unchanged.

Gate: the login manoj ONLY (the desk's own gate first -- slips maker/checker -- then the login name). Every other login: 403. The old
addresses /finance/slips/desk and /finance/records/xray-check stay live and are not redirected (staff and the slips menu use them).
Mounted by parchi_desk.init (its S1110 block, guarded) -- unit 'slips' by its path; finance_app.py is not changed.
No patient name, number or clinic ID in this file (F-185).
"""
import re
import sys

from flask import Blueprint, Response, g, jsonify, request

VERSION = "S1110-DESK-PLACE-1.0"
BASE = "/finance/slips/deskplace"
OWNER = "manoj"
TABS = (("slips", "Slips"), ("check", "Check"))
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
.dp-head a.dp-pend{display:inline-flex;align-items:center;gap:6px;min-height:34px;padding:0 12px;font-size:14px;color:#14456e;text-decoration:none;
 border:1px solid #14456e;border-radius:9px;background:#fff}
.dp-head a.dp-pend:hover{background:#e3edf6}
.dp-head svg{flex:none}
header.top #back{display:none}
.wrap>a.bk{display:none}
</style>"""


def _head(here):
    tabs = "".join("<a class='%s' href='%s?desk=%s'%s>%s%s</a>" % ("on" if k == here else "", BASE, k,
                                                               " aria-current='page'" if k == here else "", _svg(k), label)
                   for k, label in TABS)
    return ("<div class='dp-head'><a class='dp-back' href='/portal'>%sPortal</a>"
            "<div class='dp-ttl'><span class='dp-ic'>%s</span><div><p class='dp-h1'>Slip desk</p>"
            "<p class='dp-sub'>Slips (OPD &middot; X-ray/Proc &middot; Blood) &middot; Check (X-ray photos &amp; lab reports)</p></div></div>"
            "<nav aria-label='Slip desk tabs'>%s</nav><a class='dp-pend' href='%s'>%sReports pending</a></div>"
            % (_svg("back", 18, 2.4), _svg("desk", 22), tabs, PENDING, _svg("pend")))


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
    head = _TITLE_RE.sub("<title>%s</title>" % ("Slip desk" if here == "slips" else "Slip desk &middot; Check"), head, count=1)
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
    return html.replace('<h1 id="ttl">Parchi desk</h1>', '<h1 id="ttl">Slips</h1>', 1)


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
        return Response(out, status=200, mimetype="text/html") if out else _cannot("The slip desk", DESK)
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
