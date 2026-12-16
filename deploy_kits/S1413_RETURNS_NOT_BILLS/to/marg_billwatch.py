#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""marg_billwatch.py -- kit S803_MARG_WATCH_BILLS (12-Nov-2026, Sanjeevni session 438): the Marg watch, Kit 1 -- section B,
"Changed after the day". Plan S434_MARG_WATCH_PLAN_v3 section 0A row 1, section 6, with the owner's rulings D923-D928, D935, D936.

WHAT IT DOES. The same bill, seen in two Marg reports of the same period taken on different days: removed, added late, re-dated, or
its lines changed. It READS the server's own name-free line tables only -- purchase_line (every item-wise purchase export, superseded
or not) and mi_sale_line (every certified sale export) -- never a raw Marg file, never a patient's name.
The five noise rules (plan 6.4): 1 a part export is set aside whole (and a filtered first print is no baseline for "added late") ·
2 "added late" needs the bill dated 3+ days before the earlier export was taken · 3 paise -- under one rupee -- are for the record ·
4 a renamed item is for the record unless both names still hold stock · 5 letter case and spaces in a bill number never make two bills.
A bill is one supplier's number within one financial year (a number used again next April is another bill).  Found here on the live tables (not in the plan): Marg's own purchase rate is
re-set on old bills and moves Marg's "amount" column while the bill's money (the net amount) stays -- kind 'value', for the record.
D935: a purchase bill agrees with its scanned paper TO THE RUPEE or it stays open; nothing about a bill's money is "small".
D926: a changed purchase bill that now agrees with its paper is "Settled by the scanned bill" -- by the Purchase bills page's own
judgement (scan_register.agree / verified and provisional_s781.differences), read, never copied; and only when the paper can tell
the old entry from the new (the money or the date moved).
D936 / D927: View opens, IN THE ROW, the Purchase bills page's own panel -- the scan, the paper's lines beside Marg's, its verdict and
its own taps -- under one strip: what the bill was. No second viewer is built: the panel is made by provisional_s781's functions.
D923 / D924: he closes a row himself, on the row, with a reason; a removed sale bill carries its two choices.

THE PAGE: /finance/sanjeevni/marg-watch -- the doctor only (checker).  Section A (stock moved with no record) is Kit 2.

