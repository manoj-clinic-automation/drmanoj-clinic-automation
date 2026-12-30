#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""group_revenue.py -- S1741_EXPENSE_TABLE (the parent, session 828, 30-Dec-2026; D1768; his FINAL 11:14 on mock-up v4, 7SASsyYmtLu85NZXiet8PX).
THE GROUP PAGES, his login only. This kit: the board 'Net profit'. The five revenue boards join it in the next kit.

  /finance/group/profit             a month's revenue less its expenses: the clinic, Sanjeevni, NK Pathology, the three together (?m=YYYY-MM)
  /finance/group/api/profit         the same as data
  /finance/group/api/reread  POST   the Re-read button: expense_feed reads every source again now
  /finance/group                    opens Net profit until the other boards are here

EVERY EXPENSE comes from one table, expense_month, written by expense_feed.py alone; this file only groups its rows into the lines he approved.
EVERY REVENUE figure is its owner's own: clinic_revenue.month, sanjeevni_revenue.month_data (profit from sales), NK's month as the console reads it.
A month's expense counts against that month only. The headline is the last month that has ended; the running month says 'so far'. A line with no
figure says what it waits for and is never counted as nothing. Read-only but for the Re-read button."""
import datetime as dt
import html
import re
import sys

from flask import Blueprint, Response, jsonify, redirect, request

import expense_feed as F

KIT = "S1741_EXPENSE_TABLE"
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
        b = "wait" if all(r["basis"] == "wait" for r in rs) else "std" if have and all(r["basis"] == "std" for r in have if r["amount_p"]) and any(r["basis"] == "std" for r in have) else "feed"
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
        take("machines", "Machines", ["amc", "fix", "other", "new", "lane_repair"], None, True)
        if out and out[-1]["key"] == "machines" and not out[-1]["p"]:
            out[-1]["name"] = "Machines — service, breakdowns, a new one set aside: none this month"
        take("ele", "Electricity — the lab's part of the ICICI account's bill", ["ele"])
        take("small", "The month's small heads", ["net", "bmw", "oth"], None, True)
        for h in sorted(k for k in left if k != "lanes") + ["lanes"]:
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
    return dict(unit=unit, m=m, rev=rev, lines=L, exp=exp if L else None, net=(rev["p"] - exp) if (rev["p"] is not None and L) else None,
                n=sum(1 for x in L if x["p"] is not None), of=len(L), left=[x for x in L if x["p"] is None], apart=sum(r["amount_p"] or 0 for r in ap), apart_rows=ap)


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
.note{margin:0;font-size:12.5px;color:#5A6675}.chip{display:inline-block;font-size:10.5px;letter-spacing:.06em;text-transform:uppercase;font-weight:700;padding:2px 7px;border-radius:2px;white-space:nowrap}.c-live{background:#E3F1E8;color:#17613A}.c-you{background:#FBF1D9;color:#75570F}.c-wait{background:#EEF1F4;color:#4B5968}
.al{border:1px solid #E2B9A8;background:#FBE7DF;color:#7A2A0C;border-radius:4px;padding:10px 14px;font-size:13.5px}.foot{border-top:1px solid #DDE3EA;padding-top:10px;font-size:12px;color:#5A6675;display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;align-items:center}
@media (max-width:900px){.top,.nav,main{padding-left:14px;padding-right:14px}.who,.t th.src,.t td.src{display:none}.kp{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.v{font-size:21px}h1{font-size:21px}.card{padding:10px 12px}.t th,.t td{padding:7px 8px}.nav a{padding:0 9px}}
@media (max-width:640px){.t .st,.t .w{display:none}.t th,.t td{padding:7px 6px;font-size:13px}.t th{font-size:10px;letter-spacing:.03em}}
@media (max-width:430px){.card.hi{grid-column:1/-1}.kp{grid-template-columns:1fr 1fr}.card:last-child{grid-column:1/-1}}
@media print{.nav,.bt{display:none}body{background:#fff}.box,.card{break-inside:avoid}main{padding:10px 0}}"""
NAV = (("Net profit", "/profit", 1), ("Clinic revenue", "/finance/clinic/revenue", 0), ("Sanjeevni revenue", "/finance/sanjeevni/revenue", 0), ("NK revenue", "/finance/lab/month", 0), ("X-ray costs", "/finance/slips/xray?tab=costs", 0))
JS = """<script>document.addEventListener('click',function(e){var b=e.target.closest('[data-reread]');if(!b||b.disabled)return;b.disabled=true;b.textContent='Reading…';
fetch('%s/api/reread',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:'{}'}).then(function(r){return r.json()}).then(function(j){if(j.ok){location.reload()}else{b.disabled=false;b.textContent=j.message||'Not read. Tap again.'}}).catch(function(){b.disabled=false;b.textContent='No network. Tap again.'})});</script>""" % BASE


