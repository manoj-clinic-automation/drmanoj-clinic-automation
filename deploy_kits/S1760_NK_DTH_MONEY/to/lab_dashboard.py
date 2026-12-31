#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_dashboard.py -- S1757_NK_FINANCE_DASHBOARD (NK Pathology, session 829, 30-Dec-2026). His word 30-Dec 23:30 ("Proceed") on the preview, and his 22:28:
"I also need revenue versus expenses, one with current revenue calculation, and one with the collection centres charges included in revenue".

  /finance/lab/month/dashboard?m=YYYY-MM   his login only; the first tab of Monthly accounts, a button on his NK home.

NOTHING IS COUNTED HERE A SECOND TIME. The work done is lab_month.whole, the expenses are group_revenue.lines on expense_month (the lines of Net profit), DTH's payment is
lab_month.dth_paid, what DTH owes lab_month.owed, the patients' balances lab_journey.ledger, the bank lab_month.bank. What is made here: the year's estimate, and it says so.
S1760_NK_DTH_MONEY (31-Dec-2026): his nine columns, month by month with running totals, and their Excel of the whole financial year (/dashboard/year.xlsx); lab_dthmoney makes both.
Reads only; what DTH paid is saved by lab_month.do."""
import datetime as dt
import sqlite3
import sys

from flask import Response

import lab_dthmoney as DM
import lab_journey as J
import lab_month as LM

KIT = "S1760_NK_DTH_MONEY"
AT = "/dashboard"
SWING = 0.20                                                               # the estimate's range: the work still to come may be a fifth less or more
FULL_YEAR = 100                                                            # a month of an earlier year with fewer bills than this was not read whole
esc, inr = LM.esc, LM.inr
mon = lambda m: LM.MON[int(m[5:7]) - 1]                                    # noqa: E731
CSS = ("<style>.hero b{display:block;font-size:34px;line-height:1.15;font-variant-numeric:tabular-nums}.hero.no b{font-size:26px}.g2{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:14px;align-items:start}"
       ".bl{display:grid;grid-template-columns:42px minmax(0,1fr) 84px;gap:8px;align-items:center;font-size:14px}.bl span:last-child{text-align:right;font-variant-numeric:tabular-nums}.ba{display:block;height:14px;border-radius:0 4px 4px 0;background:#0B5F5F}.ba.e{background:#D28E05}.ba.n{background:#A33A1E}"
       ".pr{padding:8px 0;border-top:1px solid #E6EBEB;display:flex;flex-direction:column;gap:4px}.pr .bl{grid-template-columns:minmax(0,1fr) 84px}.lg i{display:inline-block;width:11px;height:11px;border-radius:2px;margin:0 5px 0 0;background:#0B5F5F}.lg i.e{background:#D28E05;margin-left:14px}"
       ".tb{flex-wrap:nowrap;overflow-x:auto;padding-bottom:4px}.tb a{flex:none}.vw{display:grid;grid-template-columns:1fr 1fr;gap:8px}.vw .b{white-space:normal;text-align:center;min-height:50px;padding:6px 8px}</style>")
JS = ("<script>document.addEventListener('click',function(e){var b=e.target.closest('[data-v]');if(!b)return;var v=b.getAttribute('data-v');document.querySelectorAll('[data-v]').forEach(function(x){var o=x===b;x.classList.toggle('g',o);x.setAttribute('aria-pressed',String(o))});"
      "document.querySelectorAll('[data-view]').forEach(function(x){x.hidden=x.getAttribute('data-view')!==v})});</script>")


def soft(what, fn, *a):
    try:
        return fn(*a)
    except Exception as ex:                                                # noqa: BLE001 -- the page says 'could not be read'
        print("lab_dashboard: %s not read: %r" % (what, ex), file=sys.stderr)
        return None


def spending(ms):
    """{month: {lines, exp, wait, reag, other, once, reag_wait}} in rupees, from Net profit's own lines; a month never read is not in it."""
    import expense_feed as F                                               # noqa: PLC0415
    import group_revenue as G                                              # noqa: PLC0415 -- one list of lines for every page
    con = sqlite3.connect("file:%s?mode=ro" % F.DB, uri=True, timeout=20)
    try:
        out = {}
        for m in ms:
            R = F.month_rows(con, m)
            L = G.lines("lab", R)
            if not L:
                continue
            exp = sum(x["p"] for x in L if x["p"] is not None) / 100.0
            reag = sum(x["p"] or 0 for x in L if x["key"] == "reag") / 100.0
            once = sum(r["amount_p"] or 0 for (u, h), r in R.items() if u == "lab" and r["basis"] != "apart" and (h.startswith("bills_") or h in ("misc", "new", "other"))) / 100.0
            wait = [x for x in L if x["p"] is None or x["basis"] == "part"]
            out[m] = dict(lines=L, exp=exp, reag=reag, once=once, other=exp - reag - once, wait=[x["name"].split(":")[0].split(" — ")[0] for x in wait],
                          reag_wait=any(x["key"] == "reag" for x in wait), other_wait=any(x["key"] != "reag" for x in wait))
        return out
    finally:
        con.close()