READ ONLY on everything that exists. It writes ONLY its own two tables -- billwatch_seen (when a finding was first found, whether that
was before the page began, and whether it is to be told) and billwatch_act (his closes, re-opens and Not-OK marks) -- its setting rows
(billchange.*) and audit lines. The taps inside an opened panel are the Purchase bills page's own (its /api/s781/mark), unchanged.
THE PHONE NOTICE IS OFF UNTIL HE TURNS IT ON, on the page (billchange.on; owner_notice's own switches stop it too). Turned on, it tells
only a finding found AFTER that moment, once, and one bill at most once a week. The page itself only reads.

    /root/wa/venv/bin/python3 -B marg_billwatch.py <finance.db> --fill      (the install's history fill: everything found so far is
                                                                             'Before this page' and is never announced)
    /root/wa/venv/bin/python3 -B marg_billwatch.py <finance.db> --show      (counts only; writes nothing)
"""
import collections
import datetime as dt
import hashlib
import json
import os
import re
import sqlite3
import sys

KIT = "S803_MARG_WATCH_BILLS"
VERSION = "1"
PAGE = "/finance/sanjeevni/marg-watch"
PURCHASE_PREFIX = "/finance/purchase"                         # the Purchase bills page's own address: its scan route and its taps
HERE = os.path.dirname(os.path.abspath(__file__))
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
DDL = (
    "CREATE TABLE IF NOT EXISTS billwatch_seen (fkey TEXT PRIMARY KEY, side TEXT NOT NULL, kind TEXT NOT NULL, sup TEXT, bill_no TEXT, "
    "bill_date TEXT, found_at TEXT NOT NULL, before INTEGER NOT NULL DEFAULT 0, counted INTEGER NOT NULL DEFAULT 1, words TEXT, tell INTEGER, line TEXT, judged_at TEXT)",
    "CREATE TABLE IF NOT EXISTS billwatch_act (id INTEGER PRIMARY KEY AUTOINCREMENT, fkey TEXT NOT NULL, action TEXT NOT NULL, "
    "decision TEXT, reason TEXT, by_user TEXT, at TEXT NOT NULL)",
    "CREATE INDEX IF NOT EXISTS billwatch_act_fkey ON billwatch_act (fkey, id)",
)
DECISIONS = {"stands": "The sale stands", "cancelled": "The sale was cancelled", "ok": "OK", "notok": "Not OK", "lot": "OK — with the lot"}

_db = _require = None


# ====================================================================== the engine (reads only; name-free tables)
PART_SHARE = 0.90        # noise rule 1: an export holding under 90% of the previous export's bills for the shared dates ...
PART_MIN_GONE = 3        # ... and at least three bills short of it, is a part print: set aside whole (one or two bills gone are findings)
PART_FWD_SHARE = 1.0 / 3  # rule 1 looking forward: a list that held under a THIRD of the bills it should have is no baseline for "added late"
LATE_DAYS = 3            # noise rule 2: "added late" only when the bill is dated 3 or more days before the earlier export was taken
PAISE_ABS = 100          # noise rule 3: the amount differs by less than one rupee (D935: a rupee is never "for the record")
RECORD_KINDS = ("paise", "rename", "value")                   # line changes that are for the record: never counted, never told


def _d(s):
    try:
        return dt.date.fromisoformat(str(s or "")[:10])
    except ValueError:
        return None


def _taken(stamp):
    """Marg's export stamp YYYYMMDD-HHMMSS -> datetime (IST, naive); None when malformed."""
    try:
        return dt.datetime.strptime(str(stamp or "")[:15], "%Y%m%d-%H%M%S")
    except ValueError:
        return None


def _fy(d):
    """The financial year a bill's date falls in (April to March), as its starting year; '' when undated."""
    x = _d(d)
    return "" if x is None else str(x.year if x.month >= 4 else x.year - 1)


def billno_norm(s):
    """Noise rule 5: letter case and spaces in a bill number never make two bills."""
    return re.sub(r"\s+", "", str(s or "").upper())


def _num(v):
    try:
        return float(v) if v is not None and str(v).strip() != "" else 0.0
    except (TypeError, ValueError):
        return 0.0


def _g(v):
    return ("%g" % v) if v is not None else ""


def _table(con, name):
    return bool(con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone())


def purchase_exports(con):
    """Every item-wise purchase export the server holds, superseded or not, oldest first: [dict(md5, type, f, t, stamp, taken, bills)].
    bills: {(supplier_norm, bill no. normalised, financial year): dict(sup, no, date, lines)}; a line: dict(item, pack, qty, free, rate_p,
    amt_p, val_p, disc, tax). The date is not part of a bill's identity (a re-dated bill is one finding) -- its financial year is.
    amt_p is the line's NET amount -- what the bill charges (after discount, with tax): the money the vendor's total is made of (D935).
    val_p is Marg's own "amount" column, (quantity + free) x Marg's purchase rate: the value Marg puts on the stock. It moves when the
    purchase rate is re-set in Marg and the bill's money does not -- such a change is kind 'value', for the record, never a bill change."""
    by = {}
    for r in con.execute("SELECT source_md5, supplier_norm, bill_no, bill_date, item, packing, qty, free, rate_p, amount_p, net_amount_p, discount_pct, tax "
                         "FROM purchase_line WHERE COALESCE(direction,'PURCHASE')='PURCHASE' ORDER BY id"):
        if not str(r[2] or "").strip() or not str(r[1] or "").strip():
            continue                                           # a line that could not be put on a bill is not judged
        key = (str(r[1]).strip().upper(), billno_norm(r[2]), _fy(r[3]))
        b = by.setdefault(r[0], {}).setdefault(key, dict(sup=str(r[1]).strip().upper(), no=str(r[2]).strip(), date=str(r[3] or "")[:10], lines=[]))
        amt = r[10] if r[10] is not None else r[9]
        b["lines"].append(dict(item=re.sub(r"\s+", " ", str(r[4] or "")).strip().upper(), pack=str(r[5] or "").strip(), qty=_num(r[6]), free=_num(r[7]),
                               rate_p=int(r[8] or 0), amt_p=int(amt or 0), val_p=int(r[9] or 0), disc=_num(r[11]), tax=_num(r[12])))
    out = []
    for r in con.execute("SELECT md5, type, period_from, period_to, export_stamp, n_rows FROM purchase_export WHERE type IN ('ITEMWISE','BILLITEMWISE') "
                         "ORDER BY export_stamp, n_rows, md5"):
        tk = _taken(r[4])
        f, t = _d(r[2]), _d(r[3])
        if tk is None or f is None or t is None or r[0] not in by:
            continue
        out.append(dict(md5=r[0], type=r[1], f=f, t=t, stamp=r[4], taken=tk, bills=by[r[0]]))
    return out


def sale_exports(con):
    """Every certified sale export (bill-wise, with items) the server holds, oldest first; the same shape. A sale bill's identity is its
    number and its day. A line: dict(item, pack, qty, free, rate_p, amt_p) with qty = Marg's quantity text."""
    if not (_table(con, "mi_sale_line") and _table(con, "mi_file")):
        return []
    files = {}
    for r in con.execute("SELECT md5, date_from, date_to, stamp FROM mi_file WHERE type='SALE_BILLWISE' AND verdict='VERIFIED'"):
        tk, f, t = _taken(r[3]), _d(r[1]), _d(r[2])
        if tk and f and t:
            files[r[0]] = dict(md5=r[0], type="SALE", f=f, t=t, stamp=r[3], taken=tk, bills={})
    for r in con.execute("SELECT md5, bill_date, bill_no, is_return, item_name, pack, qty_raw, amount_p FROM mi_sale_line ORDER BY rowid"):
        e = files.get(r[0])
        if e is None or not str(r[2] or "").strip():
            continue
        key = ("SALE", billno_norm(r[2]) + "|" + str(r[1] or "")[:10])
        b = e["bills"].setdefault(key, dict(sup="SALE", no=str(r[2]).strip(), date=str(r[1] or "")[:10], ret=int(r[3] or 0), lines=[]))
        b["lines"].append(dict(item=re.sub(r"\s+", " ", str(r[4] or "")).strip().upper(), pack=str(r[5] or "").strip(), qty=str(r[6] or "").strip(),
                               free=0.0, rate_p=0, amt_p=int(r[7] or 0), val_p=0, disc=0.0, tax=0.0))
    return sorted((e for e in files.values() if e["bills"]), key=lambda e: (e["stamp"], e["md5"]))


def _lkey(l):
    return (l["item"], l["qty"], l["free"], l["rate_p"], l["amt_p"])


def _paise(a_amt, b_amt):
    return abs(int(b_amt) - int(a_amt)) < PAISE_ABS


def _qf(lines):
    """(quantity, free) summed; a sale line's quantity is text, so the texts joined in order."""
    if lines and isinstance(lines[0]["qty"], str):
        return " + ".join(l["qty"] for l in lines), 0.0
    return sum(l["qty"] for l in lines), sum(l["free"] for l in lines)


def diff_lines(was, now, stock_names=None):
    """The line changes between two readings of one bill: [dict(kind, item, was, now, d_amt_p, d_qty)].
    kind: paise (rule 3) | value (Marg's purchase rate only) | amount | qty | rename (rule 4) | item | added | removed.  stock_names: the item names Marg holds stock of now."""
    A, B = list(was), list(now)
    same = []                                                  # unchanged in the bill's money; Marg's own valuation of the line moved
    for l in list(A):                                          # 1 the lines that did not change
        k = _lkey(l)
        m = next((x for x in B if _lkey(x) == k), None)
        if m is not None:
            A.remove(l)
            B.remove(m)
            if abs(int(m.get("val_p") or 0) - int(l.get("val_p") or 0)) >= max(PAISE_ABS, 1):
                same.append((l, m))
    out = [dict(kind="value", item=a["item"], was=[a], now=[b], d_amt_p=0, d_qty=0) for a, b in same]
    for item in sorted({l["item"] for l in A} & {l["item"] for l in B}):      # 2 the same item on both sides
        a = [l for l in A if l["item"] == item]
        b = [l for l in B if l["item"] == item]
        A = [l for l in A if l["item"] != item]
        B = [l for l in B if l["item"] != item]
        (qa, fa), (qb, fb) = _qf(a), _qf(b)
        d_amt = sum(l["amt_p"] for l in b) - sum(l["amt_p"] for l in a)
        if qa != qb or fa != fb:
            kind = "qty"
        elif len(a) == len(b) == 1 and a[0]["rate_p"] == b[0]["rate_p"] and _paise(a[0]["amt_p"], b[0]["amt_p"]):
            kind = "paise"
        elif abs(d_amt) < PAISE_ABS:
            kind = "paise"
        else:
            kind = "amount"
        d_qty = None if isinstance(qa, str) else (qb + fb) - (qa + fa)
        out.append(dict(kind=kind, item=item, was=a, now=b, d_amt_p=d_amt, d_qty=d_qty))
    for a in list(A):                                          # 3 rule 4: a line gone and a line come with the same quantity, free, rate and amount
        m = next((x for x in B if (x["qty"], x["free"], x["rate_p"], x["amt_p"]) == (a["qty"], a["free"], a["rate_p"], a["amt_p"])), None)
        if m is None:
            continue
        A.remove(a)
        B.remove(m)
        both = stock_names is not None and a["item"] in stock_names and m["item"] in stock_names
        out.append(dict(kind="item" if both else "rename", item=m["item"], was=[a], now=[m], d_amt_p=0, d_qty=0 if both else None))
    for a in A:                                                # 4 what is left
        out.append(dict(kind="removed", item=a["item"], was=[a], now=[], d_amt_p=-a["amt_p"], d_qty=None if isinstance(a["qty"], str) else -(a["qty"] + a["free"])))
    for b in B:
        out.append(dict(kind="added", item=b["item"], was=[], now=[b], d_amt_p=b["amt_p"], d_qty=None if isinstance(b["qty"], str) else (b["qty"] + b["free"])))
    return out


def _is_part(x, prev):
    """Noise rule 1. (part?, bills of x on the shared dates, bills of prev on them)."""
    f, t = max(x["f"], prev["f"]), min(x["t"], prev["t"])
    if f > t:
        return False, 0, 0
    def n(e):
        return sum(1 for b in e["bills"].values() if (_d(b["date"]) and f <= _d(b["date"]) <= t))
    nx, np_ = n(x), n(prev)
    return (np_ > 0 and nx < PART_SHARE * np_ and (np_ - nx) >= PART_MIN_GONE), nx, np_


def compare(exports, side, stock_names=None, part_rule=True, record_kinds=RECORD_KINDS):
    """Walk the exports of one kind, oldest first, and say what changed in a bill between two of them.
    -> (findings, parts). A finding: dict(side, sup, no, date, kind, was_md5, now_md5, was_stamp, now_stamp, was, now, changes, rupee_p,
    redated, record) -- kind: gone | late | changed | redated; record=True when every line change is of record_kinds (paise, a rename,
    Marg's own purchase rate -- and, for a sale bill, its money: D917) and the date did not move: listed for the record, never counted.
    parts: the exports rule 1 names: [dict(md5, stamp, f, t, n, of[, fwd])] -- a part print set aside whole; with fwd=True a filtered
    print that is only refused as a baseline for "added late" (it is still read for removed and changed bills)."""
    findings, parts = [], []
    last = {}                                                  # (type, key) -> dict(bill, e) : the newest reading of the bill
    gone = {}                                                  # (type, key) -> the 'gone' finding, should the bill come back
    done = []                                                  # the exports walked (not parts), in order
    for x in exports:
        prev = next((p for p in reversed(done) if p["type"] == x["type"] and max(p["f"], x["f"]) <= min(p["t"], x["t"])), None)
        if part_rule and prev is not None:
            part, nx, np_ = _is_part(x, prev)
            if part:
                parts.append(dict(md5=x["md5"], stamp=x["stamp"], f=x["f"], t=x["t"], n=nx, of=np_))
                continue
        late_c = {}                                            # baseline md5 -> the 'added late' findings this export makes against it
        for key, b in x["bills"].items():
            bd = _d(b["date"])
            tk = (x["type"], key)
            old = last.get(tk)
            if old is not None and tk in gone:                 # it was gone, and is back
                g = gone.pop(tk)
                ch = diff_lines(old["bill"]["lines"], b["lines"], stock_names)
                red = old["bill"]["date"] != b["date"]
                if not ch and not red:
                    findings[:] = [z for z in findings if z is not g]      # gone in one report, back unchanged in the next: no finding
                else:
                    g.update(kind="redated" if (red and not ch) else "changed", now=b, date=b["date"], now_md5=x["md5"], now_stamp=x["stamp"], changes=ch,
                             rupee_p=sum(c["d_amt_p"] for c in ch), redated=red, record=(not red) and all(c["kind"] in record_kinds for c in ch))
            elif old is not None:
                ch = diff_lines(old["bill"]["lines"], b["lines"], stock_names)
                red = old["bill"]["date"] != b["date"]
                if ch or red:
                    findings.append(dict(side=side, sup=b["sup"], no=b["no"], date=b["date"], kind="redated" if (red and not ch) else "changed",
                                         was_md5=old["e"]["md5"], now_md5=x["md5"], was_stamp=old["e"]["stamp"], now_stamp=x["stamp"],
                                         was=old["bill"], now=b, changes=ch, rupee_p=sum(c["d_amt_p"] for c in ch), redated=red,
                                         record=(not red) and all(c["kind"] in record_kinds for c in ch)))
            else:                                              # never seen: was there an earlier report that should have held it?
                e0 = None
                if bd is not None:
                    for p in reversed(done):
                        if p["type"] != x["type"] or not (p["f"] <= bd <= p["t"]):
                            continue
                        if side == "purchase" and (p["taken"].date() - bd).days < LATE_DAYS:
                            continue                           # rule 2: keyed after that export was taken
                        if side == "sale" and p["taken"].date() <= bd:
                            continue                           # the day's own report, taken before the day ended
                        e0 = p
                        break
                if e0 is not None:
                    lf = dict(side=side, sup=b["sup"], no=b["no"], date=b["date"], kind="late", was_md5=e0["md5"], now_md5=x["md5"],
                              was_stamp=e0["stamp"], now_stamp=x["stamp"], was=None, now=b, changes=[],
                              rupee_p=sum(l["amt_p"] for l in b["lines"]), redated=False, record=False)
                    findings.append(lf)
                    late_c.setdefault(e0["md5"], (e0, []))[1].append(lf)
            last[tk] = dict(bill=b, e=x)
        if part_rule and side == "purchase":                   # rule 1, looking forward: a filtered first print is no baseline
            for p, lfs in late_c.values():
                elig = sum(1 for b in x["bills"].values() if _d(b["date"]) and p["f"] <= _d(b["date"]) <= p["t"] and (p["taken"].date() - _d(b["date"])).days >= LATE_DAYS)
                held = elig - len(lfs)
                if len(lfs) >= PART_MIN_GONE and held < PART_FWD_SHARE * elig:
                    drop = {id(z) for z in lfs}
                    findings[:] = [z for z in findings if id(z) not in drop]
                    parts.append(dict(md5=p["md5"], stamp=p["stamp"], f=p["f"], t=p["t"], n=held, of=elig, fwd=True))
        for (tp, key), old in list(last.items()):              # a bill the report should hold, and does not
            if tp != x["type"] or key in x["bills"] or (tp, key) in gone:
                continue
            bd = _d(old["bill"]["date"])
            if bd is None or not (x["f"] <= bd <= x["t"]) or old["e"] is x:
                continue
            g = dict(side=side, sup=old["bill"]["sup"], no=old["bill"]["no"], date=old["bill"]["date"], kind="gone", was_md5=old["e"]["md5"],
                     now_md5=x["md5"], was_stamp=old["e"]["stamp"], now_stamp=x["stamp"], was=old["bill"], now=None, changes=[],
                     rupee_p=-sum(l["amt_p"] for l in old["bill"]["lines"]), redated=False, record=False)
            findings.append(g)
            gone[(tp, key)] = g
        done.append(x)
    return findings, parts


# ====================================================================== the store, the settings, the neighbours
def now_ist():
    return dt.datetime.now(IST).replace(tzinfo=None, microsecond=0)


def now_iso():
    return now_ist().isoformat(sep=" ")


def ensure(con):
    ask_ensure(con)                                           # S814
    rpt_ensure(con)                                           # S815
    for q in DDL:
        con.execute(q)


def setting(con, key, default=""):
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
        return str(r[0]) if r and r[0] is not None else default
    except sqlite3.Error:
        return default


def is_on(con):
    """The phone notice: OFF until he turns it on, on the page."""
    return setting(con, "billchange.on", "off").strip().lower() == "on"


def _shared_path():
    shared = os.environ.get("SHARED_LIB_DIR") or os.path.join(os.path.dirname(HERE), "shared")
    if os.path.isdir(shared) and shared not in sys.path:
        sys.path.append(shared)                                # cron runs from /root/finance with no SHARED_LIB_DIR (as owner_notice does)
    if HERE not in sys.path:
        sys.path.insert(0, HERE)


def SR():
    _shared_path()
    import scan_register                                      # noqa: PLC0415 -- the Purchase bills page's register; called, never changed
    return scan_register


def PV():
    _shared_path()
    import provisional_s781                                   # noqa: PLC0415 -- the Purchase bills page's comparison panel; called, never changed
    return provisional_s781


def esc(s):
    return (str("" if s is None else s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;").replace("'", "&#39;"))


def rs(p, sign=False):
    """Paise -> rupees in his reading: Indian grouping, the paise shown only when there are any; sign: +/- in front."""
    p = int(p or 0)
    a = abs(p)
    whole, pa = divmod(a, 100)
    s = str(whole)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts + [tail])
    out = "₹" + s + ((".%02d" % pa) if pa else "")
    if sign:
        return ("−" if p < 0 else "+") + out if p else out
    return ("−" + out) if p < 0 else out


def dmon(iso, year=False):
    d = _d(iso)
    if not d:
        return str(iso or "")
    return "%d-%s%s" % (d.day, d.strftime("%b"), ("-%d" % d.year) if (year or d.year != now_ist().year) else "")


_SAME_DAY = set()                                             # S811: days on which two or more lists of one kind were taken


def same_day(*lists):
    """S811: note the days on which two or more lists of one kind were taken -- stamp_day then shows the time on them, so the
    part list of 11-Nov 11:05:03 and the full one of 11:05:17 no longer read as one "taken 11-Nov"."""
    n = {}
    for ex in lists:
        for e in ex:
            k = (e.get("type") or "", e["taken"].date().isoformat())       # two lists of the SAME kind on one day
            n[k] = n.get(k, 0) + 1
    days = {d for (_t, d), c in n.items() if c > 1}
    _SAME_DAY.clear()
    _SAME_DAY.update(days)


def stamp_day(stamp):
    t = _taken(stamp)
    if not t:
        return str(stamp or "")
    d = t.date().isoformat()
    return dmon(d) + (t.strftime(" %H:%M") if d in _SAME_DAY else "")


def month_name(ym):
    try:
        return dt.date(int(ym[:4]), int(ym[5:7]), 1).strftime("%B %Y")
    except (ValueError, TypeError):
        return str(ym or "undated")


def stock_names(con):
    """The item names Marg holds stock of in its newest closing report (noise rule 4); None when no closing is on the server."""
    try:
        r = con.execute("SELECT MAX(as_on) FROM stock_snapshot").fetchone()
        if not r or not r[0]:
            return None
        return {re.sub(r"\s+", " ", str(x[0] or "")).strip().upper() for x in con.execute("SELECT item FROM stock_snapshot WHERE as_on=? AND qty>0", (r[0],))}
    except sqlite3.Error:
        return None


def fkey(f):
    """A finding's own key: the bill, what happened to it, and the report that first showed it. The same finding keeps its key for ever."""
    raw = "|".join([f["side"], f["sup"], billno_norm(f["no"]), f["date"] if f["side"] == "sale" else _fy(f["date"]),
                    "late" if f["kind"] == "late" else "gone" if f["kind"] == "gone" else "changed", str(f.get("now_md5") or "")])
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


# ====================================================================== words for a finding
def _sale_qty(q):
    """Marg's sale quantity text 'packs:loose' -> his words."""
    m = re.match(r"^\s*(\d+)\s*:\s*(\d+)\s*$", str(q or ""))
    if not m:
        try:
            return _g(float(str(q or "").strip()))
        except ValueError:
            return str(q or "")
    a, b = int(m.group(1)), int(m.group(2))
    return " + ".join(x for x in (("%d" % a) if a else "", ("%d loose" % b) if b else "") if x) or "0"


def qf(l):
    if isinstance(l["qty"], str):
        return _sale_qty(l["qty"])
    return _g(l["qty"]) + ((" + %s free" % _g(l["free"])) if l["free"] else "")


def qfs(lines):
    return " and ".join(qf(l) for l in lines)


def change_words(c):
    """One line change in his words (plain text; escaped where it is shown)."""
    k, a, b = c["kind"], c["was"], c["now"]
    if k == "qty" or (k == "amount" and len(a) != len(b)):
        if len(a) == 1 and len(b) > 1:
            return "%s — %s split into %s" % (c["item"], qfs(a), qfs(b))
        return "%s — quantity %s → %s" % (c["item"], qfs(a), qfs(b))
    if k == "amount" and a and isinstance(a[0]["qty"], str):   # a sale line carries Marg's rate per pack, not an amount
        return "%s — rate per pack %s → %s, the same quantity" % (c["item"], rs(sum(l["amt_p"] for l in a)), rs(sum(l["amt_p"] for l in b)))
    if k == "amount":
        bits = []
        if len(a) == len(b) == 1:                              # say WHAT moved the money: the rate, the GST or the discount
            if a[0]["rate_p"] != b[0]["rate_p"]:
                bits.append("rate %s → %s" % (rs(a[0]["rate_p"]), rs(b[0]["rate_p"])))
            if a[0].get("tax", 0) != b[0].get("tax", 0):
                bits.append("GST %s%% → %s%%" % (_g(a[0].get("tax", 0)), _g(b[0].get("tax", 0))))
            if a[0].get("disc", 0) != b[0].get("disc", 0):
                bits.append("discount %s%% → %s%%" % (_g(a[0].get("disc", 0)), _g(b[0].get("disc", 0))))
        return "%s — %samount %s → %s, the same quantity" % (c["item"], (", ".join(bits) + "; ") if bits else "", rs(sum(l["amt_p"] for l in a)),
                                                             rs(sum(l["amt_p"] for l in b)))
    if k == "item":
        return "Item changed on the bill — %s → %s (%s)" % (a[0]["item"], b[0]["item"], qf(b[0]))
    if k == "rename":
        return "renamed in Marg — %s → %s" % (a[0]["item"], b[0]["item"])
    if k == "added":
        return "Line added — %s, %s" % (c["item"], qf(b[0]))
    if k == "removed":
        return "Line removed — %s, %s" % (c["item"], qf(a[0]))
    if k == "value":
        return "%s — Marg's own value of the line %s → %s; the bill's money is unchanged" % (c["item"], rs(a[0].get("val_p")), rs(b[0].get("val_p")))
    return "%s — differs by paise" % c["item"]


def what_words(f):
    side_sale = f["side"] == "sale"
    if f["kind"] == "gone":
        return "Bill removed from Marg"
    if f["kind"] == "late":
        return "Sale bill added after the day's report" if side_sale else "Bill added late"
    parts = []
    if f.get("redated") and f.get("was"):
        parts.append("Bill date changed — %s → %s" % (dmon(f["was"]["date"]), dmon(f["now"]["date"])))
    rk = RECORD_KINDS + (("amount",) if side_sale else ())
    ch = sorted(f["changes"], key=lambda c: c["kind"] in rk)      # the changes that count come first
    parts += [change_words(c) for c in ch[:3]]
    if len(ch) > 3:
        parts.append("and %d more line%s" % (len(ch) - 3, "" if len(ch) - 3 == 1 else "s"))
    return "; ".join(parts) or "changed"


def effect_words(f):
    """What the change means for the quantity on the bill (packs as Marg bills them). Marg's own stock moves are section A's (Kit 2)."""
    if f["side"] == "sale":
        n = len((f["was"] or f["now"])["lines"])
        if f["kind"] == "gone":
            return "%d item%s back in Marg's stock" % (n, "" if n == 1 else "s")
        if f["kind"] == "late":
            return "%d item%s sold on a bill made after the report" % (n, "" if n == 1 else "s")
        return "the bill's items or quantities changed"
    if f["kind"] == "late":
        return "the bill's goods entered Marg's stock late"
    if f["kind"] == "gone":
        return "the bill's goods left Marg's stock"
    mv = []
    for c in f["changes"]:
        if c["kind"] == "item":
            n = c["now"][0]["qty"] + c["now"][0]["free"]
            mv.append("%s −%s, %s +%s" % (c["was"][0]["item"], _g(n), c["now"][0]["item"], _g(n)))
        elif c["kind"] in ("qty", "added", "removed") and c.get("d_qty"):
            mv.append("%s %s%s" % (c["item"], "+" if c["d_qty"] > 0 else "−", _g(abs(c["d_qty"]))))
    return ("Quantity on the bill (free goods included): " + "; ".join(mv[:4]) + (" …" if len(mv) > 4 else "")) if mv else ""


def seen_words(f):
    a, b = stamp_day(f["was_stamp"]), stamp_day(f["now_stamp"])
    if f["kind"] == "gone":
        return "In the report taken %s · gone in the one taken %s" % (a, b)
    if f["kind"] == "late":
        return "Not in the report taken %s · in the one taken %s" % (a, b)
    return "As before in the report taken %s · changed in the one taken %s" % (a, b)


def notice_line(f):
    """The one line told to him for a new finding that counts (plan 6.5)."""
    who = "Sale bill %s" % f["no"] if f["side"] == "sale" else "%s bill %s" % (" ".join(f["sup"].split()).title(), f["no"])
    amt = f.get("bill_p") if f.get("bill_p") is not None else abs(int(f.get("rupee_p") or 0))
    if f["kind"] == "gone":
        return "%s (%s, %s) is gone from Marg; %s." % (who, dmon(f["date"]), rs(abs(amt)), effect_words(f))
    if f["kind"] == "late":
        return "%s (%s, %s) was added after its day's report." % (who, dmon(f["date"]), rs(abs(amt)))
    return "%s (%s): %s." % (who, dmon(f["date"]), what_words(f))


# ====================================================================== the paper: the Purchase bills page's own judgement, read
class Paper(object):
    """One read of what the Purchase bills page knows, for one request: the scans, the pairs, its context; its differences by month."""

    def __init__(self, con):
        self.con, self.ok, self.why = con, False, ""
        self.scans, self.links, self.cx, self._diff = {}, {}, None, {}
        try:
            S = SR()
            sc = S.asset_scans(con)
            if sc is None:
                self.why = "the scanned bills could not be read just now"
                return
            self.scans, self.links, self.cx, self.ok = sc, S.links(con), S.Ctx(con), True
        except Exception as e:                                # noqa: BLE001 -- the page never falls with the paper side
            self.why = "the scanned bills could not be read just now (%s)" % e.__class__.__name__

    def bill(self, f):
        """The bill as the server holds it now (purchase_bill, effective), or None."""
        try:
            pa = SR()._pa()
            rows = [dict(r) for r in self.con.execute("SELECT b.* FROM purchase_bill b WHERE b.supplier_norm=? AND " + pa.EFF_BILL, (f["sup"],))]
        except Exception:                                     # noqa: BLE001
            return None
        rows = [b for b in rows if billno_norm(b["bill_no"]) == billno_norm(f["no"])]
        if not rows:
            return None
        want = (f.get("now") or f.get("was") or {}).get("date")
        same = [b for b in rows if str(b.get("bill_date") or "")[:10] == want]
        return (same or sorted(rows, key=lambda b: b["id"]))[-1]

    def differs(self, b):
        """provisional_s781's own row for this bill when Marg differs from its scan (and is not cleared by him), else None."""
        month = str(b.get("month") or str(b.get("bill_date") or "")[:7])
        if month not in self._diff:
            try:
                self._diff[month] = {int(x["bill"]["id"]): x for x in PV().differences(self.con, month, self.scans)}
            except Exception:                                 # noqa: BLE001
                self._diff[month] = None
        d = self._diff[month]
        if d is None:
            return "unread"
        x = d.get(int(b["id"]))
        return x if (x is not None and not x.get("cleared")) else None

    def state(self, f):
        """dict(state, bill, sid, paper_p, marg_p, words). state: settled | differs | agrees | no_paper | no_bill | unread.
        settled = that page's verdict agrees, to the rupee (D935), AND the paper can tell the old entry from the new (D926)."""
        if f["side"] != "purchase":
            return dict(state="sale", bill=None, sid=None, words="A sale bill has no paper.")
        if not self.ok:
            return dict(state="unread", bill=None, sid=None, words="Not judged against the paper: %s." % self.why)
        b = self.bill(f)
        if b is None:
            return dict(state="no_bill", bill=None, sid=None, words=("The bill is no longer in Marg, so there is no paper to check it against." if f["kind"] == "gone" else
                                                                     "The server's current list of bills does not hold this bill yet, so its paper cannot be shown here."))
        lk = self.links.get(int(b["id"]))
        if not lk or int(lk["scan"]) not in self.scans:
            return dict(state="no_paper", bill=b, sid=None, marg_p=int(b["amount_p"] or 0), words="No scanned bill on file.")
        S = SR()
        s = self.scans[int(lk["scan"])]
        out = dict(bill=b, sid=int(lk["scan"]), stamp=s.get("stamp_no") or "#%d" % int(lk["scan"]), marg_p=int(b["amount_p"] or 0))
        try:
            a = S.agree(self.cx, s, b)
            sp = a.get("scan_p")
            out["paper_p"] = sp
            rupee = sp not in (None, 0) and abs(abs(int(sp)) - abs(int(b["amount_p"] or 0))) < 100       # D935: to the rupee, in every month
            ver = bool(S.verified(a)) and rupee
            dx = self.differs(b)
        except Exception as e:                                # noqa: BLE001
            out.update(state="unread", words="Not judged against the paper (%s)." % e.__class__.__name__)
            return out
        if dx == "unread":
            out.update(state="unread", words="Not judged against the paper: its lines could not be compared just now.")
            return out
        if dx is not None or not ver:
            why = ""
            try:
                why = PV().chip(dx) if dx is not None else ("the paper's total is not read" if sp in (None, 0) else
                                                           "Marg differs by %s" % rs(abs(abs(int(sp)) - abs(int(b["amount_p"] or 0)))) if not rupee
                                                           else "the bill number or the supplier does not agree with the scan")
            except Exception:                                 # noqa: BLE001
                why = "Marg differs"
            out.update(state="differs", words="Marg differs from the paper — %s." % why, dx=dx)
            return out
        tells = (f["kind"] == "late" or abs(int(f.get("rupee_p") or 0)) >= 100
                 or (f.get("redated") and a.get("date") == "agree"))
        out.update(state="settled" if tells else "agrees",
                   words=("Paper matches ✓ — paper %s, Marg %s." % (rs(abs(int(sp))), rs(abs(int(b["amount_p"] or 0))))) if tells else
                   ("The paper's total agrees (%s) — but the money did not change, so the total cannot say which entry is right. "
                    "The name and quantity printed on the paper decide." % rs(abs(int(sp)))))
        return out


# ====================================================================== the findings, whole
def _bill_total(con, f):
    """A sale bill's own total and how it was paid, from the day's first reading (sale_bill keeps it: plan R9)."""
    try:
        r = con.execute("SELECT net_p, cash_p, noncash_p FROM sale_bill WHERE bill_no=? AND business_date=?", (f["no"], f["date"])).fetchone()
    except sqlite3.Error:
        r = None
    if not r:
        return None, ""
    net, cash, non = int(r[0] or 0), int(r[1] or 0), int(r[2] or 0)
    return net, ("cash" if cash and not non else "UPI or credit" if non and not cash else "cash and UPI" if cash and non else "")


def acts(con):
    """{fkey: the last act dict(action, decision, reason, by_user, at)}."""
    out = {}
    try:
        for r in con.execute("SELECT fkey, action, decision, reason, by_user, at FROM billwatch_act ORDER BY id"):
            out[r[0]] = dict(action=r[1], decision=r[2], reason=r[3] or "", by=r[4] or "", at=r[5])
    except sqlite3.Error:
        pass
    return out


def seen(con):
    out = {}
    try:
        for r in con.execute("SELECT fkey, found_at, before FROM billwatch_seen"):
            out[r[0]] = dict(found_at=r[1], before=int(r[2] or 0))
    except sqlite3.Error:
        pass
    return out


def build(con, paper=True):
    """Everything the page shows: dict(findings, record, parts, paper_ok, paper_why, since). Reads only.
    A finding gains: fkey, month, what, effect, seen, bill_p, pay, paper (Paper.state), status, act, found_at, before."""
    names = stock_names(con)
    pe, se = purchase_exports(con), sale_exports(con)
    same_day(pe, se)                                          # S811: a day that has two lists shows their times
    pur, parts = compare(pe, "purchase", names)
    sal, _p = compare(se, "sale", None, part_rule=False, record_kinds=RECORD_KINDS + ("amount",))
    P = Paper(con) if paper else None
    A, SN = acts(con), seen(con)
    since = setting(con, "billchange.since", "")
    out, record = [], []
    for f in pur + sal:
        f["fkey"] = fkey(f)
        f["month"] = str((f.get("now") or f.get("was") or {}).get("date") or f["date"])[:7]
        f["what"], f["effect"], f["seen"] = what_words(f), effect_words(f), seen_words(f)
        f["bill_p"], f["pay"] = (None, "")
        if f["side"] == "sale":                               # a sale line carries Marg's RATE per pack: its money is rate x quantity
            f["bill_p"], f["pay"] = _bill_total(con, f)
            was_p = sum(_sale_amount_p(l) for l in f["was"]["lines"]) if f.get("was") else 0
            now_p = sum(_sale_amount_p(l) for l in f["now"]["lines"]) if f.get("now") else 0
            if f["kind"] == "gone":
                f["rupee_p"] = -(f["bill_p"] if f["bill_p"] is not None else was_p)
            elif f["kind"] == "late":
                f["rupee_p"] = f["bill_p"] if f["bill_p"] is not None else now_p
            else:
                f["rupee_p"] = now_p - was_p
        sn = SN.get(f["fkey"])
        f["found_at"], f["before"] = (sn["found_at"], sn["before"]) if sn else ("", 0 if _after_began(f, since) else 1)
        f["act"] = A.get(f["fkey"])
        if f["record"]:
            f["paper"], f["status"] = None, "record"
            record.append(f)
            continue
        f["paper"] = P.state(f) if P is not None else dict(state="unread", bill=None, sid=None, words="")
        act = f["act"] or {}
        if act.get("action") == "close":
            f["status"] = "closed"
        elif act.get("action") in ("reopen", "notok"):
            f["status"] = "open"
        elif f["paper"]["state"] == "settled":
            f["status"] = "settled"
        else:
            f["status"] = "open"
        out.append(f)
    key = lambda f: (f["month"], f["date"], f["sup"], f["no"])     # noqa: E731
    out.sort(key=key, reverse=True)
    record.sort(key=key, reverse=True)
    return dict(findings=out, record=record, parts=parts, paper_ok=bool(P and P.ok), paper_why=(P.why if P else ""), since=since)


def _after_began(f, since):
    """Is this finding of the page's own time? Only when the report that first showed it was TAKEN after the page began: a report of an
    older day that arrives late brings history, and history is never new (and never told)."""
    if not since:
        return False
    t = _taken(f.get("now_stamp"))
    try:
        return t is not None and t >= dt.datetime.fromisoformat(since.replace(" ", "T")[:19])
    except ValueError:
        return False


def refresh(con, fill=False):
    """Note every finding not seen before, with the time it was found. fill=True (the install): everything found now is 'Before this
    page' and the page begins now. Until the page has begun (billchange.since) nothing is noted -- and so nothing can be announced.
    -> (new rows, total findings). Writes billwatch_seen and, at the fill, the billchange.* settings; nothing else."""
    ensure(con)
    since = setting(con, "billchange.since", "")
    if not since and not fill:
        return 0, 0
    sig = _signature(con)
    if not fill and sig and sig == setting(con, "billchange.sig", ""):
        return 0, 0                                            # no new report since the last look: nothing can be new
    B = build(con, paper=False)
    have = seen(con)
    ts = now_iso()
    n = 0
    for f in B["findings"] + B["record"]:
        if f["fkey"] in have:
            continue
        con.execute("INSERT OR IGNORE INTO billwatch_seen (fkey, side, kind, sup, bill_no, bill_date, found_at, before, counted, words) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (f["fkey"], f["side"], f["kind"], f["sup"], f["no"], f["date"], ts, 1 if (fill or not _after_began(f, since)) else 0,
                     0 if f["record"] else 1, f["what"][:300]))
        n += 1
    if fill and not since:
        con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES ('billchange.since', ?, 'S803: the Marg watch began; what was found before this is never announced')", (ts,))
        con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES ('billchange.on', 'off', 'S803: the phone notice of a changed bill -- off until he turns it on, on the page')")
    con.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES ('billchange.sig', ?, 'S803: the reports the Marg watch last compared')", (sig,))
    con.commit()
    return n, len(B["findings"]) + len(B["record"])


def _signature(con):
    """What the compare reads, in one line: it changes when a purchase or sale report arrives (or is retired)."""
    try:
        a = con.execute("SELECT COUNT(*), COALESCE(MAX(export_stamp),''), COALESCE(SUM(n_rows),0) FROM purchase_export WHERE type IN ('ITEMWISE','BILLITEMWISE')").fetchone()
        b = con.execute("SELECT COUNT(*), COALESCE(MAX(stamp),'') FROM mi_file WHERE type='SALE_BILLWISE' AND verdict='VERIFIED'").fetchone() if _table(con, "mi_file") else (0, "")
        c = con.execute("SELECT COALESCE(MAX(as_on),'') FROM stock_snapshot").fetchone() if _table(con, "stock_snapshot") else ("",)
        return "%s:%s:%s|%s:%s|%s" % (a[0], a[1], a[2], b[0], b[1], c[0])
    except sqlite3.Error:
        return ""


TELL_DAYS = 2            # a finding is told within two days of being found, or not at all
ONCE_DAYS = 7            # one bill is told at most once in seven days (a change re-read from another report is the same news)
UNREAD_WAIT_MIN = 30     # while the scans cannot be read, the judging is tried again only every half hour


def _floor(con, now=None):
    """(the page began, the earliest moment a finding may have been found to be told now, the moment the notice was turned on) -- a
    finding is told only when it was found AFTER the notice was turned on ('9' = never turned on: nothing qualifies)."""
    since = setting(con, "billchange.since", "")
    now = now or now_ist()
    return since, max(since, (now - dt.timedelta(days=TELL_DAYS)).isoformat(sep=" ")), (setting(con, "billchange.tell_from", "") or "9")


def judge(con, now=None):
    """The tick's second step (after refresh): decide ONCE, for each finding noted since the notice was turned on, whether it is to be
    told -- it counts, it is open, he has not touched it, its paper does not settle it, and the same bill was not told in the last seven
    days -- and keep the one line to say. A finding whose paper could not be read just now waits (tried again every half hour). A finding
    judged quiet stays quiet; it shows on the page as NEW all the same.
    -> rows judged. Writes billwatch_seen.tell / .line / .judged_at (and one setting while the scans are unread); builds nothing when
    nothing waits."""
    now = now or now_ist()
    since, floor, on_at = _floor(con, now)
    if not since or not is_on(con) or not _table(con, "billwatch_seen"):
        return 0
    wait = [tuple(r) for r in con.execute("SELECT fkey, side, sup, bill_no FROM billwatch_seen WHERE before=0 AND counted=1 AND tell IS NULL AND found_at>=? "
                                          "AND found_at>?", (floor, on_at))]
    if not wait:
        return 0
    held = setting(con, "billchange.unread_at", "")
    if held and held > (now - dt.timedelta(minutes=UNREAD_WAIT_MIN)).isoformat(sep=" "):
        return 0
    by = {f["fkey"]: f for f in build(con, paper=True)["findings"]}
    week = (now - dt.timedelta(days=ONCE_DAYS)).isoformat(sep=" ")
    ts = now.isoformat(sep=" ")
    n = unread = 0
    for fk, side, sup, no in wait:
        f = by.get(fk)
        if f is not None and (f["paper"] or {}).get("state") == "unread":
            unread += 1
            continue
        say = f is not None and f["status"] == "open" and not f.get("act")
        if say and con.execute("SELECT 1 FROM billwatch_seen WHERE tell=1 AND fkey<>? AND side=? AND sup=? AND REPLACE(UPPER(bill_no),' ','')=? AND judged_at>=?",
                               (fk, side, sup, billno_norm(no), week)).fetchone():
            say = False                                        # this bill was told within the week
        con.execute("UPDATE billwatch_seen SET tell=?, line=?, judged_at=? WHERE fkey=?", (1 if say else 0, notice_line(f) if say else None, ts, fk))
        n += 1
    if unread:
        con.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES ('billchange.unread_at', ?, 'S803: the scans could not be read when a new finding was judged')", (ts,))
    elif held:
        con.execute("DELETE FROM setting WHERE key='billchange.unread_at'")
    con.commit()
    return n


def tellable(con, now=None):
    """For owner_notice's part: [dict(fkey, kind, found_at, judged_at, line)] -- judged 'to tell' in the last two days, and not touched by
    him since (a row he closed overnight is not pushed in the morning). One cheap read."""
    since, floor, on_at = _floor(con, now)
    if not since or not is_on(con) or not _table(con, "billwatch_seen"):
        return []
    return [dict(fkey=r[0], kind=r[1], found_at=r[2], judged_at=r[3] or "", line=r[4] or "") for r in con.execute(
        "SELECT fkey, kind, found_at, judged_at, line FROM billwatch_seen WHERE before=0 AND counted=1 AND tell=1 AND judged_at IS NOT NULL AND found_at>=? "
        "AND found_at>? AND fkey NOT IN (SELECT fkey FROM billwatch_act) ORDER BY judged_at, fkey", (floor, on_at))]


# ====================================================================== the page (the owner's; English; the approved mock's look)
CSS = """
:root{--ink:#1d2430;--mute:#5b6676;--line:#dfe3ea;--bg:#f6f7f9;--card:#ffffff;--head:#fafbfc;--hover:#eef3fb;--inner:#fbfcfe;
 --up:#0b6b3a;--dn:#a3231b;--new:#b45309;--btn:#ffffff;--btnline:#b9c1cd;--accent:#1f4e8c;--accentbg:#e8f0fb;--amberbg:#fdf0d9;--okbg:#e7f5ec;
 --font:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.45 var(--font)}
.wrap{max-width:1180px;margin:0 auto;padding:16px}
.back{display:inline-flex;align-items:center;min-height:44px;padding:0 16px;border:1px solid var(--btnline);border-radius:9px;background:var(--btn);color:var(--accent);font-weight:700;text-decoration:none}
h1{font-size:22px;margin:10px 0 2px}
.sub{color:var(--mute);margin:0 0 14px;max-width:860px}
h2{font-size:17px;margin:0 0 4px}
h2 small{font-weight:400;color:var(--mute);font-size:13px;margin-left:6px}
.lead{color:var(--mute);font-size:13.5px;margin:0 0 10px;max-width:860px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px;margin-bottom:16px}
.scroll{overflow-x:auto}
.tiles{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:14px}
.tile{flex:1 1 170px;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px;min-width:0}
.tile b{display:block;font-size:20px}
.tile span{color:var(--mute);font-size:13px}
.jump{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 14px}
.jump a{font-size:13.5px;text-decoration:none;color:var(--accent);background:var(--accentbg);border-radius:999px;padding:0 14px;min-height:44px;display:inline-flex;align-items:center}
table{border-collapse:collapse;width:100%}
th,td{padding:7px 8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{font-size:12px;text-transform:uppercase;letter-spacing:.03em;color:var(--mute);background:var(--head)}
td.n,th.n,.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.up{color:var(--up);font-weight:600}.dn{color:var(--dn);font-weight:600}
.note{color:var(--mute);font-size:13px}
.badge{font-size:11px;font-weight:700;color:var(--new);border:1px solid var(--new);border-radius:4px;padding:0 4px;margin-left:6px;white-space:nowrap}
.st{display:inline-block;font-size:12px;border-radius:999px;padding:1px 9px;border:1px solid var(--line);color:var(--mute)}
.st.late{background:var(--amberbg);color:var(--new);border-color:transparent}
.st.ans{background:var(--okbg);color:var(--up);border-color:transparent}
button{font:14px var(--font);border:1px solid var(--btnline);background:var(--btn);color:var(--ink);border-radius:8px;padding:8px 12px;cursor:pointer;min-height:40px}
button:focus-visible,a:focus-visible,summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
button.pri{background:var(--accent);border-color:var(--accent);color:#fff;font-weight:600}
details>summary{cursor:pointer}
.pgrid{display:grid;grid-template-columns:minmax(150px,2fr) repeat(4,minmax(70px,1fr));gap:8px;padding:10px 8px;border-bottom:1px solid var(--line);align-items:center;min-width:520px}
.phead{font-size:12px;text-transform:uppercase;letter-spacing:.03em;color:var(--mute);background:var(--head)}
.ptot{font-weight:700;border-top:2px solid var(--ink)}
details.pd>summary{list-style:none}
details.pd>summary::-webkit-details-marker{display:none}
details.pd>summary:hover{background:var(--hover)}
details.pd[open]>summary{background:var(--hover)}
details.pd[open]>summary .per{font-weight:700}
.per::before{content:"\\25B8 "}
details.pd[open]>summary .per::before{content:"\\25BE "}
.inner{padding:6px 8px 12px 24px;background:var(--inner);border-bottom:1px solid var(--line)}
table.btab{table-layout:fixed;min-width:760px}
table.btab>tbody>tr>td{overflow-wrap:anywhere}
details.fold>summary{font-weight:600;font-size:16px;padding:11px 0;min-height:44px}
details.fold[open]>summary{margin-bottom:10px}
.eff{font-size:13px;color:var(--mute);margin-top:3px}
.was{white-space:nowrap}
.dt>td{background:var(--inner);padding:12px}
.dh{font-weight:600;margin:0 0 6px}
table.bill{min-width:560px;table-layout:auto;background:var(--card);border:1px solid var(--line);margin-bottom:6px}
table.bill tr.tot td{font-weight:700;border-top:2px solid var(--ink)}
table.bill td:first-child,table.bill th{white-space:nowrap}
table.bill tr.nowr td{background:var(--okbg)}
input[type="radio"]{accent-color:var(--accent);width:18px;height:18px;vertical-align:-3px}
input[type="text"]{font:14px var(--font);padding:9px;border:1px solid var(--btnline);border-radius:8px;background:var(--btn);color:var(--ink);min-width:0;flex:1 1 220px;min-height:40px}
.closep{border:1px solid var(--line);border-radius:8px;padding:10px 12px;margin-top:12px;background:var(--card)}
.closep label{display:block;margin:8px 0;cursor:pointer}
.askrow{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.msg{font-weight:700;color:var(--dn)}
.inp{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px}
.inp>div{border:1px solid var(--line);border-radius:8px;padding:8px 10px;min-width:0}
.inp span{display:block;color:var(--mute);font-size:13px}.inp b{display:block;font-size:15px}
.mwp{margin-top:12px;border:1px dashed var(--btnline);border-radius:8px;padding:10px;background:var(--card)}
.mwp .ph{font-weight:600;margin:0 0 2px}
ul.rec{margin:6px 0 0;padding-left:20px}ul.rec li{margin:3px 0;font-size:13.5px}
@media (max-width:820px){.inner{padding-left:8px}table.btab{min-width:0;table-layout:auto;display:block}.btab>colgroup{display:none}.btab>tbody{display:block}
 .btab>tbody>tr{display:block;padding:8px 0;border-bottom:1px solid var(--line)}.btab>tbody>tr.hd{display:none}.btab>tbody>tr[hidden]{display:none}
 .btab>tbody>tr>td{display:block;border:0;padding:3px 4px;text-align:left;white-space:normal}.btab>tbody>tr.dt>td{padding:10px 4px}
 .btab>tbody>tr>td[data-k]::before{content:attr(data-k) " · ";color:var(--mute);font-size:12px;font-weight:600}
 .pgrid{min-width:0;grid-template-columns:minmax(84px,1.6fr) repeat(4,minmax(36px,1fr));gap:4px;padding:10px 4px}.phead{font-size:10.5px;letter-spacing:0}
 .pgrid>span{overflow-wrap:anywhere}}
@media (max-width:640px){table.bill{min-width:0;display:block;border:0;background:none}table.bill>tbody{display:block}
 table.bill tr{display:block;border:1px solid var(--line);border-radius:8px;background:var(--card);padding:6px 8px;margin:0 0 6px}table.bill tr.hdr{display:none}
 table.bill td{display:inline-block;border:0;padding:1px 10px 1px 0;white-space:normal!important;text-align:left}
 table.bill td:empty{display:none}table.bill td[data-k]::before{content:attr(data-k) " ";color:var(--mute);font-size:12px}
 table.bill td:first-child{display:block;font-weight:600}table.bill tr.tot td{border:0}}
.bad{color:#b42318}
"""

JS = """
var MW=%(page)s;
function mwView(b){var id=b.getAttribute('data-f');var r=document.getElementById('d'+id);if(!r)return;r.hidden=!r.hidden;
 b.textContent=r.hidden?'View':'Hide';b.setAttribute('aria-expanded',r.hidden?'false':'true');if(r.hidden)return;
 var p=r.querySelector('.mwp[data-src]');if(!p||p.getAttribute('data-done'))return;p.setAttribute('data-done','1');
 var body=p.querySelector('.mwb');body.textContent='Opening the paper…';
 fetch(p.getAttribute('data-src'),{credentials:'same-origin'}).then(function(x){if(!x.ok)throw new Error('http');return x.text();}).then(function(h){
  var bill=p.getAttribute('data-bill');
  if(bill){[].forEach.call(document.querySelectorAll('.mwp[data-bill="'+bill+'"]'),function(o){if(o!==p&&o.getAttribute('data-done')){
    o.querySelector('.mwb').textContent='Open on the other row of this bill.';o.removeAttribute('data-done');}});}
  body.innerHTML=h;var d=body.querySelector('details.s738v');if(d&&!d.open){d.open=true;}
 }).catch(function(){body.textContent='The paper could not be opened just now. Tap View again.';p.removeAttribute('data-done');});}
function mwPost(path,data,m){if(m)m.textContent='Saving…';
 fetch(MW+path,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})
 .then(function(r){return r.json();}).then(function(j){if(!j.ok){if(m)m.textContent=j.message||'Not saved.';return;}location.reload();})
 .catch(function(){if(m)m.textContent='Not saved — the network did not answer. Try again.';});}
function mwClose(b){var box=b.closest('.closep');var m=box.querySelector('.msg');var c=box.querySelector('input[type=radio]:checked');
 if(!c){m.textContent='Pick one of the choices first.';return;}
 mwPost('/api/close',{f:b.getAttribute('data-f'),decision:c.value,reason:box.querySelector('input[type=text]').value},m);}
function mwReopen(b){mwPost('/api/reopen',{f:b.getAttribute('data-f')},b.parentNode.querySelector('.msg'));}
function mwNotice(b){mwPost('/api/notice',{on:b.getAttribute('data-on')==='1'},b.parentNode.querySelector('.msg'));}
function mwLot(b){var m=b.parentNode.querySelector('.msg');if(b.getAttribute('data-sure')!=='1'){b.setAttribute('data-sure','1');
 b.textContent='Tap again to close all '+b.getAttribute('data-n')+' bills';return;}mwPost('/api/oklot',{n:parseInt(b.getAttribute('data-n'),10)},m);}
function mwHClose(b){var box=b.closest('.closep');var m=box.querySelector('.msg');var c=box.querySelector('input[type=radio]:checked');
 if(!c){m.textContent='Pick one of the choices first.';return;}
 mwPost('/api/hand/close',{id:parseInt(b.getAttribute('data-h'),10),decision:c.value,reason:box.querySelector('input[type=text]').value},m);}
function mwHReopen(b){mwPost('/api/hand/reopen',{id:parseInt(b.getAttribute('data-h'),10)},b.parentNode.querySelector('.msg'));}
function mwHLot(b){var m=b.parentNode.querySelector('.msg');if(b.getAttribute('data-sure')!=='1'){b.setAttribute('data-sure','1');
 b.textContent='Tap again to close all '+b.getAttribute('data-n')+' moves';return;}mwPost('/api/hand/oklot',{n:parseInt(b.getAttribute('data-n'),10)},m);}
function mwHFloor(b){var row=b.parentNode;mwPost('/api/hand/floor',{rupees:row.querySelector('input').value},row.querySelector('.msg'));}
function mwAskInit(box){var r=box.querySelector('input[type=radio]:checked');mwAskText(r||box.querySelector('input'));}
function mwAskText(el){var box=el.closest('.mwask');var w=box.querySelector('input[type=radio]:checked');var who=w?w.value:'';
 var ls=[].map.call(box.querySelectorAll('.mwk:checked'),function(c){return c.getAttribute('data-line');});
 var tail=who==='amir'?'Apne card par jawab chuniye.':(who==='darpan'?'Yahin jawab chuniye.':'Bataiye.');var t;
 if(box.getAttribute('data-kind')==='A'){t='Marg mein stock badla, par system mein iska koi bill, sale ya voucher nahi hai:\\n'+
  ls.map(function(l,i){return (i+1)+'. '+l;}).join('\\n')+'\\nYeh kisne aur kyon badla? '+tail;}
 else{t=box.getAttribute('data-detail')+'\\nYeh kisne aur kyon kiya? '+tail;}
 box.querySelector('.mwtext').textContent=ls.length?t:'Tick at least one row.';
 var c=box.querySelector('.mwcard');c.style.display=(who==='amir'||who==='darpan')?'':'none';c.textContent=(who==='darpan')?'Put on Darpan’s page':'Put on Amir’s card';
 box.querySelector('.mwwa').href='https://wa.me/?text='+encodeURIComponent(t);}
function mwAskKeys(box){return [].map.call(box.querySelectorAll('.mwk:checked'),function(c){return c.value;});}
function mwAskWho(box){var w=box.querySelector('input[type=radio]:checked');return w?w.value:'';}
function mwAskSend(b){var box=b.closest('.mwask');var m=box.querySelector('.msg');if(!mwAskWho(box)){m.textContent='Pick whom first.';return;}
 if(!mwAskKeys(box).length){m.textContent='Tick at least one row.';return;}
 mwPost('/api/ask',{keys:mwAskKeys(box),to:mwAskWho(box),card:true},m);}
function mwAskCopy(b){var box=b.closest('.mwask');var m=box.querySelector('.msg');if(!mwAskWho(box)){m.textContent='Pick whom first.';return;}
 if(!mwAskKeys(box).length){m.textContent='Tick at least one row.';return;}
 try{navigator.clipboard.writeText(box.querySelector('.mwtext').textContent).then(function(){mwPost('/api/ask',{keys:mwAskKeys(box),to:mwAskWho(box),card:false},m);},
 function(){m.textContent='Copy was refused by the browser — select the text and copy it.';});}catch(e){m.textContent='Select the text and copy it.';}}
function mwAskTaken(a){var box=a.closest('.mwask');var m=box.querySelector('.msg');if(!mwAskWho(box)){m.textContent='Pick whom first.';return false;}
 if(!mwAskKeys(box).length){m.textContent='Tick at least one row.';return false;}
 mwPost('/api/ask',{keys:mwAskKeys(box),to:mwAskWho(box),card:false},m);return true;}
function mwRAsk(b){mwPost('/api/report/ask',{row:parseInt(b.getAttribute('data-h'),10)},b.parentNode.querySelector('.msg'));}
function mwRCluster(b){var row=b.parentNode;mwPost('/api/report/cluster',{n:row.querySelector('input').value},row.querySelector('.msg'));}
function mwAskNotice(b){mwPost('/api/ask/notice',{on:b.getAttribute('data-on')==='1'},b.parentNode.querySelector('.msg'));}
[].forEach.call(document.querySelectorAll('.mwask'),mwAskInit);
[].forEach.call(document.querySelectorAll('.jump a'),function(a){a.addEventListener('click',function(){var t=document.querySelector(a.getAttribute('href'));
 while(t){if(t.tagName==='DETAILS')t.open=true;t=t.parentElement;}});});
"""


def _pack_n(pack):
    """How many loose units make a pack: '1*10' -> 10, '10 TAB' / '15T' -> the number; 1 when the text names none."""
    m = re.search(r"(\d+)\s*[*xX]\s*(\d+)", str(pack or ""))
    if m and int(m.group(2)) > 0:
        return int(m.group(2))
    m = re.match(r"^\s*(\d+)", str(pack or ""))
    return int(m.group(1)) if m and int(m.group(1)) > 1 else 1


def _sale_amount_p(l):
    """A sale line's amount: Marg's rate per pack x (packs + loose / pack size)."""
    m = re.match(r"^\s*(\d+)\s*:\s*(\d+)\s*$", str(l["qty"] or ""))
    try:
        q = (int(m.group(1)) + int(m.group(2)) / float(_pack_n(l["pack"]))) if m else float(str(l["qty"] or "0"))
    except ValueError:
        q = 0.0
    return int(round(l["amt_p"] * q))


def _tbl(head, rows):
    h = ["<div class='scroll'><table class='bill'><tr class='hdr'>"]
    h += ["<th%s>%s</th>" % (" class='n'" if i > 1 else "", esc(c)) for i, c in enumerate(head)]
    h.append("</tr>")
    for r in rows:
        h.append("<tr%s>" % (" class='%s'" % r["cls"] if r.get("cls") else ""))
        h += ["<td%s%s>%s</td>" % (" class='n'" if i > 1 else "", (' data-k="%s"' % esc(head[i])) if (i > 1 and head[i] and str(c) != "") else "", esc(c))
              for i, c in enumerate(r["c"])]
        h.append("</tr>")
    h.append("</table></div>")
    return "".join(h)


def _pline(label, l, extra=()):
    return dict(c=[label, l["item"], _g(l["qty"]), _g(l["free"]) if l["free"] else "—", rs(l["rate_p"])]
                + [("%s%%" % _g(l.get(k, 0))) for k in extra] + [rs(l["amt_p"])])


def _pcols(lines):
    """The strip's columns: discount and GST show only when a line carries one (so a change of either is seen where it happened)."""
    extra = tuple(k for k in ("disc", "tax") if any(l.get(k) for l in lines))
    return ["", "Item", "Qty", "Free", "Rate"] + [{"disc": "Disc", "tax": "GST"}[k] for k in extra] + ["Net amount"], extra


def strip_html(f):
    """What the bill was -- the one strip the Marg watch adds (D924, D936)."""
    was_d, now_d = stamp_day(f["was_stamp"]), stamp_day(f["now_stamp"])
    if f["side"] == "sale":
        b = f["was"] if f["kind"] == "gone" else f["now"]
        rows, tot = [], 0
        for l in b["lines"]:
            a = _sale_amount_p(l)
            tot += a
            rows.append(dict(c=[l["item"], l["pack"], _sale_qty(l["qty"]), rs(l["amt_p"]), rs(a)]))
        if f.get("bill_p") is not None and int(f["bill_p"]) != tot:
            rows.append(dict(c=["Round-off / discount on the bill", "", "", "", rs(int(f["bill_p"]) - tot)]))
        bill = ("%s%s" % (rs(f["bill_p"]), (" · " + f["pay"]) if f["pay"] else "")) if f.get("bill_p") is not None else rs(tot)
        rows.append(dict(cls="tot", c=["Bill total", "", "", "", bill]))
        head = ("The bill as Marg reported it — report taken %s" % was_d) if f["kind"] == "gone" else ("The bill as Marg reports it — report taken %s" % now_d)
        note = ("<p class='note'>A sale bill has no paper. In the report taken %s it is not there.</p>" % esc(now_d)) if f["kind"] == "gone" else \
            "<p class='note'>A sale bill has no paper.</p>"
        return "<p class='dh'>%s</p>%s%s" % (esc(head), _tbl(["Item", "Pack", "Qty", "Rate per pack", "Amount"], rows), note)
    if f["kind"] in ("late", "gone"):
        b = f["now"] if f["kind"] == "late" else f["was"]
        cols, extra = _pcols(b["lines"])
        rows = [_pline("", l, extra) for l in b["lines"]]
        rows.append(dict(cls="tot", c=["Lines total", "", "", "", ""] + [""] * len(extra) + [rs(sum(l["amt_p"] for l in b["lines"]))]))
        head = ("The bill in Marg — first seen in the report taken %s" % now_d) if f["kind"] == "late" else \
            ("The bill as Marg listed it — report taken %s; gone in the one taken %s" % (was_d, now_d))
        return "<p class='dh'>%s</p>%s" % (esc(head), _tbl(cols, rows))
    rows = []
    shown = [c for c in sorted(f["changes"], key=lambda c: c["kind"] in RECORD_KINDS) if f["record"] or c["kind"] not in ("paise", "value", "rename")]
    cols, extra = _pcols([l for c in shown for l in c["was"] + c["now"]])    # a counted bill's strip shows the lines that count
    pad = [""] * (3 + len(extra))
    for c in shown:
        for l in c["was"]:
            rows.append(_pline("Was · %s" % was_d, l, extra))
        if not c["was"]:
            rows.append(dict(c=["Was · %s" % was_d, "— no such line —"] + pad + [""]))
        for l in c["now"]:
            r = _pline("Now · %s" % now_d, l, extra)
            r["cls"] = "nowr"
            rows.append(r)
        if not c["now"]:
            rows.append(dict(cls="nowr", c=["Now · %s" % now_d, "— line removed —"] + pad + [""]))
    wt, nt = sum(l["amt_p"] for l in f["was"]["lines"]), sum(l["amt_p"] for l in f["now"]["lines"])
    rows.append(dict(cls="tot", c=["All lines of the bill", ""] + pad + [("was %s → now %s" % (rs(wt), rs(nt))) if wt != nt else ("%s — unchanged" % rs(nt))]))
    dates = ("<p class='note'>Bill date: was %s, now %s.</p>" % (esc(dmon(f["was"]["date"])), esc(dmon(f["now"]["date"])))) if f.get("redated") else ""
    return "<p class='dh'>What the bill was — and what it is now</p>%s%s" % (_tbl(cols, rows), dates)


def decision_html(f):
    """D923: he closes the row himself, on the row, with a reason. A removed sale bill carries its two choices."""
    fk = f["fkey"]
    act = f.get("act") or {}
    if f["status"] in ("closed", "settled"):
        if f["status"] == "closed":
            line = "Closed by you — %s%s · %s." % (DECISIONS.get(act.get("decision"), "OK"), (": " + act["reason"]) if act.get("reason") else "", dmon(str(act.get("at"))[:10]))
        else:
            line = "Settled by the scanned bill — nothing is asked of you."
        return ('<div class="closep"><div class="askrow"><span>%s</span><button type="button" data-f="%s" onclick="mwReopen(this)">Reopen</button>'
                '<span class="msg"></span></div></div>' % (esc(line), fk))
    if f["side"] == "sale" and f["kind"] == "gone":
        ch = (("stands", "<b>The sale stands</b> — the goods left; the bill is to go back into Marg"),
              ("cancelled", "<b>The sale was cancelled</b> — the goods came back and the cash was returned"))
        tail = ("<p class='note' style='margin:8px 0 0'>This row is yours: removing a sale bill is your own act, so it never goes to the counter. A sale "
                "return (credit note) in Marg keeps the bill on record — then nothing is flagged here. Your answer is kept with the row; the stock "
                "side acts on it when section A (stock moved with no record) is added.</p>")
    elif f["kind"] == "late":
        ch = (("ok", "<b>OK</b> — a genuine bill, entered late"), ("notok", "<b>Not OK</b> — to be looked into; the row stays open, marked"))
        tail = ""
    else:
        ch = (("ok", "<b>OK</b> — correct as it is now"), ("notok", "<b>Not OK</b> — to be put right in Marg; the row stays open, marked"))
        tail = ""
    was = ""
    if act.get("action") == "notok":
        was = "<p class='note' style='margin:0 0 6px'>Marked Not OK by you on %s%s.</p>" % (esc(dmon(str(act.get("at"))[:10])), esc((": " + act["reason"]) if act.get("reason") else ""))
    h = ['<div class="closep">%s<b>Your decision</b>' % was]
    for v, words in ch:
        h.append('<label><input type="radio" name="c%s" value="%s"> %s</label>' % (fk, v, words))
    h.append('<div class="askrow" style="margin:8px 0 0"><input type="text" maxlength="300" placeholder="Reason (optional)" aria-label="Reason (optional)">'
             '<button type="button" class="pri" data-f="%s" onclick="mwClose(this)">Save my decision</button><span class="msg"></span></div>%s</div>' % (fk, tail))
    return "".join(h)


def status_html(f):
    act = f.get("act") or {}
    if f.get("ask") and f["status"] not in ("closed", "settled") and act.get("action") != "notok":
        return ask_chip(f["ask"])                           # S814
    if f["status"] == "closed":
        return '<span class="st ans">Closed by you — %s</span>' % esc(DECISIONS.get(act.get("decision"), "OK"))
    if f["status"] == "settled":
        return '<span class="st ans">Settled — matches the paper ✓</span>'
    if act.get("action") == "notok":
        return '<span class="st late">Marked Not OK by you</span>'
    if act.get("action") == "reopen":
        return '<span class="st">Open — reopened by you</span>'
    if f["side"] == "sale" and f["kind"] == "gone":
        return '<span class="st late">Yours to close</span>'
    ps = (f.get("paper") or {}).get("state")
    if ps == "no_paper":
        return '<span class="st late">No paper on file</span>'
    if ps == "differs":
        return '<span class="st late">Marg differs from the paper</span>'
    if ps == "unread":
        return '<span class="st">Open · paper not read just now</span>'
    return '<span class="st">Open</span>'


def row_html(f):
    fk = f["fkey"]
    who = ("Sale" + ((" · " + f["pay"]) if f["pay"] else "")) if f["side"] == "sale" else " ".join(f["sup"].split()).title()
    new = "" if f["before"] else '<span class="badge">NEW</span>'
    rup = int(f.get("rupee_p") or 0)
    money = ('<span class="%s">%s</span>' % ("dn" if rup < 0 else "up", esc(rs(rup, sign=True)))) if rup else "₹0"
    eff = ('<div class="eff">%s</div>' % esc(f["effect"])) if f["effect"] else ""
    main = ('<tr data-f="%s"><td class="was" data-k="Bill date">%s</td><td><b>%s</b>%s<br><span class="note">%s</span></td><td>%s%s<div class="eff">%s</div></td>'
            '<td class="n" data-k="Effect">%s</td><td>%s</td><td><button type="button" class="pri" data-f="%s" aria-expanded="false" aria-controls="d%s" onclick="mwView(this)">View</button></td></tr>'
            % (fk, esc(dmon(f["date"])), esc(f["no"]), new, esc(who), esc(f["what"]), eff, esc(f["seen"]), money, status_html(f), fk, fk))
    panel = ""
    if f["side"] == "purchase":
        b = (f.get("paper") or {}).get("bill")
        panel = ('<div class="mwp" data-src="%s/api/panel?f=%s"%s><p class="ph">The scanned bill — from the Purchase bills page</p><div class="mwb note">'
                 '</div></div>' % (PAGE, fk, (' data-bill="%d"' % int(b["id"])) if b else ""))
    det = '<tr class="dt" id="d%s" hidden><td colspan="6">%s%s%s%s%s</td></tr>' % (fk, strip_html(f), panel, decision_html(f),
                                                                         ask_answer_html(f.get("ask")), ask_box_b(f))   # S814
    return main + det


BTAB_HEAD = ('<table class="btab"><colgroup><col style="width:8%"><col style="width:16%"><col style="width:38%"><col style="width:10%"><col style="width:17%">'
             '<col style="width:11%"></colgroup><tbody><tr class="hd"><th>Bill date</th><th>Bill</th><th>What changed</th><th class="n">₹ effect</th><th>Status</th><th></th></tr>')


def table_html(fs):
    return '<div class="scroll">%s%s</tbody></table></div>' % (BTAB_HEAD, "".join(row_html(f) for f in fs))


def months_html(fs):
    """The findings by the month of the bill: a grid that opens (the approved shape). S811: a sale bill counted in "Added late" is named."""
    by = {}
    for f in fs:
        by.setdefault(f["month"], []).append(f)
    h = ['<div class="scroll"><div class="pgrid phead"><span>Month of the bill</span><span class="n">Bills</span><span class="n">Removed</span>'
         '<span class="n">Added late</span><span class="n">Changed</span></div>']
    tot = [0, 0, 0, 0, 0]

    def cells(c):
        out = ['<span class="n">%s</span>' % (v or "—") for v in c[:4]]
        if c[4]:
            out[2] = '<span class="n">%d<br><small class="note">%d sale bill%s</small></span>' % (c[2], c[4], "" if c[4] == 1 else "s")
        return "".join(out)
    for i, m in enumerate(sorted(by, reverse=True)):
        g = by[m]
        c = [len(g), sum(1 for f in g if f["kind"] == "gone"), sum(1 for f in g if f["kind"] == "late"), sum(1 for f in g if f["kind"] in ("changed", "redated")),
             sum(1 for f in g if f["kind"] == "late" and f["side"] == "sale")]
        tot = [a + b for a, b in zip(tot, c)]
        h.append('<details class="pd"%s><summary class="pgrid"><span class="per">%s</span>%s</summary><div class="inner">%s</div></details>'
                 % (" open" if i == 0 else "", esc(month_name(m)), cells(c), table_html(g)))
    h.append('<div class="pgrid ptot"><span>Total</span>%s</div></div>' % cells(tot))
    return "".join(h)


def inputs_html(con, B):
    """Today's inputs: the page checks what it reads before it judges (the owner's 12-Nov ruling, folded into plan v3 0A)."""
    cells = []
    try:
        r = con.execute("SELECT date_to, stamp FROM mi_file WHERE type='SALE_BILLWISE' AND verdict='VERIFIED' ORDER BY date_to DESC, stamp DESC LIMIT 1").fetchone()
    except sqlite3.Error:
        r = None
    if r:
        t = _taken(r[1])
        cells.append(("Sale report", '<b class="up">In ✓</b>', "up to %s · taken %s" % (dmon(r[0]), (dmon(t.date().isoformat()) + t.strftime(" %H:%M")) if t else "")))
    else:
        cells.append(("Sale report", '<b class="dn">None on the server</b>', "sale bills are not judged"))
    ex = purchase_exports(con)
    part_md5 = {p["md5"] for p in B["parts"] if not p.get("fwd")}   # a list only refused as a baseline is still a list
    full = [e for e in ex if e["md5"] not in part_md5]
    note = ""
    if full:
        e = full[-1]
        later = [p for p in B["parts"] if p["stamp"] > e["stamp"] and not p.get("fwd")]
        cells.append(("Purchase list", '<b class="up">Complete ✓</b>' if not later else '<b style="color:var(--new)">A part list came last</b>',
                      "%s to %s · %d bills · taken %s" % (dmon(e["f"].isoformat()), dmon(e["t"].isoformat()), len(e["bills"]), stamp_day(e["stamp"]))))
        if later:
            p = later[-1]
            note = ('<p class="note" style="margin:10px 0 0"><span class="st late">Purchase list — part, %d of %d bills</span> The list taken %s holds only a part of '
                    'its period, so it is set aside: bills changed since the full list of %s are <b>not judged</b> until a full list arrives. No flag is raised '
                    'from a part list.</p>' % (p["n"], p["of"], esc(stamp_day(p["stamp"])), esc(stamp_day(e["stamp"]))))
    else:
        cells.append(("Purchase list", '<b class="dn">None on the server</b>', "purchase bills are not judged"))
    if B["paper_ok"]:
        try:
            pa = SR()._pa()
            m = con.execute("SELECT MAX(b.month) FROM purchase_bill b WHERE " + pa.EFF_BILL).fetchone()[0]
            n = con.execute("SELECT COUNT(*) FROM purchase_bill b WHERE b.month=? AND COALESCE(b.amount_p,0)>=0 AND " + pa.EFF_BILL, (m,)).fetchone()[0]
            k = con.execute("SELECT COUNT(*) FROM purchase_bill b JOIN purchase_scan_link l ON l.bill_id=b.id WHERE b.month=? AND COALESCE(b.amount_p,0)>=0 AND " + pa.EFF_BILL, (m,)).fetchone()[0]
            cells.append(("Scanned bills", '<b class="up">Read ✓</b>', "%d of %d %s bills have their paper" % (k, n, month_name(m).split()[0])))
        except Exception:                                     # noqa: BLE001
            cells.append(("Scanned bills", '<b class="up">Read ✓</b>', ""))
    else:
        cells.append(("Scanned bills", '<b class="dn">Not read</b>', "purchase bills are not judged against their paper now — %s" % B["paper_why"]))
    return ('<div class="card" id="inputs"><h2>Today\'s inputs <small>checked before anything is judged</small></h2><div class="inp">%s</div>%s</div>'
            % ("".join("<div><span>%s</span>%s<span>%s</span></div>" % (esc(a), b, esc(c)) for a, b, c in cells), note))


def notice_html(con):
    """The phone notice, in his hands: off until he turns it on here."""
    on = is_on(con)
    a, b = setting(con, "owner_notice.hand_from", "08:00") or "08:00", setting(con, "owner_notice.hand_to", "21:00") or "21:00"
    if on:
        frm = setting(con, "billchange.tell_from", "")
        return ('<div class="askrow" style="margin:0 0 10px"><span>Phone notice of a newly changed bill: <b class="up">On</b>%s</span>'
                '<button type="button" data-on="0" onclick="mwNotice(this)">Turn off</button><span class="msg"></span></div>'
                '<p class="note" style="margin:0 0 10px">You are told once about a bill found from then on that needs you, between %s and %s — never about one its '
                'scanned paper settles, and the same bill at most once a week.</p>' % ((" since %s" % esc(dmon(frm[:10]))) if frm else "", esc(a), esc(b)))
    return ('<div class="askrow" style="margin:0 0 10px"><span>Phone notice of a newly changed bill: <b>Off</b></span>'
            '<button type="button" data-on="1" onclick="mwNotice(this)">Turn on</button><span class="msg"></span></div>'
            '<p class="note" style="margin:0 0 10px">Off to begin with, so you can watch this page first. Turned on, you are told once about a bill found from then on '
            'that needs you, between %s and %s. Nothing found earlier is ever sent.</p>' % (esc(a), esc(b)))


def record_html(B):
    """For the record: never counted, never told."""
    rec = B["record"]
    groups = (("Marg's own purchase rate was re-set on an old bill — the value Marg puts on the stock moved; the bill's money did not", lambda f: any(c["kind"] == "value" for c in f["changes"])),
              ("An item was renamed in Marg — the same line under a new name", lambda f: any(c["kind"] == "rename" for c in f["changes"])),
              ("A line differs only by paise", lambda f: any(c["kind"] == "paise" for c in f["changes"])),
              ("A sale bill's money changed with the same items — not watched: your daily cash and UPI checks lock each day", lambda f: f["side"] == "sale"))
    h, used = [], set()
    for title, test in groups:
        g = [f for f in rec if f["fkey"] not in used and test(f)]
        used |= {f["fkey"] for f in g}
        if not g:
            continue
        h.append("<p class='dh' style='margin-top:10px'>%s (%d)</p><ul class='rec'>%s</ul>" % (esc(title), len(g), "".join(
            "<li><b>%s %s</b> · %s — %s <span class='note'>(report taken %s)</span></li>"
            % (esc("Sale" if f["side"] == "sale" else " ".join(f["sup"].split()).title()), esc(f["no"]), esc(dmon(f["date"])), esc(f["what"]), esc(stamp_day(f["now_stamp"])))
            for f in g)))
    if B["parts"]:
        h.append("<p class='dh' style='margin-top:10px'>Part lists (%d)</p><ul class='rec'>%s</ul>" % (len(B["parts"]), "".join(
            (("<li>The purchase list taken %s (%s to %s) held none of the %d bills of its period that a later list shows — a filtered print. "
              "No bill is called \u201cadded late\u201d against it; it is still read for removed and changed bills.</li>"
              % (esc(stamp_day(p["stamp"])), esc(dmon(p["f"].isoformat())), esc(dmon(p["t"].isoformat())), p["of"]))
             if (p.get("fwd") and not p["n"]) else
             ("<li>The purchase list taken %s (%s to %s) held none of the %d bills of its period — a part print; nothing is judged from it.</li>"
              % (esc(stamp_day(p["stamp"])), esc(dmon(p["f"].isoformat())), esc(dmon(p["t"].isoformat())), p["of"]))
             if not p["n"] else
             (("<li>The purchase list taken %s (%s to %s) held only %d of the %d bills it should have — a filtered print. No bill is called "
               "\u201cadded late\u201d against it; it is still read for removed and changed bills.</li>" if p.get("fwd") else
               "<li>The purchase list taken %s (%s to %s) held %d of %d bills — a part print; nothing is judged from it.</li>")
              % (esc(stamp_day(p["stamp"])), esc(dmon(p["f"].isoformat())), esc(dmon(p["t"].isoformat())), p["n"], p["of"])))
             for p in B["parts"])))   # S811
    return "".join(h) or "<p class='note'>Nothing.</p>"


def page_html(con):
    B = build(con, paper=True)
    fs = B["findings"]
    _ask_attach(con, fs)                                      # S814: the asks on the bill rows
    new = [f for f in fs if not f["before"] and f["status"] == "open"]
    old = [f for f in fs if f["before"] and f["status"] == "open"]
    settled = [f for f in fs if f["status"] == "settled"]
    closed = [f for f in fs if f["status"] == "closed"]
    lot = [f for f in old if not (f["side"] == "sale" and f["kind"] == "gone")]
    nopaper = sum(1 for f in new + old if (f.get("paper") or {}).get("state") == "no_paper")
    since = B["since"]
    began = ("the page began %s" % dmon(since[:10])) if since else "the page has not begun yet — everything below is history"
    h = ['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
         '<title>Marg watch</title><style>%s</style><style>%s</style></head><body><div class="wrap">' % (CSS, _panel_css())]
    h.append('<a class="back" href="/finance/console">← Back</a><h1>Marg watch</h1><p class="sub"><b>Bills changed after their day</b> — a bill that was removed, '
             'added late or altered in Marg after the day\'s report was taken. Found from the reports the staff already make; nothing new is asked of them. '
             'Stock that moved in Marg with no record is section A, at the top.</p>')
    h.append(inputs_html(con, B))
    h.append(hand_html(con))                                  # S812: section A
    h.append('<div class="tiles"><div class="tile"><span>New since the page began</span><b>%d</b><span>shown here first</span></div>'
             '<div class="tile"><span>Before this page · to look at</span><b>%d</b><span>%s</span></div>'
             '<div class="tile"><span>Settled by the scanned bill</span><b>%d</b><span>closed automatically</span></div>'
             '<div class="tile"><span>Closed by you</span><b>%d</b><span>each can be reopened</span></div></div>'
             % (len(new), len(old), ("%d have no paper on file" % nopaper) if nopaper else "found in the reports so far", len(settled), len(closed)))
    h.append('<div class="jump"><a href="#inputs">Today\'s inputs</a><a href="#stock">Stock moved with no record</a><a href="#since">Since the page began</a><a href="#before">Before this page</a>'
             '<a href="#settled">Settled by the scanned bill</a><a href="#closed">Closed by you</a><a href="#record">For the record</a></div>')
    h.append('<div class="card" id="since"><h2>Since the page began <small>%s · %s</small></h2>' % (("%d new" % len(new)) if new else "nothing new", esc(began)))
    h.append('<p class="lead">A bill changed after its day shows here first.</p>')
    h.append(notice_html(con))
    if new:
        h.append(table_html(new))
    h.append("</div>")
    h.append('<div class="card" id="before"><h2>Before this page <small>%d bill%s</small></h2>' % (len(old), "" if len(old) == 1 else "s"))
    if old:
        h.append('<p class="lead">Everything found before the page began. It is listed and you were never notified of it. Close them all with one OK — or open a '
                 'month and close row by row. Each stays on record and can be reopened.</p>')
        if lot:
            h.append('<div class="askrow" style="margin:0 0 12px"><button type="button" class="pri" data-n="%d" onclick="mwLot(this)">OK all %d — close them together</button>'
                     '<span class="msg"></span>%s</div>' % (len(lot), len(lot),
                                                            '<span class="note">A removed sale bill is left out — it keeps its own two choices.</span>' if len(lot) != len(old) else ""))
        h.append(months_html(old))
    else:
        h.append('<p class="lead" style="margin:0">Nothing waits from before the page began.</p>')
    h.append("</div>")
    h.append('<div class="card" id="settled"><details class="fold"><summary>Settled by the scanned bill — closed automatically (%d)</summary>'
             '<p class="lead">A purchase bill was changed or added in Marg, and it now agrees with its scanned paper to the rupee. That is an entry put right, so '
             'nothing is asked of you. Each stays here to look at; <b>Reopen</b> (inside View) sends it back to the list. A change that does not agree with the '
             'paper, or a bill with no paper, is never settled this way.</p>%s</details></div>' % (len(settled), table_html(settled) if settled else "<p class='note'>None yet.</p>"))
    h.append('<div class="card" id="closed"><details class="fold"><summary>Closed by you (%d)</summary>%s</details></div>'
             % (len(closed), table_html(closed) if closed else "<p class='note'>None yet.</p>"))
    h.append('<div class="card" id="record"><details class="fold"><summary>For the record — no action needed (%d entr%s%s)</summary>%s</details></div>'
             % (len(B["record"]), "y" if len(B["record"]) == 1 else "ies", (" · %d part list%s" % (len(B["parts"]), "" if len(B["parts"]) == 1 else "s")) if B["parts"] else "",
                record_html(B)))
    h.append('</div><script>%s</script>%s</body></html>' % (JS % dict(page=json.dumps(PAGE)), _panel_js()))
    return "".join(h)


def _panel_css():
    """The Purchase bills page's own styles for its panel (provisional_s781.CSS, under #s781) -- read from it, not copied."""
    try:
        return (PV().CSS + "#s781{margin:0}#s781 .pv .s738f iframe{height:560px}#s781 .pv .s738f img{max-width:100%}"
                "#s781 .pv summary{list-style:none}#s781 .pv summary::-webkit-details-marker{display:none}#s781 .pv.pvfull{flex:1 1 100%}")
    except Exception:                                         # noqa: BLE001
        return ""


def _panel_js():
    """Its scripts: the scan's lazy opener (scan_register.S738_JS, without the page's up-arrow) and its taps (provisional_s781.JS)."""
    try:
        s738 = SR().S738_JS.split("<button", 1)[0]
        return s738 + PV().JS % dict(P=PURCHASE_PREFIX)
    except Exception:                                         # noqa: BLE001
        return ""


def panel_html(con, fk):
    """The opened part of a purchase row: the Purchase bills page's own panel for that bill (D936) -- (html, http code)."""
    B = build(con, paper=True)
    f = next((x for x in B["findings"] if x["fkey"] == fk), None)
    if f is None or f["side"] != "purchase":
        return "<p class='note'>This row is no longer on the list. Reload the page.</p>", 404
    ps = f["paper"]
    st = ps["state"]
    if st in ("no_paper", "no_bill", "unread", "sale"):
        extra = " Every changed bill with a scan shows its paper here; this one has none to check against." if st == "no_paper" else ""
        return "<p style='margin:4px 0'><b>%s</b>%s</p>" % (esc(ps["words"]), esc(extra)), 200
    P = PV()
    try:
        if st == "differs" and ps.get("dx") is not None:
            body = P._panel(con, ps["dx"], PURCHASE_PREFIX)        # that page's panel, whole: the difference, the lines, its taps, the scan
            verdict = "<p style='margin:4px 0 8px'><b class='dn'>%s</b> <span class='note'>The taps below are the Purchase bills page's own.</span></p>" % esc(ps["words"])
        else:
            body = _agree_panel(con, P, ps)
            verdict = "<p style='margin:4px 0 8px'><b class='%s'>%s</b> <span class='note'>— the Purchase bills page's verdict.</span></p>" % (
                "up" if st == "settled" else "", esc(ps["words"]))
    except Exception as e:                                    # noqa: BLE001
        return "<p class='note'>The paper could not be shown just now (%s). Tap View again.</p>" % esc(e.__class__.__name__), 200
    return verdict + '<div id="s781">' + body + "</div>", 200


def _s1118_same(PV, con, b):
    """S1118 (kit S1118_LAST_READERS): the one reader's word on a (paper line, Marg line) pair of bill b -- provisional_s781's own
    _s1112_same (bill_name.verdict, switch order.reader_pair); None (the old name rule) when it is not there or cannot run."""
    try:
        f = getattr(PV, "_s1112_same", None)
        return f(con, b) if f is not None else None
    except Exception:                                         # noqa: BLE001
        return None


def _agree_panel(con, P, ps):
    """A bill that agrees with its scan has no open panel on the Purchase bills page (it opens one only where Marg differs). The same
    parts, made by that page's own functions: the paper's lines beside Marg's (Assets, marg_lines, pair_lines) and its scan viewer."""
    S = SR()
    b, sid = ps["bill"], int(ps["sid"])
    slines = P.Assets([sid]).lines.get(sid, [])
    mlines = P.marg_lines(con, b)
    pairs = P.pair_lines(slines, mlines, None, _s1118_same(P, con, b)) if slines else []   # S1118: the one reader's word on each pair
    rows = []
    for a, m in pairs:
        miss = a is None or m is None
        rows.append('<tr class="%s"><td>%s</td><td class="n">%s</td><td class="n">%s</td><td class="n">%s</td><td class="n">%s</td><td>%s</td></tr>'
                    % ("miss" if miss else "", S.esc((a or m)["name"]) + ((' <span class="sub">(Marg: %s)</span>' % S.esc(m["name"]))
                                                                         if a and m and P._norm(a["name"]) != P._norm(m["name"]) else ""),
                       S.esc("%g" % a["qty"]) if a and a.get("qty") is not None else "—", S.esc(S.rs2(P._p(a["amount"]))) if a and a.get("amount") is not None else "—",
                       S.esc("%g" % m["qty"]) if m and m.get("qty") is not None else "—", S.esc(S.rs2(P._p(m["amount"]))) if m and m.get("amount") is not None else "—",
                       "<b>not in Marg</b>" if m is None else ("<b>not on the paper</b>" if a is None else "both")))
    table = ('<div class="tw"><table class="items"><tr><th>Item</th><th class="n">Scan qty</th><th class="n">Scan ₹</th><th class="n">Marg qty</th>'
             '<th class="n">Marg ₹</th><th></th></tr>%s</table></div>' % "".join(rows)) if rows else '<div class="sub">No item lines were read on this scan.</div>'
    src = "%s/api/s738/scan/%d" % (PURCHASE_PREFIX, sid)
    viewer = ('<details class="s738v" ontoggle="s738open(this)"><summary>The scanned paper ▾</summary><div class="s738vb"><div class="s738f" data-src="%s">'
              '</div></div></details><a class="lnk" href="%s" target="_blank" rel="noopener">Open the scan in a new tab</a>' % (S.esc(src), S.esc(src)))
    head = '<div class="dw">Scan %s · paper %s · Marg %s</div>' % (S.esc(ps.get("stamp") or ""), S.esc(rs(abs(int(ps.get("paper_p") or 0)))), S.esc(rs(abs(int(ps.get("marg_p") or 0)))))
    return '<div class="pnl"><div class="pv pvfull">%s</div><div class="pw">%s%s</div></div>' % (viewer, head, table)   # S811: the scan full width, above the lines


# ====================================================================== the routes (the doctor only)
def _mount():
    from flask import Blueprint, jsonify, request            # noqa: PLC0415 -- the web side only; the cron side never needs Flask here

    bp = Blueprint("marg_billwatch", __name__)

    def _doc():
        u, err = _require("checker")                           # the medical unit's checker: Dr Manoj alone (the owner's S179 rule)
        return u, err

    def _html(body, code=200):
        return body, code, {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store"}

    @bp.route(PAGE)
    def page():
        u, err = _doc()
        if err:
            return err
        con = _db()
        try:
            refresh(con)                                       # note what is new (its own table only); never holds the page
        except Exception as e:                                # noqa: BLE001
            print("marg_billwatch refresh failed: %r" % (e,), file=sys.stderr)
            try:
                con.rollback()
            except sqlite3.Error:
                pass
        return _html(page_html(con))

    @bp.route(PAGE + "/api/panel")
    def api_panel():
        u, err = _doc()
        if err:
            return err
        fk = str(request.args.get("f") or "")
        if not re.match(r"^[0-9a-f]{16}$", fk):
            return _html("<p class='note'>Which row?</p>", 400)
        body, code = panel_html(_db(), fk)
        return _html(body, code)

    @bp.route(PAGE + "/api/healthz")
    def api_healthz():
        u, err = _doc()
        if err:
            return err
        con = _db()
        return jsonify(ok=True, module="marg_billwatch", kit=KIT, version=VERSION, since=setting(con, "billchange.since", ""), on=is_on(con))

    def _post():
        u, err = _doc()
        if err:
            return None, None, None, err
        return u, _db(), (request.get_json(silent=True) or {}), None

    @bp.route(PAGE + "/api/close", methods=["POST"])
    def api_close():
        u, con, b, err = _post()
        if err:
            return err
        ok, msg, code = close(con, str(u.get("user") or "owner"), str(b.get("f") or ""), str(b.get("decision") or ""), str(b.get("reason") or ""))
        return jsonify(ok=ok, message=msg), code

    @bp.route(PAGE + "/api/reopen", methods=["POST"])
    def api_reopen():
        u, con, b, err = _post()
        if err:
            return err
        ok, msg, code = reopen(con, str(u.get("user") or "owner"), str(b.get("f") or ""))
        return jsonify(ok=ok, message=msg), code

    @bp.route(PAGE + "/api/notice", methods=["POST"])
    def api_notice():
        u, con, b, err = _post()
        if err:
            return err
        if not isinstance(b.get("on"), bool):
            return jsonify(ok=False, message="On or off?"), 400
        ok, msg, code = set_notice(con, str(u.get("user") or "owner"), b["on"])
        return jsonify(ok=ok, message=msg), code

    @bp.route(PAGE + "/api/oklot", methods=["POST"])
    def api_oklot():
        u, con, b, err = _post()
        if err:
            return err
        ok, msg, code = ok_lot(con, str(u.get("user") or "owner"), b.get("n"))
        return jsonify(ok=ok, message=msg), code

    @bp.route(PAGE + "/api/hand/close", methods=["POST"])            # S812: section A -- his close on a move (D923)
    def api_hand_close():
        u, con, b, err = _post()
        if err:
            return err
        ok, msg, code = hand_close(con, str(u.get("user") or "owner"), b.get("id"), str(b.get("decision") or ""), str(b.get("reason") or ""))
        return jsonify(ok=ok, message=msg), code

    @bp.route(PAGE + "/api/hand/reopen", methods=["POST"])
    def api_hand_reopen():
        u, con, b, err = _post()
        if err:
            return err
        ok, msg, code = hand_reopen(con, str(u.get("user") or "owner"), b.get("id"))
        return jsonify(ok=ok, message=msg), code

    @bp.route(PAGE + "/api/hand/oklot", methods=["POST"])
    def api_hand_oklot():
        u, con, b, err = _post()
        if err:
            return err
        ok, msg, code = hand_ok_lot(con, str(u.get("user") or "owner"), b.get("n"))
        return jsonify(ok=ok, message=msg), code

    @bp.route(PAGE + "/api/hand/floor", methods=["POST"])            # D943: the floor, a figure he changes on the page
    def api_hand_floor():
        u, con, b, err = _post()
        if err:
            return err
        ok, msg, code = hand_set_floor(con, str(u.get("user") or "owner"), b.get("rupees"))
        return jsonify(ok=ok, message=msg), code

    @bp.route(PAGE + "/api/ask", methods=["POST"])                  # S814: Ask (plan v4 section 8)
    def api_ask():
        u, con, b, err = _post()
        if err:
            return err
        keys = b.get("keys") if isinstance(b.get("keys"), list) else []
        ok, msg, code = ask_send(con, str(u.get("user") or "owner"), keys, str(b.get("to") or ""), bool(b.get("card")))
        return jsonify(ok=ok, message=msg), code

    @bp.route(PAGE + "/api/ask/notice", methods=["POST"])
    def api_ask_notice():
        u, con, b, err = _post()
        if err:
            return err
        if not isinstance(b.get("on"), bool):
            return jsonify(ok=False, message="On or off?"), 400
        ok, msg, code = ask_set_notice(con, str(u.get("user") or "owner"), b["on"])
        return jsonify(ok=ok, message=msg), code

    @bp.route(PAGE + "/api/report/ask", methods=["POST"])          # S815: a sale report asked for again, from a section A row
    def api_report_ask():
        u, con, b, err = _post()
        if err:
            return err
        try:
            rid = int(b.get("row"))
        except (TypeError, ValueError):
            return jsonify(ok=False, message="Which row?"), 400
        ok, msg, code = rpt_ask_row(con, str(u.get("user") or "owner"), rid)
        return jsonify(ok=ok, message=msg), code

    @bp.route(PAGE + "/api/report/cluster", methods=["POST"])      # S815 (D929): his figure
    def api_report_cluster():
        u, con, b, err = _post()
        if err:
            return err
        ok, msg, code = rpt_set_cluster(con, str(u.get("user") or "owner"), b.get("n"))
        return jsonify(ok=ok, message=msg), code

    return bp


def init(app, db_getter, require_fn):
    """Mount only (called by sanjeevni_approvals.init, fail-soft). Opens no connection."""
    global _db, _require
    _db, _require = db_getter, require_fn
    bp = _mount()
    app.register_blueprint(bp)
    return bp


# ====================================================================== S812 -- section A: stock moved in Marg with no record (D914, D923, D943)
HAND_KIT = "S812_MARG_WATCH_STOCK"
HAND_DECISIONS = {"ok": "OK — Marg is right as it is", "notok": "Not OK", "lot": "OK — with the lot"}
SPINE_STATE = os.path.join(HERE, "spine", "spine_state.json")
SPINE_LATE_H = 26        # F-1329's owed part: the stock record not rebuilt for longer than a working day is said at the top of section A


def _H():
    import marg_hand_change                                   # noqa: PLC0415 -- the engine; this page only reads its table
    return marg_hand_change


def hand_acts(con):
    """{row id: his newest act} from billwatch_act (fkey 'hand:<id>')."""
    out = {}
    if not _table(con, "billwatch_act"):
        return out
    for fk, action, decision, reason, by, at in con.execute("SELECT fkey, action, decision, reason, by_user, at FROM billwatch_act "
                                                            "WHERE fkey LIKE 'hand:%' ORDER BY id"):
        try:
            out[int(fk[5:])] = dict(action=action, decision=decision, reason=reason, by=by, at=at)
        except ValueError:
            continue
    return out


def hand_view(con):
    """Section A's rows, sorted into what the page shows. Reads only."""
    H = _H()
    rows = H.rows_for_page(con, all_rows=True)
    A = hand_acts(con)
    since = setting(con, "hand.s812_since", "")
    floor_p = H.floor_p(con)
    out = dict(counted=[], closed=[], explained=[], renamed=[], cleared=[], since=since, floor_p=floor_p)
    cut = (now_ist().date() - dt.timedelta(days=30)).isoformat()
    for r in rows:
        r["act"] = A.get(r["id"])
        r["before"] = (not since) or bool(r.get("hist")) or str(r.get("found_at") or "") < since
        r["below"] = bool(floor_p) and r.get("value_p") is not None and abs(int(r["value_p"])) < floor_p
        if r.get("rec_kind"):
            out["explained"].append(r)
        elif r["kind"] == "rename":
            if r["status"] == "open":
                out["renamed"].append(r)
        elif r["status"] != "open":
            if str(r.get("status_at") or "")[:10] >= cut:
                out["cleared"].append(r)
        elif (r["act"] or {}).get("action") == "close":
            out["closed"].append(r)
        else:
            out["counted"].append(r)
    try:                                                       # S814: the asks, and the moves of the same closing that may ride along
        S = ask_state(con)
    except Exception:                                          # noqa: BLE001
        S = {}
    for r in rows:
        r["ask"] = S.get("hand:%d" % int(r["id"]))
    try:                                                       # S446 review S6: a question on a move no longer open leaves Amir's card
        ask_withdraw(con, {"hand:%d" % int(r["id"]) for r in rows}, {"hand:%d" % int(r["id"]) for r in out["counted"]})
    except Exception:                                          # noqa: BLE001
        try:
            con.rollback()
        except sqlite3.Error:
            pass
    for r in out["counted"]:
        r["peers"] = [p for p in out["counted"] if p["day_to"] == r["day_to"] and p["id"] != r["id"]]
    return out


def _spine_line(con):
    """The stock record's own health, at the top of section A -- red when it has not been rebuilt for over a working day (F-1329)."""
    try:
        with open(SPINE_STATE, encoding="utf-8") as fh:
            st = json.load(fh)
    except (OSError, ValueError):
        return '<p class="note">The stock record\'s health file could not be read just now.</p>'
    ok_at = str(st.get("last_success_iso") or "")
    try:
        age = (dt.datetime.now(IST) - dt.datetime.fromisoformat(ok_at)).total_seconds() / 3600.0
    except ValueError:
        age = None
    when = "%s %s" % (dmon(ok_at[:10]), ok_at[11:16]) if ok_at else "never"
    if st.get("passed") is False and (age is None or age > SPINE_LATE_H):
        why = "; ".join(str(x) for x in (st.get("failed") or []))[:200]
        return ('<p class="bad" style="margin:0 0 10px"><b>The stock record has not been rebuilt since %s</b> — its own check fails%s. '
                'The moves below stop at that day; nothing newer is judged until it builds again.</p>' % (esc(when), (": " + esc(why)) if why else ""))
    return '<p class="note" style="margin:0 0 10px">Read from the stock record built %s.</p>' % esc(when)


def _rr(p):
    """Paise -> whole rupees (a stock move's value is an estimate; its paise are noise)."""
    return int(round(int(p) / 100.0)) * 100


def _hand_money(rows):
    up = _rr(sum(int(r["value_p"]) for r in rows if r.get("value_p") and int(r["value_p"]) > 0))
    dn = _rr(sum(int(r["value_p"]) for r in rows if r.get("value_p") and int(r["value_p"]) < 0))
    norate = sum(1 for r in rows if r.get("value_p") is None)
    return up, dn, norate


def _hand_status(r):
    act = r.get("act") or {}
    if r.get("ask") and act.get("action") not in ("close", "notok"):
        return ask_chip(r["ask"])                           # S814
    if r.get("rpt") and act.get("action") not in ("close", "notok"):
        return '<span class="st late">Report asked</span>'   # S815
    if act.get("action") == "close":
        return '<span class="st ans">Closed by you — %s</span>' % esc(HAND_DECISIONS.get(act.get("decision"), "OK"))
    if act.get("action") == "notok":
        return '<span class="st late">Marked Not OK by you</span>'
    if act.get("action") == "reopen":
        return '<span class="st">Open — reopened by you</span>'
    if r.get("below"):
        return '<span class="st">Open · below your floor (not told)</span>'
    return '<span class="st late">No record behind it</span>'


def _hand_decide(r):
    rid = int(r["id"])
    act = r.get("act") or {}
    if act.get("action") == "close":
        line = "Closed by you — %s%s · %s." % (HAND_DECISIONS.get(act.get("decision"), "OK"), (": " + act["reason"]) if act.get("reason") else "",
                                              dmon(str(act.get("at"))[:10]))
        return ('<div class="closep"><div class="askrow"><span>%s</span><button type="button" data-h="%d" onclick="mwHReopen(this)">Reopen</button>'
                '<span class="msg"></span></div></div>' % (esc(line), rid))
    was = ""
    if act.get("action") == "notok":
        was = "<p class='note' style='margin:0 0 6px'>Marked Not OK by you on %s%s.</p>" % (esc(dmon(str(act.get("at"))[:10])),
                                                                                         esc((": " + act["reason"]) if act.get("reason") else ""))
    h = ['<div class="closep">%s<b>Your decision</b>' % was]
    for v, words in (("ok", "<b>OK</b> — Marg is right as it is (the shelf agrees, or I made this change)"),
                     ("notok", "<b>Not OK</b> — to be put right; the row stays open, marked")):
        h.append('<label><input type="radio" name="h%d" value="%s"> %s</label>' % (rid, v, words))
    h.append('<div class="askrow" style="margin:8px 0 0"><input type="text" maxlength="300" placeholder="Reason (optional)" aria-label="Reason (optional)">'
             '<button type="button" class="pri" data-h="%d" onclick="mwHClose(this)">Save my decision</button><span class="msg"></span></div></div>' % rid)
    return "".join(h)


def _hand_table(rows, H, decide=True):
    head = ('<table class="btab"><colgroup><col style="width:15%"><col style="width:27%"><col style="width:13%"><col style="width:9%">'
            '<col style="width:11%"><col style="width:16%"><col style="width:9%"></colgroup><tbody><tr class="hd"><th>Between</th><th>Item</th>'
            '<th>Marg</th><th class="n">Moved</th><th class="n">₹</th><th>Status</th><th></th></tr>')
    h = [head]
    per = collections.OrderedDict()
    for r in sorted(rows, key=lambda r: (r["day_to"], r["day_from"], r["item"]), reverse=True):
        per.setdefault((r["day_from"], r["day_to"]), []).append(r)
    for (a, b), rs_ in per.items():
        up, dn, nr = _hand_money(rs_)
        tot = " · ".join(x for x in ((rs(up, sign=True) if up else ""), (rs(dn, sign=True) if dn else ""), ("%d with no rate" % nr) if nr else "") if x)
        h.append('<tr class="hd"><th colspan="7" style="text-align:left">%s – %s · %d move%s%s</th></tr>'
                 % (esc(dmon(a)), esc(dmon(b)), len(rs_), "" if len(rs_) == 1 else "s", (" · " + esc(tot)) if tot else ""))
        for r in rs_:
            rid = int(r["id"])
            v = r.get("value_p")
            money = "no rate" if v is None else ('<span class="%s">%s</span>' % ("dn" if int(v) < 0 else "up", esc(rs(_rr(v), sign=True))))
            new = "" if r["before"] else '<span class="badge">NEW</span>'
            h.append('<tr><td class="was" data-k="Between">%s – %s</td><td><b>%s</b>%s</td><td class="m">%s → %s</td><td class="n">%s</td>'
                     '<td class="n" data-k="₹">%s</td><td>%s</td><td><button type="button" class="pri" data-f="h%d" aria-expanded="false" '
                     'aria-controls="dh%d" onclick="mwView(this)">View</button></td></tr>'
                     % (esc(dmon(r["day_from"])), esc(dmon(r["day_to"])), esc(r["item"]), new, esc(H.num(r["marg_from"])), esc(H.num(r["marg_to"])),
                        esc(H.snum(r["shift"])), money, _hand_status(r) if decide else esc(H.REC_WORDS.get(r.get("rec_kind"), r.get("status") or "")),
                        rid, rid))
            body = '<p style="margin:0 0 6px">%s</p>' % esc(H.why_of(r))
            if decide:
                body += '<p class="note" style="margin:0 0 8px">%s</p>%s%s%s' % (esc(H.remedy_of(r)), _hand_decide(r), ask_answer_html(r.get("ask"), False),
                                                                          ask_box_a(r, r.get("peers") or []) + rpt_row_button(r))   # S814, S815
            h.append('<tr class="dt" id="dh%d" hidden><td colspan="7">%s</td></tr>' % (rid, body))
    h.append("</tbody></table>")
    return "".join(h)


def hand_html(con):
    """Section A on the Marg watch page. Never raises: a fault here says so in one line and leaves section B whole."""
    try:
        return _hand_html(con)
    except Exception as e:                                    # noqa: BLE001
        return ('<div class="card" id="stock"><h2>Stock moved in Marg with no record</h2><p class="bad">Not readable just now (%s).</p></div>'
                % esc(e.__class__.__name__))


def _hand_html(con):
    H = _H()
    V = hand_view(con)
    rpt_tick(con, V)                                          # S815: close what has come; the cluster rule (D929)
    try:
        RM = rpt_row_map(con)
    except Exception:                                         # noqa: BLE001
        RM = {}
    for _k in ("counted", "closed"):
        for _r in V[_k]:
            _r["rpt"] = RM.get("hand:%d" % int(_r["id"]))
    cnt, old = V["counted"], [r for r in V["counted"] if r["before"]]
    new = [r for r in cnt if not r["before"]]
    up, dn, nr = _hand_money(cnt)
    try:
        lr = json.loads(setting(con, "hand.last_run", "") or "{}")
    except ValueError:
        lr = {}
    h = ['<div class="card" id="stock"><h2>Stock moved in Marg with no record <small>%d open · %s added · %s gone%s</small></h2>'
         % (len(cnt), esc(rs(up, sign=True) if up else "₹0"), esc(rs(dn, sign=True) if dn else "₹0"),
            (" · %d with no rate" % nr) if nr else "")]
    h.append(_spine_line(con))
    h.append(ask_notice_html(con))                            # S814: the answer notice, OFF to begin with
    h.append(rpt_html(con))                                   # S815: Reports asked for, and his cluster figure
    if not lr:
        h.append('<p class="note">Section A has not run yet — it fills at the next rebuild of the stock record (every few minutes).</p>')
    h.append('<p class="lead">Marg\'s stock moved and nothing in the system stands behind it — no sale, bill or voucher. A move with any record behind '
             'it, even a wrong one, is under <b>Explained after all</b> at the foot of this section and is never counted.</p>')
    fr = V["floor_p"] // 100
    h.append('<div class="askrow" style="margin:0 0 12px"><label for="hfloor">Tell me only of moves worth at least ₹</label>'
             '<input id="hfloor" type="text" inputmode="numeric" maxlength="7" value="%d" style="width:90px" aria-label="Floor in rupees">'
             '<button type="button" onclick="mwHFloor(this)">Save</button><span class="msg"></span><span class="note">%s</span></div>'
             % (fr, "0 — every move is told (your ruling of 12-Nov)." if not fr else "Smaller moves stay listed here; they are not told."))
    if new:
        h.append('<h3 style="margin:6px 0">New <small>%d</small></h3>%s' % (len(new), _hand_table(new, H)))
    if old:
        h.append('<details class="fold"%s><summary>Before this section began — %d move%s (never told as new)</summary>'
                 % (" open" if not new else "", len(old), "" if len(old) == 1 else "s"))
        h.append('<div class="askrow" style="margin:8px 0 12px"><button type="button" class="pri" data-n="%d" onclick="mwHLot(this)">OK all %d — close them together'
                 '</button><span class="msg"></span></div>%s</details>' % (len(old), len(old), _hand_table(old, H)))
    if not cnt:
        h.append('<p class="lead" style="margin:0">Nothing is open — every move has a record behind it.</p>')
    if V["closed"]:
        h.append('<details class="fold"><summary>Closed by you (%d)</summary>%s</details>' % (len(V["closed"]), _hand_table(V["closed"], H)))
    ex = V["explained"]
    if ex:
        grp = collections.OrderedDict()
        for k in H.REC_WORDS:
            grp[k] = [r for r in ex if r.get("rec_kind") == k]
        parts = "".join('<h3 style="margin:10px 0 4px">%s <small>%d</small></h3>%s' % (esc(H.REC_WORDS[k]), len(v), _hand_table(v, H, decide=False))
                        for k, v in grp.items() if v)
        h.append('<details class="fold"><summary>Explained after all — %d move%s with a record behind them (not counted)</summary>%s</details>'
                 % (len(ex), "" if len(ex) == 1 else "s", parts))
    if V["renamed"]:
        h.append('<details class="fold"><summary>Renamed in Marg — no stock moved (%d)</summary>%s</details>'
                 % (len(V["renamed"]), _hand_table(V["renamed"], H, decide=False)))
    if V["cleared"]:
        h.append('<details class="fold"><summary>Cleared by itself or put right in Marg — last 30 days (%d)</summary>%s</details>'
                 % (len(V["cleared"]), _hand_table(V["cleared"], H, decide=False)))
    if lr:
        h.append('<p class="note" style="margin:10px 0 0">Last read %s · judged to %s · purchase lists taken to %s · %s bill change%s read for the records%s.</p>'
                 % (esc(str(lr.get("at") or "")[:16]), esc(dmon(lr.get("judged_to") or "")), esc(str(lr.get("last_pur_taken") or "—")),
                    esc(str(lr.get("bills") if lr.get("bills") is not None else "—")), "" if lr.get("bills") == 1 else "s",
                    (" (" + esc(lr.get("bills_why")) + ")") if lr.get("bills_why") else ""))
    h.append("</div>")
    return "".join(h)


def _hand_find(con, rid):
    try:
        rid = int(rid)
    except (TypeError, ValueError):
        return None
    return next((r for r in _H().rows_for_page(con, all_rows=True) if int(r["id"]) == rid), None)


def _hand_write(fn):
    def run(con, *a):
        try:
            ensure(con)
            return fn(con, *a)
        except sqlite3.Error as e:
            try:
                con.rollback()
            except sqlite3.Error:
                pass
            return False, "Not saved — the database was busy (%s). Try again." % str(e)[:60], 503
    return run


@_hand_write
def hand_close(con, who, rid, decision, reason):
    r = _hand_find(con, rid)
    if r is None or r.get("rec_kind") or r["kind"] != "hand":
        return False, "This move is no longer on the list — the page was out of date. Reload it.", 409
    if (hand_acts(con).get(int(r["id"])) or {}).get("action") == "close":
        return False, "This move is already closed. Reopen it first.", 409
    if decision not in ("ok", "notok"):
        return False, "Pick one of the choices.", 400
    reason = re.sub(r"\s+", " ", str(reason or "")).strip()[:300]
    action = "notok" if decision == "notok" else "close"
    con.execute("INSERT INTO billwatch_act (fkey, action, decision, reason, by_user, at) VALUES (?,?,?,?,?,?)",
                ("hand:%d" % int(r["id"]), action, decision, reason or None, who, now_iso()))
    _audit(con, who, "handwatch_" + action, "hand:%d" % int(r["id"]), dict(decision=decision, reason=reason or None, item=r["item"],
                                                                          day_from=r["day_from"], day_to=r["day_to"], shift=r["shift"]))
    con.commit()
    return True, "Saved.", 200


@_hand_write
def hand_reopen(con, who, rid):
    r = _hand_find(con, rid)
    if r is None:
        return False, "This move is no longer on the list — the page was out of date. Reload it.", 409
    a = hand_acts(con).get(int(r["id"])) or {}
    if a.get("action") not in ("close", "notok"):
        return False, "This move is open already.", 409
    con.execute("INSERT INTO billwatch_act (fkey, action, decision, reason, by_user, at) VALUES (?,?,?,?,?,?)",
                ("hand:%d" % int(r["id"]), "reopen", None, None, who, now_iso()))
    _audit(con, who, "handwatch_reopen", "hand:%d" % int(r["id"]), dict(item=r["item"], day_to=r["day_to"]))
    con.commit()
    return True, "Reopened.", 200


@_hand_write
def hand_ok_lot(con, who, n_shown):
    if not setting(con, "hand.s812_since", ""):
        return False, "Section A has not run yet — nothing to close together.", 409
    lot = [r for r in hand_view(con)["counted"] if r["before"]]
    try:
        n_shown = int(n_shown)
    except (TypeError, ValueError):
        n_shown = -1
    if not lot:
        return False, "Nothing is waiting from before this section began.", 409
    if n_shown != len(lot):
        return False, "The list changed while the page was open (%d now). Reload it and look again." % len(lot), 409
    ts = now_iso()
    for r in lot:
        con.execute("INSERT INTO billwatch_act (fkey, action, decision, reason, by_user, at) VALUES (?,?,?,?,?,?)",
                    ("hand:%d" % int(r["id"]), "close", "lot", None, who, ts))
    _audit(con, who, "handwatch_ok_lot", "", dict(n=len(lot), ids=[int(r["id"]) for r in lot]))
    con.commit()
    return True, "Closed %d." % len(lot), 200


@_hand_write
def hand_set_floor(con, who, rupees):
    """D943: his floor in rupees -- a whole number from 0 (none) to 1,00,000."""
    s = re.sub(r"[,\s₹]", "", str(rupees if rupees is not None else ""))
    if not re.match(r"^\d{1,6}$", s) or int(s) > 100000:
        return False, "A whole number of rupees, 0 to 100000.", 400
    _H().ensure(con)
    con.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES (?,?,?)",
                ("hand.floor_rs", str(int(s)), next(n for k, _d, n in _H().SETTINGS if k == "hand.floor_rs")))
    _audit(con, who, "handwatch_floor", "", dict(rupees=int(s)))
    con.commit()
    return True, "Saved: ₹%d." % int(s), 200


# ====================================================================== S814 -- Ask (plan v4 section 8; the owner's OK of 13-Nov 09:24 IST on the mock)
#  From a row he asks Amir (onto the one-time jobs card Amir already taps: amir_job kind 'ask'), or takes the text to copy / WhatsApp
#  (Darpan, Shavez -- Darpan's own card line follows with the duty map). The message starts at the matter (D927). The answer comes back
#  to the same row; only he closes it. Two days without an answer: amber. The answer notice to his phone ships OFF (ask.notice).
ASK_KIT = "S814_MARG_WATCH_ASK"
ASK_DDL = (
    "CREATE TABLE IF NOT EXISTS marg_watch_ask (id INTEGER PRIMARY KEY AUTOINCREMENT, to_whom TEXT NOT NULL, text_hi TEXT NOT NULL, codes TEXT NOT NULL, "
    "asked_by TEXT, asked_at TEXT NOT NULL, staff_ref TEXT, answer_kind TEXT, answer_line TEXT, answered_by TEXT, answered_at TEXT, told_at TEXT)",
    "CREATE TABLE IF NOT EXISTS marg_watch_ask_row (ask_id INTEGER NOT NULL, row_key TEXT NOT NULL, PRIMARY KEY (ask_id, row_key))",
    "CREATE INDEX IF NOT EXISTS marg_watch_ask_row_key ON marg_watch_ask_row (row_key, ask_id)",
)
ASK_ANS = {"fixed": "Marg mein theek kar diya", "right": "Sahi hai, galti nahi", "supplier": "Supplier ne bill badla", "unknown": "Pata nahi",
           "returned": "Grahak ne maal wapas kiya", "mistake": "Bill galti se bana tha"}
ASK_WHO = {"amir": "Amir", "darpan": "Darpan", "shavez": "Shavez"}
ASK_ON_CARD = ("amir", "darpan")           # whose own page takes the question (S815: Darpan's Kal ka hisaab)
ASK_AMBER_DAYS = 2


def _ts19(t):
    return str(t or "").replace("T", " ")[:19]


def ask_ensure(con):
    for s in ASK_DDL:
        con.execute(s)


def _ask_tables(con):
    return _table(con, "marg_watch_ask") and _table(con, "marg_watch_ask_row")


def ask_sync(con, commit=True):
    """Amir's answer, from his one-time jobs card (amir_job, kind 'ask'), into the ask's own row. Returns the number brought in.
    commit=False: the caller holds the transaction (the notice switch, S446 review M1)."""
    if not (_ask_tables(con) and _table(con, "amir_job")):
        return 0
    n = 0
    for aid, ref in con.execute("SELECT id, staff_ref FROM marg_watch_ask WHERE answered_at IS NULL AND staff_ref LIKE 'amir_job:%'").fetchall():
        try:
            jid = int(str(ref).split(":", 1)[1])
        except (ValueError, IndexError):
            continue
        r = con.execute("SELECT said_at, said_by, said_what FROM amir_job WHERE id=? AND kind='ask'", (jid,)).fetchone()
        if not r or not r[0]:
            continue
        what = str(r[2] or "")
        code, _s, line = what.partition("|")
        n += con.execute("UPDATE marg_watch_ask SET answer_kind=?, answer_line=?, answered_by=?, answered_at=? WHERE id=? AND answered_at IS NULL",
                         (code if code in ASK_ANS else "unknown", line.strip()[:300] or None, r[1], r[0], aid)).rowcount
    if n and commit:
        con.commit()
    return n


def ask_withdraw(con, known, still_open):
    """S446 review S6: a question still on Amir's card whose rows are ALL known here and NONE still open (the owner closed or settled them,
    or the move came to be explained) leaves his card as withdrawn. A row this view does not know keeps its question. Returns the number."""
    if not (_ask_tables(con) and _table(con, "amir_job")):
        return 0
    n = 0
    for aid, ref in con.execute("SELECT id, staff_ref FROM marg_watch_ask WHERE answered_at IS NULL AND staff_ref LIKE 'amir_job:%'").fetchall():
        ks = [r[0] for r in con.execute("SELECT row_key FROM marg_watch_ask_row WHERE ask_id=?", (aid,))]
        if not ks or any(k not in known or k in still_open for k in ks):
            continue
        try:
            jid = int(str(ref).split(":", 1)[1])
        except (ValueError, IndexError):
            continue
        n += con.execute("UPDATE amir_job SET done_at=?, done_how='withdrawn' WHERE id=? AND kind='ask' AND done_at IS NULL AND said_at IS NULL",
                         (now_iso()[:19], jid)).rowcount
    if n:
        con.commit()
    return n


def ask_state(con):
    """{row key: the newest ask covering it} -- dict(id, to, at, answered, kind, line, by, amber, card)."""
    out = {}
    if not _ask_tables(con):
        return out
    try:
        ask_sync(con)
    except sqlite3.Error:
        try:
            con.rollback()
        except sqlite3.Error:
            pass
    now = now_ist().replace(tzinfo=None)
    for key, aid, to, at, kind, line, by, ans_at, ref in con.execute(
            "SELECT r.row_key, a.id, a.to_whom, a.asked_at, a.answer_kind, a.answer_line, a.answered_by, a.answered_at, a.staff_ref "
            "FROM marg_watch_ask_row r JOIN marg_watch_ask a ON a.id = r.ask_id ORDER BY a.id"):
        prev = out.get(key)
        if prev and prev["answered"] and not ans_at:           # S446 review: an answer stays on the row; a later 'text taken' does not hide it
            continue
        try:
            age = (now - dt.datetime.fromisoformat(_ts19(at))).total_seconds() / 86400.0
        except ValueError:
            age = 0
        out[key] = dict(id=aid, to=to, at=at, answered=bool(ans_at), kind=kind, line=line, by=by, ans_at=ans_at, card=bool(ref),
                        amber=(not ans_at) and bool(ref) and age >= ASK_AMBER_DAYS)
    return out


def ask_chip(a):
    who = ASK_WHO.get(a["to"], a["to"])
    if a["answered"]:
        return '<span class="st ans">Answered · %s</span>' % esc(who)
    if not a["card"]:
        return '<span class="st">Text taken for %s · %s</span>' % (esc(who), esc(dmon(str(a["at"])[:10])))
    if a["amber"]:
        return '<span class="st late" style="color:#b54708;border-color:#fec84b;background:#fffaeb">Asked %s — no answer yet</span>' % esc(dmon(str(a["at"])[:10]))
    return '<span class="st" style="color:#1f5fbf;border-color:#b2ccff;background:#eef4ff">Asked · %s · %s</span>' % (esc(who), esc(dmon(str(a["at"])[:10])))


def ask_answer_html(a, put_right=None):
    if not a:
        return ""
    who = ASK_WHO.get(a["to"], a["to"])
    if not a["answered"]:
        if not a["card"]:
            return '<p class="note" style="margin:8px 0 0">The text was taken for %s on %s (copy or WhatsApp) — the answer does not come back here by itself.</p>' % (
                esc(who), esc(dmon(str(a["at"])[:10])))
        return '<p class="note" style="margin:8px 0 0">Asked %s on %s — on his own page, no answer yet.%s</p>' % (
            esc(who), esc(dmon(str(a["at"])[:10])), " Two days or more without an answer." if a["amber"] else "")
    h = ['<div class="closep" style="margin-top:8px"><b>%s answered</b> <span class="note">%s</span> — “%s”%s' % (
        esc(who), esc(_ts19(a["ans_at"])[:16]), esc(ASK_ANS.get(a["kind"], a["kind"] or "")), (": <i>%s</i>" % esc(a["line"])) if a.get("line") else "")]
    if a["kind"] == "fixed" and put_right is not None:
        h.append('<p class="note" style="margin:6px 0 0">%s</p>' % ("Put right — a later closing shows Marg back where it was." if put_right
                                                                   else "Checked against the next closing: not seen yet. It shows here when Marg is back."))
    h.append("</div>")
    return "".join(h)


def _ask_lines_a(rows):
    H = _H()
    return ["%s — %s-%s: %s se %s (%s)" % (r["item"], dmon(r["day_from"]), dmon(r["day_to"]), H.num(r["marg_from"]), H.num(r["marg_to"]), H.snum(r["shift"]))
            for r in rows]


def _ask_text(kind, lines, to_whom, detail=""):
    """The Hindi (Roman letters) text -- it starts at the matter: no name, no 'ji' (D927)."""
    tail = {"amir": "Apne card par jawab chuniye.", "darpan": "Yahin jawab chuniye."}.get(to_whom, "Bataiye.")   # S815
    if kind == "A":
        head = "Marg mein stock badla, par system mein iska koi bill, sale ya voucher nahi hai:"
        return "%s\n%s\nYeh kisne aur kyon badla? %s" % (head, "\n".join("%d. %s" % (i + 1, l) for i, l in enumerate(lines)), tail)
    return "%s\nYeh kisne aur kyon kiya? %s" % (detail, tail)


def _b_detail(f):
    who = " ".join(str(f["sup"]).split()).title()
    if f["side"] == "sale":
        if f["kind"] == "gone":
            return "Sale bill %s (%s) Marg se hata diya gaya — din ki report ke baad." % (f["no"], dmon(f["date"]))
        if f["kind"] == "late":
            return "Sale bill %s (%s) din ki report ke baad Marg mein chadhaya gaya." % (f["no"], dmon(f["date"]))
        return "Sale bill %s (%s) din ki report ke baad Marg mein badla gaya." % (f["no"], dmon(f["date"]))
    if f["kind"] == "gone":
        return "%s ka bill %s (%s) Marg se hata diya gaya — din ki report ke baad." % (who, f["no"], dmon(f["date"]))
    if f["kind"] == "late":
        return "%s ka bill %s (%s) bahut der se Marg mein chadhaya gaya." % (who, f["no"], dmon(f["date"]))
    return "%s ka bill %s (%s) din ki report ke baad Marg mein badla gaya." % (who, f["no"], dmon(f["date"]))


def _b_codes(f):
    if f["side"] == "sale" and f["kind"] == "gone":
        return ("returned", "mistake", "unknown")
    if f["side"] == "purchase":
        return ("fixed", "right", "supplier", "unknown")
    return ("fixed", "right", "unknown")


def _ask_box(keys_lines, kind, suggest, codes, detail=""):
    """The Ask box on a row: whom, the rows asked together (A), the message as it will go, and the three roads."""
    first = keys_lines[0][0]
    h = ['<div class="closep mwask" data-kind="%s" data-detail="%s" data-codes="%s" style="border-color:#b2ccff;background:#f8faff"><b>Ask</b>'
         % (kind, esc(detail), ",".join(codes))]
    h.append('<p class="note" style="margin:4px 0 2px">Whom</p>')
    for w, words in (("amir", "<b>Amir</b> — on his card (he keys purchases and vouchers in Marg)"),
                     ("darpan", "<b>Darpan</b> — on his own page, Kal ka hisaab (the counter and the shelf)"),
                     ("shavez", "<b>Shavez</b> — text to copy or WhatsApp")):
        h.append('<label><input type="radio" name="w%s" value="%s"%s onchange="mwAskText(this)"> %s%s</label>'
                 % (esc(first), w, " checked" if w == suggest else "", words, ' <span class="note">(suggested)</span>' if w == suggest else ""))
    if kind == "A" and len(keys_lines) > 1:
        h.append('<p class="note" style="margin:8px 0 2px">Ask about these together (other open moves of the same days)</p>')
    for x, (k, line) in enumerate(keys_lines):
        hide = "" if (kind == "A" and len(keys_lines) > 1) else ' style="display:none"'
        h.append('<label%s><input type="checkbox" class="mwk" value="%s" data-line="%s"%s onchange="mwAskText(this)"> %s</label>'
                 % (hide, esc(k), esc(line), " checked" if x == 0 else "", esc(line)))
    h.append('<p class="note" style="margin:8px 0 0">The message (it starts at the matter — no name, no "ji"):</p><pre class="mwtext" '
             'style="white-space:pre-wrap;background:#fff;border:1px dashed #b2ccff;border-radius:8px;padding:8px 10px;margin:6px 0"></pre>')
    h.append('<div class="askrow"><button type="button" class="pri mwcard" onclick="mwAskSend(this)">Put on Amir\'s card</button>'
             '<button type="button" onclick="mwAskCopy(this)">Copy the text</button><a class="mwwa" target="_blank" rel="noopener" href="#" '
             'onclick="return mwAskTaken(this)" style="padding:6px 10px;border:1px solid #d0d5dd;border-radius:8px;text-decoration:none">Open WhatsApp</a>'
             '<span class="msg"></span></div><p class="note" style="margin:4px 0 0">WhatsApp opens with the text and no number — you pick the chat.</p></div>')
    return "".join(h)


def ask_box_a(r, peers):
    """Section A: suggested Amir; the other open moves of the same closing can ride along."""
    if (r.get("act") or {}).get("action") == "close":         # S446 review S7: a row he closed is not asked about
        return ""
    rows = [r] + [p for p in peers if p["id"] != r["id"]]
    kl = [("hand:%d" % int(x["id"]), l) for x, l in zip(rows, _ask_lines_a(rows))]
    return _ask_box(kl, "A", "amir", ("fixed", "right", "unknown"))


def ask_box_b(f):
    """Section B: one bill. A removed sale bill is his own (D928): no one is suggested."""
    if f.get("status") in ("closed", "settled"):
        return ""
    suggest = "" if (f["side"] == "sale" and f["kind"] == "gone") else ("amir" if f["side"] == "purchase" else "darpan")
    return _ask_box([(f["fkey"], "%s %s" % (f["no"], dmon(f["date"])))], "B", suggest, _b_codes(f), _b_detail(f))


def _ask_attach(con, fs):
    try:
        S = ask_state(con)
    except Exception:                                         # noqa: BLE001 -- the page never waits for Ask
        S = {}
    for f in fs:
        f["ask"] = S.get(f["fkey"])
    try:                                                      # S446 review S6: a closed or settled bill's question leaves Amir's card
        ask_withdraw(con, {f["fkey"] for f in fs}, {f["fkey"] for f in fs if f["status"] not in ("closed", "settled")})
    except Exception:                                         # noqa: BLE001
        try:
            con.rollback()
        except sqlite3.Error:
            pass


@_hand_write
def ask_send(con, who, keys, to_whom, card=True):
    """(ok, message, http). He asks: the text is made HERE from the rows (never taken from the page); on Amir's card when card and to Amir;
    otherwise only recorded as 'text taken' (copy / WhatsApp), so the row says so."""
    ask_ensure(con)
    if to_whom not in ASK_WHO:
        return False, "Whom?", 400
    keys = list(dict.fromkeys(str(k) for k in (keys or []) if str(k)))
    if not keys:
        return False, "Which rows?", 400
    if len(keys) > 12:                                         # S446 review S4: never cut silently
        return False, "At most 12 rows in one question — untick some.", 400
    if card and to_whom in ASK_ON_CARD:                        # S446 review S3: one open question per row on his card
        if _ask_open_on_card(con, keys):                       # S815: only a question still standing on a staff page blocks
            return False, "Already asked on a staff page — no answer yet.", 409
    if all(k.startswith("hand:") for k in keys):
        V = hand_view(con)
        live = {"hand:%d" % int(r["id"]): r for r in V["counted"]}
        if any(k not in live for k in keys):
            return False, "A row is no longer open — the page was out of date. Reload it.", 409
        rows = [live[k] for k in keys]
        text, codes = _ask_text("A", _ask_lines_a(rows), to_whom), ("fixed", "right", "unknown")
        subject = "Marg watch question: " + ", ".join(sorted({r["item"] for r in rows}))[:120]
    elif len(keys) == 1 and re.match(r"^[0-9a-f]{16}$", keys[0]):
        f = _find(con, keys[0])
        if f is None or f["status"] in ("closed", "settled"):
            return False, "This row is no longer open — the page was out of date. Reload it.", 409
        text, codes = _ask_text("B", [], to_whom, _b_detail(f)), _b_codes(f)
        subject = "Marg watch question: bill %s" % f["no"]
    else:
        return False, "Which rows?", 400
    ts = now_iso()
    cur = con.execute("INSERT INTO marg_watch_ask (to_whom, text_hi, codes, asked_by, asked_at) VALUES (?,?,?,?,?)",
                      (to_whom, text, ",".join(codes), who, ts))
    aid = cur.lastrowid
    for k in keys:
        con.execute("INSERT OR IGNORE INTO marg_watch_ask_row (ask_id, row_key) VALUES (?,?)", (aid, k))
    if card and to_whom == "darpan":                           # S815: Darpan's own page reads the ask itself
        con.execute("UPDATE marg_watch_ask SET staff_ref=? WHERE id=?", (DARPAN_CARD, aid))
    elif card and to_whom in ASK_ON_CARD:
        if not _table(con, "amir_job"):
            con.rollback()
            return False, "Amir's card could not be reached just now — use Copy or WhatsApp.", 503
        j = con.execute("INSERT INTO amir_job (key, kind, subject, text_hi, sub_hi, created_at, created_by, show_from) VALUES (?,?,?,?,?,?,?,?)",
                        ("mwask:%d" % aid, "ask", subject, text, ",".join(codes), ts, who, ts))
        con.execute("UPDATE marg_watch_ask SET staff_ref=? WHERE id=?", ("amir_job:%d" % j.lastrowid, aid))
    _audit(con, who, "marg_watch_ask", "ask:%d" % aid, dict(to=to_whom, rows=keys, card=bool(card and to_whom in ASK_ON_CARD)))
    con.commit()
    return True, ("On %s." % {"amir": "Amir's card", "darpan": "Darpan's page"}[to_whom]) if (card and to_whom in ASK_ON_CARD) else "Noted on the row.", 200


@_hand_write
def ask_set_notice(con, who, on):
    ts = now_iso()
    ask_ensure(con)
    if con.in_transaction:
        con.commit()
    con.execute("BEGIN IMMEDIATE")                             # S446 review M1: one transaction; the switch itself is written LAST
    if on:                                                     # every answer already back is marked as before the notice: never told
        ask_sync(con, commit=False)
        con.execute("UPDATE marg_watch_ask SET told_at='before the notice' WHERE answered_at IS NOT NULL AND told_at IS NULL")
        con.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES ('ask.notice_from', ?, 'S814: the answer notice was turned on; earlier answers are not told')", (ts,))
    con.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES ('ask.notice', ?, 'S814: a phone line when a staff answer comes back -- his switch on the Marg watch')",
                ("on" if on else "off",))
    _audit(con, who, "marg_watch_ask_notice", "", dict(on=bool(on)))
    con.commit()
    return True, "The answer notice is %s." % ("on" if on else "off"), 200


