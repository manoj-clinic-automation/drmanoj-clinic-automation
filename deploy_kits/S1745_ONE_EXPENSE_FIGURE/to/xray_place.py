"""xray_place.py -- S985_ONE_XRAY_PLACE (the parent, 29-Nov-2026; D1120, his "Ok" 00:39 IST on screen v1).

S992 (D1133, D1134): the page refined -- a white header card, Portal a solid pill, icon tabs, every action a
rounded button, 1440 px wide -- and X-ray costing on Income & costs and Today: variable and fixed costs in one place, the real
cost of one X-ray and the break-even. S993: income tax (section 44ADA) as a variable X-ray cost.

ONE owner page for everything about X-rays: https://followup.dr-manoj.in/finance/slips/xray -- five tabs:

    Today (opens)            the films left per size, days left, spare boxes, the order line; the last counted morning
                             (X-rays, films on the slips against the machine, the gap, who counted); Needs you; the month so far
    Film & stock             the film log's own page (xray_film.log_page), shown inside the tab
    X-ray list               the X-ray list (clinic_lists.page('xray')), shown inside the tab
    Income & costs (S988)    the year from April, month by month, closed rows (D1124, his "mockups ok" 07:43 29-Nov): income
                             from the X-ray list's own figures (clinic_lists), drawn here; costs from the Scan App's own figures,
                             read in his browser from its read-only feed /scanapp/xray/api/fy (xray_costs.api_fy) -- never a
                             second sum; net and the running net; the Scan App's own X-ray costs page below, closed. Tab key 'costs'.
    Prices & films per X-ray the X-ray half of 'Procedures & prices' (owner_sheets.page, kind=xray), shown inside the tab

Nothing is copied: each tab calls the page's own code in this same request and draws it under one header. Writes only his X-ray
running costs (S992): two tables of its own, xray_cost_setting and xray_cost_audit (ensure_cost), set from
'My X-ray costs' on Income & costs by the login manoj alone; nothing else. Reads finance.db through the modules it calls; reads the Scan App's assets.db READ ONLY
(mode=ro), as xray_film already does, for one figure: film bills waiting in the sorting desk (money only on the Costs tab).

Gate: the login manoj ONLY (xray_film's own owner test). Every other login: 403. Staff pages are not touched.
Mounted by xray_film.init (guarded) -- unit 'slips' by its path; finance_app.py is not changed.
The old owner addresses /finance/slips/film/log and /finance/slips/lists/xray send HIM here (each module's own check, his
login only, the query kept); g.xp_inner marks the call made from here so they draw instead of sending.
"""
import datetime as dt
import json
import math
import os
import re
import sqlite3
import sys
import urllib.parse

from flask import Blueprint, Response, g, request

VERSION = "S993-XRAY-PLACE-1.4"   # S987: the 1st; S988: Income & costs; S992: refined page + running costs; S993: income tax
BASE = "/finance/slips/xray"
OWNER = "manoj"
TABS = (("today", "Today"), ("film", "Film &amp; stock"), ("list", "X-ray list"), ("costs", "Income &amp; costs"),
        ("prices", "Prices &amp; films per X-ray"))
TAB_KEYS = tuple(t[0] for t in TABS)
SCANAPP_XRAY = "/scanapp/xray"
SCANAPP_DESK = "/scanapp/desk"
PHOTOS = "/finance/records/xray-check"
SHEETS = "/finance/clinic/sheets/"
PHOTO_OLD_DAYS = 7                         # 'waiting to be filed for more than 7 days' (the X-ray photos page's own words)
PHOTO_LOOK_DAYS = 60
DAYS_EN = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
MON = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
          "December")

bp = Blueprint("xray_place", __name__)
XF = None                                  # the xray_film module, handed in by its init


def init(app, xf_module):
    """Mount only; touches no database (F-303)."""
    global XF
    app.register_blueprint(bp)
    XF = xf_module                         # set only once the page is mounted: the old addresses redirect only then
    return bp


def _mod(name):
    """A module the finance app has already mounted, or None (its init never ran, so it cannot serve)."""
    m = sys.modules.get(name)
    return m if (m is not None and getattr(m, "_db", None) is not None) else None