def final(m, S):
    """The month is over and every expense line of it has its whole figure."""
    return m < J.today()[:7] and m in S and not S[m]["wait"]


def fy_months(y):
    return [LM.step("%04d-04" % y, k) for k in range(12)]


def estimate(c, fy, Y, S):
    """The year to March. The final months stand as they are. The rest: the same months of the last year Labmate has whole, scaled by how this year has gone against it;
    reagents by their share of the work done; the other costs as in the last three final months; nothing for a one-time purchase to come. None while no month is final."""
    y0 = int(fy[:4])
    ms, W, now, day = fy_months(y0), dict((x["m"], x["net"]) for x in Y), J.today()[:7], int(J.today()[8:10])
    done = [m for m in ms if final(m, S) and m in W]
    if not done:
        return None
    B = dict((a, (b or 0, n)) for a, b, n in c.execute("SELECT substr(bill_date,1,7), SUM(net), COUNT(*) FROM bills WHERE cancelled=0 GROUP BY 1"))
    base = next((y for y in range(y0 - 1, 2019, -1) if all(B.get(m, (0, 0))[1] >= FULL_YEAR for m in fy_months(y))), None)
    if base is None:
        return None
    like = dict(zip(ms, (B[m][0] for m in fy_months(base))))
    over = [m for m in ms if m < now and m in W]
    if not sum(like[m] for m in over) or not sum(W[m] for m in done):
        return None
    k = sum(W[m] for m in over) / sum(like[m] for m in over)
    q = sum(S[m]["reag"] for m in done) / sum(W[m] for m in done)
    other = sum(S[m]["other"] for m in done[-3:]) / len(done[-3:])
    rows, room = [], 0.0
    for m in ms:
        if m in done:
            rows.append((m, W[m], S[m]["exp"], True))
            continue
        e = S.get(m) or dict(reag=0.0, once=0.0, other=0.0, reag_wait=True, other_wait=True)
        w, more = W.get(m, 0.0), 0.0
        if m >= now:                                                       # the days still to come of the running month, or a whole month to come
            a, b = (dt.date(int(x[:4]), int(x[5:7]), 1) for x in (m, LM.step(m, 1)))
            n = (b - a).days
            more = like[m] * k * (n - (day if m == now else 0)) / n
        w, room = w + more, room + more
        reag = max(e["reag"], q * w) if m >= now or e["reag_wait"] else e["reag"]
        rest = max(e["other"], other) if m >= now or e["other_wait"] else e["other"]
        rows.append((m, w, reag + rest + e["once"], False))
    net, sw = sum(w - x for _m, w, x, _d in rows), SWING * room * (1 - q)
    return dict(net=net, lo=net - sw, hi=net + sw, done=done, got=sum(w - x for _m, w, x, d in rows if d), rows=rows, base="%d-%02d" % (base, (base + 1) % 100))


def lakh(v):
    return "₹%.1f lakh" % (v / 100000.0)


