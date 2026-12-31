#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1769.py <folder of the live files> <to> -- anchored edits of lab_dthread.py; each anchor exactly once, the FROM pin checked. lab_dthlook.py is new and stands in to/ as written."""
import hashlib
import os
import sys

SRC, TO = sys.argv[1], sys.argv[2]
F, PIN = "lab_dthread.py", "1f805396"
b = open(os.path.join(SRC, F), "rb").read()
assert hashlib.md5(b).hexdigest()[:8] == PIN, "not at " + PIN
s = b.decode("utf-8")


def rep(a, z):
    global s
    assert s.count(a) == 1, "%d times: %s" % (s.count(a), a[:80])
    s = s.replace(a, z)


def cut(a, e, z):
    """From a up to e (e stays) becomes z."""
    global s
    assert s.count(a) == 1 and s.count(e) == 1, (s.count(a), s.count(e), a[:60])
    i, j = s.index(a), s.index(e)
    assert i < j
    s = s[:i] + z + s[j:]


rep('KIT = "S1768_NK_DTH_LOOKUP"', 'KIT = "S1769_NK_DTH_PAPER"')
rep('one list to\nlook up on paper: the stays', 'one list to\nlook up on paper (its page is lab_dthlook since S1769; what stands on it is told here, by lookup): the stays')
rep('It reads; it writes nothing.\n', '''It reads; it writes nothing.
S1769 (his 14:35: "some cases which I think they nearly match"): a line that DTH's own monthly sheet has with the same rupees is matched to the register's line of that sheet stay (by_sheet); one stay that the
register has in two lines ("x1+x2"), and a line that is a part of a stay another line of the same statement pays the rest of ("*x1"), too.
''')
# the matching
rep('''    if J.has(c, "bills"):
        out.bills =''', '''    out.sheet = sheet_stays(c)
    if J.has(c, "bills"):
        out.bills =''')
