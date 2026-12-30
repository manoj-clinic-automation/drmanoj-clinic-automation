#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""clinic_revenue.py -- S1712_CLINIC_REVENUE_PAGE (the parent, session 812, 29-Dec-2026; his 'build' 15:24 on mock-up 5HewTiyMALwEjwBWGbWweh).
THE CLINIC'S REVENUE, from 1-Apr-2026, in NK Pathology's shape; his login only (the console's gate: checker of 'packs').

  /finance/clinic/revenue            My revenue of a month: net revenue, consultations, X-ray, procedures; money in by head and payment mode;
                                     against the month before; physiotherapy kept apart (Bhati's, not the clinic's income)
  /finance/clinic/revenue/year       the financial year, a line a month (days, days off, patients, the three heads, revenue, per day, against the month before)
  /finance/clinic/revenue/work       the month's work, day by day: Sundays, his days off, a shift off (morning or evening), a working day with no report
  /finance/clinic/revenue/settings   what the figures are and what runs by itself (read-only)
  /finance/clinic/revenue/api        the month as data (?m=YYYY-MM)

ONE NUMBER EVERYWHERE: from 15-Jun-2026 every day is finance.db's clinic_day_revenue (Docterz's day report, read each night by docterz_ingest) and its
lines (clinic_day_line) -- the table the console's month view (month_read.revenue) and the accountant's pack read. 1-Apr..14-Jun and 17-Jun (a day the
server never got) are clinic_rev_old.json beside this file: DAY TOTALS ONLY, made once on his PC from his Docterz export (X-ray = Laboratory + Radiology,
net of discount; revenue = Bill Amount) -- no patient, number or ID. A day both hold: the server's wins (16-Jun: the export shows Rs 1,300 more X-ray).
Days off: clinic_off_day (his word 'not sitting', marked by the chat). A shift off: a working day with patients in one shift and none in the other.
Read-only: nothing here writes a table."""
import datetime as dt
import html
import json
import os
import sys

from flask import Blueprint, Response, jsonify, request

KIT = "S1713_REVENUE_TODAY_AND_LINK"                                   # S1712_CLINIC_REVENUE_PAGE, then S1713 (today not judged a shift off)
BASE = "/finance/clinic/revenue"
START = "2026-04"
SERVER_FROM = "2026-06-15"
HERE = os.path.dirname(os.path.abspath(__file__))
OLD = os.path.join(HERE, "clinic_rev_old.json")
MON = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
FULL = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
WD = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
HEADS = (("cons", "Consultations"), ("x", "X-ray"), ("proc", "Procedures"))
MODES = ("cash", "online", "card", "split", "other")
_db = _require = None
_old = {"mt": None, "days": {}}


# ---------------------------------------------------------------- small helpers
def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def today():
    return (dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)).date()


def inr(p):
    """paise -> 1,23,456 (rupees, Indian grouping)."""
    v = int(round((p or 0) / 100.0))
    s, neg = str(abs(v)), v < 0
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return ("−" if neg else "") + s


def mname(m):
    return "%s %s" % (FULL[int(m[5:7]) - 1], m[:4])


def step(m, k):
    y, mo = int(m[:4]), int(m[5:7]) - 1 + k
    return "%04d-%02d" % (y + mo // 12, mo % 12 + 1)


def mdays(m):
    d = dt.date(int(m[:4]), int(m[5:7]), 1)
    out = []
    while d.month == int(m[5:7]):
        out.append(d)
        d += dt.timedelta(days=1)
    return out


def month_arg():
    m = (request.args.get("m") or "")[:7]
    cur = today().isoformat()[:7]
    try:
        dt.date(int(m[:4]), int(m[5:7]), 1)
    except (ValueError, IndexError):
        m = cur
    return min(max(m, START), cur)


def mode_of(s):
    s = (s or "").strip().lower()
    if s.startswith("cash"):
        return "cash"
    if s.startswith("online"):
        return "online"
    if "card" in s:
        return "card"
    if s.startswith("split"):
        return "split"
    return "other"


def _has(con, t):
    return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone() is not None


# ---------------------------------------------------------------- the days
def zero():
    return dict(cons_n=0, cons=0, x_n=0, x=0, proc_n=0, proc=0, other=0, total=0, morning=0, evening=0, free=0,
                modes={h: dict.fromkeys(MODES, 0) for h in ("cons", "x", "proc", "other")}, note="", src="")


def old_days():
    """clinic_rev_old.json, read once (again if the file changes); rupees -> paise."""
    try:
        mt = os.path.getmtime(OLD)
    except OSError:
        return {}
    if _old["mt"] != mt:
        with open(OLD, encoding="utf-8") as fh:
            raw = json.load(fh).get("days") or {}
        out = {}
        for d, x in raw.items():
            r = zero()
            for k in ("cons", "x", "proc", "other", "total"):
                r[k] = int(x.get(k) or 0) * 100
            for k in ("cons_n", "x_n", "proc_n", "morning", "evening", "free"):
                r[k] = int(x.get(k) or 0)
            for h, mm in (x.get("modes") or {}).items():
                if h in r["modes"]:
                    for k, v in mm.items():
                        if k in MODES:
                            r["modes"][h][k] = int(v or 0) * 100
            r["src"] = "export"
            out[d] = r
        _old.update(mt=mt, days=out)
    return _old["days"]


def server_days(con, d0, d1):
    out = {}
    if not _has(con, "clinic_day_revenue"):
        return out
    for row in con.execute("SELECT business_date, cons_count, cons_amount_p, xray_count, xray_amount_p, proc_count, proc_amount_p, total_amount_p, "
                           "morning, evening, free_revisits, variance_note FROM clinic_day_revenue WHERE business_date BETWEEN ? AND ?", (d0, d1)).fetchall():
        r = zero()
        r.update(cons_n=int(row[1] or 0), cons=int(row[2] or 0), x_n=int(row[3] or 0), x=int(row[4] or 0), proc_n=int(row[5] or 0), proc=int(row[6] or 0),
                 total=int(row[7] or 0), morning=int(row[8] or 0), evening=int(row[9] or 0), free=int(row[10] or 0), note=(row[11] or "").strip(), src="server")
        r["other"] = r["total"] - r["cons"] - r["x"] - r["proc"]
        out[row[0]] = r
    if out and _has(con, "clinic_day_line"):
        sec = {"consult": "cons", "xray": "x", "proc": "proc"}
        for d, s, mo, amt in con.execute("SELECT business_date, section, mode, SUM(amount_p) FROM clinic_day_line WHERE business_date BETWEEN ? AND ? "
                                         "AND amount_p > 0 GROUP BY 1, 2, 3", (d0, d1)).fetchall():
            if d in out and s in sec:
                out[d]["modes"][sec[s]][mode_of(mo)] += int(amt or 0)
        for r in out.values():                                     # money the lines do not carry stands as 'other' of its head
            for h in ("cons", "x", "proc"):
                left = r[h] - sum(r["modes"][h].values())
                if left > 0:
                    r["modes"][h]["other"] += left
            if r["other"] > 0:
                r["modes"]["other"]["other"] += r["other"]
    return out


def off_days(con, d0, d1):
    if not _has(con, "clinic_off_day"):
        return {}
    return {r[0]: (r[1] or "") for r in con.execute("SELECT day, note FROM clinic_off_day WHERE day BETWEEN ? AND ?", (d0, d1)).fetchall()}


def balances(con, d0, d1):
    """S1732 (D1760): old balances paid in these days, and what is still owed -- slip_balance's own readers. ([], 0) without it."""
    try:
        import slip_balance                                               # noqa: PLC0415
        return slip_balance.received(con, d0, d1), slip_balance.owed(con)["p"]
    except Exception:                                                     # noqa: BLE001
        return [], 0


