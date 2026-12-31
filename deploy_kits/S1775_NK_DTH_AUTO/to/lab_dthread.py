#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_dthread.py -- S1763_NK_DTH_MATCH (NK Pathology, session 829, 31-Dec-2026; his 10:52: "keep minimal manual work in this ... IPD numbers are not mentioned in the statement. Neither
UHID numbers are mentioned"). DTH'S STATEMENTS READ AND MATCHED, ONE TAP TO CONFIRM.

A PDF added on /finance/lab/dthpay (lab_dthpdf) is a phone's scan. This server turns its pages into pictures (pdftoppm) and reads them with its own RapidOCR (/root/xray_ocr/venv);
nothing is sent out. Each line has a name, the day of admission (TPA: the discharge too) and the rupees. The rupees read must add up to the total printed on the statement, else it is said.
A line is matched to a case of ours by name, day and rupees together. Sure ones stand ready; only the others are asked about, with the likely cases to tap.
  GET  /finance/lab/dthpay/in/see?id=   the statement: what to answer, the list, the one button
  POST /finance/lab/dthpay/in/act       {"a": "read"/"state"/"pick"/"amt"/"total"/"sure"/"undo", id, ...}
S1764 (his 11:25: "it could be Ramvati from the previous year also. Have you confirmed these things?"): the discharge list from August has no IPD and no day of admission, so one stay stood twice, once in
Labmate's admitted list and once among the discharges; the two are joined into one here. The day must agree, both days are shown beside each other, and the other stays of that name are listed.
S1768 (his 14:09: "the other source could be the DTH monthly Excel sheets ... we have physical slips and the DTH physical register for the cross matching"): GET /finance/lab/dthpay/look, one list to
look up on paper (its page is lab_dthlook since S1769; what stands on it is told here, by lookup): the stays DTH's monthly sheets or Labmate have and our discharge register has not, and the statement lines still open with what DTH's own sheet says. It reads; it writes nothing.
S1769 (his 14:35: "some cases which I think they nearly match"): a line that DTH's own monthly sheet has with the same rupees is matched to the register's line of that sheet stay (by_sheet); one stay that the
register has in two lines ("x1+x2"), and a line that is a part of a stay another line of the same statement pays the rest of ("*x1"), too.
WHAT AGREES IS CONFIRMED BY THE SYSTEM (S1775, lab_dthauto); a statement he took back waits for the tap. The tap ("sure") writes the statement, its lines and its PDF as if typed by hand (lab_dthpay's own tables), closed, in one go; he can take it back ("undo").
"""
import difflib
import fcntl
import functools
import hashlib
import itertools
import json
import math
import os
import re
import statistics
import subprocess
import sys
import tempfile
import threading
from datetime import date, timedelta

from flask import jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_dthpay as P                                                     # noqa: E402
import lab_journey as J                                                    # noqa: E402
import lab_staff as LS                                                     # noqa: E402

KIT = "S1775_NK_DTH_AUTO"
LATER = UNDONE = None                                                      # S1775: lab_dthauto, the system confirms what agrees
OCR_PY = os.environ.get("LAB_OCR_PY", "/root/xray_ocr/venv/bin/python3")
SCHEMA = "CREATE TABLE IF NOT EXISTS dthpay_read (inn INTEGER PRIMARY KEY, at TEXT, state TEXT, rows TEXT, total REAL, title TEXT, picks TEXT, who TEXT)"
esc, No = P.esc, P.No


def ensure(c):
    c.execute(SCHEMA)


# ------------------------------------------------------------------------------------------------------------ reading, on this server
OCR = r"""
import glob, json, sys
from rapidocr_onnxruntime import RapidOCR
o, out = RapidOCR(), []
for f in sorted(glob.glob(sys.argv[1] + "/p*.png")):
    r, _ = o(f)
    out.append([[[[float(a) for a in p] for p in b], s, float(k)] for b, s, k in (r or [])])
print("BOXES" + json.dumps(out))
"""
DAY = re.compile(r"(\d{1,2})[./-](\d{1,2})[./-](\d{2,4})")
NUM = re.compile(r"^[₹\s]*(\d[\d,]*(?:\.\d{1,2})?)(?:\s*/[-=]?)?\s*$")


def boxes(pdf):
    """The words of each page with their places."""
    with tempfile.TemporaryDirectory(prefix="nkdth_") as d:                # made 0700
        f = os.path.join(d, "s.pdf")
        with open(f, "wb") as h:
            h.write(pdf)
        subprocess.run(["pdftoppm", "-r", "200", "-l", "12", "-png", f, os.path.join(d, "p")], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
        r = subprocess.run(["nice", "-n", "10", OCR_PY, "-B", "-c", OCR, d], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=280, cwd=d)
        t = r.stdout.decode("utf-8", "replace")
        if "BOXES" not in t:
            raise RuntimeError("the reader did not answer")
        return json.loads(t.split("BOXES", 1)[1])


def iso(s, m):
    """A day as read; a slip in its year is put right by the statement's month."""
    x = DAY.search(s)
    if not x:
        return ""
    d, n, y = int(x.group(1)), int(x.group(2)), x.group(3)
    y = int(y) if len(y) == 4 and y[:2] == "20" else 2000 + int(y) if len(y) == 2 else int(m[:4]) - (1 if n > int(m[5:7]) else 0)
    try:
        return date(y, n, d).isoformat()
    except ValueError:
        return ""


def tilts(B):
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
    S, V = [w for w in W if w[2] < x0 and re.match(r"^\d{1,3}$", w[4])], [w for w in W if w[1] > x1 and NUM.match(w[4])]
    if not n <= len(S) <= n + 1 or not n <= len(V) <= n + 1:
        return None
    ls, lv = [(w[0], D[k][0] - w[0]) for k, w in enumerate(S[:n])], [(w[0], D[k][0] - w[0]) for k, w in enumerate(V[:n])]
    N = [w for w in W if w[1] < x0 and re.search(r"[^\W\d_]", w[4]) and not re.match(r"total", w[4], re.I) and w[0] > S[0][0] - w[3] * .9]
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
            if re.search(r"\btotal", txt, re.I) and not days:
                if right:
                    total = right[-1]
                    break                                                  # what is written by hand under the total is not the list
                continue
            odd = [w for w in r if w[1] > wide * .55 and not DAY.search(w[4]) and re.search(r"\d{2}", w[4]) and (not NUM.match(w[4]) or re.match(r"0\d", w[4]))]      # rupees not read for certain
            name = re.sub(r"^[\W\d_]+", "", " ".join(DAY.sub(" ", w[4]) for w in r if w not in odd and re.search(r"[^\W\d_]", w[4]))).strip()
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


def work(i):
    """One PDF read and kept; one at a time on this server."""
    con = None
    try:
        with open(os.path.join(tempfile.gettempdir(), "nk_dthread.lock"), "w") as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            con = J.con()
            r = con.execute("SELECT data, month FROM dthpay_in WHERE id=? AND gone_at IS NULL", (i,)).fetchone()
            if not r or (con.execute("SELECT state FROM dthpay_read WHERE inn=?", (i,)).fetchone() or [""])[0] == "ok":
                return
            con.rollback()                                                 # nothing is held while it reads
            ls, total, title = rows_of(boxes(bytes(r[0])), r[1] or J.today()[:7])
            con.execute("UPDATE dthpay_read SET state=?, at=?, rows=?, total=?, title=? WHERE inn=?", ("ok" if ls else "none", J.stamp(), json.dumps(ls, ensure_ascii=False), total, title, i))
            con.commit()
    except Exception as ex:                                                # noqa: BLE001
        print("lab_dthread: file %s not read: %s" % (i, type(ex).__name__), file=sys.stderr)
        try:
            con = con or J.con()
            con.rollback()
            con.execute("UPDATE dthpay_read SET state='none', at=? WHERE inn=?", (J.stamp(), i))
            con.commit()
        except Exception:                                                  # noqa: BLE001, S110
            pass
    finally:
        if con:
            con.close()
    if LATER:
        LATER()


def start(c, i):
    """Read it, behind the page. A reading left half-way (a restart) is begun again after five minutes."""
    ensure(c)
    r = c.execute("SELECT state, at FROM dthpay_read WHERE inn=?", (i,)).fetchone()
    if r and (r[0] == "ok" or (r[0] == "reading" and age(r[1]) < 300)):
        return
    c.execute("INSERT INTO dthpay_read (inn, at, state) VALUES (?,?,'reading') ON CONFLICT(inn) DO UPDATE SET at=excluded.at, state='reading'", (i, J.stamp()))
    c.commit()
    threading.Thread(target=work, args=(i,), daemon=True).start()


def age(at):
    from datetime import datetime                                          # noqa: PLC0415
    try:
        f = "%Y-%m-%d %H:%M:%S"
        return (datetime.strptime(J.stamp()[:19].replace("T", " "), f) - datetime.strptime(at[:19].replace("T", " "), f)).total_seconds()
    except (ValueError, TypeError):
        return 9999


# ------------------------------------------------------------------------------------------------------------ matching
@functools.lru_cache(maxsize=20000)
def fold(s):
    """A name as it sounds: the ways of spelling one Hindi name in English come out alike."""
    s = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", s or "").lower()
    w = [x for x in re.findall(r"[a-z]+", s) if x not in ("mr", "mrs", "ms", "smt", "shri", "km", "kumari", "master", "baby", "md", "mohd", "of")]
    out = []
    for x in w:
        for a, b in (("ee", "i"), ("oo", "u"), ("ou", "u"), ("aa", "a"), ("ph", "f"), ("sh", "s"), ("th", "t"), ("dh", "d"), ("bh", "b"), ("kh", "k"), ("gh", "g"), ("ck", "k"), ("w", "v"), ("z", "j"), ("y", "i"), ("q", "k")):
            x = x.replace(a, b)
        out.append(re.sub(r"(.)\1", r"\1", x))
    return tuple(out)


@functools.lru_cache(maxsize=200000)
def alike(a, b):
    """0 to 1: two folded names."""
    if not a or not b:
        return 0.0
    q = lambda x, y: difflib.SequenceMatcher(None, x, y, False).ratio()    # noqa: E731
    r = q("".join(a), "".join(b))
    s, g = (a, b) if len(a) <= len(b) else (b, a)
    if len(s) < len(g) and len("".join(s)) >= 3:                           # one word on one side, the whole name on the other
        r = max(r, .92 * sum(max(q(x, y) for y in g) for x in s) / len(s))
    return r


def gap(a, b):
    try:
        return (date.fromisoformat(a[:10]) - date.fromisoformat(b[:10])).days
    except (ValueError, TypeError):
        return None


def firsts(c):
    """{(IPD, year): the first lab bill's day}, for the cases that have no day of admission written."""
    if not J.has(c, "admissions_labmate"):
        return {}
    return dict(((P.digits(i), fy), (d or "")[:10]) for i, fy, d in c.execute("SELECT ipd_no, fy, first_bill FROM admissions_labmate"))


def day_of(r, x, m=""):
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
    out, bd = Stays(x for x in out if not x.get("same")), bill_days(c)
    for x in out:
        if not x["doa"] and not x["first"]:
            x["first"] = bd.get(x["key"], "")
    out.sheet = sheet_stays(c)
    if J.has(c, "bills"):
        out.bills = [(fold(n), (d or "")[:10], net, "%s|%s" % (a, r)) for a, r, n, d, net in c.execute("SELECT source, refno, name, bill_date, net FROM bills WHERE net>0 AND COALESCE(cancelled,0)=0 AND bill_date>=date('now','-730 days')")]
    return out


class Stays(list):
    """The stays, and the lab bills of the last two years with them."""
    bills = ()
    sheet = ()                                                             # S1769: DTH's monthly sheets, put together into stays


MON3 = dict((w, n + 1) for n, w in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()))