rep('''    bills = ()
''', '''    bills = ()
    sheet = ()                                                             # S1769: DTH's monthly sheets, put together into stays
''')
rep('''def match(rows, xs, scheme, m, picks):
''', '''start_of = lambda x: x["doa"] if x["doa"] and not x.get("in") else x.get("first") or x["doa"]              # noqa: E731
is_amt = lambda a, b: bool(a) and abs(a - b) <= 1                          # noqa: E731
WHY = {"sheet": ("DTH की महीने की sheet में यही मरीज़, यही दिन, यही ₹; register की लाइन उसी से बनी है", "DTH's own monthly sheet has this patient, these days and the same rupees, and so has the register"),
       "split": ("Register में ये केस दो लाइन में लिखा है; दोनों मिलाकर यही ₹", "The register has this stay in two lines; together they are these rupees"),
       "part": ("एक ही केस का पैसा statement में दो लाइन में है; दोनों मिलाकर register के ₹", "The statement pays one stay in two lines; together they are the register's rupees"),
       "date": ("Sheet में तारीख़ ग़लत लिखी गई; सही तारीख़ पर register में ये केस है", "A date was mistyped in DTH's sheet; on its right date the register has this stay"),
       "wait": ("DTH की इस महीने की sheet अभी नहीं आई; उसके आने पर देखा जाएगा", "DTH's sheet for these days has not come yet; it will be checked when it does")}


def by_sheet(out, xs, used, scheme):
    """What is still open, by DTH's own monthly sheet: the whole stay there has the statement's rupees, and the register has a line of the same name, days and rupees. One for one, else it is asked."""
    want = {}
    for r in out:
        if r["how"] != "ask" or r.get("hold") or not r["doa"]:
            continue
        f = fold(r["name"])
        S = [s for s in xs.sheet if -3 <= (gap(s["a"], r["doa"]) if gap(s["a"], r["doa"]) is not None else 99) <= 10 and is_amt(s["amt"], r["amt"]) and alike(f, s["fold"]) >= .75]
        free = [x for x in xs if not x.get("in") and x["key"] not in used and not x["done"] and not x["xl"] and not x.get("dropped") and x["ours"] and start_of(x)]
        if len(S) == 1:
            s = S[0]
            G = [x for x in free if is_amt(x["ours"], r["amt"]) and gap(start_of(x), s["a"]) >= -5 and gap(start_of(x), s["b"]) <= 3 and alike(s["fold"], x["fold"]) >= .8 and (scheme in ("both", x["scheme"]) or alike(f, x["fold"]) >= .9)]
            if len(G) == 1:
                want.setdefault(G[0]["key"], []).append((r, G, "sheet"))
                continue
            H = [q for q in out if q["how"] in ("sure", "said") and q["x"] and not q.get("also") and is_amt(q["x"]["ours"], q["amt"] + r["amt"]) and alike(f, q["x"]["fold"]) >= .85 and alike(f, fold(q["name"])) >= .85
                 and s["a"][:7] == (start_of(q["x"]) or q["x"]["month"])[:7]]
            if len(H) == 1 and not G:
                want.setdefault("*" + H[0]["x"]["key"], []).append((r, [H[0]["x"]], "part"))
                continue
        N = [x for x in free if -1 <= gap(start_of(x), r["doa"]) <= 10 and P.digits(x["ipd"]) and alike(f, x["fold"]) >= .7]
        D = [t for t in itertools.combinations(N, 2) if is_amt(t[0]["ours"] + t[1]["ours"], r["amt"]) and t[0]["ipd"] == t[1]["ipd"] and start_of(t[0]) == start_of(t[1]) and max(alike(f, x["fold"]) for x in t) >= .9]
        if len(D) == 1:
            want.setdefault(D[0][0]["key"], []).append((r, sorted(D[0], key=lambda x: -alike(f, x["fold"])), "split"))
    for k, w in want.items():
        if len(w) == 1 and not any(x["key"] in used for x in w[0][1] if w[0][2] != "part"):
            r, G, why = w[0]
            r.update(how="sure", x=G[0], why=why)
            if why == "split":
                r["also"] = G[1:]
            used |= set(x["key"] for x in G)


def picked(v, byk, used):
    """A person's answer as cases: 'x1'; 'x1+x2', one stay in two lines of the register; '*x1', a part of a stay another line pays too. [] = it does not hold any more."""
    part = v.startswith("*")
    ks = v.lstrip("*").split("+")
    return [byk[k] for k in ks] if len(ks) <= 2 and len(set(ks)) == len(ks) and all(k in byk and not byk[k]["done"] and (part or k not in used) for k in ks) else []


def match(rows, xs, scheme, m, picks):
''')
rep('''        elif v in byk and v not in used and not byk[v]["done"]:
            r["how"], r["x"] = "said", byk[v]
            used.add(v)
''', '''        elif v and picked(v, byk, used):
            G = picked(v, byk, used)
            r["how"], r["x"], r["also"] = "said", G[0], G[1:]
            used |= set(x["key"] for x in G)
''')
rep('''    by_sources(out, xs, used, scheme, m, sh)
    for r in out: ''', '''    by_sources(out, xs, used, scheme, m, sh)
    by_sheet(out, xs, used, scheme)
    for r in out: ''')
