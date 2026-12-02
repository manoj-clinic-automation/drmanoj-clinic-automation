# -*- coding: utf-8 -*-
"""purchase_bills_page.py -- kit S1065_BILLS_PAGE (02-Dec-2026, Sanjeevni session 596) · K4 of S594_PURCHASE_PAGES_FINAL_PLAN (D1214).

His Purchase bills page (/finance/purchase/page/scans), dressed on its way out (order_flow's bar hook; READ ONLY -- nothing is written):
  * the four tiles open their lists in place (In Marg · Arrived and scanned · both · Still to come -- the orders listed here, same tab);
  * every "Open the paper" opens the scan on the page itself (a viewer under its row), never a new tab;
  * "Scans with no Marg bill": one card per scan -- what it is · what Marg holds · the next step, with its Show scan button
    ("bill scanned dd-mm · not in Marg yet · Amir's next visit"; "bill scanned -- unreadable, rescan asked dd-mm · reception rescans it");
  * the explanations cut: the old blue BACK bar (the purchase bar's Back replaces it), the intro, "Your orders page ...", "Provisional
    means ...", "Not counted until you tap ...", "Each counts in the month ...", "never here"; the reads-right tolerance folded, kept whole.
Fail-soft: each part that cannot find its own words leaves that part as it was; any fault leaves the page as it was.
"""
import datetime as dt
import html as _html
import re
import sys

KIT = "S1065_BILLS_PAGE"
MARK = 'id="s1065tp"'
SCAN_RE = re.compile(r'<a class="lnk" href="(/finance/purchase/api/s738/scan/(\d+))" target="_blank" rel="noopener">Open the paper</a>')


def log(where, e):
    print("S1065 bills page %s: %r" % (where, e), file=sys.stderr)


def esc(s):
    return _html.escape(str(s if s is not None else ""), quote=True)


def rs(p):
    try:
        v = int(round(int(p) / 100.0))
    except (TypeError, ValueError):
        return "—"
    s, neg = str(abs(v)), v < 0
    if len(s) > 3:
        h, t = s[:-3], s[-3:]
        h = ",".join([h[max(0, i - 2):i] for i in range(len(h), 0, -2)][::-1])
        s = h + "," + t
    return ("-₹" if neg else "₹") + s


def ddmm(iso):
    s = str(iso or "")[:10]
    return "%s-%s" % (s[8:10], s[5:7]) if len(s) == 10 else s


CSS = ("<style>[data-s1065t]{cursor:pointer}[data-s1065t]:hover{border-color:#1d4f91}[data-s1065t] .k:after{content:' \\25BE';font-size:11px;"
       "color:#7a8698}[data-s1065t].on{outline:2px solid #1d4f91}#s1065tp{margin:2px 0 4px;padding:8px 12px;background:#fff;border:1px solid "
       "#d9dee6;border-radius:12px}#s1065tp h3{font-size:13px;margin:6px 0 4px;color:#5b5b5b;text-transform:uppercase;letter-spacing:.04em}"
       "#s1065tp table{border-collapse:collapse;font-size:14px}#s1065tp td{padding:3px 14px 3px 0;border:0;vertical-align:top}#s1065tp td.n"
       "{text-align:right;white-space:nowrap}#s1065tp .mu{color:#6b7280}.s1065c{border-top:1px solid #eee;padding:8px 0;display:flex;flex-wrap:"
       "wrap;align-items:center;gap:4px 12px}.s1065c .a{font-weight:600;flex:1 1 100%}.s1065c .b{color:#444;font-size:14px}.s1065c .nx{font-weight:"
       "600;color:#1f3864}a.s1065b{display:inline-block;padding:3px 12px;border:1px solid #1d4f91;border-radius:8px;color:#1d4f91;text-decoration:"
       "none;font-size:14px;font-weight:600}tr.s1065vw>td,div.s1065vw{background:#f3f5f8;padding:8px}.s1065f iframe{width:100%;height:600px;"
       "border:0}.s1065f img{max-width:100%}details.s1065d>summary{cursor:pointer;color:#1d4f91;font-size:13px}</style>")

