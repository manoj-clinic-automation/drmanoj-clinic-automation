#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1764.py <folder of the live files> <to> -- anchored edits; each anchor exactly once, the FROM pin checked."""
import hashlib
import os
import sys

SRC, TO = sys.argv[1], sys.argv[2]
F, PIN = "lab_dthread.py", "2d9fb8ba"
b = open(os.path.join(SRC, F), "rb").read()
assert hashlib.md5(b).hexdigest()[:8] == PIN, "not at " + PIN
s = b.decode("utf-8")


def rep(a, z):
    global s
    assert s.count(a) == 1, "%d times: %s" % (s.count(a), a[:80])
    s = s.replace(a, z)


rep('KIT = "S1763_NK_DTH_MATCH"', 'KIT = "S1764_NK_DTH_DATES"')
rep("NOTHING IS PAID BEFORE THE TAP.", '''S1764 (his 11:25: "it could be Ramvati from the previous year also. Have you confirmed these things?"): the discharge list from August has no IPD and no day of admission, so one stay stood twice, once in
Labmate's admitted list and once among the discharges; the two are joined into one here. The day must agree, both days are shown beside each other, and the other stays of that name are listed.
NOTHING IS PAID BEFORE THE TAP.''')
i, j = s.index("def day_of(r, x):"), s.index("def match(rows, xs, scheme, m, picks):")
s = s[:i] + '''def day_of(r, x, m=""):
    """2 = the same admission by its day, 1 = it fits, .5 = it may, 0 = it does not, None = nothing to go by. m = the statement's month."""
    if not r["doa"]:
        return None
    o = gap(x["dod"], r["doa"])
    if o is not None and o < 0 and x["dod"][:4] >= "2020":                 # gone home before this admission (a year like 2006 is a slip of the pen)
        return 0
    d = gap(x["doa"], r["doa"])
    if d is not None and not x.get("in"):
        return 2 if abs(d) <= 1 else 1 if abs(d) == 2 else 0
    f = gap(x.get("first") or "", r["doa"])
    if f is not None:                                                      # the first lab bill: on the day, or soon after
        return 1 if -1 <= f <= 3 else .5 if 3 < f <= 12 else 0
    if r["dod"] and x["dod"]:
        return 2 if abs(gap(x["dod"], r["dod"]) or 0) <= 1 else 0
    return 0 if x["month"] and not r["doa"][:7] <= x["month"] <= (m or "9999") else None


def later(r, x, m=""):
    """Admitted after the statement's day: this cannot be the stay it paid for."""
    d = x["doa"] or x.get("first") or ""
    return (gap(d, r["doa"]) or 0) > (12 if x.get("in") or not x["doa"] else 2) if d and r["doa"] else bool(m and x["month"] > m)


def months(a, b):
    return (int(a[:4]) - int(b[:4])) * 12 + int(a[5:7]) - int(b[5:7])


def ipds(c):
    """{case: its IPDs}, as found on the backlog page (lab_register) from the slips and the statements."""
    try:
        import lab_register as G                                           # noqa: PLC0415
        return dict(("x%d" % i, f["ips"]) for i, f in (G.fixes(c) or {}).items() if f["st"] or f["closed"])
    except Exception as ex:                                                # noqa: BLE001 -- then the name joins them
        print("lab_dthread: no IPDs from the backlog: %r" % ex, file=sys.stderr)
        return {}


def same_amt(x, v, sh):
    """The rupees are our bill of this stay, or our share of it."""
    return any(o and min(abs(o - v), abs(o * sh - v)) <= 1 for o in (x["ours"], x.get("alt")))


def pool(c):
    """Every stay once, and as the list of what DTH owes has it: the discharge stands, joined to its own admission in Labmate's list by the IPD found on the backlog page, else by name, month and rupees."""
    st, fb = P.said(c), firsts(c)
    out, full = [], P.cases(c, True)
    days, owed = dict((x["key"], x) for x in full), P.cases(c)
    for x in owed:
        for k in ("doa", "dod"):
            x[k] = x[k] or days.get(x["key"], x)[k]
    for x in owed + [x for x in full if x.get("in")]:
        s = st.get(x["key"])
        out.append(dict(x, st=s, fold=fold(x["name"]), first=x["doa"] if x.get("in") else fb.get((P.digits(x["ipd"]), x["fy"]), ""), done=(s or {}).get("state") == "paid"))
    by = dict(((P.digits(x["ipd"]), x["fy"]), x) for x in out if x.get("in"))
    ips = ipds(c)
    for a in out:
        own = [by[k] for k in ((q, a["fy"]) for q in ips.get(a["key"], ())) if k in by and by[k] is not a]
        if own:
            a.update(first=min(b["doa"] for b in own), alt=sum(b["ours"] or 0 for b in own), done=a["done"] or any(b["done"] for b in own), one=1)
            for b in own:
                b["same"] = 1
    out = [x for x in out if not x.get("same")]
    A = [x for x in out if not x.get("in") and not x["first"] and (x["doa"] or x["month"])]
    B, near = [x for x in out if x.get("in") and x["doa"]], []
    for a in A:
        for b in B:
            if a["doa"]:
                if not -1 <= (gap(b["doa"], a["doa"]) if gap(b["doa"], a["doa"]) is not None else 99) <= 5:
                    continue
            elif not 0 <= months(a["month"], b["doa"]) <= 2:
                continue
            v = alike(a["fold"], b["fold"])
            if v >= .85:
                near.append((bool(a["ours"]) and abs(a["ours"] - (b["ours"] or 0)) <= 1 and a["scheme"] == b["scheme"], v, a, b))
    gone = set()
    for eq in (True, False):                                               # equal rupees first; then one name alone on both sides
        t = [n for n in near if n[0] == eq and n[2]["key"] not in gone and n[3]["key"] not in gone and (eq or (n[1] >= .92 and n[2]["scheme"] == n[3]["scheme"]))]
        for _, v, a, b in t:
            if sum(1 for n in t if n[2] is a) == 1 and sum(1 for n in t if n[3] is b) == 1:
                gone |= {a["key"], b["key"]}
                a.update(first=b["doa"], ipd=a["ipd"] or b["ipd"], done=a["done"] or b["done"], alt=b["ours"], one=1)
                b["same"] = 1
    for _, v, a, b in near:                                                # two of a name that could not be told apart: never decided by itself
        if b["key"] not in gone:
            b["may"] = 1
            if a["key"] not in gone:
                a["may"] = 1
    return [x for x in out if not x.get("same")]


''' + s[j:]
rep('''            d = day_of(r, x)
            if not (a or d == 2 or (d and f and x["fold"] and f[0][:1] == x["fold"][0][:1])):
                continue
            s = alike(f, x["fold"])
''', '''            if later(r, x, m):
                continue
            d = day_of(r, x, m)
            if not (a or d == 2 or (f and x["fold"] and f[0][:1] == x["fold"][0][:1])):
                continue
            s = alike(f, x["fold"])
''')
rep('''            if d == 0 and not (a and s >= .9):
                continue
            ok = (a and d and s >= .6) or (d == 2 and s >= .85) or (a and d is None and s >= .85)
''', '''            if (d == 0 or (d is None and not a)) and s < .85:
                continue
            ok = not x.get("may") and ((a and (d or 0) >= 1 and s >= .6) or (d == 2 and s >= .85) or (a and d is None and s >= .9))
''')
rep('''        L.sort(key=lambda t: (-t[1], t[4]["key"]))
''', '''        L.sort(key=lambda t: (-t[1], t[4]["key"]))
        O = [t for t in L if t[3] == 0 and (not t[2] or t[4]["xl"] or t[4]["done"])]                  # other stays of this name: told, not offered
        L = [t for t in L if t not in O]
''')
rep('out.append(dict(r, n=n, L=L, how="ask", x=None))', 'out.append(dict(r, n=n, L=L, O=sorted(O, key=lambda t: t[4]["doa"] or t[4]["month"], reverse=True)[:8], how="ask", x=None))')