rep('''        if k not in ("", "none", "ask") and not any(x["key"] == k and not x["done"] for x in pool(c)):
''', '''        if k not in ("", "none", "ask") and not picked(k, dict((x["key"], x) for x in pool(c)), set()):
''')
rep('''            P.put_line(c, u, r["x"] or {"name": r["name"][:60]}, "paid", on, r["amt"], st, "" if r["x"] else "not with us")
''', '''            for x in r.get("also") or ():                                  # S1769: one stay in two lines of the register: each with its own rupees, together the statement's
                P.put_line(c, u, x, "paid", on, x["ours"], st, "")
            P.put_line(c, u, r["x"] or {"name": r["name"][:60]}, "paid", on, round(r["amt"] - sum(x["ours"] for x in r.get("also") or ()), 2), st, "" if r["x"] else "not with us")
''')
rep('''    return "<div class=sm>%s</div>" % (T(*w) if w else in_labmate(r, T)) if r.get("why") else ""
''', '''    w = w or WHY.get(r.get("why"))
    more = "".join("<div><b>%s</b> <span class=sm>· ₹ %s</span></div>" % (esc(x["name"]), P.inr(x["ours"])) for x in r.get("also") or ())
    return more + ("<div class=sm>%s</div>" % (T(*w) if w else in_labmate(r, T)) if r.get("why") else "")
''')
rep('''        off = x and not same_amt(x, r["amt"], share(d["month"]))
''', '''        off = x and not r.get("also") and r.get("why") != "part" and not same_amt(x, r["amt"], share(d["month"]))
''')
# DTH's sheets: a month mistyped, kept between two looks
rep('''def sheet_stays(c):
''', '''_sheet = {}


def sheet_stays(c):
    """sheet_read, kept while the sheets and the bills are the same."""
    if not J.has(c, "stmt_lines"):
        return []
    k = [c.execute("PRAGMA database_list").fetchone()[2]] + [c.execute(q).fetchone() for q in ("SELECT COUNT(*), MAX(id), SUM(amount) FROM stmt_lines", "SELECT COUNT(*), SUM(net), SUM(COALESCE(cancelled,0)), COUNT(ipd_no) FROM bills")]
    if _sheet.get("k") != k:
        _sheet.update(S=sheet_read(c), k=k)
    return _sheet["S"]


def sheet_read(c):
''')
rep('''    out, live = [], []
    if not J.has(c, "stmt_lines"):
        return out
    rows, mid = c.execute("SELECT name, amount, scheme, substr(date,1,10), file FROM stmt_lines WHERE sheet='CREDIT' AND scheme IN ('ayushman','tpa') AND date>=? ORDER BY date, id", (LOOK_FROM,)).fetchall(), {}
    for r in rows:
''', '''    out, live = [], []
    rows, mid = [r for r in c.execute("SELECT name, amount, scheme, substr(date,1,10), file FROM stmt_lines WHERE sheet='CREDIT' AND scheme IN ('ayushman','tpa') ORDER BY date, id").fetchall() if gap(r[3], r[3]) is not None], {}
    for r in rows:
''')
rep('''        R.append((n, v, k, "%04d%s" % (int(d[:4]) - off, d[4:]) if off else d))
''', '''        e = "%04d%s" % (int(d[:4]) - off, d[4:]) if off else d
        if far(e, mid[w]) > 25 and e[:7] != mid[w][:7]:                    # S1769: or its month: 05-04 in February's file is the 5th of February
            e = "%s-%02d" % (mid[w][:7], min(int(e[8:]), 28))
        if min(d, e) >= "2024-01-01" or e >= LOOK_FROM:
            R.append((n, v, k, e if gap(e, e) is not None else d, d))
''')
rep('''    for n, v, k, d in sorted(R, key=lambda r: r[3]):
''', '''    for n, v, k, d, raw in sorted(R, key=lambda r: r[3]):
''')
rep('''"amt": v or 0, "n": 1, "ips": ip}
''', '''"amt": v or 0, "n": 1, "ips": ip, "fix": [(raw, v or 0)] if raw != d else []}
''')
rep("""            g["b"], g["amt"], g["n"], g["ips"] = d, g["amt"] + (v or 0), g["n"] + 1, g["ips"] | ip
""", """            g["b"], g["amt"], g["n"], g["ips"] = d, g["amt"] + (v or 0), g["n"] + 1, g["ips"] | ip
            if raw != d:
                g["fix"].append((raw, v or 0))
""")
rep("""        g, eq = far(s["a"], d), bool(y["ours"]) and abs(y["ours"] - s["amt"]) <= 1
""", """        if (gap(d, s["a"]) or 0) > 3 or y["dod"] >= "2020" and (gap(s["a"], y["dod"]) or 0) > 3:            # S1769: tested before that admission, or after that discharge
            continue
        g, eq = far(s["a"], d), bool(y["ours"]) and abs(y["ours"] - s["amt"]) <= 1
""")
# the list
cut('''def lookup(c):
''', '''def share(m):
''', '''def offers(r, s, xs, held):
    """The register's lines that may be this statement line's case, for one tap: [[case]] or [[case, case]], three at most; the likely ones only."""
    f, Z = fold(r["name"]), []
    free = [x for x in xs if x["key"] not in held and not x["done"] and not x.get("dropped") and start_of(x) and r["doa"]]
    for x in free:
        g, q = gap(start_of(x), r["doa"]), alike(f, x["fold"])
        if g is None:
            continue
        eq = is_amt(x["ours"], r["amt"]) or is_amt(x.get("alt"), r["amt"])
        by = s and is_amt(s["amt"], r["amt"]) and alike(s["fold"], x["fold"]) >= .9 and -5 <= gap(start_of(x), s["a"]) <= 10
        if q >= .75 and -3 <= g <= 12 or eq and (q >= .55 and -3 <= g <= 8 or q >= .45 and abs(g) <= 1) or eq and q >= .95 and abs(g) <= 35 or by:
            Z.append((max(q, .8 if by else 0) + .3 * eq - abs(g) / 100.0 - .2 * bool(x.get("in")), x["key"], [x]))
    N = [z[2][0] for z in Z if not z[2][0].get("in") and z[2][0]["ours"]]
    for t in itertools.combinations(N, 2):
        if is_amt(t[0]["ours"] + t[1]["ours"], r["amt"]) and start_of(t[0]) == start_of(t[1]):
            Z = [(2, t[0]["key"], sorted(t, key=lambda x: -(x["ours"] or 0)))]
            break
    if any(not z[2][0].get("in") and z[0] >= .8 for z in Z):               # the register's own line stands for it; Labmate's admission is not asked beside it
        Z = [z for z in Z if not z[2][0].get("in")]
    Z.sort(key=lambda z: (-z[0], z[1]))
    return [z[2] for z in Z if z[0] >= Z[0][0] - .35][:3]


def lookup(c):
    """{"stays": with no line in the register, "lines": of the statements, still open or answered by a person, "settled": what our own data told, with the reason}."""
    xs, by = pool(c), {}
    S, settled, last = xs.sheet, [], {}
    for x in xs:
        if not x.get("in"):
            by.setdefault((x["doa"] or x["first"] or x["month"] or "")[:7], []).append(x)
            if not x["doa"] and x["month"] and x["month"] != (x["first"] or "")[:7]:
                by.setdefault(x["month"], []).append(x)
    for s in S:
        last[s["b"][:7]] = max(last.get(s["b"][:7], ""), s["b"])
    got, lines, all_ = [], [], []
    for (i,) in c.execute("SELECT id FROM dthpay_in WHERE gone_at IS NULL AND scheme IS NOT NULL AND month IS NOT NULL ORDER BY month, scheme").fetchall():
        d = load(c, i)
        if d["state"] != "ok":
            continue
        for r in match(d["rows"], xs, d["scheme"], d["month"], d["picks"]):
            all_.append((d, r))
            for x in [r["x"]] + list(r.get("also") or ()) if r["x"] else ():
                got.append((fold(r["name"]), r["doa"], x["key"]))
    held = set(k for _, _, k in got)
    for d, r in all_:
        if d["stmt"] or r["how"] == "nil":
            continue
        t = {"i": d["id"], "scheme": d["scheme"], "month": d["month"]}
        if r["how"] == "sure":
            if r.get("why") in ("sheet", "split", "part"):
                settled.append(dict(t, name=r["name"], a=r["doa"], b=r["dod"] or r["doa"], amt=r["amt"], why=r["why"], x=r["x"], also=r.get("also")))
            continue
        f = fold(r["name"])
        h = [(alike(f, s["fold"]), s) for s in S if r["doa"] and far(s["a"], r["doa"]) <= 10 and gap(s["a"], r["doa"]) >= -3]
        h = [q for q in h if q[0] >= .8 or q[0] >= .55 and is_amt(q[1]["amt"], r["amt"])]
        h.sort(key=lambda q: (is_amt(q[1]["amt"], r["amt"]), q[0]), reverse=True)
        s = h[0][1] if h else None
        lines.append(dict(t, r=r, sheet=s, offers=offers(r, s, xs, held) if r["how"] == "ask" else [], listed=bool(s) and is_amt(s["amt"], r["amt"]) and far(s["a"], r["doa"]) <= 1 and h[0][0] >= .9))
    paid_ = held | set(P.paid(c))
    paid_for = lambda f, a: any(-4 <= (99 if gap(a, e) is None else gap(a, e)) <= 12 and alike(f, g) >= .7 for g, e, _ in got if e)                     # noqa: E731
    known = {}
    for x in P.cases(c):
        known.setdefault(P.digits(x["ipd"]), []).append(x)
    for ips in ipds(c).values():
        for i in ips:
            known.setdefault(i, []).append(None)
    have = lambda k, a: k in paid_ or any(y is None or far(y["doa"] or y["month"] + "-15", a) <= 60 for y in known.get(k[1:].split("|")[0], ()))      # noqa: E731
    for s in S:
        bad = [q for q in s["fix"] if q[0][5:7] != s["a"][5:7] and q[0][5:7] != s["b"][5:7] and q[0] >= LOOK_FROM]                  # its month, not only its year
        bad = bad or [q for q in s["fix"] if q[0][:4] != s["a"][:4] and any(is_amt(y["ours"], s["amt"]) and alike(s["fold"], y["fold"]) >= .8 for y in by.get(s["a"][:7], ()))]
        if bad and sum(q[1] for q in bad) > 200 and has_line(s, by):
            settled.append({"name": s["name"], "scheme": s["scheme"], "a": s["a"], "b": s["b"], "amt": s["amt"], "why": "date", "x": closest(s, xs)})
    asked = set(id(o["sheet"]) for o in lines if o["sheet"] and is_amt(o["sheet"]["amt"], o["r"]["amt"]))                 # DTH has paid these on a statement: that line is the row, not the stay again
    miss = [dict(s, ipd="", src="sheet") for s in S if id(s) not in asked and s["a"] >= LOOK_FROM and s["amt"] > 200 and (s["a"], int(s["amt"])) not in OLD_PAID and not has_line(s, by) and not paid_for(s["fold"], s["a"]) and not any(have(k, s["a"]) for k in s["ips"])]
    for x in P.cases(c, True):                                             # Labmate's stays, by the whole stay on DTH's sheet where it has one
        a = x["doa"][:10]
        if not x.get("in") or a < LOOK_FROM or x["key"] in paid_ or not (x["ours"] or 0) or (a, int(x["ours"])) in OLD_PAID or have(x["key"], a):
            continue
        f = fold(x["name"])
        end = (c.execute("SELECT last_bill FROM admissions_labmate WHERE ipd_no=? AND fy=?", (x["ipd"], x["fy"])).fetchone() or ("",))[0] or a
        if far(end, J.today()) <= 10:                                      # in the hospital, or just home
            continue
        k = {"name": x["name"], "fold": f, "scheme": x["scheme"], "a": a, "b": end[:10], "amt": x["ours"], "n": 0, "ipd": x["ipd"], "src": "lab"}
        on = [s for s in S if -9 <= gap(a, s["a"]) and gap(end[:10], s["b"]) <= 9 and (x["key"] in s["ips"] or alike(f, s["fold"]) >= .8)]
        for s in miss:
            if s["src"] == "sheet" and any(s["a"] == o["a"] and s["fold"] == o["fold"] for o in on):
                s["ipd"], s["src"] = x["ipd"], "both"
        if on or has_line(k, by) or paid_for(f, a):
            continue
        if a > last.get(a[:7], ""):                                        # DTH's sheet does not reach these days yet
            settled.append({"name": k["name"], "scheme": k["scheme"], "a": a, "b": k["b"], "amt": k["amt"], "why": "wait", "x": None})
            continue
        miss.append(k)
    for s in miss:
        s["near"] = closest(s, xs)
    miss.sort(key=lambda s: (s["a"], s["name"]))
    return {"stays": miss, "lines": lines, "settled": settled}


''')
rep('''    bp.add_url_rule(P.BASE + "/look", "s1768_look", P.frame(look))
''', '''    import lab_dthlook as K                                                # noqa: PLC0415 -- S1769
    K.attach(bp)
''')
rep('T("काग़ज़ में देखने की सूची", "To look up on paper"), T("जो केस register में नहीं, और statement की जो लाइनें बाकी हैं", "Stays missing from the register, and the statement lines still open")', 'T("काग़ज़ से मिलाना", "Check against paper"), T("जो केस register में नहीं, और statement की जो लाइनें बाकी हैं: जवाब यहीं लिखें", "Stays missing from the register, and the statement lines still open: answer them there")')
os.makedirs(TO, exist_ok=True)
open(os.path.join(TO, F), "wb").write(s.encode("utf-8"))
print(F, PIN, "->", hashlib.md5(s.encode("utf-8")).hexdigest()[:8])
