"""xray_place.py -- S985_ONE_XRAY_PLACE (the parent, 29-Nov-2026; D1120, his "Ok" 00:39 IST on screen v1).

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

VERSION = "S988-XRAY-PLACE-1.2"   # S987: the count card on Today runs from the 1st; S988: Costs becomes Income & costs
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
    cells.append(("Film bought", "<a href='%s?tab=costs'>see Income &amp; costs &rarr;</a>" % BASE))   # the Scan App's own sum, never a second one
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


_IC_CSS = """<style>
.ic-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}
.ic-cards p{margin:0}
.ic-row,.ic-hd{display:grid;grid-template-columns:1.5fr .7fr 1fr 1fr 1fr 1.1fr;gap:8px;align-items:center}
.ic-hd{font-size:14px;color:var(--mut);font-weight:700;padding:6px 12px;border-bottom:1px solid var(--line)}
details.ic{border:1px solid var(--line);border-radius:10px;margin:8px 0;background:#fff}
details.ic>summary{list-style:none;padding:10px 12px;font-size:17px}
details.ic>summary::-webkit-details-marker{display:none}
details.ic[open]>summary{font-weight:700;background:#f4f7f9;border-radius:10px 10px 0 0}
.ic-in{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px;padding:6px 14px 14px}
.ic-l{display:flex;justify-content:space-between;gap:10px;border-top:1px solid #e3e7ea;padding-top:7px;margin-top:7px;font-size:16px}
.ic-l.mut{color:var(--mut)}
.ic-inc{color:var(--grn);font-weight:700;margin:0}.ic-cost{color:var(--ambk);font-weight:700;margin:0}
.ic-pos{color:var(--grn)}.ic-neg{color:var(--red)}
@media (max-width:640px){.ic-row,.ic-hd{grid-template-columns:1.3fr .6fr 1fr 1fr}.ic-row .ic-x,.ic-hd .ic-x{display:none}}
</style>"""


def page_costs(today, fy=None):
    """S988 (D1124): the tab 'Income & costs'. The year from April, month by month (closed rows, the running month open): income from
    the X-ray list's own figures, drawn here; costs from the Scan App's own figures, read in his browser from its read-only feed
    (/scanapp/xray/api/fy) -- never summed a second time here. Net = income - costs; the running net adds the months up from the
    first month the X-ray list holds. Below: the Scan App's own X-ray costs page, closed."""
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
    out = [_IC_CSS]
    if fy0 < fy_now:
        opts = "".join("<option value='%d'%s>April %d to March %d</option>" % (y, " selected" if y == fy else "", y, y + 1)
                       for y in range(fy_now, fy0 - 1, -1))
        out.append("<form class='card' method='get' action='%s'><input type='hidden' name='tab' value='costs'>"
                   "<label>Year <select name='fy' onchange='this.form.submit()'>%s</select></label> "
                   "<noscript><button class='mini'>Show</button></noscript></form>" % (BASE, opts))
    out.append("<p id='ic-warn' class='card remind' hidden>The Scan App's costs could not be read just now &mdash; the cost columns "
               "are empty. The Scan App's own X-ray costs page below still opens.</p>")
    tot_n = sum(inc[m]["n"] for m in have)
    tot_p = sum(inc[m]["income_p"] for m in have)
    head = "This year so far" if fy == fy_now else "The year"
    span = "%s to %s %s" % (MONTHS[FY_START - 1], MONTHS[int(end[5:7]) - 1], end[:4])
    note = ""
    if CL is not None and have and have[0] > start:
        note = ("<p class='mut'>X-rays and income from %s, when the X-ray list begins; costs from April. Net counts the same months "
                "on both sides (from %s).</p>" % (_esc(_day_words(CL.FROM)), _esc(MONTHS[int(have[0][5:7]) - 1])))
    out.append("<div class='card'><h2>%s &middot; %s</h2><div class='ic-cards'>"
               "<div><p class='mut'>X-rays</p><p class='sz'><b>%d</b></p></div>"
               "<div><p class='mut'>Income</p><p class='sz'><b>%s</b></p></div>"
               "<div><p class='mut'>Costs</p><p class='sz'><b data-ic='ytot'>&hellip;</b></p><p class='sm' data-ic='ysince'></p></div>"
               "<div><p class='mut'>Net (income &minus; costs)</p><p class='sz'><b data-ic='ynet'>&hellip;</b></p></div></div>%s</div>"
               % (head, _esc(span), tot_n, _rs(tot_p), note))
    out.append("<div class='card'><h2>Month by month</h2><p class='mut'>Every month is closed &mdash; tap a month to open it. "
               "&ldquo;Running net&rdquo; adds the months up from %s.</p>"
               "<div class='ic-hd'><span>Month</span><span class='ic-x'>X-rays</span><span>Income</span><span>Costs</span>"
               "<span>Net</span><span class='ic-x'>Running net</span></div>"
               % _esc(MONTHS[int((have[0] if have else start)[5:7]) - 1]))
    for m in reversed(months):
        e = inc.get(m)
        nm = _month_name(m, today)
        out.append("<details class='ic' data-ym='%s' data-inc='%s'%s><summary><span class='ic-row'><span>%s</span>"
                   "<span class='ic-x'>%s</span><span>%s</span><span data-ic='cost'>&hellip;</span><span data-ic='net'>%s</span>"
                   "<span class='ic-x' data-ic='run'>%s</span></span></summary><div class='ic-in'>"
                   % (m, "err" if m in err else ("" if e is None else e["income_p"]), " open" if m == end else "", _esc(nm),
                      "&mdash;" if e is None else "%d" % e["n"], "&mdash;" if e is None else _rs(e["income_p"]),
                      "&hellip;" if e is not None else "&mdash;", "&hellip;" if e is not None else "&mdash;"))
        out.append("<div><p class='ic-inc'>Income</p>")
        if m in err:
            out.append("<p class='gapc'>This month's income could not be read just now &mdash; open the X-ray list.</p>")
        elif e is None:
            out.append("<p class='mut'>The X-ray list begins on %s &mdash; no income is read for this month.</p>"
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
                out.append("<div class='ic-l mut'><span>Already taken off the fees: %s</span><span></span></div>" % _esc(" · ".join(bits)))
            out.append("<div class='ic-l'><b>Income</b><b>%s</b></div>" % _rs(e["income_p"]))
            out.append("<p><a href='%s?tab=list&amp;m=%s'>Open %s's X-ray list &rarr;</a></p>" % (BASE, m, _esc(MONTHS[int(m[5:7]) - 1])))
        out.append("</div><div><p class='ic-cost'>Costs</p><div data-ic='lines'><p class='mut'>Reading the Scan App's costs&hellip;</p></div>")
        if m == this and fb["ok"] and fb["waiting"]:
            n = fb["waiting"]
            out.append("<p class='gapc'>%d film bill%s waiting in the sorting desk &mdash; not in these costs yet. "
                       "<a href='%s'>Open it &rarr;</a></p>" % (n, "" if n == 1 else "s", SCANAPP_DESK))
        out.append("</div></div></details>")
    out.append("</div>")
    out.append("<details class='card'><summary><b>The Scan App's own X-ray costs page</b> <span class='sm'>(every film bill, service, "
               "batteries &mdash; marks are set there)</span></summary><p class='mut'>Film bills come in by themselves when staff scan them. "
               "<a class='btn' href='%s' target='_blank' rel='noopener'>Open it on its own page</a></p>"
               "<iframe src='%s' title='X-ray costs' loading='lazy' style='width:100%%;height:1600px;border:1px solid #8a9aa6;"
               "border-radius:8px;background:#fff'></iframe></details>" % (SCANAPP_XRAY, SCANAPP_XRAY))
    out.append("<p class='mut'>Income: your X-ray slips and Docterz, the same figures as the X-ray list. Costs: the Scan App's own "
               "figures, never a second sum.</p>")
    out.append(_IC_JS % {"feed": SCANAPP_FY, "ym": end})
    return _own_page("costs", today, "".join(out))


_IC_JS = """<script>
(function(){
var S={'films':'X-ray films','papers':'Papers marked for X-ray','machines':'Service, AMC and repairs','batteries':'Batteries'};
function g3(n){var s=String(n);if(s.length<=3)return s;var h=s.slice(0,-3),t=s.slice(-3),p=[];while(h.length>2){p.unshift(h.slice(-2));h=h.slice(0,-2);}if(h)p.unshift(h);return p.join(',')+','+t;}
function rs(v){var n=Math.round(v),neg=n<0;return (neg?'-':'')+'Rs '+g3(Math.abs(n));}
function bx(b){var r=Math.round(b*10)/10;return (r==Math.round(r)?String(Math.round(r)):String(r))+(r==1?' box':' boxes');}
function esc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}
function cls(el,v){el.className=el.className.replace(/ ?ic-(pos|neg)/g,'')+(v<0?' ic-neg':' ic-pos');}
function fail(){document.getElementById('ic-warn').hidden=false;
 [].forEach.call(document.querySelectorAll('[data-ic=cost],[data-ic=net],[data-ic=run],[data-ic=ytot],[data-ic=ynet]'),function(e){e.innerHTML='&mdash;';});
 [].forEach.call(document.querySelectorAll('[data-ic=lines]'),function(e){e.innerHTML='<p class="mut">Not read just now.</p>';});}
fetch('%(feed)s?ym=%(ym)s',{credentials:'same-origin',cache:'no-store',headers:{'Accept':'application/json'}}).then(function(r){
 var ct=r.headers.get('Content-Type')||'';if(!r.ok||ct.indexOf('json')<0)throw new Error('no');return r.json();}).then(function(d){
 if(!d||!d.ok||!d.rows)throw new Error('no');var by={};d.rows.forEach(function(x){by[x.ym]=x;});var fz=d.films_by_size||{};
 var rows=[].slice.call(document.querySelectorAll('details.ic')).reverse(),run=null,ytot=0,ysince=0,yinc=0,started=false,broke=false;
 rows.forEach(function(el){var ym=el.getAttribute('data-ym'),c=by[ym],ip=el.getAttribute('data-inc');
  var ce=el.querySelector('[data-ic=cost]'),ne=el.querySelector('[data-ic=net]'),re=el.querySelector('[data-ic=run]'),le=el.querySelector('[data-ic=lines]');
  if(!c){ce.innerHTML='&mdash;';le.innerHTML='<p class="mut">The Scan App has no figures for this month.</p>';
   if(ip!==''&&ip!==null){ne.innerHTML='&mdash;';re.innerHTML='&mdash;';broke=true;}return;}
  ytot+=c.total;ce.textContent=rs(c.total);
  var h='';['films','papers','machines','batteries'].forEach(function(k){h+='<div class="ic-l"><span>'+S[k]+'</span><span>'+rs(c[k])+'</span></div>';
   if(k==='films'){var z=fz[ym]||{},zk=Object.keys(z).sort();if(zk.length)h+='<div class="ic-l mut"><span>&nbsp;&nbsp;film bought by size (before any credit note):</span><span></span></div>';zk.forEach(function(s){var q=z[s];h+='<div class="ic-l mut"><span>&nbsp;&nbsp;'+esc(s)+(q.boxes?' &middot; '+bx(q.boxes):'')+(q.nobox?' &middot; boxes not read on '+q.nobox:'')+'</span><span>'+rs(q.rs)+'</span></div>';});}});
  h+='<div class="ic-l"><b>Costs</b><b>'+rs(c.total)+'</b></div>';le.innerHTML=h;
  if(ip==='err'){ne.innerHTML='&mdash;';re.innerHTML='&mdash;';broke=true;return;}
  if(ip===''||ip===null){return;}
  var inc=parseInt(ip,10)/100,net=inc-c.total;started=true;ysince+=c.total;yinc+=inc;run=(run||0)+net;
  ne.textContent=rs(net);cls(ne,net);if(broke){re.innerHTML='&mdash;';}else{re.textContent=rs(run);cls(re,run);}});
 var yt=document.querySelector('[data-ic=ytot]'),yn=document.querySelector('[data-ic=ynet]'),ys=document.querySelector('[data-ic=ysince]');
 yt.textContent=rs(ytot);if(started){var yv=yinc-ysince;yn.textContent=rs(yv);cls(yn,yv);if(broke)ys.textContent='a month could not be read \u2014 net leaves that month out';else if(Math.abs(ysince-ytot)>=1)ys.textContent='of which '+rs(ysince)+' in the months with income';}else{yn.innerHTML='&mdash;';}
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
        return page_costs(today, request.args.get("fy"))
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
    return jsonify(ok=True, kit="S988", version=VERSION, income_costs=True, costs_feed=SCANAPP_FY, tabs=list(TAB_KEYS), owner_only=True,
                   film_log=XF is not None, clinic_lists=_mod("clinic_lists") is not None,
                   owner_sheets=_mod("owner_sheets") is not None)


def to_tab(tab, qs):
    """The address of a tab with another page's query kept (the old addresses' redirect)."""
    q = urllib.parse.parse_qsl(qs or "", keep_blank_values=True)
    q = [(k, v) for k, v in q if k != "tab"]
    return BASE + "?" + urllib.parse.urlencode([("tab", tab)] + q)