JS = ("<script>function s1065tile(t){var k=t.getAttribute('data-s1065t'),P=document.getElementById('s1065tp');if(!P)return;"
      "var S=P.querySelectorAll('[data-s1065p]'),open=false;for(var i=0;i<S.length;i++){var on=S[i].getAttribute('data-s1065p')===k&&S[i].hidden;"
      "S[i].hidden=!on;if(on)open=true;}P.hidden=!open;var T=document.querySelectorAll('[data-s1065t]');for(var j=0;j<T.length;j++)"
      "{T[j].classList.toggle('on',open&&T[j]===t);}}\n"
      "function s1065v(a,ev){if(ev){ev.preventDefault();}var src=a.getAttribute('href'),host=a.closest('tr')||a.closest('.s1065c');if(!host)return;"
      "var nx=host.nextElementSibling;if(nx&&nx.classList.contains('s1065vw')){nx.hidden=!nx.hidden;a.textContent=nx.hidden?'Show scan':'Hide scan';"
      "return;}var w,box;if(host.tagName==='TR'){w=document.createElement('tr');box=document.createElement('td');box.colSpan=host.children.length||1;"
      "w.appendChild(box);}else{w=document.createElement('div');box=w;}w.className='s1065vw';var f=document.createElement('div');f.className='s1065f';"
      "box.appendChild(f);host.parentNode.insertBefore(w,host.nextSibling);a.textContent='Hide scan';s1065load(f,src);}\n"
      "function s1065no(f,src){f.textContent='The scan could not be opened here. ';var o=document.createElement('a');o.href=src;o.target='_blank';"
      "o.rel='noopener';o.textContent='Open it in a new tab';f.appendChild(o);}\n"
      "function s1065load(f,src){fetch(src,{method:'HEAD'}).then(function(r){var t=r.headers.get('Content-Type')||'';if(t.indexOf('pdf')>=0)"
      "{var fr=document.createElement('iframe');fr.src=src+'#navpanes=0&view=FitH';fr.title='scan';f.appendChild(fr);}else if(r.ok){var im="
      "document.createElement('img');im.src=src;im.alt='scan';f.appendChild(im);}else{s1065no(f,src);}}).catch(function(){s1065no(f,src);});}"
      "</script>")

CUTS = (r'<div class="muted">The full list -- one row per Marg bill(?:(?!</div>).)*</div>',
        r'<div class="sub">Your orders page:(?:(?!</div>).)*</div>',
        r'<div class="sub">Provisional means the purchase register only(?:(?!</div>).)*</div>',
        r'<div class="sub">Not counted until you tap(?:(?!</div>).)*</div>',
        r'<div class="sub">Each counts in the month from the day it is scanned(?:(?!</div>).)*</div>',
        r'<div id="s440bar"[^>]*>(?:(?!</div>).)*s440back(?:(?!</div>).)*</div>')
TILE_KEYS = (("In Marg", "marg"), ("Arrived and scanned", "scan"), ("The month so far", "both"), ("Still to come", "come"))


def month_of(html):
    m = re.search(r"<h1>Purchase bills: ([A-Z][a-z]+) (\d{4})</h1>", html)
    if not m:
        return None
    try:
        return dt.datetime.strptime("%s %s" % (m.group(1), m.group(2)), "%B %Y").strftime("%Y-%m")
    except ValueError:
        return None


def facts(con, month, now=None, prov=None):
    """What the panels and the cards read: the month's Marg bills, its waiting scans, the open rescan asks, the orders still to come."""
    f = dict(marg=[], arrived=[], look=[], rescan={}, come=[], ids={}, days={})
    try:
        import provisional_s781 as PV                             # noqa: PLC0415
        rows = prov if prov is not None else PV.provisional(con, month)
        f["arrived"] = [x for x in rows if not x.get("why")]
        f["look"] = [x for x in rows if x.get("why")]
        for x in rows:
            if x.get("stamp"):
                f["ids"][x["stamp"]] = int(x["id"])
                f["days"][x["stamp"]] = x.get("day") or ""
        f["marg"] = list(PV.month_bills(con, month) or [])
    except Exception as e:                                        # noqa: BLE001
        log("scans", e)
    try:
        for r in con.execute("SELECT asset_bill_id, stamp, reason, asked_at FROM scan_rescan_ask WHERE done_bill_id IS NULL AND withdrawn_at IS NULL"):
            f["rescan"][r[1]] = dict(id=int(r[0]), reason=r[2] or "", at=r[3] or "")
            f["ids"].setdefault(r[1], int(r[0]))
    except Exception as e:                                        # noqa: BLE001
        log("rescan", e)
    try:
        import order_flow as OF                                   # noqa: PLC0415
        G = OF.groups(con, now or dt.datetime.now(), with_bills=False)
        f["come"] = list(G.get("late") or []) + list(G.get("way") or [])
    except Exception as e:                                        # noqa: BLE001
        log("orders", e)
    return f


def _tab(rows, empty):
    if not rows:
        return '<div class="mu">%s</div>' % esc(empty)
    return "<table>%s</table>" % "".join("<tr>%s</tr>" % "".join(
        '<td%s>%s</td>' % (' class="n"' if str(c).startswith("₹") else "", esc(c)) for c in r) for r in rows)


