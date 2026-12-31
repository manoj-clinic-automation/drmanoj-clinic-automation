#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1768.py <folder of the live files> <to> -- anchored edits; each anchor exactly once, the FROM pin checked."""
import hashlib
import os
import sys

SRC, TO = sys.argv[1], sys.argv[2]
F, PIN = "lab_dthread.py", "00c892fe"
b = open(os.path.join(SRC, F), "rb").read()
assert hashlib.md5(b).hexdigest()[:8] == PIN, "not at " + PIN
s = b.decode("utf-8")


def rep(a, z):
    global s
    assert s.count(a) == 1, "%d times: %s" % (s.count(a), a[:80])
    s = s.replace(a, z)


rep('KIT = "S1766_NK_DTH_SOURCES"', 'KIT = "S1768_NK_DTH_LOOKUP"')
rep('''NOTHING IS PAID BEFORE THE TAP.''', '''S1768 (his 14:09: "the other source could be the DTH monthly Excel sheets ... we have physical slips and the DTH physical register for the cross matching"): GET /finance/lab/dthpay/look, one list to
look up on paper: the stays DTH's monthly sheets or Labmate have and our discharge register has not, and the statement lines still open with what DTH's own sheet says. It reads; it writes nothing.
NOTHING IS PAID BEFORE THE TAP.''')
rep('''def share(m):
''', '''# ------------------------------------------------------------------------------------------------------------ S1768: what is to be looked up on paper
LOOK_FROM = "2024-04-01"
# three lines of the first discharge Excel that did not come over into the register, each marked paid there: (day, rupees)
OLD_PAID = {("2024-04-01", 1350), ("2025-04-02", 1150), ("2025-10-01", 1400)}


def far(a, b):
    g = gap(a, b) if a and b else None
    return 999 if g is None else abs(g)


def sheet_stays(c):
    """DTH's monthly sheets (loaded: stmt_lines), their Ayushman and TPA lines put together into stays: the same name and kind, not more than nine days between two lines."""
    out, live = [], []
    if not J.has(c, "stmt_lines"):
        return out
    rows, mid = c.execute("SELECT name, amount, scheme, substr(date,1,10), file FROM stmt_lines WHERE sheet='CREDIT' AND scheme IN ('ayushman','tpa') AND date>=? ORDER BY date, id", (LOOK_FROM,)).fetchall(), {}
    for r in rows:
        mid.setdefault(r[4], []).append(r[3])
    mid, R = dict((k, sorted(v)[len(v) // 2]) for k, v in mid.items()), []
    for n, v, k, d, w in rows:                                             # a year mistyped in the sheet: the file's own days tell it
        off = round((gap(d, mid[w]) or 0) / 365.0)
        R.append((n, v, k, "%04d%s" % (int(d[:4]) - off, d[4:]) if off else d))
    bills = {}
    for n, d, v, i, y in c.execute("SELECT name, substr(bill_date,1,10), net, ipd_no, fy FROM bills WHERE COALESCE(cancelled,0)=0 AND COALESCE(ipd_no,'')<>'' AND bill_date>=?", (LOOK_FROM,)):
        bills.setdefault((d, round(v or 0)), []).append((fold(n), "i%s|%s" % (P.digits(i), y)))
    for n, v, k, d in sorted(R, key=lambda r: r[3]):
        f = fold(n)
        if not f:
            continue
        ip = set(i for g, i in bills.get((d, round(v or 0)), ()) if alike(f, g) >= .6)
        live = [s for s in live if far(d, s["b"]) <= 9]
        g = next((s for s in live if s["scheme"] == k and alike(s["fold"], f) >= .86), None)
        if g:
            g["b"], g["amt"], g["n"], g["ips"] = d, g["amt"] + (v or 0), g["n"] + 1, g["ips"] | ip
        else:
            g = {"name": n, "fold": f, "scheme": k, "a": d, "b": d, "amt": v or 0, "n": 1, "ips": ip}
            out.append(g)
            live.append(g)
    return out


def has_line(s, by):
    """The register has this stay: the same rupees and days, or the same name and days."""
    a = date.fromisoformat(s["a"])
    for m in sorted(set((a + timedelta(t)).isoformat()[:7] for t in (-28, 0, 28))):
        for y in by.get(m, ()):
            q = alike(s["fold"], y["fold"])
            if q < .5:
                continue
            eq = bool(y["ours"]) and abs(y["ours"] - s["amt"]) <= 1
            near = y["month"] >= "2026-08" and y["month"] in (s["a"][:7], s["b"][:7])                      # from August 2026: one line a patient a month, from DTH's sheets
            if y["doa"] and not near:
                near = -5 <= gap(s["a"], y["doa"]) <= 25 and (not y["dod"] or (gap(y["dod"], s["a"]) or 0) >= -2) or q >= .9 and -2 <= (gap(y["doa"], s["a"]) or 0) and (gap(y["doa"], s["b"]) or 0) <= 2
            elif not y["doa"]:
                near = near or y["month"] in (s["a"][:7], s["b"][:7])
            if near and (q >= .8 or eq) or eq and q >= .8 and far(s["a"], y["doa"] or y["first"]) <= 20:
                return True
    return False


def closest(s, xs):
    """The register's line nearest to it, shown beside it as a help; it is not taken as the same."""
    z = []
    for y in xs:
        d = y["doa"] or y["first"]
        if y.get("in") or not d:
            continue
        g, eq = far(s["a"], d), bool(y["ours"]) and abs(y["ours"] - s["amt"]) <= 1
        q = alike(s["fold"], y["fold"]) if g <= 12 else 0
        if q >= .7 or eq and q >= .45:
            z.append((q + .3 * eq - g / 100.0, y["key"], y))
    return max(z)[2] if z else None


def lookup(c):
    """(the stays with no line in the register, the statement lines still open with what DTH's sheet has)."""
    xs, S, by = pool(c), sheet_stays(c), {}
    for x in xs:
        if not x.get("in"):
            by.setdefault((x["doa"] or x["first"] or x["month"] or "")[:7], []).append(x)
            if not x["doa"] and x["month"] and x["month"] != (x["first"] or "")[:7]:
                by.setdefault(x["month"], []).append(x)
    got, open_ = [], []
    for (i,) in c.execute("SELECT id FROM dthpay_in WHERE gone_at IS NULL AND scheme IS NOT NULL AND month IS NOT NULL ORDER BY month, scheme").fetchall():
        d = load(c, i)
        if d["state"] != "ok":
            continue
        for r in match(d["rows"], xs, d["scheme"], d["month"], d["picks"]):
            if r["x"]:
                got.append((fold(r["name"]), r["doa"], r["x"]["key"]))
            elif r["how"] == "ask" and not d["stmt"]:
                f = fold(r["name"])
                h = [(alike(f, s["fold"]), s) for s in S if r["doa"] and far(s["a"], r["doa"]) <= 8 and gap(s["a"], r["doa"]) >= -3]
                h = [t for t in h if t[0] >= .8 or t[0] >= .55 and abs(t[1]["amt"] - r["amt"]) <= 1]
                h.sort(key=lambda t: (abs(t[1]["amt"] - r["amt"]) <= 1, t[0]), reverse=True)
                open_.append({"i": i, "scheme": d["scheme"], "month": d["month"], "r": r, "sheet": h[0][1] if h else None})
    paid_ = set(k for _, _, k in got) | set(P.paid(c))
    paid_for = lambda f, a: any(-4 <= (99 if gap(a, e) is None else gap(a, e)) <= 12 and alike(f, g) >= .7 for g, e, _ in got if e)                     # noqa: E731
    known = {}
    for x in P.cases(c):
        known.setdefault(P.digits(x["ipd"]), []).append(x)
    for ips in ipds(c).values():
        for i in ips:
            known.setdefault(i, []).append(None)
    have = lambda k, a: k in paid_ or any(y is None or far(y["doa"] or y["month"] + "-15", a) <= 60 for y in known.get(k[1:].split("|")[0], ()))      # noqa: E731
    miss = [dict(s, ipd="", src="sheet") for s in S if s["amt"] > 200 and (s["a"], int(s["amt"])) not in OLD_PAID and not has_line(s, by) and not paid_for(s["fold"], s["a"]) and not any(have(k, s["a"]) for k in s["ips"])]
    for x in P.cases(c, True):                                             # Labmate's stays, by the whole stay on DTH's sheet where it has one
        a = x["doa"][:10]
        if not x.get("in") or a < LOOK_FROM or x["key"] in paid_ or not (x["ours"] or 0) or (a, int(x["ours"])) in OLD_PAID or have(x["key"], a):
            continue
        f = fold(x["name"])
        last = (c.execute("SELECT last_bill FROM admissions_labmate WHERE ipd_no=? AND fy=?", (x["ipd"], x["fy"])).fetchone() or ("",))[0] or a
        if far(last, J.today()) <= 10:                                     # in the hospital, or just home
            continue
        k = {"name": x["name"], "fold": f, "scheme": x["scheme"], "a": a, "b": last[:10], "amt": x["ours"], "n": 0, "ipd": x["ipd"], "src": "lab"}
        on = [s for s in S if -9 <= gap(a, s["a"]) and gap(last[:10], s["b"]) <= 9 and (x["key"] in s["ips"] or alike(f, s["fold"]) >= .8)]
        for s in miss:
            if s["src"] == "sheet" and any(s["a"] == o["a"] and s["fold"] == o["fold"] for o in on):
                s["ipd"], s["src"] = x["ipd"], "both"
        if on or has_line(k, by) or paid_for(f, a):
            continue
        miss.append(k)
    for s in miss:
        s["near"] = closest(s, xs)
    miss.sort(key=lambda s: (s["a"], s["name"]))
    return miss, open_


def look(c, u):
    en = P.eng(u)
    T = (lambda h, e: e) if en else (lambda h, e: h)                       # noqa: E731
    ensure(c)
    miss, op = lookup(c)
    span = lambda a, b: P.dm(a) + (" → " + P.dm(b) if b != a else "")      # noqa: E731
    seen = {"sheet": T("DTH की महीने की sheet में", "On DTH's monthly sheet"), "lab": T("सिर्फ़ Labmate में", "In Labmate only"), "both": T("DTH की sheet और Labmate में", "On DTH's sheet and in Labmate")}
    pen = "<td class=pen data-l='%s'></td>" % T("रजिस्टर में क्या मिला", "Found in the register")
    h = "<style>.pen{min-width:170px;border-bottom:1px solid #7C8F88}@media print{.tb,.np,.hd{display:none!important}table{font-size:11px}tr{break-inside:avoid}}</style><section id=lookup><h2>%s · %d, ₹ %s</h2><div class=sm>%s</div><div class='f np'><button class=b onclick='window.print()'>%s</button></div>" % (
        T("जो केस हमारे discharge register में नहीं हैं", "Stays with no line in our discharge register"), len(miss), P.inr(sum(s["amt"] for s in miss)),
        T("अस्पताल की slip और DTH के रजिस्टर में देखें: ये मरीज़ Ayushman / TPA में था या नहीं, और पैसा किस महीने आया।", "To look up in the hospital's slips and DTH's register: was it an Ayushman / TPA stay, and in which month was it paid."), T("प्रिंट", "Print"))
    rows = "".join("<tr class=cd><td class=wd>%d. <b>%s</b></td><td data-l='%s'>%s</td><td data-l=IPD>%s</td><td data-l='%s'>%s</td><td class=r data-l='₹'>%s</td><td class=wd>%s%s</td>%s</tr>" % (
        n + 1, esc(s["name"]), T("किस्म", "Kind"), P.SCHEMES[s["scheme"]], esc(s["ipd"] or "—"), T("जाँच के दिन", "Days of the tests"), span(s["a"], s["b"]), P.inr(s["amt"]), seen[s["src"]], "<div class=sm>%s: %s · IPD %s · %s · ₹ %s</div>" % (T("Register में मिलता-जुलता", "Closest in our register"), esc(s["near"]["name"]), esc(s["near"]["ipd"] or "—"), P.dm(s["near"]["doa"] or s["near"]["first"]), P.inr(s["near"]["ours"])) if s["near"] else "", pen) for n, s in enumerate(miss))
    hd = lambda *w: "<div class=w><table class=cards><thead><tr>%s</tr></thead><tbody>" % "".join("<th>%s</th>" % x for x in w)                    # noqa: E731
    h += (hd("Patient", T("किस्म", "Kind"), "IPD", T("जाँच के दिन", "Days of the tests"), "₹", T("कहाँ दिखा", "Seen where"), T("रजिस्टर में क्या मिला", "Found in the register")) + rows + "</tbody></table></div>" if miss else "<div class=ok>%s</div>" % T("कोई नहीं।", "None.")) + "</section>"
    h += "<section id=openlines><h2>%s · %d, ₹ %s</h2><div class=sm>%s</div>" % (T("Statement की जो लाइनें बतानी हैं", "Statement lines still to answer"), len(op), P.inr(sum(o["r"]["amt"] for o in op)),
                                                                                T("DTH ने पैसा दे दिया है। सिर्फ़ ये देखना है कि कौन-सा केस है।", "DTH has paid these. Only which case it is, is to be found."))
    rows = ""
    for n, o in enumerate(op):
        r, s = o["r"], o["sheet"]
        w = "—" if not s else "%s · %s · %s · ₹ %s%s" % (esc(s["name"]), P.SCHEMES[s["scheme"]], span(s["a"], s["b"]), P.inr(s["amt"]), " <span class=ok>%s</span>" % T("रक़म बराबर", "same rupees") if abs(s["amt"] - r["amt"]) <= 1 else " <span class=bad>%s</span>" % T("रक़म अलग", "another amount"))
        rows += "<tr class=cd><td class=wd>%d. <b>%s</b></td><td data-l=Statement><a href='%s/in/see?id=%d'>%s · %s</a></td><td data-l='%s'>%s</td><td class=r data-l='₹'>%s</td><td class=wd>%s</td>%s</tr>" % (
            n + 1, esc(r["name"]), P.BASE, o["i"], P.SCHEMES.get(o["scheme"], "—"), P.mn(o["month"]), T("भर्ती", "Admitted"), P.dm(r["doa"]) if r["doa"] else "—", P.inr(r["amt"]), w, pen)
    h += (hd("Patient", "Statement", T("भर्ती", "Admitted"), "₹", T("DTH की महीने की sheet में", "On DTH's monthly sheet"), T("रजिस्टर में क्या मिला", "Found in the register")) + rows + "</tbody></table></div>" if op else "<div class=ok>%s</div>" % T("कोई नहीं।", "None.")) + "</section>"
    h += "<section class=np><div class=sm>%s</div><a class=b href='%s/old'>%s</a></section>" % (T("पुराने unpaid केस अलग पेज पर हैं।", "The old unpaid cases are on their own page."), P.BASE, T("पुराने केस", "Old cases"))
    return P.shell(en, "To look up", "/look", h, u)


def share(m):
''')
rep('from datetime import date\n', 'from datetime import date, timedelta\n')
rep('''    bp.add_url_rule(P.BASE + "/in/see", "s1763_see", P.frame(see))''', '''    bp.add_url_rule(P.BASE + "/in/see", "s1763_see", P.frame(see))
    bp.add_url_rule(P.BASE + "/look", "s1768_look", P.frame(look))
    top = P.TOP
    P.TOP = lambda c, u, T: (top(c, u, T) if top else "") + "<section><h2>%s</h2><div class=f><span>%s</span><a class='b g' href='%s/look'>%s</a></div></section>" % (
        T("काग़ज़ में देखने की सूची", "To look up on paper"), T("जो केस register में नहीं, और statement की जो लाइनें बाकी हैं", "Stays missing from the register, and the statement lines still open"), P.BASE, T("खोलें", "Open"))''')
os.makedirs(TO, exist_ok=True)
open(os.path.join(TO, F), "wb").write(s.encode("utf-8"))
print(F, PIN, "->", hashlib.md5(s.encode("utf-8")).hexdigest()[:8])
