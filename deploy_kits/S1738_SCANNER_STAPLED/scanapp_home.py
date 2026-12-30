#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scanapp_home.py -- S1216_SCANAPP_HOME (K4 of the stationery build; Scan App S673, 11-Dec-2026).

The owner's OK 15:30 IST 11-Dec on the mock-up https://claude.ai/artifact/XA5FWDLgtbYxWQ7YHMdMJK, boards Home and Pharm (FINAL: the
specification, line by line), his 'Build k4' 17:21 IST.

WHAT IT IS
    A part of the asset app, mounted from stationery.py's init (one guarded block): if this file is absent or cannot load, the app
    runs exactly as before. It edits no other file. At mount it re-binds, as S838 itself does:
      asset_register._s737_home   -- the home page's top: SIX TILES first (the owner only): All scans . X-ray . Procedure room .
                                     Stationery . Vehicles . Sanjeevni (pharmacy scans only); then S737's Recent scans as before.
      sorting_desk._s838_parts     -- Go to's panel in the mock-up's five groups: 1 Papers coming in . 2 Clinic stock .
                                     3 Machines & vehicles . 4 Dealers & staff . 5 Yours only -- built from the SAME bar items as before
                                     (a person still sees only the pages he has), plus Vehicles and Genset diesel where R&M is his,
                                     and Sanjeevni scans. Its heading: 'Go to — every page'. The bar itself (three links, Go to) unchanged.
    And one page:
      GET /pharmacy-scans          'Sanjeevni — pharmacy scans': every paper on the pharmacy lane, newest first, by day; duplicates and
                                   set-asides kept, greyed and tagged (never in a total); chips This month / Last month / All /
                                   Not matched to Marg / Duplicates & set aside. 'Marg' READ ONLY from finance.db (purchase_scan_link:
                                   Sanjeevni's register's pairing): matched or waiting. The owner and Shavez (the checker gate).
"""
import datetime
import os
import re
import sqlite3
import sys

from flask import request, render_template_string, url_for
from markupsafe import Markup

VERSION = "S1216"
FIX = "S1217"                                                         # S1217 (F-2107): created_at read +330 minutes (IST)
XRAYS_S1570 = ("s1570_xrays", "X-rays \u2014 everything \u2197", "/finance/slips/xray")   # S1570 (S763, his 18:49 23-Dec): the parent's page
AR = None
MOUNTED = False
TODAY = None                                                          # the walk sets a made-up day here
NOW_HM = None
FIN_DB = os.environ.get("FINANCE_DB_FOR_SCANS", "/root/finance/finance.db")
GROUPS = (("1 · Papers coming in", ("intake", "s551_desk", "s838_add", "s551_awaited", "bills_list")),
          ("2 · Clinic stock", ("s551_month", "s634_page", "s637_morning", "s568_stock", "s568_issue", "s674_sort", "s582_xray", "s1570_xrays")),
          ("3 · Machines & vehicles", ("s1059_rm", "s1120_vehicles", "s1072_fuel", "assets_list", "s571_page", "renewals")),
          ("4 · Dealers & staff", ("s1216_pharm", "s551_implants", "vendors_list", "s1217_jobs", "s838_hub")),
          ("5 · Yours only", ("admin", "s838_switches")))
LABEL = {"s551_implants": "Implant stock ledger", "s582_xray": "X-ray films", "s637_morning": "Kal ke procedures", "s634_page": "Procedure room",
         "s1059_rm": "Repair & maintenance", "s1120_vehicles": "Vehicles", "s1072_fuel": "Genset diesel", "s1216_pharm": "Sanjeevni scans",
         "s571_page": "Batteries", "renewals": "Renewals", "assets_list": "Machines", "bills_list": "All papers", "vendors_list": "Vendors"}
EXTRA = (("s634_page", "Procedure room"), ("s637_morning", "Kal ke procedures"), ("s582_xray", "X-ray films"),
         ("s1120_vehicles", "Vehicles"), ("s1072_fuel", "Genset diesel"))
KIND_WORD = {"Pharmacy": "Bill", "Summary": "Month summary", "Pharmacy credit note": "Credit note", "Challan": "Challan"}
OLD = {}


def _today():
    return TODAY or datetime.date.today()


def _ist_today(db):
    """IST's today (S1217): the walk's made-up day, else SQLite's own clock + 330 minutes (S737's rule; the box runs in UTC)."""
    if TODAY:
        return TODAY
    try:
        return datetime.date.fromisoformat(db.execute("SELECT date('now','+330 minutes')").fetchone()[0])
    except (sqlite3.Error, TypeError, ValueError):
        return datetime.date.today()


def _role(u):
    try:
        return AR._s559_role(u)
    except Exception:                                                # noqa: BLE001
        return ""


def _ep(e):
    return e in AR.app.view_functions


# ---------------------------------------------------------------- Go to: the mock-up's five groups
def _parts(u):
    """(pin, tail, groups): S838's own pin and tail; its rows regrouped by the mock-up, the extra pages added where they are his."""
    pin, tail, groups = OLD["parts"](u)
    role = _role(u)
    rows = {}
    for _t, rs in groups:
        for ep_, label, href, _n, _s in rs:
            rows[ep_] = (ep_, LABEL.get(ep_, label), href, "", "")
    if role in ("owner", "manager"):
        if _ep("intake"):                                            # S1738 (his 10:01, 30-Dec): the scan page itself was in no menu of his
            rows["intake"] = ("intake", "Scan a paper", url_for("intake"), "", "")
        if "s1059_rm" in rows:                                       # R&M is his: its vehicle and fuel pages too
            for e, w in EXTRA[3:]:
                if _ep(e) and e not in rows:
                    rows[e] = (e, w, url_for(e), "", "")
        if role == "owner":
            for e, w in EXTRA[:3]:
                if _ep(e) and e not in rows:
                    rows[e] = (e, w, url_for(e), "", "")
            rows[XRAYS_S1570[0]] = (XRAYS_S1570[0], XRAYS_S1570[1], XRAYS_S1570[2], "", "")      # S1570: the whole X-rays page, one tap
        if _ep("s1216_pharm"):
            rows["s1216_pharm"] = ("s1216_pharm", "Sanjeevni scans", url_for("s1216_pharm"), "", "")
    out, placed = [], set()
    for title, eps in GROUPS:
        rs = [rows[e] for e in eps if e in rows]
        placed.update(eps)
        if rs:
            out.append((title, rs))
    rest = [r for e, r in rows.items() if e not in placed]
    if rest:
        out.append(("Other pages", rest))
    return pin, tail, out


