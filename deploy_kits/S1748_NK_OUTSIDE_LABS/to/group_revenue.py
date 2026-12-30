#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""group_revenue.py -- S1743_GROUP_REVENUE on S1741_EXPENSE_TABLE (the parent, session 828, 30-Dec-2026; D1768; his FINAL 11:14 on mock-up v4,
7SASsyYmtLu85NZXiet8PX). THE GROUP REVENUE REPORT, his login only. Six boards, ?m=YYYY-MM:

  /finance/group             Group revenue: the clinic + Sanjeevni's profit from sales + the lab's net, head by head, against the month before; what is kept apart
  /finance/group/practice    My practice: the clinic + Sanjeevni's profit + the lab's net on the patients HE refers; a clinic day's worth; the year
  /finance/group/lab         The lab, my patients: beside the whole lab, month by month; how the net is built; the collection basis; the sources
  /finance/group/profit      Net profit: revenue less every expense (S1741)
  /finance/group/year        The year, a line a month, the year so far and the monthly average (/year.xlsx)
  /finance/group/settings    what each figure is and where it comes from; when the expenses were read; Re-read
  /finance/group/api/month   a month's figures as data . /api/profit . POST /api/reread

NOTHING IS ADDED UP TWICE (A-D166). Every revenue figure is its owner's own: clinic_revenue.month, sanjeevni_revenue.month_data (and sanjeevni_cash.month_rows for the
drawer's cash and UPI), NK's lab_month.days + whole. This file only sets them side by side. EVERY EXPENSE comes from one table, expense_month, written by expense_feed.py
alone. A month's expense counts against that month only; a line with no figure says what it waits for. A figure that cannot be read says 'not read': no total is made
without it. Read-only but for the Re-read button."""
import datetime as dt
import html
import re
import sqlite3
import sys

from flask import Blueprint, Response, jsonify, request

import expense_feed as F

KIT = "S1748_NK_OUTSIDE_LABS"
BASE = "/finance/group"
START = F.START
STALE_H = 36
FULL = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
UNITS = (("clinic", "Clinic", "The clinic", "Clinic"), ("sanjeevni", "Sanjeevni", "Sanjeevni Medicos", "Sanjeevni"), ("lab", "NK Pathology", "NK Pathology", "NK Pathology"))
_db = _require = None


# ---------------------------------------------------------------- small helpers
def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def inr(p):
    if p is None:
        return "—"
    v = int(round(p / 100.0))
    s, neg = str(abs(v)), v < 0
    if len(s) > 3:
        h, t = s[:-3], s[-3:]
        s = ",".join([h[max(i - 2, 0):i] for i in range(len(h), 0, -2)][::-1]) + "," + t
    return ("−" if neg else "") + s


def fname(m):
    return FULL[int(m[5:7]) - 1]


def cur():
    return F.today().isoformat()[:7]


def month_arg():
    m = str(request.args.get("m") or "")[:7]
    if not re.match(r"^20\d\d-(0[1-9]|1[0-2])$", m):
        m = cur()
    return min(max(m, START), cur())


def dm(iso):
    return "%d %s" % (int(iso[8:10]), F.MON[int(iso[5:7]) - 1]) if iso else ""


# ---------------------------------------------------------------- the revenue, each from its owner
def revenue(con, unit, m):
    """{p, upto, extra} of one business in one month; p None with 'why' when its page cannot be read."""
    try:
        if unit == "clinic":
            import clinic_revenue as CR                                   # noqa: PLC0415
            M = CR.month(con, m)
            return dict(p=int(M["tot"]["total"]), upto=M["upto"], days=M["days_in"])
        if unit == "sanjeevni":
            import sanjeevni_revenue as SR                                # noqa: PLC0415
            d = SR.month_data(con, m)
            if not d.get("ok"):
                raise RuntimeError(d.get("error") or "no month")
            return dict(p=int(d["profit_sales_p"]), upto=d.get("upto"), sale=int(d["net_sale_p"]))
        import month_read as MR                                           # noqa: PLC0415 -- NK's own month, as the console's month view reads it
        h = MR._nk_head(m)
        return dict(p=int(h["sub"]["total"]), upto=None, wait=h.get("empty") or "")
    except Exception as ex:                                               # noqa: BLE001 -- said on the page
        print("group_revenue: %s %s not read: %r" % (unit, m, ex), file=sys.stderr)
        return dict(p=None, upto=None, why="its own page could not be read just now")


# ---------------------------------------------------------------- the lines: rows of the table grouped as he approved them
SMALL = {"sanjeevni": ("licences", "consumables", "equipment", "misc")}


def lines(unit, R):
    """[{key, name, src, basis, p, note}] of one month's rows R; p None = no figure yet."""
    mine = [r for (u, _h), r in R.items() if u == unit and r["basis"] != "apart"]
    left, out = dict((r["head"], r) for r in mine), []

    def take(key, name, heads, src=None, parts=False):
        rs = [left.pop(h) for h in heads if h in left]
        if not rs:
            return
        have = [r for r in rs if r["amount_p"] is not None]
        p = sum(r["amount_p"] for r in have) if have else None
        b = "wait" if all(r["basis"] == "wait" for r in rs) else "part" if any(r["basis"] == "part" for r in have) else "std" if have and all(r["basis"] == "std" for r in have if r["amount_p"]) and any(r["basis"] == "std" for r in have) else "feed"
        t = name or rs[0]["name"]
        if parts and have:
            t += ": " + " · ".join("%s %s" % (r["name"], inr(r["amount_p"])) for r in have if r["amount_p"])
        short = [r["name"] for r in rs if r["amount_p"] is None] if have else []
        note = " · ".join(dict.fromkeys(r["note"] for r in rs if r["note"] and (not parts or r["src"] in F.SCAN_SAID)))
        if short:
            note = (note + " · " if note else "") + "no figure for " + ", ".join(short)
        out.append(dict(key=key, name=t, src=src or rs[0]["source"], basis=b, p=p, note=note if have else (rs[0]["note"] or "no figure yet")))
    x = [h for h in ("xray_films", "xray_machines", "xray_batteries", "xray_envelopes", "xray_fund", "xray_payback", "xray_papers") + tuple(sorted(left)) if h.startswith("xray_")]
    if unit == "clinic":
        take("salaries", None, ["salaries"])
        take("salaries_unplaced", None, ["salaries_unplaced"])
        take("xray", "X-ray — all costs", list(dict.fromkeys(x)), "the X-ray page's Income & costs; its staff, electricity and cleaning are counted once, on the lines below", True)
        for h in ["power", "clean"] + sorted(k for k in left if k.startswith("petty_")) + ["procroom"]:
            take(h, None, [h])
        for key, nm, pre in (("lanes", "Clinic papers and repairs", ("lanes", "lane_")), ("stationery", "Stationery", ("stationery",))):
            hs = [h for h in left if h.startswith(pre)]
            take(key, None if hs == [key] and left[key]["basis"] == "wait" else nm, hs, F.STAT if key == "stationery" else None, True)
    elif unit == "lab":
        take("salaries", None, ["salaries"])
        take("reag", None, ["reag"])
        take("outside", None, ["outside"])                                 # S1748: what outside labs charge
        take("machines", "Machines", ["amc", "fix", "other", "new", "lane_repair"], None, True)
        if out and out[-1]["key"] == "machines" and not out[-1]["p"]:
            out[-1]["name"] = "Machines — service, breakdowns, a new one set aside: none this month"
        take("ele", "Electricity — the lab's part of the ICICI account's bill", ["ele"])
        take("small", "The month's small heads", ["net", "bmw", "oth"], None, True)
        for h in sorted(k for k in left if k != "misc") + ["misc"]:         # S1746: the scanned bills and what he typed, a line each
            take(h, None, [h])
    else:
        z = [h for h in SMALL["sanjeevni"] if h in left and not left[h]["amount_p"]]
        for h in [r["head"] for r in mine if r["head"] not in z]:
            take(h, None, [h])
        if z:
            take("none", " · ".join(left[h]["name"] for h in z), z, None)
            out[-1]["note"] = "nothing typed for this month"
    return out


def unit_month(con, unit, m, R=None):
    R = F.month_rows(con, m) if R is None else R
    L, rev = lines(unit, R), revenue(con, unit, m)
    exp = sum(x["p"] for x in L if x["p"] is not None)
    ap = [r for (u, _h), r in R.items() if r["basis"] == "apart" and (u == unit or (unit == "lab" and u == "dth"))]
    left = [x for x in L if x["p"] is None or x["basis"] == "part"]        # S1746: a line whose bills are not all in is counted, and is not final
    return dict(unit=unit, m=m, rev=rev, lines=L, exp=exp if L else None, net=(rev["p"] - exp) if (rev["p"] is not None and L) else None,
                n=len(L) - len(left), of=len(L), left=left, dth_paid=soft(dth_paid, "DTH's payment", m) if unit == "lab" else None, dth_due=soft(dth_owed, "DTH's list") if unit == "lab" else None, apart=sum(r["amount_p"] or 0 for r in ap), apart_rows=ap)


