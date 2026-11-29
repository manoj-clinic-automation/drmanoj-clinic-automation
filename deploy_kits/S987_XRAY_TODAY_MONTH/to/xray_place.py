"""xray_place.py -- S985_ONE_XRAY_PLACE (the parent, 29-Nov-2026; D1120, his "Ok" 00:39 IST on screen v1).

ONE owner page for everything about X-rays: https://followup.dr-manoj.in/finance/slips/xray -- five tabs:

    Today (opens)            the films left per size, days left, spare boxes, the order line; the last counted morning
                             (X-rays, films on the slips against the machine, the gap, who counted); Needs you; the month so far
    Film & stock             the film log's own page (xray_film.log_page), shown inside the tab
    X-ray list               the X-ray list (clinic_lists.page('xray')), shown inside the tab
    Costs                    the Scan App's own X-ray costs page (/scanapp/xray), shown in a frame -- READ ONLY, nothing of the
                             Scan App changed -- with the film bills still waiting in the sorting desk
    Prices & films per X-ray the X-ray half of 'Procedures & prices' (owner_sheets.page, kind=xray), shown inside the tab

Nothing is copied: each tab calls the page's own code in this same request and draws it under one header. Writes nothing:
no table, no setting, no audit row. Reads finance.db through the modules it calls; reads the Scan App's assets.db READ ONLY
(mode=ro), as xray_film already does, for one figure: film bills waiting in the sorting desk (money only on the Costs tab).

Gate: the login manoj ONLY (xray_film's own owner test). Every other login: 403. Staff pages are not touched.
Mounted by xray_film.init (guarded) -- unit 'slips' by its path; finance_app.py is not changed.
The old owner addresses /finance/slips/film/log and /finance/slips/lists/xray send HIM here (each module's own check, his
login only, the query kept); g.xp_inner marks the call made from here so they draw instead of sending.
"""
import datetime as dt
import os
import re
import sqlite3
import sys
import urllib.parse

from flask import Blueprint, Response, g, request

