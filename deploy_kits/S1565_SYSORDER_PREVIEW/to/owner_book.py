"""owner_book.py -- S1134_OWNER_ORDERS_BOOK (06-Dec-2026, Sanjeevni session 634; plan v2 step 4 K4b-1, page 'owner'; S611_STEP4_PLAN_v2
rules 2, 5, 11; the owner's board v2.1 screen 4 https://claude.ai/artifact/Srcam1bUATs2YePQRH7zKb).

HIS PURCHASE ORDERS PAGE (/finance/porders/flow), TODAY, READ FROM THE ORDER BOOK -- when setting book.pages names 'owner' and the
login is the owner's. A section put in right above the page's top bar -- first under the purchase navigation, above everything else
the page draws (S1070's dressing, S1005's system order, S1014's returns and owner_body stay below it, unchanged). English. Nothing on it asks him anything; it has no button.
  1  The day line:  Mon 07-12-2026 · Order OK given 12:48 (Darpan) · WhatsApps sent 12:52 · 4 dealers · 11 medicines + 1 pending
       today: the dealers and counts are reception's own screen (reception_book.model -- its "+ N pending" is the dealer message's reader,
       A-D235), so his line and her screen agree; an earlier day: that day's orders (no pending -- that was then).
  2  For your information (the last 7 days):
       rule 5  a bill line that came without an order and that nobody ordered in 30 days, and that over-covers or does not sell
               (order_book_event 'flag' -- the book's own flag; it clears itself when the bill is in Marg);
       rule 11 a dealer's "out of stock" (order_book_line state out_of_stock), with the stock now, what is still pending and the dealer
               that last supplied it (the book's other_dealer).
       Stock now + days: darpan_book.Facts (the stock of record, order_rules' pace) -- the figures Darpan's tab shows.
  3  Closed today, with why: every order line the book closed on the day, each with the book's own reason in words.
       came -> its arrival day . "ordered again" -> the day of that newer order . "not supplied -- dropped dd-mm" -> the day after
       the drop day . "never came -- your word dd-mm" -> that day. A closing with no day of its own (not needed now, cancelled) is
       listed in a closed fold for the orders of the last 7 days.
  ?bday=YYYY-MM-DD shows another day (links to the day before / after).
Reads only: order_book_line / order_book_event / order_book_run, purchase_order(+_line), supplier_msg, order_d1053_final, and the
readers named above. Writes NOTHING. Off ('owner' not in book.pages), another login, ?rec=1, or any fault: the page exactly as before.
S1136_OWNER_BOOK_CACHE (06-Dec-2026, session 634): the stock line is built with TODAY's date whatever day is viewed -- darpan_book's
2-minute cache is keyed by the date it is built for and is shared with Darpan's tab, so a past day must not take its place.
No phone number, no patient detail is read or printed here.
"""
import datetime as dt
import html
import re
import sqlite3
import sys

KIT = "S1136_OWNER_BOOK_CACHE"
VERSION = "1.1"   # S1136: the stock figures are always built for today (darpan_book's shared cache key stays today's)
PAGE = "owner"
WD = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
INFO_DAYS = 7
ANCHOR = 'id="s937sheet"'
TOP = '<div style="max-width:1080px;margin:0 auto;padding:8px 12px">'      # order_flow's top bar (S1070 reads the same string)
MARK = 'id="s1134"'
CSS = ("<style>#s1134{max-width:1080px;margin:8px auto 4px;padding:0 12px;font:15px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#1d1d1b}"
       "#s1134 .bx{background:#fff;border:1px solid #d9dee6;border-radius:12px;padding:12px 16px;margin:0 0 10px}"
       "#s1134 .dl{font-weight:700;font-size:16px}#s1134 .nv{float:right;font-size:13px;font-weight:400}#s1134 .nv a{margin-left:10px;text-decoration:none}"
       "#s1134 h3{font-size:15px;margin:0 0 6px;color:#1d4f91}#s1134 .it{padding:4px 0;border-top:1px dashed #e1e4ea}#s1134 .it:first-of-type{border-top:0}"
       "#s1134 .mut{color:#6b6b66;font-size:13px}#s1134 .amb{color:#8a5a00}#s1134 details summary{cursor:pointer;color:#5b5b5b;margin-top:6px}"
       "#s1134 .none{color:#6b6b66}</style>")