def total(xs, k):
    v = [x[k] if k != "rev" else x["rev"]["p"] for x in xs]
    return None if any(y is None for y in v) else sum(v)


# ---------------------------------------------------------------- the look (the FINAL's)
CSS = """*{box-sizing:border-box}body{margin:0;background:#F4F5F7;color:#1A2430;font-family:"Segoe UI",Inter,system-ui,Arial,sans-serif;font-size:14.5px;line-height:1.45}a{color:#0F2A44}
h1,h2,.v{font-family:Georgia,"Times New Roman",serif}h1{font-weight:600;font-size:28px;color:#0F2A44;margin:0;letter-spacing:-.01em}h2{font-weight:600;font-size:17px;margin:0;color:#0F2A44;border-left:3px solid #B8923A;padding-left:10px}
.top{background:#0F2A44;color:#fff;padding:8px 32px;min-height:64px;display:flex;align-items:center;gap:18px;border-bottom:3px solid #B8923A}.brand{display:flex;flex-direction:column;line-height:1.2}.brand b{font-family:Georgia,serif;font-size:17px;letter-spacing:.06em;text-transform:uppercase}
.brand span{font-size:11.5px;color:#B9C6D3;letter-spacing:.12em;text-transform:uppercase}.who{margin-left:auto;font-size:12.5px;color:#B9C6D3;text-align:right}
.nav{background:#fff;border-bottom:1px solid #DDE3EA;padding:0 32px;display:flex;align-items:center;gap:4px;flex-wrap:wrap}.nav a{display:inline-flex;align-items:center;min-height:46px;padding:0 14px;text-decoration:none;font-weight:600;font-size:13.5px;color:#4B5968;border-bottom:3px solid transparent}
.nav a.on{color:#0F2A44;border-bottom-color:#B8923A}.nav .right{margin-left:auto;display:flex;gap:4px}.nav .right a,.bt{display:inline-flex;align-items:center;min-height:36px;padding:0 12px;border:1px solid #CBD3DC;border-radius:3px;margin:6px 0;font:600 12.5px "Segoe UI",Inter,sans-serif;color:#0F2A44;background:#fff;cursor:pointer}
main{max-width:1200px;margin:0 auto;padding:22px 32px 70px;display:flex;flex-direction:column;gap:18px}.ttl{display:flex;justify-content:space-between;gap:10px;align-items:baseline;flex-wrap:wrap;border-bottom:1px solid #DDE3EA;padding-bottom:10px}.ttl span{font-size:12.5px;color:#5A6675}
.kp{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}.card{background:#fff;border:1px solid #DDE3EA;border-top:3px solid #0F2A44;border-radius:4px;padding:14px 16px;display:flex;flex-direction:column;gap:4px;box-shadow:0 1px 2px rgba(15,42,68,.05)}
.card.hi{background:#0F2A44;color:#fff;border-color:#0F2A44;border-top-color:#B8923A}.k{font-size:11.5px;color:#5A6675;text-transform:uppercase;letter-spacing:.08em;font-weight:600}.v{font-size:27px;font-weight:700;letter-spacing:-.01em;white-space:nowrap}.s{font-size:12.5px;color:#5A6675}.hi .k,.hi .s{color:#C6D1DC}
.bar{height:5px;background:#E6EAEF;overflow:hidden;margin-top:4px}.bar i{display:block;height:100%;background:#0F2A44}.hi .bar{background:rgba(255,255,255,.2)}.hi .bar i{background:#B8923A}
section{display:flex;flex-direction:column;gap:10px}.box{overflow-x:auto;border:1px solid #DDE3EA;border-radius:4px;background:#fff}.t{width:100%;border-collapse:collapse;font-size:13.5px}.t th,.t td{padding:8px 12px;border-bottom:1px solid #E6EAEF;text-align:left;vertical-align:top}
.t th{background:#F4F5F7;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:#4B5968;font-weight:600;border-bottom:2px solid #CBD3DC}.t .r{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}.t .q{font-size:12.5px;color:#4B5968}.t small{display:block;color:#5A6675;font-size:12px}
.t tr.hd td{font-weight:700;background:#FAFBFC;font-size:14px}.t tr.sub td{font-weight:700;background:#F4F5F7}.t tr.tot td{font-weight:700;background:#0F2A44;color:#fff;font-size:14.5px;border:0}.t tr.tot .q{color:#C6D1DC}.t tr.alt td{color:#4B5968;font-size:12.5px;background:#FAFBFC}
.note{margin:0;font-size:12.5px;color:#5A6675}.chip{display:inline-block;font-size:10.5px;letter-spacing:.06em;text-transform:uppercase;font-weight:700;padding:2px 7px;border-radius:2px;white-space:nowrap}.c-live{background:#E3F1E8;color:#17613A}.c-you{background:#FBF1D9;color:#75570F}.c-wait{background:#EEF1F4;color:#4B5968}.c-part{background:#FBE7DF;color:#7A2A0C}
.al{border:1px solid #E2B9A8;background:#FBE7DF;color:#7A2A0C;border-radius:4px;padding:10px 14px;font-size:13.5px}.foot{border-top:1px solid #DDE3EA;padding-top:10px;font-size:12px;color:#5A6675;display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;align-items:center}
.two{display:grid;grid-template-columns:minmax(0,1fr) 330px;gap:18px;align-items:start}.t tr.in td{color:#4B5968;font-size:12.5px;border-bottom:1px dashed #E6EAEF}.t tr.in td:first-child{padding-left:26px}.t tr.me td{background:#FBF6EA}.t tr.avg td{font-weight:600;background:#FBF6EA;border-top:2px solid #E9D9A8}
.t tr.tot a{color:#fff}.up{color:#17613A}.dn{color:#A33A1E}.hi .up,.hi .dn{color:#fff}.row{display:flex;justify-content:space-between;gap:10px;align-items:baseline;padding:4px 0}.row b{white-space:nowrap}.row small{color:#5A6675;font-weight:400}.sh{display:flex;align-items:center;gap:8px}.sh u{flex:1;min-width:60px;height:7px;background:#EFE8D6}.sh i{display:block;height:7px;background:#B8923A}.sh span{font-size:12px;white-space:nowrap}
.tabs{display:flex;flex-wrap:wrap;gap:6px}.tab{display:inline-flex;align-items:center;min-height:36px;padding:0 13px;border-radius:3px;text-decoration:none;font-weight:600;font-size:13px;border:1px solid #CBD3DC;background:#fff;color:#0F2A44}.bar.m{display:flex}.bar.m .a{background:#B8923A}.bar.m .b{background:#7FA7C9}.bar.m .c{background:#DCE3EA}.up,.dn,.dt{white-space:nowrap}.t tr.b td{font-weight:700}@media (max-width:640px){.t tr.wx{display:none}}
@media (max-width:900px){.two{grid-template-columns:minmax(0,1fr)}.top,.nav,main{padding-left:14px;padding-right:14px}.who,.t th.src,.t td.src{display:none}.kp{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.v{font-size:21px}h1{font-size:21px}.card{padding:10px 12px}.t th,.t td{padding:7px 8px}.nav a{padding:0 9px}}
@media (max-width:640px){.t .st,.t .w,.wo,.sh u{display:none}.t th,.t td{padding:7px 6px;font-size:13px}.t th{font-size:10px;letter-spacing:.03em}}
@media (max-width:430px){.card.hi{grid-column:1/-1}.kp{grid-template-columns:1fr 1fr}.card:last-child{grid-column:1/-1}}
@media print{.nav,.bt{display:none}body{background:#fff}.box,.card{break-inside:avoid}main{padding:10px 0}}"""
NAV = (("Group revenue", ""), ("My practice", "/practice"), ("The lab, my patients", "/lab"), ("Net profit", "/profit"), ("The year", "/year"), ("Settings", "/settings"))
DETAIL = {"clinic": ("Clinic revenue", "/finance/clinic/revenue?m=%s"), "sanj": ("Sanjeevni revenue", "/finance/sanjeevni/revenue?m=%s"), "nk": ("NK monthly accounts", "/finance/lab/month?m=%s"),
          "nkp": ("My lab patients, the list", "/finance/lab/month/patients?m=%s"), "exp": ("Sanjeevni expenses", "/finance/sanjeevni/revenue/expenses?m=%s"), "nke": ("NK expenses", "/finance/lab/tests/expenses"),
          "xray": ("X-ray costs", "/finance/slips/xray?tab=costs"), "packs": ("Month-end packs", "/finance/packs")}
JS = """<script>document.addEventListener('click',function(e){var b=e.target.closest('[data-reread]');if(!b||b.disabled)return;b.disabled=true;b.textContent='Reading…';
fetch('%s/api/reread',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:'{}'}).then(function(r){return r.json()}).then(function(j){if(j.ok){location.reload()}else{b.disabled=false;b.textContent=j.message||'Not read. Tap again.'}}).catch(function(){b.disabled=false;b.textContent='No network. Tap again.'})});</script>""" % BASE


def tabs(m, *ks):
    return "<div class=tabs>%s</div>" % "".join("<a class=tab href='%s'>%s</a>" % ((DETAIL[k][1] % m) if "%s" in DETAIL[k][1] else DETAIL[k][1], esc(DETAIL[k][0])) for k in ks)