def shell(title, m, at, body, code=200):
    a, b = F.step(m, -1), F.step(m, 1)
    mv = "".join("<a href='%s%s?m=%s'>%s</a>" % (BASE, at, x, w) for x, w, ok in ((a, "‹ " + fname(a), a >= START), (b, fname(b) + " ›", b <= cur())) if ok)
    nv = "".join("<a%s href='%s'>%s</a>" % (" class=on" if own else "", (BASE + p + "?m=" + m) if own else (p + ("&" if "?" in p else "?") + "m=" + m), esc(n)) for n, p, own in NAV)
    h = ("<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>%s</title><style>%s</style></head><body><div class=top><div class=brand><b>Dr Manoj Agarwal</b>"
         "<span>Advanced Orthopaedic Surgery Centre · Sanjeevni Medicos · NK Pathology</span></div><div class=who>Group revenue report<br>%s</div></div><nav class=nav>%s<div class=right>%s<button class=bt type=button onclick='window.print()'>Print</button></div></nav>"
         "<main>%s</main>%s</body></html>") % (esc(title), CSS, esc("to " + dm(F.today().isoformat()) if m == cur() else "%s %s" % (fname(m), m[:4])), nv, mv, body, JS)
    return Response(h, status=code, mimetype="text/html", headers={"Cache-Control": "no-store"})


CHIP = {"feed": "<span class='chip c-live'>live feed</span>", "std": "<span class='chip c-you'>your figure</span>", "wait": "<span class='chip c-wait'>to come</span>"}


def table(U, V, sect):
    """One business: U the month, V the month before (None before April 2026)."""
    u, two = U["unit"], V is not None
    hd = lambda m: "%s ₹" % fname(m)                                      # noqa: E731
    big = {"clinic": ("Revenue — Docterz", "the clinic revenue page"), "sanjeevni": ("Revenue — profit from sales", "the Sanjeevni revenue page (net sale − purchase price of what was sold)"),
           "lab": ("Revenue — net revenue of the lab", "NK's monthly accounts (billed basis; collection charges already taken off)")}[u]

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
    h += tr("tot", {"clinic": "Clinic", "sanjeevni": "Sanjeevni", "lab": "NK Pathology"}[u] + (" — net so far" if U["m"] == cur() else " — net, %s still to come" % ("1 line" if len(U["left"]) == 1 else "%d lines" % len(U["left"])) if U["left"] else " — net of the month"), "revenue − the expenses above" + pc, "", inr(U["net"]), inr(V["net"]) if two else "")
    ap = {"clinic": ("Kept apart: construction payments (petty book) · the doctors' own papers · income tax (the Tax page) · physiotherapy (Bhati's)", "shown on their own pages, never in a month's net"),
          "sanjeevni": ("Kept apart: equipment bought new · repairs done for the store", "its own line on the Sanjeevni Expenses page"), "lab": ("Kept apart: the DTH lab's own lines", "a group of its own on NK's expenses sheet")}[u]
    an = " · ".join(dict.fromkeys(r["note"] for r in U["apart_rows"] if r["note"])) if u != "lab" else ""
    h += tr("alt", ap[0], ap[1], "", inr(U["apart"]) if U["apart"] else "—", (inr(V["apart"]) if V["apart"] else "—") if two else "", esc(an))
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
    h += "<div class=kp><div class='card hi'><span class=k>Group net profit, %s%s</span><span class=v>%s</span><span class=s>%s</span><div class=bar><i style='width:%d%%'></i></div><span class=s><b>%d of %d</b> lines have a figure%s</span></div>" % (
        fname(hm), " (complete)" if full else " so far" if hm == cur() else "", ("₹ " + inr(g)) if g is not None else "not read", " · ".join("%s %s" % (w[1].split()[0].lower() if w[0] == "clinic" else w[1], inr(x["net"])) for w, x in zip(UNITS, H)),
        max(0, min(100, int(round(100.0 * g / R)))) if g is not None and R else 0, n, of, esc(dn))
    for w, x in zip(UNITS, H):
        h += "<div class=card><span class=k>%s, %s</span><span class=v>%s</span><span class=s>%s %s − expenses %s</span><div class=bar><i style='width:%d%%'></i></div><span class=s>%s</span></div>" % (
            esc(w[1]), fname(hm), ("₹ " + inr(x["net"])) if x["net"] is not None else "not read", "profit from sales" if w[0] == "sanjeevni" else "revenue", inr(x["rev"]["p"]), inr(x["exp"]), pct(x),
            "%d %% of it is kept · %s" % (pct(x), "every line has its figure" if not x["left"] else "%d of %d lines have a figure" % (x["n"], x["of"])))
    h += "</div><p class=note><span class='chip c-live'>live feed</span> read by itself from its own page &nbsp; <span class='chip c-you'>your figure</span> a figure you set once, used until a bill or a feed replaces it &nbsp; <span class='chip c-wait'>to come</span> not read yet, so not in the net</p>"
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


def home(con):
    return redirect(BASE + "/profit")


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
            return shell("Group", cur(), "/profit", "<section><h2>The figures could not be read just now.</h2><p class=note>Please try again in a minute.</p></section>", 503)
    w.__name__ = "s1741_" + fn.__name__
    return w


def init(app, db_getter, require_fn):
    """Mounted at the end of clinic_money.init (S1741); touches no database."""
    global _db, _require
    _db, _require = db_getter, require_fn
    bp = Blueprint("group_revenue_s1741", __name__)
    for p, fn, isapi, meth in (("", home, False, "GET"), ("/profit", profit_page, False, "GET"), ("/api/profit", api_profit, True, "GET"), ("/api/reread", api_reread, True, "POST")):
        bp.add_url_rule(BASE + p, "s1741_" + fn.__name__, frame(fn, isapi), methods=[meth])
    app.register_blueprint(bp)
    return bp