def _esc(s):
    return (str(s if s is not None else "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))


def _d(iso):
    return dt.date.fromisoformat(str(iso)[:10])


def _day_words(iso):
    d = _d(iso)
    return "%s %02d-%s" % (DAYS_EN[d.weekday()][:3], d.day, MON[d.month - 1])


def _long_day(d):
    return "%s %02d-%s-%d" % (DAYS_EN[d.weekday()], d.day, MON[d.month - 1], d.year)


def _rs(p):
    """paise -> Rs text, whole rupees, Indian grouping."""
    v = int(round((p or 0) / 100.0))
    neg, v = v < 0, abs(v)
    s = str(v)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts + [tail])
    return ("-" if neg else "") + "Rs " + s


def _num(v):
    v = float(v)
    return ("%d" % v) if v == int(v) else ("%.1f" % v)


def _owner():
    """True for the login manoj (xray_film's own owner test), else False."""
    try:
        u, _lang, own = XF._user()
    except Exception:                                                  # noqa: BLE001
        return False
    return bool(u) and bool(own) and str(u.get("user") or "") == OWNER


# ============================================================================================ the header drawn over every tab
# S992 (D1133, his rulings 09:58-12:00 29-Nov): one white header card -- Portal a solid accent pill, an X-ray icon tile, the tabs a
# segmented control with an inline stroke icon each; the page 1440 px wide on every tab (framed tabs too: 'html body' outranks the
# shell's 'body'); the ground #eef2f6. The film log, the X-ray list and the prices sheet keep their bodies byte-equal below it.
_ICON = {
    "back": '<path d="M15 18l-6-6 6-6"></path>',
    "next": '<path d="M9 18l6-6-6-6"></path>',
    "down": '<path d="M6 9l6 6 6-6"></path>',
    "xray": '<path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3"></path>'
            '<path d="M12 7v10M9 9.5h6M9 12h6M9 14.5h6"></path>',
    "today": '<circle cx="12" cy="12" r="4"></circle><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2'
             'M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"></path>',
    "film": '<rect x="3" y="4" width="18" height="16" rx="2"></rect><path d="M7 4v16M17 4v16M3 9h4M3 15h4M17 9h4M17 15h4"></path>',
    "film2": '<rect x="3" y="4" width="18" height="16" rx="2"></rect><path d="M7 4v16M17 4v16"></path>',
    "list": '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"></path>',
    "costs": '<path d="M6 4h12M6 9h12M9 4c4 0 6 2 6 5s-2 5-6 5H6l8 7"></path>',
    "prices": '<path d="M20.6 13.4l-7.2 7.2a2 2 0 0 1-2.8 0L3 13V3h10l7.6 7.6a2 2 0 0 1 0 2.8z"></path>'
              '<circle cx="7.5" cy="7.5" r="1.5"></circle>',
    "cal": '<rect x="3" y="5" width="18" height="16" rx="2"></rect><path d="M16 3v4M8 3v4M3 11h18"></path>',
    "warn": '<path d="M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"></path><path d="M12 9v4M12 17h.01"></path>',
    "trend": '<path d="M3 17l6-6 4 4 8-8"></path><path d="M14 7h7v7"></path>',
    "send": '<path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z"></path>',
    "tick": '<path d="M20 6L9 17l-5-5"></path>',
    "bang": '<path d="M12 8v5M12 16h.01"></path>',
    "sliders": '<path d="M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6"></path>',
    "plus": '<path d="M3 12h18M12 3v18"></path>',
}
TAB_ICON = {"today": "today", "film": "film", "list": "list", "costs": "costs", "prices": "prices"}


def _svg(name, size=16, sw=2, color="currentColor"):
    return ('<svg width="%d" height="%d" viewBox="0 0 24 24" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" '
            'stroke-linejoin="round" aria-hidden="true">%s</svg>' % (size, size, color, sw, _ICON[name]))


_HEAD_CSS = """<style>
html body{max-width:1440px;padding:10px 16px 16px;background:#eef2f6}
.xp-head{background:#fff;border:1px solid #d5dde4;border-radius:12px;box-shadow:0 1px 3px rgba(20,40,60,.08);padding:8px 10px;
 display:flex;flex-wrap:wrap;align-items:center;gap:8px 16px;margin:0 0 12px;font-family:"Segoe UI",system-ui,-apple-system,sans-serif;line-height:1.4}
.xp-head a.xp-back{display:inline-flex;align-items:center;gap:6px;min-height:38px;padding:0 14px 0 10px;background:#14456e;color:#fff;
 border-radius:19px;font-size:15px;font-weight:700;text-decoration:none;box-shadow:0 1px 2px rgba(20,69,110,.35)}
.xp-head a.xp-back:hover{background:#0b2d4a}
.xp-head .xp-ttl{display:flex;align-items:center;gap:10px;flex:1 1 auto}
.xp-head .xp-ic{display:inline-flex;width:36px;height:36px;border-radius:10px;background:#e3edf6;color:#14456e;align-items:center;justify-content:center;flex:none}
.xp-head .xp-h1{font-size:20px;font-weight:800;color:#14456e;line-height:1.1;margin:0}
.xp-head .xp-sub{font-size:12px;color:#3c464e;margin:0}
.xp-head nav{display:flex;flex-wrap:wrap;gap:4px;background:#eef2f6;padding:4px;border-radius:12px}
.xp-head nav a{display:inline-flex;align-items:center;gap:6px;min-height:34px;padding:0 12px;font-size:14px;color:#14181c;text-decoration:none;border-radius:9px}
.xp-head nav a:hover{background:#dde6ee}
.xp-head nav a.on{background:#14456e;color:#fff;font-weight:700}
.xp-head svg{flex:none}
</style>"""


def _head(here, today):
    tabs = "".join("<a class='%s' href='%s?tab=%s%s'%s>%s%s</a>" % ("on" if k == here else "", BASE, k,
                                                                   "&amp;kind=xray" if k == "prices" else "",
                                                                   " aria-current='page'" if k == here else "",
                                                                   _svg(TAB_ICON[k]), label)
                   for k, label in TABS)
    return ("<div class='xp-head'><a class='xp-back' href='/portal'>%sPortal</a>"
            "<div class='xp-ttl'><span class='xp-ic'>%s</span><div><p class='xp-h1'>X-rays</p>"
            "<p class='xp-sub'>Everything about X-rays in one place &middot; %s</p></div></div>"
            "<nav aria-label='X-ray tabs'>%s</nav></div>" % (_svg("back", 18, 2.4), _svg("xray", 22), _esc(_long_day(today)), tabs))


_BODY_RE = re.compile(r"<body[^>]*>", re.I)
_H1_RE = re.compile(r"\s*<h1[^>]*>.*?</h1>", re.I | re.S)


def _framed(html, here, today, base=None):
    """Another page's own HTML with the X-rays header in place of its title (its first <h1> right after <body>)."""
    m = _BODY_RE.search(html)
    if m is None:
        return None
    rest = html[m.end():]
    h = _H1_RE.match(rest)
    if h is not None:
        rest = rest[h.end():]
    head = html[:m.start()]
    extra = _HEAD_CSS
    if base:
        extra = "<base href='%s'>" % base + extra
    i = head.lower().find("<head>")
    if i >= 0:
        head = head[:i + 6] + extra + head[i + 6:]
    else:
        head = head + extra
    return head + m.group(0) + _head(here, today) + rest


def _inner(fn, *a):
    """Calls another page's own view with g.xp_inner set. (html, code) for a drawn page, or (None, response) for anything
    else (a redirect, a JSON refusal) which is passed on as it is."""
    g.xp_inner = True
    try:
        rv = fn(*a)
    finally:
        g.xp_inner = False
    code = 200
    if isinstance(rv, tuple):
        rv, code = rv[0], (rv[1] if len(rv) > 1 else 200)
    if isinstance(rv, Response):
        if (code == 200 and rv.status_code == 200 and (rv.mimetype or "") == "text/html" and not rv.direct_passthrough):
            return rv.get_data(as_text=True), 200                       # a drawn page handed back as a Response
        return None, ((rv, code) if code != 200 and rv.status_code == 200 else rv)
    return str(rv), code


def _own_page(here, today, body, code=200):
    html = XF._shell("X-rays", body, "en")
    out = _framed(html, here, today)
    return Response(out if out is not None else html, status=code, mimetype="text/html")


def _cannot(here, today, what, old):
    body = ("<div class='card'><h2>This tab could not be drawn</h2><p>%s is not answering inside the X-rays page just now. "
            "Open it on its own page: <a class='btn' href='%s'>%s</a></p></div>" % (_esc(what), _esc(old), _esc(what)))
    return _own_page(here, today, body, 200)


# ============================================================================================ the Scan App's film bills (READ ONLY)
def film_bills(today):
    """{'ok', 'waiting'} from assets.db (mode=ro): film-group bills still waiting in the sorting desk (status 'draft', not
    rejected, not a second scan, not a continuation page). ok False when the Scan App's database cannot be read. Money is
    never summed here: the Costs tab shows the Scan App's own figures."""
    out = {"ok": False, "waiting": 0}
    try:
        p = XF._assets_path()
        if not p or not os.path.exists(p):
            return out
        a = sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=2)
    except (sqlite3.Error, AttributeError):
        return out
    try:
        cols = {r[1] for r in a.execute("PRAGMA table_info(bills)")}
        if not {"subgroup", "status"} <= cols:
            return out
        subs = tuple(XF.FILM_SUBS)
        where = "subgroup IN (%s) AND COALESCE(status,'') <> 'rejected'" % ",".join("?" * len(subs))
        if "dup_of" in cols:
            where += " AND dup_of IS NULL"
        if "page_of" in cols:
            where += " AND page_of IS NULL"                             # a continuation page is not a bill of its own
        out["waiting"] = int(a.execute("SELECT COUNT(*) FROM bills WHERE " + where + " AND status='draft'", subs).fetchone()[0])
        out["ok"] = True
    except (sqlite3.Error, ValueError, TypeError):
        pass
    finally:
        a.close()
    return out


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
    """One film size on Today. S1123: between two morning counts the films left, the bar, the days and the spare boxes are WORKED OUT from
    the last count and the slips since (xray_film.s1123_estimate); nothing billed since, or no count: the count's own figures."""
    st = XF.size_state(con, size, today)
    lab = XF.SIZE_LABEL[size]
    e = None
    try:
        e = XF.s1123_estimate(con, size, today) if st["left"] is not None else None
    except Exception as _ex_s1123:                                       # noqa: BLE001 -- the count's figures, and said
        print("xray_place S1123 estimate NOT drawn: %s" % _ex_s1123, file=sys.stderr)
    now = dict(st, left=float(e["est"]), days=e["days"], spare=e["spare"]) if e is not None else st
    maybe = e is not None and e["due"] and not st["due"]                 # the worked-out figure says an order, the count does not yet
    if st["due"]:
        chip = "<span class='xp-chip bad'>%sOrder now</span>" % _svg("bang", 13, 3)
    elif maybe:
        chip = "<span class='xp-chip bad'>%sOrder may be due</span>" % _svg("bang", 13, 3)
    elif st["left"] is not None:
        chip = "<span class='xp-chip ok'>%sNo order needed</span>" % _svg("tick", 13, 3)
    else:
        chip = "<span class='xp-chip mut'>Not counted yet</span>"
    out = ["<section class='xp-card' aria-label='%s film'><div class='xp-ch'>%s%s</div>" % (_esc(lab), _cardh("film2", "%s film" % _esc(lab)), chip)]
    if st["left"] is None:
        out.append("<p class='sz'><b>No morning count yet</b></p>")
    else:
        if e is not None:
            out.append("<p class='sz'><b class='xp-big'>about %s</b> <span class='xp-m'>films left now</span></p>" % _num(e["est"]))
        else:
            out.append("<p class='sz'><b class='xp-big'>%s</b> <span class='xp-m'>films left in the machine</span></p>" % _num(st["left"]))
        lv = _level(con, size, now)
        if lv is not None:
            out.append("<div class='xp-bar%s' title='Films left against a full box'><i style='width:%d%%'></i></div>"
                       % (" bad" if (st["due"] or maybe) else "", lv))
    bits = []
    if now["days"] is not None:
        bits.append("About <b>%d day%s</b> left" % (int(now["days"]), "" if int(now["days"]) == 1 else "s"))
    elif st["why"] == "little":
        bits.append("Too few mornings counted to say the days left")
    elif st["why"] == "nouse":
        bits.append("No films used in the last 30 days")
    sp = now["spare"]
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
    n = int(_s1111_waste_month(con, today).get(size) or 0)               # S1111: this month's wasted films, and the way to his form
    out.append("<p class='xp-s'>%s<a href='%s?tab=film#xf-waste'>Write wasted films</a></p>" % (
        ("Wasted this month: %d &middot; " % n) if n else "", BASE))
    if e is not None:
        out.append(_s1123_lines(con, size, today, e, st))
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
    ms = [x for x in sp if x["p"][:7] == ym]                          # S1111 (K3d): only spans that START this month
    st_ = [x for x in sp if x["p"] < f0 <= x["end"]]                    # S1111: a span across the 1st -- its own line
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
        out.append("<p class='xp-s'>%s</p>%s</section>" % (" ".join(notes), _s1111_card_extra(con, today, st_)))
        return "".join(out)
    d1 = ms[-1]["end"]
    p0 = ms[0]["p"]
    d0 = max(p0, f0)                                                    # S1121 (F-2018): the machine's own first morning
    out.append(_cardh("cal", "%s &middot; %s TO %s" % (mon, _esc(_day_words(d0).upper()), _esc(_day_words(d1).upper())),
                      cls="xp-mo"))
    n, sl1 = _xr_counts(con, CL, d0, d1)                                # S1121: X-rays and slips over the machine's mornings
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
        notes.append("The machine was first counted on %s, so all three figures start that morning; X-rays outside these "
                     "days are in %s so far, below." % (_esc(_day_words(p0)), _esc(MONTHS[today.month - 1])))   # S1121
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
    out.append(_s1111_card_extra(con, today, st_))                       # S1111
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
        if x["p"][:7] == ym:                                          # S1111 (K3d)
            for k in XF.SIZE_KEYS:
                used[k] += int(x["machine"].get(k) or 0)
    cells.append(("Films used", " &middot; ".join("%d <span class='xp-s'>%s</span>" % (used[k], _esc(XF.SIZE_LABEL[k]))
                                                                              for k in XF.SIZE_KEYS)
                  + _s1111_wasted_cell(con, today)))                     # S1111: his wasted films beside them
    try:
        cells.append(("Days with a gap", "%d" % XF.s1111_gapdays(con, ym, today)))          # S1111 (K3d)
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
XC.feed('@FEED@?ym=@YM@').then(function(d){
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


# ============================================================================================ Income & costs (S988, D1124)
FY_START = 4                                # the financial year starts in April (the Scan App's own FY_START_MONTH)
SCANAPP_FY = "/scanapp/xray/api/fy"         # the Scan App's read-only feed (xray_costs.api_fy): its own fy_rows / film_ledger


def _fy_of(d):
    """The first year of the financial year holding day d (Apr 2026 - Mar 2027 -> 2026)."""
    return d.year if d.month >= FY_START else d.year - 1


def _ym_add(ym, k):
    y, m = int(ym[:4]), int(ym[5:7]) + k
    while m > 12:
        y, m = y + 1, m - 12
    while m < 1:
        y, m = y - 1, m + 12
    return "%04d-%02d" % (y, m)


def _month_end(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    nx = dt.date(y + (m == 12), 1 if m == 12 else m + 1, 1)
    return nx - dt.timedelta(days=1)


def radd_lines(con, CL, d0, d1):
    """The X-ray list's 'Docterz only' rows that a radd after billing covers -> (count, paise). As day_check's S962 hold
    (_s962_hold), which the morning check already uses: an X-ray/procedure parchi cancelled after billing (slip_adjust kind
    'cancel', pending or approved -- money returned or never taken alike) covers that ID's Docterz X-ray lines of the day; when
    the ID still has another live X-ray/procedure parchi that day, only a line of the radd's own X-ray amounts (a rejected chhoot
    puts the full rate back, as _s962_items). A parchi with no lines written at all (the Radd button on an unwritten slip) counts as
    covering. A radd still pending on a written parchi: the parchi is still on the X-ray list, so its own X-ray lines come out.
    (0, 0) when slip_adjust is not there; any other fault is raised, so the month is told 'could not be read'."""
    if not CL._has(con, "slip_adjust"):
        return 0, 0
    rad, gone, n, p = {}, set(), 0, 0
    for r in con.execute("SELECT a.day, COALESCE(NULLIF(a.clinic_id,''), s.clinic_id) AS cid, s.id AS sid, s.state AS sst "
                         "FROM slip_adjust a JOIN slip s ON s.id=a.slip_id WHERE a.kind='cancel' AND a.state IN ('pending','approved') "
                         "AND s.series='xp' AND a.day>=? AND a.day<=? ORDER BY a.id", (str(d0), str(d1))):
        if r["sid"] in gone:
            continue
        gone.add(r["sid"])
        its = con.execute("SELECT id, price_p, discount_p FROM slip_item WHERE slip_id=? AND kind='xray'", (r["sid"],)).fetchall()
        if r["sst"] == "ok":                                       # a pending radd on a written parchi: the X-ray list still
            for it in its:                                         # shows its lines (Docterz's line is hidden behind it) --
                n, p = n + 1, p + int(it["price_p"] or 0) - int(it["discount_p"] or 0)   # its own lines come out, as listed
        cid = str(r["cid"] or "").strip()
        if not cid:
            continue
        rej = set()
        if its:
            rej = {x[0] for x in con.execute("SELECT item_id FROM slip_adjust WHERE state='rejected' AND item_id IN (%s)"
                                             % ",".join("?" * len(its)), [it["id"] for it in its])}
        amts = rad.setdefault((r["day"], cid), [])                 # the radd's own amounts, as _s962_items: a rejected
        amts.extend(max(0, int(it["price_p"] or 0) - (0 if it["id"] in rej else int(it["discount_p"] or 0))) for it in its)
    if not rad:
        return n, p
    live = set()
    for r in con.execute("SELECT id, day, clinic_id FROM slip WHERE series='xp' AND state='ok' AND day>=? AND day<=?",
                         (str(d0), str(d1))):
        if r["id"] not in gone and str(r["clinic_id"] or "").strip():
            live.add((r["day"], str(r["clinic_id"]).strip()))
    for e in CL.docterz_rows(con, "xray", d0, d1):
        k = (e["day"], e["cid"])
        if k not in rad:
            continue
        if k in live:                                              # another live parchi: only the radd's own amounts
            if int(e["amount_p"] or 0) not in rad[k]:
                continue
            rad[k].remove(int(e["amount_p"] or 0))
        n, p = n + 1, p + int(e["amount_p"] or 0)
    return n, p


def income_month(con, CL, ym, today):
    """One month's X-ray income from the X-ray list's own figures (clinic_lists.rows_for + summary), from the list's first day
    (clinic_lists.FROM) to today. None before the list begins. Paise throughout."""
    first = max(dt.date.fromisoformat(ym + "-01"), dt.date.fromisoformat(CL.FROM))
    last = min(_month_end(ym), today)
    if last < first:
        return None
    rows = CL.rows_for(con, "xray", first.isoformat(), last.isoformat())
    s = CL.summary(rows, "xray")
    dz_n, dz_p = s["dz"]
    rn, rp = radd_lines(con, CL, first.isoformat(), last.isoformat())
    return {"ym": ym, "n": s["n"], "list_p": s["amt"], "slips_p": s["amt"] - dz_p, "dz_n": dz_n, "dz_p": dz_p, "radd_n": rn, "radd_p": rp,
            "disc_p": sum(int(e.get("disc_p") or 0) for e in rows if not e["dz"]), "free": s["free"],
            "income_p": s["amt"] - rp, "from": first.isoformat(), "to": last.isoformat()}


def _month_name(ym, today):
    nm = MONTHS[int(ym[5:7]) - 1]
    return nm + " (so far)" if ym == today.isoformat()[:7] else nm


# ============================================================================================ his X-ray running costs (S992, D1133)
# Two tables of this module's own, made here and nowhere else: xray_cost_setting (key, value_text, set_by, set_at) holds his
# settings; xray_cost_audit (key, old, new, who, when) holds every change, the install seed included (who='seed'). The owner (manoj)
# alone sets them, from 'My X-ray costs' on Income & costs. The Scan App's bills are never summed here: they come to his browser by
# its read-only feed and are added there, line by line, beside these.
COST_SEED = (("staff_month", "35000"), ("power_month", "3000"), ("clean_month", "500"), ("envelope_each", "4"),
             ("other_month", "0"), ("interest_pct", "7"), ("fund_price", "1200000"), ("fund_due", "2033-07"),
             ("fund_from", "2026-11"),
             ("capital", '[["Fuji FDR system", 1200000, "2023-07", 3], ["Room AC", 30000, "2023-07", 3]]'),
             ("tax_deemed_pct", "50"), ("tax_slab_pct", "30"), ("tax_cess_pct", "4"))
# S993 (his words 13:53 + 13:58 29-Nov): income tax as an X-ray cost -- section 44ADA, receipts and total income under Rs 50 lakh:
# tax = income x the taxed share (50 %) x the slab (30 %) x (1 + cess 4 %); no surcharge. A variable cost: it rises with every X-ray.
COST_NUM = ("staff_month", "power_month", "clean_month", "envelope_each", "other_month", "interest_pct", "fund_price",
            "tax_deemed_pct", "tax_slab_pct", "tax_cess_pct")
_YM_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
MAX_CAPITAL = 8


def ensure_cost(con):
    """The two tables, and his settings seeded ONCE from the design's defaults (both tables empty), each seed row audited
    who='seed'. Idempotent; commits."""
    con.execute("CREATE TABLE IF NOT EXISTS xray_cost_setting (key TEXT PRIMARY KEY, value_text TEXT NOT NULL, "
                "set_by TEXT NOT NULL, set_at TEXT NOT NULL)")
    con.execute("CREATE TABLE IF NOT EXISTS xray_cost_audit (id INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT NOT NULL, "
                "old_text TEXT, new_text TEXT, who TEXT NOT NULL, at TEXT NOT NULL)")
    con.commit()

    def missing():
        have = {r[0] for r in con.execute("SELECT key FROM xray_cost_setting")}
        return [(k, v) for k, v in COST_SEED if k not in have]
    if not missing():
        return
    con.execute("BEGIN IMMEDIATE")                                     # two first opens at once seed once
    try:
        todo = missing()                                               # an empty store gets them all; a store from S992 its new keys
        if todo:
            at = XF._stamp()
            for k, v in todo:
                con.execute("INSERT OR IGNORE INTO xray_cost_setting (key, value_text, set_by, set_at) VALUES (?,?,?,?)", (k, v, "seed", at))
                con.execute("INSERT INTO xray_cost_audit (key, old_text, new_text, who, at) VALUES (?,NULL,?,?,?)", (k, v, "seed", at))
        con.commit()
    except Exception:                                                  # noqa: BLE001
        con.rollback()
        raise


def cost_settings(con):
    """His settings, parsed: a figure is None when not set (blank) or not readable; months 'YYYY-MM'; capital a list of
    {name, price, bought, years}. ok False when the tables cannot be read at all."""
    S = {"raw": {}, "saved": False, "ok": False}
    try:
        ensure_cost(con)
        for r in con.execute("SELECT key, value_text FROM xray_cost_setting"):
            S["raw"][r[0]] = r[1]
        S["saved"] = con.execute("SELECT 1 FROM xray_cost_audit WHERE who<>'seed' LIMIT 1").fetchone() is not None
        S["ok"] = True
    except sqlite3.Error:
        pass
    raw = S["raw"]
    for k in COST_NUM:
        v = str(raw.get(k) or "").strip()
        try:
            f = float(v)
            S[k] = f if (f >= 0 and math.isfinite(f)) else None
        except ValueError:
            S[k] = None
    for k in ("fund_due", "fund_from"):
        v = str(raw.get(k) or "").strip()
        S[k] = v if _YM_RE.match(v) else None
    caps = []
    try:
        lst = json.loads(raw.get("capital") or "[]")
    except ValueError:
        lst = []
    for it in (lst if isinstance(lst, list) else []):
        if not isinstance(it, (list, tuple)):
            continue
        try:
            name, price, bought, years = str(it[0]).strip()[:40], float(it[1]), str(it[2]), int(it[3])
        except (TypeError, ValueError, IndexError, KeyError, OverflowError):
            continue
        if name and price > 0 and math.isfinite(price) and _YM_RE.match(bought) and 1 <= years <= 30:
            caps.append({"name": name, "price": price, "bought": bought, "years": years})
    S["capital"] = caps
    return S


def _ym_n(ym):
    return int(ym[:4]) * 12 + int(ym[5:7]) - 1


def _ym_of(n):
    return "%04d-%02d" % (n // 12, n % 12 + 1)


def _mw(ym):
    return "%s %s" % (MON[int(ym[5:7]) - 1], ym[:4])


def annuity_month(price, rate_pct, years):
    """The level monthly charge that pays back price WITH interest in `years` (his word 11:53): price x r / (1 - (1 + r)^-n) / 12."""
    r = rate_pct / 100.0
    return price * r / (1 - (1 + r) ** (-years)) / 12.0 if r > 0 else price / (years * 12.0)


def fund_month(price, rate_pct, months):
    """The level monthly set-aside that grows to price in `months`, earning the year's rate (his word 11:57): P x i / ((1+i)^n - 1),
    i = (1 + r)^(1/12) - 1."""
    i = (1 + rate_pct / 100.0) ** (1 / 12.0) - 1
    return price * i / ((1 + i) ** months - 1) if i > 0 else price / float(months)


def _revenue(con):
    """{ym: (X-ray paise, clinic paise)} from the Docterz day reports (clinic_day_revenue: cons + xray + proc)."""
    out = {}
    try:
        for r in con.execute("SELECT substr(business_date,1,7), SUM(xray_amount_p), SUM(cons_amount_p + xray_amount_p + proc_amount_p) "
                             "FROM clinic_day_revenue GROUP BY 1"):
            if r[0] and r[2]:
                out[r[0]] = (int(r[1] or 0), int(r[2]))
    except sqlite3.Error:
        pass
    return out


def staff_share(rev, ym):
    """(share, how): X-ray revenue / clinic revenue of the month ('month'); no report that month -> the three months before it
    that have one, added up ('last3'); none -> (None, None)."""
    if ym in rev and rev[ym][1] > 0:
        return rev[ym][0] * 1.0 / rev[ym][1], "month"
    n = _ym_n(ym)
    x = t = 0
    for k in range(1, 4):
        p = rev.get(_ym_of(n - k))
        if p:
            x, t = x + p[0], t + p[1]
    if t > 0:
        return x * 1.0 / t, "last3"
    return None, None


def _r2(v):
    return round(float(v), 2)


def month_costs(S, rev, ym, n, inc=None, inc_bad=False):
    """One month's lines, in his order (D1133). Each line [label, tag, rupees, muted]; a 'bill:<key>' tag is a Scan App figure the
    browser fills from the feed (films, papers, machines, batteries) -- never summed here. Returns (variable, fixed, notes)."""
    v, f, notes, unset = [], [], [], 0
    v.append(["X-ray films", "bill:films", None, 0])
    env = S.get("envelope_each")
    if env is None:
        v.append(["Envelopes · not set", "yours", 0, 1])
        unset += 1
    elif n is None:
        v.append(["Envelopes · no X-ray count for this month", "yours", 0, 1])
    else:
        v.append(["Envelopes · %d × Rs %s" % (n, _fig(env)), "yours", _r2(n * env), 0])
    v.append(["Papers marked for X-ray", "bill:papers", None, 0])
    td, ts, tc = S.get("tax_deemed_pct"), S.get("tax_slab_pct"), S.get("tax_cess_pct")
    if td is None or ts is None or tc is None:
        v.append(["Income tax \u00b7 not set", "yours", 0, 1])
        unset += 1
    elif inc_bad:
        v.append(["Income tax \u00b7 income not read", "yours", 0, 1])
        notes.append("This month's income could not be read just now: the costs are without the income tax.")
    elif inc is not None:
        v.append(["Income tax \u00b7 %s%% of income at %s%% + %s%% cess (44ADA)" % (_fig(td), _fig(ts), _fig(tc)), "yours",
                  _r2(inc * td / 100.0 * ts / 100.0 * (1 + tc / 100.0)), 0])
    r = S.get("interest_pct")
    fp, fd, ff = S.get("fund_price"), S.get("fund_due"), S.get("fund_from")
    if fp is None or fd is None or ff is None or r is None:
        f.append(["Replacement fund · not set", "yours", 0, 1])
        unset += 1
    elif _ym_n(ff) <= _ym_n(ym) < _ym_n(fd):
        f.append(["Replacement fund · next machine %s" % _mw(fd), "yours", _r2(fund_month(fp, r, _ym_n(fd) - _ym_n(ff))), 0])
    st = S.get("staff_month")
    if st is None:
        f.append(["Staff · not set", "yours", 0, 1])
        unset += 1
    else:
        sh, how = staff_share(rev, ym)
        if sh is None:
            f.append(["Staff · X-ray share not known (no Docterz day report)", "yours", 0, 1])
            notes.append("No Docterz day report for this month or the three before it: the staff share is left out.")
        elif how == "last3":
            f.append(["Staff · %d%% of %s (the last three months' share)" % (int(round(sh * 100)), _rs(st * 100)), "yours", _r2(st * sh), 0])
            notes.append("No Docterz day report for this month yet: the staff share uses the last three months.")
        else:
            f.append(["Staff · %d%% of %s" % (int(round(sh * 100)), _rs(st * 100)), "yours", _r2(st * sh), 0])
    f.append(["AMC and service", "bill:machines", None, 0])
    for key, label in (("power_month", "Electricity and generator"),):
        x = S.get(key)
        f.append([label + (" · not set" if x is None else ""), "yours", 0 if x is None else _r2(x), 1 if x is None else 0])
        unset += x is None
    f.append(["Batteries", "bill:batteries", None, 0])
    x = S.get("clean_month")
    f.append(["Cleaning and maintenance" + (" · not set" if x is None else ""), "yours", 0 if x is None else _r2(x), 1 if x is None else 0])
    unset += x is None
    caps = S.get("capital") or []
    if caps:
        if r is None:
            f.append(["Bought once · interest not set", "yours", 0, 1])
        else:
            s0 = min(_ym_n(c["bought"]) for c in caps)
            s1 = max(_ym_n(c["bought"]) + c["years"] * 12 for c in caps) - 1
            tot = sum(annuity_month(c["price"], r, c["years"]) for c in caps
                      if _ym_n(c["bought"]) <= _ym_n(ym) < _ym_n(c["bought"]) + c["years"] * 12)
            names = " and ".join(c["name"] for c in caps)
            f.append(["%s · paid back with interest, %s – %s" % (names, _mw(_ym_of(s0)), _mw(_ym_of(s1))), "",
                      _r2(tot), 0 if tot else 1])
    x = S.get("other_month")
    f.append(["Other (your estimate)" + (" · not set" if x is None else ""), "yours", 0 if x is None else _r2(x), 1 if x is None else 0])
    unset += x is None
    if not S.get("ok"):
        notes.append("Your running costs could not be read just now: these costs are without them.")
    elif unset:
        notes.append("Some of your running costs are not set (My X-ray costs): the totals are without them.")
    return v, f, notes


def cost_model(con, CL, months, today, inc=None, err=None):
    """{'m': {ym: {name, mname, n, inc, v, f, notes}}, 'set', 'saved'} for the months asked. inc / err as page_costs reads them;
    read here when not given."""
    S = cost_settings(con)
    rev = _revenue(con)
    out = {"m": {}, "set": bool(S.get("ok")), "saved": bool(S.get("saved"))}
    for ym in months:
        e, bad = None, False
        if inc is not None:
            e, bad = inc.get(ym), (ym in (err or set()))
        elif CL is not None:
            try:
                e = income_month(con, CL, ym, today)
            except Exception:                                          # noqa: BLE001
                e, bad = None, True
        n = e["n"] if e else None
        try:
            v, f, notes = month_costs(S, rev, ym, n, (e["income_p"] / 100.0) if (e and not bad) else None, bad)
        except Exception:                                              # noqa: BLE001
            v = [["X-ray films", "bill:films", None, 0], ["Papers marked for X-ray", "bill:papers", None, 0]]
            f = [["AMC and service", "bill:machines", None, 0], ["Batteries", "bill:batteries", None, 0]]
            notes = ["Your running costs could not be worked out just now: these costs are without them."]
        frac, fx_full = 1.0, None
        if ym == today.isoformat()[:7]:
            dim = _month_end(ym).day
            frac = today.day / float(dim)
            fx_full = _r2(sum(x[2] for x in f if x[1] in ("yours", "")))
            if frac < 1:
                part = "%d of %d days" % (today.day, dim)
                f = [([x[0] + " · " + part, x[1], _r2(x[2] * frac), x[3]] if (x[1] in ("yours", "") and x[2]) else x) for x in f]
                notes = notes + ["This month so far: your fixed running costs are counted for %s; the break-even is the whole "
                                 "month's, against the X-rays the month is on course for." % part]
        out["m"][ym] = {"name": _month_name(ym, today), "mname": MONTHS[int(ym[5:7]) - 1], "n": n,
                        "inc": "err" if bad else (e["income_p"] if e else None), "v": v, "f": f, "notes": notes,
                        "frac": round(frac, 6), "fxfull": fx_full}
    out["t"], at = _s1745_bills(con, months)
    cur = today.isoformat()[:7]
    if at and cur in out["t"] and cur in out["m"]:
        out["m"][cur]["notes"] = out["m"][cur]["notes"] + ["The bills are as Net profit has them, read on %s." % at]
    return out


# ==================================================================================================== S1745_ONE_EXPENSE_FIGURE
# S1745 (the parent, session 828, 30-Dec-2026; D1768, his 11:06 'one source for all expense data, every page reads it'): the films, papers,
# AMC and batteries of a month are the rows of expense_month -- what Net profit counts -- not a second reading in the browser. The feed writes
# them each night from the Scan App's own X-ray costs, and on his Re-read. His own running costs above stay worked out here: the feed reads them from here.
S1745_HEADS = (("films", "xray_films"), ("papers", "xray_papers"), ("machines", "xray_machines"), ("batteries", "xray_batteries"))


def _s1745_bills(con, months):
    """({ym: {films, papers, machines, batteries} in rupees}, when the newest was read). A month with a figure missing is left out: it is read as before."""
    out, at = {}, ""
    try:
        import expense_feed as F                                       # noqa: PLC0415 -- the one reader of the table
        for ym in months:
            R = F.month_rows(con, ym)
            v = [R.get(("clinic", h)) for _k, h in S1745_HEADS]
            if all(x is not None and x["amount_p"] is not None for x in v):
                out[ym] = dict((k, x["amount_p"] / 100.0) for (k, _h), x in zip(S1745_HEADS, v))
                at = max(at, max(str(x["read_at"] or "") for x in v))
        if at:
            at = "%d %s, %s" % (int(at[8:10]), MONTHS[int(at[5:7]) - 1], at[11:16])
    except Exception as ex:                                            # noqa: BLE001 -- the page as before S1745
        print("xray_place S1745: the expense table not read: %s" % ex, file=sys.stderr)
        return {}, ""
    return out, at


def _cm_json(model):
    return ("<script type='application/json' id='xp-cm'>%s</script>"
            % json.dumps(model, ensure_ascii=True, separators=(",", ":")).replace("</", "<\\/"))


_IC_CSS = """<style>
.ic-year{display:grid;grid-template-columns:1.4fr repeat(5,minmax(0,1fr));align-items:center;gap:8px 16px}
.ic-row,.ic-hd{display:grid;grid-template-columns:1.5fr .6fr 1fr 1fr 1fr .8fr 1.1fr;gap:8px;align-items:center}
.ic-hd{font-size:12px;font-weight:700;color:#3c464e;padding:4px 10px;border-bottom:1px solid #d5dde4}
details.ic{border-bottom:1px solid #e3e8ec}
details.ic>summary{cursor:pointer;list-style:none;padding:7px 10px;min-height:34px;font-size:15px;border-radius:8px}
details.ic>summary::-webkit-details-marker{display:none}
details.ic>summary .ic-mo::before{content:'\\25B8\\00a0';color:#3c464e}
details.ic[open]>summary .ic-mo::before{content:'\\25BE\\00a0'}
details.ic[open]>summary{font-weight:700;background:#f1f6fa}
.ic-in{display:grid;grid-template-columns:1fr 1.25fr;gap:24px;padding:8px 10px 12px;font-size:14px}
.ic-in p{margin:0}
.ic-l{display:flex;justify-content:space-between;gap:10px;border-top:1px solid #e3e7ea;padding:3px 0}
.ic-l.ic-mu{color:#3c464e}
.ic-l>span:last-child,.ic-l>b:last-child{white-space:nowrap;text-align:right}
.ic-inc{color:#2c6e2f;font-weight:700;margin:0 0 4px!important}.ic-cost{color:#8a5a00;font-weight:700;margin:0 0 4px!important}
.ic-pos{color:#2c6e2f}.ic-neg{color:#8c2f2f}
.xc-two{display:grid;grid-template-columns:1fr 1fr;gap:18px}
.xc-gh{margin:0 0 2px!important;font-size:13px;font-weight:700;color:#3c464e}.xc-gh span{font-weight:400}
.xc-all{display:flex;justify-content:space-between;gap:10px;background:#f5f8fa;border-radius:8px;padding:6px 10px;font-size:15px;margin-top:6px}
.xc-be{display:flex;align-items:center;gap:8px;background:#e3f1e0;border-radius:8px;padding:6px 10px;font-size:14px;margin-top:6px}
.xc-be svg{flex:none}
details.xp-card>summary{cursor:pointer;list-style:none;display:flex;align-items:center;gap:8px;min-height:30px;padding:0;flex-wrap:wrap}
details.xp-card>summary::-webkit-details-marker{display:none}
.xc-form{display:grid;grid-template-columns:1fr 1fr;gap:16px 28px;padding-top:8px;font-size:14px}
.xc-form>div{display:flex;flex-direction:column;gap:6px}
.xc-r{display:flex;justify-content:space-between;align-items:center;gap:10px}
.xc-in{width:110px;min-height:34px;text-align:right;font-size:15px;border:1px solid #8a9aa6;border-radius:6px;padding:0 8px;
 background:#fffbe6;font-family:inherit;box-sizing:border-box}
.xc-cap{display:grid;grid-template-columns:1.4fr 1fr .9fr .7fr;gap:6px;align-items:center}
.xc-cap .xc-in{width:100%}.xc-cap input.xc-nm{text-align:left}
.xc-btns{display:flex;gap:8px;justify-content:flex-end;flex-wrap:wrap}
button.xp-pill{min-height:36px;padding:0 16px;font-size:14px;border-radius:18px}
.xc-msg{border-radius:8px;padding:6px 10px;font-size:14px;margin:0 0 12px}.xc-msg.ok{background:#e3f1e0;color:#1f5222}
.xc-msg.bad{background:#f7e1df;color:#7a2626}
@media (max-width:760px){.ic-year{grid-template-columns:1fr 1fr}.ic-row,.ic-hd{grid-template-columns:1.3fr .6fr 1fr 1fr}
 .ic-row .ic-x,.ic-hd .ic-x{display:none}.ic-in,.xc-two,.xc-form{grid-template-columns:1fr}}
</style>"""

# the browser half of the costing, shared by Today and Income & costs: the month's lines (the Scan App's bills from its feed + his
# own running costs, drawn here as data), the group totals, the real cost per X-ray and the break-even (rounded UP). No network but
# the page's own feed call.
_COST_JS_CORE = """<script>
var CM=(function(){try{return JSON.parse(document.getElementById('xp-cm').textContent);}catch(e){return {m:{}};}})();
var XC=(function(){
function g3(n){var s=String(n);if(s.length<=3)return s;var h=s.slice(0,-3),t=s.slice(-3),p=[];while(h.length>2){p.unshift(h.slice(-2));h=h.slice(0,-2);}if(h)p.unshift(h);return p.join(',')+','+t;}
function rs(v){var n=Math.round(v),neg=n<0;return (neg?'-':'')+'Rs '+g3(Math.abs(n));}
function esc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}
function bx(b){var r=Math.round(b*10)/10;return (r==Math.round(r)?String(Math.round(r)):String(r))+(r==1?' box':' boxes');}
var PLUS='<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#2c6e2f" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><path d="M3 12h18M12 3v18"></path></svg>';
var MISS=false;
function res(list,c){return (list||[]).map(function(x){var t=String(x[1]||'');if(t.indexOf('bill:')===0){var k=t.slice(5),r=c[k],v=+r;
 if(r===null||r===undefined||r===''||!isFinite(v)){MISS=true;v=0;}return [x[0],'bill',v,0,k];}return [x[0],t,+x[2]||0,x[3]?1:0,''];});}
function sum(l){var s=0;l.forEach(function(x){s+=x[2];});return s;}
function month(ym,c){var m=CM.m&&CM.m[ym];if(!m||!c)return null;MISS=false;var v=res(m.v,c),f=res(m.f,c),V=sum(v),F=sum(f);if(MISS)return null;
 var o={ym:ym,m:m,v:v,f:f,V:V,F:F,A:V+F,n:+m.n||0,inc:(m.inc===null||m.inc===undefined||m.inc==='err')?null:(+m.inc)/100};
 if(o.n){o.per=o.A/o.n;o.vper=o.V/o.n;}
 var fr=+m.frac||1;o.part=fr<0.999999;o.Fm=(o.part&&m.fxfull!==null&&m.fxfull!==undefined)?(F-sum(f.filter(function(x){return x[1]!=='bill';}))+(+m.fxfull)):F;
 o.early=o.part&&fr<0.1;o.ncourse=o.part?Math.round(o.n/fr):o.n;
 if(o.inc!==null&&o.n){o.fee=o.inc/o.n;o.cpx=o.fee-o.vper;o.be=o.cpx>0?Math.ceil(o.Fm/o.cpx-1e-9):null;}
 return o;}
function beShort(o){if(!o||o.be===undefined)return '&mdash;';if(o.be===null)return 'not reached <span class="xp-s xp-blk">the fee does not cover the variable cost</span>';
 if(o.early)return o.be+' X-rays a month <span class="xp-s xp-blk">'+o.n+' so far &middot; too early in the month to say</span>';
 var d=o.ncourse-o.be;return o.be+' X-rays a month <span class="xp-s xp-blk">'+(o.part?'on course for '+o.ncourse+' this month ('+o.n+' so far), ':'this month '+o.n+', ')+Math.abs(d)+(d>=0?' above':' below')+'</span>';}
function beLong(o){if(!o||o.be===undefined)return '';
 if(o.be===null)return '<b>Break-even: not reached.</b> The average fee '+rs(o.fee)+' does not cover the variable '+rs(o.vper)+' per X-ray.';
 if(o.early)return '<b>Break-even: '+o.be+' X-rays a month.</b> Average fee '+rs(o.fee)+' &minus; variable '+rs(o.vper)+' = '+rs(o.cpx)+
  ' per X-ray towards the fixed '+rs(o.Fm)+' (the whole month). '+esc(o.m.mname)+': '+o.n+' X-rays so far &mdash; too early in the month to say.';
 var d=o.ncourse-o.be;return '<b>Break-even: '+o.be+' X-rays a month.</b> Average fee '+rs(o.fee)+' &minus; variable '+rs(o.vper)+' = '+rs(o.cpx)+
  ' per X-ray towards the fixed '+rs(o.Fm)+(o.part?' (the whole month)':'')+'. '+esc(o.m.mname)+': '+(o.part?o.n+' X-rays so far, on course for '+o.ncourse+', ':o.n+' X-rays, ')+
  Math.abs(d)+(d>=0?' above':' below')+' break-even.';}
function tag(t){return t==='bill'?' <span class="xp-tg">bill</span>':(t==='yours'?' <span class="xp-tg y">yours</span>':'');}
function line(x){return '<div class="ic-l'+(x[3]?' ic-mu':'')+'"><span>'+esc(x[0])+tag(x[1])+'</span><span>'+rs(x[2])+'</span></div>';}
function lines(o,fz){var h='<div class="xc-two"><div><p class="xc-gh">Variable <span>&mdash; rise with every X-ray</span></p>';
 o.v.forEach(function(x){h+=line(x);if(x[4]==='films'&&fz){var zk=Object.keys(fz).sort();
  if(zk.length)h+='<div class="ic-l ic-mu"><span>&nbsp;&nbsp;film bought by size (before any credit note):</span><span></span></div>';
  zk.forEach(function(s){var q=fz[s];h+='<div class="ic-l ic-mu"><span>&nbsp;&nbsp;'+esc(s)+(q.boxes?' &middot; '+bx(q.boxes):'')+(q.nobox?' &middot; boxes not read on '+q.nobox:'')+'</span><span>'+rs(q.rs)+'</span></div>';});}});
 h+='<div class="ic-l"><b>Variable</b><b>'+rs(o.V)+(o.n?' <span class="xp-s">('+rs(o.vper)+' per X-ray)</span>':'')+'</b></div></div>';
 h+='<div><p class="xc-gh">Fixed <span>&mdash; the same every month</span></p>';o.f.forEach(function(x){h+=line(x);});
 h+='<div class="ic-l"><b>Fixed</b><b>'+rs(o.F)+'</b></div></div></div>';
 h+='<div class="xc-all"><b>All costs</b><b>'+rs(o.A)+(o.n?' &middot; '+rs(o.per)+' per X-ray':'')+'</b></div>';
 var bl=beLong(o);if(bl)h+='<div class="xc-be">'+PLUS+'<span>'+bl+'</span></div>';
 if(o.m.notes&&o.m.notes.length)h+='<p class="xp-s">'+o.m.notes.map(esc).join(' ')+'</p>';
 return h;}
/* S1745 (D1768): the bills' figures are the expense table's own rows (CM.t), the same as on Net profit; the Scan App's feed is asked for the films' sizes
   alone, and its failure costs only those lines (F-2545). A month the table does not hold is read from the feed, as before. */
function feed(u){var t=CM.t||{},ks=Object.keys(t);
 return fetch(u,{credentials:'same-origin',cache:'no-store',headers:{'Accept':'application/json'}}).then(function(r){
  var ct=r.headers.get('Content-Type')||'';if(!r.ok||ct.indexOf('json')<0)throw new Error('no');return r.json();}).then(function(d){
  if(!d||!d.ok||!d.rows)throw new Error('no');return d;}).catch(function(e){if(!ks.length)throw e;return {ok:true,rows:[],films_by_size:{}};}).then(function(d){
  var by={};d.rows.forEach(function(x){by[x.ym]=x;});ks.forEach(function(m){var x={ym:m};Object.keys(t[m]).forEach(function(k){x[k]=t[m][k];});by[m]=x;});
  return {ok:true,rows:Object.keys(by).sort().map(function(m){return by[m];}),films_by_size:d.films_by_size||{}};});}
return {feed:feed,rs:rs,esc:esc,month:month,lines:lines,beShort:beShort,beLong:beLong};
})();
</script>"""


def _fig(v):
    """A setting shown in its box: whole rupees with Indian grouping, a fraction as typed."""
    if v is None:
        return ""
    if float(v) == int(v):
        return _rs(int(v) * 100)[3:]
    return ("%.2f" % v).rstrip("0").rstrip(".")


def _cost_form(S, msg, posted=None):
    raw = S.get("raw") or {}
    opened = (not S.get("saved")) or msg in ("saved", "bad", "same", "busy")

    def box(name, key, label, hint="", width=""):
        v = S.get(key)
        shown = _fig(v) if v is not None else _esc(raw.get(key) or "")
        if posted is not None:
            shown = _esc(str(posted.get(name) or "")[:40])
        return ("<label class='xc-r'><span>%s%s</span><input class='xc-in' name='%s' inputmode='decimal' value='%s'%s></label>"
                % (label, (" <span class='xp-s'>%s</span>" % hint) if hint else "", name, shown,
                   (" style='width:%s'" % width) if width else ""))
    r = S.get("interest_pct")
    left = ["<div><p style='font-weight:700;color:#3c464e'>Every month</p>",
            box("staff_month", "staff_month", "Staff, whole clinic", "(X-rays carry their share of clinic revenue)"),
            box("power_month", "power_month", "Electricity and generator"),
            box("clean_month", "clean_month", "Cleaning and maintenance"),
            box("envelope_each", "envelope_each", "Envelope, per X-ray"),
            box("other_month", "other_month", "Other (your estimate)", "(aprons, repairs outside the AMC, small items)"),
            "</div>"]
    right = ["<div><p style='font-weight:700;color:#3c464e'>Bought once (paid back with interest, as a monthly charge)</p>",
             "<div class='xc-cap xp-s'><span>Item</span><span>Price</span><span>Bought</span><span>Years</span></div>"]
    caps = S.get("capital") or []
    rows = caps + [None]
    typed = None
    if posted is not None:
        cols = [posted.getlist(k) for k in ("cap_name", "cap_price", "cap_bought", "cap_years")]
        typed = [[str(x or "")[:40] for x in r] for r in zip(*cols)][:MAX_CAPITAL + 1] if cols and len(set(len(x) for x in cols)) == 1 else []
        rows = [None] * (len(typed) or 1)
    for i, c in enumerate(rows):
        if typed:
            right.append("<div class='xc-cap'><input class='xc-in xc-nm' name='cap_name' maxlength='40' aria-label='Item %d name' value='%s'>"
                         "<input class='xc-in' name='cap_price' inputmode='decimal' aria-label='Item %d price' value='%s'>"
                         "<input class='xc-in' name='cap_bought' aria-label='Item %d bought (month and year)' value='%s'>"
                         "<input class='xc-in' name='cap_years' inputmode='numeric' aria-label='Item %d years' value='%s'></div>"
                         % (i + 1, _esc(typed[i][0]), i + 1, _esc(typed[i][1]), i + 1, _esc(typed[i][2]), i + 1, _esc(typed[i][3])))
            continue
        nm = c["name"] if c else ""
        right.append("<div class='xc-cap'><input class='xc-in xc-nm' name='cap_name' maxlength='40' aria-label='Item %d name' value='%s'%s>"
                     "<input class='xc-in' name='cap_price' inputmode='decimal' aria-label='Item %d price' value='%s'>"
                     "<input class='xc-in' name='cap_bought' aria-label='Item %d bought (month and year)' placeholder='Jul 2023' value='%s'>"
                     "<input class='xc-in' name='cap_years' inputmode='numeric' aria-label='Item %d years' value='%s'></div>"
                     % (i + 1, _esc(nm), "" if c else " placeholder='New item'", i + 1, _fig(c["price"]) if c else "", i + 1,
                        _esc(_mw(c["bought"])) if c else "", i + 1, ("%d" % c["years"]) if c else ""))
        if c and r is not None:
            s0, s1 = c["bought"], _ym_of(_ym_n(c["bought"]) + c["years"] * 12 - 1)
            right.append("<p class='xp-s' style='color:#2c6e2f'>%s: paid back with interest in %d year%s (%s &ndash; %s); %s a month "
                         "in those months, Rs 0 after.</p>" % (_esc(c["name"]), c["years"], "" if c["years"] == 1 else "s", _mw(s0),
                                                              _mw(s1), _rs(annuity_month(c["price"], r, c["years"]) * 100)))
    fp, fd, ff = S.get("fund_price"), S.get("fund_due"), S.get("fund_from")
    fw = ""
    if fp is not None and fd and ff and r is not None and _ym_n(fd) > _ym_n(ff):
        fw = "%s a month from %s" % (_rs(fund_month(fp, r, _ym_n(fd) - _ym_n(ff)) * 100), _mw(ff))
    fpv = _fig(fp) if fp is not None else _esc(raw.get("fund_price") or "")
    fdv = _esc(_mw(fd)) if fd else ""
    if posted is not None:
        fpv, fdv = _esc(str(posted.get("fund_price") or "")[:40]), _esc(str(posted.get("fund_due") or "")[:40])
    right.append("<div class='xc-cap'><span>Replacement fund &middot; next machine</span>"
                 "<input class='xc-in' name='fund_price' inputmode='decimal' aria-label='Next machine price' value='%s'>"
                 "<input class='xc-in' name='fund_due' aria-label='Next machine due (month and year)' placeholder='Jul 2033' value='%s'>"
                 "<span class='xp-s'>%s</span></div>" % (fpv, fdv, _esc(fw)))
    right.append(box("interest_pct", "interest_pct", "Interest a year on money tied up (%)", width="80px"))
    right.append("<p style='font-weight:700;color:#3c464e;margin-top:6px'>Income tax (section 44ADA)</p>")
    right.append(box("tax_deemed_pct", "tax_deemed_pct", "Income taxed as profit (%)", "(44ADA: half of receipts)", width="80px"))
    right.append(box("tax_slab_pct", "tax_slab_pct", "Your tax slab (%)", width="80px"))
    right.append(box("tax_cess_pct", "tax_cess_pct", "Health and education cess (%)", width="80px"))
    right.append("<p class='xp-s'>To take an item off, clear its name and price. A box left empty is &lsquo;not set&rsquo; "
                 "and its line is left out.</p>")
    right.append("<div class='xc-btns'><button type='button' class='xp-pill' id='xc-add'>%s Add an item</button>"
                 "<button type='submit' class='xp-pill solid'>Save</button></div></div>" % _svg("plus", 14, 2.4))
    return ("<details class='xp-card' id='my-costs'%s><summary><span class='xp-ti amb'>%s</span><b style='font-size:16px;color:#14456e'>"
            "My X-ray costs</b><span class='xp-s'>&mdash; set once; every month uses them</span></summary>"
            "<form class='xc-form' method='post' action='%s/costs/settings'>%s%s</form></details>"
            "<script>(function(){var b=document.getElementById('xc-add');if(!b)return;b.addEventListener('click',function(){"
            "var rows=document.querySelectorAll('#my-costs .xc-cap');var last=null;for(var i=0;i<rows.length;i++){if(rows[i].querySelector('[name=cap_name]'))last=rows[i];}"
            "if(!last||document.querySelectorAll('#my-costs [name=cap_name]').length>=%d)return;var c=last.cloneNode(true);"
            "[].forEach.call(c.querySelectorAll('input'),function(x){x.value='';});last.parentNode.insertBefore(c,last.nextSibling);"
            "c.querySelector('input').focus();});})();</script>"
            % (" open" if opened else "", _svg("sliders", 18), BASE, "".join(left), "".join(right), MAX_CAPITAL + 1))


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
    wm = _s1111_waste_months(con, today)                                # S1111: the films he wrote off, by month
    shown = False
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
        if any((wm.get(m) or {}).values()):
            out.append(_s1111_waste_line(wm[m]))
            shown = True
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
    if shown:
        out.append(_s1111_waste_js(con, today))
    return _own_page("costs", today, "".join(out))


_IC_JS = """<script>
(function(){
var rs=XC.rs;
function cls(el,v){el.className=el.className.replace(/ ?ic-(pos|neg)/g,'')+(Math.round(v)<0?' ic-neg':' ic-pos');}
function fail(){document.getElementById('ic-warn').hidden=false;
 [].forEach.call(document.querySelectorAll('[data-ic=cost],[data-ic=net],[data-ic=per],[data-ic=run],[data-ic=ytot],[data-ic=ynet],[data-ic=yper]'),function(e){e.innerHTML='&mdash;';});
 [].forEach.call(document.querySelectorAll('[data-ic=lines]'),function(e){e.innerHTML='<p class="xp-s">Not read just now.</p>';});}
XC.feed('@FEED@?ym=@YM@').then(function(d){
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


# ============================================================================================ the route
@bp.route(BASE)
def page():
    today = XF._today()
    if not _owner():
        body = "<div class='card'><h2>Not permitted</h2><p>This page is Dr Manoj's alone.</p></div>"
        return Response(XF._shell("X-rays", body, "en"), status=403, mimetype="text/html")
    tab = (request.args.get("tab") or "today").strip().lower()
    if tab not in TAB_KEYS:
        tab = "today"
    if tab == "today":
        return page_today(today)
    if tab == "costs":
        msg = (request.args.get("msg") or "").strip().lower()
        return page_costs(today, request.args.get("fy"), msg if msg in ("saved", "bad", "same") else "")
    if tab == "film":
        html, code = _inner(XF.log_page)
        if html is None:
            return code
        out = _framed(html, "film", today)
        return Response(out, status=code, mimetype="text/html") if out else _cannot("film", today, "The film log", XF.BASE + "/log")
    if tab == "list":
        CL = _mod("clinic_lists")
        if CL is None:
            return _cannot("list", today, "The X-ray list", "/finance/slips/lists/xray")
        html, code = _inner(CL.page, "xray")
        if html is None:
            return code
        out = _framed(html, "list", today)
        return Response(out, status=code, mimetype="text/html") if out else _cannot("list", today, "The X-ray list",
                                                                                  "/finance/slips/lists/xray")
    OS = _mod("owner_sheets")
    if OS is None:
        return _cannot("prices", today, "Procedures & prices", "/finance/clinic/sheets?kind=xray")
    html, code = _inner(OS.page)
    if html is None:
        return code
    out = _framed(html, "prices", today, base=SHEETS)
    return Response(out, status=code, mimetype="text/html") if out else _cannot("prices", today, "Procedures & prices",
                                                                                "/finance/clinic/sheets?kind=xray")


_MON_IN = {m.lower(): i + 1 for i, m in enumerate(MON)}
_MON_IN.update({m.lower(): i + 1 for i, m in enumerate(MONTHS)})
_FIG_RE = re.compile(r"^\d{1,9}(\.\d{1,2})?$")
_BOX = {"staff_month": "Staff, whole clinic", "power_month": "Electricity and generator", "clean_month": "Cleaning and maintenance",
        "other_month": "Other (your estimate)", "fund_price": "Next machine price", "envelope_each": "Envelope, per X-ray",
        "interest_pct": "Interest a year", "fund_due": "Next machine due", "tax_deemed_pct": "Income taxed as profit",
        "tax_slab_pct": "Your tax slab", "tax_cess_pct": "Health and education cess"}


def _fig_in(s, top=None):
    """A typed figure -> its stored text ('' for an empty box), or None when it is not a plain number (commas, 'Rs' and spaces
    are fine)."""
    s = re.sub(r"(?i)^(rs\.?|₹)", "", str(s or "").strip()).replace(",", "").replace(" ", "").rstrip("%")
    if s == "":
        return ""
    if not _FIG_RE.match(s):
        return None
    v = float(s)
    if top is not None and v > top:
        return None
    return ("%d" % v) if v == int(v) else ("%.2f" % v).rstrip("0").rstrip(".")


def _ym_in(s):
    """'Jul 2023', 'July 2023', '2023-07', '07/2023', '7-2023' -> '2023-07'; '' for an empty box; None when not a month."""
    s = str(s or "").strip()
    if s == "":
        return ""
    m = re.match(r"^([A-Za-z]{3,9})\.?[\s,/-]*(\d{4})$", s)
    w = m.group(1).lower() if m else ""
    hit = [i + 1 for i, nm in enumerate(MONTHS) if m and len(w) >= 3 and nm.lower().startswith(w)]
    if m and len(hit) == 1:
        mo, y = hit[0], int(m.group(2))
    else:
        m = re.match(r"^(\d{4})[-/.](\d{1,2})$", s) or None
        if m:
            y, mo = int(m.group(1)), int(m.group(2))
        else:
            m = re.match(r"^(\d{1,2})[-/.](\d{4})$", s)
            if not m:
                return None
            mo, y = int(m.group(1)), int(m.group(2))
    if not (1 <= mo <= 12 and 2000 <= y <= 2100):
        return None
    return "%04d-%02d" % (y, mo)


def _bad_settings(box="", msg="bad"):
    """A refused save: the page drawn again with what he typed and the box named (nothing written)."""
    return page_costs(XF._today(), None, msg, posted=request.form, badbox=box)


@bp.route(BASE + "/costs/settings", methods=["POST"])
def costs_settings_post():
    """S992: his X-ray running costs saved (manoj only; every other login 403). Each changed key is written with who and when, and
    audited old -> new. A figure not understood saves nothing and says so."""
    from flask import redirect                                         # noqa: PLC0415
    if not _owner():
        body = "<div class='card'><h2>Not permitted</h2><p>This page is Dr Manoj's alone.</p></div>"
        return Response(XF._shell("X-rays", body, "en"), status=403, mimetype="text/html")
    u, _lang, _own = XF._user()
    who = str(u.get("user") or OWNER)
    f = request.form
    new = {}
    # a box the form does not carry (a page opened before an install) leaves its setting as it is (S993 cold review)
    for k in ("staff_month", "power_month", "clean_month", "other_month", "fund_price"):
        if k not in f:
            continue
        v = _fig_in(f.get(k), 10 ** 9)
        if v is None:
            return _bad_settings(_BOX[k])
        new[k] = v
    for k, top in (("envelope_each", 10 ** 5), ("interest_pct", 30)):
        if k not in f:
            continue
        v = _fig_in(f.get(k), top)
        if v is None:
            return _bad_settings(_BOX[k])
        new[k] = v
    if "fund_due" in f:
        v = _ym_in(f.get("fund_due"))
        if v is None:
            return _bad_settings(_BOX["fund_due"])
        new["fund_due"] = v
    for k, top in (("tax_deemed_pct", 100), ("tax_slab_pct", 50), ("tax_cess_pct", 10)):
        if k not in f:
            continue
        v = _fig_in(f.get(k), top)
        if v is None:
            return _bad_settings(_BOX[k])
        new[k] = v
    names, prices, boughts, years = (f.getlist("cap_name"), f.getlist("cap_price"), f.getlist("cap_bought"), f.getlist("cap_years"))
    if not (len(names) == len(prices) == len(boughts) == len(years)) or len(names) > MAX_CAPITAL + 1:
        return _bad_settings("the bought-once list")
    caps = []
    for nm, pr, bo, yr in zip(names, prices, boughts, years):
        nm = re.sub(r"[\x00-\x1f<>]", "", str(nm or "")).strip()[:40]
        if nm == "" and str(pr or "").strip() == "":
            continue                                                   # an empty row, or an item taken off
        p, b = _fig_in(pr, 10 ** 9), _ym_in(bo)
        y = str(yr or "").strip()
        if not nm or not p or b in (None, "") or not re.match(r"^\d{1,2}$", y) or not (1 <= int(y) <= 30) or float(p) <= 0:
            return _bad_settings("the item %s" % (nm or "with no name"))
        caps.append([nm, float(p) if "." in p else int(p), b, int(y)])
    if len(caps) > MAX_CAPITAL:
        return _bad_settings("the bought-once list (at most %d items)" % MAX_CAPITAL)
    if "cap_name" in f:                                                # a form without the list leaves the list as it is
        new["capital"] = json.dumps(caps, ensure_ascii=False)
    con = XF._db()
    try:
        ensure_cost(con)
        old = {r[0]: r[1] for r in con.execute("SELECT key, value_text FROM xray_cost_setting")}
        ff = old.get("fund_from") or ""
        if new.get("fund_due") and _YM_RE.match(ff) and _ym_n(new["fund_due"]) <= _ym_n(ff):
            return _bad_settings("Next machine due (after %s)" % _mw(ff))   # the next machine is due after the fund begins
        at = XF._stamp()
        changed = 0
        for k, v in new.items():
            o = old.get(k)
            if k == "capital":
                try:
                    same = json.loads(o or "[]") == json.loads(v)
                except ValueError:
                    same = False
            else:
                same = (o or "") == v
            if same:
                continue
            cur = con.execute("UPDATE xray_cost_setting SET value_text=?, set_by=?, set_at=? WHERE key=?", (v, who, at, k))
            if cur.rowcount == 0:
                con.execute("INSERT INTO xray_cost_setting (key, value_text, set_by, set_at) VALUES (?,?,?,?)", (k, v, who, at))
            con.execute("INSERT INTO xray_cost_audit (key, old_text, new_text, who, at) VALUES (?,?,?,?,?)", (k, o, v, who, at))
            changed += 1
        if not changed:
            con.execute("INSERT INTO xray_cost_audit (key, old_text, new_text, who, at) VALUES ('(saved, nothing changed)',NULL,NULL,?,?)",
                        (who, at))
        con.commit()
    except sqlite3.Error:
        try:
            con.rollback()
        except sqlite3.Error:
            pass
        return _bad_settings(msg="busy")
    return redirect(BASE + "?tab=costs&msg=%s#my-costs" % ("saved" if changed else "same"))


@bp.route(BASE + "/api/healthz")
def healthz():
    from flask import jsonify                                          # noqa: PLC0415
    return jsonify(ok=True, kit="S993", version=VERSION, income_costs=True, costing=True, income_tax=True, costs_feed=SCANAPP_FY, tabs=list(TAB_KEYS),
                   owner_only=True, film_log=XF is not None, clinic_lists=_mod("clinic_lists") is not None,
                   owner_sheets=_mod("owner_sheets") is not None)


def to_tab(tab, qs):
    """The address of a tab with another page's query kept (the old addresses' redirect)."""
    q = urllib.parse.parse_qsl(qs or "", keep_blank_values=True)
    q = [(k, v) for k, v in q if k != "tab"]
    return BASE + "?" + urllib.parse.urlencode([("tab", tab)] + q)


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


def _s1111_waste_months(con, today):
    """S1111, for page_costs: {month: {size: films}} he wrote off; {} on any fault, said."""
    try:
        XF._ensure(con)
        wm = {}
        for d, v in XF.waste_by_day(con, "2000-01-01", today.isoformat()).items():
            t = wm.setdefault(d[:7], {k: 0 for k in XF.SIZE_KEYS})
            for k in XF.SIZE_KEYS:
                t[k] += int(v.get(k) or 0)
        return wm
    except Exception as _ex_s1111:                                       # noqa: BLE001 -- the tab without it
        print("xray_place S1111 waste line NOT drawn: %s" % _ex_s1111, file=sys.stderr)
        return {}


def _s1111_waste_line(w):
    """Under a month's costs: the films he wrote off that month (information only)."""
    n = sum(w.values())
    return ("<div class='ic-l ic-mu' data-s1111w='%s'><span>Films wasted &mdash; %d film%s (%s) <span class='xp-s'>information "
            "only: their money is already in the bills</span></span><span data-s1111rs>&hellip;</span></div>" % (
                _esc(json.dumps(w)), n, "" if n == 1 else "s",
                " &middot; ".join("%s %d" % (_esc(XF.SIZE_LABEL[k]), w[k]) for k in XF.SIZE_KEYS if w[k])))


def _s1111_waste_js(con, today):
    return (_S1111_IC_JS.replace("@FEED@", SCANAPP_FY).replace("@YM@", today.isoformat()[:7])
            .replace("@LAB@", json.dumps(dict(XF.SIZE_LABEL)).replace("'", "\\'"))
            .replace("@PB@", str(int(XF._num_setting(con, "box.films")))))


# ==================================================================================================== S1123_FILM_ESTIMATE
# S1123 (the parent, S626, 06-Dec-2026): between two morning counts each size card on Today shows the films left WORKED OUT from the
# last count and the slips since (xray_film.s1123_estimate) -- the big number, the level bar, the days left and the spare boxes --
# with one line saying what it was worked from; when the slips ran past the box, "a new box has likely gone in"; when the worked-out
# figure says an order is due and the count does not yet, one amber line. Nothing is written; the next count is the record.


def _s1123_lines(con, size, today, e, st):
    """The card's words from the estimate e (xray_film.s1123_estimate) and the count's state st."""
    cnt = ("the count of %s" % _day_words(e["count_day"])) if e["count_day"] < today.isoformat() else "this morning&rsquo;s count"
    what = "%d film%s on the slips since" % (e["billed"], "" if e["billed"] == 1 else "s")
    if e["wasted"]:
        what += " and %d wasted" % e["wasted"]
    out = ["<p class='xp-s'>Worked out from %s (%d left) and %s.</p>" % (cnt, e["count_left"], what)]
    if e["boxes"]:
        out.append("<p class='xp-14'><b>A new box has likely gone in</b> &mdash; the slips ran past the %d films left. The next "
                   "morning count confirms it.</p>" % e["count_left"])
    if e["due"] and not st["due"]:
        out.append("<p class='xp-14 xp-neg'><b>An order may be due</b> &mdash; the next morning count confirms it.</p>")
    return "".join(out)
