#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_bhawna_more.py -- S1446_BHAWNA_CHANGES_PRICES_DTH (NK Pathology, session 732, 18-Dec-2026; his 'Yes' 08:11). The last part of Dr Bhawna's
modules as drawn, FINAL 21:53 17-Dec (D1512, https://claude.ai/artifact/MRCY39XsWPzUCMk5eyy4VG, screens 9 to 12). NK PATHOLOGY'S FILE.

  /finance/lab/b/changes[?d=]    9   bills and receipts changed in Labmate: what to look at (Check this / OK), what is being checked, the day's other changes
  /finance/lab/b/check[?d=]      9   the day check: reception's entries against Labmate's bills
  /finance/lab/b/prices          10  find a test or a package; an estimate, its slip to print, a booking (reception sees it under its coming patients)
  /finance/lab/b/slips           10  the slip books: numbers used, left, missing; find a slip
  /finance/lab/b/dth[?old=]      11  the DTH entries still to complete, filled here or by Sukhveer and Ranjit on their own page
  /finance/lab/b/dth/patient?ipd=&fy=  one admission: its lab bills, UHID and admission date, the discharge and its stamp number
  /finance/lab/b/discharge[?m=]  12  the discharge register of a month . /finance/lab/b/discharge.xlsx?m= the same in Excel
  /finance/lab/b/corrections     12  the company written wrongly in Labmate, numbers Labmate changed later, bills after the discharge
  POST /finance/lab/b/do         every save of these pages but the marks of 9, which go through lab_activity's own door

Who: lab_bhawna_pages' frame (_open, may): the owner, and Dr Bhawna once her pages are turned on. Nobody else, and her login is not put on the staff's
or reception's lists (the phones' alerts read those). The rules are the live pages' own: lab_activity (what is red), lab_staff (what is asked, the stamp
number, the discharge), lab_journey_web (the price, the booking). It writes lab_answer, lab_discharge, lab_booking, lab_book and lab_slip_cancel as they do,
with her name; a row of hers has via 'desk'. Earlier days are only read. Labmate is never written."""
import datetime as dt
import json
import re

from flask import Response, jsonify, request

import lab_activity as A
import lab_bhawna_pages as BP
import lab_discharge as LD
import lab_journey as J
import lab_journey_web as W
import lab_look as LK
import lab_staff as LS

KIT = "S1446_BHAWNA_CHANGES_PRICES_DTH"
CHANGES, CHECK, PRICES, SLIPS, DTH, DISCHARGE, FIXES, DO = (BP.BASE + x for x in (
    "/changes", "/check", "/prices", "/slips", "/dth", "/discharge", "/corrections", "/do"))
ONE, XLSX = DTH + "/patient", DISCHARGE + ".xlsx"
MASTER = "/finance/lab/tests"
esc, h2, none, nums, many = BP.esc, BP.h2, BP.none, BP.nums, BP.W_many
SHOW = 5
SCHEMES = (("nkp", "Self"), ("ayushman", "Ayushman"), ("tpa", "TPA"), ("dth_paid", "DTH paid"))
SCH = dict(SCHEMES, none="none", other="other")
MONEY_CHANGES = ("M", "BR", "CR", "RM")
CHIP = (("report was printed", "Amount cut"), ("Booking amount", "Amount cut"), ("received reduced", "Receipt cut"), ("log line", "Log altered"))

CSS = (".sg3{font-size:13px;font-weight:700;color:#2C3A36}.fm{border-top:1px solid #C5D2CD;padding-top:8px;display:flex;flex-direction:column;gap:8px}.fm label{font-size:13px;font-weight:700;color:#2C3A36;"
       "display:flex;flex-direction:column;gap:3px}.fm .bi{width:100%}.ch3{display:flex;gap:6px;flex-wrap:wrap}.ch3>.kbt{flex:1}.kv3{display:flex;gap:10px;font-size:14px;line-height:1.4}.kv3 span:first-child{"
       "width:104px;flex:none;font-weight:600;color:#2C3A36}.kv3 span:last-child{font-weight:700;min-width:0;overflow-wrap:anywhere}.q3{min-height:48px;border:1.5px solid #0B5F5F;border-radius:10px;padding:0 12px;"
       "font:inherit;font-size:17px;font-weight:700;box-sizing:border-box;width:100%;background:#fff;color:#101C19}.pr3{font-size:20px;font-weight:800;color:#0B5F5F;white-space:nowrap}.ls3{background:#fff;border:1px solid "
       "#A9BAB3;border-radius:12px;overflow:hidden}.ls3>*{border-bottom:1px solid #C5D2CD}.ls3>*:last-child{border-bottom:0}.ro3{width:100%;border:0;background:none;font:inherit;text-align:left;min-height:52px;padding:8px 12px;"
       "display:flex;align-items:center;gap:10px;cursor:pointer;color:#101C19}.ro3 span{flex:1;min-width:0}.ro3 b{display:block;font-size:15px;font-weight:800}.ro3 small{display:block;font-size:13px;font-weight:600;color:#2C3A36}"
       ".ro3 i{font-style:normal;font-size:16px;font-weight:800;color:#0B5F5F;white-space:nowrap}.ln4{display:flex;align-items:center;gap:8px;padding:8px 4px 8px 12px;min-height:48px;box-sizing:border-box}.ln4 span{flex:1;min-width:0;"
       "font-size:15px;font-weight:700}.ln4 b{white-space:nowrap}.ln4 button{width:44px;height:44px;border:0;background:none;color:#9E2318;font-size:22px;cursor:pointer;flex:none}.sm3 b{color:#101C19}.warn3{background:#FFF8E6;"
       "border:1px solid #CFA24A;color:#6B4200;border-radius:10px;padding:8px 10px;font-size:13px;font-weight:700}.stmp{font-size:40px;font-weight:800;line-height:1;color:#1B5E38}.mt3 td small,.mt3 th small{display:block;"
       "font-size:13px;font-weight:600;color:#2C3A36}.mt3.d4 tr>:first-child{width:36%}.mt3.d4 tr>:nth-child(2){text-align:left}.ys{display:flex;align-items:center;gap:8px}.ys b{flex:1;text-align:center;font-size:15px}"
       "[data-w]{padding:0 2px!important;font-size:13px!important}#slip3{display:none}@page{size:A5;margin:9mm}@media print{body>*:not(#slip3){display:none!important}body{background:#fff!important}#slip3{display:block!important;"
       "font-family:system-ui,sans-serif;color:#000}#slip3 table{width:100%;border-collapse:collapse}#slip3 td{padding:4px 0;border-bottom:1px solid #bbb;font-size:13px;vertical-align:top}#slip3 .r{text-align:right}}")
JS = r"""
function doit(b,el,cb){jpost(b,el,cb||null,'@DO@')}
function tog(id){var x=document.getElementById(id);x.hidden=!x.hidden;if(!x.hidden){var i=x.querySelector('input:not([type=date]),select');if(i)i.focus()}}
function mark(k,v,el){jpost({k:k,v:v},el,null,'@MARK@')}
function more(id,el){[].forEach.call(document.querySelectorAll('#'+id+'>[data-x]'),function(x){x.hidden=false});el.hidden=true}
function only3(el,k){[].forEach.call(el.parentNode.children,function(b){b.setAttribute('aria-pressed',b===el?'true':'false')});[].forEach.call(document.querySelectorAll('[data-co]'),function(r){r.hidden=k!==''&&r.getAttribute('data-co')!==k})}
""".replace("@DO@", DO).replace("@MARK@", A.API_MARK)


def page(title, header, body, code=200, js=""):
    r = BP.page(title, header, body, code)
    r.set_data(r.get_data(as_text=True).replace("</style></head>", CSS + "</style></head>", 1).replace("</script></body>", JS + js + "</script></body>", 1))
    return r


def tabs(on, xs):
    return "<nav class='bt5'>%s</nav>" % "".join("<a%s href='%s'>%s</a>" % (" class='on'" if k == on else "", h, esc(t)) for k, h, t in xs)


def btn(t, js, cls="", grow=True):
    return LK.btn(t, js, cls) if grow else LK.btn(t, js, cls).replace("class='kbt", "style='flex:none' class='kbt", 1)


def q(x):
    return json.dumps(x, ensure_ascii=False)


def fold(title, right, inner, open_=False):
    return "<details class='cr fd3'%s><summary><span>%s</span><em>%s</em></summary>%s</details>" % (" open" if open_ else "", esc(title), esc(right), inner)


def short_list(cards, ident, n=SHOW, word="Show the other %d"):
    """The first n cards, the others behind one button."""
    out = "".join(x if i < n else x.replace("<div ", "<div data-x hidden ", 1) for i, x in enumerate(cards))
    return "<div id='%s' class='sk' style='gap:8px'>%s</div>" % (ident, out) + (
        "<button type='button' class='kbt' onclick=\"more('%s',this)\">%s</button>" % (ident, word % (len(cards) - n)) if len(cards) > n else "")


def ago(day):
    """how many whole days something has been open: 0 = since this morning"""
    try:
        return max(0, (dt.date.fromisoformat(J.today()) - dt.date.fromisoformat(str(day)[:10])).days)
    except (TypeError, ValueError):
        return 0


def after(day, n):
    return (dt.date.fromisoformat(str(day)[:10]) + dt.timedelta(days=n)).isoformat()


# ------------------------------------------------------------------------------------------------------------ 9 . changes in Labmate
def flagged(c):
    """(not yet looked at, being checked): every red line of the last months, the newest first -- the same lines the home counts"""
    t, lg, m = J.today(), A._log(c), A.marks(c)
    look, checking = [], []
    for ln in A.flagged(lg, after(t, -A.WAIT_DAYS), t):
        k = m.get(ln["key"])
        if k is None:
            look.append(ln)
        elif k[0] == "check":
            checking.append((ln, k))
    return lg, m, look[::-1], checking[::-1]


def chip_of(red):
    return next((w for k, w in CHIP if k in red), red)


def said(head, change):
    if change in ("", "Amount same"):
        return head + ", the same tests and amount"
    return head + ": " + (change[:1].lower() + change[1:] if re.match(r"(Discount|Bill|Received|Balance) ", change) else change)


def change_card(lg, ln, mk=None, plain=False):
    v, t = A.view(lg, ln), J.today()
    login = A.login_names().get(ln["login"], ln["login"] or "no login")
    when = ("%s %s" % (LK.t12(ln["at"]), "today" if ln["at"][:10] == t else J.dm(ln["at"][:10]))).strip()
    line = " · ".join(x for x in (("Lab No. %s" % v["lab"]) if v["lab"] else "", v["date"], v["doctor"]) if x)
    if not ln["row"] and " · " in v["name"]:                               # a line of the log itself: its patient stands in one string
        p = v["name"].split(" · ")
        v["name"], line = A.nice_name(p[0]), next((x.replace("lab no.", "Lab No.") for x in p if x.startswith("lab no.")), "")
    what = said(v["head"], v["change"])
    if not plain and v["stage"]:
        what += " " + A.STAGE[v["stage"]].replace("values", "the readings")
    if plain:
        return "<div class='cr'><div class='ln1'><b>%s</b></div><div class='sm3'>%s</div><div class='sm3'>%s</div></div>" % (
            esc(v["name"]), esc(" · ".join(x for x in (line, when) if x)), esc(what))
    day = "".join("<div class='tl3'><span>%s</span><span%s>%s</span></div>" % (esc(LK.t12(a) if re.match(r"^\d\d:\d\d$", a or "") else a or ""), " style='color:%s;font-weight:800'" % BP.RED if f else "", esc(w))
                  for a, w, _l, f in v["day"])
    k = q(ln["key"])
    if mk:
        foot = "<div class='sm3'>Being checked since %s, %s</div><div class='r2'>%s</div>" % (esc(LK.when(mk[2])), esc(W.display(mk[1])), LK.btn("OK now", "mark(%s,'ok',this)" % k, "gn"))
    else:
        foot = "<div class='r2'>%s%s</div>" % (LK.btn("Check this", "mark(%s,'check',this)" % k, "rd"), LK.btn("OK", "mark(%s,'ok',this)" % k, "gn"))
    return ("<div class='cr'><div class='ln1'><b>%s</b>%s</div><div class='sm3'>%s</div><div class='sm3'><b>%s</b></div>%s<div class='sm3'>%s</div>%s%s</div>" % (
        esc(v["name"]), LK.chip(chip_of(ln["red"]), "A" if mk else "R"), esc(line), esc(what), "<div class='sm3'>%s</div>" % esc(v["now"]) if v["now"] else "",
        esc("%s · %s" % (login, when)), "<details><summary class='lk3' style='display:inline-flex;align-items:center'>The bill’s day</summary>%s</details>" % day if day else "", foot))


def ctabs(on, n, day):
    d = "" if day == J.today() else "?d=" + day
    return tabs(on, (("changes", CHANGES + d, "Changes %d" % n), ("check", CHECK + d, "Day check")))


def check_day(c, day):
    """Reception's entries against Labmate's bills of one day, in the words of the journey's own matcher. An earlier day is only read (its last match)."""
    its = BP.day_items(c, day)
    bills = J.day_bills(c, day)
    import lab_correct as LC                                               # noqa: PLC0415 -- S1485: what Labmate has otherwise is the lab's to correct; here only what was open at the day's end
    open_ = LC.fresh(c)
    end = LC.of_day(c, day) if day < J.today() else []
    now = [x for x in open_ if x["day"] == day] if day >= J.today() else []
    differ = set(x["bkey"] for x, _s in end) | set(x["bkey"] for x in now)
    o = {"lab": len(bills), "entered": len([d for d in its if d["sid"]]), "matched": 0, "look": [], "straight": [], "wait": [], "seq": [], "bulk": sum(J.bulk_count(c, day).values()), "now": len(now)}
    for d in its:
        s, b = d["sample"], d["bill"]
        if d["state"] == "no_entry":
            o["straight"].append(d)
            continue
        if d["state"] == "waiting":
            o["wait"].append(d)
            continue
        why = []
        if s and s["kind"] == "lab" and b and "NKP" in ("%s" % (b.get("company") or "")).upper() and not ((s["cash"] or 0) + (s["upi"] or 0) + (s["balance"] or 0)):
            why.append("no payment written at reception")
        if why:
            o["look"].append((d, "; ".join(why), d["color"] == "red"))
        elif d["bkey"] not in differ:
            o["matched"] += 1
    o["look"] += [(J.item_of(c, None, x["bkey"]), said, False) for x, said in end if J.item_of(c, None, x["bkey"])]
    if day == J.today():
        o["look"] += [({"name": r["name"], "lab_no": "", "sample": None, "bill": None, "day": day, "sid": None, "bkey": None}, r["finding"], r["color"] == "red") for r in J.not_billed(c, day)]
    for k, bl in bills.items():
        if len(bl) > 1:
            o["seq"].append("Lab No. %s is in Labmate twice" % k)
    ns = sorted(J.as_int(k) for k in bills if J.as_int(k))
    gaps = [x for x in range(1, ns[-1]) if x not in set(ns)] if ns else []
    if gaps:
        o["seq"].append("Lab No. missing in the series: %s" % ", ".join(str(x) for x in gaps[:12]))
    return o