def marked(x):
    """The month whose statement paid this stay, by the discharge Excel: '2026-07', or ''."""
    q = re.match(r"([A-Z][a-z]{2})-(\d\d)$", x["xl"] or "")
    return "20%s-%02d" % (q.group(2), MON3[q.group(1)]) if q and q.group(1) in MON3 else ""


def bill_days(c):
    """{case: the day of its first lab bill}, for the lines the discharge Excel took from DTH's monthly statement: it has their bill days, not the admission."""
    out = {}
    if J.has(c, "admissions"):
        for i, w, mon in c.execute("SELECT id, bill_dates, month FROM admissions WHERE COALESCE(bill_dates,'')<>''").fetchall():
            q = re.match(r"(\d\d)-(\d\d)", w)
            if q and re.match(r"20\d\d-\d\d", mon or ""):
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


start_of = lambda x: x["doa"] if x["doa"] and not x.get("in") else x.get("first") or x["doa"]              # noqa: E731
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
    """Each line with its case: how = 'sure' (matched), 'said' (answered by a person), 'ask' (to answer; a pick of 'ask' keeps it so), 'not' (answered: not with us)."""
    import lab_month as M                                                  # noqa: PLC0415
    sh, byk, out = M.ours(m), dict((x["key"], x) for x in xs), []
    for n, r in enumerate(rows):
        f, L = fold(r["name"]), []
        for x in xs:
            a = same_amt(x, r["amt"], sh)
            if later(r, x, m):
                continue
            d = day_of(r, x, m)
            if not (a or d == 2 or (f and x["fold"] and f[0][:1] == x["fold"][0][:1])):
                continue
            s = alike(f, x["fold"])
            if s < .5 and not (a and d == 2 and s >= .3):
                continue
            if (d == 0 or (d is None and not a)) and s < .85:
                continue
            ok = not x.get("may") and ((a and (d or 0) >= 1 and s >= .6) or (d == 2 and s >= .85) or (a and d is None and s >= .9))
            L.append((bool(ok) and not x["done"] and not x.get("dropped") and (scheme == "both" or x["scheme"] == scheme), s + (.7 if a else 0) + .35 * (d or 0), a, d, x))
        L.sort(key=lambda t: (-t[1], t[4]["key"]))
        O = [t for t in L if t[3] == 0 and (not t[2] or t[4]["xl"] or t[4]["done"])]                  # other stays of this name: told, not offered
        L = [t for t in L if t not in O]
        out.append(dict(r, n=n, L=L, O=sorted(O, key=lambda t: t[4]["doa"] or t[4]["month"], reverse=True)[:8], how="ask", x=None))
    pk = dict((int(k), v) for k, v in (picks or {}).items())
    used = set()
    for r in out:
        v = pk.get(r["n"])
        if not r["amt"]:
            r["how"] = "nil"
        elif v == "none":
            r["how"] = "not"
        elif v == "ask":
            r["hold"] = 1
        elif v and picked(v, byk, used):
            G = picked(v, byk, used)
            r["how"], r["x"], r["also"] = "said", G[0], G[1:]
            used |= set(x["key"] for x in G)
    todo = [r for r in out if r["how"] == "ask" and not r.get("hold")]
    want = {}
    for r in todo:
        good = [t for t in r["L"] if t[0] and t[4]["key"] not in used]
        if good and r["L"][0][1] - good[0][1] < .2 and (len(good) == 1 or good[0][1] - good[1][1] >= .15):
            want.setdefault(good[0][4]["key"], []).append((good[0][1], r, good[0][4]))
    for k, w in want.items():
        w.sort(key=lambda t: -t[0])
        if len(w) == 1 or w[0][0] - w[1][0] >= .3:
            w[0][1].update(how="sure", x=w[0][2])
            used.add(k)
    by_sources(out, xs, used, scheme, m, sh)
    by_sheet(out, xs, used, scheme)
    for r in out:                                                          # what to offer: the likely ones, not those another line holds
        r["L"] = [t for t in r["L"] if t[4]["key"] not in used][:4]
    return out