def shell(title, m, at, body, code=200, upto=None):
    a, b = F.step(m, -1), F.step(m, 1)
    mv = "" if at in ("/year", "/settings") else "".join("<a href='%s%s?m=%s'>%s</a>" % (BASE, at, x, w) for x, w, ok in ((a, "‹ " + fname(a), a >= START), (b, fname(b) + " ›", b <= cur())) if ok)
    if at == "/year":
        mv = "<a href='%s/year.xlsx?m=%s'>Excel</a>" % (BASE, m)
    nv = "".join("<a%s href='%s%s?m=%s'>%s</a>" % (" class=on" if p == at else "", BASE, p, m, esc(n)) for n, p in NAV)
    when = upto or ("to " + dm(F.today().isoformat()) if m == cur() else "%s %s" % (fname(m), m[:4]))
    h = ("<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>%s</title><style>%s</style></head><body><div class=top><div class=brand><b>Dr Manoj Agarwal</b>"
         "<span>Advanced Orthopaedic Surgery Centre · Sanjeevni Medicos · NK Pathology</span></div><div class=who>Group revenue report<br>%s</div></div><nav class=nav>%s<div class=right>%s<button class=bt type=button onclick='window.print()'>Print</button></div></nav>"
         "<main>%s</main>%s</body></html>") % (esc(title), CSS, esc(when), nv, mv, body.replace("₹ ", "₹\u00a0"), JS)
    return Response(h, status=code, mimetype="text/html", headers={"Cache-Control": "no-store"})


CHIP = {"feed": "<span class='chip c-live'>live feed</span>", "std": "<span class='chip c-you'>your figure</span>", "wait": "<span class='chip c-wait'>to come</span>", "part": "<span class='chip c-part'>incomplete</span>"}


def table(U, V, sect):
    """One business: U the month, V the month before (None before April 2026)."""
    u, two = U["unit"], V is not None
    hd = lambda m: "%s ₹" % fname(m)                                      # noqa: E731
    big = {"clinic": ("Revenue — Docterz", "the clinic revenue page"), "sanjeevni": ("Revenue — profit from sales", "the Sanjeevni revenue page (net sale − purchase price of what was sold)"),
           "lab": ("Revenue — work done in the month", "NK's monthly accounts: the lab's work, our share of the work done for DTH, sugar tests; collection charges already taken off. Not what DTH paid")}[u]

    def tr(cls, name, src, chip, a, b, sm=""):
        return "<tr class='%s'><td>%s%s</td><td class='q src'>%s</td><td class=st>%s</td><td class=r>%s</td>%s</tr>" % (cls, name, ("<small>%s</small>" % sm) if sm else "", src, chip, a, ("<td class=r>%s</td>" % b) if two else "")

    def fig(x):
        if x is None:
            return "—"
        return inr(x["p"]) if x["p"] is not None else "<span class=q title='%s'>%s</span>" % (esc(x["note"]), esc(x["note"]) if len(x["note"]) < 22 else "—")
    rv = lambda x: inr(x["rev"]["p"]) if x["rev"]["p"] is not None else "not read"                                                       # noqa: E731
    h = tr("hd", "<b>%s</b>" % big[0], big[1], CHIP["feed"], rv(U), rv(V) if two else "", esc(U["rev"].get("wait") or U["rev"].get("why") or ""))
    old = dict((x["key"], x) for x in V["lines"]) if two else {}
    for x in U["lines"]:
        h += tr("", esc(x["name"]), esc(x["src"]), CHIP[x["basis"]], fig(x), fig(old.pop(x["key"], None)), esc(x["note"]) if len(x["note"]) < 220 and not (x["p"] is None and len(x["note"]) < 22) else "")
    for x in old.values():                                                # a line the month before had and this one has not
        h += tr("", esc(x["name"]), esc(x["src"]), CHIP[x["basis"]], "—", fig(x))
    say = "%s %d of %d" % (F.MON[int(U["m"][5:7]) - 1], U["n"], U["of"]) + ((" · %s %d of %d" % (F.MON[int(V["m"][5:7]) - 1], V["n"], V["of"])) if two else "")
    h += tr("sub", "Expenses so far" if U["m"] == cur() else "Expenses of the month", "", "<span class=q>%s</span>" % say, inr(U["exp"]), inr(V["exp"]) if two else "")
    pc = ""
    if u == "sanjeevni" and U["net"] is not None and U["rev"].get("sale"):
        pc = " · %.1f %% of the net sale" % (100.0 * U["net"] / U["rev"]["sale"])
    h += tr("tot", {"clinic": "Clinic", "sanjeevni": "Sanjeevni", "lab": "NK Pathology"}[u] + (" — net so far" if U["m"] == cur() else " — net, %s not final" % ("1 line" if len(U["left"]) == 1 else "%d lines" % len(U["left"])) if U["left"] else " — net of the month"), "revenue − the expenses above" + pc, "", inr(U["net"]), inr(V["net"]) if two else "")
    ap = {"clinic": ("Kept apart: construction payments (petty book) · the doctors' own papers · income tax (the Tax page) · physiotherapy (Bhati's)", "shown on their own pages, never in a month's net"),
          "sanjeevni": ("Kept apart: equipment bought new · repairs done for the store", "its own line on the Sanjeevni Expenses page"), "lab": ("Kept apart: the DTH lab's own lines", "a group of its own on NK's expenses sheet")}[u]
    an = " · ".join(dict.fromkeys(r["note"] for r in U["apart_rows"] if r["note"])) if u != "lab" else ""
    h += tr("alt", ap[0], ap[1], "", inr(U["apart"]) if U["apart"] else "—", (inr(V["apart"]) if V["apart"] else "—") if two else "", esc(an))
    if u == "lab":                                                        # S1746, his words 30-Dec-2026: what DTH pays is another thing than the work done
        d, e = U.get("dth_paid"), (V or {}).get("dth_paid")
        g = lambda z: "not read" if z is None else inr(z["credited"]) if z["n"] else "not entered"                                         # noqa: E731
        h += tr("alt", "Not added: DTH's payment received in the month", "DTH's own payment statements, entered on NK's DTH payments page", "", g(d), g(e) if two else "",
                esc("its cash patients of the month before, and the Ayushman and TPA cases it has paid" + ((" · still due today, its unpaid Ayushman and TPA cases, our share: this year ₹ %s, older years ₹ %s" % tuple(inr(z) for z in U["dth_due"])) if U.get("dth_due") else "")))
    return "<section><h2>%s</h2><div class=box><table class=t><thead><tr><th style='width:34%%'>Line</th><th class=src style='width:30%%'>Where the figure comes from</th><th class=st>Status</th><th class=r>%s</th>%s</tr></thead><tbody>%s</tbody></table></div></section>" % (
        esc(sect), esc(hd(U["m"])), ("<th class=r>%s</th>" % esc(hd(V["m"]))) if two else "", h)


def state_line(con):
    """(the alarm in words or '', when the table was read)"""
    r = F.last_run(con)
    if not r:
        return "The expenses have not been read yet. Press Re-read.", ""
    names = dict((k, n) for k, n, _f in F.SOURCES)
    said = "Expenses read %s, %s%s" % (dm(r["at"]), r["at"][11:16], "" if r["by"] == "night" else " (Re-read)")
    if r["failed"]:
        return "Not read at the last reading (%s, %s), so the earlier figures stand: %s." % (dm(r["at"]), r["at"][11:16], "; ".join("%s — %s" % (names.get(k, k), v) for k, v in sorted(r["failed"].items()))), said
    try:
        old = (F.now() - dt.datetime.fromisoformat(r["at"])).total_seconds() / 3600.0
    except ValueError:
        old = 0
    return ("The night's reading has not run since %s, %s. Press Re-read." % (dm(r["at"]), r["at"][11:16])) if old > STALE_H else "", said


def model(con, m):
    p = F.step(m, -1)
    A = [unit_month(con, u[0], m) for u in UNITS]
    B = [unit_month(con, u[0], p) for u in UNITS] if p >= START else None
    H = A if (m < cur() or B is None) else B                              # the headline: the last month that has ended
    return A, B, H