def log(where, e):
    print("S1134 %s: %r" % (where, e), file=sys.stderr)


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def _has(con, t):
    return con.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table','view') AND name=?", (t,)).fetchone() is not None


def on(con):
    try:
        r = con.execute("SELECT value FROM setting WHERE key='book.pages'").fetchone()
        return PAGE in [p.strip().lower() for p in str((r[0] if r else "") or "").split(",")]
    except sqlite3.Error:
        return False


def _d(s):
    try:
        return dt.date.fromisoformat(str(s or "")[:10])
    except ValueError:
        return None


def dmy(iso):
    d = _d(iso)
    return d.strftime("%d-%m-%Y") if d else str(iso or "")


def hm(iso):
    s = str(iso or "")
    return s[11:16] if len(s) >= 16 else ""


def day_text(d):
    return "%s %s" % (WD[d.weekday()], d.strftime("%d-%m-%Y"))


def from_ddmm(dm, near):
    """'24-11' -> the date nearest before-or-on `near` + 31 days (the book writes dd-mm without a year)."""
    m = re.match(r"^(\d\d)-(\d\d)$", str(dm or ""))
    if not m or near is None:
        return None
    for y in (near.year + 1, near.year, near.year - 1):
        try:
            c = dt.date(y, int(m.group(2)), int(m.group(1)))
        except ValueError:
            continue
        if c <= near + dt.timedelta(days=31):
            return c
    return None


def today():
    try:
        import order_sheet                                     # noqa: PLC0415 -- the flow's own clock (ORDER_TODAY in a walk)
        return order_sheet.today()
    except Exception as e:                                     # noqa: BLE001
        log("today", e)
        return dt.date.today()


def short(v):
    try:
        import order_d1053 as D                                # noqa: PLC0415
        return str(D.short(v) or v).upper()
    except Exception:                                          # noqa: BLE001
        return str(v or "").upper()


def who_en(by):
    b = str(by or "").strip().lower()
    if b in ("manoj", "owner", "doctor"):
        return "you"
    try:
        import order_d1053 as D                                # noqa: PLC0415
        return D.who_name(by) or str(by).title()
    except Exception:                                          # noqa: BLE001
        return str(by or "").title() or "Darpan"


def qty_en(units_or_packs, pack, is_units=False):
    """'30 strips' / '3 strips + 4' / '6 pcs' -- units when is_units, else packs."""
    try:
        v = float(units_or_packs)
    except (TypeError, ValueError):
        return ""
    p = max(1, int(pack or 1))
    if p > 1:
        u = int(round(v if is_units else v * p))
        w, r = divmod(u, p)
        s = "%d strip%s" % (w, "" if w == 1 else "s")
        return s + (" + %d" % r if r else "")
    n = int(round(v))
    return "%d pc%s" % (n, "" if n == 1 else "s")


# ------------------------------------------------------------------ 1 the day line
def _orders_of(con, day):
    out = []
    for o in con.execute("SELECT id, vendor, supplier_norm, order_via, created_at FROM purchase_order WHERE order_src='s454' AND status IN ('sent','received') "
                         "AND COALESCE(order_via,'')<>'paper' AND substr(created_at,1,10)=? ORDER BY created_at, id", (day.isoformat(),)):
        oid, vendor, sn, via, at = o[0], o[1], o[2], str(o[3] or ""), o[4]
        n = con.execute("SELECT COUNT(*) FROM purchase_order_line WHERE order_id=?", (oid,)).fetchone()[0]
        m = None
        if _has(con, "supplier_msg"):
            m = con.execute("SELECT status, sent_at FROM supplier_msg WHERE kind='order' AND ref=? ORDER BY id DESC LIMIT 1", (oid,)).fetchone()
        out.append(dict(oid=oid, vendor=vendor, sn=str(sn or ""), via=via, at=at, n=int(n),
                        wa=via.startswith("whatsapp"), sent=bool(m and m[0] == "sent"), sent_at=(m[1] if m else None)))
    return out