def load(c, i):
    """The file with what was read of it, or None."""
    ensure(c)
    r = c.execute("SELECT i.id, i.name, i.scheme, i.month, i.stmt, r.state, r.rows, r.total, r.title, r.picks FROM dthpay_in i LEFT JOIN dthpay_read r ON r.inn=i.id WHERE i.id=? AND i.gone_at IS NULL", (i,)).fetchone()
    if not r:
        return None
    d = dict(zip(("id", "name", "scheme", "month", "stmt", "state", "rows", "total", "title", "picks"), r))
    d["rows"], d["picks"] = json.loads(d["rows"] or "[]"), json.loads(d["picks"] or "{}")
    return d


def stand(c, d, xs=None):
    """The whole of it: the matched lines, the sum, what stops the tap."""
    M = match(d["rows"], pool(c) if xs is None else xs, d["scheme"], d["month"], d["picks"])
    s = round(sum(r["amt"] for r in M), 2)
    sig = hashlib.sha256(json.dumps([[r["amt"], r["how"], (r["x"] or {}).get("key")] for r in M] + [d["total"], d["scheme"], d["month"]]).encode()).hexdigest()[:16]
    return M, s, d["total"] is not None and abs(s - d["total"]) <= 1, sum(1 for r in M if r["how"] == "ask"), sig