def links(xs, page_, more=""):
    return " · ".join("<a href='%s%s?m=%s%s'>%s %d</a>" % (LM.BASE, page_, m, more, mon(m)[:3], n) for m, n in xs)


def upi(D, ms):
    """[(month, entered, bank, days compared, days that differ)]: only the days the bank has a figure of."""
    out = []
    for m in ms:
        ds = LM.span(m)
        bk, _lo, hi = LM.bank(ds[0], ds[-1])
        if not hi:
            raise RuntimeError("no bank report at all")
        ds = [d for d in ds if d in bk]
        if ds:
            mine = dict((d, sum(r["u"] for r in D[d]["rows"]) + D[d]["late"][1]) for d in ds)
            out.append((m, sum(mine.values()), sum(bk.get(d, 0) for d in ds), len(ds), sum(1 for d in ds if abs(mine[d] - bk.get(d, 0)) >= 1)))
    return out


def bars(xs):
    """[(label, value)] as bars from one zero; a loss in its own colour."""
    top = max([abs(v) for _l, v in xs] + [1])
    return "".join("<div class=bl><span>%s</span><span><i class='ba%s' style='width:%.1f%%'></i></span><span>%s</span></div>" % (w, " n" if v < 0 else "", 100.0 * abs(v) / top, inr(v)) for w, v in xs)


def versus(Y, S):
    """His two views of revenue against expenses, over the months that are final. The profit is one and the same."""
    X = [x for x in Y if final(x["m"], S)]
    if not X:
        return "<section id=versus><h2>Revenue and expenses</h2><div class=sm>It opens when the first month of the year is final.</div></section>"
    cen = sum(x["chg"]["cen"] for x in X)
    top = max(max(x["net"], S[x["m"]]["exp"]) + x["chg"]["cen"] for x in X) or 1
    h = "<section id=versus><h2>Revenue and expenses, %s</h2><div class='vw np'><button class='b g' data-v=net aria-pressed=true>Centres' charges taken off</button><button class=b data-v=all aria-pressed=false>Centres' charges included</button></div>" % (
        esc(mon(X[0]["m"]) + (" to " + mon(X[-1]["m"]) if len(X) > 1 else "")))
    for key in ("net", "all"):
        on = key == "all"
        F_ = [(x["m"], x["net"] + (x["chg"]["cen"] if on else 0), S[x["m"]]["exp"] + (x["chg"]["cen"] if on else 0)) for x in X]
        rv, ex = sum(r for _m, r, _e in F_), sum(e for _m, _r, e in F_)
        rows = [("", "Revenue, by work done", inr(rv)), ("", "Expenses", inr(ex - (cen if on else 0)))]
        if on:
            rows += [("", "Collection centres' charges", inr(cen)), ("su", "Expenses with the centres' charges", inr(ex))]
        rows += [("to", "Net profit", inr(rv - ex)), ("", "Expenses as a part of revenue", "%d%%" % round(100 * ex / rv) if rv else "—")]
        h += "<div data-view=%s%s>%s" % (key, " hidden" if on else "", LM.two(rows))
        for m, r, e in F_:
            h += "<div class=pr><div><b>%s</b> <span class=sm>profit %s</span></div><div class=bl><i class=ba style='width:%.1f%%'></i><span>%s</span></div><div class=bl><i class='ba e' style='width:%.1f%%'></i><span>%s</span></div></div>" % (
                mon(m), inr(r - e), 100.0 * max(r, 0) / top, inr(r), 100.0 * max(e, 0) / top, inr(e))
        h += "</div>"
    off = [mon(x["m"]) for x in Y if not final(x["m"], S)]
    return h + "<div class='sm lg'><i></i>Revenue <i class=e></i>Expenses</div><div class=sm>The centres' charges are money you pay out, so the second view shows them in the revenue and in the expenses. The profit is the same.%s</div></section>" % (
        " Not in it, because not final: %s." % esc(", ".join(off)) if off else "")