def _ok_of(con, day):
    if not _has(con, "order_d1053_final"):
        return None
    r = con.execute("SELECT at, by FROM order_d1053_final WHERE day=? AND COALESCE(by,'')<>'install' ORDER BY at LIMIT 1", (day.isoformat(),)).fetchone()
    return dict(at=r[0], by=who_en(r[1])) if r else None


def day_line(con, day, is_today):
    orders = _orders_of(con, day)
    ok = _ok_of(con, day)
    dealers, meds, pend, open_cards = set(), 0, 0, 0
    used_reception = False
    if is_today:
        try:
            import reception_book as RB                        # noqa: PLC0415 -- reception's own screen: her cards and her "+ N pending"
            m = RB.model(con)
            for r in m["rows"]:
                dealers.add(r["sn"] or r["vendor"])
                meds += int(r["n"] or 0)
                pend += sum(int(k) for _d0, k in (r.get("pend") or []))
                if r["kind"] != "sent":
                    open_cards += 1
            used_reception = True
        except Exception as e:                                 # noqa: BLE001 -- her screen's reader failed: the day's orders alone
            log("reception model", e)
    if not used_reception:
        for o in orders:
            dealers.add(o["sn"] or o["vendor"])
            meds += o["n"]
    bits = [day_text(day)]
    if ok:
        bits.append("Order OK given %s (%s)" % (hm(ok["at"]), ok["by"]))
    elif is_today and (orders or open_cards):
        bits.append("Order OK not given yet")
    wa = [o for o in orders if o["wa"]]
    if wa:
        sent = [o for o in wa if o["sent"]]
        last = max((hm(o["sent_at"]) for o in sent if o["sent_at"]), default="")
        if len(sent) == len(wa):
            bits.append("WhatsApps sent %s" % last if last else "WhatsApps sent")
        elif sent:
            bits.append("WhatsApps sent %d of %d (last %s)" % (len(sent), len(wa), last))
        else:
            bits.append("WhatsApps waiting for the phone (%d)" % len(wa))
    calls = [o for o in orders if not o["wa"]]
    if calls:
        bits.append("%d by call" % len(calls))
    if dealers:
        bits.append("%d dealer%s" % (len(dealers), "" if len(dealers) == 1 else "s"))
        bits.append("%d medicine%s%s" % (meds, "" if meds == 1 else "s", (" + %d pending" % pend) if pend else ""))
        if is_today and open_cards:
            bits.append("%d not ordered yet" % open_cards)
    else:
        bits.append(_no_order_words(con, day, is_today))
    return dict(text=" · ".join(bits), ok=ok, orders=orders, dealers=len(dealers), meds=meds, pending=pend, open_cards=open_cards,
                from_reception=used_reception)


def _no_order_words(con, day, is_today):
    """'Sunday -- no ordering' / 'order holiday' (order_day_watch.state, S1102's one reader) else 'nothing ordered' / 'no order yet'."""
    try:
        import order_day_watch as W                            # noqa: PLC0415
        why = W.state(con, day.isoformat()).get("why") or ""
        if why == "Sunday":
            return "Sunday — no ordering"
        if why == "order holiday":
            return "order holiday — no ordering"
    except Exception as e:                                     # noqa: BLE001
        log("order day", e)
    return "no order yet" if is_today else "nothing ordered"