_HEAD_OLD = ("<b style=\"font-size:17px\">Go to</b> <span class=m>· every scan-app page, one tap · a number means something is waiting</span>")
_HEAD_NEW = ("<b style=\"font-size:17px\">Go to — every page</b> <span class=m>scan-app pages only (↗ = leaves the scan app) · "
             "a number = something waiting</span>")


# ---------------------------------------------------------------- the home page's tiles (the owner)
TILES_TPL = """<div id=s1216tiles style="display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin:0 0 16px">
{% for t in tiles %}<a href="{{t.href}}" data-tile="{{t.key}}" style="display:flex;flex-direction:column;justify-content:center;min-height:64px;padding:10px 14px;background:{{'#E6F2EE' if t.green else '#FFFFFF'}};border:2px solid {{'#0E5A45' if t.green else '#1F3A68'}};border-radius:10px;text-decoration:none;color:{{'#0E5A45' if t.green else '#1E1E1C'}}"><b style="font-size:16px">{{t.title}}</b><span style="font-size:13px;color:{{'#0E5A45' if t.green else ('#8a4b00' if t.amber else '#5A5A55')}}">{{t.sub}}</span></a>
{% endfor %}</div>"""


def tiles(u):
    if _role(u) != "owner":
        return []
    db = AR.get_db()
    out = []
    if _ep("bills_list"):
        try:
            n_today = db.execute("SELECT COUNT(*) FROM bills WHERE date(created_at,'+330 minutes')=? AND dup_of IS NULL", (_ist_today(db).isoformat(),)).fetchone()[0]
        except sqlite3.Error:
            n_today = 0
        try:
            desk = AR._s559_desk_n(u)
        except Exception:                                            # noqa: BLE001
            desk = None
        out.append({"key": "scans", "title": "All scans", "href": url_for("bills_list"),
                    "sub": "%d today" % n_today + (" · %d on the desk" % desk if desk is not None else "")})
    if _ep("s582_xray"):
        out.append({"key": "xray", "title": "X-ray", "href": url_for("s582_xray"), "sub": "films · envelopes"})
    if _ep("s634_page"):
        out.append({"key": "proc", "title": "Procedure room", "href": url_for("s634_page"), "sub": "slips · stock · month"})
    if _ep("s568_stock"):
        st, low = sys.modules.get("stationery"), None
        try:
            low = st.s1214_model(db)["low_n"] if (st is not None and hasattr(st, "s1214_model")) else None
        except Exception:                                            # noqa: BLE001
            low = None
        out.append({"key": "stat", "title": "Stationery", "href": url_for("s568_stock"), "amber": bool(low),
                    "sub": ("%d to order" % low) if low else ("nothing to order" if low == 0 else "the stock")})
    if _ep("s1120_vehicles"):
        out.append({"key": "veh", "title": "Vehicles", "href": url_for("s1120_vehicles"), "sub": "fuel · repairs · papers"})
    if _ep("s1216_pharm"):
        out.append({"key": "pharm", "title": "Sanjeevni", "href": url_for("s1216_pharm"), "sub": "pharmacy scans only · newest first", "green": True})
    return out