VERSION = "S987-XRAY-PLACE-1.1"   # S987: the count card on Today runs from the 1st of the month
BASE = "/finance/slips/xray"
OWNER = "manoj"
TABS = (("today", "Today"), ("film", "Film &amp; stock"), ("list", "X-ray list"), ("costs", "Costs"),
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
_HEAD_CSS = """<style>
.xp-head{max-width:1180px;margin:0 auto 12px}
.xp-head a.xp-back{display:inline-block;min-height:44px;line-height:44px;color:#14456e;font-size:16px;text-decoration:none}
.xp-head .xp-h1{font-size:28px;font-weight:700;color:#14456e;margin:0}
.xp-head .xp-sub{font-size:15px;color:#3c464e;margin:0 0 8px}
.xp-head nav{display:flex;flex-wrap:wrap;gap:6px;border-bottom:2px solid #8a9aa6}
.xp-head nav a{display:inline-block;min-height:44px;line-height:44px;padding:0 14px;font-size:16px;color:#14181c;
 text-decoration:none;border-radius:8px 8px 0 0;background:#eef2f5}
.xp-head nav a.on{background:#14456e;color:#fff;font-weight:700}
</style>"""


def _head(here, today):
    tabs = "".join("<a class='%s' href='%s?tab=%s%s'%s>%s</a>" % ("on" if k == here else "", BASE, k,
                                                                 "&amp;kind=xray" if k == "prices" else "",
                                                                 " aria-current='page'" if k == here else "", label)
                   for k, label in TABS)
    return ("<div class='xp-head'><a class='xp-back' href='/portal'>&larr; Portal</a>"
            "<p class='xp-h1'>X-rays</p><p class='xp-sub'>Everything about X-rays in one place &middot; %s</p>"
            "<nav aria-label='X-ray tabs'>%s</nav></div>" % (_esc(_long_day(today)), tabs))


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
def _size_card(con, size, today):
    st = XF.size_state(con, size, today)
    lab = XF.SIZE_LABEL[size]
    out = ["<div class='card'><h3>%s film</h3>" % _esc(lab)]
    if st["left"] is None:
        out.append("<p class='sz'><b>No morning count yet</b></p>")
    else:
        out.append("<p class='sz'><b>%s</b> films left in the machine</p>" % _num(st["left"]))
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
    out.append("<p>%s</p>" % " &middot; ".join(bits))
    if st["due"]:
        out.append("<p class='gapc'>Order now</p>")
        link, _r = XF.wa_order_link(con, size)
        if link:
            out.append("<p><a class='btn wa' href='%s' target='_blank' rel='noopener'>Send the order on WhatsApp</a></p>"
                       % _esc(link))
        else:
            out.append("<p class='mut'>No films supplier number yet &mdash; add it under Film &amp; stock.</p>")
    elif st["left"] is not None:
        out.append("<p class='okc'>No order needed</p>")
    out.append("</div>")
    return "".join(out)


def _xr_slips(con, CL, d0, d1):
    """(X-rays, films on the slips) from the slips for d0..d1 -- either None when it cannot be read."""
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
    bits = []
    if n is not None:
        bits.append("<b>%d</b> X-ray%s" % (n, "" if n == 1 else "s"))
    if sl is not None:
        bits.append("<b>%d</b> film%s on the slips" % (sl, "" if sl == 1 else "s"))
    return ("<p class='sz'>%s</p>" % " &middot; ".join(bits)) if bits else ""


def _last_morning(con, today, CL):
    """S987 (his words 07:32 + 07:36 29-Nov): the month from the 1st. X-rays and films on the slips from the 1st (the slips
    hold every day); the machine only between two morning counts -- every counted span that ends this month, added up. The gap
    of a late count still waiting for the next morning's count is held back, as the film log holds it (log_spans)."""
    sp, ds = XF.log_spans(con, today)
    ym = today.isoformat()[:7]
    first = today.replace(day=1)
    f0 = first.isoformat()
    mon = _esc(MONTHS[today.month - 1].upper())
    ms = [x for x in sp if x["end"][:7] == ym]
    not_in = today.weekday() != 6 and (not ds or ds[-1] != today.isoformat())
    out = ["<div class='card'>"]
    if not ms:
        y = (today - dt.timedelta(days=1)).isoformat()
        out.append("<h3>%s FROM THE 1ST</h3>" % mon)
        if y >= f0:
            out.append(_xr_slips(con, CL, f0, y).replace("<p class='sz'>", "<p class='sz'>To %s: " % _esc(_day_words(y)), 1))
        mine = [d for d in ds if d[:7] == ym]
        if mine:
            out.append("<p class='mut'>Counted from %s; the films are compared with the slips from the next morning's "
                       "count.</p>" % _esc(_day_words(mine[0])))
        else:
            out.append("<p class='mut'>No morning counted this month yet.</p>")
        if not_in:
            out.append("<p class='mut'>Today's morning count is not in yet.</p>")
        out.append("</div>")
        return "".join(out)
    d1 = ms[-1]["end"]
    p0 = ms[0]["p"]
    out.append("<h3>%s &middot; %s TO %s</h3>" % (mon, _esc(_day_words(f0).upper()), _esc(_day_words(d1).upper())))
    out.append(_xr_slips(con, CL, f0, d1))
    sl = {k: sum(int(x["slips"].get(k) or 0) for x in ms) for k in XF.SIZE_KEYS}
    ma = {k: sum(int(x["machine"].get(k) or 0) for x in ms) for k in XF.SIZE_KEYS}
    if p0 > f0:
        out.append("<p class='mut'>From %s, the first morning counted this month &mdash; the machine is counted only from "
                   "then:</p>" % _esc(_day_words(p0)))
    elif p0 < f0 and ms[0].get("late"):
        out.append("<p class='mut'>The machine from %s &mdash; a late count joined the counts across the 1st:</p>"
                   % _esc(_day_words(p0)))
    elif p0 < f0:
        out.append("<p class='mut'>The machine from %s, the last count before the 1st:</p>" % _esc(_day_words(p0)))
    closed = [x for x in ms if not x.get("pending")]
    out.append("<p>Films on the slips <b>%d</b> &middot; used by the machine <b>%d</b>%s</p>"
               % (sum(sl.values()), sum(ma.values()),
                  " <span class='sm'>(with the late count)</span>" if len(closed) < len(ms) else ""))
    gap = {k: sum(int(x["gap"].get(k) or 0) for x in closed) for k in XF.SIZE_KEYS}
    gaps = [(XF.SIZE_LABEL[k], gap[k]) for k in XF.SIZE_KEYS if gap[k] != 0]
    upto = (" to %s" % _day_words(closed[-1]["end"])) if (closed and len(closed) < len(ms)) else ""
    if not closed:
        pass
    elif gaps:
        out.append("<p class='gapc'>Gap%s: %s</p>" % (_esc(upto), _esc(" · ".join("%s %+d" % (lab, v) for lab, v in gaps))))
    else:
        out.append("<p class='okc'>No gap%s &mdash; slips and machine agree</p>" % _esc(upto))
    if len(closed) < len(ms):
        out.append("<p class='mut'>The newest count was late &mdash; its gap is held back and told with the next morning's "
                   "count.</p>")
    s = ms[-1]
    who = XF.name_of(s.get("by"))
    at = str(s.get("at") or "")[11:16]
    if who:
        out.append("<p class='mut'>Last counted by %s%s on %s</p>" % (_esc(who), (" at " + _esc(at)) if at else "",
                                                                    _esc(_day_words(s["q"]))))
    if not_in:
        out.append("<p class='mut'>Today's morning count is not in yet.</p>")
    out.append("</div>")
    return "".join(out)


def _needs(con, today, CL, OS, fb):
    rows = []
    if fb["ok"] and fb["waiting"]:
        n = fb["waiting"]
        rows.append(("%d scanned film bill%s %s waiting in the sorting desk &mdash; %s not accepted there yet"
                     % (n, "" if n == 1 else "s", "is" if n == 1 else "are", "it is" if n == 1 else "they are"),
                     SCANAPP_DESK, "Open the sorting desk &rarr;"))
    if OS is not None:
        try:
            ns = [r for r in OS.services(con, "xray") if r["active"] and r["status"] == "approved"
                  and r.get("film") is not None and not (r["film"][0] or "")]
            if ns:
                rows.append(("%d X-ray kind%s %s no film size set &mdash; %s films are not counted"
                             % (len(ns), "" if len(ns) == 1 else "s", "has" if len(ns) == 1 else "have",
                                "its" if len(ns) == 1 else "their"),
                             "%s?tab=prices&kind=xray" % BASE, "Set films per X-ray &rarr;"))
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
                             "%s?tab=list&nf=1&f=%s&t=%s" % (BASE, d0, (today - dt.timedelta(days=PHOTO_OLD_DAYS + 1)).isoformat()), "See them in the X-ray list &rarr;"))
        except Exception:                                              # noqa: BLE001
            pass
    if not rows:
        return "<div class='card'><h2>Needs you</h2><p class='okc'>Nothing needs you.</p></div>"
    out = ["<div class='card remind'><h2>Needs you (%d)</h2>" % len(rows)]
    for words, href, link in rows:
        out.append("<div class='hn'><span class='hl'>%s</span><a href='%s'>%s</a></div>" % (words, _esc(href), link))
    out.append("</div>")
    return "".join(out)