# ------------------------------------------------------------------ 2 for your information
class _Stock(object):
    """Stock now + days -- darpan_book.Facts (the figures on Darpan's tab), built once and only when a line needs it."""

    def __init__(self, con, day):
        self.con, self.day, self.F = con, day, None
        try:
            import darpan_book as DB                           # noqa: PLC0415
            self.F = DB.Facts(con, today())                # S1136: stock is 'now' on any day viewed; today's key keeps Darpan's cache
        except Exception as e:                                 # noqa: BLE001
            log("facts", e)

    def text(self, item, sn=None, days=True):
        if self.F is None:
            return "", 1
        try:
            f = self.F.of(item)
            if f.get("units") is None and sn:
                try:
                    import item_name as IN                     # noqa: PLC0415 -- a paper's spelling: the one reader names the item
                    k, cert = IN.of_bill_line(self.con, sn, item)
                    r = self.F.rec.get(k) if k and cert in ("known", "likely") else None
                    if r is not None:
                        f = dict(f, units=r["units"], pack=r["pack"])
                        f.update(self.F.of(r["item"]))
                except Exception as e:                         # noqa: BLE001
                    log("of_bill_line", e)
            if f.get("units") is None:
                return "", int(f.get("pack") or 1)
            s = "Stock now <b>%s</b>" % esc(qty_en(f["units"], f["pack"], True))
            if days and f.get("days") is not None:
                s += " (~%d day%s)" % (int(f["days"]), "" if int(f["days"]) == 1 else "s")
            elif days and f.get("no_sale"):
                s += " (no sale lately)"
            return s, int(f.get("pack") or 1)
        except Exception as e:                                 # noqa: BLE001
            log("stock", e)
            return "", 1

    def close(self):
        try:
            if self.F is not None:
                self.F.close()
        except Exception:                                      # noqa: BLE001
            pass


def flags(con, day):
    """Rule 5's flags of the last 7 days, one per (dealer, item, bill), with the quantity the bill brought."""
    if not _has(con, "order_book_event"):
        return []
    lo = (day - dt.timedelta(days=INFO_DAYS - 1)).isoformat()
    out, seen = [], set()
    for at, sn, item, ref, note in con.execute("SELECT at, sn, item, ref, note FROM order_book_event WHERE kind='flag' AND substr(COALESCE(at,''),1,10) BETWEEN ? AND ? "
                                               "ORDER BY at DESC, sn, item", (lo, day.isoformat())):
        k = (sn, item, ref)
        if k in seen:
            continue
        seen.add(k)
        q = con.execute("SELECT SUM(qty) FROM order_book_event WHERE kind='came_unordered' AND sn=? AND item=? AND COALESCE(ref,'')=COALESCE(?,'')",
                        (sn, item, ref)).fetchone()[0]
        out.append(dict(day=str(at)[:10], sn=sn, item=item, ref=ref, qty=q, why=str(note or "")))
    return out


def _said(reason, near):
    m = re.search(r"said (\d\d-\d\d)", str(reason or ""))
    return from_ddmm(m.group(1), near) if m else None


def out_of_stock(con, day):
    """Rule 11: the book's out-of-stock lines the dealer said within the last 7 days."""
    if not _has(con, "order_book_line"):
        return []
    lo = day - dt.timedelta(days=INFO_DAYS - 1)
    out = []
    for r in con.execute("SELECT line_id, sn, vendor, item, day, packs, pack_size, came_packs, reason, other_dealer FROM order_book_line "
                         "WHERE state='out_of_stock' ORDER BY day, line_id"):
        said = _said(r[8], day)
        if said is None or not (lo <= said <= day):
            continue
        out.append(dict(line_id=r[0], sn=r[1], vendor=r[2], item=r[3], day=r[4], packs=r[5], pack_size=r[6], came=r[7], reason=r[8],
                        other=r[9] or "", said=said, stop="you said stop" in str(r[8] or "")))
    return out