def check_card(o, link=""):
    n = len(o["look"]) + len(o["seq"])
    chip = LK.chip("%d to look at" % n, "A") if n else LK.chip("Match" if o["matched"] else "Nothing to compare yet", "G" if o["matched"] else "N")
    bits = ["%s match%s" % (many(o["matched"], "entry", "entries"), "es" if o["matched"] == 1 else "")] if o["matched"] else []
    if o["straight"]:
        bits.append("%s typed straight into Labmate" % many(len(o["straight"]), "bill was", "bills were"))
    if o["now"]:
        bits.append("%s for the lab to correct in Labmate" % many(o["now"], "difference", "differences"))
    if o["wait"]:
        bits.append("%s not in Labmate yet" % many(len(o["wait"]), "entry is", "entries are"))
    return "<div class='cr'><div class='ln1'><b>Reception entered %d, Labmate has %d</b>%s</div>%s%s</div>" % (
        o["entered"], o["lab"], chip, "<div class='sm3'>%s.</div>" % esc(" · ".join(bits)) if bits else "", link)


def _changes(c, u):
    day, t = BP.day_asked(), J.today()
    lg, m, look, checking = flagged(c)
    body = BP.owner_line(u) + ctabs("changes", len(look), day)
    if day == t:
        body += h2("Look at these · %d" % len(look), "rd" if look else "gr") + (short_list([change_card(lg, x) for x in look], "lk", 10) if look else none("Nothing new to look at."))
        if checking:
            body += h2("Being checked · %d" % len(checking), "am") + short_list([change_card(lg, x, k) for x, k in checking], "ck")
        logs = [x for x in A.log_changes(lg, after(t, -A.LOG_DAYS)) if x["key"] not in m]
        if logs:
            body += h2("Labmate’s own log altered · %d" % len(logs), "am") + none("Lines of the last %d days that Labmate no longer shows, or shows differently. Our copy keeps each as first seen." % A.LOG_DAYS) + short_list(
                [change_card(lg, x) for x in logs], "lo", 3)
    a = A.analyse(lg, day)
    if day != t:
        red = [x for x in a["red"]]
        body += h2("To look at that day · %d" % len(red), "rd" if red else "gr") + ("".join(
            change_card(lg, x, m[x["key"]]) if x["key"] in m and m[x["key"]][0] == "check" else change_card(lg, x, None, x["key"] in m) for x in red) or none("Nothing on this day."))
    other = [x for x in a["lines"] if x["act"] in MONEY_CHANGES and not x["red"] and x["refno"] and not A.twin(lg, x["row"])][::-1]
    body += h2("Other changes %s · %d" % ("today" if day == t else "on %s" % J.dm(day), len(other)), "gr") + (
        short_list([change_card(lg, x, None, True) for x in other], "ot", 3) if other else none("No other bill or receipt was changed."))
    if a["eve"]:
        body += fold("Discounts, reprints, late work", str(len(a["eve"])), "".join("<div class='sm3' style='padding-bottom:6px'><b>%s</b> · %s<br>%s, %s</div>" % (
            esc(A.nice_name(lg.patient(x["row"]["source"], x["refno"])["name"]) if x["refno"] else "A login action"), esc(" · ".join(x["eve"])), esc(A.login_names().get(x["login"], x["login"] or "no login")), esc(LK.t12(x["at"])))
            for x in a["eve"]))
    body += h2("Day check") + check_card(check_day(c, day), "<a class='lk3' style='display:flex;align-items:center' href='%s%s'>Open the day check</a>" % (CHECK, "" if day == t else "?d=" + day))
    body += "<a class='kbt' href='%s%s'>Every line of Labmate’s log</a>" % (A.PAGE, "" if day == t else "?d=" + day)
    return page("Labmate monitor", BP.head("Labmate monitor", BP.day_right(CHANGES, day)), body + LK.foot())


def _check(c, u):
    day, t = BP.day_asked(), J.today()
    _lg, _m, look, _k = flagged(c)
    o = check_day(c, day)
    body = BP.owner_line(u) + ctabs("check", len(look), day) + check_card(o)

    def one(d, why="", red=False):
        href = BP.href_of(d) if (d["bkey"] or d["sid"]) else ""
        nm = BP.name(d) if d["bill"] or d["sid"] else (BP.nice(d["name"]) or "No name yet")
        lab = " · ".join(x for x in (("Lab No. %s" % d["lab_no"]) if d["lab_no"] else "", BP.doctor(d) if d["bill"] else "") if x)
        return "<div class='cr%s'>%s%s%s</div>" % (" R" if red else "", "<a class='ln1' href='%s'><b>%s</b></a>" % (esc(href), esc(nm)) if href else "<div class='ln1'><b>%s</b></div>" % esc(nm),
                                                   "<div class='sm3'>%s</div>" % esc(lab) if lab else "", "<div class='sm3'><b>%s</b></div>" % esc(why[:1].upper() + why[1:]) if why else "")
    n = len(o["look"]) + len(o["seq"])
    body += h2("Look at these · %d" % n, "rd" if n else "gr")
    body += "".join(one(d, w, r) for d, w, r in o["look"]) + "".join("<div class='cr sm3'><b>%s</b></div>" % esc(x) for x in o["seq"]) or none("Nothing to look at: no bill without its entry, no entry that differs.")
    for title, xs, small in (("Reception entered, not in Labmate yet", o["wait"], ""), ("Typed straight into Labmate", o["straight"], "No entry was made at reception. This is usual for the hospital’s patients.")):
        if xs:
            body += fold(title, str(len(xs)), ("<div class='sm3'>%s</div>" % small if small else "") + "".join("<a class='sm3' style='display:block;min-height:44px;padding:6px 0;box-sizing:border-box;color:#101C19;text-decoration:none' href='%s'><b>%s</b><br>%s</a>" % (
                esc(BP.href_of(d)), esc(BP.name(d)), esc(" · ".join(x for x in ("Lab No. %s" % d["lab_no"], BP.doctor(d) if d["bill"] else "") if x))) for d in xs))
    if o["bulk"]:
        body += "<div class='sm3'>Not part of this check: %s, typed straight into Labmate.</div>" % esc(many(o["bulk"], "sugar test of the camps", "sugar tests of the camps"))
    return page("Day check", BP.head("Day check", BP.day_right(CHECK, day)), body + LK.foot())


