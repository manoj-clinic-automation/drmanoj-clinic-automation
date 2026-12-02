#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  purchase_month_line.py  ·  v1.0  ·  kit S1064_MONTH_LINE  ·  Session 596 (Sanjeevni)  ·  02-Dec-2026
#  K2 of S594_PURCHASE_PAGES_FINAL_PLAN (D1214): ONE MONTH LINE, THE SAME WORDS EVERYWHERE -- his Purchase hub, Purchase check and
#  Purchase bills carry it at the top, under the bar:
#     "December so far: 8 bills arrived ₹33,952 · none entered in Marg yet (Marg reaches 28-Nov) · 1 scan needs a rescan ·
#      1 return waiting for L.K.'s credit · NEFT waits for these"
#  Each part opens its items in place. READ ONLY: it writes nothing and reads the same readers the pages already use --
#  provisional_s781 (the scanned bills waiting for Marg), purchase_bill (Marg's bills), scan_rescan_ask (the rescans asked),
#  purchase_return.state (the returns). Fail-soft: any fault gives no line and the page as it was.
# =============================================================================
import datetime as dt
import html as _html
import sqlite3
import sys

VERSION = "1.0"
KIT = "S1064_MONTH_LINE"
MARK = 'id="s1064line"'
CSS = ("<style>#s1064line{margin:0 0 12px;padding:8px 12px;background:#fffbea;border:1px solid #e8d9a8;border-radius:10px;"
       "font:14px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}#s1064line b.m{margin-right:6px}"
       "#s1064line details{display:inline}#s1064line summary{display:inline;cursor:pointer;color:#1d4f91;list-style:none}"
       "#s1064line summary::-webkit-details-marker{display:none}#s1064line summary:after{content:' \\25BE';font-size:11px;color:#7a8698}"
       "#s1064line details[open] summary:after{content:' \\25B4'}#s1064line .sep{color:#9aa4b2;margin:0 6px}"
       "#s1064line .box{display:block;margin:6px 0 8px;padding:6px 10px;background:#fff;border:1px solid #eee2bf;border-radius:8px}"
       "#s1064line table{border-collapse:collapse;font-size:13px}#s1064line td{padding:2px 10px 2px 0;vertical-align:top}"
       "#s1064line .n{text-align:right}#s1064line .mu{color:#6b7280}</style>")


def log(where, e):
    try:
        print("S1064 month line %s: %r" % (where, e), file=sys.stderr)
    except Exception:                                             # noqa: BLE001
        pass


def esc(s):
    return _html.escape(str(s if s is not None else ""), quote=True)


def rs(p):
    try:
        v = int(round(int(p) / 100.0))
    except (TypeError, ValueError):
        return "—"
    s = str(abs(v))
    if len(s) > 3:                                                # the Indian grouping: 1,23,456
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return ("-₹" if v < 0 else "₹") + s


def ddmm(iso):
    s = str(iso or "")[:10]
    return "%s-%s" % (s[8:10], s[5:7]) if len(s) == 10 else s


def dmon(iso):
    try:
        return dt.date.fromisoformat(str(iso)[:10]).strftime("%d-%b")
    except ValueError:
        return str(iso or "")


def pl(n, w, ws=None):
    return "%d %s" % (n, w if n == 1 else (ws or w + "s"))


def short(v):
    if not str(v or "").strip():
        return "supplier not read"
    try:
        import order_rules                                        # noqa: PLC0415
        return order_rules._short(v)
    except Exception:                                             # noqa: BLE001
        return str(v or "").split(" ")[0].title()