# ------------------------------------------------------------------ 3 closed on the day
def close_day(con, l, cache):
    """The day the book closed this line, or None when the closing has no day of its own."""
    st, why, near = l["state"], str(l["reason"] or ""), _d(l["day"])
    if st == "came":
        return _d(l["arrived_day"])
    if st != "dropped":
        return None
    m = re.search(r"ordered again \d\d-\d\d \(order (\d+)\)", why)
    if m:
        oid = int(m.group(1))
        if oid not in cache:
            r = con.execute("SELECT created_at FROM purchase_order WHERE id=?", (oid,)).fetchone()
            cache[oid] = _d(r[0]) if r else None
        if cache[oid] is not None:
            return cache[oid]
        m2 = re.search(r"ordered again (\d\d-\d\d)", why)
        return from_ddmm(m2.group(1), near) if m2 else None
    if "not supplied -- dropped" in why:
        dd = _d(l["drop_day"])
        return dd + dt.timedelta(days=1) if dd else None
    m = re.search(r"never came -- your word (\d\d-\d\d)", why)
    if m:
        return from_ddmm(m.group(1), near)
    return None


def closed(con, day):
    """(closed on the day, closed with no day of its own -- orders of the last 7 days)."""
    if not _has(con, "order_book_line"):
        return [], []
    lo = day - dt.timedelta(days=INFO_DAYS - 1)
    on_day, other, cache = [], [], {}
    cols = ("line_id", "order_id", "sn", "vendor", "item", "day", "packs", "pack_size", "came_packs", "state", "reason", "drop_day", "arrived_day")
    for r in con.execute("SELECT %s FROM order_book_line WHERE state IN ('came','dropped') ORDER BY sn, day, line_id" % ", ".join(cols)):
        l = dict(zip(cols, r))
        cd = close_day(con, l, cache)
        if cd == day:
            on_day.append(l)
        elif cd is None and _d(l["day"]) is not None and lo <= _d(l["day"]) <= day:
            other.append(l)
    return on_day, other


# ------------------------------------------------------------------ the model and the section
def model(con, day=None):
    t = today()
    day = day or t
    m = dict(kit=KIT, day=day.isoformat(), is_today=(day == t), built="", info=[], closed=[], other=[])
    try:
        r = con.execute("SELECT at FROM order_book_run ORDER BY id DESC LIMIT 1").fetchone() if _has(con, "order_book_run") else None
        m["built"] = r[0] if r else ""
    except sqlite3.Error as e:
        log("run", e)
    m["line"] = day_line(con, day, day == t)
    fl, oo = flags(con, day), out_of_stock(con, day)
    st = _Stock(con, day) if (fl or oo) else None
    try:
        for f in fl:
            s, pack = st.text(f["item"], f["sn"], days=("no sale" not in f["why"]))   # the flag's own words on the pace stand alone
            q = qty_en(f["qty"], pack) if f["qty"] is not None else ""
            why = f["why"].replace("came without an order -- ", "")
            words = "%s came on %s's bill %s %s; not ordered from anyone in 30 days%s" % (
                q or "Some", short(f["sn"]), f["ref"] or "", dmy(f["day"]), ("; " + why) if why else "")
            m["info"].append(dict(kind="flag", item=f["item"], html="<b>%s</b> — %s.%s <span class=\"mut\">(clears when the bill is in Marg)</span>"
                                  % (esc(f["item"]), esc(words), (" " + s + ".") if s else "")))
        for o in oo:
            s, pack = st.text(o["item"])
            left = max(0.0, float(o["packs"] or 0) - float(o["came"] or 0))
            words = "%s says out of stock (%s)." % (short(o["vendor"]), o["said"].strftime("%d-%m-%Y"))
            rest = []
            if s:
                rest.append(s)
            if left > 0:
                rest.append("%s pending since %s" % (esc(qty_en(left, o["pack_size"] or pack)), esc(dmy(o["day"]))))
            tail = ("; ".join(rest) + ".") if rest else ""
            other = (" Last supplied by <b>%s</b>." % esc(short(o["other"]))) if o["other"] else " No other dealer in Marg's purchases."
            stop = " You said stop." if o["stop"] else ""
            m["info"].append(dict(kind="oos", item=o["item"], html="<b>%s</b> — %s %s%s%s" % (esc(o["item"]), esc(words), tail, other, stop)))
    finally:
        if st is not None:
            st.close()
    on_day, other = closed(con, day)
    m["closed"] = [dict(item=l["item"], sn=l["sn"], vendor=l["vendor"], day=l["day"], state=l["state"], reason=l["reason"]) for l in on_day]
    m["other"] = [dict(item=l["item"], sn=l["sn"], vendor=l["vendor"], day=l["day"], state=l["state"], reason=l["reason"]) for l in other]
    return m