def hero(m, M, Y, S, bad):
    top, e = "<div class=sm>Net profit, %s</div>" % esc(LM.name(m)), S.get(m)
    if e is None:
        return "<section class='hero no z' id=net>%s<b>Not known</b><div class=bad role=status>The expenses %s.</div></section>" % (top, "could not be read just now" if bad else "of this month have not been read yet")
    n = M["net"] - e["exp"]
    if not final(m, S):
        return "<section class='hero no z' id=net>%s<b>Not final</b><div class=bad role=status>%s</div><div class=sm>So far, work done less the expenses that are in: ₹%s. It is not the profit yet.</div></section>" % (
            top, esc("Still to come: %s." % ", ".join(e["wait"]) if e["wait"] else "The month is still running."), inr(n))
    say, p = "Every bill is in.", next((x for x in Y if x["m"] == LM.step(m, -1)), None)
    if p and final(p["m"], S):
        g = n - (p["net"] - S[p["m"]]["exp"])
        say += " ₹%s %s than %s." % (inr(abs(g)), "less" if g < 0 else "more", mon(p["m"]))
    return "<section class='hero z' id=net>%s<b>₹ %s</b><div class=sm>Final. %s</div></section>" % (top, inr(n), say)


def todo(c, fy, ms, Y, S):
    his = soft("DTH's payments", DM.every, c) or {}
    t, none = [], [x for x in ms if x not in his and LM.step(x, 1) < J.today()[:7]]                     # S1760: due once the month after the work is over
    if none:
        t.append(("DTH's payment not entered, for the work of: %s" % ", ".join(mon(x)[:3] for x in none), "<a href='#dthin'>Enter</a>"))
    ask, wait = ([(x["m"], x["chg"][k]) for x in Y if x["chg"][k]] for k in ("ask", "wait"))
    if ask:
        t.append(("Centre charges to type, for tests that go out: %s" % LM.pats(sum(n for _m, n in ask)), links(ask, "/charges")))
    if wait:
        t.append(("Where the sample was collected, to mark: %s" % LM.pats(sum(n for _m, n in wait)), links(wait, "/charge", "&amp;c=*")))
    for x in ms:
        if x in S and S[x]["wait"]:
            t.append(("%s, expenses still to come: %s" % (mon(x), esc(", ".join(S[x]["wait"]))), "<a href='%s?m=%s#expenses'>Open</a>" % (LM.BASE, x)))
    return "<section id=todo><h2>To complete, %s</h2>%s</section>" % (fy, LM.table(["What", ""], [("", list(x)) for x in t]) if t else "<div class=ok>Nothing is left to complete.</div>")


def year(c, fy, Y, S):
    fin = [x for x in Y if final(x["m"], S)]
    h = "<div class=g2><section id=trend><h2>Net profit, month by month</h2>%s<div class=sm>%s%s</div></section>" % (
        bars([(mon(x["m"])[:3], x["net"] - S[x["m"]]["exp"]) for x in fin]) or "<div class=sm>No month of the year is final yet.</div>",
        "".join("%s has ₹%s of one-time purchases. " % (mon(x["m"]), inr(S[x["m"]]["once"])) for x in fin if S[x["m"]]["once"] >= 20000),
        "".join("%s is not final. " % mon(x["m"]) for x in Y if x not in fin))
    Q = soft("the estimate", estimate, c, fy, Y, S)
    h += "<section id=year><h2>The year %s, April to March</h2>" % fy
    if not Q:
        return h + "<div class=sm>The estimate opens when a month of the year is final.</div></section></div>"
    whole = len(Q["done"]) == 12
    h += LM.two([("to" if whole else "", "Net profit of the final months, %d of 12" % len(Q["done"]), inr(Q["got"]))] + ([] if whole else [("to", "Likely for the full year, an estimate", "about " + lakh(Q["net"]))]))
    if not whole:
        h += "<div class=sm id=est>Likely between %s and %s. It is worked out afresh at every opening: the months to come follow the same months of %s, scaled to this year's work; reagents at this year's share; the other costs as in the last three final months. A one-time purchase still to come is not counted.</div>" % (
            lakh(Q["lo"]), lakh(Q["hi"]), Q["base"])
    return h + "</section></div>"