def facts(con, month=None, prov=None, ret=None):
    """The month's facts, each part with its items. prov / ret: the walk hands in stand-ins where the scan app is out of reach."""
    month = month or dt.date.today().strftime("%Y-%m")
    out = dict(month=month, arrived=[], look=[], marg=[], marg_p=0, reach="", rescan=[], aside=[], credit=[])
    try:
        import provisional_s781 as PV                             # noqa: PLC0415
        rows = prov if prov is not None else PV.provisional(con, month)
        out["arrived"] = [x for x in rows if not x.get("why")]
        out["look"] = [x for x in rows if x.get("why")]
        bills = PV.month_bills(con, month)
        out["marg"] = list(bills or [])
        out["marg_p"] = PV.in_marg(bills)[1]
    except Exception as e:                                        # noqa: BLE001
        log("scans", e)
    try:
        r = con.execute("SELECT MAX(bill_date) FROM purchase_bill").fetchone()
        out["reach"] = str(r[0] or "") if r else ""
    except sqlite3.Error as e:
        log("reach", e)
    try:
        out["rescan"] = [dict(stamp=r[0], reason=r[1], at=r[2]) for r in con.execute(
            "SELECT stamp, reason, asked_at FROM scan_rescan_ask WHERE done_bill_id IS NULL AND withdrawn_at IS NULL ORDER BY id")]
    except sqlite3.Error as e:
        log("rescan", e)
    try:
        if ret is None:
            import purchase_return as PR                          # noqa: PLC0415
            ret = PR.state(con, "owner", "en")
        out["aside"] = [x for x in (ret.get("open") or [])]
        out["credit"] = [x for x in (ret.get("picked") or [])]
    except Exception as e:                                        # noqa: BLE001
        log("returns", e)
    return out


def _part(summary, rows):
    if not rows:
        return esc(summary)
    return ('<details><summary>%s</summary><span class="box"><table>%s</table></span></details>'
            % (esc(summary), "".join("<tr>%s</tr>" % "".join("<td%s>%s</td>" % (' class="n"' if i == len(r) - 1 and str(r[-1]).startswith("₹") else "", esc(c))
                                                              for i, c in enumerate(r)) for r in rows)))


def html(con, month=None, **kw):
    """The line as HTML ('' on any fault)."""
    try:
        f = facts(con, month, **kw)
        name = dt.date.fromisoformat(f["month"] + "-01").strftime("%B")
        parts = []
        a = f["arrived"]
        if a:
            ap = sum(int(x.get("total_p") or 0) for x in a)
            parts.append(_part("%s arrived %s" % (pl(len(a), "bill"), rs(ap)),
                               [(x.get("stamp") or "", short(x.get("dealer")), ddmm(x.get("day") or x.get("date")), rs(x.get("total_p"))) for x in a]))
        if f["look"]:
            parts.append(_part("%s to look at" % pl(len(f["look"]), "scan"),
                               [(x.get("stamp") or "", short(x.get("dealer")), str(x.get("why") or "")[:60]) for x in f["look"]]))
        reach = (" (Marg reaches %s)" % dmon(f["reach"])) if f["reach"] else ""
        if f["marg"]:
            parts.append(_part("%s entered in Marg %s%s" % (pl(len(f["marg"]), "bill"), rs(f["marg_p"]), reach),
                               [(short(b.get("supplier") or b.get("supplier_norm")), str(b.get("bill_no") or ""), ddmm(b.get("bill_date")),
                                 rs(b.get("amount_p"))) for b in f["marg"][:60]]))
        else:
            parts.append(esc("none entered in Marg yet%s" % reach))
        if f["rescan"]:
            parts.append(_part("%s %s a rescan" % (pl(len(f["rescan"]), "scan"), "needs" if len(f["rescan"]) == 1 else "need"),
                               [(r["stamp"] or "", str(r["reason"] or ""), "asked " + ddmm(r["at"])) for r in f["rescan"]]))
        if f["aside"]:
            parts.append(_part("%s set aside" % pl(len(f["aside"]), "return"),
                               [(x.get("rno") or "", short(x.get("supplier") or x.get("sup")), "₹" + str(x.get("value") or "—")) for x in f["aside"]]))
        cr = [x for x in f["credit"]]
        if cr:
            who = ", ".join(sorted({short(x.get("supplier") or x.get("sup")) for x in cr}))
            parts.append(_part("%s waiting for %s's credit" % (pl(len(cr), "return"), who),
                               [(x.get("rno") or "", short(x.get("supplier") or x.get("sup")), "₹" + str(x.get("value") or "—")) for x in cr]))
        if a or f["look"] or f["rescan"] or f["aside"] or cr:
            parts.append(esc("NEFT waits for these"))
        if not a and not f["look"] and not f["marg"]:
            parts.insert(0, esc("nothing arrived yet"))
        sep = '<span class="sep">·</span>'
        return '%s<div %s><b class="m">%s so far:</b>%s</div>' % (CSS, MARK, esc(name), sep.join(parts))
    except Exception as e:                                        # noqa: BLE001
        log("html", e)
        return ""