rep('a = bool(x["ours"]) and min(abs(x["ours"] - r["amt"]), abs(x["ours"] * sh - r["amt"])) <= 1', 'a = same_amt(x, r["amt"], sh)')
rep('off = x and not (x["ours"] and min(abs(x["ours"] - r["amt"]), abs(x["ours"] * share(d["month"]) - r["amt"])) <= 1)', 'off = x and not same_amt(x, r["amt"], share(d["month"]))')
rep('L.append((bool(ok) and not x["done"] and', 'L.append((bool(ok) and not x["done"] and not x.get("dropped") and')

# ---- the page: both days beside each other
rep('def see(c, u):\n', '''def our_day(x, r, T):
    """Our day of this stay, and how it stands to the statement's."""
    d = x["doa"] if x["doa"] and not x.get("in") else x.get("first") or ""
    if not d:
        return "<span class=bad>%s</span>" % T("हमारे पास भर्ती की तारीख़ नहीं", "no admission date with us")
    w = (T("भर्ती %s", "admitted %s") if x["doa"] and not x.get("in") else T("पहला बिल %s", "first bill %s")) % P.dm(d)
    g = gap(d, r["doa"]) if r["doa"] else None
    if g is None:
        return w
    return w + (" ✓" if abs(g) <= 1 else " <span class=%s>(%s)</span>" % ("sm" if abs(g) <= 3 else "bad", (T("statement से %d दिन बाद", "%d days after the statement's") if g > 0 else T("statement से %d दिन पहले", "%d days before the statement's")) % abs(g)))


def see(c, u):
''')
rep('''T("भर्ती %s", "admitted %s") % P.dm(x["doa"]) if x["doa"] and not x.get("in") else T("पहला बिल %s", "first bill %s") % (P.dm(x["first"]) if x["first"] else "—"),
                T("अभी डिस्चार्ज नहीं", "not discharged yet") if x.get("in") else T("डिस्चार्ज %s", "discharged %s") % (P.dm(x["dod"]) if x["dod"] else "—")''',
    '''our_day(x, r, T),
                T("डिस्चार्ज नहीं लिखा", "no discharge written") if x.get("in") else T("डिस्चार्ज %s", "discharged %s") % (P.dm(x["dod"]) if x["dod"] else P.mn(x["month"]) if x["month"] else "—")''')