def panels(f, month):
    name = dt.date.fromisoformat(month + "-01").strftime("%B")
    marg = _tab([(ddmm(b.get("bill_date")), b.get("supplier") or "", b.get("bill_no") or "", rs(b.get("amount_p"))) for b in f["marg"]],
                "None yet — Amir has not entered a %s bill in Marg." % name)
    scan = _tab([(x.get("stamp") or "", x.get("dealer") or "supplier not read", x.get("bill_no") or "no number", ddmm(x.get("date")),
                  rs(x.get("total_p"))) for x in f["arrived"]], "None waiting for Marg.")
    if f["look"]:
        scan += "<h3>To look at, not counted</h3>" + _tab([(x.get("stamp") or "", x.get("dealer") or "supplier not read", x.get("bill_no") or "no number",
                                                           rs(x.get("total_p"))) for x in f["look"]], "")
    come = []
    for r in f["come"]:
        due = r.get("due_at")
        come.append((r.get("vendor") or "", "ordered " + ddmm(r.get("day")), ("LATE · due " if r.get("late") else "due ") +
                     (due.strftime("%d-%m") if hasattr(due, "strftime") else "—"),
                     "%d medicine%s" % (len(r.get("lines") or []), "" if len(r.get("lines") or []) == 1 else "s")))
    comeh = _tab(come, "Nothing on the way.") + '<div class="mu" style="margin-top:4px"><a href="/finance/porders/flow">the orders page</a></div>'
    sec = lambda k, h: '<div data-s1065p="%s" hidden>%s</div>' % (k, h)
    return ('<div %s hidden>%s%s%s%s</div>' % (MARK, sec("marg", marg), sec("scan", scan),
                                               sec("both", "<h3>In Marg</h3>" + marg + "<h3>Arrived and scanned, not yet in Marg</h3>" + scan),
                                               sec("come", comeh)))


def _tiles(html, f, month):
    m = re.search(r'<div class="sum[^"]*">((?:<div class="tile[^"]*">(?:(?!</div>).)*</div>)+)</div>', html, re.S)
    if not m:
        return html
    inner = m.group(1)

    def one(t):
        tag = t.group(0)
        for w, k in TILE_KEYS:
            if '<span class="k">%s' % w in tag:
                tag = tag.replace('<div class="tile', '<div data-s1065t="%s" role="button" tabindex="0" onclick="s1065tile(this)" '
                                  'onkeydown="if(event.key===\'Enter\')s1065tile(this)" class="tile' % k, 1)
                break
        return tag
    inner2 = re.sub(r'<div class="tile[^"]*">(?:(?!</div>).)*</div>', one, inner, flags=re.S)
    inner2 = re.sub(r' — <a href="/finance/porders/flow">on the orders page</a>, never here', "", inner2)
    if "data-s1065t" not in inner2:
        return html
    return html[:m.start(1)] + inner2 + html[m.end(1):m.end()] + panels(f, month) + html[m.end():]


def _cards(html, f):
    m = re.search(r'(<div class="card" id="s454scans"><h2[^>]*>Scans with no Marg bill: \d+</h2>)<table>.*?</table>(?:<details><summary>each scan'
                  r'</summary>(.*?)</details>)?</div>', html, re.S)
    if not m:
        return html
    cards = []
    for b in re.finditer(r'<div class="bl"><div class="a">([^<]*?) · ([^<]*)</div><div class="b">([^<]*)</div></div>', m.group(2) or ""):
        stamp, label, what = _html.unescape(b.group(1)), _html.unescape(b.group(2)), _html.unescape(b.group(3))
        day = ddmm(f["days"].get(stamp))
        if label.startswith("Waiting for Marg"):
            nxt = ("bill scanned %s · " % day if day else "bill scanned · ") + "not in Marg yet", "Amir's next visit"
        elif label.startswith("To be named by reception"):
            ra = f["rescan"].get(stamp)
            nxt = (("bill scanned — unreadable, rescan asked %s" % ddmm(ra["at"])), "reception rescans it") if ra else \
                  ("bill scanned — unreadable", "reception names it")
        else:
            nxt = (label, "")
        sid = f["ids"].get(stamp)
        btn = ('<a class="s1065b" href="/finance/purchase/api/s738/scan/%d" onclick="s1065v(this,event)">Show scan</a>' % sid) if sid else ""
        cards.append('<div class="s1065c"><div class="a">%s · %s</div><div class="b">%s%s</div>%s</div>'
                     % (esc(stamp), esc(what), esc(nxt[0]), (' · <span class="nx">%s</span>' % esc(nxt[1])) if nxt[1] else "", btn))
    if not cards:
        return html
    body = "".join(cards[:12]) + (('<details><summary>Show all %d</summary>%s</details>' % (len(cards), "".join(cards[12:]))) if len(cards) > 12 else "")
    return html[:m.start()] + m.group(1) + body + "</div>" + html[m.end():]


def dress(html, con, now=None, prov=None):
    """The page dressed; the page as it was on any fault, or when it is not the month's register or is already dressed."""
    try:
        if MARK in html or "<h1>Purchase bills: " not in html:
            return html
        month = month_of(html)
        if not month:
            return html
        f = facts(con, month, now=now, prov=prov)
        out = html
        for c in CUTS:
            out = re.sub(c, "", out, count=1, flags=re.S)
        out = re.sub(r'(<div class="tol">(?:(?!</div>).)*</div>)', r'<details class="s1065d"><summary>Reads-right tolerance</summary>\1</details>',
                     out, count=1, flags=re.S)
        out = SCAN_RE.sub(lambda m: '<a class="lnk s1065b" href="%s" onclick="s1065v(this,event)">Show scan</a>' % m.group(1), out)
        out = _tiles(out, f, month)
        out = _cards(out, f)
        if out == html:
            return html
        i = out.find("</body>")
        add = CSS + JS
        return (out[:i] + add + out[i:]) if i >= 0 else out + add
    except Exception as e:                                        # noqa: BLE001
        log("dress", e)
        return html