def _why(s):
    return str(s or "").replace(" -- ", " — ")


def _cl(l):
    return '<div class="it"><b>%s</b> <span class="mut">(%s, %s)</span> — %s</div>' % (esc(l["item"]), esc(short(l["vendor"] or l["sn"])), esc(dmy(l["day"])), esc(_why(l["reason"])))


def section_html(m):
    d = _d(m["day"])
    prev_, next_ = d - dt.timedelta(days=1), d + dt.timedelta(days=1)
    nav = '<span class="nv"><a href="/finance/porders/flow?bday=%s">‹ %s</a>%s</span>' % (
        prev_.isoformat(), prev_.strftime("%d-%m"),
        "" if m["is_today"] else ' <a href="/finance/porders/flow">today</a> <a href="/finance/porders/flow?bday=%s">%s ›</a>' % (next_.isoformat(), next_.strftime("%d-%m")))
    h = [CSS, '<div %s data-kit="%s" data-day="%s">' % (MARK, KIT, esc(m["day"]))]
    h.append('<div class="bx"><div class="dl" id="s1134day">%s%s</div>' % (nav, esc(m["line"]["text"])))
    if m["built"]:
        h.append('<div class="mut">From the order book, built %s.</div>' % esc(hm(m["built"]) + (" " + dmy(m["built"]) if str(m["built"])[:10] != m["day"] else "")))
    h.append("</div>")
    h.append('<div class="bx" id="s1134info"><h3>For your information</h3>')
    if m["info"]:
        h.extend('<div class="it" data-k="%s">%s</div>' % (esc(i["kind"]), i["html"]) for i in m["info"])
    else:
        h.append('<div class="none">Nothing — no bill brought anything unasked, and no dealer said out of stock in the last %d days.</div>' % INFO_DAYS)
    h.append("</div>")
    h.append('<div class="bx" id="s1134closed"><h3>Closed %s, with why</h3>' % ("today" if m["is_today"] else "on " + esc(d.strftime("%d-%m-%Y"))))
    if m["closed"]:
        h.extend(_cl(l) for l in m["closed"])
    else:
        h.append('<div class="none">No order line closed %s.</div>' % ("today" if m["is_today"] else "that day"))
    if m["other"]:
        h.append('<details id="s1134other"><summary>Also closed, with no day of their own — orders of the last %d days (%d)</summary>%s</details>'
                 % (INFO_DAYS, len(m["other"]), "".join(_cl(l) for l in m["other"])))
    h.append("</div></div>")
    return "".join(h)


def insert(page_html, section):
    """The section right ABOVE the page's top bar (the bar holding the s937sheet link), so the page's own blocks keep their order and
    S1070's dressing (purchase_orders_page.dress: bar . today . s1033 . s1014 . steps . grouped view, each next to the other) still
    applies -- the section then stands first under the purchase navigation. The page unchanged if the bar is not found once."""
    if not section or page_html.count(ANCHOR) != 1 or MARK in page_html or page_html.count(TOP) != 1:
        return page_html
    i = page_html.index(TOP)
    if i > page_html.index(ANCHOR):
        return page_html
    return page_html[:i] + section + page_html[i:]