def twin(c, d):
    """A statement of this kind and month closed already."""
    import lab_dthpdf as F                                                 # noqa: PLC0415
    return c.execute("SELECT id FROM dthpay_stmt WHERE gone_at IS NULL AND closed_at IS NOT NULL AND scheme=? AND substr(paid_on,1,7)=?", (d["scheme"], F.after(d["month"]))).fetchone()


# ------------------------------------------------------------------------------------------------------------ the taps
def act(c, u, j):
    import lab_dthpdf as F                                                 # noqa: PLC0415
    a, i = j.get("a"), J.as_int(j.get("id")) or 0
    P.ensure(c)
    F.ensure(c)
    d = load(c, i)
    if not d:
        raise No("ये फ़ाइल नहीं मिली। पेज फिर से खोलें।", "This file was not found. Please open the page again.")
    if a == "undo":
        if not LS.is_owner(u):
            raise No("ये सिर्फ़ Dr Manoj कर सकते हैं।", "Only Dr Manoj can do this.")
        if not d["stmt"]:
            raise No("", "This statement is not confirmed.")
        P.drop_lines(c, u, P.lines(c, " AND stmt=?", (d["stmt"],)), "confirm taken back")
        c.execute("UPDATE dthpay_stmt SET gone_at=?, gone_by=? WHERE id=? AND gone_at IS NULL", (J.stamp(), u, d["stmt"]))
        c.execute("UPDATE dthpay_file SET gone_at=?, gone_by=? WHERE stmt=? AND gone_at IS NULL", (J.stamp(), u, d["stmt"]))
        c.execute("UPDATE dthpay_in SET stmt=NULL WHERE id=?", (i,))
        P.log(c, u, "confirm taken back", "", d["stmt"])
        if UNDONE:
            UNDONE(c, u, i)
        return {"ok": True}
    if d["stmt"]:
        raise No("ये statement पक्का हो चुका है।", "This statement is confirmed already.")
    if a == "again":
        c.execute("DELETE FROM dthpay_read WHERE inn=?", (i,))
        c.commit()
        start(c, i)
        return {"ok": True}
    if d["state"] != "ok":
        raise No("ये अभी पढ़ा नहीं गया।", "This file is not read yet.")
    n = j.get("n") if type(j.get("n")) is int else None                     # the first line is 0, which as_int does not take
    if a in ("pick", "amt") and (n is None or not 0 <= n < len(d["rows"])):
        raise No("ये लाइन नहीं मिली।", "This line was not found.")
    if a == "pick":
        k = str(j.get("key") or "")
        if k not in ("", "none", "ask") and not picked(k, dict((x["key"], x) for x in pool(c)), set()):
            raise No("ये केस नहीं मिला, या इसका पैसा आ चुका है।", "This case was not found, or is paid already.")
        p = dict((q, v) for q, v in d["picks"].items() if v in ("none", "ask") or v != k)              # one case, one line
        p.pop(str(n), None)
        if k:
            p[str(n)] = k
        c.execute("UPDATE dthpay_read SET picks=?, who=? WHERE inn=?", (json.dumps(p), u, i))
        return {"ok": True}
    if a == "amt":
        d["rows"][n]["amt"] = P.money(j.get("v"))
        c.execute("UPDATE dthpay_read SET rows=?, who=? WHERE inn=?", (json.dumps(d["rows"], ensure_ascii=False), u, i))
        return {"ok": True}
    if a == "total":
        c.execute("UPDATE dthpay_read SET total=?, who=? WHERE inn=?", (P.money(j.get("v")), u, i))
        return {"ok": True}
    if a == "sure":
        if d["scheme"] not in P.SCHEMES or not d["month"]:
            raise No("पहले किस्म और महीना बताएँ।", "First say which kind and which month it is.")
        M, s, adds, ask, sig = stand(c, d)
        if sig != j.get("sig"):
            raise No("बीच में कुछ बदल गया। पेज फिर से खोलकर देखें।", "Something changed meanwhile. Please open the page again and look once more.")
        if ask or not adds or not M:
            raise No("पहले ऊपर के सवालों का जवाब दें।", "Please answer what is asked above first.")
        if twin(c, d):
            raise No("इस महीने का ये statement पहले से पक्का है।", "This kind's statement for this month is confirmed already.")
        on = F.after(d["month"])
        st = c.execute("INSERT INTO dthpay_stmt (scheme, paid_on, total, note, who, at, closed_at, closed_by) VALUES (?,?,?,?,?,?,?,?)", (d["scheme"], on, d["total"], "read from the PDF", u, J.stamp(), J.stamp(), u)).lastrowid
        for r in M:
            if r["how"] == "nil":
                continue
            for x in r.get("also") or ():                                  # S1769: one stay in two lines of the register: each with its own rupees, together the statement's
                P.put_line(c, u, x, "paid", on, x["ours"], st, "")
            P.put_line(c, u, r["x"] or {"name": r["name"][:60]}, "paid", on, round(r["amt"] - sum(x["ours"] for x in r.get("also") or ()), 2), st, "" if r["x"] else "not with us")
        c.execute("INSERT INTO dthpay_file (stmt, mime, data, who, at) SELECT ?, 'application/pdf', data, who, at FROM dthpay_in WHERE id=?", (st, i))
        c.execute("UPDATE dthpay_in SET stmt=? WHERE id=?", (st, i))
        P.log(c, u, "confirmed from the PDF", "", st)
        return {"ok": True, "go": "%s/in/see?id=%d" % (P.BASE, i)}
    raise No("ये नहीं हो सका।", "Not saved.")