def home(u):
    """The home page's top: the six tiles (the owner), then S737's Recent scans exactly as before."""
    old = OLD["home"](u) if OLD.get("home") else Markup("")
    try:
        t = tiles(u)
        if not t:
            return old
        return Markup(render_template_string(TILES_TPL, tiles=t)) + old
    except Exception as ex:                                          # noqa: BLE001
        print("S1216 home tiles: %s" % ex, file=sys.stderr)
        return old


# ---------------------------------------------------------------- the Sanjeevni scans page
def _fin():
    if not FIN_DB or not os.path.exists(FIN_DB):
        return None
    try:
        return sqlite3.connect("file:%s?mode=ro" % FIN_DB, uri=True, timeout=3)
    except sqlite3.Error:
        return None


def marg_paired():
    """The scans Sanjeevni's register paired with a Marg purchase bill (finance.db purchase_scan_link, READ ONLY); None when unreadable."""
    c = _fin()
    if c is None:
        return None
    try:
        return {r[0] for r in c.execute("SELECT asset_bill_id FROM purchase_scan_link WHERE asset_bill_id IS NOT NULL")}
    except sqlite3.Error:
        return None
    finally:
        c.close()


def _ym_add(ym, k):
    y, m = int(ym[:4]), int(ym[5:7]) + k
    while m < 1:
        y, m = y - 1, m + 12
    while m > 12:
        y, m = y + 1, m - 12
    return "%04d-%02d" % (y, m)


def _dm(s):
    try:
        return datetime.date.fromisoformat(str(s)[:10]).strftime("%d-%m")
    except (TypeError, ValueError):
        return s or "—"


def pharm_view(db, span="this", only=""):
    today = _ist_today(db)
    ym = today.strftime("%Y-%m")
    want = {"this": ym, "last": _ym_add(ym, -1)}.get(span)
    try:
        rows = [dict(r) for r in db.execute("SELECT *, datetime(created_at,'+330 minutes') AS s1217_ist FROM bills WHERE lane='pharmacy' ORDER BY created_at DESC, id DESC")]
    except sqlite3.Error:
        rows = []
    stamps = {r["id"]: (r.get("stamp_no") or "#%d" % r["id"]) for r in rows}
    try:
        for r in db.execute("SELECT id, stamp_no FROM bills WHERE id IN (SELECT dup_of FROM bills WHERE lane='pharmacy' AND dup_of IS NOT NULL "
                            "UNION SELECT page_of FROM bills WHERE lane='pharmacy' AND page_of IS NOT NULL)"):
            stamps[r[0]] = r[1] or "#%d" % r[0]
    except sqlite3.Error:
        pass
    paired = marg_paired()
    out = []
    for r in rows:
        if want and (r.get("s1217_ist") or "")[:7] != want:
            continue
        aside = ""
        if r.get("dup_of"):
            aside = "duplicate of %s" % stamps.get(r["dup_of"], "#%s" % r["dup_of"])
        elif r.get("page_of"):
            aside = "a page of %s" % stamps.get(r["page_of"], "#%s" % r["page_of"])
        elif (r.get("status") or "") == "rejected":
            why = ", ".join(x for x in ((r.get("reject_reason") or "").strip(), (r.get("approved_by") or "").strip()) if x)
            aside = "set aside" + ((" · " + why) if why else "")
        kind = r.get("kind") or ""
        marg = "—"
        if kind == "Pharmacy" and not aside:
            marg = "—" if paired is None else ("matched" if r["id"] in paired else "waiting")
        bd = _dm(r.get("bill_date")) if r.get("bill_date") else "—"
        if kind == "Summary" and (r.get("bill_month") or r.get("bill_date")):
            try:
                bd = datetime.date.fromisoformat((r.get("bill_month") or r.get("bill_date"))[:7] + "-01").strftime("%b")
            except ValueError:
                pass
        amt = r.get("total_amount")
        out.append({"id": r["id"], "day": (r.get("s1217_ist") or "")[:10], "hm": (r.get("s1217_ist") or "")[11:16],
                    "stamp": stamps.get(r["id"]), "dealer": (r.get("vendor") or "").strip() or "—", "no": (r.get("bill_no") or "").strip() or "—",
                    "date": bd, "amount": ("Rs " + AR._inr(amt)) if amt not in (None, "") else "—", "kind": KIND_WORD.get(kind, kind or "—"),
                    "aside": aside, "marg": marg, "href": _href(r["id"])})
    unmatched = len([x for x in out if x["marg"] == "waiting"])
    asides = len([x for x in out if x["aside"]])
    if only == "unmatched":
        out = [x for x in out if x["marg"] == "waiting"]
    elif only == "aside":
        out = [x for x in out if x["aside"]]
    days, cur = [], None
    for x in out:
        if x["day"] != (cur["day"] if cur else None):
            cur = {"day": x["day"], "label": _day_label(x["day"], today), "rows": []}
            days.append(cur)
        cur["rows"].append(x)
    return {"days": days, "unmatched": unmatched, "asides": asides, "span": span, "only": only, "marg_ok": paired is not None, "n": len(out)}