def _month_so_far(con, today, CL):
    ym = today.isoformat()[:7]
    first = today.replace(day=1)
    cells = []
    if CL is not None:
        try:
            s = CL.summary(CL.rows_for(con, "xray", first.isoformat(), today.isoformat()), "xray")
            cells.append(("X-rays", "%d" % s["n"]))
            cells.append(("X-ray fees", _rs(s["amt"])))
        except Exception:                                              # noqa: BLE001
            pass
    sp, _ds = XF.log_spans(con, today)
    used = {k: 0 for k in XF.SIZE_KEYS}
    for x in sp:
        if x["end"][:7] == ym:
            for k in XF.SIZE_KEYS:
                used[k] += int(x["machine"].get(k) or 0)
    cells.append(("Films used (morning counts ending this month)", " &middot; ".join("%d <span class='sm'>%s</span>" % (used[k], _esc(XF.SIZE_LABEL[k]))
                                                  for k in XF.SIZE_KEYS)))
    cells.append(("Film bought", "<a href='%s?tab=costs'>see Costs &rarr;</a>" % BASE))   # the Scan App's own sum, never a second one
    try:
        cells.append(("Days with a gap", "%d" % XF.month_log(con, ym, today)["gapdays"]))
    except Exception:                                                  # noqa: BLE001
        pass
    grid = "".join("<div><p class='mut'>%s</p><p class='sz'><b>%s</b></p></div>" % (k, v) for k, v in cells)
    return "<div class='card'><h2>%s so far</h2><div class='two'>%s</div></div>" % (MONTHS[today.month - 1], grid)