def ask_notice_html(con):
    on = setting(con, "ask.notice", "off").strip().lower() == "on"
    return ('<div class="askrow" style="margin:0 0 10px"><span>Phone line when a staff answer comes back: <b%s>%s</b></span>'
            '<button type="button" data-on="%s" onclick="mwAskNotice(this)">%s</button><span class="msg"></span></div>'
            % (' class="up"' if on else "", "On" if on else "Off", "0" if on else "1", "Turn off" if on else "Turn on"))


def ask_messages(con, now):
    """For owner_notice: answers that came back after he turned the notice on, not yet told. [dict(key, title, body)]."""
    if setting(con, "ask.notice", "off").strip().lower() != "on" or not _ask_tables(con):
        return []
    out = []                                                   # S446 review S8: READS ONLY -- an answer not yet synced is read from his card
    for aid, to, kind, line, at, ref in con.execute("SELECT id, to_whom, answer_kind, answer_line, answered_at, staff_ref FROM marg_watch_ask "
                                                     "WHERE told_at IS NULL AND (answered_at IS NOT NULL OR staff_ref LIKE 'amir_job:%') ORDER BY id").fetchall():
        if not at:                                             # no clock compared: two pages, two clocks
            try:
                j = con.execute("SELECT said_at, said_what FROM amir_job WHERE id=? AND kind='ask'", (int(str(ref).split(":", 1)[1]),)).fetchone()
            except (ValueError, IndexError):
                j = None
            if not j or not j[0]:
                continue
            code, _s, ln = str(j[1] or "").partition("|")
            kind, line = (code if code in ASK_ANS else "unknown"), (ln.strip()[:300] or None)
        n = con.execute("SELECT COUNT(*) FROM marg_watch_ask_row WHERE ask_id=?", (aid,)).fetchone()[0]
        out.append(dict(key="ask:%d" % aid, title="Marg watch: %s answered" % ASK_WHO.get(to, to),
                        body="“%s”%s — %d row%s. Marg watch." % (ASK_ANS.get(kind, kind or ""), (": " + line) if line else "", n, "" if n == 1 else "s")))
    return out