def _bday(args, t):
    v = str(args.get("bday") or "")
    d = _d(v) if re.match(r"^\d{4}-\d\d-\d\d$", v) else None
    if d is None or d > t or d < t - dt.timedelta(days=60):
        return None
    return d


def init(app, auth):
    """Wrap his page's view once more (after S1005's and S1014's wrappers). Any fault: the page as before."""
    ep = "order_flow_s920.flow_page"
    vf = app.view_functions.get(ep)
    if vf is None:
        log("init", "no flow page")
        return False

    def _s1134_flow_page(*a, **k):
        r = vf(*a, **k)
        try:
            from flask import request                          # noqa: PLC0415
            if request.args.get("rec") == "1" or not isinstance(r, tuple) or len(r) < 2 or r[1] != 200 or not isinstance(r[0], str):
                return r
            u, con, kind, err = auth()
            if err or kind != "owner" or not on(con):
                return r
            rf = con.row_factory
            con.row_factory = sqlite3.Row                      # reception_book reads rows by name
            try:
                m = model(con, _bday(request.args, today()))
            finally:
                con.row_factory = rf
            return (insert(r[0], section_html(m)),) + tuple(r[1:])
        except Exception as e:                                 # noqa: BLE001 -- the page as before
            log("section", e)
            return r
    app.view_functions[ep] = _s1134_flow_page
    return True


# ---- S1164 (kit S1164_STOP_LIFTED_BY_SHEET · Sanjeevni S646 · 07-Dec-2026): a stop lifted by Darpan's newer Marg order, on his page ---------
#  'For your information' gains one line per stop this kit lifted in the last INFO_DAYS: "<item> — you stopped it dd-mm-yyyy (<dealer>
#  said out of stock); Darpan ordered it again on his Marg sheet of dd-mm-yyyy (<dealer>) — the stop is lifted." Read only (order_s778.
#  lifted_recent). Any fault: the model as before.
KIT_S1164 = "S1164_STOP_LIFTED_BY_SHEET"
_model_before_s1164 = model


def model(con, day=None):                                       # noqa: F811 -- S1164
    m = _model_before_s1164(con, day)
    try:
        import order_s778                                      # noqa: PLC0415 -- beside this file
        if not hasattr(order_s778, "lifted_recent"):
            return m
        d = _d(m["day"]) if isinstance(m.get("day"), str) else (day or today())
        for r in order_s778.lifted_recent(con, INFO_DAYS, d):
            words = "you stopped it %s%s; Darpan ordered it again on his Marg sheet of %s%s — the stop is lifted, it is back on the order." % (
                dmy(r["stopped"]), (" (%s said out of stock)" % short(r["vendor"])) if r["vendor"] else "", dmy(r["sheet_day"]),
                (" (%s)" % short(r["dealer"])) if r["dealer"] else "")
            m["info"].append(dict(kind="stoplift", item=r["item"], html="<b>%s</b> — %s" % (esc(r["item"]), esc(words))))
    except Exception as e:                                     # noqa: BLE001
        log("s1164", e)
    return m
# ---- S1164 end --------------------------------------------------------------------------------------------------------------------------


# ---- S1179 (kit S1179_SHORT_REORDER · Sanjeevni S652 · 07-Dec-2026 · S651_SHORT_SUPPLY_PLAN kit B, as he settled it 18:29-18:35 IST) ---------
#  'For your information' gains one line per short supply the system re-ordered in the last INFO_DAYS (no button -- the staff change it
#  on the card as any line): "<item> — N short from <dealer> (bill B dd-mm); Q re-ordered dd-mm." Only when book.pages names 'short';
#  read only; any fault: the model as before.
KIT_S1179 = "S1179_SHORT_REORDER"
_model_before_s1179 = model