def page_today(today):
    con = XF._db()
    XF._ensure(con)
    try:
        XF.sync_purchases(con)                                          # as the film log does on every open
    except Exception:                                                  # noqa: BLE001
        pass
    CL, OS = _mod("clinic_lists"), _mod("owner_sheets")
    fb = film_bills(today)
    body = ["<div class='two'>"]
    for size in XF.SIZE_KEYS:
        body.append(_size_card(con, size, today))
    body.append(_last_morning(con, today, CL))
    body.append("</div>")
    body.append(_needs(con, today, CL, OS, fb))
    body.append(_month_so_far(con, today, CL))
    body.append("<p class='mut'>Staff pages stay as they are: Shavez's morning film count and the staff X-ray list. "
                "Only your side is one place.</p>")
    return _own_page("today", today, "".join(body))


# ============================================================================================ Costs
def page_costs(today):
    fb = film_bills(today)
    out = []
    if fb["ok"] and fb["waiting"]:
        n = fb["waiting"]
        out.append("<div class='card remind'><p>%d film bill%s waiting in the sorting desk &mdash; not accepted there yet. "
                   "<a class='btn' href='%s'>Open the sorting desk</a></p></div>"
                   % (n, "" if n == 1 else "s", SCANAPP_DESK))
    out.append("<div class='card'><p class='mut'>The Scan App's X-ray costs page, read here. Film bills come in by themselves "
               "when staff scan them. <a class='btn' href='%s' target='_blank' rel='noopener'>Open it on its own page</a></p>"
               "<iframe src='%s' title='X-ray costs' loading='lazy' style='width:100%%;height:1600px;border:1px solid #8a9aa6;"
               "border-radius:8px;background:#fff'></iframe></div>" % (SCANAPP_XRAY, SCANAPP_XRAY))
    return _own_page("costs", today, "".join(out))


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
        return page_costs(today)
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


@bp.route(BASE + "/api/healthz")
def healthz():
    from flask import jsonify                                          # noqa: PLC0415
    return jsonify(ok=True, kit="S985", version=VERSION, tabs=list(TAB_KEYS), owner_only=True,
                   film_log=XF is not None, clinic_lists=_mod("clinic_lists") is not None,
                   owner_sheets=_mod("owner_sheets") is not None)


def to_tab(tab, qs):
    """The address of a tab with another page's query kept (the old addresses' redirect)."""
    q = urllib.parse.parse_qsl(qs or "", keep_blank_values=True)
    q = [(k, v) for k, v in q if k != "tab"]
    return BASE + "?" + urllib.parse.urlencode([("tab", tab)] + q)