# ====================================================================== S815 -- Darpan's own Ask line; reports on need (the owner's 'looks right'
#  of 13-Nov 11:33 IST on the S815 mock-up). (a) A question to Darpan lands on his own page, Kal ka hisaab (marg_watch_ask.staff_ref 'darpan:card';
#  'darpan:withdrawn' when the row is no longer open); his one tap is written straight into marg_watch_ask. (b) A sale report asked for again:
#  by itself when several items rise on one closing with no record (D929; the figure is his, mwr.cluster, 3 to start; only moves found after the
#  install), or by him from a section A row. It shows on Shavez's Aaj ki reports and closes itself when VERIFIED sale (Detail) files received
#  after the ask cover every day of it that had a sale.
RPT_KIT = "S815_MARG_WATCH_DARPAN_REPORTS"
RPT_DDL = (
    "CREATE TABLE IF NOT EXISTS marg_watch_report (id INTEGER PRIMARY KEY AUTOINCREMENT, ref TEXT NOT NULL UNIQUE, kind TEXT NOT NULL, "
    "day_from TEXT NOT NULL, day_to TEXT NOT NULL, why TEXT, row_keys TEXT, asked_by TEXT, asked_at TEXT NOT NULL, closed_at TEXT, closed_how TEXT)",
)
RPT_CLUSTER_DEFAULT = 3
RPT_MAX_DAYS = 7
RPT_SHOW_CLOSED_DAYS = 7
DARPAN_CARD, DARPAN_GONE = "darpan:card", "darpan:withdrawn"


