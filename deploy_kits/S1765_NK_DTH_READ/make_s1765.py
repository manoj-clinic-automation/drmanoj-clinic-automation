#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1765.py <folder of the live files> <to> -- anchored edits; each anchor exactly once, the FROM pin checked."""
import hashlib
import os
import sys

SRC, TO = sys.argv[1], sys.argv[2]
F, PIN = "lab_dthread.py", "e04c8c9d"
b = open(os.path.join(SRC, F), "rb").read()
assert hashlib.md5(b).hexdigest()[:8] == PIN, "not at " + PIN
s = b.decode("utf-8")


def rep(a, z):
    global s
    assert s.count(a) == 1, "%d times: %s" % (s.count(a), a[:80])
    s = s.replace(a, z)


rep('KIT = "S1764_NK_DTH_DATES"', 'KIT = "S1765_NK_DTH_READ"')
i, j = s.index("def rows_of(pages, m):"), s.index("def work(i):")
s = s[:i] + '''def tilts(B):
    """The slope of the page's rows: by its words' own edges, and by the slope at which the rows stand clearest apart."""
    A = [math.atan2(b[1][1] - b[0][1], b[1][0] - b[0][0]) for b, s, k in B if b[1][0] - b[0][0] > 60]
    a = math.tan(statistics.median(A)) if A else 0.0

    def clear(t):
        Y = sorted((b[0][1] + b[2][1]) / 2 - b[0][0] * t for b, s, k in B)
        return sum((q - p) ** 2 for p, q in zip(Y, Y[1:]))
    return a, max((a + n * .002 for n in range(-50, 51)), key=clear)


def flat(B):
    """A curved page made flat: the k-th serial number, name, day and rupees are one row. None when the columns do not tell it."""
    W = sorted([(b[0][1] + b[2][1]) / 2, b[0][0], b[1][0], b[2][1] - b[0][1], s.strip()] for b, s, k in B)
    D = [w for w in W if DAY.search(w[4])]
    if len(D) < 3 or max(w[1] for w in D) - min(w[1] for w in D) > (max(w[2] for w in W) - min(w[1] for w in W)) * .15:
        return None
    x0, x1, n = min(w[1] for w in D), max(w[2] for w in D), len(D)
    S, V = [w for w in W if w[2] < x0 and re.match(r"^\\d{1,3}$", w[4])], [w for w in W if w[1] > x1 and NUM.match(w[4])]
    if not n <= len(S) <= n + 1 or not n <= len(V) <= n + 1:
        return None
    ls, lv = [(w[0], D[k][0] - w[0]) for k, w in enumerate(S[:n])], [(w[0], D[k][0] - w[0]) for k, w in enumerate(V[:n])]
    N = [w for w in W if w[1] < x0 and re.search(r"[^\\W\\d_]", w[4]) and not re.match(r"total", w[4], re.I) and w[0] > S[0][0] - w[3] * .9]
    if len(N) != n:                                                        # one name, one box, or this way does not hold
        return None
    for k, w in enumerate(N):
        w[0] = D[k][0]
        w.append(1)
    move = lambda y, L: y + min(L, key=lambda q: abs(q[0] - y))[1]         # noqa: E731
    T = [w for w in W if re.match(r"total", w[4], re.I)]
    if len(V) > n and T and T[-1][0] > D[-1][0]:                           # the figure beside the word Total
        V[n][4], T[-1][4] = "", T[-1][4] + " " + V[n][4]
        T[-1][2], total = V[n][2], T[-1]
        W = [w for w in W if w[4]] + [[total[0], V[n][1], V[n][2], V[n][3], total[4].split()[-1], 1]]
        total[4] = "Total"
        total.append(1)
    return sorted((w[0] if len(w) > 5 or x0 - 5 <= w[1] <= x1 else move(w[0], ls if w[1] < x0 else lv), w[1], w[2], w[3], w[4]) for w in W)


def one_way(pages, m, way, near):
    """The pages read in one way: (lines, the printed total, the heading)."""
    out, total, title = [], None, ""
    for B in pages:
        if not B:
            continue
        a = tilts(B)[way] if way < 2 else 0
        W = (flat(B) if way == 2 else None) or sorted(((b[0][1] + b[2][1]) / 2 - b[0][0] * a, b[0][0], b[1][0], b[2][1] - b[0][1], s.strip()) for b, s, k in B)
        h, R = statistics.median(w[3] for w in W), []
        for w in W:
            if R and w[0] - R[-1][-1][0] < h * near:
                R[-1].append(w)
            else:
                R.append([w])
        wide = max(w[2] for w in W if DAY.search(w[4]) or NUM.match(w[4])) if any(DAY.search(w[4]) or NUM.match(w[4]) for w in W) else max(w[2] for w in W)
        for r in R:
            r.sort(key=lambda w: w[1])
            txt = " ".join(w[4] for w in r)
            nums = [(w[1], float(NUM.match(w[4]).group(1).replace(",", ""))) for w in r if NUM.match(w[4])]
            right = [v for x, v in nums if x > wide * .55]
            days = [iso(w[4], m) for w in r if DAY.search(w[4])]
            if re.search(r"\\btotal", txt, re.I) and not days:
                if right:
                    total = right[-1]
                    break                                                  # what is written by hand under the total is not the list
                continue
            odd = [w for w in r if w[1] > wide * .55 and not DAY.search(w[4]) and re.search(r"\\d{2}", w[4]) and (not NUM.match(w[4]) or re.match(r"0\\d", w[4]))]      # rupees not read for certain
            name = re.sub(r"^[\\W\\d_]+", "", " ".join(DAY.sub(" ", w[4]) for w in r if w not in odd and re.search(r"[^\\W\\d_]", w[4]))).strip()
            if not out and not days:
                title += " " + txt
                continue
            line = {"name": name[:80] or "?", "doa": days[0] if days else "", "dod": days[1] if len(days) > 1 else "", "amt": right[-1] if right and not odd else 0}
            if name and right and (days or not re.search(r"name|patient|payment|pathology", name, re.I)):
                out.append(line)
            elif days or (odd and name and out):                                                     # a line whose rupees were not read: kept, the sum will tell
                out.append(line)
    return out, total, title.strip()[:200]


def rows_of(pages, m):
    """(lines, the printed total, the heading) of the pages' words, read in several ways: the way that adds up to the printed total is kept. m = the month of the work."""
    best = None
    for near in (.5, .35, .7):
        for way in (0, 1, 2):
            ls, total, title = one_way(pages, m, way, near)
            none, short = [r for r in ls if not r["amt"]], (total or 0) - sum(r["amt"] for r in ls)
            if total and len(none) == 1 and 0 < short < 100000 and all(r["name"] != "?" and r["doa"] for r in ls):            # one line's rupees not read: they are what the total still lacks
                none[0].update(amt=short, by="total")
            adds = total is not None and abs(total - sum(r["amt"] for r in ls)) <= 1
            sure = sum(1 for r in ls if r["name"] != "?" and r["doa"] and r["amt"] and "by" not in r)
            v = (adds, sure, -sum(1 for r in ls if r["name"] == "?" or not r["doa"]), len(ls))    # and of two that add up, the one that lost no line
            if best is None or v > best[0]:
                best = (v, ls, total, title)
    return best[1:]


''' + s[j:]
# a line with no rupees in a list that adds up without it: not paid, not asked, not written
rep('''        v = pk.get(r["n"])
        if v == "none":''', '''        v = pk.get(r["n"])
        if not r["amt"]:
            r["how"] = "nil"
        elif v == "none":''')