def profit_page(con):
    m = month_arg()
    A, B, H = model(con, m)
    run = m == cur()
    hm, n, of = H[0]["m"], sum(x["n"] for x in H), sum(x["of"] for x in H)
    full = n == of and hm < cur()
    warn, said = state_line(con)
    g = total(H, "net")
    h = "<div class=ttl><h1>Net profit · %s %s</h1><span>Revenue less every expense the estate records · not audited</span></div>" % (fname(m), m[:4])
    if warn:
        h += "<div class=al role=alert>%s</div>" % esc(warn)
    h += "<p class=note style='font-size:13.5px;color:#1A2430'>Every expense is read from the page that owns it into one table, and nothing is typed here. A month's expense counts against that month's income only, so the headline is the last month that has ended; the running month says <b>so far</b>.</p>"
    dn = "" if not (run and H is not A) else " · %s so far ₹ %s, salaries not yet in" % (fname(m), inr(total(A, "net")))
    pct = lambda x: max(0, min(100, int(round(100.0 * x["net"] / x["rev"]["p"])))) if x["net"] is not None and x["rev"]["p"] else 0          # noqa: E731
    R = total(H, "rev")
    h += "<div class=kp><div class='card hi'><span class=k>Group net profit, %s%s</span><span class=v>%s</span><span class=s>%s</span><div class=bar><i style='width:%d%%'></i></div><span class=s><b>%d of %d</b> lines are final%s</span></div>" % (
        fname(hm), " (complete)" if full else " so far" if hm == cur() else "", ("₹ " + inr(g)) if g is not None else "not read", " · ".join("%s %s" % (w[1].split()[0].lower() if w[0] == "clinic" else w[1], inr(x["net"])) for w, x in zip(UNITS, H)),
        max(0, min(100, int(round(100.0 * g / R)))) if g is not None and R else 0, n, of, esc(dn))
    for w, x in zip(UNITS, H):
        h += "<div class=card><span class=k>%s, %s</span><span class=v>%s</span><span class=s>%s %s − expenses %s</span><div class=bar><i style='width:%d%%'></i></div><span class=s>%s</span></div>" % (
            esc(w[1]), fname(hm), ("₹ " + inr(x["net"])) if x["net"] is not None else "not read", "profit from sales" if w[0] == "sanjeevni" else "revenue", inr(x["rev"]["p"]), inr(x["exp"]), pct(x),
            "%d %% of it is kept · %s" % (pct(x), "every line is final" if not x["left"] else "%d of %d lines are final" % (x["n"], x["of"])))
    h += "</div><p class=note><span class='chip c-live'>live feed</span> read by itself from its own page &nbsp; <span class='chip c-you'>your figure</span> a figure you set once, used until a bill or a feed replaces it &nbsp; <span class='chip c-wait'>to come</span> not read yet, so not in the net &nbsp; <span class='chip c-part'>incomplete</span> counted, but some bills are still missing, so the net will come down</p>"
    for i, w in enumerate(UNITS):
        h += table(A[i], B[i] if B else None, "%d · %s" % (i + 1, w[2]))
    sm = F.MON[int(hm[5:7]) - 1]
    nw = run and H is not A
    hd = ["Business", ">~%s revenue ₹" % sm, ">~%s expenses ₹" % sm, ">%s net ₹" % sm] + ([">%s so far ₹" % F.MON[int(m[5:7]) - 1]] if nw else []) + [">~Lines figured", "~Still to be read before the net is final"]
    body = ""
    for i, w in enumerate(UNITS):
        x = H[i]
        todo = [y["name"].split(":")[0].split(" — ")[0] if y["key"] == "salaries" else y["name"].split(":")[0] for y in x["left"]]
        body += "<tr><td>%s</td><td class='r w'>%s</td><td class='r w'>%s</td><td class=r><b>%s</b></td>%s<td class='r w'>%d / %d</td><td class='q w'>%s</td></tr>" % (
            esc(w[1] + (" (profit from sales)" if w[0] == "sanjeevni" else "")), inr(x["rev"]["p"]), inr(x["exp"]), inr(x["net"]), ("<td class=r>%s</td>" % inr(A[i]["net"])) if nw else "", x["n"], x["of"], esc(" · ".join(todo)) or "nothing — every line is in")
    body += "<tr class=tot><td>Group</td><td class='r w'>%s</td><td class='r w'>%s</td><td class=r>%s</td>%s<td class='r w'>%d / %d</td><td class=w></td></tr>" % (inr(R), inr(total(H, "exp")), inr(g), ("<td class=r>%s</td>" % inr(total(A, "net"))) if nw else "", n, of)
    h += "<section><h2>4 · The three together</h2><div class=box><table class=t><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div><p class=note>Monthly averages and the year's net join this board from the first month in which every line carries a figure.</p></section>" % (
        "".join("<th class='%s%s'>%s</th>" % ("r" if c[0] == ">" else "", " w" if "~" in c else "", esc(c.lstrip(">").lstrip("~"))) for c in hd), body)
    h += "<section><h2>5 · Open the detail</h2>%s</section>" % tabs(m, "clinic", "sanj", "nk", "xray", "exp", "nke")
    h += "<div class=foot><span>%s</span><button class=bt type=button data-reread>Re-read the expenses now</button></div>" % esc(said)
    return shell("Net profit — %s %s" % (fname(m), m[:4]), m, "/profit", h)


def api_profit(con):
    m = month_arg()
    A, B, H = model(con, m)
    f = lambda x: dict(unit=x["unit"], m=x["m"], revenue_p=x["rev"]["p"], expenses_p=x["exp"], net_p=x["net"], figured=x["n"], of=x["of"], apart_p=x["apart"],       # noqa: E731
                       lines=[dict((k, y[k]) for k in ("key", "name", "basis", "p", "note")) for y in x["lines"]])
    r = F.last_run(con)
    return jsonify(ok=True, kit=KIT, m=m, headline=H[0]["m"], net_p=total(H, "net"), months=[[f(x) for x in A]] + ([[f(x) for x in B]] if B else []), read=r)


def api_reread(con):
    d = F.read_all("Re-read by %s" % _who["u"])
    if not d.get("ok"):
        return jsonify(ok=False, error="busy", message="A reading is already on. Tap again in a minute."), 409
    return jsonify(d)


# ================================================================ S1743: the five revenue boards
def pct(a, b):
    """The change against b as '+6.0 %', coloured; '—' when there is nothing to stand against."""
    if a is None or not b:
        return "—"
    x = 100.0 * (a - b) / abs(b)
    return "<b class=%s>%s%.1f %%</b>" % ("up" if x >= 0 else "dn", "+" if x >= 0 else "−", abs(x))


def part(a, b):
    return int(round(100.0 * a / b)) if a is not None and b else 0


def add(*xs):
    return None if any(x is None for x in xs) else sum(xs)


def rs(p):
    return "not read" if p is None else "₹ " + inr(p)


def neg(p):
    return "—" if p is None else ("− " + inr(p)) if p else "0"


def lab_months(ms):
    """{month: NK's own figures of it, in paise} -- lab_month.days + whole on lab.db opened read-only, as the console's month view reads it. A month with days NK has
    not finished reading carries 'wait': how many."""
    import lab_month as LM                                                # noqa: PLC0415 -- NK's module, read only
    c = sqlite3.connect("file:%s?mode=ro" % LM.J.LAB_DB, uri=True, timeout=10)
    try:
        span = dict((m, LM.span(m)) for m in ms)
        D, _left = LM.days(c, [d for m in ms for d in span[m]])
        W = dict((m, LM.whole(c, D, m)) for m in ms)
    finally:
        c.close()
    q = lambda v: int(round(float(v or 0) * 100))                         # noqa: E731 -- NK keeps rupees; this page paise
    t = lambda x: dict(n=int(x["bills"]), billed=q(x["ch"]), disc=q(x["di"]), net=q(x["net"]), cash=q(x["ca"]), upi=q(x["u"]), due=q(x["du"]))    # noqa: E731
    out = {}
    for m, M in W.items():
        src, named = [], 0
        for w, k, x in M["src"]:
            mine = k == LM.MINE
            named += 0 if mine or k in ("*other", LM.SELF, LM.WAIT) else 1
            src.append(dict(t(x), name="Dr Manoj — my patients" if mine else w, mine=mine))
        out[m] = dict(net=q(M["net"]), work=q(M["lab"]["net"]), fee=q(M["lab"]["fee"]), chg=q(M["chg"]["cen"]) + q(M["chg"]["staff"]), after=q(M["lab_after"]), dth=q(M["dth_net"]), dth_bills=q(M["dth_bills"]),
                      share=float(M.get("share") or 0), sugar=q(M["sugar_net"]), cash=q(M["cash"]), upi=q(M["upi"]), all=t(M["lab"]), mine=t(M["mine"]), self_n=int(M["self"]["bills"]), src=src, named=named,
                      few=len(M["few"]), days=len(M["days"]), wait=sum(1 for d in span[m] if d not in D))
    return out


def dth_paid(m):
    """What DTH paid in a month, by its closed payment statements (paise), as NK's My revenue has it; n = 0 when none is entered."""
    import lab_month as LM                                                # noqa: PLC0415
    c = sqlite3.connect("file:%s?mode=ro" % LM.J.LAB_DB, uri=True, timeout=10)
    try:
        d = LM.dth_paid(c, m)
    finally:
        c.close()
    return dict((k, v if k in ("n", "open") else int(round(100 * v))) for k, v in d.items())


def dth_owed():
    """(this financial year's, the older years') of what DTH still owes the lab, our share, by NK's own list."""
    import lab_month as LM                                                # noqa: PLC0415
    c = sqlite3.connect("file:%s?mode=ro" % LM.J.LAB_DB, uri=True, timeout=10)
    try:
        O, fy = LM.owed(c), LM.fy_of(cur())
        q = lambda y: sum(e[2] for x in O[y].values() for e in x.values())                                                               # noqa: E731
        return int(round(100 * q(fy))) if fy in O else 0, int(round(100 * sum(q(y) for y in O if y != fy)))
    finally:
        c.close()