def rpt_ensure(con):
    for s in RPT_DDL:
        con.execute(s)
    if not setting(con, "mwr.since", ""):
        con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES ('mwr.since', ?, 'S815: moves found after this ask for the sale "
                    "report by themselves; earlier ones never do')", (_ts19(now_iso()),))
    con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES ('mwr.cluster', ?, 'S815 (D929): this many items or more rising on one "
                "closing with no record ask for those days sale report again -- his figure on the Marg watch')", (str(RPT_CLUSTER_DEFAULT),))


def _rpt_table(con):
    return _table(con, "marg_watch_report")


def rpt_cluster(con):
    try:
        n = int(setting(con, "mwr.cluster", str(RPT_CLUSTER_DEFAULT)))
    except ValueError:
        n = RPT_CLUSTER_DEFAULT
    return max(0, min(n, 99))


def _day(s, plus=0):
    return (dt.date.fromisoformat(str(s)[:10]) + dt.timedelta(days=plus)).isoformat()


def _rpt_span_for(rows):
    """The sale days to ask for: the three days before the later closing, widened to the first day between the closings, at most RPT_MAX_DAYS."""
    to = max(_day(r["day_to"], -1) for r in rows)
    fr = min(min(_day(r["day_to"], -3) for r in rows), min(str(r["day_from"])[:10] for r in rows))
    if (dt.date.fromisoformat(to) - dt.date.fromisoformat(fr)).days >= RPT_MAX_DAYS:
        fr = _day(to, -(RPT_MAX_DAYS - 1))
    return fr, to