def month(con, m):
    """Every day of the month: its kind and its figures, and the month's sums."""
    ds = mdays(m)
    d0, d1, t = ds[0].isoformat(), ds[-1].isoformat(), today()
    sv, od, off = server_days(con, d0, d1), old_days(), off_days(con, d0, d1)
    got, owed = balances(con, d0, d1)                                     # S1732: counted on the day the money came, under its head
    rows, tot = [], zero()
    for b in got:
        h, mo = ("x" if b["kind"] == "xray" else "proc"), ("cash" if b["mode"] == "cash" else "online")
        for t_ in ([sv[b["day"]]] if b["day"] in sv else [tot]):             # a day whose report is not in yet: the month's sum alone
            t_[h] += b["amount_p"]
            t_["total"] += b["amount_p"]
            t_["modes"][h][mo] += b["amount_p"]
    for d in ds:
        k = d.isoformat()
        r = sv.get(k) or (od.get(k) if (k < SERVER_FROM or k not in sv) else None)
        sun = d.weekday() == 6
        if r:
            kind = "in"
            if not sun and d < t and (r["morning"] + r["evening"]) > 0 and (r["morning"] == 0 or r["evening"] == 0):   # S1713: today is never judged (its evening is still to come)
                kind = "eve_off" if r["evening"] == 0 else "morn_off"
        elif d > t:
            kind = "later"
        elif d == t:
            kind = "today"
        elif sun:
            kind = "sunday"
        elif k in off:
            kind = "off"
        elif k < SERVER_FROM:
            kind = "none"
        else:
            kind = "missing"
        if kind == "later":
            continue
        rows.append(dict(day=k, d=d, kind=kind, sun=sun, r=r, offnote=off.get(k, "")))
        if r:
            for f in ("cons_n", "cons", "x_n", "x", "proc_n", "proc", "other", "total", "morning", "evening", "free"):
                tot[f] += r[f]
            for h in r["modes"]:
                for mo in MODES:
                    tot["modes"][h][mo] += r["modes"][h][mo]
    n_in = sum(1 for x in rows if x["r"])
    return dict(bal=sum(b["amount_p"] for b in got), owed=owed, m=m, rows=rows, tot=tot, days_in=n_in, sun_in=sum(1 for x in rows if x["r"] and x["sun"]),
                off=[x for x in rows if x["kind"] == "off"], shift_off=[x for x in rows if x["kind"] in ("eve_off", "morn_off")],
                missing=[x for x in rows if x["kind"] == "missing"], check=[x for x in rows if x["r"] and x["r"]["note"]],
                sundays=[x for x in rows if x["sun"]], export=any(x["r"] and x["r"]["src"] == "export" for x in rows),
                upto=rows[-1]["day"] if rows else d0)