def do():
    u = LS.user()
    j = request.get_json(silent=True) if request.is_json else None
    en = P.eng(u) if u else True
    if not isinstance(j, dict):
        return jsonify(ok=False, error="JSON only"), 415
    if not P.may_enter(u):
        return jsonify(ok=False, error="You can see this, not change it." if en else "ये आपके लिए नहीं है।"), 403
    c = J.con()
    try:
        ensure(c)
        if j.get("a") == "read":                                           # those not read yet are begun; the page asks again until none is left
            import lab_dthpdf as F                                         # noqa: PLC0415
            F.ensure(c)
            q = "SELECT i.id FROM dthpay_in i LEFT JOIN dthpay_read r ON r.inn=i.id WHERE i.gone_at IS NULL AND i.stmt IS NULL AND COALESCE(i.locked,0)=0 AND COALESCE(r.state,'reading')='reading'"
            ids = [r[0] for r in c.execute(q).fetchall()]
            for i in ids:
                start(c, i)
            return jsonify(ok=True, left=len(ids))
        c.execute("BEGIN IMMEDIATE") if not c.in_transaction else None
        r = act(c, u, j)
        c.commit()
        if LATER and j.get("a") in ("pick", "amt", "total"):               # put right: perhaps it adds up now
            LATER()
        return jsonify(r)
    except No as ex:
        c.rollback()
        return jsonify(ok=False, error=ex.args[1 if en else 0]), 400
    finally:
        c.close()


# ------------------------------------------------------------------------------------------------------------ the pages
def one_line(c, d, T, xs):
    """For the list of files: where this one stands."""
    if d["state"] in (None, "reading"):
        return "<div class=sm data-reading=1>%s</div>" % T("पढ़ा जा रहा है…", "Being read…")
    if d["state"] != "ok":
        return "<div class=bad>%s</div><button class=b onclick=\"ina({a:'again',id:%d},this)\">%s</button>" % (T("ये फ़ाइल पढ़ी नहीं जा सकी। फिर से पढ़वाएँ, या हाथ से लिखें।", "This file could not be read. Try again, or type it by hand."), d["id"], T("फिर से पढ़ें", "Read it again"))
    if not (d["scheme"] and d["month"]):
        return ""
    M, s, adds, ask, sig = stand(c, d, xs)
    w = T("%d मरीज़ · ₹ %s", "%d patients · ₹ %s") % (len(M), P.inr(s))
    w += " · <span class=ok>%s</span>" % T("%d मिल गए", "%d matched") % (len(M) - ask)
    if ask:
        w += " · <span class=bad>%s</span>" % T("%d बताने हैं", "%d to answer") % ask
    if not adds:
        w += " · <span class=bad>%s</span>" % T("जोड़ नहीं मिलता", "the total does not agree")
    return "<div>%s</div><a class='b g' href='%s/in/see?id=%d'>%s</a>" % (w, P.BASE, d["id"], T("देखें और पक्का करें", "See it and confirm") if not ask and adds else T("देखें", "See it"))


JS = r"""<script>(function(){var U='%s/in/act';window.ina=function(b,el){el.disabled=true;say(SV);fetch(U,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json()}).then(function(j){if(!j.ok){el.disabled=false;say(j.error||NO,'bad');return}
try{sessionStorage.setItem('inY',String(window.scrollY))}catch(e){}if(j.go){location.href=j.go}else{location.reload()}}).catch(function(){el.disabled=false;say(NC,'bad')})};
try{var y=sessionStorage.getItem('inY');if(y!==null){sessionStorage.removeItem('inY');if(document.getElementById('insee'))window.scrollTo(0,+y)}}catch(e){}
if(document.querySelector('[data-reading]')){var n=0,first=null;(function ask(){fetch(U,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:'{"a":"read"}'}).then(function(r){return r.json()}).then(function(j){if(!j.ok)return;if(first===null)first=j.left;if(j.left<first){location.reload();return}if(++n<150)setTimeout(ask,2500)}).catch(function(){if(++n<150)setTimeout(ask,5000)})})()}})();</script>""" % P.BASE


def why_so(r, T):
    """What told this line's case, when it was not the day and the rupees by themselves."""
    w = {"excel": ("Discharge Excel में इसी महीने paid लिखा है", "marked paid for this month in the discharge Excel"), "home": ("डिस्चार्ज की तारीख़ और रक़म से", "by the discharge day and the rupees"),
         "bill": ("Lab bill की तारीख़ और रक़म से", "by the day of the lab bill and the rupees")}.get(r.get("why"))
    w = w or WHY.get(r.get("why"))
    more = "".join("<div><b>%s</b> <span class=sm>· ₹ %s</span></div>" % (esc(x["name"]), P.inr(x["ours"])) for x in r.get("also") or ())
    return more + ("<div class=sm>%s</div>" % (T(*w) if w else in_labmate(r, T)) if r.get("why") else "")


def in_labmate(r, T):
    return T("Labmate के bill से: %s", "by Labmate's bills: %s") % ", ".join("%s ₹ %s" % (P.dm(b[0]), P.inr(b[1])) for b in r["bl"])


def others(r, T):
    """The other stays of this name, of any year: why they are not offered."""
    if not r["O"]:
        return ""
    return "<details><summary class=sm style='cursor:pointer;min-height:36px'>%s</summary>%s</details>" % (T("इसी नाम के और केस: %d (तारीख़ नहीं मिलती)", "Other stays of this name: %d (the dates do not agree)") % len(r["O"]), "".join(
        "<div class=sm>%s · %s · ₹ %s · %s</div>" % (esc(x["name"]), P.dm(x["doa"]) if x["doa"] else P.mn(x["month"]) if x["month"] else "—", P.inr(x["ours"]), T("पैसा आ चुका", "paid") if x["xl"] or x["done"] else T("पैसा बाक़ी", "not paid")) for _, _, _, _, x in r["O"]))