def _rpt_days(fr, to):
    d, out = dt.date.fromisoformat(fr), []
    while d.isoformat() <= to:
        out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def _rpt_needed(con, fr, to):
    """The days of the span that had a sale in any report already in (a day with no sale needs no file)."""
    if not _table(con, "mi_sale_line"):
        return _rpt_days(fr, to)
    have = {r[0] for r in con.execute("SELECT DISTINCT substr(bill_date,1,10) FROM mi_sale_line WHERE substr(bill_date,1,10) BETWEEN ? AND ?",
                                      (fr, to))}
    return [d for d in _rpt_days(fr, to) if d in have]


def _rpt_covered(con, fr, to, asked_at):
    """(covered, missing days, newest file time): VERIFIED sale (Detail) files received after the ask, day by day."""
    need = _rpt_needed(con, fr, to)
    if not _table(con, "mi_file"):
        return False, need, None
    files = [(str(a)[:10], str(b)[:10], _ts19(c)) for a, b, c in con.execute(
        "SELECT date_from, date_to, received_at FROM mi_file WHERE type='SALE_BILLWISE' AND variant='DETAIL' AND verdict='VERIFIED' "
        "AND date_from <= ? AND date_to >= ?", (to, fr)) if _ts19(c) > _ts19(asked_at)]
    miss = [d for d in need if not any(a <= d <= b for a, b, _c in files)]
    return (not miss), miss, (max(c for _a, _b, c in files) if files else None)


def rpt_open(con):
    """READ ONLY (Shavez's page): the open asks, each with its days and whether the files have already come. [dict]."""
    if not _rpt_table(con):
        return []
    out = []
    for rid, kind, fr, to, why, by, at in con.execute("SELECT id, kind, day_from, day_to, why, asked_by, asked_at FROM marg_watch_report "
                                                      "WHERE closed_at IS NULL ORDER BY id").fetchall():
        ok, miss, last = _rpt_covered(con, fr, to, at)
        out.append(dict(id=rid, kind=kind, day_from=fr, day_to=to, why=why or "", by=by or "", at=at, arrived=ok, missing=miss, last=last))
    return out


def rpt_sync(con, commit=True):
    """Close every ask whose files have come. Returns the number closed."""
    if not _rpt_table(con):
        return 0
    n = 0
    for r in rpt_open(con):
        if r["arrived"]:
            n += con.execute("UPDATE marg_watch_report SET closed_at=?, closed_how=? WHERE id=? AND closed_at IS NULL",
                             (_ts19(now_iso()), "arrived %s" % (r["last"] or ""), r["id"])).rowcount
    if n and commit:
        con.commit()
    return n


def _rpt_add(con, ref, fr, to, why, keys, who):
    """One ask; the same ref never twice; an open ask that already covers the days is enough. Returns the new id or None."""
    if con.execute("SELECT 1 FROM marg_watch_report WHERE ref=?", (ref,)).fetchone():
        return None
    if con.execute("SELECT 1 FROM marg_watch_report WHERE closed_at IS NULL AND kind='SALE' AND day_from<=? AND day_to>=?", (fr, to)).fetchone():
        return None
    cur = con.execute("INSERT INTO marg_watch_report (ref, kind, day_from, day_to, why, row_keys, asked_by, asked_at) VALUES (?,?,?,?,?,?,?,?)",
                      (ref, "SALE", fr, to, why, ",".join(keys), who, _ts19(now_iso())))
    _audit(con, who, "marg_watch_report", ref, dict(day_from=fr, day_to=to, rows=keys))
    return cur.lastrowid


def rpt_auto(con, V=None, commit=True):
    """D929: several items rising on ONE closing with no record, found after the install -> that closing's sale days asked for again, once."""
    if not _rpt_table(con):
        return 0
    n_min = rpt_cluster(con)
    if n_min < 2:
        return 0
    since = setting(con, "mwr.since", "")
    if not since:
        return 0
    V = V or hand_view(con)
    per = collections.OrderedDict()
    for r in V["counted"]:
        if float(r.get("shift") or 0) > 0 and _ts19(r.get("found_at")) >= _ts19(since):
            per.setdefault(str(r["day_to"])[:10], []).append(r)
    made = 0
    for day_to, rs_ in per.items():
        if len(rs_) < n_min:
            continue
        fr, to = _rpt_span_for(rs_)
        if con.execute("SELECT 1 FROM marg_watch_report WHERE kind='SALE' AND day_from<=? AND day_to>=?", (fr, to)).fetchone():
            continue                                          # S448 review S1: those days were already asked (open or closed) -- never twice
        why = "%d items rose with no record on the %s closing: %s" % (len(rs_), dmon(day_to), ", ".join(
            "%s %s" % (r["item"], _H().snum(r["shift"])) for r in rs_[:6]) + (" …" if len(rs_) > 6 else ""))
        if _rpt_add(con, "cluster:%s" % day_to, fr, to, why, ["hand:%d" % int(r["id"]) for r in rs_], "auto"):
            made += 1
    if made and commit:
        con.commit()
    return made


def rpt_tick(con, V=None):
    """The five-minute pass (owner_notice's tick) and every page view: close what has come, then ask what the cluster rule asks. Never raises."""
    try:
        rpt_ensure(con)
        con.commit()
        rpt_sync(con)
        rpt_auto(con, V)
    except Exception:                                         # noqa: BLE001
        try:
            con.rollback()
        except sqlite3.Error:
            pass


def rpt_row_map(con):
    """{row key: the newest OPEN ask that names it}."""
    out = {}
    if not _rpt_table(con):
        return out
    for rid, keys, fr, to in con.execute("SELECT id, row_keys, day_from, day_to FROM marg_watch_report WHERE closed_at IS NULL ORDER BY id"):
        for k in str(keys or "").split(","):
            if k:
                out[k] = dict(id=rid, day_from=fr, day_to=to)
    return out


@_hand_write
def rpt_ask_row(con, who, rid):
    """He asks from a section A row: the sale days around that move, for Shavez."""
    rpt_ensure(con)
    V = hand_view(con)
    r = next((x for x in V["counted"] if int(x["id"]) == int(rid)), None)
    if r is None:
        return False, "This move is no longer open — the page was out of date. Reload it.", 409
    fr, to = _rpt_span_for([r])
    if con.execute("SELECT 1 FROM marg_watch_report WHERE closed_at IS NULL AND kind='SALE' AND day_from<=? AND day_to>=?", (fr, to)).fetchone():
        return False, "Already asked — the sale report %s to %s is on Shavez's page." % (dmon(fr), dmon(to)), 409
    new = _rpt_add(con, "row:hand:%d:%s" % (int(rid), _ts19(now_iso())), fr, to, "you, from the row %s %s" % (r["item"], _H().snum(r["shift"])),
                   ["hand:%d" % int(rid)], who)
    con.commit()
    if not new:
        return False, "Already asked.", 409
    return True, "Asked — on Shavez's page: the sale report %s to %s." % (dmon(fr), dmon(to)), 200


@_hand_write
def rpt_set_cluster(con, who, n):
    s = str(n if n is not None else "").strip()
    if not re.match(r"^\d{1,2}$", s) or not (0 <= int(s) <= 99):
        return False, "A whole number, 0 to 99 (0 or 1 = never by itself).", 400
    rpt_ensure(con)
    con.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES ('mwr.cluster', ?, 'S815 (D929): this many items or more rising on one "
                "closing with no record ask for those days sale report again -- his figure on the Marg watch')", (str(int(s)),))
    _audit(con, who, "marg_watch_report_cluster", "", dict(n=int(s)))
    con.commit()
    return True, "Saved: %s." % (("%d or more items" % int(s)) if int(s) >= 2 else "never by itself"), 200