def soft(fn, what, *a):
    try:
        return fn(*a)
    except Exception as ex:                                               # noqa: BLE001 -- 'not read' on the page
        print("group_revenue: %s not read: %r" % (what, ex), file=sys.stderr)
        return None


def figures(con, ms, L=None):
    """{month: {c, s, l, group, practice, sales}} of the months asked; a part that cannot be read is None, and so is every total it belongs to."""
    import clinic_revenue as CR                                           # noqa: PLC0415
    import sanjeevni_revenue as SR                                        # noqa: PLC0415
    L = (soft(lab_months, "the lab", ms) or {}) if L is None else L
    out = {}
    for m in ms:
        c = soft(CR.month, "the clinic " + m, con, m)
        s = soft(SR.month_data, "Sanjeevni " + m, con, m)
        if not s or not s.get("ok"):
            s = None
        l_, cp = L.get(m), c["tot"]["total"] if c else None
        sp = s["profit_sales_p"] if s else None
        out[m] = dict(m=m, c=c, s=s, l=l_, cp=cp, sp=sp, lp=l_["net"] if l_ else None, mp=l_["mine"]["net"] if l_ else None, group=add(cp, sp, l_["net"] if l_ else None),
                      practice=add(cp, sp, l_["mine"]["net"] if l_ else None), sales=add(cp, s["net_sale_p"] if s else None, l_["net"] if l_ else None))
    return out


def drawer_to(con, m, s):
    """', to 30 Dec' when the drawer's days run past the last day of Marg's sales, so that the two are not taken for the same days; '' otherwise."""
    r = con.execute("SELECT MAX(business_date) FROM v_day_cash WHERE unit='medical' AND substr(business_date,1,7)=? AND revenue_p>0", (m,)).fetchone()
    d = str(r[0] or "") if r else ""
    return " and run to %s; the sales to %s" % (dm(d), dm(s["upto"])) if d and s.get("upto") and d[:10] > str(s["upto"])[:10] else ""


def patients(x):
    return x["c"]["tot"]["morning"] + x["c"]["tot"]["evening"] if x and x["c"] else None


def fy_months(m):
    y = int(m[:4]) - (int(m[5:7]) < 4)
    return y, [x for x in F.months() if "%04d-04" % y <= x <= "%04d-03" % (y + 1)]


def upto_words(x):
    if x["m"] != cur():
        return None
    a = dm(x["c"]["upto"]) if x["c"] else ""
    b = dm(x["s"]["upto"]) if x["s"] and x["s"].get("upto") else ""
    return ("clinic and lab to %s, Sanjeevni to %s" % (a, b)) if a and b and a != b else "to " + (a or b)


def waiting(L):
    """What NK has not finished reading among the months a page shows, in words; '' when nothing."""
    w = [(m, L[m]["wait"]) for m in sorted(L) if L[m] and L[m]["wait"]]
    n = sum(k for _m, k in w)
    return "" if not n else "NK is still reading %d day%s (%s). Open the page again in a minute; the lab's figures grow to the full month%s." % (n, "" if n == 1 else "s", ", ".join(fname(m) for m, _k in w), "" if len(w) == 1 else "s")


def head(title, L):
    w = waiting(L)
    return "<div class=ttl><h1>%s</h1><span>Each figure from its own page · not audited</span></div>%s" % (esc(title), ("<div class=al role=status>%s</div>" % esc(w)) if w else "")


def card(k, v, s1, bar, s2, hi=False):
    return "<div class='card%s'><span class=k>%s</span><span class=v>%s</span><span class=s>%s</span>%s<span class=s>%s</span></div>" % (" hi" if hi else "", esc(k), v, s1, bar, s2)


def bar1(p):
    return "<div class=bar><i style='width:%d%%'></i></div>" % max(0, min(100, p))


def bar3(a, b, c):
    """The split bar of the three and their shares, whole per cents that make 100 (the largest remainders are rounded up)."""
    v = [max(0, z or 0) for z in (a, b, c)]
    t = float(sum(v))
    e = [100.0 * z / t for z in v] if t else [0.0] * 3
    x = [int(z) for z in e]
    for k in sorted(range(3), key=lambda k: x[k] - e[k])[:100 - sum(x) if t else 0]:
        x[k] += 1
    return "<div class='bar m'>%s</div>" % "".join("<i class=%s style='width:%d%%'></i>" % (n, z) for n, z in zip("abc", x)), x


def tbl(hd, rows):
    """hd: names, '>' = a figure's column, '~' = left out on a phone. rows: (class, [cells])."""
    cls = [("r" if ">" in x[:2] else "") + (" w" if "~" in x[:2] else "") for x in hd]
    th = "".join("<th class='%s'>%s</th>" % (c, esc(x.lstrip(">~"))) for c, x in zip(cls, hd))
    return "<div class=box><table class=t><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>" % (th, "".join("<tr class='%s'>%s</tr>" % (k, "".join("<td class='%s'>%s</td>" % (c, x) for c, x in zip(cls, cs))) for k, cs in rows))


def line(a, b, small=""):
    return "<div class=row><span>%s</span><b>%s%s</b></div>" % (a, b, (" <small>%s</small>" % small) if small else "")


FOOT = "<div class=foot><span>Revenue of the clinic, the pharmacy and the pathology lab, each read from its own page</span></div>"


def cards(x, p, lab_card):
    """The clinic's and Sanjeevni's cards, the same on two boards; then the third card."""
    was, t = (p or {}), x["practice"] if lab_card == "mine" else x["group"]
    pn = fname(F.step(x["m"], -1))
    vs = lambda k: ("against %s %s" % (pn, pct(x[k], was.get(k)))) if p else ""                                                            # noqa: E731
    h = card("Clinic", rs(x["cp"]), ("%d days · %d patients · Docterz" % (x["c"]["days_in"], patients(x))) if x["c"] else "", bar1(part(x["cp"], t)), vs("cp"))
    s = x["s"]
    return h + card("Sanjeevni, profit from sales", rs(x["sp"]), ("on net sales ₹ %s · %.1f %%" % (inr(s["net_sale_p"]), 100.0 * s["profit_sales_p"] / s["net_sale_p"] if s["net_sale_p"] else 0)) if s else "", bar1(part(x["sp"], t)), vs("sp"))