def _day_label(day, today):
    try:
        d = datetime.date.fromisoformat(day)
    except ValueError:
        return day or "—"
    w = "Today" if d == today else ("Yesterday" if d == today - datetime.timedelta(days=1) else d.strftime("%a"))
    return "%s · %s" % (w, d.strftime("%d-%m"))


def _href(bid):
    try:
        return AR._s559_paper_href(bid)
    except Exception:                                                # noqa: BLE001
        return url_for("bill_view", bid=bid)


PHARM_TPL = """<style>
#s1216p{font-size:15px;color:#1E1E1C}
#s1216p th{text-align:left;font-weight:600;color:#4A4A45;padding:7px 8px;border-bottom:1px solid #D9DCE1;white-space:nowrap;background:none}
#s1216p td{padding:7px 8px;border-bottom:1px solid #ECEEF1;vertical-align:top}
#s1216p td.n{text-align:right;font-variant-numeric:tabular-nums}
#s1216p .chip{padding:7px 12px;border-radius:16px;background:#FFFFFF;border:1px solid #B8BEC8;text-decoration:none;color:#1E1E1C}
#s1216p .chip.on{background:#0E5A45;color:#FFFFFF;border-color:#0E5A45;font-weight:600}
#s1216p .tag{border:1px dashed #8A8A85;border-radius:10px;padding:1px 8px;font-size:12px}
</style>
<div id=s1216p>
<p style="margin:0 0 4px"><a href="{{url_for('dashboard')}}">‹ Scan app home</a></p>
<h1 style="margin:0 0 4px;font-size:26px;color:#0E5A45">Sanjeevni — pharmacy scans</h1>
<p style="margin:0 0 14px;color:#5A5A55;font-size:14px">Every paper scanned on the pharmacy lane, newest first — duplicates and set-asides kept, greyed and tagged. Nothing else. Marg, ledgers and orders stay on the Sanjeevni hub.</p>
<div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:14px;font-size:14px">
<a class="chip{{' on' if v.span == 'this' and not v.only}}" href="{{url_for('s1216_pharm', m='this')}}">This month</a>
<a class="chip{{' on' if v.span == 'last' and not v.only}}" href="{{url_for('s1216_pharm', m='last')}}">Last month</a>
<a class="chip{{' on' if v.span == 'all' and not v.only}}" href="{{url_for('s1216_pharm', m='all')}}">All</a>
<a class="chip{{' on' if v.only == 'unmatched'}}" href="{{url_for('s1216_pharm', m=v.span, f='unmatched')}}" style="{{'' if v.only == 'unmatched' else 'background:#FFF4E5;border-color:#E8C48A;color:#6B4A12'}}">Not matched to Marg · {{v.unmatched}}</a>
<a class="chip{{' on' if v.only == 'aside'}}" href="{{url_for('s1216_pharm', m=v.span, f='aside')}}" style="{{'' if v.only == 'aside' else 'border-style:dashed;border-color:#8A8A85;color:#4A4A45'}}">Duplicates &amp; set aside · {{v.asides}}</a>
</div>
<div style="background:#FFFFFF;border:1px solid #D9DCE1;border-radius:10px;padding:6px 14px 10px;overflow-x:auto">
<table style="width:100%;border-collapse:collapse;font-size:14px">
<tr><th>Scanned</th><th>Paper</th><th>Dealer</th><th>Bill no.</th><th>Bill date</th><th class=n>Amount</th><th>Kind</th><th>Marg</th><th></th></tr>
{% for d in v.days %}<tr style="background:#F7F8FA"><td colspan=9 style="font-weight:600;color:#0E5A45">{{d.label}}</td></tr>
{% for x in d.rows %}<tr data-paper="{{x.id}}"{% if x.aside %} style="color:#8A8A85"{% endif %}><td>{{x.hm}}</td><td>{{x.stamp}}</td><td>{{x.dealer}}</td><td>{{x.no}}</td><td>{{x.date}}</td><td class=n>{{x.amount}}</td>
<td>{% if x.aside %}<span class=tag>{{x.aside}}</span>{% else %}{{x.kind}}{% endif %}</td><td{% if x.marg == 'waiting' %} style="color:#8a4b00"{% elif x.marg == 'matched' %} style="color:#1f6b3a"{% endif %}>{{x.marg}}</td><td><a href="{{x.href}}">Open</a></td></tr>
{% endfor %}{% endfor %}{% if not v.days %}<tr><td colspan=9 style="color:#8A8A85">No pharmacy scan here.</td></tr>{% endif %}
</table>
<p style="margin:8px 0 0;font-size:13px;color:#5A5A55">'Marg' is read from the Sanjeevni side: matched to a Marg purchase bill, or still waiting. A duplicate or set-aside scan stays in the list, greyed and tagged (duplicate of which paper, or set aside — why and by whom); it never counts in a total. The chip shows only those.{% if not v.marg_ok %} <b style="color:#8a4b00">Marg could not be read just now.</b>{% endif %}</p>
</div></div>"""