def rpt_html(con):
    """The 'Reports asked for' strip on section A. Never raises."""
    try:
        rpt_ensure(con)
        rows = []
        if _rpt_table(con):
            cut = _ts19((now_ist() - dt.timedelta(days=RPT_SHOW_CLOSED_DAYS)).isoformat(sep=" "))
            rows = con.execute("SELECT id, day_from, day_to, why, asked_by, asked_at, closed_at, closed_how FROM marg_watch_report "
                               "WHERE closed_at IS NULL OR closed_at >= ? ORDER BY (closed_at IS NULL) DESC, id DESC", (cut,)).fetchall()
        n = rpt_cluster(con)
        h = ['<div class="closep" style="margin:0 0 12px;border-color:#b2ccff;background:#f8faff"><b>Reports asked for</b> '
             '<span class="note">— each closes itself when the file arrives; the rows are judged again</span>']
        if rows:
            h.append('<table class="btab" style="margin-top:8px"><tbody><tr class="hd"><th>Report</th><th>Dates</th><th>Why</th><th>Asked</th><th>State</th></tr>')
            for rid, fr, to, why, by, at, cl, how in rows:
                when = dmon(str(at)[:10]) + " " + str(at)[11:16]
                st = ('<span class="st ans">Arrived %s ✓</span>' % esc(dmon(str(cl)[:10]) + " " + str(cl)[11:16])) if cl else \
                     '<span class="st late">On Shavez\'s page</span>'
                h.append('<tr><td>Sale (Detail)</td><td>%s</td><td>%s</td><td>%s<br><span class="note">%s</span></td><td>%s</td></tr>'
                         % (esc(dmon(fr) if fr == to else "%s – %s" % (dmon(fr), dmon(to))), esc(why or ""),
                            "by itself" if by == "auto" else "you", esc(when), st))
            h.append("</tbody></table>")
        else:
            h.append('<p class="note" style="margin:6px 0 0">None asked yet.</p>')
        h.append('<div class="askrow" style="margin:8px 0 0"><label for="rcluster">Ask by itself when</label><input id="rcluster" type="text" '
                 'inputmode="numeric" maxlength="2" value="%d" style="width:50px" aria-label="Items rising together"><span>or more items rise on one '
                 'closing with no record.</span><button type="button" onclick="mwRCluster(this)">Save</button><span class="msg"></span></div></div>' % n)
        return "".join(h)
    except Exception as e:                                    # noqa: BLE001
        return '<p class="note">Reports asked for: not readable just now (%s).</p>' % esc(e.__class__.__name__)


def rpt_row_button(r):
    """One more button on an open section A row."""
    if (r.get("act") or {}).get("action") == "close":
        return ""
    if r.get("rpt"):
        return ('<p class="note" style="margin:8px 0 0">The sale report %s to %s is asked for — on Shavez\'s page until it arrives.</p>'
                % (esc(dmon(r["rpt"]["day_from"])), esc(dmon(r["rpt"]["day_to"]))))
    fr, to = _rpt_span_for([r])
    return ('<div class="askrow" style="margin:8px 0 0"><button type="button" data-h="%d" onclick="mwRAsk(this)">Ask for the sale report again — '
            '%s to %s</button><span class="note">goes to Shavez\'s page</span><span class="msg"></span></div>' % (int(r["id"]), esc(dmon(fr)), esc(dmon(to))))


# ---- Darpan's own page (Kal ka hisaab) -- read and answered there through these two
def ask_for_darpan(con):
    """The questions on Darpan's page: open, on his page, not answered. [dict(id, text, codes, answers, at)]."""
    if not _ask_tables(con):
        return []
    out = []
    for aid, text, codes, at in con.execute("SELECT id, text_hi, codes, asked_at FROM marg_watch_ask WHERE to_whom='darpan' AND staff_ref=? "
                                            "AND answered_at IS NULL ORDER BY id", (DARPAN_CARD,)).fetchall():
        cs = [c for c in str(codes or "").split(",") if c in ASK_ANS]
        out.append(dict(id=aid, text=text or "", codes=cs, answers=[dict(code=c, label=ASK_ANS[c]) for c in cs], at=str(at or "")[:16]))
    return out


def ask_answer_darpan(con, who, aid, code, line=""):
    """His one tap: (ok, message, http). Once only; only an answer offered on that question; no take-back. The caller's connection commits here.
    S448 (review S3): a busy database answers 503 with a Hindi line (rolled back), never a 500; every message is plain Hindi."""
    try:
        return _ask_answer_darpan(con, who, aid, code, line)
    except sqlite3.Error:
        try:
            con.rollback()
        except sqlite3.Error:
            pass
        return False, "Abhi system vyast hai -- ek minute baad phir dabaiye.", 503


def _ask_answer_darpan(con, who, aid, code, line=""):
    try:
        aid = int(aid)
    except (TypeError, ValueError):
        return False, "Yeh sawaal nahin mila -- page dobara kholiye.", 400
    if not _ask_tables(con):
        return False, "Yeh sawaal nahin mila -- page dobara kholiye.", 404
    r = con.execute("SELECT codes FROM marg_watch_ask WHERE id=? AND to_whom='darpan' AND staff_ref=? AND answered_at IS NULL", (aid, DARPAN_CARD)).fetchone()
    if r is None:
        gone = con.execute("SELECT 1 FROM marg_watch_ask WHERE id=? AND to_whom='darpan' AND staff_ref=? AND answered_at IS NULL", (aid, DARPAN_GONE)).fetchone()
        return False, ("Yeh sawaal Doctor sahab ne hata diya hai -- kuch karna nahin." if gone else "Is sawaal ka jawab pehle hi ho chuka hai."), 409
    if code not in ASK_ANS or code not in str(r[0] or "").split(","):
        return False, "Yeh jawab is sawaal mein nahin hai -- page dobara kholiye.", 400
    line = re.sub(r"[\s|]+", " ", str(line or "")).strip()[:300] or None
    n = con.execute("UPDATE marg_watch_ask SET answer_kind=?, answer_line=?, answered_by=?, answered_at=? WHERE id=? AND staff_ref=? AND answered_at IS NULL",
                    (code, line, who, _ts19(now_iso()), aid, DARPAN_CARD)).rowcount
    if n != 1:
        con.rollback()
        return False, "Is sawaal ka jawab pehle hi ho chuka hai.", 409
    _audit(con, who, "marg_watch_ask_answer", "ask:%d" % aid, dict(answer=code, line=line))
    con.commit()
    return True, "Jawab chala gaya.", 200


def _ask_open_on_card(con, keys):
    """S815 (and the S814 review's S3, made exact): a row is 'already asked' only while its question still stands on a staff page --
    Darpan's 'darpan:card', or Amir's job still open. A withdrawn question does not block a new one after a reopen."""
    if not keys or not _ask_tables(con):
        return False
    q = ",".join("?" * len(keys))
    for ref in [r[0] for r in con.execute("SELECT DISTINCT a.staff_ref FROM marg_watch_ask a JOIN marg_watch_ask_row r ON r.ask_id = a.id "
                                          "WHERE a.staff_ref IS NOT NULL AND a.answered_at IS NULL AND r.row_key IN (%s)" % q, keys)]:
        if ref == DARPAN_CARD:
            return True
        if str(ref).startswith("amir_job:"):
            try:
                jid = int(str(ref).split(":", 1)[1])
            except (ValueError, IndexError):
                continue
            if not _table(con, "amir_job") or con.execute("SELECT 1 FROM amir_job WHERE id=? AND done_at IS NULL", (jid,)).fetchone():
                return True
    return False



# ---- S815 wraps of three S814 functions (later definitions win at every call site) ----
_ask_withdraw_s814 = ask_withdraw


def ask_withdraw(con, known, still_open):                     # noqa: F811 -- S815: Darpan's question leaves his page the same way
    n = _ask_withdraw_s814(con, known, still_open)
    if not _ask_tables(con):
        return n
    m = 0
    for (aid,) in con.execute("SELECT id FROM marg_watch_ask WHERE answered_at IS NULL AND staff_ref=?", (DARPAN_CARD,)).fetchall():
        ks = [r[0] for r in con.execute("SELECT row_key FROM marg_watch_ask_row WHERE ask_id=?", (aid,))]
        if not ks or any(k not in known or k in still_open for k in ks):
            continue
        m += con.execute("UPDATE marg_watch_ask SET staff_ref=? WHERE id=? AND staff_ref=? AND answered_at IS NULL", (DARPAN_GONE, aid, DARPAN_CARD)).rowcount
    if m:
        con.commit()
    return n + m


_ask_state_s814 = ask_state


def ask_state(con):                                            # noqa: F811 -- S815: a withdrawn question is not shown as still asked
    S = _ask_state_s814(con)
    if not S or not _ask_tables(con):
        return S
    gone = {r[0] for r in con.execute("SELECT id FROM marg_watch_ask WHERE answered_at IS NULL AND staff_ref=?", (DARPAN_GONE,))}
    if _table(con, "amir_job"):
        for aid, ref in con.execute("SELECT id, staff_ref FROM marg_watch_ask WHERE answered_at IS NULL AND staff_ref LIKE 'amir_job:%'").fetchall():
            try:
                jid = int(str(ref).split(":", 1)[1])
            except (ValueError, IndexError):
                continue
            if con.execute("SELECT 1 FROM amir_job WHERE id=? AND done_how='withdrawn'", (jid,)).fetchone():
                gone.add(aid)
    return {k: v for k, v in S.items() if v["id"] not in gone}


# ====================================================================== his acts (the only writes besides the first-seen stamps)
def _audit(con, who, action, ref, detail):
    try:
        SR()._pa()._audit(con, who, action, str(ref), detail)
    except Exception:                                         # noqa: BLE001 -- the act row itself is the record
        pass


def _find(con, fk):
    if not re.match(r"^[0-9a-f]{16}$", str(fk or "")):
        return None
    return next((f for f in build(con, paper=True)["findings"] if f["fkey"] == fk), None)


def _write(fn):
    def run(con, *a):
        try:
            ensure(con)
            return fn(con, *a)
        except sqlite3.Error as e:
            try:
                con.rollback()
            except sqlite3.Error:
                pass
            return False, "Not saved — the database was busy (%s). Try again." % str(e)[:60], 503
    return run


@_write
def close(con, who, fk, decision, reason):
    """(ok, message, http). His decision on a row: closes it -- or, for Not OK, keeps it open and marked."""
    f = _find(con, fk)
    if f is None:
        return False, "This row is no longer on the list — the page was out of date. Reload it.", 409
    if f["status"] == "closed":
        return False, "This row is already closed. Reopen it first.", 409
    gone_sale = f["side"] == "sale" and f["kind"] == "gone"
    allowed = ("stands", "cancelled") if gone_sale else ("ok", "notok")
    if decision not in allowed:
        return False, "Pick one of the choices.", 400
    reason = re.sub(r"\s+", " ", str(reason or "")).strip()[:300]
    action = "notok" if decision == "notok" else "close"
    con.execute("INSERT INTO billwatch_act (fkey, action, decision, reason, by_user, at) VALUES (?,?,?,?,?,?)", (fk, action, decision, reason or None, who, now_iso()))
    _audit(con, who, "billwatch_" + action, fk, dict(decision=decision, reason=reason or None, bill=f["no"], sup=f["sup"], date=f["date"], kind=f["kind"]))
    con.commit()
    return True, "Saved.", 200


@_write
def reopen(con, who, fk):
    f = _find(con, fk)
    if f is None:
        return False, "This row is no longer on the list — the page was out of date. Reload it.", 409
    if f["status"] not in ("closed", "settled") and (f.get("act") or {}).get("action") != "notok":
        return False, "This row is open already.", 409
    con.execute("INSERT INTO billwatch_act (fkey, action, decision, reason, by_user, at) VALUES (?,?,?,?,?,?)", (fk, "reopen", None, None, who, now_iso()))
    _audit(con, who, "billwatch_reopen", fk, dict(bill=f["no"], sup=f["sup"], date=f["date"], was=f["status"]))
    con.commit()
    return True, "Reopened.", 200


@_write
def ok_lot(con, who, n_shown):
    """One OK for every bill open from before the page began -- except a removed sale bill, which keeps its own two choices. The count
    he saw must be the count now, or nothing is closed (the list moved under him)."""
    lot = [f for f in build(con, paper=True)["findings"]
           if f["before"] and f["status"] == "open" and not (f["side"] == "sale" and f["kind"] == "gone")]
    try:
        n_shown = int(n_shown)
    except (TypeError, ValueError):
        n_shown = -1
    if not lot:
        return False, "Nothing is waiting from before the page began.", 409
    if n_shown != len(lot):
        return False, "The list changed while the page was open (%d now). Reload it and look again." % len(lot), 409
    ts = now_iso()
    for f in lot:
        con.execute("INSERT INTO billwatch_act (fkey, action, decision, reason, by_user, at) VALUES (?,?,?,?,?,?)", (f["fkey"], "close", "lot", None, who, ts))
    _audit(con, who, "billwatch_ok_lot", "", dict(n=len(lot), fkeys=[f["fkey"] for f in lot]))
    con.commit()
    return True, "Closed %d." % len(lot), 200


@_write
def set_notice(con, who, on):
    """The phone notice on or off -- his tap on the page. Turned on, only what is FOUND from this moment is told."""
    ts = now_iso()
    con.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES ('billchange.on', ?, 'S803: the phone notice of a changed bill -- his switch on the Marg watch')",
                ("on" if on else "off",))
    if on:
        con.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES ('billchange.tell_from', ?, 'S803: the notice was turned on; nothing found before this is told')", (ts,))
    _audit(con, who, "billwatch_notice", "", dict(on=bool(on)))
    con.commit()
    return True, "The phone notice is %s." % ("on" if on else "off"), 200


# ====================================================================== S837_STOCK_REGISTER_ONE_ITEM (14-Nov-2026, Sanjeevni session 463)
#  The owner's "Mockup is good" of 20:28 IST on s463_stock_register_mock_v1, with his word: "keep it with myself, with a switch for Shavez to
#  turn it off or on for him. Start Shavez off, on for me, and I should have a flow from the portal in multiple ways."
#  (a) From a section A row, or from his own list page (PAGE/take), he asks for Marg's Stock Register for ONE item and its days.
#      The ask is HIS: on his list page, on the Sanjeevni Hub's Needs-you and its Go to (with a count). Shavez sees it on Aaj ki reports
#      only when his switch is ON (setting mwr.reg_shavez, OFF to start; a figure he changes on the list page and on the Marg watch).
#  (b) The register arrives through the door, read name-free (marg_ingest/marg_register.py: mi_register, mi_register_line); an open ask
#      whose item and days it covers closes itself.
#  (c) On the row the register is shown as a table; a voucher-type entry only Marg holds that equals the move takes the row out of the count
#      (Explained after all > 'An entry only in Marg's Stock Register'); a balance that moved with no entry stays counted, with Marg's proof.
#  Reads mi_register / mi_register_line; writes only marg_watch_report (one added column, item) and its one setting. Fail-soft everywhere.
REG_KIT = "S837_STOCK_REGISTER_ONE_ITEM"
REG_TAKE = PAGE + "/take"
REG_SHOW_DAYS = 14
REG_MAX_DAYS = 92
REG_TRADE = ("SALE", "SALE RETURN", "PURCHASE", "PURCHASE RETURN")      # the system holds these through its own reports
REG_WORDS = "An entry only in Marg's Stock Register"


def _reg_norm(s):
    return re.sub(r"\s+", " ", str(s or "").upper()).strip()


REG_CUT = 20                                                  # Marg's sale export cuts an item's name at 20 letters (seen in mi_sale_line)
_REG_KNOWN = []                                               # every item name the stock record knows, refreshed by _reg_all (F-1423 M3)


def _reg_same(a, b, known=None):
    """The same item: the exact name. A prefix only where one side is exactly Marg's 20-letter cut of the other AND no other item the stock
    record knows shares that cut (F-1423 M3: the first build matched any two names agreeing in their first 20 letters)."""
    a, b = _reg_norm(a), _reg_norm(b)
    if not a or not b:
        return False
    if a == b:
        return True
    short, long_ = (a, b) if len(a) < len(b) else (b, a)
    if len(short) != REG_CUT or not long_.startswith(short):
        return False
    names = {_reg_norm(n) for n in (known if known is not None else _REG_KNOWN)}
    return short not in names and len([n for n in names if n.startswith(short) and len(n) > REG_CUT]) == 1 and long_ in names


def reg_ensure(con):
    rpt_ensure(con)
    have = {r[1] for r in con.execute("PRAGMA table_info(marg_watch_report)")}
    if "item" not in have:
        con.execute("ALTER TABLE marg_watch_report ADD COLUMN item TEXT")
    con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES ('mwr.reg_shavez', 'off', 'S837: Marg''s Stock Register asks also "
                "shown on Shavez''s Aaj ki reports (on / off) -- OFF to start, the owner''s word of 14-Nov 20:28')")


_ensure_before_s837 = ensure


def ensure(con):                                              # noqa: F811 -- S837: + the item column and the switch
    _ensure_before_s837(con)
    reg_ensure(con)


def reg_shavez(con):
    return setting(con, "mwr.reg_shavez", "off").strip().lower() == "on"


def _reg_all(con):
    """Every register read at the door: [dict(md5, seq, item, per, date_from, date_to, ok, note, stored_at)], newest first. Read only."""
    global _REG_KNOWN
    if not _table(con, "mi_register"):
        return []
    _REG_KNOWN = _reg_names(con)
    cols = ("md5", "seq", "item", "per", "date_from", "date_to", "opening_u", "closing_u", "ok", "note", "stored_at", "n_jumps")
    return [dict(zip(cols, r)) for r in con.execute("SELECT %s FROM mi_register WHERE seq > 0 ORDER BY stored_at DESC, md5, seq" % ", ".join(cols))]


def _reg_lines(con, md5, seq):
    cols = ("n", "day", "bill_no", "kind", "batch", "qty_u", "value_p", "bal_u", "jump_u")
    return [dict(zip(cols, r)) for r in con.execute("SELECT %s FROM mi_register_line WHERE md5=? AND seq=? ORDER BY n" % ", ".join(cols),
                                                    (md5, seq))]


def reg_find(con, item, fr, to, regs=None, need_ok=False):
    """The newest register of this item whose days cover fr..to, with its lines; else None. need_ok: only one whose own Received / Issued
    footers agree with its rows (F-1423 M2) -- the only kind that may close an ask or settle a row."""
    for g in (regs if regs is not None else _reg_all(con)):
        if need_ok and int(g.get("ok") or 0) != 1:
            continue
        if _reg_same(g["item"], item) and str(g["date_from"]) <= fr and str(g["date_to"]) >= to:
            g = dict(g)
            g["lines"] = _reg_lines(con, g["md5"], g["seq"])
            return g
    return None


def _reg_rows(con, where="", args=()):
    if not _rpt_table(con):
        return []
    have = {r[1] for r in con.execute("PRAGMA table_info(marg_watch_report)")}
    if "item" not in have:
        return []
    cols = ("id", "item", "day_from", "day_to", "why", "row_keys", "asked_by", "asked_at", "closed_at", "closed_how")
    return [dict(zip(cols, r)) for r in con.execute("SELECT %s FROM marg_watch_report WHERE kind='REGISTER' %s ORDER BY id" % (", ".join(cols), where), args)]


def reg_open(con):
    """The open asks for a Stock Register, each with whether a register covering it is already in. [dict]."""
    regs = _reg_all(con)
    out = []
    for a in _reg_rows(con, "AND closed_at IS NULL"):
        g = reg_find(con, a["item"], a["day_from"], a["day_to"], regs, need_ok=True)
        a.update(arrived=bool(g), reg=g)
        out.append(a)
    return out


def reg_sync(con, commit=True):
    """Close every open ask a register now covers. -> the number closed."""
    n = 0
    for a in reg_open(con):
        if a["arrived"]:
            n += con.execute("UPDATE marg_watch_report SET closed_at=?, closed_how=? WHERE id=? AND closed_at IS NULL",
                             (_ts19(now_iso()), "arrived %s" % _ts19(a["reg"]["stored_at"]), a["id"])).rowcount
    if n and commit:
        con.commit()
    return n


def reg_for_shavez(con):
    """READ ONLY (Shavez's page): the open asks -- none at all while his switch is OFF."""
    try:
        if not reg_shavez(con):
            return []
        return [dict(id=a["id"], item=a["item"], day_from=a["day_from"], day_to=a["day_to"], arrived=a["arrived"]) for a in reg_open(con)]
    except Exception:                                         # noqa: BLE001
        return []


def _reg_span(r):
    return _day(r["day_from"], -1), str(r["day_to"])[:10]


def _reg_add(con, who, item, fr, to, why, keys):
    item = _reg_norm(item)
    for a in _reg_rows(con, "AND closed_at IS NULL"):
        if _reg_same(a["item"], item) and a["day_from"] <= fr and a["day_to"] >= to:
            return None, "Already asked — %s, %s to %s, is on your list." % (a["item"], dmon(a["day_from"]), dmon(a["day_to"]))
    ref = "reg:%s:%s:%s:%s" % (item[:40], fr, to, _ts19(now_iso()))
    cur = con.execute("INSERT INTO marg_watch_report (ref, kind, day_from, day_to, why, row_keys, asked_by, asked_at, item) VALUES (?,?,?,?,?,?,?,?,?)",
                      (ref, "REGISTER", fr, to, why, ",".join(keys), who, _ts19(now_iso()), item))
    _audit(con, who, "marg_watch_register", ref, dict(item=item, day_from=fr, day_to=to, rows=keys))
    return cur.lastrowid, ""


def _reg_where(con):
    return "on your list and on Shavez's page" if reg_shavez(con) else "on your list"


@_hand_write
def reg_ask_row(con, who, rid):
    """He asks from a section A row: that item, from the day before the move to its closing."""
    reg_ensure(con)
    V = hand_view(con)
    r = next((x for x in V["counted"] + V["closed"] + V["explained"] if int(x["id"]) == int(rid)), None)
    if r is None:
        return False, "This move is no longer on the page — reload it.", 409
    try:
        fr, to = _reg_span(r)
        dt.date.fromisoformat(fr), dt.date.fromisoformat(to)
    except (TypeError, ValueError, KeyError):
        return False, "This row's days cannot be read — reload the page.", 400
    if reg_find(con, r["item"], fr, to, need_ok=True):
        return False, "Marg's Stock Register for %s, %s to %s, is already in — it is shown in the row." % (r["item"], dmon(fr), dmon(to)), 409
    new, why = _reg_add(con, who, r["item"], fr, to, "you, from the row %s %s" % (r["item"], _H().snum(r["shift"])), ["hand:%d" % int(rid)])
    if not new:
        return False, why, 409
    con.commit()
    return True, "Asked — %s: Stock Register for %s, %s to %s." % (_reg_where(con), r["item"], dmon(fr), dmon(to)), 200


@_hand_write
def reg_ask_item(con, who, item, fr, to):
    """He asks from his list page, for any item and days."""
    reg_ensure(con)
    item = _reg_norm(item)
    if not item or len(item) > 60:
        return False, "The item's name, as Marg has it.", 400
    try:
        a, b = dt.date.fromisoformat(str(fr)[:10]), dt.date.fromisoformat(str(to)[:10])
    except ValueError:
        return False, "Both days, please (From and To).", 400
    if a > b:
        return False, "From must not be after To.", 400
    if b > now_ist().date():
        return False, "To cannot be a day still to come.", 400
    if (b - a).days >= REG_MAX_DAYS:
        return False, "At most %d days in one ask." % REG_MAX_DAYS, 400
    if reg_find(con, item, a.isoformat(), b.isoformat(), need_ok=True):
        return False, "Already in — %s, %s to %s, is below under Arrived." % (item, dmon(a.isoformat()), dmon(b.isoformat())), 409
    new, why = _reg_add(con, who, item, a.isoformat(), b.isoformat(), "you, from your list", [])
    if not new:
        return False, why, 409
    con.commit()
    return True, "Asked — %s." % _reg_where(con), 200


@_hand_write
def reg_set_shavez(con, who, on):
    reg_ensure(con)
    con.execute("UPDATE setting SET value=? WHERE key='mwr.reg_shavez'", ("on" if on else "off",))
    _audit(con, who, "marg_watch_register_shavez", "", dict(on=bool(on)))
    con.commit()
    return True, ("Shavez: ON — your asks also show on his Aaj ki reports." if on else "Shavez: OFF — the asks stay with you only."), 200


def reg_count(con):
    """The Hub's Go to badge: the open asks. -> (n, title)."""
    try:                                                      # READ ONLY (F-1423 S5): no DDL, no sync, no rollback here -- the tick closes them
        op = [a for a in reg_open(con) if not a["arrived"]]
        return len(op), "; ".join("%s %s–%s" % (a["item"], dmon(a["day_from"]), dmon(a["day_to"])) for a in op[:6])
    except Exception:                                         # noqa: BLE001
        return 0, ""