def group_page(con):
    import clinic_revenue as CR                                           # noqa: PLC0415
    import slip_balance as SB                                             # noqa: PLC0415
    m = month_arg()
    pm = F.step(m, -1)
    ms = [pm, m] if pm >= START else [m]
    X = figures(con, ms)
    x, p = X[m], X.get(pm)
    c, s, l_ = x["c"], x["s"], x["l"]
    A, B = fname(m), fname(pm)
    w = lambda k: inr(p[k]) if p else "—"                                 # noqa: E731
    b, sh = bar3(x["cp"], x["sp"], x["lp"])
    h = head("Group revenue · %s %s" % (A, m[:4]), dict((z, X[z]["l"]) for z in X))
    h += "<div class=kp>" + card("Group revenue, the three together", rs(x["group"]), ("%s %s · %s" % (B, rs(p["group"]), pct(x["group"], p["group"]))) if p else "", b, "clinic %d %% · Sanjeevni %d %% · lab %d %%" % tuple(sh), True) + cards(x, p, "all")
    h += card("NK Pathology, net", rs(x["lp"]), ("%d days · %d lab patients · my patients ₹ %s" % (l_["days"], l_["all"]["n"], inr(l_["mine"]["net"]))) if l_ else "", bar1(part(x["lp"], x["group"])), ("against %s %s" % (B, pct(x["lp"], p["lp"]))) if p else "") + "</div>"
    R = []
    if c:
        t, mo = c["tot"], dict((k, sum(c["tot"]["modes"][z][k] for z in c["tot"]["modes"])) for k in ("cash", "online", "card", "split", "other"))
        R.append(("hd", ["<a href='%s'>Clinic — Docterz</a>" % (DETAIL["clinic"][1] % m), inr(mo["cash"]), inr(mo["online"]), inr(t["total"]), w("cp")]))
        sm = "consultations %s · X-ray %s · procedures %s" % (inr(t["cons"]), inr(t["x"]), inr(t["proc"]))
        R.append(("in", [sm, "", "", "", ""]))
        of = " · ".join("%s %s" % (n, inr(mo[k])) for k, n in (("split", "part cash, part UPI"), ("card", "by card"), ("other", "mode not marked")) if mo[k])
        if of:
            R.append(("in wx", ["<span class=wo>besides the cash and the UPI shown: %s</span>" % of, "", "", "", ""]))
        if c["bal"] or (p and p["c"] and p["c"]["bal"]):
            R.append(("in", ["of which balances received (never in Docterz)", "", "", inr(c["bal"]), inr(p["c"]["bal"]) if p and p["c"] else "—"]))
    else:
        R.append(("hd", ["Clinic — Docterz", "", "", "not read", w("cp")]))
    if s:
        import sanjeevni_cash as SC                                       # noqa: PLC0415
        d = next((r for r in (soft(SC.month_rows, "the drawer", con) or []) if r["ym"] == m), None)
        ps = p["s"] if p else None
        g = lambda k: inr(ps[k]) if ps else "—"                           # noqa: E731
        off = lambda z: z["counter_sales_p"] - z["net_sale_p"]            # noqa: E731
        R += [("hd", ["<a href='%s'>Sanjeevni Medicos — counter sales</a><small>%d bills · %d days<span class=wo> · cash and UPI are after returns%s</span></small>" % (DETAIL["sanj"][1] % m, s["bills"], s["days"], soft(drawer_to, "the drawer's last day", con, m, s) or ""), inr(d["cash_p"]) if d else "—", inr(d["upi_p"]) if d else "—", inr(s["counter_sales_p"]), g("counter_sales_p")]),
              ("in", ["− returns %s · home and procedure medicines %s · expired stock and losses at purchase price %s" % (inr(s["returns_p"]), inr(s["home_proc_p"]), inr(s["losses_p"])), "", "", neg(off(s)), neg(off(ps)) if ps else "—"]),
              ("sub", ["Net sale", "", "", inr(s["net_sale_p"]), g("net_sale_p")]), ("in", ["− purchase price of what was sold", "", "", neg(s["net_sale_p"] - s["profit_sales_p"]), neg(ps["net_sale_p"] - ps["profit_sales_p"]) if ps else "—"]),
              ("sub", ["Profit from sales", "", "", inr(s["profit_sales_p"]), g("profit_sales_p")])]
    else:
        R.append(("hd", ["Sanjeevni Medicos", "", "", "not read", w("sp")]))
    if l_:
        q = p["l"] if p else None
        R += [("hd", ["<a href='%s'>NK Pathology — lab work, net</a><small>%d patients</small>" % (DETAIL["nk"][1] % m, l_["all"]["n"]), inr(l_["cash"]), inr(l_["upi"]), inr(l_["after"]), inr(q["after"]) if q else "—"]),
              ("in", ["billed %s − discount %s%s − collection charges %s · of it my own patients, net %s <a href='%s/lab?m=%s'>see</a>" % (inr(l_["all"]["billed"]), inr(l_["all"]["disc"]), (" + home collection " + inr(l_["fee"])) if l_["fee"] else "", inr(l_["chg"]), inr(l_["mine"]["net"]), BASE, m), "", "", "", ""]),
              ("in", ["+ DTH, our share %s · sugar tests %s" % (inr(l_["dth"]), inr(l_["sugar"])), "", "", inr(l_["dth"] + l_["sugar"]), inr(q["dth"] + q["sugar"]) if q else "—"]), ("sub", ["Net revenue of the lab", "", "", inr(l_["net"]), w("lp")])]
    else:
        R.append(("hd", ["NK Pathology", "", "", "not read", w("lp")]))
    R += [("tot", ["Group revenue", "", "", inr(x["group"]) if x["group"] is not None else "not read", w("group")]), ("alt", ["Sales of the three, Sanjeevni at its net sale", "", "", inr(x["sales"]), w("sales")])]
    left = "<section><h2>1 · The three, head by head</h2>%s<p class=note>Store expenses, films, machines and salaries are not taken off here: see <a href='%s/profit?m=%s'>Net profit</a>.<span class=wo> Cash and bank are what each one's own page gives; the lab's are its receipts, balances included.</span></p></section>" % (
        tbl(["Head", ">~Cash ₹", ">~Bank / UPI ₹", ">%s ₹" % A, ">%s ₹" % B], R), BASE, m)
    pd = lambda z: z["group"] // z["c"]["days_in"] if z and z["group"] is not None and z["c"] and z["c"]["days_in"] else None                # noqa: E731
    r = "<section><h2>2 · Against %s</h2><div class=card>" % B
    r += line("Group revenue, per clinic day", inr(pd(x)), "was " + inr(pd(p)) if p else "")
    if c:
        r += line("Clinic patients", str(patients(x)), ("am %d · pm %d" % (c["tot"]["morning"], c["tot"]["evening"])) + ((" · was %d" % patients(p)) if p and p["c"] else ""))
    if s:
        r += line("Sanjeevni bills", str(s["bills"]), ("was %d" % p["s"]["bills"]) if p and p["s"] else "")
    if l_:
        r += line("Lab patients", str(l_["all"]["n"]), ("was %d" % p["l"]["all"]["n"]) if p and p["l"] else "")
    r += line("Days in: clinic · shop · lab", " · ".join(str(v) for v in (c["days_in"] if c else "—", s["days"] if s else "—", l_["days"] if l_ else "—"))) + "</div>"
    ph = soft(CR.physio, "physiotherapy", con, m)
    r += "<h2>3 · Kept apart, not in the total</h2><div class=card>" + line("Physiotherapy (Bhati's)%s" % ((" · %d days" % ph["days"]) if ph else ""), rs(ph["total"]) if ph else "not read")
    if l_:
        r += line("Lab, due on this month's bills", rs(l_["all"]["due"]))
    if m == cur():
        bo = soft(SB.owed, "the balances", con)
        dt_ = soft(dth_owed, "DTH's list")
        r += line("<a href='/finance/slips/desk?bal=1'>Clinic balances still owed</a>", rs(bo["p"]) if bo else "not read") + line("<a href='/finance/lab/month/due'>DTH receivable this year, our share</a>", rs(dt_[0]) if dt_ else "not read")
        if dt_ and dt_[1]:
            r += line("DTH, older years", rs(dt_[1]))
    r += "</div><h2>4 · Open the detail</h2>%s</section>" % tabs(m, "clinic", "sanj", "nk", "nkp", "packs")
    return shell("Group revenue — %s %s" % (A, m[:4]), m, "", h + "<div class=two>%s%s</div>" % (left, r) + FOOT, upto=upto_words(x))


def year_table(Y, cols, hd, avg=True):
    """Month rows, the year so far, the monthly average: cols = functions of a month's figures giving paise or None; the last named column is vs the month before on cols[-1]."""
    R, prev, n = [], None, len(Y)
    for x in Y:
        v = [f(x) for f in cols]
        now_ = x["m"] == cur()
        R.append(("me" if now_ else "", ["<a href='%s?m=%s'>%s</a>%s" % (BASE, x["m"], fname(x["m"]), " <span class='q dt'>to %s</span>" % dm(F.today().isoformat()) if now_ else "")] + ["<b>%s</b>" % inr(a) if i == hd["bold"] else inr(a) for i, a in enumerate(v)] + [pct(v[hd["bold"]], prev)]))
        prev = v[hd["bold"]]
    T = [add(*[f(x) for x in Y]) for f in cols]
    R.append(("tot", ["Year so far"] + [inr(t) for t in T] + [""]))
    R.append(("avg", ["Monthly average"] + [inr(t / float(n)) if t is not None else "—" for t in T] + [""]))
    return tbl(["Month"] + hd["names"] + [">~vs month before"], R), T