rep('''        for r in M:
            P.put_line(''', '''        for r in M:
            if r["how"] == "nil":
                continue
            P.put_line(''')
rep('''r["how"] == "not" else "<b>%s</b>''', '''r["how"] == "not" else "<span class=bad>%s</span>" % T("Statement में रक़म नहीं गिनी गई: paid नहीं होगा", "No rupees counted on the statement: not marked paid") if r["how"] == "nil" else "<b>%s</b>''')
rep('ch = "" if not can or r["how"] == "ask" else', 'ch = "" if not can or r["how"] in ("ask", "nil") else')
rep('amt = P.inr(r["amt"]) if adds or not can else', 'amt = P.inr(r["amt"]) + (" <span class=sm>%s</span>" % T("(साफ़ नहीं, कुल से निकाला)", "(not clear, worked out from the total)") if r.get("by") else "") if adds or not can else')
rep('or (m and m != d["month"]):', 'or (m and m != d["month"] and not re.search("|".join((date(2000, int(d["month"][5:7]), 1).strftime(q) for q in ("%B", "%b"))), d["title"] or "", re.I)):')
os.makedirs(TO, exist_ok=True)
open(os.path.join(TO, F), "wb").write(s.encode("utf-8"))
print(F, PIN, "->", hashlib.md5(s.encode("utf-8")).hexdigest()[:8])