def pharm_page():
    db = AR.get_db()
    span = request.args.get("m") or "this"
    span = span if span in ("this", "last", "all") else "this"
    only = request.args.get("f") or ""
    only = only if only in ("unmatched", "aside") else ""
    return AR.page(PHARM_TPL, v=pharm_view(db, span, only), flow=AR._flow("Sanjeevni scans", url_for("dashboard")))


# ---------------------------------------------------------------- the mount
def init(ar):
    """Called from stationery.py's init (S1216): the page, then the home's top and Go to's groups re-bound (S838's own way)."""
    global AR, MOUNTED
    AR = ar
    ar.app.add_url_rule("/pharmacy-scans", "s1216_pharm", ar.checker_required(pharm_page))
    if callable(getattr(ar, "_s737_home", None)) and "home" not in OLD:
        OLD["home"] = ar._s737_home
        ar._s737_home = home
    sd = sys.modules.get("sorting_desk")
    if sd is not None and callable(getattr(sd, "_s838_parts", None)) and "parts" not in OLD:
        OLD["parts"] = sd._s838_parts
        sd._s838_parts = _parts
        if isinstance(getattr(sd, "S838_TPL", None), str) and sd.S838_TPL.count(_HEAD_OLD) == 1:
            sd.S838_TPL = sd.S838_TPL.replace(_HEAD_OLD, _HEAD_NEW, 1)
        else:
            print("S1216: Go to's heading not found -- left as it was", file=sys.stderr)
    MOUNTED = "home" in OLD and "parts" in OLD
    try:                                                             # S1218: supplier statements + Computers (guarded)
        import supplier_statement as _s1218
        _s1218.init(ar, sys.modules[__name__])
    except Exception as _ex_s1218:                                   # noqa: BLE001
        print("S1218 supplier_statement NOT mounted: %s" % _ex_s1218, file=sys.stderr)
    try:                                                             # S1229: licences & agreements (guarded)
        import licences as _s1229
        _s1229.init(ar, sys.modules[__name__])
    except Exception as _ex_s1229:                                   # noqa: BLE001
        print("S1229 licences NOT mounted: %s" % _ex_s1229, file=sys.stderr)
    try:                                                             # S1244: Sukhveer's jobs (guarded)
        import staff_jobs as _s1244
        _s1244.init(ar, sys.modules[__name__])
    except Exception as _ex_s1244:                                   # noqa: BLE001
        print("S1244 staff_jobs NOT mounted: %s" % _ex_s1244, file=sys.stderr)
    try:                                                             # S1247: every switch in one place (guarded)
        import switches as _s1247
        _s1247.init(ar, sys.modules[__name__])
    except Exception as _ex_s1247:                                   # noqa: BLE001
        print("S1247 switches NOT mounted: %s" % _ex_s1247, file=sys.stderr)
    try:                                                             # S1324: the Portal home bar for Dr Bhawna (guarded)
        import portal_bar as _s1324
        _s1324.init(ar, sys.modules[__name__])
    except Exception as _ex_s1324:                                   # noqa: BLE001
        print("S1324 portal_bar NOT mounted: %s" % _ex_s1324, file=sys.stderr)
    return VERSION