def _s1179_lines(con, d):
    import order_short as SH                                   # noqa: PLC0415 -- beside this file
    if not SH.on(con):
        return []
    out = []
    lo = (d - dt.timedelta(days=INFO_DAYS - 1)).isoformat()
    for r in SH.recent(con, lo, d.isoformat()):
        lid = int(str(r["ref"]).split(":")[1])
        b = con.execute("SELECT packs, came_packs, bill_no, arrived_day FROM order_book_line WHERE line_id=?", (lid,)).fetchone()
        sh = ("%s short" % _s1179_n(float(b[0] or 0) - float(b[1] or 0))) if b else "came short"
        bill = (" (bill %s %s)" % (b[2], dmy(b[3])[:5])) if b and b[2] else ""
        words = "%s from %s%s; %s re-ordered %s." % (sh, short(r["vendor"]), bill, qty_en(r["qty"], r["pack_size"] or 1), dmy(r["at"])[:5])
        if r.get("done_order_id"):
            words += " Ordered (order %s)." % r["done_order_id"]
        out.append(dict(kind="short_again", item=r["item"], html="<b>%s</b> — %s" % (esc(r["item"]), esc(words))))
    return out


def _s1179_n(v):
    f = float(v)
    return str(int(f)) if f == int(f) else "%.1f" % f


def model(con, day=None):                                       # noqa: F811 -- S1179
    m = _model_before_s1179(con, day)
    try:
        d = _d(m["day"]) if isinstance(m.get("day"), str) else (day or today())
        m["info"].extend(_s1179_lines(con, d))
    except Exception as e:                                     # noqa: BLE001
        log("s1179", e)
    return m
# ---- S1179 end --------------------------------------------------------------------------------------------------------------------------



# ---- S1559_DELIVERY_SETTLE (23-Dec-2026, Sanjeevni S751; plan V2 kit 9) -----------------------------------------------------------------
#  'For your information' opens with one line when anything came short or went missing in the last 30 days: how many, how many wait for
#  Darpan, and the link to his page /finance/porders/s454/short. Read only; any fault: the model as before.
KIT_S1559 = "S1559_DELIVERY_SETTLE"
_model_before_s1559 = model


def model(con, day=None):                                         # noqa: F811 -- S1559
    m = _model_before_s1559(con, day)
    try:
        import order_short as SH                                  # noqa: PLC0415 -- beside this file
        if SH.s1559_on(con):
            rows = SH.settled(con, 30)
            if rows:
                nd = sum(1 for r in rows if r["tag"] == "With Darpan")
                words = "%d medicine%s in the last 30 days%s" % (len(rows), "" if len(rows) == 1 else "s",
                                                                 ("; %d waiting for Darpan" % nd) if nd else "")
                m["info"].insert(0, dict(kind="s1559", item="", html='<b><a href="/finance/porders/s454/short">Short and missed supplies</a></b> — %s'
                                         % esc(words)))
    except Exception as e:                                         # noqa: BLE001
        log("s1559", e)
    return m
# ---- S1559 end ----------------------------------------------------------------------------------------------------------------------------



# ---- S1565_SYSORDER_PREVIEW (23-Dec-2026, Sanjeevni S751; his ask 11:41 IST) -----------------------------------------------------------
#  init also mounts GET /finance/porders/system-preview (sys_preview.py beside this file): the system's own order of the day, for his eyes
#  only, drawn from a throw-away copy of the database; the hold (sysorder.on 0) stays. Any fault: his pages as before.
KIT_S1565 = "S1565_SYSORDER_PREVIEW"
_init_before_s1565 = init


def init(app, auth):                                              # noqa: F811 -- S1565
    rv = _init_before_s1565(app, auth)
    try:
        import sys_preview                                        # noqa: PLC0415 -- beside this file
        sys_preview.mount(app, auth)
    except Exception as e:                                         # noqa: BLE001
        log("s1565 mount", e)
    return rv
# ---- S1565 end ----------------------------------------------------------------------------------------------------------------------------