# ------------------------------------------------------------------------------------------------------------ 10 . test prices and booking
def ptabs(on):
    return ("<nav class='bt5'>" + "".join("<button type='button' data-tab='%s' class='tb3%s'>%s</button>" % (k, " on" if k == on else "", t) for k, t in (("find", "Find"), ("est", "Estimate"))) if on != "slips" else
            "<nav class='bt5'><a href='%s'>Find</a><a href='%s#estimate'>Estimate</a>" % (PRICES, PRICES)) + "<a href='%s'>Rates</a><a href='%s'>Packages</a><a%s href='%s'>Slips</a></nav>" % (
                MASTER, "/finance/lab/packages", " class='on'" if on == "slips" else "", SLIPS)


TAB_CSS = ".tb3{flex:1 1 auto;min-height:44px;border:0;border-radius:8px;padding:2px 5px;font:inherit;font-size:14px;font-weight:700;background:#C5D2CD;color:#101C19;cursor:pointer}.tb3.on{background:#0B5F5F;color:#fff}"


def hours_s(h):
    h = float(h or 0)
    if h >= 24 and h % 24 == 0:
        return many(int(h / 24), "day", "days")
    if h < 1:
        return "%d minutes" % round(h * 60)
    return "%g hour%s" % (round(h, 2), "" if h == 1 else "s")


def price_data(c):
    """The test master's tests and packages with the place each has in the Estimate (None = not on it). No cost ever goes into this page."""
    import lab_master as LM                                                # noqa: PLC0415
    M = LM.master(c)
    items, often = W.est_model(c)
    at, rows = dict((x["c"], x) for x in items), M["m5"]["by_key"]
    tests, pos = [], {}
    for t in M["tests"]:
        if not t["on"]:
            continue
        x = next((at[k] for k in [rows[k]["code5"] for k in t["keys"] if k in rows] + [k[3:] for k in t["keys"] if k.startswith("lm:")] + ["T:" + t["id"]] if k in at), None)
        smp = " · ".join(y for y in (("%s vial" % t["v"]) if t["v"] in ("EDTA", "Plain", "Fluoride", "Citrate") else "" if t["v"] == "Other" else t["v"], t["q"], "keep in the fridge" if t["k"] == "Fridge" else "keep frozen" if t["k"] == "Frozen" else "") if y)
        pos[t["id"]] = len(tests)
        tests.append({"n": t["name"], "w": " ".join([t["words"]] + [n for _k, n in t["lm"]]), "r": None if t["pan"] else t["rate"], "p": t["pan"], "at": "Our lab" if t["w"] == "NK" else "Outside: %s%s" % (t["w"], (", no. %s" % t["no"]) if t["no"] else ""),
                      "s": smp, "f": t["f"], "h": t["h"], "rp": hours_s(t["h"]), "how": t["how"], "tell": t["tell"], "back": t["back"], "c": x["c"] if x and not t["pan"] else None, "er": x["r"] if x else None, "id": t["id"], "o": t["old"], "u": 0 if t["ok"] else 1,
                      "in": [], "has": t["mem"]})
    packs = []
    for p in M["packs"]:
        if not p["on"] or not p["price"]:
            continue
        x = at.get("%s:%s" % (p["kind"].upper(), p["key"]))
        ids = [i for i in p["tests"] if i in pos]
        for i in ids:
            tests[pos[i]]["in"].append(len(packs))
        packs.append({"n": p["name"].replace("\u00a0", " "), "r": p["price"], "mrp": LM.total(p["tests"], M["by"])[0], "t": [pos[i] for i in ids], "k": LM.count(p["tests"], M["by"]), "f": int(any(M["by"][i]["f"] for i in p["tests"])),
                      "rp": hours_s(max([M["by"][i]["h"] for i in p["tests"]] or [3])), "h": max([M["by"][i]["h"] for i in p["tests"]] or [3]), "c": x["c"] if x else None, "pk": 1 if p["kind"] == "pkg" else 0})
    by = dict((x["i"], x["c"]) for x in items)
    r = _visit_rule()
    return {"tests": tests, "packs": packs, "often": [[by[i] for i in ids if i in by] for ids, _n in often], "disc": list(W.DISCOUNTS), "hc": r}


def _visit_rule():
    """S1452: the home collection rule for the page; None when it cannot be read (the booking then goes as before)."""
    try:
        import lab_home_rule as HR                                         # noqa: PLC0415
        r = HR.rule()
        return dict(r, freec=["PKG:" + x for x in r["free"]])
    except Exception:                                                      # noqa: BLE001
        return None


def bookings(c):
    t = J.today()
    rows = W._bk_rows(c, "state='open' AND day>=?", (after(t, -W.BOOK_LOOKBACK),))
    if not rows:
        return ""
    word = {"now": "Today", "tom": "Morning, 7 to 9", "date": "", "home": "Home visit"}
    out = h2("Booked · %d" % len(rows))
    for b in rows:
        when = " · ".join(x for x in (J.dm(b["day"]) if b["day"] != t else "Today", word.get(b["slot"], "") if not (b["slot"] == "now") else "", b.get("time_text") or "", b.get("address") or "") if x)
        out += ("<div class='cr'><div class='ln1'><b>%s</b><span class='amt' style='color:%s'>%s</span></div><div class='sm3'>%s</div><div class='sm3'>%s%s</div><div class='r2'>%s%s</div></div>" % (
            esc(b.get("name") or "No name written"), BP.TEAL, esc(J.inr(b["amount"])), esc(when), esc(", ".join(x.get("n") or "" for x in b["its"])), " · fasting" if b["fasting"] else "",
            LK.btn("Cancel", "sure(this,'Sure? Cancel',function(){doit({a:'unbook',id:%d})})" % b["id"], "rd"), "<a class='kbt' href='tel:%s'>Call</a>" % esc(b["mobile"]) if b.get("mobile") else ""))
    return out + "<div class='sm3'>Reception sees these under its coming patients.</div>"