def physio(con, m):
    if not _has(con, "clinic_physio_day"):
        return None
    ds = mdays(m)
    r = con.execute("SELECT COUNT(*), COALESCE(SUM(cash_p),0), COALESCE(SUM(upi_p),0) FROM clinic_physio_day WHERE business_date BETWEEN ? AND ?",
                    (ds[0].isoformat(), ds[-1].isoformat())).fetchone()
    return dict(days=int(r[0] or 0), total=int(r[1] or 0) + int(r[2] or 0))


# ---------------------------------------------------------------- the look (NK's, one laptop screen)
CSS = ("*{box-sizing:border-box}body{margin:0;background:#F3F5F5;color:#1E2A2A;font-family:Inter,system-ui,sans-serif;font-size:15px}a{color:#0B5F5F}"
       "main{max-width:1180px;margin:0 auto;padding:12px 14px 40px;display:flex;flex-direction:column;gap:12px}"
       ".hd{background:#0B5F5F;color:#fff;min-height:48px;padding:0 10px;display:flex;align-items:center;gap:8px}.hd a{color:#fff;text-decoration:none;font-weight:700;font-size:22px;min-width:40px;min-height:44px;display:flex;align-items:center;justify-content:center}.hd b{font-size:18px}"
       ".tb{display:flex;gap:6px;flex-wrap:wrap}.tb a,.b{display:inline-flex;align-items:center;justify-content:center;min-height:40px;padding:0 14px;border-radius:9px;border:1px solid #B9C7C7;background:#fff;color:#0B5F5F;text-decoration:none;font:inherit;font-size:14px;font-weight:600;white-space:nowrap;cursor:pointer}"
       ".tb a.on{background:#0B5F5F;color:#fff;border-color:#0B5F5F}.tp{display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between}.tp div{display:flex;gap:6px;flex-wrap:wrap}h1{margin:0;font-size:24px}h2{margin:0;font-size:17px}"
       ".sm{font-size:13px;color:#3F5153}.ti{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}.ti div{background:#fff;border:1px solid #D5DEDE;border-radius:12px;padding:12px 14px;display:flex;flex-direction:column;gap:2px}"
       ".ti div span{font-size:13px;color:#3F5153}.ti div b{font-size:26px}.ti div.g{background:#0B5F5F;color:#fff;border-color:#0B5F5F}.ti div.g span{color:#E6F2F2}"
       ".row{display:flex;flex-wrap:wrap;gap:12px;align-items:flex-start}.row>section{display:flex;flex-direction:column;gap:6px;min-width:0}.wd{flex:999 1 560px}.nr{flex:1 1 380px}"
       ".w{overflow-x:auto}.t{width:100%;border-collapse:separate;border-spacing:0;overflow:clip;border:1px solid #D5DEDE;border-radius:10px;background:#fff;font-size:14px}"
       ".t th,.t td{padding:7px 10px;border-bottom:1px solid #E4EAEA;text-align:left}.t thead th{background:#EAF1F1;font-size:12px;color:#3D4E4E;font-weight:600}.t .r{text-align:right}"
       ".t tbody th{font-weight:400}.t tfoot td,.t tfoot th{border-bottom:0;background:#F5F9F9;font-weight:700}.t.k th,.t.k td{padding:5px 8px;font-size:13px}"
       ".box{background:#fff;border:1px solid #D5DEDE;border-radius:10px;padding:10px 12px;font-size:14px;display:flex;flex-direction:column;gap:6px}.box div{display:flex;justify-content:space-between;gap:8px}"
       ".ch{display:flex;flex-wrap:wrap;gap:8px;font-size:13px}.ch span{border-radius:999px;padding:5px 12px;font-weight:600}"
       ".cg{background:#E3F1EA;color:#0B5B33}.cb{background:#E4ECF7;color:#1F3F73}.cs{background:#EEF1F1;color:#3F5153}.cr{background:#FBE7DF;color:#8A2E0C}.ca{background:#FDF1D6;color:#6E4B00}"
       ".tg{border-radius:6px;padding:1px 6px;font-size:12px;font-weight:600;margin-left:4px}.up{color:#0B6B3A}.dn{color:#A3401A}"
       ".st{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.st section{background:#fff;border:1px solid #D5DEDE;border-radius:12px;padding:14px 16px;display:flex;flex-direction:column;gap:10px}"
       ".st section div{display:flex;justify-content:space-between;gap:10px}"
       "@media (max-width:760px){.ti,.st{grid-template-columns:repeat(2,minmax(0,1fr))}}@media print{.hd,.tb,.b{display:none}body{background:#fff}}")