def practice_page(con):
    m = month_arg()
    pm = F.step(m, -1)
    _y, ms = fy_months(m)
    need = sorted(set(ms + ([pm] if pm >= START else [])))
    X = figures(con, need)
    x, p = X[m], X.get(pm)
    s, l_, A, B = x["s"], x["l"], fname(m), fname(pm)
    b, sh = bar3(x["cp"], x["sp"], x["mp"])
    h = head("My practice · %s %s" % (A, m[:4]), dict((z, X[z]["l"]) for z in X))
    h += "<p class=note style='font-size:13.5px;color:#1A2430'>This view counts only what comes from <b>my own patients</b>: the clinic, Sanjeevni's profit on its sales, and the lab's net on the patients I refer. The lab's other doctors, walk-ins, DTH and sugar tests are left out; they are on the Group view.</p>"
    h += "<div class=kp>" + card("My practice, %s" % A, rs(x["practice"]), ("%s %s · %s" % (B, rs(p["practice"]), pct(x["practice"], p["practice"]))) if p else "", b, "clinic %d %% · Sanjeevni %d %% · my lab patients %d %%" % tuple(sh), True) + cards(x, p, "mine")
    h += card("The lab, my patients only", rs(x["mp"]), ("%d patients · net of discount %s · %d %% of the lab" % (l_["mine"]["n"], inr(l_["mine"]["disc"]), part(x["mp"], x["lp"]))) if l_ else "", bar1(part(x["mp"], x["practice"])),
              (("against %s %s · " % (B, pct(x["mp"], p["mp"]))) if p else "") + "whole lab %s" % rs(x["lp"])) + "</div>"
    ch = lambda k: pct(x[k], p[k]) if p else "—"                          # noqa: E731
    w = lambda k: inr(p[k]) if p else "—"                                 # noqa: E731
    R = [("hd", ["Clinic — Docterz", inr(x["cp"]), w("cp"), ch("cp")])] + ([("in", ["consultations %s · X-ray %s · procedures %s" % tuple(inr(x["c"]["tot"][k]) for k in ("cons", "x", "proc")), "", "", ""])] if x["c"] else [])
    R += [("hd", ["Sanjeevni Medicos — profit from sales", inr(x["sp"]), w("sp"), ch("sp")])] + ([("in", ["net sale %s − purchase price of what was sold %s" % (inr(s["net_sale_p"]), inr(s["net_sale_p"] - s["profit_sales_p"])), "", "", ""])] if s else [])
    R += [("hd", ["NK Pathology — my patients, net", inr(x["mp"]), w("mp"), ch("mp")])] + ([("in", ["%d patients · billed %s − discount %s · still due %s <a href='%s/lab?m=%s'>see the lab view</a>" % (l_["mine"]["n"], inr(l_["mine"]["billed"]), inr(l_["mine"]["disc"]), inr(l_["mine"]["due"]), BASE, m), "", "", ""])] if l_ else [])
    R += [("tot", ["My practice — clinic + Sanjeevni's profit + my lab patients", inr(x["practice"]), w("practice"), re.sub(r"<b class=\w+>", "<b>", ch("practice"))]), ("alt", ["For comparison: the Group total, lab whole", inr(x["group"]), w("group"), ch("group")])]
    left = "<section><h2>1 · %s, head by head</h2>%s<p class=note>Expenses and salaries are not taken off anywhere on this page.</p></section>" % (A, tbl(["Head", ">%s ₹" % A, ">%s ₹" % B, ">~Change"], R))
    r = "<section><h2>2 · What a clinic day brings</h2><div class=card>"
    n, dn = patients(x), x["c"]["days_in"] if x["c"] else 0
    r += line("My practice, per clinic day", inr(x["practice"] / float(dn)) if x["practice"] is not None and dn else "—") + line("Per clinic patient", inr(x["practice"] / float(n)) if x["practice"] is not None and n else "—")
    if l_:
        k = l_["mine"]["n"]
        r += line("Lab, per patient I referred", inr(x["mp"] / float(k)) if k else "—") + (line("Patients sent to the lab", "%d of %d" % (k, n), "%d %%" % part(k, n)) if n else "")
    r += "</div><h2>3 · Open the detail</h2>%s</section>" % tabs(m, "clinic", "sanj", "nkp")
    t, _T = year_table([X[z] for z in ms], (lambda z: z["cp"], lambda z: z["sp"], lambda z: z["mp"], lambda z: z["practice"]), dict(bold=3, names=[">~Clinic ₹", ">~Sanjeevni profit ₹", ">~The lab, my patients ₹", ">My practice ₹"]))
    return shell("My practice — %s %s" % (A, m[:4]), m, "/practice", h + "<div class=two>%s%s</div><section><h2>4 · The year, month by month</h2>%s</section>" % (left, r, t) + FOOT, upto=upto_words(x))


def lab_page(con):
    m = month_arg()
    pm = F.step(m, -1)
    _y, ms = fy_months(m)
    L = soft(lab_months, "the lab", sorted(set(ms + ([pm] if pm >= START else []))))
    A = fname(m)
    if not L:
        return shell("The lab, my patients", m, "/lab", "<section><h2>The lab's figures could not be read just now.</h2><p class=note>Please try again in a minute.</p>%s</section>" % tabs(m, "nk"), 503)
    x, p = L[m], L.get(pm)
    mi, al = x["mine"], x["all"]
    oth, on = al["net"] - mi["net"], al["n"] - mi["n"]
    h = head("The lab, my patients · %s %s" % (A, m[:4]), L)
    h += "<div class=kp>" + card("My patients, net to the lab", rs(mi["net"]), "%d patients · billed %s − discount %s (%d %%)" % (mi["n"], inr(mi["billed"]), inr(mi["disc"]), part(mi["disc"], mi["billed"])), bar1(part(mi["net"], x["net"])), "<b>%d %%</b> of the lab's net revenue" % part(mi["net"], x["net"]), True)
    h += card("Whole lab, net revenue", rs(x["net"]), "%d patients · lab %s · DTH %s · sugar %s" % (al["n"], inr(x["after"]), inr(x["dth"]), inr(x["sugar"])), bar1(100), ("%s %s · %s" % (fname(pm), rs(p["net"]), pct(x["net"], p["net"]))) if p else "")
    h += card("Other doctors and walk-ins", rs(oth), "%d patients · %d named doctors, %d others, %d self" % (on, x["named"], x["few"], x["self_n"]), bar1(part(oth, x["net"])), "%d %% of the lab's net revenue" % part(oth, x["net"]))
    got = mi["cash"] + mi["upi"]
    h += card("My patients, money in", rs(got), "cash %s · UPI %s" % (inr(mi["cash"]), inr(mi["upi"])), bar1(part(got, mi["net"])), "still due from them <b class=dn>₹ %s</b>" % inr(mi["due"])) + "</div>"
    bars = lambda a, b: "<div class=sh><u><i style='width:%d%%'></i></u><span>%d %%</span></div>" % (min(100, part(a, b)), part(a, b))                # noqa: E731
    R = []
    for z in ms:
        q = L[z]
        R.append(("me" if z == m else "", ["<a href='%s/lab?m=%s'>%s</a>%s" % (BASE, z, fname(z), " <span class='q dt'>to %s</span>" % dm(F.today().isoformat()) if z == cur() else ""), inr(q["net"]), "<b>%s</b>" % inr(q["mine"]["net"]), bars(q["mine"]["net"], q["net"]), inr(q["net"] - q["mine"]["net"])]))
    n = float(len(ms))
    S = lambda f: sum(f(L[z]) for z in ms)                                # noqa: E731
    sn, sm = S(lambda q: q["net"]), S(lambda q: q["mine"]["net"])
    R += [("tot", ["Year so far", inr(sn), inr(sm), "%d %%" % part(sm, sn), inr(sn - sm)]), ("avg", ["Monthly average", inr(sn / n), inr(sm / n), "%d %%" % part(sm, sn), inr((sn - sm) / n)])]
    left = "<section><h2>1 · The year, month by month</h2>%s<p class=note>\"My patients\" are the lab's bills where I am the referring doctor, net of discount: NK's own column.<span class=wo> \"Others\" is every other source: the named doctors, other doctors, self-referred, DTH and sugar.</span></p></section>" % tbl(
        ["Month", ">Whole lab ₹", ">My patients ₹", "My share", ">~Others ₹"], R)
    r = "<section><h2>2 · %s, how the lab's net is built</h2><div class=card>" % A + line("Lab work, net of discount", inr(x["work"])) + (line("+ home collection charges", inr(x["fee"])) if x["fee"] else "") + line("− collection charges", inr(x["chg"])) + line("After collection charges", inr(x["after"]))
    r += line("+ DTH, our share", inr(x["dth"])) + line("+ sugar tests", inr(x["sugar"])) + line("<b>Net revenue of the lab</b>", inr(x["net"])) + "</div>"
    r += "<h2>3 · Monthly averages, %s – %s</h2><div class=card>" % (fname(ms[0]), fname(ms[-1])) + line("Lab, net revenue", inr(sn / n)) + line("My patients, net", inr(sm / n)) + line("Others, net", inr((sn - sm) / n)) + line("Collection charges", inr(S(lambda q: q["chg"]) / n)) + line("DTH, our share", inr(S(lambda q: q["dth"]) / n)) + "</div>"
    r += "<h2>4 · Open the detail</h2>%s</section>" % tabs(m, "nk", "nkp", "nke")
    gross = x["cash"] + x["upi"]
    ca = gross - x["chg"]
    dp = soft(dth_paid, "DTH's payment", m)                                 # S1746: the collection basis takes what DTH paid, never the work done
    dc = dp["credited"] if dp and dp["n"] else None
    R = [("hd", ["Gross collection — cash %s · UPI %s" % (inr(x["cash"]), inr(x["upi"])), inr(gross), inr(got), "the lab's receipts, balances received included"]), ("", ["− collection charges to the centres and staff", neg(x["chg"]), "0", "NK's Collection charges tab"]),
         ("sub", ["Net after the centres", inr(ca), inr(got), ""]), ("", ["+ DTH's payment received", inr(dc) if dc is not None else "not entered", "—", "its cash patients of the month before and its Ayushman and TPA list, after TDS%s · the work done for DTH this month, our share ₹ %s, is on the billed basis" % ("" if dc is not None else "; no statement of this month is entered yet, so it is not in the total", inr(x["dth"]))]), ("", ["+ sugar tests", inr(x["sugar"]), "—", "the lab's own count"]),
         ("tot", ["Net collection, %s%s" % (A, "" if dc is not None else ", without DTH"), inr(ca + (dc or 0) + x["sugar"]), inr(got), ""]), ("alt", ["For comparison: net revenue on the billed basis (section 2)", inr(x["net"]), inr(mi["net"]), "the gap is what is billed and not yet paid, and old balances paid now"])]
    h2 = "<section><h2>5 · %s on the collection basis: the money that came in</h2>%s<p class=note>Two bases, both shown every month: <b>billed</b> (what the work is worth, net of discount) and <b>collected</b> (what reached the drawer and the bank). The Group and My practice boards use the billed basis.</p></section>" % (
        A, tbl(["Line", ">Whole lab ₹", ">My patients ₹", "~Where it comes from"], R))
    R = [("me b" if q["mine"] else "", [esc(q["name"]), str(q["n"]), inr(q["billed"]), inr(q["disc"]), inr(q["net"]), inr(q["due"])]) for q in x["src"]] + [("tot", ["Lab total", str(al["n"]), inr(al["billed"]), inr(al["disc"]), inr(al["net"]), inr(al["due"])])]
    h3 = "<section><h2>6 · %s, where the lab's work came from</h2>%s<p class=note>Net here is before collection charges<span class=wo>; Due is what the patient or the centre still owes the lab</span>.</p></section>" % (A, tbl(["Source", ">Patients", ">~Billed ₹", ">~Discount ₹", ">Net ₹", ">~Due ₹"], R))
    return shell("The lab, my patients — %s %s" % (A, m[:4]), m, "/lab", h + "<div class=two>%s%s</div>" % (left, r) + h2 + h3 + FOOT)


