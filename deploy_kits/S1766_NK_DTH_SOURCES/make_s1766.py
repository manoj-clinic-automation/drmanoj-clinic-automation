#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1766.py <folder of the live files> <to> -- anchored edits; each anchor exactly once, the FROM pin checked."""
import hashlib
import os
import sys

SRC, TO = sys.argv[1], sys.argv[2]
F, PIN = "lab_dthread.py", "05ccd447"
b = open(os.path.join(SRC, F), "rb").read()
assert hashlib.md5(b).hexdigest()[:8] == PIN, "not at " + PIN
s = b.decode("utf-8")


def rep(a, z):
    global s
    assert s.count(a) == 1, "%d times: %s" % (s.count(a), a[:80])
    s = s.replace(a, z)


rep('KIT = "S1765_NK_DTH_READ"', 'KIT = "S1766_NK_DTH_SOURCES"')
rep('''def match(rows, xs, scheme, m, picks):''', '''class Stays(list):
    """The stays, and the lab bills of the last two years with them."""
    bills = ()


MON3 = dict((w, n + 1) for n, w in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()))


def marked(x):
    """The month whose statement paid this stay, by the discharge Excel: '2026-07', or ''."""
    q = re.match(r"([A-Z][a-z]{2})-(\\d\\d)$", x["xl"] or "")
    return "20%s-%02d" % (q.group(2), MON3[q.group(1)]) if q and q.group(1) in MON3 else ""


def bill_days(c):
    """{case: the day of its first lab bill}, for the lines the discharge Excel took from DTH's monthly statement: it has their bill days, not the admission."""
    out = {}
    if J.has(c, "admissions"):
        for i, w, mon in c.execute("SELECT id, bill_dates, month FROM admissions WHERE COALESCE(bill_dates,'')<>''").fetchall():
            q = re.match(r"(\\d\\d)-(\\d\\d)", w)
            if q and re.match(r"20\\d\\d-\\d\\d", mon or ""):
                out["x%d" % i] = "%s-%s-%s" % (mon[:4], q.group(2), q.group(1))
    return out


def near_bills(xs, name, doa):
    f, near = fold(name), []
    for g, d, net, ref in getattr(xs, "bills", ()):
        k = gap(d, doa)
        if k is not None and -2 <= k <= 14 and alike(f, g) >= .75:
            near.append((d, net, ref))
    return sorted(near)


def bills_of(xs, name, doa, amt):
    """The lab bills of this name, from the admission on, that together are the statement's rupees: [(day, rupees, number)], the fewest; or []."""
    near = near_bills(xs, name, doa)
    for k in range(1, min(6, len(near[:10])) + 1):
        for t in itertools.combinations(near[:10], k):
            if abs(sum(b[1] for b in t) - amt) <= 1 and (gap(t[0][0], doa) or 0) <= 6:
                return list(t)
    return []


def by_sources(out, xs, used, scheme, m, sh):
    """What the first look left open, by what the sources say: the month the discharge Excel has it paid in; the discharge day; the day of the lab bill; the lab's own bills that make the rupees.
    One stay for one line, and only when no other stay answers as well. Days more than three apart are matched only on the Excel's own mark or the discharge day; else it is asked."""
    start = lambda x: x["doa"] if x["doa"] and not x.get("in") else x.get("first") or x["doa"]                  # noqa: E731
    spent = set()

    def fits(why, r, x, s):
        k = gap(start(x), r["doa"])
        if r["dod"] and x["dod"] and abs(gap(x["dod"], r["dod"]) or 0) > 3:
            return False
        if why == "excel":
            return marked(x) == m and same_amt(x, r["amt"], sh) and (s >= .8 or (s >= .5 and k is not None and abs(k) <= 1))
        if marked(x) not in ("", m) or (x["xl"] and not marked(x)):
            return False
        if why == "home":
            return bool(r["dod"]) and x["dod"] == r["dod"] and s >= .85 and same_amt(x, r["amt"], sh)
        if why == "bill":
            return s >= .8 and same_amt(x, r["amt"], sh) and k is not None and -2 <= k <= 3
        return s >= .75 and k is not None and -3 <= k <= 3 and (same_amt(x, r["amt"], sh) or (r.get("all") and (x["ours"] or 0) > r["amt"]))
    for why in ("home", "excel", "bill", "bills"):
        want = {}
        for r in out:
            if r["how"] != "ask" or r.get("hold"):
                continue
            f = fold(r["name"])
            if why == "bills":
                r["bl"] = [b for b in bills_of(xs, r["name"], r["doa"], r["amt"]) if b[2] not in spent] if r["doa"] else []
                if abs(sum(b[1] for b in r["bl"]) - r["amt"]) > 1:
                    r["bl"] = []
                    continue
                r["all"] = abs(sum(b[1] for b in near_bills(xs, r["name"], r["doa"]) if b[0] <= r["bl"][-1][0]) - r["amt"]) <= 1      # every bill up to that day, none passed over
            G = [x for x in xs if x["key"] not in used and not x["done"] and not x.get("dropped") and (scheme == "both" or x["scheme"] == scheme) and fits(why, r, x, alike(f, x["fold"]))]
            if why == "bills" and len(G) > 1:                              # the one whose rupees are the statement's
                G = [x for x in G if same_amt(x, r["amt"], sh)]
            if len(G) == 1:
                want.setdefault(G[0]["key"], []).append((r, G[0]))
        for k, w in want.items():
            if len(w) == 1:
                w[0][0].update(how="sure", x=w[0][1], why=why)
                used.add(k)
                spent |= set(b[2] for b in w[0][0].get("bl") or ())


def match(rows, xs, scheme, m, picks):''')
rep('''    return [x for x in out if not x.get("same")]
''', '''    out, bd = Stays(x for x in out if not x.get("same")), bill_days(c)
    for x in out:
        if not x["doa"] and not x["first"]:
            x["first"] = bd.get(x["key"], "")
    if J.has(c, "bills"):
        out.bills = [(fold(n), (d or "")[:10], net, "%s|%s" % (a, r)) for a, r, n, d, net in c.execute("SELECT source, refno, name, bill_date, net FROM bills WHERE net>0 AND COALESCE(cancelled,0)=0 AND bill_date>=date('now','-730 days')")]
    return out
''')
rep('''    for r in out:                                                          # what to offer''', '''    by_sources(out, xs, used, scheme, m, sh)
    for r in out:                                                          # what to offer''')