TABS = (("", "My revenue"), ("/year", "The year"), ("/work", "The month's work"), ("/settings", "Settings"))


def shell(title, at, body, code=200):
    tb = "".join("<a href='%s%s'%s>%s</a>" % (BASE, p, " class=on" if p == at else "", esc(t)) for p, t in TABS)
    h = ("<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>%s — Clinic</title><style>%s</style></head>"
         "<body><div class=hd><a href='/finance/console' aria-label=Back>‹</a><b>Clinic accounts</b></div><main><nav class=tb>%s</nav>%s</main></body></html>") % (esc(title), CSS, tb, body)
    return Response(h, status=code, mimetype="text/html", headers={"Cache-Control": "no-store"})


def head(title, m, at, upto=None):
    a, b, cur = step(m, -1), step(m, 1), today().isoformat()[:7]
    nav = "".join("<a class=b href='%s%s?m=%s'>%s</a>" % (BASE, at, x, w) for x, w, ok in ((a, "‹ " + FULL[int(a[5:7]) - 1], a >= START), (b, FULL[int(b[5:7]) - 1] + " ›", b <= cur)) if ok)
    more = (" <span class=sm style='font-weight:400'>to %d %s</span>" % (int(upto[8:10]), MON[int(upto[5:7]) - 1])) if (upto and m == cur) else ""
    return "<div class=tp><h1>%s · %s%s</h1><div>%s<button class=b onclick='window.print()'>Print</button></div></div>" % (esc(title), esc(mname(m)), more, nav)


def table(hd, rows, foot=None, cls=""):
    """hd: names, a leading '>' = a figure's column (with an optional width after '|'). rows: (class, [cells]) -- the first cell a row header."""
    cols = []
    for x in hd:
        n, _s, w = x.partition("|")
        cols.append((n.lstrip(">"), n.startswith(">"), w))
    th = "".join("<th scope=col%s%s>%s</th>" % (" class=r" if r else "", (" style='width:%s'" % w) if w else "", esc(n)) for n, r, w in cols)

    def tr(k, cs, tag="td"):
        out = []
        for i, (c, (_n, r, _w)) in enumerate(zip(cs, cols)):
            t = "th scope=row" if i == 0 else tag
            out.append("<%s%s%s>%s</%s>" % (t, " class=r" if r else "", (" style='%s'" % k) if k else "", c, t.split()[0]))
        return "<tr>%s</tr>" % "".join(out)
    tf = ("<tfoot>%s</tfoot>" % tr("", foot)) if foot else ""
    return "<div class=w><table class='t %s'><thead><tr>%s</tr></thead><tbody>%s</tbody>%s</table></div>" % (cls, th, "".join(tr(k, cs) for k, cs in rows), tf)