YCOLS = (("Clinic ₹", lambda z: z["cp"]), ("Sanjeevni net sale ₹", lambda z: z["s"]["net_sale_p"] if z["s"] else None), ("Sanjeevni profit ₹", lambda z: z["sp"]), ("NK Pathology ₹", lambda z: z["lp"]), ("Group revenue ₹", lambda z: z["group"]), ("Sales of the three ₹", lambda z: z["sales"]))


def year_page(con):
    m = month_arg()
    y, ms = fy_months(m)
    X = figures(con, ms)
    Y = [X[z] for z in ms]
    t, T = year_table(Y, [f for _n, f in YCOLS], dict(bold=4, names=[">~Clinic ₹", ">~Sanjeevni net sale ₹", ">~Sanjeevni profit ₹", ">~NK Pathology ₹", ">Group revenue ₹", ">~Sales of the three ₹"]))
    b, sh = bar3(T[0], T[2], T[3])
    n = len(ms)
    h = head("The year · FY %d-%02d, %s to %s" % (y, (y + 1) % 100, fname(ms[0]), fname(ms[-1])), dict((z, X[z]["l"]) for z in X))
    h += "<div class=kp>" + card("Group revenue, year so far", rs(T[4]), "%d month%s · ₹ %s a month" % (n, "" if n == 1 else "s", inr(T[4] / float(n)) if T[4] is not None else "—"), b, "clinic %d %% · Sanjeevni %d %% · lab %d %%" % tuple(sh), True)
    h += card("Clinic", rs(T[0]), "%d %% of the group" % part(T[0], T[4]), bar1(part(T[0], T[4])), "") + card("Sanjeevni, profit from sales", rs(T[2]), "on net sales ₹ %s · %d %%" % (inr(T[1]), part(T[2], T[1])), bar1(part(T[2], T[4])), "")
    h += card("NK Pathology", rs(T[3]), "%d %% of the group" % part(T[3], T[4]), bar1(part(T[3], T[4])), "") + "</div><section>" + t
    done = [z for z in Y if z["m"] != cur() and z["group"] is not None]
    best = max(done, key=lambda z: z["group"]) if done else None
    h += "<p class=note>%sTap a month to open it. Physiotherapy is kept apart. Clinic days before 15 June come from your Docterz export; Sanjeevni's 42 items bought before April are priced at the shop's average share, marked estimated on its page.</p></section>" % (
        ("Best month: %s, ₹ %s. " % (fname(best["m"]), inr(best["group"]))) if best else "")
    return shell("The year — FY %d-%02d" % (y, (y + 1) % 100), m, "/year", h + FOOT, upto="April to %s %s" % (fname(ms[-1]), ms[-1][:4]))


def year_xlsx(con):
    import sanjeevni_revenue as SR                                        # noqa: PLC0415
    y, ms = fy_months(month_arg())
    X = figures(con, ms)
    q = lambda v: None if v is None else int(round(v / 100.0))            # noqa: E731
    cols = YCOLS[:4] + (("The lab, my patients ₹", lambda z: z["mp"]),) + YCOLS[4:] + (("My practice ₹", lambda z: z["practice"]),)
    rows = [["%s %s" % (fname(z), z[:4])] + [q(f(X[z])) for _n, f in cols] for z in ms]
    tot = [add(*[f(X[z]) for z in ms]) for _n, f in cols]
    rows += [["Year so far"] + [q(v) for v in tot], ["Monthly average"] + [q(v / float(len(ms))) if v is not None else None for v in tot]]
    w = waiting(dict((z, X[z]["l"]) for z in X))
    if w:
        rows.append([w] + [None] * len(cols))
    return SR.xlsx([("FY %d-%02d" % (y, (y + 1) % 100), ["Month"] + [n for n, _f in cols], rows)], "Group_revenue_FY%d-%02d.xlsx" % (y, (y + 1) % 100))


def settings_page(con):
    m = month_arg()
    warn, said = state_line(con)
    h = "<div class=ttl><h1>Settings</h1><span>What each figure is, and what runs by itself</span></div>" + ("<div class=al role=alert>%s</div>" % esc(warn) if warn else "")
    R = [("", [a, b, c]) for a, b, c in (
        ("Clinic", "Docterz's bills by head: consultations, X-ray, procedures. A balance paid later counts on the day it comes.", "the clinic revenue page, each night"),
        ("Sanjeevni", "Profit from sales: counter sales less returns, home and procedure medicines, expired stock and losses, less the purchase price of what was sold.", "the Sanjeevni revenue page, 02:50 each night"),
        ("NK Pathology", "Net revenue: the lab's work net of discount and collection charges, our share of the work done for DTH in the month, the sugar tests. What DTH pays (its cash patients of the month before, and its Ayushman and TPA list) is shown apart and never added.", "NK's monthly accounts, as it stands"),
        ("My patients at the lab", "The bills where I am the referring doctor, net of discount.", "NK's monthly accounts"),
        ("Expenses", "One table, filled from the page that owns each expense. A month's expense counts against that month only.", "02:56 each night, and by Re-read"),
        ("Not expenses here", "Construction payments, income tax, equipment bought new, small petty costs, merchant charges.", "as you said on 30 Dec"),
        ("Kept apart", "Physiotherapy (Bhati's), balances still owed, the lab's dues, DTH receivable.", "each on its own page"))]
    h += "<section>%s</section><section><h2>Open the detail</h2>%s</section>" % (tbl(["Figure", "What it is", "~Where from, and when"], R), tabs(m, "clinic", "sanj", "nk", "xray", "exp", "nke", "packs"))
    h += "<div class=foot><span>%s</span><button class=bt type=button data-reread>Re-read the expenses now</button></div>" % esc(said)
    return shell("Group revenue — settings", m, "/settings", h)


def api_month(con):
    m = month_arg()
    x = figures(con, [m])[m]
    return jsonify(ok=True, kit=KIT, m=m, group_p=x["group"], practice_p=x["practice"], sales_p=x["sales"], clinic_p=x["cp"], sanjeevni_profit_p=x["sp"], sanjeevni_net_sale_p=x["s"]["net_sale_p"] if x["s"] else None,
                   lab_net_p=x["lp"], lab_mine_p=x["mp"], lab_wait_days=x["l"]["wait"] if x["l"] else None)


# ---------------------------------------------------------------- mount
_who = {"u": "manoj"}


def closed():
    return Response("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><title>Not for this login</title><p style='font:16px system-ui;padding:24px'>This page is not for this login.",
                    status=403, mimetype="text/html", headers={"Cache-Control": "no-store"})


def frame(fn, is_api=False):
    def w():
        u, err = _require("checker")
        if err or not u or str(u.get("user") or "").strip().lower() != "manoj":
            return (jsonify(ok=False, error="not_permitted"), 403) if is_api else closed()
        try:
            return fn(_db())
        except Exception as ex:                                           # noqa: BLE001 -- said on the page, never a crash
            print("group_revenue %s: %r" % (fn.__name__, ex), file=sys.stderr)
            if is_api:
                return jsonify(ok=False, error="not_read", message="It could not be read just now."), 503
            return shell("Group revenue", cur(), "", "<section><h2>The figures could not be read just now.</h2><p class=note>Please try again in a minute.</p></section>", 503)
    w.__name__ = "s1741_" + fn.__name__
    return w


def init(app, db_getter, require_fn):
    """Mounted at the end of clinic_money.init (S1741); touches no database."""
    global _db, _require
    _db, _require = db_getter, require_fn
    bp = Blueprint("group_revenue_s1743", __name__)
    for p, fn, isapi, meth in (("", group_page, False, "GET"), ("/practice", practice_page, False, "GET"), ("/lab", lab_page, False, "GET"), ("/profit", profit_page, False, "GET"), ("/year", year_page, False, "GET"),
                               ("/year.xlsx", year_xlsx, False, "GET"), ("/settings", settings_page, False, "GET"), ("/api/month", api_month, True, "GET"), ("/api/profit", api_profit, True, "GET"), ("/api/reread", api_reread, True, "POST")):
        bp.add_url_rule(BASE + p, "s1741_" + fn.__name__, frame(fn, isapi), methods=[meth])
    app.register_blueprint(bp)
    return bp