def split(m, M, S):
    e, w = S.get(m), esc(mon(m))
    h = "<div class=g2><section id=from><h2>Where the work came from, %s</h2>%s</section>" % (w, LM.two([
        ("", "My patients", inr(M["mine"]["net"])), ("", "Other lab patients, less collection charges", inr(M["lab_after"] - M["mine"]["net"])), ("", "DTH, our share", inr(M["dth_net"])), ("", "Sugar tests", inr(M["sugar_net"])), ("to", "Work done", inr(M["net"]))]))
    if e:
        fig = lambda x: "<span class=bad>to come</span>" if x["p"] is None else inr(x["p"] / 100.0) + (" <span class=bad>incomplete</span>" if x["basis"] == "part" else "<div class=sm>your set figure</div>" if x["basis"] == "std" else "")                              # noqa: E731
        h += "<section id=spent><h2>Where the money went, %s</h2>%s</section>" % (w, LM.two([("", esc(x["name"]), fig(x)) for x in e["lines"] if x["p"] or x["p"] is None or x["basis"] == "part"]
                                                                                           + [("to", "Expenses" + ("" if final(m, S) else ", so far"), inr(e["exp"]))]))
    return h + "</div>"


def money(c, ms, Y):
    no = "<span class=bad>could not be read</span>"
    O, L, fnow = soft("DTH's list", LM.owed, c), soft("the balances", J.ledger, c), LM.fy_of(J.today()[:7])
    f = lambda ys: [sum(z[i] for y in ys for x in O[y].values() for z in x.values()) for i in (0, 2)]                                   # noqa: E731
    if O is None:
        rows = [("", "What DTH owes", no)]
    else:
        a, b = f([y for y in O if y == fnow]), f([y for y in O if y != fnow])
        rows = [("", "<a href='%s/due'>DTH</a>: Ayushman and TPA cases of %s not marked as paid, %s cases, our share" % (LM.BASE, fnow, inr(a[0])), inr(a[1])), ("", "DTH: older years, %s cases, our share" % inr(b[0]), inr(b[1]))]
    rows.append(("", "<a href='/finance/lab/b/balances'>Patients' balances</a>%s" % (", last %s days, %s" % (L["days"], LM.pats(L["n"])) if L else ""), inr(L["total"]) if L else no))
    got = c.execute("SELECT COUNT(*), SUM(cash) FROM lab_centre_pay WHERE month>=? AND month<=?", (ms[0], ms[-1])).fetchone() if J.has(c, "lab_centre_pay") else (0, 0)
    rows += [("su", "To pay: collection centres' charges, %s to %s" % (mon(ms[0]), mon(ms[-1])), inr(sum(x["chg"]["cen"] for x in Y))), ("", "Of it, entered as paid", inr(got[1]) if got[0] else "<span class=bad>not recorded</span>")]
    return "<section id=owed><h2>To come and to pay, as of today</h2>%s</section>" % LM.two(rows)


def beside(D, ms):
    U = soft("the bank", upi, D, ms)
    h = "<section id=upi><h2>UPI entered, beside the bank's figure</h2>"
    if not U:
        return h + ("<div class=bad>The bank's reports could not be read just now.</div>" if U is None else "<div class=sm>The bank's reports do not reach these months.</div>") + "</section>"
    w = lambda x: "<span class=ok>same</span>" if abs(x) < 1 else "<span class=bad>%s %s in bank</span>" % (inr(abs(x)), "more" if x > 0 else "less")                                               # noqa: E731
    far = "<div class=sm>%d of %d days differ</div>"
    s = lambda i: sum(x[i] for x in U)                                     # noqa: E731
    return h + LM.table(["Month", ">Entered ₹", ">Bank ₹", "Difference"], [("", ["<a href='%s/work?m=%s'>%s</a>" % (LM.BASE, x, mon(x)), inr(a), inr(b), w(b - a) + far % (k, n)]) for x, a, b, n, k in U]
                        + [("to", ["All", inr(s(1)), inr(s(2)), w(s(2) - s(1)) + far % (s(4), s(3))])]) + (
        "<div class=sm>Only the days the bank has a figure of: its daily report, or the account statement where there is none. The bank's figure is the one used on these pages. Tap a month to see its days. A UPI payment entered as cash, or on another day, shows as a difference.</div></section>")