def _prices(c, u):
    d = price_data(c)
    t = J.today()
    body = BP.owner_line(u) + ptabs("find")
    body += ("<section id='fi' class='sk' style='gap:10px'><label class='lbl3' for='fq'>Test or package</label><input id='fq' class='q3' type='search' autocomplete='off' placeholder='Like uric, TSH or Screen 2'><div id='fo' class='sk' style='gap:10px'></div></section>"
             "<section id='es' class='sk' style='gap:10px' hidden><label class='lbl3' for='eq'>Add a test or package</label><input id='eq' class='q3' type='search' autocomplete='off' placeholder='Type a few letters'><div id='eo'></div><div id='ec'></div>"
             "<div id='ea' class='sk' style='gap:10px' hidden><div class='cr'><div class='lbl3'>Discount, on tests and your own sets only</div><div class='ch3' id='ds'></div><label class='lbl3'>Or ₹ off<input class='bi' id='da' inputmode='numeric' placeholder='0' style='width:100%%'></label></div>"
             "<div class='cr'><div class='lbl3'>When will the sample be taken?</div><div class='ch3' id='wh'>%s</div><div id='wd' hidden><label class='lbl3'>Date<input class='bi' type='date' id='dt' min='%s' max='%s' value='%s' style='width:100%%'></label></div>"
             "<div id='wa' class='fm' hidden><label>Locality<select class='bi' id='pl' style='width:100%%'></select></label><div class='sm3' id='pn'></div><label>Collection charge ₹<input class='bi' id='vc' inputmode='numeric' maxlength='5'></label><label>Address<input class='bi' id='ad' maxlength='160'></label><label>Time<input class='bi' id='tm' maxlength='40' placeholder='Like 8 am'></label></div>"
             "<div class='f2'><label class='lbl3'>Name<input class='bi' id='nm' maxlength='60'></label><label class='lbl3'>Mobile<input class='bi' id='mb' inputmode='numeric' maxlength='10'></label></div>"
             "<div class='r2'><button type='button' class='kbt' onclick='slip3()'>Print the estimate</button><button type='button' class='kbt go' id='bk' onclick='book3(this)'>Book</button></div></div></div><div id='said' class='warn3' hidden></div>%s</section><div id='slip3'></div>" % (
                 "".join("<button type='button' class='kbt%s' data-w='%s'>%s</button>" % (" on" if k == "tom" else "", k, w) for k, w in (("now", "Today"), ("tom", "Tomorrow"), ("date", "Other day"), ("home", "Home visit"))), t, after(t, W.BOOK_AHEAD), after(t, 1), bookings(c)))
    js = "\nvar PD=%s;" % json.dumps(d, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", " ").replace("\u2029", " ") + PRICE_JS
    r = page("Test prices and booking", BP.head("Test prices and booking"), body + LK.foot(), 200, js)
    r.set_data(r.get_data(as_text=True).replace("</style></head>", TAB_CSS + "</style></head>", 1))
    return r


PRICE_JS = r"""
(function(){var T=PD.tests,P=PD.packs,CART=[],DP=0,DA=0,WH='tom',op=null,X=[];
function $(i){return document.getElementById(i)}function E(s){return String(s==null?'':s).replace(/[&<>"']/g,function(m){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]})}
function rs(n){return '₹'+Math.round(n).toLocaleString('en-IN')}function key(s){return String(s).toLowerCase().replace(/[^a-z0-9]+/g,' ').trim()}
T.forEach(function(t,i){X.push({t:i,n:t.n,k:key(t.n),a:key(t.n+' '+t.w)})});P.forEach(function(p,i){X.push({p:i,n:p.n,k:key(p.n),a:key(p.n)})});
function find(q){var w=key(q).split(' ').filter(Boolean),j=w.join('');if(!w.length)return [];
 return X.map(function(x){var ws=x.a.split(' '),ok=w.every(function(y){return ws.some(function(z){return z.indexOf(y)===0})}),sq=j.length>3&&x.a.replace(/ /g,'').indexOf(j)>=0,o=x.t!=null&&T[x.t].o;
  return [(x.k.replace(/ /g,'')===j?0:ok?(x.k.indexOf(w[0])===0?1:2):sq?3:9)+(o?5:0),x]}).filter(function(z){return z[0]<9}).sort(function(a,b){return a[0]-b[0]||a[1].n.length-b[1].n.length||a[1].n.localeCompare(b[1].n)}).map(function(z){return z[1]})}
function obj(x){return x.t!=null?T[x.t]:P[x.p]}function byC(c){var r=null;X.forEach(function(x){if(obj(x).c===c)r=x});return r}
function price(x){var o=obj(x);return o.p?'Only inside a panel':o.r==null?'No rate yet':o.r===0?'No charge':rs(o.r)}
function ref(x){return x.t!=null?'t'+x.t:'p'+x.p}function un(r){return r.charAt(0)==='t'?{t:+r.slice(1)}:{p:+r.slice(1)}}
function kv(a,b){return b?"<div class='kv3'><span>"+a+"</span><span>"+E(b)+"</span></div>":''}
function inC(c){return CART.indexOf(c)>=0}
function addB(o){return o.c?(inC(o.c)?"<button type='button' class='kbt on' data-go='est'>In the estimate</button>":"<button type='button' class='kbt go' data-add='"+E(o.c)+"'>Add to estimate</button>"):''}
function names(a){return a.map(function(i){return T[i].n.replace(/ \(.*$/,'')}).join(', ')}
function card(x){var o=obj(x);if(x.t!=null){return "<div class='cr'><div class='ln1'><b style='font-size:17px'>"+E(o.n)+"</b><span class='pr3'"+(o.p||o.r==null?" style='font-size:14px;color:#6B4200'":'')+">"+E(price(x))+"</span></div>"+(o.o?"<div class='sm3'>An old entry of Labmate, not in our list. Check it before telling a patient.</div>":kv('Done at',o.at))+(o.u?kv('Sample, fasting and report time','Not confirmed yet'):kv('Sample',o.s)+kv('Fasting',o.f?'Yes, 10 to 12 hours':'Not needed')+kv('Report',o.rp))+kv('Tests in it',o.has)+kv('How to take it',o.how)+kv('Tell the patient',o.tell)+kv('Call back',o.back)+
  "<div class='r2'><a class='kbt' href='/finance/lab/tests?t="+encodeURIComponent(o.id)+"'>Change</a>"+addB(o)+"</div></div>"+(o['in'].length?"<h2>Packages that include it · "+o['in'].length+"</h2><div class='ls3'>"+o['in'].map(function(i){return row({p:i,n:P[i].n})}).join('')+'</div>':'')}
 return "<div class='cr'><div class='ln1'><b style='font-size:17px'>"+E(o.n)+"</b><span class='pr3'>"+rs(o.r)+"</span></div>"+(o.mrp>o.r?"<div class='sm3'>MRP "+rs(o.mrp)+", the patient saves "+Math.round(100-o.r*100/o.mrp)+"%</div>":'')+kv('Tests',o.k+' in all')+kv('In it',names(o.t))+kv('Fasting',o.f?'Yes, 10 to 12 hours':'Not needed')+kv('Report',o.rp)+
  "<div class='r2'><a class='kbt' href='/finance/lab/packages?p="+encodeURIComponent(o.n)+"'>Change</a>"+addB(o)+"</div></div>"}
function row(x){var o=obj(x);return "<button type='button' class='ro3' data-o='"+ref(x)+"'><span><b>"+E(x.n)+"</b><small>"+E(x.t!=null?(o.o?'Old entry of Labmate':o.at+(o.u?'':' · '+o.rp)):o.k+' tests · '+o.rp)+"</small></span><i>"+E(price(x))+"</i></button>"}
function draw(){var q=$('fq').value,h=find(q);
 if(op){$('fo').innerHTML=card(op);return}
 if(!key(q)){$('fo').innerHTML="<h2>Packages · "+P.length+"</h2><div class='ls3'>"+P.map(function(p,i){return row({p:i,n:p.n})}).join('')+'</div>';return}
 if(!h.length){$('fo').innerHTML="<div class='cr sm3'>Not found. Type a part of the name.</div>";return}
 var one=h.length===1||key(h[0].n).replace(/ /g,'')===key(q).replace(/ /g,'');$('fo').innerHTML=(one?card(h[0]):'')+(one&&h.length===1?'':"<div class='ls3'>"+h.slice(one?1:0,14).map(row).join('')+'</div>')}
function its(){return CART.map(function(c){return byC(c)}).filter(Boolean)}
function pr(x){var o=obj(x);return x.t!=null?(o.er==null?o.r:o.er):o.r}
function calc(){var s=0,d=0,f=0,h=0,hn='',u=[];its().forEach(function(x){var o=obj(x),r=pr(x);s+=r;if(!(x.p!=null&&o.pk))d+=r;if(o.u)u.push(x.n);if(o.f)f=1;if(o.h>h){h=o.h;hn=o.rp}});var c=DA?Math.min(Math.round(DA),d):Math.round(d*DP/100);return {s:s,d:c,a:s-c,f:f,h:hn,dd:d,u:u.join(', ')}}
var calc0=calc,VT=false;function place(){return $('pl')?$('pl').value:''}
function rule(b){var h=PD.hc,fr=h&&CART.some(function(c){return h.freec.some(function(f){return f.toLowerCase()===String(c).toLowerCase()})});return !h||fr||b>h.above?0:h.charge}
calc=function(){var c=calc0();c.b=c.a;c.v=null;if(PD.hc&&WH==='home'&&CART.length){c.v=VT?(parseInt(val('vc').replace(/[^0-9]/g,''),10)||0):rule(c.b);c.a=c.b+c.v;if(!VT)$('vc').placeholder=String(c.v)}return c};
function dbl(){var ps=its().filter(function(x){return x.p!=null}),out=[];its().forEach(function(x){if(x.t==null)return;ps.forEach(function(p){if(P[p.p].t.indexOf(x.t)>=0)out.push(T[x.t].n.replace(/ \(.*$/,'')+' is already in '+P[p.p].n)})});return out}
function est(){var n=CART.length,c=calc(),q=$('eq').value,h=key(q)?find(q).filter(function(x){return obj(x).c&&!inC(obj(x).c)}).slice(0,8):[],w=dbl();document.querySelector('[data-tab=est]').textContent='Estimate'+(n?' '+n:'');
 $('eo').innerHTML=h.length?"<div class='ls3'>"+h.map(function(x){return "<button type='button' class='ro3' data-add='"+E(obj(x).c)+"'><span><b>"+E(x.n)+"</b></span><i>"+rs(pr(x))+"</i></button>"}).join('')+'</div>':key(q)?"<div class='cr sm3'>Not found, or it has no rate yet.</div>":'';
 $('ea').hidden=!n;$('ec').innerHTML=n?"<div class='ls3'>"+its().map(function(x){var o=obj(x);return "<div class='ln4'><span>"+E(x.n)+(x.p!=null?"<small style='display:block;font-size:13px;font-weight:600;color:#2C3A36'>"+E(names(o.t))+'</small>':'')+"</span><b>"+rs(pr(x))+"</b><button type='button' data-rm='"+E(o.c)+"' aria-label='Remove "+E(x.n)+"'>×</button></div>"}).join('')+
  "<div class='ln4' style='padding-right:12px'><span>Total</span><b>"+rs(c.s)+"</b></div>"+(c.d?"<div class='ln4' style='padding-right:12px'><span>Discount "+(DA?'':DP+'%')+"</span><b>− "+rs(c.d)+"</b></div>":'')+"<div class='ln4' style='padding-right:12px'>"+(c.v!=null?"<span>Home collection</span><b>"+(c.v?rs(c.v):'Free')+"</b></div><div class='ln4' style='padding-right:12px'>":'')+"<span style='font-size:17px;font-weight:800'>To pay</span><b class='pr3'>"+rs(c.a)+"</b></div></div><div class='sm3' style='padding-top:8px'>"+(c.f?'<b>Fasting needed</b>, 10 to 12 hours':(c.u?'':'Fasting not needed'))+(c.u?(c.f?' · ':'')+'Fasting and report time are not confirmed for '+E(c.u):' · report in '+E(c.h))+'</div>'+w.map(function(y){return "<div class='warn3' style='margin-top:8px'>"+E(y)+'. Take one of them out.</div>'}).join(''):
  "<div class='cr sm3'>Type a test or a package above, or add it from Find.</div>"+(PD.often.length?"<h2>Often taken together</h2><div class='ls3'>"+PD.often.map(function(o,i){var r=0,t=o.map(function(y){var x=byC(y);if(!x)return '';r+=pr(x);return x.n.replace(/ \(.*$/,'')}).filter(Boolean);return t.length>1?"<button type='button' class='ro3' data-of='"+i+"'><span><b>"+E(t.join(' + '))+"</b></span><i>"+rs(r)+'</i></button>':''}).join('')+'</div>':'');
 $('ds').innerHTML=PD.disc.map(function(p){return "<button type='button' class='kbt"+(!DA&&p===DP?' on':'')+"' data-d='"+p+"'>"+(p?p+'%':'None')+'</button>'}).join('');keep()}
function keep(){try{sessionStorage.setItem('nkest',JSON.stringify(CART))}catch(e){}}
function tab(k){['fi','es'].forEach(function(i){$(i).hidden=(i==='fi')!==(k==='find')});[].forEach.call(document.querySelectorAll('.tb3'),function(b){b.className='tb3'+(b.getAttribute('data-tab')===k?' on':'')});if(k==='est')est()}
function add(c){if(!inC(c))CART.push(c);$('said').hidden=true;$('eq').value='';est();draw()}
$('fq').oninput=function(){op=null;draw()};$('eq').oninput=est;$('da').oninput=function(){DA=parseInt(this.value.replace(/[^0-9]/g,''),10)||0;if(DA)DP=0;est()};
$('eq').onkeydown=function(e){if(e.key==='Enter'){e.preventDefault();var b=$('eo').querySelector('[data-add]');if(b)b.click()}};
document.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;var g=function(x){return b.getAttribute(x)};
 if(g('data-tab'))tab(g('data-tab'));else if(g('data-go'))tab('est');else if(g('data-o')){op=un(g('data-o'));op.n=obj(op).n;draw();window.scrollTo(0,0)}else if(g('data-add'))add(g('data-add'));
 else if(g('data-rm')){CART=CART.filter(function(c){return c!==g('data-rm')});est();draw()}else if(g('data-of')){PD.often[+g('data-of')].forEach(function(c){if(!inC(c))CART.push(c)});est()}
 else if(g('data-d')!=null){DP=+g('data-d');DA=0;$('da').value='';est()}else if(g('data-w')){WH=g('data-w');[].forEach.call($('wh').children,function(x){x.className='kbt'+(x===b?' on':'')});$('wd').hidden=WH!=='date'&&WH!=='home';$('wa').hidden=WH!=='home';est()}});
(function(){var h=PD.hc,s=$('pl');if(!s)return;if(!h){s.closest('label').hidden=true;$('vc').closest('label').hidden=true;return}
 function og(l,xs){var g=document.createElement('optgroup');g.label=l;xs.forEach(function(x){var o=document.createElement('option');o.textContent=x;g.appendChild(o)});s.appendChild(g)}
 var o=document.createElement('option');o.value='';o.textContent='Choose';s.appendChild(o);og('Inside the area',h.inside);og('Outside, you decide the charge',h.ask.concat(['Another place']));
 s.onchange=function(){$('pn').textContent=h.inside.indexOf(s.value)>=0||!s.value?'':'Outside the area: the booking needs no one else’s yes, set the charge below.';est()};
 $('vc').oninput=function(){VT=this.value!=='';est()}})();
window.book3=function(el){var n=val('nm'),m=val('mb').replace(/\D/g,'');if(WH!=='now'&&n.length<2){alert('Please write the name.');$('nm').focus();return}if(m&&!/^[6-9]\d{9}$/.test(m)){alert('The mobile number has 10 figures.');return}
 if(WH==='home'&&PD.hc&&!place()){alert('Please choose the locality.');return}if(WH==='home'&&val('ad').length<4){alert('Please write the address.');return}doit({a:'book',items:CART,dp:DP,da:DA,slot:WH,date:val('dt'),addr:val('ad'),time:val('tm'),name:n,mob:m,amt:calc().b,place:place(),visit:calc().v},el,function(j){CART=[];keep();try{sessionStorage.setItem('nksaid',j.said)}catch(e){}location.hash='estimate';location.reload()})};
window.slip3=function(){document.body.appendChild($('slip3'));var c=calc(),d=new Date(),r=its().map(function(x){var o=obj(x);return "<tr><td>"+E(x.n)+(x.p!=null?"<div style='font-size:11px;color:#444'>"+E(names(o.t))+'</div>':'')+"</td><td class='r'>"+rs(pr(x))+'</td></tr>'}).join('');
 $('slip3').innerHTML="<div style='font-size:20px;font-weight:800'>NK Pathology</div><div>Estimate · "+d.getDate()+' '+['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][d.getMonth()]+' '+d.getFullYear()+(val('nm')?' · '+E(val('nm')):'')+"</div><table>"+r+"<tr><td>Total</td><td class='r'>"+rs(c.s)+"</td></tr>"+(c.d?"<tr><td>Discount</td><td class='r'>− "+rs(c.d)+"</td></tr>":'')+(c.v!=null?"<tr><td>Home collection</td><td class='r'>"+(c.v?rs(c.v):'Free')+"</td></tr>":'')+"<tr><td><b>To pay</b></td><td class='r'><b>"+rs(c.a)+"</b></td></tr></table><p>"+(c.f?'Come fasting, 10 to 12 hours without food. Water is fine.':(c.u?'':'Fasting is not needed.'))+'<br>'+(c.u?'Please ask the lab about fasting and the report time for '+E(c.u):'Report in '+E(c.h))+".</p><div style='font-size:11px'>This is an estimate. The bill is made at the lab.</div>";window.print()};
try{CART=(JSON.parse(sessionStorage.getItem('nkest')||'[]')||[]).filter(function(c){return byC(c)});var s=sessionStorage.getItem('nksaid');if(s){sessionStorage.removeItem('nksaid');$('said').textContent=s;$('said').hidden=false}}catch(e){CART=[]}
draw();est();if(location.hash==='#estimate')tab('est')})();
"""


def _slips(c, u):
    st = W.book_stats(c)
    body = BP.owner_line(u) + ptabs("slips")
    sl = J.norm_num(request.args.get("q") or "")
    body += ("<form class='r2' method='get' action='%s'><input class='bi' name='q' inputmode='numeric' aria-label='Slip number' placeholder='Find a slip number' value='%s'><button class='kbt go' type='submit' style='flex:none'>Find</button></form>" % (SLIPS, esc(sl)))
    if sl:
        r1 = c.execute("SELECT day, lab_no FROM lab_sample WHERE slip_no=? AND cancelled_at IS NULL ORDER BY day DESC LIMIT 3", (sl,)).fetchall()
        r2 = c.execute("SELECT substr(bill_date,1,10), srlno FROM bills WHERE req_no=? AND cancelled=0 ORDER BY 1 DESC LIMIT 3", (sl,)).fetchall() if "req_no" in J.cols(c, "bills") else []
        r3 = c.execute("SELECT at FROM lab_slip_cancel WHERE slip_no=?", (sl,)).fetchone()
        ls = ["At reception: %s, Lab No. %s" % (J.dm(d), n) for d, n in r1] + ["In Labmate: %s, Lab No. %s" % (J.dm(d), J.norm_num(n)) for d, n in r2] + (["Cancelled on %s" % J.dm(r3[0])] if r3 else [])
        fam = J.family_of(sl, J.books(c))
        body += "<div class='cr'><div class='ln1'><b>Slip %s</b><span class='sm3'>%s</span></div>%s%s</div>" % (
            esc(sl), esc(fam[0] if fam else "in no book"), "".join("<div class='sm3'>%s</div>" % esc(x) for x in ls) or "<div class='sm3'>In no entry.</div>",
            "" if ls or not sl.isdigit() else "<div class='r2'>%s</div>" % LK.btn("It was cancelled", "doit({a:'slip_cancel',slip:%s},this)" % q(sl), "rd"))
    for b in st:
        if b["admission"]:
            continue
        g = b["gaps"]
        body += "<div class='cr'><div class='ln1'><b>%s</b><span class='sm3'>%d to %d%s</span></div>%s%s</div>" % (
            esc(b["family"]), b["first"], b["last"], ", since %s" % J.dm(b["since"]) if b["since"] else "", nums((str(b["used"]), "used", ""), (str(b["cancelled"]), "cancelled", ""), (str(b["left"]), "left", BP.GRN)),
            "<div class='sm3' style='color:%s'>%s in no entry: %s%s</div>" % (BP.AMB, many(len(g), "number is", "numbers are"), esc(", ".join(str(x) for x in g[:12])), " …" if len(g) > 12 else "") if g else "")
    adm = [b for b in st if b["admission"]]
    if adm:
        body += "<div class='sm3'>%s.</div>" % esc(" · ".join("%s book %d to %d, %d used" % (b["family"], b["first"], b["last"], b["used"]) for b in adm))
    body += ("<div class='cr'><div class='ln1'><b>A new book</b></div><div class='r2'><input class='bi' id='nb' inputmode='numeric' aria-label='First number of the book' placeholder='Its first number'><select class='bi' id='nbf' aria-label='Whose book'>%s</select>%s</div>"
             "<div class='sm3'>A number the app knows is named by itself; for a new number, pick whose book it is.</div></div>" % (
             W.book_choices("Find it by its number"), LK.btn("Save", "doit({a:'book_add',first:val('nb'),fam:val('nbf')},this,function(j){alert(j.said);location.reload()})", "go")))
    return page("Slip books", BP.head("Test prices and booking"), body + LK.foot())


# ------------------------------------------------------------------------------------------------------------ 11 . DTH entries to complete
def ask(c):
    """What the staff's morning list asks (lab_staff.items), counted as the home counts it."""
    LSC(c)
    it = LS.items(c)
    it["n"] = sum(len(it[k]) for k in ("receipt", "ipd", "uhid", "open7", "register", "company"))
    it["notes"] = len(notes(c)) + len(LS.conflicts(c, LS.answers(c)))
    return it


def LSC(c):
    """the staff app's two tables are there (they are made at its first opening)"""
    for s in LS.SCHEMA:
        c.execute(s)


def dtabs(on, it):
    return tabs(on, (("dth", DTH, "To complete %d" % it["n"]), ("dis", DISCHARGE, "Discharge"), ("fix", FIXES, "Corrections %d" % it["notes"])))


def open_s(day):
    n = ago(day)
    return "<div class='sm3'%s>%s</div>" % (" style='color:%s'" % BP.RED if n > 2 else "", "Open since this morning" if n < 1 else "Open for %s" % many(n, "day", "days"))


def entry(nm, line, what, since, ident, word, form, tag=""):
    return ("<div class='cr'><div class='ln1'><b>%s</b>%s<button type='button' class='kbt' onclick=\"tog('%s')\">%s</button></div><div class='sm3'>%s</div><div class='sm3'><b>%s</b></div>%s<div id='%s' class='fm' hidden>%s</div></div>" % (
        esc(BP.nice(nm) or "No name"), tag, ident, word, esc(line), esc(what), since, ident, form))


def bill_line(x):
    return " · ".join(y for y in (SCH.get(x["class"], ""), ("Lab No. %s" % x["srl"]) if x["srl"] else "", J.dm(x["date"]), J.inr(x["net"]), x.get("doctor")) if y)


def num_form(a, key, fid, label, first=""):
    return first + "<label>%s<input class='bi' id='%s' inputmode='numeric'></label>%s" % (label, fid, LK.btn("Save", "doit({a:'%s',key:%s,v:val('%s')},this)" % (a, q(key), fid), "go"))


def ipd_entry(x, i, opens, pre="i"):
    hit = LS.same_name_ipd(x, opens)
    fid = "%s%d" % (pre, i)
    first = ("<div class='sm3'>A patient of the same name is admitted: IPD %s</div>%s" % (esc(hit["ipd"]), LK.btn("Yes, IPD %s" % hit["ipd"], "doit({a:'ipd',key:%s,v:%s},this)" % (q(x["key"]), q(str(hit["ipd"]))), "gn"))) if hit else ""
    return entry(x["name"], bill_line(x), "IPD number not entered", open_s(after(x["date"], 1)), fid + "f", "Fill", num_form("ipd", x["key"], fid, "IPD number" if not hit else "Or another IPD number", first))


def rcpt_entry(x, i, pre="r"):
    fid = "%s%d" % (pre, i)
    return entry(x["name"], bill_line(x), "DTH receipt number not entered", open_s(after(x["date"], 1)), fid + "f", "Fill", num_form("receipt", x["key"], fid, "Receipt number"))


def adm_line(a):
    return " · ".join(y for y in ("IPD %s" % a["ipd"], SCH.get(a["class"], ""), a.get("doctor")) if y)


def uhid_form(a, i):
    return ("<label>UHID<input class='bi' id='u%s' value='%s' maxlength='20'></label><label>Admitted on<input class='bi' type='date' id='d%s' value='%s' max='%s'></label>%s" % (
        i, esc(a["uhid"] or ""), i, esc(a["doa"] or a.get("first") or ""), J.today(), LK.btn("Save", "doit({a:'uhid',key:%s,uhid:val('u%s'),doa:val('d%s')},this)" % (q(a["key"]), i, i), "go")))


def _dth(c, u):
    it = ask(c)
    opens = LS.open_ipds(c) if it["ipd"] or it["ipd_old"] else []
    old = request.args.get("old")
    if old in ("receipt", "ipd"):
        lst = it[old + "_old"]
        cards = [rcpt_entry(x, i) if old == "receipt" else ipd_entry(x, i, opens) for i, x in enumerate(lst)]
        body = dtabs("", it) + h2("%s number missing on older bills · %d" % ("Receipt" if old == "receipt" else "IPD", len(lst))) + (short_list(cards, "ol", 20) if cards else none("All are entered."))
        return page("Older bills", BP.head("DTH entries and discharge", back=DTH), body + LK.foot())
    t = J.today()
    done = c.execute("SELECT COUNT(*) FROM lab_answer WHERE at>=? AND via IN ('staff','desk') AND field IN ('receipt','ipd','uhid','still_in','same','class')", (t,)).fetchone()[0] + c.execute(
        "SELECT COUNT(*) FROM lab_discharge WHERE at>=? AND cancelled_at IS NULL", (t,)).fetchone()[0]
    late = sum(1 for k in ("receipt", "ipd", "company") for x in it[k] if ago(after(x["date"], 1)) > 2) + sum(1 for a in it["uhid"] if ago(after(a["first"] or t, 1)) > 2) + sum(1 for a in it["open7"] if ago(after(a["first"] or t, 7)) > 2)
    body = BP.owner_line(u) + dtabs("dth", it) + "<div class='cr'>%s</div>" % nums((str(it["n"]), "to complete", BP.AMB if it["n"] else BP.GRN), (str(done), "done today", BP.GRN), (str(late), "older than 2 days", BP.RED if late else ""))
    if it["uhid"]:
        def miss(a):
            return "UHID and admission date not entered" if not a["uhid"] and not a["doa"] else "UHID not entered" if not a["uhid"] else "Admission date not entered"
        body += h2("UHID or admission date missing · %d" % len(it["uhid"])) + "".join(entry(a["name"], adm_line(a), miss(a), open_s(after(a["first"] or t, 1)), "uf%d" % i, "Fill", uhid_form(a, i)) for i, a in enumerate(it["uhid"]))
        if it.get("uhid_waiting"):
            body += "<div class='sm3'>%s: a few are asked each day.</div>" % esc(many(it["uhid_waiting"], "older one waits", "older ones wait"))
    if it["ipd"]:
        body += h2("IPD number missing · %d" % len(it["ipd"])) + "".join(ipd_entry(x, i, opens) for i, x in enumerate(it["ipd"]))
    if it["receipt"]:
        body += h2("DTH receipt number missing · %d" % len(it["receipt"])) + "".join(rcpt_entry(x, i) for i, x in enumerate(it["receipt"]))
    if it["open7"]:
        body += h2("Discharged or not? · %d" % len(it["open7"])) + "".join(
            "<div class='cr'><div class='ln1'><b>%s</b><button type='button' class='kbt' onclick=\"tog('o%d')\">Mark</button></div><div class='sm3'>%s</div><div class='sm3'><b>%s</b></div>%s<div id='o%d' class='fm' hidden><div class='r2'>%s<a class='kbt go' href='%s?ipd=%s&amp;fy=%s'>Discharged</a></div></div></div>" % (
                esc(BP.nice(a["name"]) or "No name"), i, esc(adm_line(a) + " · since " + J.dm(a["doa"] or a["first"])), esc("Last lab bill %s" % J.dm(a["last"])), open_s(after(a["first"] or t, 7)), i,
                LK.btn("Still admitted", "doit({a:'still_in',key:%s},this)" % q(a["key"])), ONE, esc(a["ipd"]), esc(a["fy"])) for i, a in enumerate(it["open7"]))
    if it["register"]:
        body += h2("Is the hospital’s register the same? · %d" % len(it["register"])) + "".join(
            "<div class='cr'><div class='ln1'><b>%s</b><span class='amt' style='color:%s'>%s</span></div><div class='sm3'>%s</div><div class='sm3'>Admitted %s, discharged %s</div><div class='r2'>%s%s</div></div>" % (
                esc(BP.nice(r["name"]) or "No name"), BP.INK, esc(J.inr(r["amount"])), esc("IPD %s · %s" % (r["ipd"] or "not known", SCH.get(r["class"], ""))), esc(J.dm(r["doa"])), esc(J.dm(r["dod"])),
                LK.btn("No", "doit({a:'register',key:%s,v:'nahi'},this)" % q(r["key"]), "rd"), LK.btn("Yes, the same", "doit({a:'register',key:%s,v:'haan'},this)" % q(r["key"]), "gn")) for r in it["register"])
    if it["company"]:
        body += h2("Is the company right? · %d" % len(it["company"])) + "".join(
            "<div class='cr'><div class='ln1'><b>%s</b></div><div class='sm3'>%s</div><div class='sm3'><b>%s</b></div><div class='ch3'>%s</div></div>" % (
                esc(BP.nice(x["name"]) or "No name"), esc(" · ".join(("Lab No. %s" % x["srl"], J.dm(x["date"]), J.inr(x["net"])))),
                esc("Labmate says %s, but %s is written" % (x["company"] or "no company", x["why"].replace("रसीद", "receipt"))), "".join(LK.btn(w, "doit({a:'company',key:%s,v:'%s'},this)" % (q(x["key"]), v)) for v, w in SCHEMES)) for x in it["company"])
    if not it["n"]:
        body += none("All entries are complete.")
    for k, w in (("ipd", "IPD"), ("receipt", "Receipt")):
        if it[k + "_old"]:
            body += "<a class='kbt' href='%s?old=%s'>%s number missing on older bills · %d</a>" % (DTH, k, w, len(it[k + "_old"]))
    return page("DTH entries", BP.head("DTH entries and discharge"), body + "<div class='sm3'>Sukhveer and Ranjit fill these on their own page. You see what is left, and can fill any of them too.</div>" + LK.foot())


def one_bills(c, s):
    nm = J.test_master(c)[0]
    for b in s["bills"]:
        if b.get("short"):                                                 # S1513: the cards' own short words of the tests billed
            b["tests"] = b["short"]
            continue
        b["tests"] = re.sub(r"G\d\dS\d\dT\d\d|\bG\d\d(?:S\d\d)?\b", lambda g: A.short(nm.get(g.group(0)) or g.group(0)), b["tests"])
    return "<div class='cr'><div class='ln1'><b>Lab bills · %d</b><span class='pr3'>%s</span></div>%s</div>" % (len(s["bills"]), esc(J.inr(s["total"])), "".join(
        "<div class='kv3'><span style='width:52px'>%s</span><span style='flex:1;font-weight:600'>%s</span><span style='flex:none'>%s</span></div>" % (esc(J.dm(b["date"])), esc(b["tests"]), esc(J.inr(b["net"]))) for b in s["bills"]))


def _one(c, u):
    LSC(c)
    ipd, fy = (request.args.get("ipd") or "").strip()[:12], (request.args.get("fy") or "").strip()[:8]
    s = LS.summary(c, ipd, fy)
    if not s["bills"]:
        return page("Admission", BP.head("Admission", back=DTH), none("No lab bill was found for IPD %s." % ipd), 404)
    d = LS.discharged(c).get(LS.akey(ipd, fy))
    t = J.today()
    info = LS.admission_info(c, LS.answers(c), ipd, fy)
    body = "<div class='cr'><div class='ln1'><b style='font-size:17px'>%s</b>%s</div><div class='sm3'>%s</div><div class='sm3'>%s</div></div>" % (
        esc(BP.nice(s["name"]) or "No name"), LK.chip("Discharged" if d else "Admitted", "G" if d else "A"), esc("IPD %s · %s" % (ipd, SCH.get(s["class"], ""))),
        esc("UHID %s · admitted %s%s" % (s["uhid"] or "not entered", J.dm(s["doa"]), " · discharged %s" % J.dm(d["dod"]) if d else "")))
    if d:
        no = d["stamp"].split("/")[-1]
        r = c.execute("SELECT at, who FROM lab_discharge WHERE id=?", (d["id"],)).fetchone()
        own = LS.is_owner(u) or (r and r[0] >= (J.now() - dt.timedelta(hours=24)).strftime("%Y-%m-%d %H:%M:%S"))
        body += "<div class='cr' style='background:#EEF8F2;border-color:#6FA886'><div class='ln1'><span class='stmp'>%s</span><b>Write this number on the discharge slip.</b></div><div class='sm3'>Marked by %s, %s</div>%s</div>" % (
            esc(no), esc(W.display(r[1]) if r else ""), esc(LK.when(r[0]) if r else ""), "<div class='r2'>%s</div>" % LK.btn("Marked by mistake", "sure(this,'Sure? Take it back',function(){doit({a:'undo_discharge',id:%d})})" % d["id"], "rd") if own else "")
    else:
        body += "<div class='cr'><div class='lbl3'>Discharged on</div><input class='bi' type='date' id='dd' value='%s' min='%s' max='%s' style='width:100%%'>%s</div>" % (
            t, esc(s["bills"][0]["date"][:10]), t, LK.btn("Mark as discharged", "doit({a:'discharge',ipd:%s,fy:%s,dod:val('dd')},this)" % (q(ipd), q(fy)), "gn"))
    body += one_bills(c, s) + fold("Correct the UHID or admission date", "", "<div class='fm' style='border:0;padding:0'>%s</div>" % uhid_form({"uhid": info["uhid"], "doa": info["doa"], "first": s["doa"], "key": LS.akey(ipd, fy)}, "x"))
    return page("Admission", BP.head("DTH entries and discharge", back=request.args.get("b") == "d" and DISCHARGE or DTH), body + LK.foot())


# ------------------------------------------------------------------------------------------------------------ 12 . the discharge register
def month_of(v):
    t = J.today()[:7]
    return v if re.match(r"^20\d\d-(0[1-9]|1[0-2])$", v or "") and v <= t else t


def register(c, m):
    """[one admission] discharged in the month: marked on the app (with its stamp) and, before that or beside it, the register workbook's; for this month the
    ones still to mark first."""
    rows, have = [], set()
    if m == J.today()[:7]:
        for a in LS.items(c)["open7"]:
            rows.append({"name": a["name"], "class": a["class"], "ipd": a["ipd"], "fy": a["fy"], "uhid": a["uhid"], "doa": a["doa"] or a["first"], "dod": None, "amount": a["net"], "stamp": None, "k": "mark"})
    for ipd, fy, sch, nm, uh, doa, dod, tot, sfy, sno in c.execute("SELECT ipd, fy, scheme, name, uhid, doa, dod, total, stamp_fy, stamp_no FROM lab_discharge WHERE cancelled_at IS NULL AND substr(dod,1,7)=? ORDER BY dod DESC, stamp_no DESC", (m,)):
        have.add((str(ipd), fy))
        rows.append({"name": nm, "class": sch, "ipd": ipd, "fy": fy, "uhid": uh, "doa": doa, "dod": dod, "amount": tot, "stamp": sno, "k": "stamp"})
    if LS.has(c, "admissions"):
        for ipd, fy, sch, nm, uh, doa, dod, amt in c.execute("SELECT ipd, fy, scheme, name, uhid, doa, dod, amount FROM admissions WHERE source='excel' AND scheme IN ('ayushman','tpa') AND substr(dod,1,7)=? ORDER BY dod DESC, id DESC", (m,)):
            if (str(ipd or ""), fy) not in have:
                rows.append({"name": nm, "class": sch, "ipd": ipd, "fy": fy, "uhid": uh, "doa": doa, "dod": dod, "amount": amt, "stamp": None, "k": "book"})
    return rows


def stay(r):
    a, b = r["doa"], r["dod"]
    if not b:
        return "%s –" % J.dm(a)
    return "%s – %s" % (str(int(a[8:10])) if a and a[:7] == b[:7] else J.dm(a), J.dm(b))


def _discharge(c, u):
    it, m = ask(c), month_of(request.args.get("m"))
    rows = register(c, m)
    out = [r for r in rows if r["k"] != "mark"]
    y, mm = int(m[:4]), int(m[5:])
    prev, nxt = "%04d-%02d" % (y - (mm == 1), 12 if mm == 1 else mm - 1), "%04d-%02d" % (y + (mm == 12), 1 if mm == 12 else mm + 1)
    full = lambda x: dt.date(int(x[:4]), int(x[5:]), 1).strftime("%B")     # noqa: E731
    body = BP.owner_line(u) + dtabs("dis", it)
    body += "<div class='ys'><a class='kbt' href='%s?m=%s'>%s</a><b>%s %d</b>%s<a class='kbt' href='%s?m=%s'>Excel</a></div>" % (
        DISCHARGE, prev, full(prev), full(m), y, "<a class='kbt' href='%s?m=%s'>%s</a>" % (DISCHARGE, nxt, full(nxt)) if nxt <= J.today()[:7] else "", XLSX, m)
    n = len(rows) - len(out)
    body += "<div class='cr'>%s</div>" % nums((str(len(out)), "discharged", ""), (J.inr(sum(r["amount"] or 0 for r in out)), "lab bills", ""), *(((str(n), "to mark", BP.AMB if n else BP.GRN),) if m == J.today()[:7] else ()))
    if rows:
        body += "<div class='fl3' role='group' aria-label='Company'>%s</div>" % "".join("<button type='button' aria-pressed='%s' onclick=\"only3(this,'%s')\">%s</button>" % ("true" if not k else "false", k, w) for k, w in (("", "All"), ("ayushman", "Ayushman"), ("tpa", "TPA")))
        tr = ""
        for r in rows:
            chip = LK.chip("To mark", "A") if r["k"] == "mark" else LK.chip("No. %s" % r["stamp"], "G") if r["k"] == "stamp" else LK.chip("In register", "N")
            nm = "%s<small>%s</small>" % (esc(BP.nice(r["name"]) or "No name"), esc(SCH.get(r["class"], "")))
            tr += "<tr data-co='%s'><th scope='row'>%s</th><td>%s</td><td>%s</td><td>%s</td></tr>" % (
                esc(r["class"] or ""), "<a href='%s?ipd=%s&amp;fy=%s&amp;b=d'>%s</a>" % (ONE, esc(r["ipd"]), esc(r["fy"]), nm) if r["k"] != "book" else "<div style='padding:8px'>%s</div>" % nm, esc(stay(r)), esc(J.inr(r["amount"]).lstrip("₹")), chip)
        body += "<table class='mt3 d4'><thead><tr><th scope='col'>Patient</th><th scope='col'>Stay</th><th scope='col'>Bill ₹</th><th scope='col'>Stamp</th></tr></thead><tbody>%s</tbody></table>" % tr
    else:
        body += none("Nobody was marked as discharged in this month.")
    if m == J.today()[:7]:
        op = [a for a in LS.open_ipds(c)]
        if op:
            body += fold("Mark another patient as discharged", str(len(op)), "<div class='ls3'>%s</div>" % "".join("<a class='ro3' style='text-decoration:none;box-sizing:border-box' href='%s?ipd=%s&amp;fy=%s&amp;b=d'><span><b>%s</b><small>%s</small></span><i>%s</i></a>" % (
                ONE, esc(a["ipd"]), esc(a["fy"]), esc(BP.nice(a["name"]) or "No name"), esc(adm_line(a) + " · since " + J.dm(a["doa"] or a["first"])), esc(J.inr(a["net"]))) for a in op))
    if LS.is_owner(u):
        body += "<a class='kbt' href='%s'>The whole register, by year</a>" % LD.BASE
    return page("Discharge register", BP.head("DTH entries and discharge"), body + LK.foot())


def excel():
    u = LS.user()
    if not BP.may(u):
        return Response("Not permitted.", status=403, mimetype="text/plain", headers={"Cache-Control": "no-store"})
    c = J.con()
    try:
        LSC(c)
        m = month_of(request.args.get("m"))
        rows = register(c, m)
    finally:
        c.close()
    sh = LD._Sheet("Discharge %s" % m, [30, 12, 10, 14, 12, 12, 12, 10, 14])
    sh.add([(x, LD.B) for x in ("Patient", "Company", "IPD", "UHID", "Admitted", "Discharged", "Lab bills", "Stamp no.", "Status")])
    for r in rows:
        sh.add([(BP.nice(r["name"]) or "No name", LD.B), (SCH.get(r["class"], ""), 0), (r["ipd"], 0), (r["uhid"], 0), (LD.as_date(r["doa"]), LD.DT), (LD.as_date(r["dod"]), LD.DT), (r["amount"], LD.AM), (r["stamp"], 0),
                ({"mark": "To mark", "stamp": "Stamped", "book": "In register"}[r["k"]], 0)])
    sh.add([("Total, discharged", LD.B)] + [(None, 0)] * 5 + [(round(sum(r["amount"] or 0 for r in rows if r["k"] != "mark"), 2), LD.BAM)])
    return Response(LD.xlsx_bytes([sh]), mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": "attachment; filename=NK_discharge_%s.xlsx" % m, "Cache-Control": "no-store"})


def notes(c):
    """the staff's word on a company, not yet answered: [(answer, the bill)]"""
    out = []
    for (k, _key, f), a in LS.answers(c).items():
        if k == "company" and f == "class" and a["status"] == "open":
            src, _, ref = a["key"].partition("|")
            r = c.execute("SELECT name, bill_date, srlno, net, company, receipt FROM bills WHERE source=? AND refno=?", (src, ref)).fetchone()
            if r:
                out.append((a, r))
    return out


def _fixes(c, u):
    it, ans = ask(c), LS.answers(c)
    ns, cf = notes(c), LS.conflicts(c, ans)
    body = BP.owner_line(u) + dtabs("fix", it) + h2("Company written wrongly · %d" % len(ns), "am" if ns else "gr")
    for a, r in ns:
        paid = (r[5] or 0) > 0
        body += "<div class='cr'><div class='ln1'><b>%s</b></div><div class='sm3'>%s</div><div class='sm3'><b>%s</b></div>%s<div class='r2'>%s%s</div></div>" % (
            esc(BP.nice(r[0]) or "No name"), esc(" · ".join(("Lab No. %s" % J.norm_num(r[2]), J.dm(r[1]), J.inr(r[3])))),
            esc("%s in Labmate, %s says %s" % (r[4] or "No company", W.display(a["who"]), SCH.get(a["value"], a["value"]))),
            "<div class='sm3'>Labmate has a receipt on this bill, so it is to be corrected in Labmate.</div>" if paid else "",
            LK.btn("Seen" if paid else "Leave it", "doit({a:'fix',v:'seen',id:%d},this)" % a["id"]), "" if paid else LK.btn("Correct our record", "doit({a:'fix',v:'change',id:%d},this)" % a["id"], "go"))
    if not ns:
        body += none("None waiting.")
    if cf:
        body += h2("Labmate has another number now · %d" % len(cf), "am")
        for x in cf:
            w = "Receipt" if x["field"] == "receipt" else "IPD"
            body += "<div class='cr'><div class='ln1'><b>%s</b></div><div class='sm3'>%s</div><div class='sm3'><b>%s</b></div><div class='r2'>%s%s</div></div>" % (
                esc(BP.nice(x["name"]) or "No name"), esc(" · ".join(("Lab No. %s" % J.norm_num(x["srl"]), J.dm(x["date"])))), esc("%s %s was entered by %s, Labmate says %s" % (w, x["answer"], W.display(x["who"]), x["labmate"])),
                LK.btn("Keep %s" % x["answer"], "doit({a:'keep',key:%s,f:'%s'},this)" % (q(x["key"]), x["field"])), LK.btn("Take %s" % x["labmate"], "doit({a:'take',key:%s,f:'%s'},this)" % (q(x["key"]), x["field"]), "go"))
    late = []
    for ipd, fy, dod, nm, sno in c.execute("SELECT ipd, fy, dod, name, stamp_no FROM lab_discharge WHERE cancelled_at IS NULL AND dod>=?", (after(J.today(), -60),)):
        bl = [b for b in LS.ipd_bills(c, ans, ipd, fy) if (b[2] or "")[:10] > (dod or "9")]
        if bl:
            late.append("<div class='cr'><a class='ln1' href='%s?ipd=%s&amp;fy=%s'><b>%s</b></a><div class='sm3'>Discharged %s, number %s</div><div class='sm3'><b>Billed later: %s</b></div></div>" % (
                ONE, esc(ipd), esc(fy), esc(BP.nice(nm) or "No name"), esc(J.dm(dod)), sno, esc(", ".join("%s %s" % (J.dm(b[2]), J.inr(b[5])) for b in bl))))
    if late:
        body += h2("Billed after the discharge · %d" % len(late), "am") + "".join(late)
    if LS.is_owner(u):
        body += "<a class='kbt' href='%s'>Every answer and change, with who and when</a>" % LS.FIX
    return page("Corrections", BP.head("DTH entries and discharge"), body + "<div class='sm3'>Money and bills are corrected in Labmate only.</div>" + LK.foot())


# ------------------------------------------------------------------------------------------------------------ the saves
class No(ValueError):
    """what is wrong, in her words"""


def _bill(c, key):
    src, _, ref = key.partition("|")
    r = c.execute("SELECT oth_refno, ipd_no, company, receipt FROM bills WHERE source=? AND refno=?", (src, ref)).fetchone()
    if not r:
        raise No("This bill is no longer in Labmate.")
    return r


def _admission(c, key):
    ipd, _, fy = key.partition("|")
    if not c.execute("SELECT 1 FROM bills WHERE ipd_no=? AND fy=? LIMIT 1", (ipd, fy)).fetchone() and not LS.ipd_bills(c, LS.answers(c), ipd, fy):
        raise No("This admission was not found.")
    return ipd, fy


def act(c, u, j):
    a, key, v = str(j.get("a") or ""), str(j.get("key") or "")[:80], str(j.get("v") or "").strip()
    say = lambda kind, k, f, val, **kw: LS.answer(c, kind, k, f, val, u, "desk", **kw)                            # noqa: E731
    t = J.today()
    if a in ("receipt", "ipd"):
        v = v.lstrip("0") or v
        if not LS.NUM_RE.match(v):
            raise No("Please write the number in figures.")
        r = _bill(c, key)
        say("bill", key, a, v, old=(LS.receipt_of(r[0]) if a == "receipt" else r[1]) or None)
    elif a == "uhid":
        uh, doa = str(j.get("uhid") or "").strip(), str(j.get("doa") or "").strip()
        if not uh or len(uh) > 20 or not re.match(r"^[A-Za-z0-9/-]+$", uh):
            raise No("Please write the UHID.")
        if not LS.ISO_RE.match(doa) or doa > t:
            raise No("Please choose the admission date.")
        ipd, fy = _admission(c, key)
        info = LS.admission_info(c, LS.answers(c), ipd, fy)
        say("adm", key, "uhid", uh, old=info["uhid"])
        say("adm", key, "doa", doa, old=info["doa"])
    elif a == "still_in":
        _admission(c, key)
        say("adm", key, "still_in", LS.days_ago(-7))
    elif a == "register":
        if v not in ("haan", "nahi") or not key.isdigit() or not LS.has(c, "admissions") or not c.execute("SELECT 1 FROM admissions WHERE id=?", (int(key),)).fetchone():
            raise No("This entry was not found.")
        say("register", key, "same", v)
    elif a == "company":
        if v not in dict(SCHEMES):
            raise No("Please choose the company.")
        r = _bill(c, key)
        if (r[3] or 0) > 0:                                                # Labmate has money on it: only a note, as for the staff
            say("company", key, "class", v, old=r[2], status="open")
        else:
            say("company", key, "class", v, old=r[2], status="changed")
            say("company", key, "set", v, note="her own word")
    elif a == "fix":
        r = c.execute("SELECT kind, key, value, status FROM lab_answer WHERE id=?", (J.as_int(j.get("id")) or 0,)).fetchone()
        if not r or r[0] != "company" or r[3] != "open" or v not in ("seen", "change"):
            raise No("This was answered already.")
        if v == "change" and (_bill(c, r[1])[3] or 0) > 0:
            raise No("Labmate has a receipt on this bill. It is to be corrected in Labmate.")
        c.execute("UPDATE lab_answer SET status=? WHERE id=?", ("changed" if v == "change" else "seen", J.as_int(j.get("id"))))
        if v == "change":
            say("company", r[1], "set", r[2], note="after the staff's note %s" % J.as_int(j.get("id")))
    elif a in ("keep", "take"):
        row = LS.answers(c).get(("bill", key, str(j.get("f") or "")))
        if not row:
            raise No("This was not found.")
        c.execute("UPDATE lab_answer SET status=? WHERE id=?", ("kept" if a == "keep" else "labmate", row["id"]))
    elif a == "discharge":
        ipd, fy, dod = str(j.get("ipd") or ""), str(j.get("fy") or ""), str(j.get("dod") or "")
        if not LS.ISO_RE.match(dod) or dod > t:
            raise No("Please choose the date of discharge.")
        s = LS.summary(c, ipd, fy)
        if not s["bills"]:
            raise No("This admission was not found.")
        if dod < s["bills"][0]["date"][:10]:
            raise No("The discharge cannot be before the first lab bill, %s." % J.dm(s["bills"][0]["date"]))
        c.commit()
        try:
            LS.file_discharge(c, ipd, fy, dod, u)
        except ValueError:
            raise No("This patient is marked as discharged already.")
    elif a == "undo_discharge":
        try:
            LS.cancel_discharge(c, J.as_int(j.get("id")) or 0, u, owner=LS.is_owner(u))
        except ValueError as ex:
            raise No("More than 24 hours have passed. Only Dr Manoj can take it back now." if "24" in str(ex) else "This was taken back already.")
    elif a == "book":
        return _book(c, u, j)
    elif a == "unbook":
        if c.execute("UPDATE lab_booking SET state='cancelled', done_by=?, done_at=? WHERE id=? AND state='open'", (u, J.stamp(), J.as_int(j.get("id")) or 0)).rowcount != 1:
            raise No("This booking is not open any more.")
    elif a == "slip_cancel":
        s = J.norm_num(j.get("slip"))
        if not s or not s.isdigit():
            raise No("This is not a slip number.")
        c.execute("INSERT OR IGNORE INTO lab_slip_cancel (slip_no, who, at, note) VALUES (?,?,?,?)", (s, u, J.stamp(), ""))
    elif a == "book_add":
        n = J.as_int(j.get("first"))
        fam, why = W.new_book_family(n, j.get("fam"), english=True)        # S1614: a number the app does not know -- whose book, picked
        if not fam:
            raise No(why)
        if any(b["first_no"] == n for b in J.books(c)):
            raise No("This book is entered already.")
        c.execute("INSERT INTO lab_book (first_no, last_no, family, since, who, at) VALUES (?,?,?,?,?,?)", (n, n + 99, fam, t, u, J.stamp()))
        c.commit()
        return {"said": "%s, %d to %d." % (fam, n, n + 99)}
    else:
        raise No("Unknown.")
    c.commit()
    return {}


def _book(c, u, j):
    """The Estimate's own booking (lab_journey_web.book): its price, its days, its table. What can be wrong is said here in English first."""
    slot, t = str(j.get("slot") or ""), dt.date.fromisoformat(J.today())
    if slot not in W.SLOT_WORD:
        raise No("Please choose when the sample will be taken.")
    if not isinstance(j.get("items"), list) or not j["items"]:
        raise No("Add a test or a package first.")
    if slot in ("date", "home"):
        try:
            d = dt.date.fromisoformat(str(j.get("date") or ""))
        except ValueError:
            raise No("Please choose the date.")
        if not t <= d <= t + dt.timedelta(days=W.BOOK_AHEAD):
            raise No("The date must be within %d days from today." % W.BOOK_AHEAD)
    if slot != "now" and len(str(j.get("name") or "").strip()) < 2:
        raise No("Please write the name.")
    if j.get("mob") and not re.match(r"^[6-9]\d{9}$", re.sub(r"\D", "", str(j["mob"]))[-10:]):
        raise No("The mobile number has 10 figures.")
    if slot == "home" and len(str(j.get("addr") or "").strip()) < 4:
        raise No("Please write the address.")
    try:
        _bid, day = W.book(c, u, j)
    except ValueError as ex:
        if str(ex) == "charge":
            raise No("Please write the collection charge in rupees, up to ₹5,000.")
        raise No("A rate has changed meanwhile. Open this page again.")
    return {"said": "Booked for %s. Reception sees it under its coming patients." % ("today" if day == J.today() else J.dm(day))}


def api():
    u = LS.user()
    if not BP.may(u):
        return jsonify(ok=False, error="This page is not for this login."), 403
    j = request.get_json(silent=True) if request.is_json else None
    if not isinstance(j, dict):
        return jsonify(ok=False, error="Nothing to save."), 400
    try:
        c = J.con()
    except Exception:                                                      # noqa: BLE001
        return jsonify(ok=False, error="The lab's data could not be opened just now. Please try again in a minute."), 503
    try:
        LSC(c)
        return jsonify(ok=True, **act(c, u, j))
    except No as ex:
        c.rollback()
        return jsonify(ok=False, error=str(ex)), 400
    finally:
        c.close()


def _frame(fn):
    """BP's frame; the staff app's tables made first."""
    def w(c, u):
        LSC(c)
        return fn(c, u)
    w.__name__ = fn.__name__
    return BP._open(w)


changes_page, check_page, prices_page, slips_page, dth_page, one_page, discharge_page, fixes_page = (_frame(f) for f in (_changes, _check, _prices, _slips, _dth, _one, _discharge, _fixes))


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, after lab_bhawna_pages."""
    bp.add_url_rule(CHANGES, "s1446_changes", changes_page)
    bp.add_url_rule(CHECK, "s1446_check", check_page)
    bp.add_url_rule(PRICES, "s1446_prices", prices_page)
    bp.add_url_rule(SLIPS, "s1446_slips", slips_page)
    bp.add_url_rule(DTH, "s1446_dth", dth_page)
    bp.add_url_rule(ONE, "s1446_one", one_page)
    bp.add_url_rule(DISCHARGE, "s1446_discharge", discharge_page)
    bp.add_url_rule(XLSX, "s1446_xlsx", excel)
    bp.add_url_rule(FIXES, "s1446_fixes", fixes_page)
    bp.add_url_rule(DO, "s1446_do", api, methods=["POST"])
    return bp