rep('import hashlib\n', 'import hashlib\nimport itertools\n')
rep('''def others(r, T):''', '''def why_so(r, T):
    """What told this line's case, when it was not the day and the rupees by themselves."""
    w = {"excel": ("Discharge Excel में इसी महीने paid लिखा है", "marked paid for this month in the discharge Excel"), "home": ("डिस्चार्ज की तारीख़ और रक़म से", "by the discharge day and the rupees"),
         "bill": ("Lab bill की तारीख़ और रक़म से", "by the day of the lab bill and the rupees")}.get(r.get("why"))
    return "<div class=sm>%s</div>" % (T(*w) if w else in_labmate(r, T)) if r.get("why") else ""


def in_labmate(r, T):
    return T("Labmate के bill से: %s", "by Labmate's bills: %s") % ", ".join("%s ₹ %s" % (P.dm(b[0]), P.inr(b[1])) for b in r["bl"])


def others(r, T):''')
rep('''T("मिलता-जुलता कोई केस नहीं मिला।", "No case like it was found.")) + others(r, T),''', '''T("मिलता-जुलता कोई केस नहीं मिला।", "No case like it was found.")) + ("<div class=ok>%s</div>" % in_labmate(r, T) if r.get("bl") else "") + others(r, T),''')
rep('''T("रक़म अलग", "another amount") if off else "", P.standing(dict(x, st=None), en))''', '''T("रक़म अलग", "another amount") if off else "", P.standing(dict(x, st=None), en)) + why_so(r, T)''') if s.count('''T("रक़म अलग", "another amount") if off else "", P.standing(dict(x, st=None), en))''') == 1 else None
os.makedirs(TO, exist_ok=True)
open(os.path.join(TO, F), "wb").write(s.encode("utf-8"))
print(F, PIN, "->", hashlib.md5(s.encode("utf-8")).hexdigest()[:8], "why shown", s.count("why_so(r, T)"))