def page(c, u):
    m = LM.month_arg()
    fy = LM.fy_of(m)
    ms = LM.months(fy)
    want = [d for x in ms for d in LM.span(x)]
    D, left = LM.days(c, want)
    if left:
        return LM.reading(AT, left, len(want), m)
    Y = [LM.whole(c, D, x) for x in ms]
    M, S = next(x for x in Y if x["m"] == m), soft("the expenses", spending, ms)
    bad, S = S is None, S or {}
    e, fin, P = S.get(m), final(m, S), soft("DTH's payment", LM.dth_paid, c, m)
    h = CSS + LM.head("Dashboard", m, AT) + "<form class='f np' method=get><select name=m aria-label=Month onchange='this.form.submit()'>%s</select><noscript><button class=b>Open</button></noscript></form>" % "".join(
        "<option value=%s%s>%s</option>" % (x, " selected" if x == m else "", LM.name(x)) for x in reversed(LM.months()))
    h += hero(m, M, Y, S, bad)
    paid = ("", inr(P["credited"]), "for %s's work, TDS %s; not part of the work done" % (mon(LM.step(m, -1)), inr(P["tds"])) if P.get("his") else "into the bank, not part of the work done") if P and P["n"] else ("y", "", "a statement is entered, not closed" if P and P["open"] else "statement awaited" if P else "could not be read")
    h += "<div class=ti>%s</div>" % "".join("<div class='%s'><span>%s</span><b>%s</b><span>%s</span></div>" % x for x in [("k", "Work done", "₹ " + inr(M["net"]), "centres' share taken off")] + (
        [("", "Expenses" + ("" if fin else ", so far"), "₹ " + inr(e["exp"]), "%d%% of the work done" % round(100 * e["exp"] / M["net"]) if fin and M["net"] else "not complete")] if e else []) + [
        ("", "Cash and UPI from patients", "₹ " + inr(M["cash"] + M["upi"]), "cash %s, UPI %s %s" % (inr(M["cash"]), inr(M["upi"]), "by the bank" if M["upi_bk"] else "as entered")), (paid[0], "Paid by DTH in the month", "₹ " + paid[1] if paid[1] else "Not entered" if P else "Not read", paid[2])])
    nine = soft("the nine columns", lambda: DM.section(LM, DM.rows(c, Y, S, J.today()), fy, m, J.today()))
    h += nine or "<section id=nine><h2>Month by month, %s</h2><div class=bad>This table could not be made just now.</div></section>" % fy
    h += todo(c, fy, ms, Y, S) + year(c, fy, Y, S) + versus(Y, S) + split(m, M, S) + money(c, ms, Y) + beside(D, ms)
    return LM.shell("Dashboard", AT, h + JS, m)


def nine_x(c, u):
    """The nine columns of the whole financial year, made from the live figures at that moment."""
    fy = LM.fy_of(LM.month_arg())
    ms = LM.months(fy)
    want = [d for x in ms for d in LM.span(x)]
    D, left = LM.days(c, want)
    if left:
        return LM.reading(AT, left, len(want), LM.month_arg())
    R = DM.rows(c, [LM.whole(c, D, x) for x in ms], soft("the expenses", spending, ms), J.today())
    return Response(DM.xlsx(LM, R, fy, J.stamp()), mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Cache-Control": "no-store", "Content-Disposition": "attachment; filename=NK_Pathology_%s.xlsx" % fy})


def attach(bp):
    bp.add_url_rule(LM.BASE + AT + "/year.xlsx", "s1760_nine_x", LM.frame(nine_x, True))
    bp.add_url_rule(LM.BASE + AT, "s1757_dashboard", LM.frame(page, True))