def our_day(x, r, T):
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
    import lab_dthpdf as F                                                 # noqa: PLC0415
    en, can = P.eng(u), P.may_enter(u)
    T = (lambda h, e: e) if en else (lambda h, e: h)                       # noqa: E731
    F.ensure(c)
    d = load(c, J.as_int(request.args.get("id")) or 0)
    page = lambda h, code=200: P.shell(en, "DTH statement", "", "<div id=insee hidden></div>" + h + JS, u, code)                  # noqa: E731
    if not d:
        return page("<section><h2>%s</h2></section>" % T("ये फ़ाइल नहीं मिली।", "This file was not found."), 404)
    if not (d["scheme"] and d["month"]):
        return page("<section><h2>%s</h2><a class=b href='%s'>%s</a></section>" % (T("पहले किस्म और महीना बताएँ", "First say which kind and which month it is"), P.BASE, T("वापस", "Back")))
    head = "%s · %s · %s" % (F.KINDS[d["scheme"]], P.mn(d["month"]), T("पैसा %s में", "paid in %s") % P.mn(F.after(d["month"])))
    pdf = "<a class=b href='%s/in/file?id=%d' target=_blank rel=noopener>%s</a>" % (P.BASE, d["id"], T("PDF खोलें", "Open the PDF"))
    if d["stmt"]:
        ls = P.lines(c, " AND stmt=?", (d["stmt"],))
        h = "<section><h2>%s</h2><div class=ok>%s</div><div class=f><a class='b g' href='%s/s?id=%d'>%s</a>%s%s</div></section>" % (
            head, (T("System ने पक्का किया: %d लाइनें, ₹ %s", "Confirmed by the system: %d lines, ₹ %s") if ls and any(r["who"] == "system" for r in ls) else T("पक्का हो गया: %d केस, ₹ %s", "Confirmed: %d cases, ₹ %s")) % (len(ls), P.inr(sum(r["paid"] or 0 for r in ls))), P.BASE, d["stmt"], T("Statement देखें", "See the statement"), pdf,
            "<button class='b r' onclick=\"ina({a:'undo',id:%d},this)\">Take it back</button>" % d["id"] if LS.is_owner(u) else "")
        return page(h + "<a class=b href='%s'>%s</a>" % (P.BASE, T("और statement", "The other statements")))
    if d["state"] != "ok":
        return page("<section><h2>%s</h2>%s<div class=f>%s</div></section>" % (head, one_line(c, d, T, None), pdf))
    M, s, adds, ask, sig = stand(c, d)
    dt = lambda r: (P.dm(r["doa"]) if r["doa"] else "—") + (" → " + P.dm(r["dod"]) if r["dod"] else "")                          # noqa: E731
    tot = T("छपे कुल से मिल गया ✓", "Agrees with the printed total ✓") if adds else T("छपा कुल नहीं पढ़ा गया", "The printed total was not read") if d["total"] is None else T("छपा कुल ₹ %s है, फ़र्क ₹ %s", "The printed total is ₹ %s, ₹ %s apart") % (P.inr(d["total"]), P.inr(abs(d["total"] - s)))
    h = "<section><h2>%s</h2><div class='sum%s'><span>%s</span><span>%s</span></div>" % (head, "" if adds else " no", T("%d मरीज़ · ₹ %s", "%d patients · ₹ %s") % (len(M), P.inr(s)), tot)
    k, m = F.guess(d["title"] or "", J.today()[:7])
    if (k and k != d["scheme"] and d["scheme"] != "both") or (m and m != d["month"] and not re.search("|".join((date(2000, int(d["month"][5:7]), 1).strftime(q) for q in ("%B", "%b"))), d["title"] or "", re.I)):
        h += "<div class=bad>%s</div>" % (T("PDF के अंदर लिखा है: %s", "The heading inside the PDF says: %s") % esc(d["title"]))
    w = twin(c, d)
    if w:
        h += "<div class=bad>%s <a href='%s/s?id=%d'>%s</a></div>" % (T("इस महीने का ये statement पहले से पक्का है।", "This kind's statement for this month is confirmed already."), P.BASE, w[0], T("देखें", "See it"))
    if not adds and can:
        h += "<div class=sm>%s</div><div class=f><label>%s<input id=tot inputmode=decimal value='%s' style='width:150px'></label><button class=b onclick=\"ina({a:'total',id:%d,v:v('tot')},this)\">%s</button></div>" % (
            T("PDF खोलकर मिलाएँ: नीचे जिस लाइन की रक़म ग़लत हो, या ये कुल, ठीक करें।", "Look at the PDF: correct the line below whose rupees are wrong, or this total."), T("छपा कुल ₹", "Printed total ₹"), "" if d["total"] is None else "%g" % d["total"], d["id"], T("ठीक करें", "Correct"))
    h += "<div class=f>%s</div></section>" % pdf
    if ask:
        h += "<section><h2>%s</h2><div class=sm>%s</div>" % (T("ये %d बताएँ", "Please answer these %d") % ask, T("सही केस पर दबाएँ। कोई न हो तो “इनमें से नहीं”।", "Tap the right case. If it is none of them, tap “None of these”."))
        for r in M:
            if r["how"] != "ask":
                continue
            tap = "".join("<div class=kd style='grid-template-columns:minmax(0,1fr)'><div><b>%s</b> · IPD %s · %s</div><div class=sm>%s · %s · ₹ %s%s</div>%s</div>" % (
                esc(x["name"] or "—"), esc(x["ipd"] or "—"), P.SCHEMES.get(x["scheme"], "—"), our_day(x, r, T),
                T("डिस्चार्ज नहीं लिखा", "no discharge written") if x.get("in") else T("डिस्चार्ज %s", "discharged %s") % (P.dm(x["dod"]) if x["dod"] else P.mn(x["month"]) if x["month"] else "—"), P.inr(x["ours"]), "" if a else " · <span class=bad>%s</span>" % T("रक़म अलग", "another amount"),
                "<div class=bad>%s</div>" % P.standing(x, en) if x["done"] else "<button class='b g' onclick=\"ina({a:'pick',id:%d,n:%d,key:%s},this)\">%s</button>" % (d["id"], r["n"], P.js(x["key"]), T("यही है", "This one")) if can else "") for _, _, a, _, x in r["L"])
            h += "<div class='kd' style='grid-template-columns:minmax(0,1fr);background:#FFF9EE'><div class=t><span>%s</span><span>₹ %s</span></div><div class=sm>%s</div>%s%s</div>" % (
                esc(r["name"]), P.inr(r["amt"]), T("Statement में: भर्ती %s", "On the statement: admitted %s") % dt(r), (tap or "<div class=sm>%s</div>" % T("मिलता-जुलता कोई केस नहीं मिला।", "No case like it was found.")) + ("<div class=ok>%s</div>" % in_labmate(r, T) if r.get("bl") else "") + others(r, T),
                "<button class='b' onclick=\"ina({a:'pick',id:%d,n:%d,key:'none'},this)\">%s</button>" % (d["id"], r["n"], T("इनमें से नहीं", "None of these") if tap else T("हमारे पास नहीं", "Not with us")) if can else "")
        h += "</section>"
    if can and not w:
        h += "<section>%s<button class='b g big'%s onclick=\"ina({a:'sure',id:%d,sig:'%s'},this)\">%s</button><div class=sm>%s</div></section>" % (
            "<div class=bad>%s</div>" % T("पहले ऊपर के जवाब दें।", "First answer what is asked above.") if ask or not adds else "", " disabled" if ask or not adds else "", d["id"], sig,
            T("पक्का: %d मरीज़, ₹ %s, पैसा %s में आया", "Confirm: %d patients, ₹ %s, paid in %s") % (len(M), P.inr(s), P.mn(F.after(d["month"]))), T("इस बटन से पहले कोई केस paid नहीं होता।", "No case is marked paid before this button."))
    rows = ""
    for r in M:
        x = r["x"]
        off = x and not r.get("also") and r.get("why") != "part" and not same_amt(x, r["amt"], share(d["month"]))
        st = "<span class=bad>%s</span>" % T("बताना है", "To answer") if r["how"] == "ask" else "<span class=bad>%s</span>" % T("हमारे पास नहीं", "Not with us") if r["how"] == "not" else "<span class=bad>%s</span>" % T("Statement में रक़म नहीं गिनी गई: paid नहीं होगा", "No rupees counted on the statement: not marked paid") if r["how"] == "nil" else "<b>%s</b><div class=sm>IPD %s · %s · ₹ %s%s</div>" % (esc(x["name"]), esc(x["ipd"] or "—"), our_day(x, r, T), P.inr(x["ours"]), " · <span class=bad>%s</span>" % T("रक़म अलग", "another amount") if off else "") if not x["xl"] else "<b>%s</b><div class=sm>IPD %s · %s · ₹ %s%s · %s</div>" % (
            esc(x["name"]), esc(x["ipd"] or "—"), our_day(x, r, T), P.inr(x["ours"]), " · <span class=bad>%s</span>" % T("रक़म अलग", "another amount") if off else "", P.standing(dict(x, st=None), en))
        st += why_so(r, T)
        ch = "" if not can or r["how"] in ("ask", "nil") else "<button class=b onclick=\"ina({a:'pick',id:%d,n:%d,key:'ask'},this)\">%s</button>" % (d["id"], r["n"], T("बदलें", "Change") if r["how"] != "sure" else T("ये नहीं है", "Not this one"))
        amt = P.inr(r["amt"]) + (" <span class=sm>%s</span>" % T("(साफ़ नहीं, कुल से निकाला)", "(not clear, worked out from the total)") if r.get("by") else "") if adds or not can else "<span class=f style='gap:6px;flex-wrap:nowrap'><input id=a%d inputmode=decimal value='%g' style='width:100px'><button class=b onclick=\"ina({a:'amt',id:%d,n:%d,v:v('a%d')},this)\">✓</button></span>" % (r["n"], r["amt"], d["id"], r["n"], r["n"])
        rows += "<tr class=cd><td class=wd>%d. %s</td><td data-l='%s' class=nw>%s</td><td class=r data-l='%s'>%s</td><td class=wd>%s</td><td class=wd>%s</td></tr>" % (r["n"] + 1, esc(r["name"]), T("भर्ती", "Admitted"), dt(r), T("DTH ने दिया ₹", "DTH paid ₹"), amt, st, ch)
    h += "<section><h2>%s</h2><div class=w><table class=cards><thead><tr><th>%s</th><th>%s</th><th class=r>%s</th><th>%s</th><th></th></tr></thead><tbody>%s</tbody></table></div></section>" % (
        T("पूरी सूची", "The whole list"), T("Statement में", "On the statement"), T("भर्ती", "Admitted"), T("DTH ने दिया ₹", "DTH paid ₹"), T("हमारा केस", "Our case"), rows)
    return page(h)