rep('''tap or "<div class=sm>%s</div>" % T("मिलता-जुलता कोई केस नहीं मिला।", "No case like it was found."),''',
    '''(tap or "<div class=sm>%s</div>" % T("मिलता-जुलता कोई केस नहीं मिला।", "No case like it was found.")) + others(r, T),''')
rep('def our_day(x, r, T):\n', '''def others(r, T):
    """The other stays of this name, of any year: why they are not offered."""
    if not r["O"]:
        return ""
    return "<details><summary class=sm style='cursor:pointer;min-height:36px'>%s</summary>%s</details>" % (T("इसी नाम के और केस: %d (तारीख़ नहीं मिलती)", "Other stays of this name: %d (the dates do not agree)") % len(r["O"]), "".join(
        "<div class=sm>%s · %s · ₹ %s · %s</div>" % (esc(x["name"]), P.dm(x["doa"]) if x["doa"] else P.mn(x["month"]) if x["month"] else "—", P.inr(x["ours"]), T("पैसा आ चुका", "paid") if x["xl"] or x["done"] else T("पैसा बाक़ी", "not paid")) for _, _, _, _, x in r["O"]))


def our_day(x, r, T):
''')
rep('''"<b>%s</b><div class=sm>IPD %s · ₹ %s%s</div>" % (esc(x["name"]), esc(x["ipd"] or "—"), P.inr(x["ours"]),''', '''"<b>%s</b><div class=sm>IPD %s · %s · ₹ %s%s</div>" % (esc(x["name"]), esc(x["ipd"] or "—"), our_day(x, r, T), P.inr(x["ours"]),''')
rep('''"<b>%s</b><div class=sm>IPD %s · ₹ %s%s · %s</div>" % (
            esc(x["name"]), esc(x["ipd"] or "—"), P.inr(x["ours"]),''', '''"<b>%s</b><div class=sm>IPD %s · %s · ₹ %s%s · %s</div>" % (
            esc(x["name"]), esc(x["ipd"] or "—"), our_day(x, r, T), P.inr(x["ours"]),''')
os.makedirs(TO, exist_ok=True)
open(os.path.join(TO, F), "wb").write(s.encode("utf-8"))
print(F, PIN, "->", hashlib.md5(s.encode("utf-8")).hexdigest()[:8])