def tile(cls, label, val, sub):
    return "<div class='%s'><span>%s</span><b>%s</b><span>%s</span></div>" % (cls, esc(label), val, esc(sub))


def plural(n, one, many=None):
    return "%d %s" % (n, one if n == 1 else (many or one + "s"))


def dlabel(d):
    return "%s %d" % (WD[d.weekday()], d.day)


def dlist(xs):
    return ", ".join("%s %d-%s" % (WD[x["d"].weekday()], x["d"].day, MON[x["d"].month - 1]) for x in xs)


# ---------------------------------------------------------------- the pages
def revenue_page(con):
    m = month_arg()
    M, P = month(con, m), month(con, step(m, -1)) if step(m, -1) >= START else None
    t = M["tot"]
    sub1 = plural(M["days_in"], "day") + " in"
    if M["off"]:
        sub1 += " · %s off (%s)" % (plural(len(M["off"]), "day"), ", ".join("%d-%s" % (x["d"].day, MON[x["d"].month - 1]) for x in M["off"]))
    if M["missing"]:
        sub1 += " · %d not in" % len(M["missing"])
    h = head("My revenue", m, "", M["upto"])
    h += "<div class=ti>%s%s%s%s</div>" % (
        tile("g", "Net revenue of the clinic", "₹ " + inr(t["total"]), sub1),
        tile("", "Consultations", "₹ " + inr(t["cons"]), "%d paid · %s" % (t["cons_n"], plural(t["free"], "free follow-up"))),
        tile("", "X-ray", "₹ " + inr(t["x"]), plural(t["x_n"], "patient")),
        tile("", "Procedures", "₹ " + inr(t["proc"]), plural(t["proc_n"], "procedure")))
    mt = {mo: sum(t["modes"][hd][mo] for hd in t["modes"]) for mo in MODES}
    show_other = mt["other"] > 0
    hd = ["Head|25%", ">Cash ₹|14%", ">Online ₹|14%", ">Card ₹|12%", ">Split ₹|12%"] + ([">Not marked ₹|11%"] if show_other else []) + [">Total ₹|14%"]
    rows = []
    for k, lab in HEADS:
        mm = t["modes"][k]
        rows.append(("", ["<b>%s · %d</b>" % (lab, t[k + "_n"])] + [inr(mm[mo]) for mo in MODES[:4]] + ([inr(mm["other"])] if show_other else []) + ["<b>%s</b>" % inr(t[k])]))
    if t["other"]:
        mm = t["modes"]["other"]
        rows.append(("", ["Other heads"] + [inr(mm[mo]) for mo in MODES[:4]] + ([inr(mm["other"])] if show_other else []) + ["<b>%s</b>" % inr(t["other"])]))
    if M["bal"]:                                                          # S1732 (board 4C)
        rows.append(("color:#1f6b3a", ["of which balances received (not in Docterz)"] + [""] * (4 + (1 if show_other else 0)) + [inr(M["bal"])]))
    if M["owed"] and m == today().isoformat()[:7]:
        rows.append(("color:#9c2a20", ["<a href='/finance/slips/desk?bal=1' style='color:#9c2a20'>still owed</a> (open balances, not counted)"] + [""] * (4 + (1 if show_other else 0)) + [inr(M["owed"])]))
    foot = ["Clinic total"] + [inr(mt[mo]) for mo in MODES[:4]] + ([inr(mt["other"])] if show_other else []) + [inr(t["total"])]
    cash = mt["cash"]
    pct = int(round(100.0 * cash / t["total"])) if t["total"] else 0
    src = "Docterz day reports: the same figures as the pack and your console." if not M["export"] else "Read from your Docterz export for the days before 15 June; Docterz day reports after."
    if M["bal"]:
        src += " The balances received are counted here on the day they came; the accountant's pack holds Docterz's figures only."
    left = "<section class=wd><h2>1 · Money in, by head and payment mode</h2>%s<p class=sm style='margin:0'>Cash %d %% · bank %d %%. %s</p></section>" % (table(hd, rows, foot), pct, 100 - pct, src)
    right = "<section class=nr><h2>2 · Against %s</h2>" % esc(FULL[int(step(m, -1)[5:7]) - 1])
    if P:
        pt = P["tot"]
        pd = lambda X: (X["tot"]["total"] // X["days_in"]) if X["days_in"] else 0    # noqa: E731
        right += table(["So far|46%", ">%s|27%%" % MON[int(m[5:7]) - 1], ">%s|27%%" % MON[int(step(m, -1)[5:7]) - 1]], [
            ("", ["Revenue per day ₹", inr(pd(M)), inr(pd(P))]),
            ("", ["Patients seen", str(t["morning"] + t["evening"]), str(pt["morning"] + pt["evening"])]),
            ("", ["Morning · evening", "%d · %d" % (t["morning"], t["evening"]), "%d · %d" % (pt["morning"], pt["evening"])]),
            ("", ["Days in", str(M["days_in"]), str(P["days_in"])])])
    else:
        right += "<div class=sm>No month before April 2026 here.</div>"
    ph = physio(con, m)
    right += "<h2 style='margin-top:4px'>3 · Kept apart, not in the total</h2><div class=box>"
    right += "<div><span>Physiotherapy (Bhati's)%s</span><b>%s</b></div>" % ((" · " + plural(ph["days"], "day")) if ph else "", ("₹ " + inr(ph["total"])) if ph else "not read")
    right += "<div class=sm><span>Wallet / advance</span><span>not read yet</span></div><div class=sm><span>Bills still pending</span><span>not read yet</span></div></div></section>"
    h += "<div class=row>%s%s</div>" % (left, right)
    return shell("My revenue", "", h)


def fy_months(m):
    y = int(m[:4]) if int(m[5:7]) >= 4 else int(m[:4]) - 1
    cur = today().isoformat()[:7]
    out, x = [], "%04d-04" % y
    while x <= min("%04d-03" % (y + 1), cur):
        if x >= START:
            out.append(x)
        x = step(x, 1)
    return y, out


def year_page(con):
    m = month_arg()
    y, ms = fy_months(m)
    rows, T, prev, days, offs, pts = [], zero(), None, 0, 0, 0
    best = None
    for x in ms:
        M = month(con, x)
        t = M["tot"]
        for f in ("cons", "x", "proc", "other", "total"):
            T[f] += t[f]
        p = t["morning"] + t["evening"]
        days, offs, pts = days + M["days_in"], offs + len(M["off"]), pts + p
        vs = ""
        if prev and prev["total"]:
            ch = 100.0 * (t["total"] - prev["total"]) / prev["total"]
            vs = "<span class=%s>%+.1f %%</span>" % ("up" if ch >= 0 else "dn", ch)
        cur = x == today().isoformat()[:7]
        lab = esc(FULL[int(x[5:7]) - 1]) + ((" <span class=sm>to %d</span>" % int(M["upto"][8:10])) if cur else "")
        dcell = str(M["days_in"]) + ((" <span class=sm style='color:#1F3F73'>· %d off</span>" % len(M["off"])) if M["off"] else "")
        rows.append(("", ["<a href='%s?m=%s'>%s</a>" % (BASE, x, lab), dcell, str(p), inr(t["cons"]), inr(t["x"]), inr(t["proc"]), "<b>%s</b>" % inr(t["total"]),
                          inr(t["total"] // M["days_in"]) if M["days_in"] else "—", vs or "—"]))
        if not cur and (best is None or t["total"] > best[1]):
            best = (x, t["total"])
        prev = t
    n = len(ms)
    h = "<div class=tp><h1>The year · FY %d-%02d <span class=sm style='font-weight:400'>April to %s</span></h1><div><button class=b onclick='window.print()'>Print</button></div></div>" % (
        y, (y + 1) % 100, esc(mname(ms[-1]) if ms else ""))
    h += "<div class=ti>%s%s%s%s</div>" % (
        tile("g", "Revenue so far this year", "₹ " + inr(T["total"]), "%s · %s" % (plural(n, "month"), plural(days, "day"))),
        tile("", "Average month", "₹ " + inr(T["total"] // n if n else 0), ("best: %s ₹ %s" % (FULL[int(best[0][5:7]) - 1], inr(best[1]))) if best else ""),
        tile("", "Average day", "₹ " + inr(T["total"] // days if days else 0), plural(offs, "day") + " off this year"),
        tile("", "Patients seen", "{:,}".format(pts), ("₹ %s a patient" % inr(T["total"] // pts)) if pts else ""))
    foot = ["FY so far", str(days), "{:,}".format(pts), inr(T["cons"]), inr(T["x"]), inr(T["proc"]), inr(T["total"]), inr(T["total"] // days) if days else "—", "<br>"]
    h += table(["Month|12%", ">Days|9%", ">Patients|9%", ">Consultations ₹|14%", ">X-ray ₹|12%", ">Procedures ₹|12%", ">Revenue ₹|13%", ">Per day ₹|9%", ">vs month before|10%"], rows, foot)
    note = "Days = days with patients; 'off' = your days off (Sundays are not counted). April to 14 June and 17 June are read from your Docterz export; from 15 June, Docterz's day reports."
    if T["other"]:
        note += " The revenue also holds ₹ %s of Docterz's other heads." % inr(T["other"])
    h += "<p class=sm style='margin:0'>%s</p>" % note
    return shell("The year", "/year", h)


def work_page(con):
    m = month_arg()
    M = month(con, m)
    h = head("The month's work", m, "/work")
    ch = ["<span class=cg>%s in</span>" % plural(M["days_in"], "day")]
    if M["off"]:
        ch.append("<span class=cb>Your day%s off: %s</span>" % ("" if len(M["off"]) == 1 else "s", dlist(M["off"])))
    for x in M["shift_off"]:
        ch.append("<span class=cb>Shift off: %s %s</span>" % (dlabel(x["d"]), "evening" if x["kind"] == "eve_off" else "morning"))
    if M["sundays"]:
        ch.append("<span class=cs>Sundays: %s</span>" % ", ".join(str(x["d"].day) for x in M["sundays"]))
    if M["missing"]:
        ch.append("<span class=cr>%d not in: %s</span>" % (len(M["missing"]), dlist(M["missing"])))
    if M["check"]:
        ch.append("<span class=ca>%d to check: %s</span>" % (len(M["check"]), dlist(M["check"])))
    ch.append("<span class=sm style='font-weight:400;padding:5px 4px'>Patients = total (morning·evening)</span>")
    h += "<div class=ch>%s</div>" % "".join(ch)
    hd = ["Day|20%", ">Patients|18%", ">Paid|11%", ">Free|10%", ">X-ray|10%", ">Proc.|10%", ">Revenue ₹|21%"]
    ST = {"sunday": "background:#EEF1F1;color:#3F5153", "off": "background:#E4ECF7;color:#1F3F73", "missing": "background:#FBE7DF;color:#8A2E0C",
          "none": "background:#F7F9F9;color:#3F5153", "today": "background:#F7F9F9;color:#3F5153"}
    SAY = {"sunday": ("Sunday", "closed"), "off": ("your day off", "—"), "missing": ("not in", "—"), "none": ("none in the export", "—"), "today": ("today", "tonight")}

    def line(x):
        r, k = x["r"], x["kind"]
        lab = dlabel(x["d"])
        if r:
            tag = ""
            if k in ("eve_off", "morn_off"):
                tag = "<span class='tg cb'>%s off</span>" % ("evening" if k == "eve_off" else "morning")
            elif x["sun"]:
                tag = "<span class='tg cs'>Sunday</span>"
            sty = "background:#FDF1D6" if r["note"] else ""
            return (sty, [lab + tag, "%d <span class=sm>(%d·%d)</span>" % (r["morning"] + r["evening"], r["morning"], r["evening"]), str(r["cons_n"]), str(r["free"]),
                          str(r["x_n"]), str(r["proc_n"]), "<b>%s</b>" % inr(r["total"])])
        s, end = SAY[k]
        return (ST[k], ["<b>%s</b>" % lab, s, "<br>", "<br>", "<br>", "<br>", end])
    a = [line(x) for x in M["rows"] if x["d"].day <= 15]
    b = [line(x) for x in M["rows"] if x["d"].day > 15]
    notes = []
    for x in M["missing"]:
        notes.append("<div><b style='color:#8A2E0C'>%s:</b> a working day with no Docterz report on the server. Your 08:00 mail and the 08:15 phone alert say so until it is in.</div>" % dlabel(x["d"]))
    for x in M["check"]:
        notes.append("<div><b style='color:#6E4B00'>%s:</b> %s</div>" % (dlabel(x["d"]), esc(x["r"]["note"][:160])))
    for x in M["off"]:
        if x["offnote"]:
            notes.append("<div><b style='color:#1F3F73'>%s off:</b> %s</div>" % (dlabel(x["d"]), esc(x["offnote"].split(" -- ")[-1][:120])))
    nb = ("<div class=box style='margin-top:8px;font-size:13px'>%s</div>" % "".join(notes)) if notes else ""
    h += "<div class=row><section style='flex:1 1 520px'>%s</section><section style='flex:1 1 520px'>%s%s</section></div>" % (table(hd, a, cls="k"), table(hd, b, cls="k") if b else "", nb)
    h += "<p class=sm style='margin:0'>A day off is marked from your word ('not sitting'); a shift off is a working day with patients in one shift only. Sundays are closed; a Sunday with patients is counted.</p>"
    return shell("The month's work", "/work", h)


def settings_page(con):
    last = ""
    if _has(con, "clinic_day_revenue"):
        last = (con.execute("SELECT MAX(business_date) FROM clinic_day_revenue").fetchone() or [""])[0] or ""
    n_off = con.execute("SELECT COUNT(*) FROM clinic_off_day").fetchone()[0] if _has(con, "clinic_off_day") else 0
    od = old_days()
    h = "<h1>Settings</h1><div class=st><section><h2>What the figures are</h2>"
    for a, b in (("Accounts start from", "1 April 2026"), ("X-ray money", "Laboratory + Radiology columns"), ("Revenue counted as", "Docterz bill, by head"),
                 ("Physiotherapy (Bhati's)", "Shown apart, not in the total"), ("Old days (1-Apr to 14-Jun, 17-Jun)", "%d days, read once from your export" % len(od)),
                 ("Costs", "a separate Expenses page, later")):
        h += "<div><span>%s</span><b>%s</b></div>" % (esc(a), esc(b))
    h += "</section><section><h2>What runs by itself</h2>"
    for a, b in (("Each night the day's Docterz report is read", ("last day in: %d %s" % (int(last[8:10]), MON[int(last[5:7]) - 1])) if last else "none yet"),
                 ("A working day not in", "your 08:00 mail and the 08:15 phone alert"),
                 ("Days off", "%s marked from your word" % plural(n_off, "day")),
                 ("A month's figure", "the same table the pack and your console read")):
        h += "<div><span>%s</span><b>%s</b></div>" % (esc(a), esc(b))
    h += "</section></div>"
    return shell("Settings", "/settings", h)


def api(con):
    m = month_arg()
    M = month(con, m)
    t = M["tot"]
    return jsonify(ok=True, kit=KIT, m=m, upto=M["upto"], days_in=M["days_in"], total_p=t["total"], cons_p=t["cons"], xray_p=t["x"], proc_p=t["proc"], other_p=t["other"], balances_p=M["bal"], owed_p=M["owed"],
                   cons_n=t["cons_n"], xray_n=t["x_n"], proc_n=t["proc_n"], free=t["free"], morning=t["morning"], evening=t["evening"],
                   modes={mo: sum(t["modes"][h][mo] for h in t["modes"]) for mo in MODES},
                   off=[x["day"] for x in M["off"]], shift_off=[[x["day"], x["kind"]] for x in M["shift_off"]], missing=[x["day"] for x in M["missing"]],
                   sundays=[x["day"] for x in M["sundays"]], check=[x["day"] for x in M["check"]])


# ---------------------------------------------------------------- mount
def closed():
    return Response("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><title>Not for this login</title>"
                    "<p style='font:16px system-ui;padding:24px'>This page is not for this login.", status=403, mimetype="text/html", headers={"Cache-Control": "no-store"})


def frame(fn, is_api=False):
    def w():
        _u, err = _require("checker", unit="packs")
        if err:
            return err if is_api else closed()
        try:
            con = _db()
            return fn(con)
        except Exception as ex:                                           # noqa: BLE001 -- said on the page, never a crash
            print("clinic_revenue %s: %r" % (fn.__name__, ex), file=sys.stderr)
            if is_api:
                return jsonify(ok=False, error="not_read", message=str(ex)[:200]), 503
            return shell("Clinic revenue", "", "<section><h2>The figures could not be read just now.</h2><div class=sm>Please try again in a minute.</div></section>", code=503)
    w.__name__ = "s1712_" + fn.__name__
    return w


def init(app, db_getter, require_fn):
    """Mounted at the end of clinic_money.init (S1712); touches no database."""
    global _db, _require
    _db, _require = db_getter, require_fn
    bp = Blueprint("clinic_revenue_s1712", __name__)
    for p, fn, isapi in (("", revenue_page, False), ("/year", year_page, False), ("/work", work_page, False), ("/settings", settings_page, False), ("/api", api, True)):
        bp.add_url_rule(BASE + p, "s1712_" + fn.__name__, frame(fn, isapi))
    app.register_blueprint(bp)
    return bp