def reg_needs_lines(con):
    """The Sanjeevni Hub's Needs-you: one line while any ask is open -- his own while Shavez is OFF; with Shavez ON, only asks over a day old."""
    try:
        n_all, _t = reg_count(con)
        if not n_all:
            return []
        on = reg_shavez(con)
        cut = _ts19((now_ist() - dt.timedelta(days=1)).isoformat(sep=" "))
        op = [a for a in reg_open(con) if not a["arrived"] and (not on or _ts19(a["asked_at"]) <= cut)]
        if not op:
            return []
        names = ", ".join("%s (%s–%s)" % (a["item"], dmon(a["day_from"]), dmon(a["day_to"])) for a in op[:3]) + (" and %d more" % (len(op) - 3) if len(op) > 3 else "")
        who = "for you to take" if not on else "asked over a day ago, not in yet"
        return [dict(cls="warn", target="checks-marg", href=REG_TAKE,
                     text="Marg's Stock Register %s — %d item%s: %s" % (who, len(op), "" if len(op) == 1 else "s", names))]
    except Exception:                                         # noqa: BLE001
        return []


def _reg_q(u, per):
    """Units shown as Marg prints them: strips:loose when the pack has more than one, else a plain number."""
    if u is None:
        return ""
    u = int(u)
    if per and int(per) > 1:
        a, b = divmod(abs(u), int(per))
        return "%s%d:%d" % ("-" if u < 0 else "", a, b)
    return "%d" % u


def _reg_factor(g, r):
    """Units of the register per unit of the stock record: 1 or the pack, PROVEN from Marg's own balance at the move's later closing.
    None when the pack is more than one and the balance does not prove which (F-1423 M1: the first build guessed 1) -- then nothing settles."""
    per = int(g.get("per") or 1)
    if per <= 1:
        return 1
    bal = g.get("opening_u")
    for ln in g["lines"]:
        if str(ln["day"]) <= str(r["day_to"]):
            bal = ln["bal_u"]
    mt = r.get("marg_to")
    if bal is None or mt in (None, 0):
        return None
    hits = [f for f in (1, per) if abs(float(mt) * f - float(bal)) < 0.5]
    return hits[0] if len(hits) == 1 else None


def reg_verdict(con, r, regs=None):
    """What Marg's own register says about a section A move. None while no register covers it."""
    fr_, to_ = _day(r["day_from"], 1), str(r["day_to"])[:10]
    g = reg_find(con, r["item"], fr_, to_, regs, need_ok=True) or reg_find(con, r["item"], fr_, to_, regs)   # a sound one first (M2)
    if not g:
        return None
    lo, hi = str(r["day_from"])[:10], str(r["day_to"])[:10]
    win = [ln for ln in g["lines"] if lo < str(ln["day"]) <= hi]
    f = _reg_factor(g, r)
    if int(g.get("ok") or 0) != 1:                            # F-1423 M2: Marg's own totals disagree -- shown, settles nothing
        return dict(kind="unsure", note="Marg's own totals in this file do not add up (%s), so it settles nothing — ask for it again." % (g.get("note") or "footers"),
                    reg=g, lo=lo, hi=hi, factor=f)
    if f is None:                                             # F-1423 M1: the units cannot be matched -- shown, settles nothing
        return dict(kind="unsure", note="Marg's own Stock Register is below, but its units could not be matched to the stock record's "
                    "(pack %s), so it settles nothing." % (g.get("pack") or g.get("per")), reg=g, lo=lo, hi=hi, factor=None)
    want = float(r.get("shift") or 0) * f
    other = [ln for ln in win if _reg_norm(ln["kind"]) not in REG_TRADE]
    ov = sum(int(ln["qty_u"]) for ln in other)
    jv = sum(int(ln["jump_u"]) for ln in win)
    per = g.get("per") or 1
    if other and abs(ov - want) < 0.5:
        kind = "marg_only"
        note = "Marg's own Stock Register holds %s — an entry our system never received." % "; ".join(
            "%s %s (%s, %s)" % (ln["kind"], ln["bill_no"] or "with no number", dmon(ln["day"]), ("+" if int(ln["qty_u"]) > 0 else "") + _reg_q(ln["qty_u"], per))
            for ln in other)
    elif jv and abs(jv - want) < 0.5:
        kind = "jump"
        note = "Marg's own Stock Register has no entry for this: its balance moved by %s between %s and %s with nothing behind it." % (
            ("+" if jv > 0 else "") + _reg_q(jv, per), dmon(lo), dmon(hi))
    elif not win and not jv:
        kind = "quiet"
        note = "Marg's own Stock Register shows no movement between %s and %s." % (dmon(lo), dmon(hi))
    else:
        kind = "mixed"
        note = "Marg's own Stock Register for these days is below; no one entry in it accounts for the move."
    return dict(kind=kind, note=note, reg=g, lo=lo, hi=hi, factor=f)


def reg_table(V):
    """The register in the row: date, entry, in, out, balance -- the move's days marked."""
    g, lo, hi = V["reg"], V["lo"], V["hi"]
    per = g.get("per") or 1
    fr = _day(lo, -1)
    lines = [ln for ln in g["lines"] if fr <= str(ln["day"]) <= hi]
    h = ['<div class="closep" style="border:2px solid #f0b400;background:#fffdf3"><b>Marg\'s Stock Register — %s — %s to %s</b> '
         '<span class="note">(read %s; no patient name is kept)</span>' % (esc(g["item"]), esc(dmon(g["date_from"])), esc(dmon(g["date_to"])),
                                                                         esc(dmon(str(g["stored_at"])[:10]) + " " + _ts19(g["stored_at"])[11:16]))]
    h.append('<table class="btab" style="margin-top:6px;min-width:0"><tbody><tr class="hd"><th>Date</th><th>Entry</th><th class="n">In</th>'
             '<th class="n">Out</th><th class="n">Balance</th></tr>')
    shown = lines[-60:]
    if len(lines) > len(shown):
        h.append('<tr><td colspan="5" class="note">… %d earlier entries of these days not shown</td></tr>' % (len(lines) - len(shown)))
    if not shown:
        h.append('<tr><td colspan="5" class="note">No entry in these days.</td></tr>')
    for ln in shown:
        q = int(ln["qty_u"])
        hit = (lo < str(ln["day"]) <= hi) and (int(ln["jump_u"]) or _reg_norm(ln["kind"]) not in REG_TRADE)
        jump = ('<br><span class="note" style="color:#a3231b">the balance moved %s more than this entry</span>'
                % esc(("+" if int(ln["jump_u"]) > 0 else "") + _reg_q(ln["jump_u"], per))) if int(ln["jump_u"]) else ""
        h.append('<tr%s><td>%s</td><td>%s %s%s</td><td class="n">%s</td><td class="n">%s</td><td class="n">%s</td></tr>'
                 % (' style="background:#fff4d6;font-weight:600"' if hit else "", esc(dmon(ln["day"])), esc(ln["kind"]), esc(ln["bill_no"]), jump,
                    esc(_reg_q(q, per)) if q > 0 else "", esc(_reg_q(-q, per)) if q < 0 else "", esc(_reg_q(ln["bal_u"], per))))
    h.append("</tbody></table>")
    good = V["kind"] in ("marg_only",)
    h.append('<p style="margin:8px 0 0;padding:8px 10px;border-left:4px solid %s;background:%s">%s</p></div>'
             % ("#0b6b3a" if good else "#a3231b", "#f3fbf5" if good else "#fef6f5", esc(V["note"])))
    return "".join(h)


_hand_view_before_s837 = hand_view


def hand_view(con):                                           # noqa: F811 -- S837: the register's word on each row; an entry only Marg holds explains it
    V = _hand_view_before_s837(con)
    try:
        regs = _reg_all(con)
        asks = {}
        for a in _reg_rows(con, "AND closed_at IS NULL"):
            for k in str(a.get("row_keys") or "").split(","):
                if k:
                    asks[k] = a
        keep = []
        for r in V["counted"]:
            r["reg_ask"] = asks.get("hand:%d" % int(r["id"]))
            r["reg"] = reg_verdict(con, r, regs) if regs else None
            if r["reg"] and r["reg"]["kind"] == "marg_only":
                r["rec_kind"], r["rec_ref"], r["rec_note"] = "marg_only", "", r["reg"]["note"]
                V["explained"].append(r)
            else:
                keep.append(r)
        if len(keep) != len(V["counted"]):                    # a question on a row the register explained leaves the staff card (S446 review S6)
            try:
                ask_withdraw(con, {"hand:%d" % int(r["id"]) for r in V["counted"]}, {"hand:%d" % int(r["id"]) for r in keep})
            except Exception:                                 # noqa: BLE001
                try:
                    con.rollback()
                except sqlite3.Error:
                    pass
        V["counted"] = keep
        for r in V["closed"]:
            r["reg_ask"] = asks.get("hand:%d" % int(r["id"]))
            r["reg"] = reg_verdict(con, r, regs) if regs else None
        for r in V["counted"]:
            r["peers"] = [p for p in V["counted"] if p["day_to"] == r["day_to"] and p["id"] != r["id"]]
        H = _H()
        if "marg_only" not in H.REC_WORDS:
            H.REC_WORDS["marg_only"] = REG_WORDS
    except Exception:                                         # noqa: BLE001 -- the page as it was
        pass
    return V


_hand_status_before_s837 = _hand_status


def _hand_status(r):                                          # noqa: F811 -- S837
    act = r.get("act") or {}
    if not r.get("ask") and not r.get("rpt") and act.get("action") not in ("close", "notok"):
        if r.get("reg") and r["reg"]["kind"] == "jump":
            return '<span class="st late">No entry in Marg either</span>'
        if r.get("reg_ask"):
            return '<span class="st late">Register asked</span>'
    return _hand_status_before_s837(r)


_rpt_row_button_before_s837 = rpt_row_button


def rpt_row_button(r):                                        # noqa: F811 -- S837: + Marg's Stock Register, asked or shown
    h = _rpt_row_button_before_s837(r)
    try:
        if r.get("reg"):
            return h + reg_table(r["reg"])
        if (r.get("act") or {}).get("action") == "close":
            return h
        fr, to = _reg_span(r)
        if r.get("reg_ask"):
            a = r["reg_ask"]
            return h + ('<p class="note" style="margin:8px 0 0">Marg\'s Stock Register for this item, %s to %s, is asked for — '
                        '<a href="%s">on your list</a> until it arrives.</p>' % (esc(dmon(a["day_from"])), esc(dmon(a["day_to"])), REG_TAKE))
        return h + ('<div class="askrow" style="margin:8px 0 0"><button type="button" data-h="%d" onclick="mwRegAsk(this)">Ask Marg\'s Stock Register — '
                    '%s, %s to %s</button><span class="note">%s</span><span class="msg"></span></div>'
                    % (int(r["id"]), esc(r["item"]), esc(dmon(fr)), esc(dmon(to)), "comes to your list" if not _REG_SH else
                       "comes to your list and Shavez's page"))
    except Exception:                                         # noqa: BLE001
        return h


_rpt_open_before_s837 = rpt_open


def rpt_open(con):                                            # noqa: F811 -- S837: the sale asks only (Shavez's sale card, their closing)
    if not _rpt_table(con):
        return []
    return [r for r in _rpt_open_before_s837(con) if r.get("kind", "SALE") == "SALE"]


def rpt_row_map(con):                                         # noqa: F811 -- S837: the sale asks only (a register ask has its own map)
    out = {}
    if not _rpt_table(con):
        return out
    for rid, keys, fr, to in con.execute("SELECT id, row_keys, day_from, day_to FROM marg_watch_report WHERE closed_at IS NULL AND kind='SALE' ORDER BY id"):
        for k in str(keys or "").split(","):
            if k:
                out[k] = dict(id=rid, day_from=fr, day_to=to)
    return out


_rpt_tick_before_s837 = rpt_tick


def rpt_tick(con, V=None):                                    # noqa: F811 -- S837: + close the register asks a register now covers
    _rpt_tick_before_s837(con, V)
    try:
        reg_ensure(con)
        con.commit()
        reg_sync(con)
    except Exception:                                         # noqa: BLE001
        try:
            con.rollback()
        except sqlite3.Error:
            pass


_rpt_html_before_s837 = rpt_html


def rpt_html(con):                                            # noqa: F811 -- S837: the strip names each kind; the register asks; Shavez's switch
    try:
        reg_ensure(con)
        cut = _ts19((now_ist() - dt.timedelta(days=RPT_SHOW_CLOSED_DAYS)).isoformat(sep=" "))
        rows = con.execute("SELECT id, kind, item, day_from, day_to, why, asked_by, asked_at, closed_at FROM marg_watch_report "
                           "WHERE closed_at IS NULL OR closed_at >= ? ORDER BY (closed_at IS NULL) DESC, id DESC", (cut,)).fetchall()
        on = reg_shavez(con)
        n = rpt_cluster(con)
        h = ['<div class="closep" style="margin:0 0 12px;border-color:#b2ccff;background:#f8faff"><b>Reports asked for</b> '
             '<span class="note">— each closes itself when the file arrives; the rows are judged again · <a href="%s">Your list of reports to take ›</a></span>' % REG_TAKE]
        if rows:
            h.append('<table class="btab" style="margin-top:8px"><tbody><tr class="hd"><th>Report</th><th>Dates</th><th>Why</th><th>Asked</th><th>State</th></tr>')
            for rid, kind, item, fr, to, why, by, at, cl in rows:
                when = dmon(str(at)[:10]) + " " + str(at)[11:16]
                days = dmon(fr) if fr == to else "%s – %s" % (dmon(fr), dmon(to))
                if kind == "REGISTER":
                    rep, days = "Stock Register", "%s<br><span class=\"note\">%s</span>" % (esc(item or ""), esc(days))
                    st = ('<span class="st ans">Arrived %s ✓</span>' % esc(dmon(str(cl)[:10]) + " " + str(cl)[11:16])) if cl else \
                         ('<span class="st late">On your list%s</span>' % (" and Shavez's page" if on else ""))
                else:
                    rep, days = "Sale (Detail)", esc(days)
                    st = ('<span class="st ans">Arrived %s ✓</span>' % esc(dmon(str(cl)[:10]) + " " + str(cl)[11:16])) if cl else \
                         '<span class="st late">On Shavez\'s page</span>'
                h.append('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s<br><span class="note">%s</span></td><td>%s</td></tr>'
                         % (rep, days, esc(why or ""), "by itself" if by == "auto" else "you", esc(when), st))
            h.append("</tbody></table>")
        else:
            h.append('<p class="note" style="margin:6px 0 0">None asked yet.</p>')
        h.append('<div class="askrow" style="margin:8px 0 0"><label for="rcluster">Ask by itself when</label><input id="rcluster" type="text" '
                 'inputmode="numeric" maxlength="2" value="%d" style="width:50px" aria-label="Items rising together"><span>or more items rise on one '
                 'closing with no record.</span><button type="button" onclick="mwRCluster(this)">Save</button><span class="msg"></span></div>' % n)
        h.append(reg_switch_html(con))
        h.append("</div>")
        return "".join(h)
    except Exception:                                         # noqa: BLE001
        return _rpt_html_before_s837(con)


def reg_switch_html(con):
    on = reg_shavez(con)
    return ('<div class="askrow" style="margin:8px 0 0"><span><b>Stock Register asks — Shavez:</b> %s</span>'
            '<button type="button" data-on="%d" onclick="mwRegShavez(this)">%s</button><span class="msg"></span>'
            '<span class="note">%s</span></div>'
            % ("ON — they also show on his Aaj ki reports" if on else "OFF — they stay with you only",
               0 if on else 1, "Turn Shavez off" if on else "Turn Shavez on",
               "" if on else "Turn him on once Ram Singh has added Stock Register to his REPORT login in Marg."))


REG_JS = r"""
function mwRegAsk(b){mwPost('/api/register/ask',{row:parseInt(b.getAttribute('data-h'),10)},b.parentNode.querySelector('.msg'));}
function mwRegShavez(b){mwPost('/api/register/shavez',{on:b.getAttribute('data-on')==='1'},b.parentNode.querySelector('.msg'));}
"""

_page_html_before_s837 = page_html


def page_html(con):                                           # noqa: F811 -- S837: the two buttons' script
    p = _page_html_before_s837(con)
    if p.count("</body></html>") == 1:
        return p.replace("</body></html>", "<script>%s</script></body></html>" % REG_JS)
    return p


def reg_page_html(con):
    """His list: the Stock Registers to take, how, the switch for Shavez, ask for any item, and what has arrived."""
    reg_ensure(con)
    con.commit()
    reg_sync(con)
    op = [a for a in reg_open(con) if not a["arrived"]]
    cut = _ts19((now_ist() - dt.timedelta(days=REG_SHOW_DAYS)).isoformat(sep=" "))
    done = _reg_rows(con, "AND closed_at IS NOT NULL AND closed_at >= ?", (cut,))
    h = ['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
         '<title>Marg reports to take</title><style>%s</style></head><body><div class="wrap">' % CSS]
    h.append('<a class="back" href="/finance/approvals">← Sanjeevni Hub</a> <a class="back" href="%s">Marg watch</a>' % PAGE)
    h.append('<h1>Marg reports for you to take</h1><p class="sub">Marg\'s <b>Stock Register</b> for one item lists every entry Marg holds for it — '
             'sale, purchase, issue, receive, return — with the running balance. Take it from your own Marg login; the file comes here by itself '
             'and the Marg watch reads it (no patient name is kept).</p>')
    h.append('<div class="card"><h2>To take <small>%d</small></h2>' % len(op))
    if op:
        h.append('<table class="btab" style="min-width:0"><tbody><tr class="hd"><th>Item</th><th>From</th><th>To</th><th>Why</th><th>Asked</th></tr>')
        for a in op:
            h.append('<tr><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'
                     % (esc(a["item"]), esc(dmon(a["day_from"], True)), esc(dmon(a["day_to"], True)), esc(a["why"] or ""),
                        esc(dmon(str(a["asked_at"])[:10]) + " " + str(a["asked_at"])[11:16])))
        h.append('</tbody></table><p class="note" style="margin:10px 0 0"><b>In Marg:</b> the Stock Register for the item · store <b>WHOLE</b> · '
                 'From and To as above · view it · <b>Save</b> (F3) as text, as you save the other reports. The line leaves this list by itself '
                 'when the file has been read.</p>')
    else:
        h.append('<p class="lead" style="margin:0">Nothing to take.</p>')
    h.append(reg_switch_html(con) + "</div>")
    h.append('<div class="card"><h2>Ask for an item</h2><div class="askrow"><input id="ritem" list="ritems" type="text" maxlength="60" '
             'placeholder="Item, as Marg names it" style="min-width:260px" aria-label="Item"><label>From <input id="rfr" type="date"></label>'
             '<label>To <input id="rto" type="date"></label><button type="button" class="pri" onclick="regAskItem(this)">Ask</button>'
             '<span class="msg"></span></div><datalist id="ritems">%s</datalist></div>' % "".join(
                 '<option value="%s">' % esc(n) for n in _reg_names(con)))
    h.append('<div class="card"><h2>Arrived <small>last %d days</small></h2>' % REG_SHOW_DAYS)
    shown = 0
    regs = _reg_all(con)
    for a in reversed(done):
        g = reg_find(con, a["item"], a["day_from"], a["day_to"], regs, need_ok=True)
        if not g:
            continue
        shown += 1
        V = dict(kind="shown", note="%d entr%s; %s" % (len(g["lines"]), "y" if len(g["lines"]) == 1 else "ies",
                                                       ("%d balance step%s with no entry behind it" % (g["n_jumps"], "" if g["n_jumps"] == 1 else "s"))
                                                       if g.get("n_jumps") else "every balance step has its entry"),
                 reg=g, lo=_day(a["day_from"], -1), hi=a["day_to"])
        h.append(reg_table(V))
    if not shown:
        h.append('<p class="lead" style="margin:0">None in the last %d days.</p>' % REG_SHOW_DAYS)
    h.append("</div>")
    h.append('<script>var MW=%s;function mwPost(path,data,m){if(m)m.textContent="Saving…";fetch(MW+path,{method:"POST",credentials:"same-origin",'
             'headers:{"Content-Type":"application/json"},body:JSON.stringify(data)}).then(function(r){return r.json();}).then(function(j){'
             'if(!j.ok){if(m)m.textContent=j.message||"Not saved.";return;}location.reload();}).catch(function(){if(m)m.textContent='
             '"Not saved — the network did not answer. Try again.";});}%s'
             'function regAskItem(b){var r=b.parentNode;mwPost("/api/register/ask",{item:r.querySelector("#ritem").value,'
             'from:r.querySelector("#rfr").value,to:r.querySelector("#rto").value},r.querySelector(".msg"));}</script>' % (json.dumps(PAGE), REG_JS))
    h.append("</div></body></html>")
    return "".join(h)


def _reg_names(con):
    """The item names for his ask box: the stock record's items, else the moves' items. Never raises."""
    try:
        sp = sqlite3.connect("file:%s?mode=ro" % _H().SPINE_DB, uri=True, timeout=10)
        try:
            return [str(r[0]) for r in sp.execute("SELECT DISTINCT name FROM sp_item WHERE COALESCE(name,'') <> '' ORDER BY name LIMIT 20000")]
        finally:
            sp.close()
    except Exception:                                         # noqa: BLE001
        try:
            return [str(r[0]) for r in con.execute("SELECT DISTINCT item FROM marg_hand_change ORDER BY item")]
        except sqlite3.Error:
            return []


_mount_before_s837 = _mount


def _mount():                                                 # noqa: F811 -- S837: his list page and its three doors
    from flask import jsonify, request                       # noqa: PLC0415
    bp = _mount_before_s837()

    def _doc():
        return _require("checker")

    @bp.route(REG_TAKE)
    def s837_take():
        u, err = _doc()
        if err:
            return err
        return reg_page_html(_db()), 200, {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store"}

    @bp.route(PAGE + "/api/register/ask", methods=["POST"])
    def s837_ask():
        u, err = _doc()
        if err:
            return err
        con, b = _db(), (request.get_json(silent=True) or {})
        who = str(u.get("user") or "owner")
        if b.get("row") is not None:
            try:
                rid = int(b.get("row"))
            except (TypeError, ValueError):
                return jsonify(ok=False, message="Which row?"), 400
            ok, msg, code = reg_ask_row(con, who, rid)
        else:
            ok, msg, code = reg_ask_item(con, who, str(b.get("item") or ""), str(b.get("from") or ""), str(b.get("to") or ""))
        return jsonify(ok=ok, message=msg), code

    @bp.route(PAGE + "/api/register/shavez", methods=["POST"])
    def s837_shavez():
        u, err = _doc()
        if err:
            return err
        b = request.get_json(silent=True) or {}
        if not isinstance(b.get("on"), bool):
            return jsonify(ok=False, message="On or off?"), 400
        ok, msg, code = reg_set_shavez(_db(), str(u.get("user") or "owner"), b["on"])
        return jsonify(ok=ok, message=msg), code

    @bp.route(PAGE + "/api/register/count")
    def s837_count():
        u, err = _doc()
        if err:
            return err
        n, title = reg_count(_db())
        return jsonify(ok=True, n=n, title=title)

    return bp


_hand_html_before_s837 = _hand_html


def _hand_html(con):                                          # noqa: F811 -- S837: the row button knows where an ask goes
    global _REG_SH
    try:
        _REG_SH = reg_shavez(con)
    except Exception:                                         # noqa: BLE001
        _REG_SH = False
    return _hand_html_before_s837(con)


_REG_SH = False
# ---- S837 end ------------------------------------------------------------------------------------------------------------------------------

# ====================================================================== the command line
def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) < 2 or argv[1] not in ("--fill", "--show"):
        print(__doc__)
        return 2
    ro = argv[1] == "--show"
    con = sqlite3.connect(("file:%s?mode=ro" % argv[0]) if ro else argv[0], uri=ro, timeout=30)
    con.row_factory = sqlite3.Row
    try:
        if not ro:
            n, tot = refresh(con, fill=True)
            print("FILL S803: %d finding(s) noted as 'before this page' (%d in all); the page began %s" % (n, tot, setting(con, "billchange.since", "?")))
        B = build(con, paper=True)
        fs = B["findings"]
        kinds = {}
        for f in fs:
            kinds[f["kind"]] = kinds.get(f["kind"], 0) + 1
        print("SHOW S803: counted %d (%s) · settled by the paper %d · no paper %d · for the record %d · part lists set aside %d · paper side %s"
              % (len(fs), ", ".join("%s %d" % kv for kv in sorted(kinds.items())) or "none", sum(1 for f in fs if f["status"] == "settled"),
                 sum(1 for f in fs if (f.get("paper") or {}).get("state") == "no_paper"), len(B["record"]), len(B["parts"]),
                 "read" if B["paper_ok"] else "NOT read (%s)" % B["paper_why"]))
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