# ------------------------------------------------------------------------------------------------------------ S1768: what is to be looked up on paper
LOOK_FROM = "2024-04-01"
# three lines of the first discharge Excel that did not come over into the register, each marked paid there: (day, rupees)
OLD_PAID = {("2024-04-01", 1350), ("2025-04-02", 1150), ("2025-10-01", 1400)}


def far(a, b):
    g = gap(a, b) if a and b else None
    return 999 if g is None else abs(g)


_sheet = {}


def sheet_stays(c):
    """sheet_read, kept while the sheets and the bills are the same."""
    if not J.has(c, "stmt_lines"):
        return []
    k = [c.execute("PRAGMA database_list").fetchone()[2]] + [c.execute(q).fetchone() for q in ("SELECT COUNT(*), MAX(id), SUM(amount) FROM stmt_lines", "SELECT COUNT(*), SUM(net), SUM(COALESCE(cancelled,0)), COUNT(ipd_no) FROM bills")]
    if _sheet.get("k") != k:
        _sheet.update(S=sheet_read(c), k=k)
    return _sheet["S"]


def sheet_read(c):
    """DTH's monthly sheets (loaded: stmt_lines), their Ayushman and TPA lines put together into stays: the same name and kind, not more than nine days between two lines."""
    out, live = [], []
    rows, mid = [r for r in c.execute("SELECT name, amount, scheme, substr(date,1,10), file FROM stmt_lines WHERE sheet='CREDIT' AND scheme IN ('ayushman','tpa') ORDER BY date, id").fetchall() if gap(r[3], r[3]) is not None], {}
    for r in rows:
        mid.setdefault(r[4], []).append(r[3])
    mid, R = dict((k, sorted(v)[len(v) // 2]) for k, v in mid.items()), []
    for n, v, k, d, w in rows:                                             # a year mistyped in the sheet: the file's own days tell it
        off = round((gap(d, mid[w]) or 0) / 365.0)
        e = "%04d%s" % (int(d[:4]) - off, d[4:]) if off else d
        if far(e, mid[w]) > 25 and e[:7] != mid[w][:7]:                    # S1769: or its month: 05-04 in February's file is the 5th of February
            e = "%s-%02d" % (mid[w][:7], min(int(e[8:]), 28))
        if min(d, e) >= "2024-01-01" or e >= LOOK_FROM:
            R.append((n, v, k, e if gap(e, e) is not None else d, d))
    bills = {}
    for n, d, v, i, y in c.execute("SELECT name, substr(bill_date,1,10), net, ipd_no, fy FROM bills WHERE COALESCE(cancelled,0)=0 AND COALESCE(ipd_no,'')<>'' AND bill_date>=?", (LOOK_FROM,)):
        bills.setdefault((d, round(v or 0)), []).append((fold(n), "i%s|%s" % (P.digits(i), y)))
    for n, v, k, d, raw in sorted(R, key=lambda r: r[3]):
        f = fold(n)
        if not f:
            continue
        ip = set(i for g, i in bills.get((d, round(v or 0)), ()) if alike(f, g) >= .6)
        live = [s for s in live if far(d, s["b"]) <= 9]
        g = next((s for s in live if s["scheme"] == k and alike(s["fold"], f) >= .86), None)
        if g:
            g["b"], g["amt"], g["n"], g["ips"] = d, g["amt"] + (v or 0), g["n"] + 1, g["ips"] | ip
            if raw != d:
                g["fix"].append((raw, v or 0))
        else:
            g = {"name": n, "fold": f, "scheme": k, "a": d, "b": d, "amt": v or 0, "n": 1, "ips": ip, "fix": [(raw, v or 0)] if raw != d else []}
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
        if (gap(d, s["a"]) or 0) > 3 or y["dod"] >= "2020" and (gap(s["a"], y["dod"]) or 0) > 3:            # S1769: tested before that admission, or after that discharge
            continue
        g, eq = far(s["a"], d), bool(y["ours"]) and abs(y["ours"] - s["amt"]) <= 1
        q = alike(s["fold"], y["fold"]) if g <= 12 else 0
        if q >= .7 or eq and q >= .45:
            z.append((q + .3 * eq - g / 100.0, y["key"], y))
    return max(z)[2] if z else None


def offers(r, s, xs, held):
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
        if d["stmt"]:                                                      # S1775: confirmed: each of its lines was paid by DTH, and is not looked for on paper
            got += [(fold(r["name"]), r["doa"], "") for r in d["rows"] if r["amt"]]
            continue
        for r in match(d["rows"], xs, d["scheme"], d["month"], d["picks"]):
            all_.append((d, r))
            for x in [r["x"]] + list(r.get("also") or ()) if r["x"] else ():
                got.append((fold(r["name"]), r["doa"], x["key"]))
    held = set(k for _, _, k in got if k)
    if J.has(c, "dthpay_ask"):                                             # S1775: on a confirmed statement, its line waits for an answer
        held |= set(k for (q,) in c.execute("SELECT key FROM dthpay_ask WHERE gone_at IS NULL AND ans IS NULL AND COALESCE(key,'')<>''") for k in q.split("+"))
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


def share(m):
    import lab_month as M                                                  # noqa: PLC0415
    return M.ours(m)


def attach(bp):
    """Called by lab_dthpdf.attach."""
    bp.add_url_rule(P.BASE + "/in/act", "s1763_act", do, methods=["POST"])
    bp.add_url_rule(P.BASE + "/in/see", "s1763_see", P.frame(see))
    import lab_dthlook as K                                                # noqa: PLC0415 -- S1769
    K.attach(bp)
    top = P.TOP
    P.TOP = lambda c, u, T: (top(c, u, T) if top else "") + "<section><h2>%s</h2><div class=f><span>%s</span><a class='b g' href='%s/look'>%s</a></div></section>" % (
        T("काग़ज़ से मिलाना", "Check against paper"), T("जो केस register में नहीं, और statement की जो लाइनें बाकी हैं: जवाब यहीं लिखें", "Stays missing from the register, and the statement lines still open: answer them there"), P.BASE, T("खोलें", "Open"))
