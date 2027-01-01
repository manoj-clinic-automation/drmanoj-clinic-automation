#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sanjeevni_revenue.py -- S1720_SANJ_REVENUE (Sanjeevni, session 817, 29-Dec-2026; D1747, his FINAL 18:50 on mock-up v1.4 4wCLxU2sqXiASJrgvGVxy3).
SANJEEVNI'S REVENUE, from 1-Apr-2026, in NK Pathology's and the clinic's shape; his login only (the medical unit's checker, manoj).

  /finance/sanjeevni/revenue              My revenue of a month: counter sales -> net sale -> profit from sales -> profit of the month
  /finance/sanjeevni/revenue/year         the financial year, a line a month (+ year.xlsx)
  /finance/sanjeevni/revenue/work         the month's work, day by day, and the month's loss lines (+ work.xlsx)
  /finance/sanjeevni/revenue/expenses     the store's expenses by his heads; + Add an expense (two taps, no dialog)
  /finance/sanjeevni/revenue/settings     what the figures are and what runs by itself (read-only)
  /finance/sanjeevni/revenue/api/month    the month as data (?m=YYYY-MM) -- the parent's console month view and combined revenue page read this
  /finance/sanjeevni/revenue/api/healthz  the kit and the newest figuring

THE RULES (D1744, D1747, his words 17:30-18:50 29-Dec):
  counter sales   = sale_item.amount_p of the medical unit's bills (Marg, after discount); returns = its CN rows
  home / procedure medicines = day_noncash_bill (open) -- a PASS-THROUGH: off the counter sales and their lines off the cost of sold
  expired stock and losses at purchase price = the Stock watch's standing gaps + an Expiry-watch batch on the day it is destroyed ('nasht')
                    + a stock count's write-off spread over the months since the count before it, by counter sales
  net sale        = counter sales - returns - home - procedure - losses
  cost of sold    = every counter-sold line's units x its item's purchase price per unit (one price per purchase bill line =
                    net amount / ((qty + free) x pack), the bill on or before the sale else the nearest later; a name Marg cut at
                    20 letters by its first letters; no bill at all -> the shop's average share, marked estimated) - the returns' cost
  profit from sales = net sale - cost of sold;  profit of the month = profit from sales - the store's expenses
A month that has ended is frozen the night after the first sale of a later month is in: only then has Marg's report of its last day, which comes the next
morning, been counted (F-2567: December was frozen at 02:50 on 1-Jan without 31-Dec).  The months not frozen are re-figured each night (02:50 IST).
Expenses are read live (an expense typed late for an ended month still counts there). No patient field is read or shown.
S1735 (session 825, his word 09:29 30-Dec): GST is worked out from the month's sales less returns at the composition rate (0.5 % + 0.5 %, the
base and the settings gst_draft.py's CMP-08 draft uses) until a real challan is typed in for that month; stationery and carry bags together
are kept at 5,500 a month.
S1737 (his word 09:41 30-Dec, "april to november, backfill with same"): the yearly fees of Marg, the accountant and the CA count from April at
the same monthly share as the first yearly payment typed; no payment is made up, and a real one typed for those months takes its place."""
import bisect
import collections
import datetime as dt
import html
import io
import json
import os
import re
import sqlite3
import sys

KIT = "S1720_SANJ_REVENUE"
VERSION = "1.2 S1737"
BASE = "/finance/sanjeevni/revenue"
START = "2026-04"
HERE = os.path.dirname(os.path.abspath(__file__))
PAPERS = os.path.join(HERE, "sanj_expense_papers")
STALE_H = 36
MON = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
FULL = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
WD = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
PASS_HEADS = ("home_medicine", "procedure_medicine")
PAID_FROM = (("drawer", "the drawer"), ("bank", "the bank"), ("pocket", "your pocket"))
# his heads, 18:33-18:47 29-Dec, in his order: key, name, where the figure comes from, when, counted in the month's total
HEADS = (
    ("salaries", "Salaries", "Darpan 20,000 · Amir 2,500 a month (your word); Darpan's perks typed in on the month they are given", "every month, by itself", 1),
    ("marg", "Marg ERP licence", "the annual renewal, typed in its box, spread over its months", "annual, spread", 1),
    ("licences", "Licences & renewals", "drug licence, shop registration, fire — each typed in, spread over its term", "annual, spread", 1),
    ("gst", "GST paid", "the composition levy (CMP-08) each quarter, spread over the quarter", "quarterly, spread", 1),
    ("accountant", "Accountant (GST filing)", "the fee typed in its box", "monthly", 1),
    ("ca", "Chartered accountant", "the year's fee typed in its box when paid, spread over the year", "annual, spread", 1),
    ("stationery", "Stationery", "bill books, printer paper, ribbons", "from bills", 1),
    ("bags", "Carry bags", "the dealer's bill", "from bills", 1),
    ("consumables", "Consumables", "cleaning, tape, pens — bills or the drawer", "from bills", 1),
    ("equipment", "Equipment upkeep", "the Sanjeevni PC (the medical PC), UPS, printer, reception mobile — repairs, batteries, recharges", "typed in its box", 1),
    ("misc", "Miscellaneous", "anything with no head", "typed in its box", 1),
    ("equipment_new", "Equipment bought", "a NEW computer, UPS or printer — shown apart, never a month's expense", "shown apart", 0),
)
SALARIES = (("Darpan", 2000000), ("Amir", 250000))          # his word 18:39 29-Dec (paise a month, from April 2026)
FLAT_P = 550000                                              # his word 09:29 30-Dec: stationery + carry bags together, a month
FLAT_KEYS = ("stationery", "bags")
BACK_KEYS = ("marg", "accountant", "ca")                     # S1737: yearly fees carried back to April at the same monthly share
# S1735: the words of the heads that work themselves out (the table's own rows are left as they were seeded)
WORDS = {
    "gst": ("GST paid", "%g %% of the month's sales after returns, worked out by itself; a real challan typed in takes its place", "every month, by itself"),
    "stationery": ("Stationery & carry bags", "kept at ₹ 5,500 a month for the two together (your word)", "every month, by itself"),
}
UTILITY_HEADS = (("electricity", "Electricity"), ("rent", "Rent"), ("internet", "Internet"), ("phone", "Phone"))
DDL = (
    "CREATE TABLE IF NOT EXISTS sanj_rev_month (ym TEXT PRIMARY KEY, state TEXT NOT NULL, figured_at TEXT NOT NULL, frozen_at TEXT, kit TEXT, "
    "upto TEXT, share REAL, counter_sales_p INTEGER, returns_p INTEGER, home_p INTEGER, proc_p INTEGER, losses_p INTEGER, net_sale_p INTEGER, "
    "cost_sold_p INTEGER, profit_sales_p INTEGER, bills INTEGER, days INTEGER, data TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS sanj_rev_line (id INTEGER PRIMARY KEY AUTOINCREMENT, ym TEXT NOT NULL, state TEXT NOT NULL, line_id INTEGER, "
    "sale_date TEXT, bill_no TEXT, is_return INTEGER, pass INTEGER, item TEXT, units REAL, value_p REAL, cost_p REAL, how TEXT, src_bill TEXT, "
    "estimated INTEGER)",
    "CREATE INDEX IF NOT EXISTS sanj_rev_line_ym ON sanj_rev_line(ym, state)",
    "CREATE TABLE IF NOT EXISTS sanj_expense_head (key TEXT PRIMARY KEY, name TEXT NOT NULL, seq INTEGER NOT NULL, src TEXT, how TEXT, "
    "in_total INTEGER NOT NULL DEFAULT 1, active INTEGER NOT NULL DEFAULT 1, added_at TEXT, added_by TEXT)",
    "CREATE TABLE IF NOT EXISTS sanj_expense (id INTEGER PRIMARY KEY AUTOINCREMENT, head TEXT NOT NULL, amount_p INTEGER NOT NULL, on_date TEXT NOT NULL, "
    "covers_from TEXT NOT NULL, covers_to TEXT NOT NULL, paid_from TEXT, paper_path TEXT, note TEXT, by_user TEXT, at TEXT NOT NULL, "
    "void_at TEXT, void_by TEXT)",
    "CREATE TABLE IF NOT EXISTS sanj_rev_setting (key TEXT PRIMARY KEY, value TEXT, at TEXT, by_user TEXT)",
)
_db = _require = None


# ---------------------------------------------------------------- small helpers
def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def now_ist():
    return dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)


def today():
    return now_ist().date()


def stamp():
    return now_ist().strftime("%Y-%m-%d %H:%M:%S")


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


def pct(a, b):
    return ("%.1f %%" % (100.0 * a / b)) if b else "—"


def mname(m):
    return "%s %s" % (FULL[int(m[5:7]) - 1], m[:4])


def step(m, k):
    y, mo = int(m[:4]), int(m[5:7]) - 1 + k
    y += mo // 12
    return "%04d-%02d" % (y, mo % 12 + 1)


def months_between(a, b):
    out, m = [], a
    while m <= b:
        out.append(m)
        m = step(m, 1)
    return out


def mdays(m):
    d0 = dt.date(int(m[:4]), int(m[5:7]), 1)
    d1 = dt.date(int(step(m, 1)[:4]), int(step(m, 1)[5:7]), 1)
    return [d0 + dt.timedelta(days=i) for i in range((d1 - d0).days)]


def cur_month():
    return today().isoformat()[:7]


def fy_of(m):
    y = int(m[:4])
    return y if int(m[5:7]) >= 4 else y - 1


def norm(s):
    return re.sub(r"[^A-Z0-9]", "", (s or "").upper())


def packn(p):
    m = re.findall(r"\d+", p or "")
    return int(m[-1]) if m else 1


def qty(qr):
    qr = str(qr or "0")
    try:
        if ":" in qr:
            s, l = qr.split(":", 1)
            return float(s or 0), float(l or 0)
        return float(qr), 0.0
    except ValueError:
        return 0.0, 0.0


def has(con, t):
    return con.execute("SELECT 1 FROM sqlite_master WHERE name=?", (t,)).fetchone() is not None


def ensure(con):
    for q in DDL:
        con.execute(q)
    n = con.execute("SELECT COUNT(*) FROM sanj_expense_head").fetchone()[0]
    if not n:
        for i, (k, nm, src, how, tot) in enumerate(HEADS):
            con.execute("INSERT OR IGNORE INTO sanj_expense_head (key, name, seq, src, how, in_total, active, added_at, added_by) VALUES (?,?,?,?,?,?,1,?,?)",
                        (k, nm, (i + 1) * 10, src, how, tot, stamp(), KIT))
    con.commit()


def setting(con, k, default=None):
    if not has(con, "sanj_rev_setting"):
        return default
    r = con.execute("SELECT value FROM sanj_rev_setting WHERE key=?", (k,)).fetchone()
    return r[0] if r else default


# ---------------------------------------------------------------- the purchase price of a sold line
class Book:
    """One price per purchase bill line: net amount / ((qty + free) x pack). purchase_line_now, PURCHASE, net > 0, qty > 0."""

    def __init__(self, con):
        P = collections.defaultdict(list)
        for item, packing, bdate, q, free, net_p, sup, bno in con.execute(
                "SELECT item, packing, bill_date, qty, free, net_amount_p, supplier_norm, bill_no FROM purchase_line_now "
                "WHERE direction='PURCHASE' AND net_amount_p>0 AND qty>0"):
            units = ((q or 0) + (free or 0)) * packn(packing)
            if units <= 0:
                continue
            P[norm(item)].append((bdate, net_p / units, "%s %s" % (sup, bno), item))
        for k in P:
            P[k].sort()
        self.P = P
        self.keys = list(P.keys())
        self.dates = {k: [x[0] for x in L] for k, L in P.items()}
        self._k = {}

    def key(self, name):
        if name in self._k:
            return self._k[name]
        k = norm(name)
        if k in self.P:
            out = (k, "same")
        else:                                                     # Marg cuts a printed name at 20 letters
            cand = [pk for pk in self.keys if norm(self.P[pk][0][3][:20]) == k or (len((name or "").strip()) >= 20 and norm(self.P[pk][0][3]).startswith(k))]
            if len(cand) == 1:
                out = (cand[0], "prefix")
            elif cand:
                cand.sort(key=lambda x: -len(self.P[x]))
                out = (cand[0], "prefix")
            else:
                out = (None, None)
        self._k[name] = out
        return out

    def price(self, k, day):
        L = self.P[k]
        i = bisect.bisect_right(self.dates[k], day)
        if i > 0:
            return L[i - 1][1], "on/before", L[i - 1][2]
        return L[0][1], "later", L[0][2]


# ---------------------------------------------------------------- the figures
def priced_lines(con, book, d0):
    """Every sale line from d0: (line_id, day, bill, is_return, item, units, value_p, cost_p or None, how, src_bill)."""
    out = []
    for lid, d, bno, ret, name, pack, qr, amt in con.execute(
            "SELECT id, business_date, bill_no, is_return, item_name, pack, qty_raw, amount_p FROM sale_line_item WHERE business_date>=? ORDER BY id", (d0,)):
        s, l = qty(qr)
        n = packn(pack)
        units = s * n + l
        val = (amt or 0) * (s + l / n)
        k, hk = book.key(name)
        if k:
            up, hp, src = book.price(k, d)
            out.append((lid, d, bno, ret, name, units, val, up * units, "%s %s" % (hk, hp), src))
        else:
            out.append((lid, d, bno, ret, name, units, val, None, "none", ""))
    return out


def counter_sales_by_month(con, d0):
    S = collections.Counter()
    for d, ref, a in con.execute("SELECT d.business_date, s.source_ref, s.amount_p FROM sale_item s JOIN day_entry d ON d.id=s.day_entry_id "
                                 "WHERE s.unit='medical' AND d.business_date>=?", (d0,)):
        if not str(ref or "").startswith("CN"):
            S[d[:7]] += a or 0
    return S


def writeoff_share(con, m, sales, frozen_before, last):
    """A count's write-off spread over the months since the count before it (or April), by counter sales (his ruling 18:28).
    Months frozen before tonight do not move: their share goes to the months still open in the range."""
    if not has(con, "stock_writeoff_run"):
        return 0.0, []
    groups = collections.OrderedDict()
    for at, cost in con.execute("SELECT at, cost_p FROM stock_writeoff_run WHERE cost_p>0 ORDER BY at"):
        groups.setdefault(str(at)[:7], 0)
        groups[str(at)[:7]] += cost or 0
    out, prev = [], None
    for wm, cost in groups.items():
        lo = step(prev, 1) if prev else START
        rng = [x for x in months_between(max(lo, START), wm) if x <= last]
        prev = wm
        if m not in rng:
            continue
        open_ = [x for x in rng if x not in frozen_before] or [wm]
        tot = sum(sales.get(x, 0) for x in open_)
        part = (cost * sales.get(m, 0) / tot) if tot else (cost if m == wm else 0)
        if m in open_ and part:
            out.append(dict(kind="writeoff", d=wm, item="the stock count of %s %s, written off — this month's share" % (MON[int(wm[5:7]) - 1], wm[:4]),
                            units=None, cost_p=part, whole_p=cost))
    return sum(x["cost_p"] for x in out), out


def figure(con, months=None, frozen_before=None, book=None, lines=None):
    """The figures of every month in `months` (default: April to now). Returns {ym: dict}, the share, and the priced lines by month."""
    book = book or Book(con)
    d0 = START + "-01"
    last = cur_month()
    months = months or months_between(START, last)
    frozen_before = frozen_before if frozen_before is not None else set()
    lines = lines if lines is not None else priced_lines(con, book, d0)
    pv = sum(x[6] for x in lines if x[7] is not None and not x[3])
    pc = sum(x[7] for x in lines if x[7] is not None and not x[3])
    share = pc / pv if pv else 0.65
    PASS = set((d, b) for d, b in con.execute("SELECT bill_date, bill_no FROM day_noncash_bill WHERE status='open' AND head IN ('home_medicine','procedure_medicine')"))
    sales_m = counter_sales_by_month(con, d0)
    want = set(months)
    M = {m: collections.Counter() for m in months}
    DAY = {m: collections.defaultdict(collections.Counter) for m in months}
    LOSS = {m: [] for m in months}
    BYM = {m: [] for m in months}
    for x in lines:
        lid, d, b, ret, name, units, val, cst, how, src = x
        m = d[:7]
        if m not in want:
            continue
        est = cst is None
        c = val * share if est else cst
        pas = (not ret) and ((d, b) in PASS)
        BYM[m].append((lid, d, b, ret, 1 if pas else 0, name, units, val, c, "estimated" if est else how, src, 1 if est else 0))
        if pas:
            M[m]["pass_cost"] += c
            M[m]["pass_lines"] += 1
            continue
        if ret:
            M[m]["ret_cost"] += c
            M[m]["ret_lines"] += 1
            DAY[m][d]["ret_cost"] += c
        else:
            M[m]["cost"] += c
            M[m]["lines"] += 1
            M[m]["line_val"] += val
            DAY[m][d]["cost"] += c
            DAY[m][d]["lines"] += 1
            if est:
                M[m]["est_cost"] += c
                M[m]["est_lines"] += 1
            M[m]["how_" + ("estimated" if est else how.split()[0])] += 1
    for d, ref, a, mode in con.execute("SELECT d.business_date, s.source_ref, s.amount_p, s.mode FROM sale_item s JOIN day_entry d ON d.id=s.day_entry_id "
                                       "WHERE s.unit='medical' AND d.business_date>=?", (d0,)):
        m = d[:7]
        if m not in want:
            continue
        if str(ref or "").startswith("CN"):
            M[m]["returns"] += a or 0
            M[m]["ret_n"] += 1
            DAY[m][d]["returns"] += a or 0
        else:
            M[m]["sales"] += a or 0
            M[m]["bills"] += 1
            M[m]["mode_" + str(mode or "other")] += a or 0
            DAY[m][d]["sales"] += a or 0
            DAY[m][d]["bills"] += 1
        DAY[m][d]["day"] = 1
    for d, head, a in con.execute("SELECT bill_date, head, amount_p FROM day_noncash_bill WHERE status='open' AND bill_date>=?", (d0,)):
        m = d[:7]
        if m not in want or head not in PASS_HEADS:
            continue
        k = "home" if head == "home_medicine" else "proc"
        M[m][k] += a or 0
        M[m][k + "_n"] += 1
        DAY[m][d]["hp"] += a or 0
    if has(con, "stock_watch_loss_line"):
        for at, item, gap, mrp in con.execute("SELECT at, item, gap_units, mrp_p FROM stock_watch_loss_line WHERE void_at IS NULL"):
            m = str(at)[:7]
            if m not in want:
                continue
            k, _h = book.key(item)
            c = book.price(k, str(at)[:10])[0] * (gap or 0) if k else (mrp or 0) * share
            LOSS[m].append(dict(kind="gap", d=str(at)[:10], item=item, units=gap, cost_p=c))
    if has(con, "mj_expiry_outcome") and has(con, "stock_expiry_line"):
        for k20, batch, exp, item, run_id, at in con.execute("SELECT k20, batch, expiry, item, run_id, saved_at FROM mj_expiry_outcome o "
                                                             "WHERE outcome='nasht' AND id=(SELECT MAX(id) FROM mj_expiry_outcome x WHERE x.k20=o.k20 AND x.batch=o.batch AND x.expiry=o.expiry)"):
            m = str(at)[:7]
            if m not in want:
                continue
            r = con.execute("SELECT units FROM stock_expiry_line WHERE run_id=? AND k20=? AND COALESCE(batch,'')=COALESCE(?,'') AND COALESCE(expiry,'')=COALESCE(?,'') "
                            "ORDER BY id LIMIT 1", (run_id, k20, batch, exp)).fetchone()
            units = float(r[0] or 0) if r else 0.0
            k, _h = book.key(item)
            c = book.price(k, str(at)[:10])[0] * units if k else 0.0
            LOSS[m].append(dict(kind="nasht", d=str(at)[:10], item=item, units=units, cost_p=c, unpriced=not k))
    out = {}
    for m in months:
        x = M[m]
        wo, wol = writeoff_share(con, m, sales_m, frozen_before, last)
        LOSS[m].extend(wol)
        loss = sum(y["cost_p"] for y in LOSS[m])
        net = x["sales"] - x["returns"] - x["home"] - x["proc"] - loss
        cost = x["cost"] - x["ret_cost"]
        dd = DAY[m]
        days = sorted(d for d in dd if dd[d]["day"])
        out[m] = dict(ym=m, counter_sales_p=x["sales"], bills=x["bills"], returns_p=x["returns"], ret_n=x["ret_n"], home_p=x["home"], home_n=x["home_n"],
                      proc_p=x["proc"], proc_n=x["proc_n"], losses_p=loss, loss_n=len(LOSS[m]), net_sale_p=net, cost_sold_p=cost, profit_sales_p=net - cost,
                      days=len(days), upto=(days[-1] if days else None), lines=x["lines"], line_val_p=x["line_val"], est_cost_p=x["est_cost"],
                      est_lines=x["est_lines"], pass_cost_p=x["pass_cost"], pass_lines=x["pass_lines"], ret_cost_p=x["ret_cost"],
                      how={k[4:]: v for k, v in x.items() if k.startswith("how_")}, modes={k[5:]: v for k, v in x.items() if k.startswith("mode_")},
                      writeoff_p=wo, share=share,
                      day={d: dict(bills=dd[d]["bills"], lines=dd[d]["lines"], sales_p=dd[d]["sales"], returns_p=dd[d]["returns"], hp_p=dd[d]["hp"],
                                   cost_p=dd[d]["cost"] - dd[d]["ret_cost"]) for d in sorted(dd)},
                      loss=sorted(LOSS[m], key=lambda y: (y["d"], y["item"])))
    return out, share, BYM


def shelf_dump(con, book):
    """Expired stock still on the shelf: the newest good Expiry-watch run's Dump section at purchase price (never deducted)."""
    if not has(con, "stock_expiry_run"):
        return None
    run = con.execute("SELECT id, today FROM stock_expiry_run WHERE ok=1 ORDER BY id DESC LIMIT 1").fetchone()
    if not run:
        return None
    n, cost = 0, 0.0
    for item, units in con.execute("SELECT item, units FROM stock_expiry_line WHERE run_id=? AND section='dump' AND units>0", (run[0],)):
        n += 1
        k, _h = book.key(item)
        if k:
            cost += book.price(k, run[1])[0] * float(units or 0)
    return dict(day=run[1], batches=n, cost_p=cost)


def bills_edited(con, m):
    """Bills whose lines (as exported) do not add up to Marg's bill: priced as exported, said on Settings."""
    tot = collections.Counter()
    for d, b, pack, qr, amt in con.execute("SELECT business_date, bill_no, pack, qty_raw, amount_p FROM sale_line_item WHERE business_date LIKE ? AND is_return=0", (m + "%",)):
        s, l = qty(qr)
        tot[(d, str(b))] += (amt or 0) * (s + l / packn(pack))
    n = bad = 0
    for d, ref, g in con.execute("SELECT d.business_date, s.source_ref, s.gross_p FROM sale_item s JOIN day_entry d ON d.id=s.day_entry_id "
                                 "WHERE s.unit='medical' AND d.business_date LIKE ? AND s.source_ref NOT LIKE 'CN%%'", (m + "%",)):
        b = re.sub(r"^[A-Z]+", "", str(ref or ""))
        v = tot.get((d, b))
        if v is None:
            v = tot.get((d, str(ref or "")))
        if v is None or g is None:
            continue
        n += 1
        if abs(v - g) > 100:
            bad += 1
    return n, bad


COLS = ("counter_sales_p", "returns_p", "home_p", "proc_p", "losses_p", "net_sale_p", "cost_sold_p", "profit_sales_p", "bills", "days")


def save_month(con, f, state, book_lines):
    m = f["ym"]
    data = dict((k, v) for k, v in f.items() if k not in COLS)
    con.execute("DELETE FROM sanj_rev_line WHERE ym=? AND state='live'", (m,))
    con.execute("INSERT OR REPLACE INTO sanj_rev_month (ym, state, figured_at, frozen_at, kit, upto, share, %s, data) VALUES (?,?,?,?,?,?,?,%s,?)"
                % (", ".join(COLS), ",".join("?" * len(COLS))),
                (m, state, stamp(), stamp() if state == "frozen" else None, KIT, f["upto"], f["share"]) + tuple(int(round(f[k])) for k in COLS)
                + (json.dumps(data, separators=(",", ":")),))
    con.executemany("INSERT INTO sanj_rev_line (ym, state, line_id, sale_date, bill_no, is_return, pass, item, units, value_p, cost_p, how, src_bill, estimated) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", [(m, state) + tuple(r) for r in book_lines])


def run(con, out=print):
    """The nightly: every month not frozen is re-figured; one that has ended is frozen once a sale of a later month is in. One transaction."""
    ensure(con)
    cur = cur_month()
    frozen = {r[0] for r in con.execute("SELECT ym FROM sanj_rev_month WHERE state='frozen'")}
    todo = [m for m in months_between(START, cur) if m not in frozen]
    if not todo:
        return []
    F, share, BYM = figure(con, months=todo, frozen_before=frozen)
    said = []
    con.execute("BEGIN IMMEDIATE")
    try:
        for m in todo:
            st = "frozen" if m < cur and any(F[x]["days"] for x in todo if x > m) else "live"
            save_month(con, F[m], st, BYM[m])
            f = F[m]
            said.append("%s %s net %s cost %s profit %s bills %d days %d est %s share %.4f" % (
                m, st, inr(f["net_sale_p"]), inr(f["cost_sold_p"]), inr(f["profit_sales_p"]), f["bills"], f["days"], inr(f["est_cost_p"]), share))
        con.commit()
    except Exception:
        con.rollback()
        raise
    for s in said:
        out(s)
    return said


def reopen(con, m):
    """One frozen month taken back to open, its kept lines out, when a sale of it is known after the last day it counted (F-2567). True when done."""
    ensure(con)
    r = con.execute("SELECT upto FROM sanj_rev_month WHERE ym=? AND state='frozen'", (m,)).fetchone()
    if not r or not con.execute("SELECT 1 FROM sale_item s JOIN day_entry d ON d.id=s.day_entry_id WHERE s.unit='medical' AND d.business_date>? "
                                "AND substr(d.business_date,1,7)=? LIMIT 1", (r[0] or "", m)).fetchone():
        return False
    con.execute("BEGIN IMMEDIATE")
    con.execute("DELETE FROM sanj_rev_line WHERE ym=? AND state='frozen'", (m,))
    con.execute("UPDATE sanj_rev_month SET state='live', frozen_at=NULL WHERE ym=?", (m,))
    con.commit()
    return True


def month_row(con, m):
    """The month's figures: the table's row (frozen or the night's), else figured now without writing (said on the page)."""
    r = None
    if has(con, "sanj_rev_month"):
        r = con.execute("SELECT state, figured_at, frozen_at, upto, share, %s, data FROM sanj_rev_month WHERE ym=?" % ", ".join(COLS), (m,)).fetchone()
    if r:
        f = json.loads(r[-1])
        f.update(dict(zip(COLS, r[5:-1])))
        f.update(ym=m, state=r[0], figured_at=r[1], frozen_at=r[2], upto=r[3], share=r[4])
        return f
    if m < START or m > cur_month():
        return None
    F, _s, _b = figure(con, months=[m])
    f = F[m]
    f.update(state="now", figured_at=stamp(), frozen_at=None)
    return f


# ---------------------------------------------------------------- expenses (read live)
def heads(con):
    if not has(con, "sanj_expense_head"):
        H = [dict(key=k, name=n, src=s, how=h, in_total=t) for k, n, s, h, t in HEADS]
    else:
        H = [dict(key=a, name=b, src=c, how=d, in_total=e) for a, b, c, d, e in con.execute(
            "SELECT key, name, src, how, in_total FROM sanj_expense_head WHERE active=1 ORDER BY seq, key")]
    out = []
    for h in H:
        if h["key"] == "bags":                                            # one line with stationery (S1735)
            continue
        if h["key"] in WORDS:
            h["name"], h["src"], h["how"] = WORDS[h["key"]]
            if h["key"] == "gst":
                h["src"] = h["src"] % gst_rate(con)
        out.append(h)
    return out


def gst_rate(con):
    """The composition rate in per cent: gst_draft.py's own two settings, 0.5 + 0.5 when they are not set."""
    tot = 0.0
    for k in ("gst.rate_cgst", "gst.rate_sgst"):
        v = 0.5
        try:
            x = con.execute("SELECT value FROM setting WHERE key=?", (k,)).fetchone()
            if x and x[0] not in (None, "") and 0 < float(x[0]) < 5:
                v = float(x[0])
        except (sqlite3.Error, ValueError):
            pass
        tot += v
    return tot


def expense_rows(con):
    if not has(con, "sanj_expense"):
        return []
    cols = ("id", "head", "amount_p", "on_date", "covers_from", "covers_to", "paid_from", "paper_path", "note", "by_user", "at", "void_at", "void_by")
    return [dict(zip(cols, r)) for r in con.execute("SELECT %s FROM sanj_expense ORDER BY on_date, id" % ", ".join(cols))]


def expenses(con, m, rows=None, f=None):
    """The month's expense by head: salaries, GST and stationery + bags by themselves, + every typed line's share of the months it covers.
    f: the month's figures when the caller has them (GST is worked out from them)."""
    rows = expense_rows(con) if rows is None else rows
    H = heads(con)
    by = collections.OrderedDict((h["key"], dict(h, p=0.0, lines=[])) for h in H)
    if m >= START and "salaries" in by:
        for who, p in SALARIES:
            by["salaries"]["p"] += p
            by["salaries"]["lines"].append(dict(what="%s · salary" % who, p=p, auto=True))
    if START <= m <= cur_month() and "stationery" in by:
        by["stationery"]["p"] += FLAT_P
        by["stationery"]["lines"].append(dict(what="stationery and carry bags", p=FLAT_P, auto=True))
    for e in rows:
        if e["void_at"]:
            continue
        span = months_between(e["covers_from"], e["covers_to"])
        if m not in span:
            continue
        if e["head"] in FLAT_KEYS:                                        # inside the 5,500, never on top of it
            continue
        part = e["amount_p"] / float(len(span))
        h = by.get(e["head"])
        if h is None:
            h = by[e["head"]] = dict(key=e["head"], name=e["head"], src="", how="", in_total=1, p=0.0, lines=[])
        h["p"] += part
        h["lines"].append(dict(what=e["note"] or h["name"], p=part, id=e["id"], spread=len(span)))
    for k in BACK_KEYS:                                                   # S1737: before the first yearly payment typed, the same monthly share
        h = by.get(k)
        L = [e for e in rows if e["head"] == k and not e["void_at"] and len(months_between(e["covers_from"], e["covers_to"])) == 12]
        if h is None or h["lines"] or not L or m < START:
            continue
        first = min(e["covers_from"] for e in L)
        if m >= first:
            continue
        p = sum(e["amount_p"] for e in L if e["covers_from"] == first) / 12.0
        h["p"] = p
        h["src"], h["how"] = "the same monthly share as the yearly payment covering from %s, carried back to April (your word)" % mname(first), "backfilled"
        h["lines"].append(dict(what="%s, carried back" % h["name"], p=p, auto=True, back=True))
    g = by.get("gst")
    if g is not None and START <= m <= cur_month():
        if g["lines"]:
            g["src"], g["how"] = "the challan as typed in, spread over the months it covers", "typed in"
        else:
            f = f or month_row(con, m)
            base = max(f["counter_sales_p"] - f["returns_p"], 0) if f else 0
            g["p"] = base * gst_rate(con) / 100.0
            g["lines"].append(dict(what="GST worked out", p=g["p"], auto=True))
    total = sum(h["p"] for h in by.values() if h["in_total"])
    apart = sum(h["p"] for h in by.values() if not h["in_total"])
    paid = [e for e in rows if str(e["on_date"])[:7] == m]
    return dict(by=by, total_p=total, apart_p=apart, paid=paid)


def month_data(con, m):
    """THE door's figures (the parent reads this shape): paise as integers."""
    f = month_row(con, m)
    if not f:
        return dict(ok=False, m=m, error="no_month")
    e = expenses(con, m, f=f)
    return dict(ok=True, kit=KIT, m=m, net_sale_p=int(round(f["net_sale_p"])), profit_sales_p=int(round(f["profit_sales_p"])),
                expenses_p=int(round(e["total_p"])), profit_month_p=int(round(f["profit_sales_p"] - e["total_p"])),
                counter_sales_p=int(round(f["counter_sales_p"])), returns_p=int(round(f["returns_p"])), home_proc_p=int(round(f["home_p"] + f["proc_p"])),
                losses_p=int(round(f["losses_p"])), cost_sold_p=int(round(f["cost_sold_p"])), days=f["days"], bills=f["bills"],
                upto=f.get("upto"), frozen=f.get("state") == "frozen", figured_at=f.get("figured_at"), estimated_p=int(round(f.get("est_cost_p") or 0)))


# ---------------------------------------------------------------- the look (the clinic page's, one laptop screen)
CSS = ("*{box-sizing:border-box}body{margin:0;background:#F3F5F5;color:#1E2A2A;font-family:Inter,system-ui,sans-serif;font-size:15px}a{color:#0B5F5F}"
       "main{max-width:1180px;margin:0 auto;padding:12px 14px 40px;display:flex;flex-direction:column;gap:12px}"
       ".hd{background:#0B5F5F;color:#fff;min-height:48px;padding:0 10px;display:flex;align-items:center;gap:8px}.hd a{color:#fff;text-decoration:none;font-weight:700;font-size:22px;min-width:40px;min-height:44px;display:flex;align-items:center;justify-content:center}.hd b{font-size:18px}"
       ".tb{display:flex;gap:6px;flex-wrap:wrap}.tb a,.b{display:inline-flex;align-items:center;justify-content:center;min-height:40px;padding:0 14px;border-radius:9px;border:1px solid #B9C7C7;background:#fff;color:#0B5F5F;text-decoration:none;font:inherit;font-size:14px;font-weight:600;white-space:nowrap;cursor:pointer}"
       ".tb a.on{background:#0B5F5F;color:#fff;border-color:#0B5F5F}.b.y{background:#0B5F5F;color:#fff;border-color:#0B5F5F}.b.n{color:#8A2E0C;border-color:#E2B9A8}"
       ".tp{display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between}.tp div{display:flex;gap:6px;flex-wrap:wrap}h1{margin:0;font-size:24px}h2{margin:0;font-size:17px}"
       ".sm{font-size:13px;color:#3F5153}.ti{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}.ti div{background:#fff;border:1px solid #D5DEDE;border-radius:12px;padding:12px 14px;display:flex;flex-direction:column;gap:2px}"
       ".ti div span{font-size:13px;color:#3F5153}.ti div b{font-size:26px}.ti div.g{background:#0B5F5F;color:#fff;border-color:#0B5F5F}.ti div.g span{color:#E6F2F2}"
       ".row{display:flex;flex-wrap:wrap;gap:12px;align-items:flex-start}.row>section{display:flex;flex-direction:column;gap:6px;min-width:0}.wd{flex:999 1 560px}.nr{flex:1 1 380px}"
       ".w{overflow-x:auto}.t{width:100%;border-collapse:separate;border-spacing:0;overflow:clip;border:1px solid #D5DEDE;border-radius:10px;background:#fff;font-size:14px}"
       ".t th,.t td{padding:7px 10px;border-bottom:1px solid #E4EAEA;text-align:left;vertical-align:top}.t thead th{background:#EAF1F1;font-size:12px;color:#3D4E4E;font-weight:600}.t .r{text-align:right;white-space:nowrap}"
       ".t tbody th{font-weight:400}.t tfoot td,.t tfoot th{border-bottom:0;background:#F5F9F9;font-weight:700}.t.k th,.t.k td{padding:5px 8px;font-size:13px}.t tr.eq th,.t tr.eq td{font-weight:700;background:#F5F9F9}"
       ".box{background:#fff;border:1px solid #D5DEDE;border-radius:10px;padding:10px 12px;font-size:14px;display:flex;flex-direction:column;gap:6px}.box>div{display:flex;justify-content:space-between;gap:8px;align-items:center;flex-wrap:wrap}"
       ".ch{display:flex;flex-wrap:wrap;gap:8px;font-size:13px}.ch span{border-radius:999px;padding:5px 12px;font-weight:600}"
       ".cg{background:#E3F1EA;color:#0B5B33}.cb{background:#E4ECF7;color:#1F3F73}.cs{background:#EEF1F1;color:#3F5153}.cr{background:#FBE7DF;color:#8A2E0C}.ca{background:#FDF1D6;color:#6E4B00}"
       ".tg{border-radius:6px;padding:1px 6px;font-size:12px;font-weight:600;margin-left:4px}.up{color:#0B6B3A}.dn{color:#A3401A}"
       ".st{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.st section{background:#fff;border:1px solid #D5DEDE;border-radius:12px;padding:14px 16px;display:flex;flex-direction:column;gap:10px}"
       ".st section div{display:grid;grid-template-columns:minmax(150px,38%) 1fr;gap:12px;align-items:baseline}.st section div span{font-weight:600}.st section div b{font-weight:400}"
       "form.ad{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px 12px}form.ad label{display:flex;flex-direction:column;gap:3px;font-size:13px;color:#3F5153}"
       "form.ad input,form.ad select{font:inherit;font-size:15px;min-height:40px;padding:4px 8px;border:1px solid #B9C7C7;border-radius:8px;background:#fff;color:#1E2A2A;min-width:0}"
       "form.ad input[type=checkbox]{min-height:0;width:20px;height:20px;padding:0;margin:0}form.ad label.cb{flex-direction:row;align-items:center;gap:8px;font-size:14px}form.ad .full{grid-column:1/-1}"
       ".msg{font-size:14px;font-weight:600}.msg.bad{color:#8A2E0C}.msg.ok{color:#0B5B33}"
       ".t.yr th,.t.yr td{padding:5px 6px;font-size:12.5px}.t.yr thead th{white-space:normal;vertical-align:bottom}"
       "@media (max-width:900px){.st{grid-template-columns:1fr}}@media (max-width:760px){.ti,form.ad{grid-template-columns:repeat(2,minmax(0,1fr))}}@media print{.hd,.tb,.b,form.ad{display:none}body{background:#fff}}")
TABS = (("", "My revenue"), ("/year", "The year"), ("/work", "The month's work"), ("/expenses", "Expenses"), ("/settings", "Settings"))


def shell(title, at, body, code=200, wide=False):
    from flask import Response
    tb = "".join("<a href='%s%s'%s>%s</a>" % (BASE, p, " class=on" if p == at else "", esc(t)) for p, t in TABS)
    h = ("<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>%s — Sanjeevni</title><style>%s</style></head>"
         "<body><div class=hd><a href='/finance/approvals' aria-label=Back>‹</a><b>Sanjeevni accounts</b></div><main%s><nav class=tb>%s</nav>%s</main></body></html>") % (
        esc(title), CSS, " style='max-width:1340px'" if wide else "", tb, body)
    return Response(h, status=code, mimetype="text/html", headers={"Cache-Control": "no-store"})


def month_arg():
    from flask import request
    m = str(request.args.get("m") or "")
    if re.match(r"^20\d\d-(0[1-9]|1[0-2])$", m) and START <= m <= cur_month():
        return m
    return cur_month()


def head(title, m, at, extra="", sub=""):
    a, b, cur = step(m, -1), step(m, 1), cur_month()
    nav = "".join("<a class=b href='%s%s?m=%s'>%s</a>" % (BASE, at, x, w) for x, w, ok in ((a, "‹ " + FULL[int(a[5:7]) - 1], a >= START), (b, FULL[int(b[5:7]) - 1] + " ›", b <= cur)) if ok)
    return "<div class=tp><h1>%s · %s%s</h1><div>%s%s<button class=b onclick='window.print()'>Print</button></div></div>" % (esc(title), esc(mname(m)), sub, nav, extra)


def upto_words(f, m):
    if m == cur_month() and f.get("upto"):
        return " <span class=sm style='font-weight:400'>to %d %s</span>" % (int(f["upto"][8:10]), MON[int(f["upto"][5:7]) - 1])
    return ""


def stale_line(f):
    if f.get("state") == "now":
        return "<div class='ch'><span class=ca>Figured just now on opening — the nightly has not run for this month yet.</span></div>"
    if f.get("state") == "live":
        try:
            age = (now_ist() - dt.datetime.strptime(f["figured_at"][:19], "%Y-%m-%d %H:%M:%S")).total_seconds() / 3600.0
        except (TypeError, ValueError):
            age = 999
        if age > STALE_H:
            return "<div class='ch'><span class=cr>These figures are from %s — the nightly has not re-figured the month for %d hours.</span></div>" % (esc(f["figured_at"][:16]), int(age))
    return ""


def table(hd, rows, foot=None, cls="t"):
    """hd: names; a leading '>' = a figure's column. rows: (class, [cells]) -- the first cell a row header."""
    cols = [(n.lstrip(">"), n.startswith(">")) for n in hd]
    th = "".join("<th scope=col%s>%s</th>" % (" class=r" if r else "", esc(n)) for n, r in cols)

    def tr(k, cs):
        out = []
        for i, (c, (_n, r)) in enumerate(zip(cs, cols)):
            t = "th scope=row" if i == 0 else "td"
            out.append("<%s%s>%s</%s>" % (t, " class=r" if r else "", c, t.split()[0]))
        return "<tr%s>%s</tr>" % ((" class=%s" % k) if k else "", "".join(out))
    tf = ("<tfoot>%s</tfoot>" % tr("", foot)) if foot else ""
    return "<div class=w><table class='%s'><thead><tr>%s</tr></thead><tbody>%s</tbody>%s</table></div>" % (cls, th, "".join(tr(k, cs) for k, cs in rows), tf)


def tile(cls, label, val, sub):
    return "<div class='%s'><span>%s</span><b>%s</b><span>%s</span></div>" % (cls, esc(label), val, esc(sub))


def dlabel(d):
    x = dt.date.fromisoformat(d)
    return "%s %d" % (WD[x.weekday()], x.day)


# ---------------------------------------------------------------- the pages
def revenue_page(con):
    m = month_arg()
    f = month_row(con, m)
    if not f:
        return shell("My revenue", "", "<section><h2>No figures for %s.</h2></section>" % esc(mname(m)))
    p = month_row(con, step(m, -1)) if step(m, -1) >= START else None
    e, pe = expenses(con, m, f=f), (expenses(con, step(m, -1), f=p) if p else None)
    net, prof, cost = f["net_sale_p"], f["profit_sales_p"], f["cost_sold_p"]
    pm = prof - e["total_p"]
    h = head("My revenue", m, "", sub=upto_words(f, m))
    h += stale_line(f)
    h += "<div class=ti>%s%s%s%s</div>" % (
        tile("g", "Net sale of the pharmacy", "₹ " + inr(net), "%d days in · %d bills%s" % (f["days"], f["bills"], (" · to %d %s" % (int(f["upto"][8:10]), MON[int(f["upto"][5:7]) - 1])) if f.get("upto") else "")),
        tile("", "Profit from sales", "₹ " + inr(prof), "%s of the net sale" % pct(prof, net)),
        tile("", "Purchase price of what was sold", "₹ " + inr(cost), "%d sale lines priced · ₹ %s estimated" % (f["lines"], inr(f.get("est_cost_p")))),
        tile("", "Profit after store expenses", "₹ " + inr(pm), "expenses ₹ %s · the Expenses tab" % inr(e["total_p"])))

    def pv(k, sub=None):
        return inr(p[k]) if p else "—"
    pn = FULL[int(step(m, -1)[5:7]) - 1]
    rows = [("", ["Counter sales · %d bills" % f["bills"], inr(f["counter_sales_p"]), pv("counter_sales_p"), "Marg bills, after discount"]),
            ("", ["− Returns · %d" % f["ret_n"], inr(f["returns_p"]), pv("returns_p"), "credit notes"]),
            ("", ["− Home medicines · %d" % f["home_n"], inr(f["home_p"]), pv("home_p"), "Darpan's HOME MEDI bills"]),
            ("", ["− Procedure medicines · %d" % f["proc_n"], inr(f["proc_p"]), pv("proc_p"), "Darpan's PROCEDURE bills"]),
            ("", ["− Expired stock and losses · %d" % f["loss_n"], inr(f["losses_p"]), pv("losses_p"), "at purchase price"]),
            ("eq", ["= Net sale", inr(net), pv("net_sale_p"), ""]),
            ("", ["− Purchase price of what was sold", inr(cost), pv("cost_sold_p"), "every counter-sold line priced from its purchase bill; returns put back; pass-through bills left out"]),
            ("eq", ["= Profit from sales", inr(prof), pv("profit_sales_p"), "%s · %s of the net sale" % (pct(prof, net), pct(p["profit_sales_p"], p["net_sale_p"]) if p else "—")]),
            ("", ["− Store expenses", inr(e["total_p"]), inr(pe["total_p"]) if pe else "—", "the Expenses tab"]),
            ("eq", ["= Profit of the month", inr(pm), inr(p["profit_sales_p"] - pe["total_p"]) if p else "—",
                    "%s · %s of the net sale" % (pct(pm, net), pct(p["profit_sales_p"] - pe["total_p"], p["net_sale_p"]) if p else "—")])]
    sec1 = "<h2>1 · From counter sales to profit</h2>" + table(["Line", ">%s ₹" % FULL[int(m[5:7]) - 1], ">%s ₹" % pn, "What it is"], rows, cls="t k")
    sec1 += ("<p class=sm style='margin:0'>Home and procedure medicines only pass through Sanjeevni: neither a sale nor a cost here — their purchase price "
             "(₹ %s this month) is left out of the purchase price of what was sold too.</p>") % inr(f.get("pass_cost_p"))
    if m <= "2026-05":
        sec1 += "<p class=sm style='margin:0'>Returns before June are not in the server's copy of Marg, so April and May show none.</p>"

    def per(x, k):
        return inr(x[k] / x["days"]) if x and x["days"] else "—"
    cmp_rows = [("", ["Net sale per day ₹", per(f, "net_sale_p"), per(p, "net_sale_p")]),
                ("", ["Profit per day ₹", per(f, "profit_sales_p"), per(p, "profit_sales_p")]),
                ("", ["Profit on net sale", pct(prof, net), pct(p["profit_sales_p"], p["net_sale_p"]) if p else "—"]),
                ("", ["Profit of the month, after expenses ₹", inr(pm), inr(p["profit_sales_p"] - pe["total_p"]) if p else "—"]),
                ("", ["Bills", str(f["bills"]), str(p["bills"]) if p else "—"]),
                ("", ["Average bill ₹", inr(f["counter_sales_p"] / f["bills"]) if f["bills"] else "—", inr(p["counter_sales_p"] / p["bills"]) if p and p["bills"] else "—"]),
                ("", ["Days in", str(f["days"]), str(p["days"]) if p else "—"])]
    sec2 = "<h2>2 · Against %s</h2>" % pn + table(["", ">%s" % MON[int(m[5:7]) - 1], ">%s" % MON[int(step(m, -1)[5:7]) - 1]], cmp_rows, cls="t k")
    md = f.get("modes") or {}
    cash, upi = md.get("cash", 0), md.get("upi", 0)
    other = sum(v for k, v in md.items() if k not in ("cash", "upi"))
    tm = cash + upi + other
    dump = shelf_dump(con, Book(con)) if m == cur_month() else None
    sec3 = "<h2>3 · Kept apart, not in the total</h2><div class=box>"
    sec3 += "<div><span>Cash · UPI at the counter</span><b>₹ %s · ₹ %s</b></div><div><span class=sm>%s cash · %s UPI%s, the month's bills by payment mode</span></div>" % (
        inr(cash), inr(upi), pct(cash, tm), pct(upi, tm), (" · ₹ %s other" % inr(other)) if other else "")
    if dump:
        sec3 += ("<div><span>Expired stock still on the shelf (Expiry watch · Dump)</span><b>₹ %s</b></div><div><span class=sm>%d batches at purchase price on %s · "
                 "deducted in the month a batch is destroyed; a batch returned to the dealer is never a loss</span></div>") % (inr(dump["cost_p"]), dump["batches"], esc(dump["day"]))
    if e["apart_p"]:
        sec3 += "<div><span>Equipment bought</span><b>₹ %s</b></div>" % inr(e["apart_p"])
    sec3 += "</div>"
    body = h + "<div class=row><section class=wd>%s</section><section class=nr>%s%s</section></div>" % (sec1, sec2, sec3)
    return shell("My revenue", "", body)


def fy_months(fy):
    last = cur_month()
    return [m for m in months_between("%04d-04" % fy, "%04d-03" % (fy + 1)) if START <= m <= last]


def fy_arg():
    from flask import request
    try:
        fy = int(request.args.get("fy") or 0)
    except ValueError:
        fy = 0
    return fy if 2026 <= fy <= fy_of(cur_month()) else fy_of(cur_month())


def year_rows(con, fy):
    out, prev = [], None
    for m in fy_months(fy):
        f = month_row(con, m)
        if not f:
            continue
        e = expenses(con, m, f=f)
        out.append((m, f, e, prev))
        prev = f
    return out


def year_page(con):
    fy = fy_arg()
    Y = year_rows(con, fy)
    rows, T = [], collections.Counter()
    best = None
    for m, f, e, prev in Y:
        pm = f["profit_sales_p"] - e["total_p"]
        vs = ("%+.1f %%" % (100.0 * (f["net_sale_p"] - prev["net_sale_p"]) / prev["net_sale_p"])) if prev and prev["net_sale_p"] else "—"
        cur = m == cur_month() and f.get("upto")
        lab = "<a href='%s?m=%s'>%s</a>%s" % (BASE, m, FULL[int(m[5:7]) - 1], (" to %d" % int(f["upto"][8:10])) if cur else "")
        mark = " †" if f.get("writeoff_p") else ""
        rows.append(("", [lab, str(f["days"]), str(f["bills"]), inr(f["counter_sales_p"]), inr(f["returns_p"]), inr(f["home_p"] + f["proc_p"]), inr(f["losses_p"]) + mark,
                          inr(f["net_sale_p"]), inr(f["cost_sold_p"]), inr(f["profit_sales_p"]), pct(f["profit_sales_p"], f["net_sale_p"]), inr(e["total_p"]), inr(pm),
                          inr(f["net_sale_p"] / f["days"]) if f["days"] else "—", vs]))
        for k in ("days", "bills", "counter_sales_p", "returns_p", "home_p", "proc_p", "losses_p", "net_sale_p", "cost_sold_p", "profit_sales_p"):
            T[k] += f[k]
        T["exp"] += e["total_p"]
        if best is None or f["net_sale_p"] > best[1]:
            best = (m, f["net_sale_p"])
    pmT = T["profit_sales_p"] - T["exp"]
    foot = ["FY so far", str(T["days"]), str(T["bills"]), inr(T["counter_sales_p"]), inr(T["returns_p"]), inr(T["home_p"] + T["proc_p"]), inr(T["losses_p"]), inr(T["net_sale_p"]),
            inr(T["cost_sold_p"]), inr(T["profit_sales_p"]), pct(T["profit_sales_p"], T["net_sale_p"]), inr(T["exp"]), inr(pmT),
            inr(T["net_sale_p"] / T["days"]) if T["days"] else "—", ""]
    n = len(Y)
    nav = "".join("<a class=b href='%s/year?fy=%d'>%s</a>" % (BASE, y, w) for y, w, ok in ((fy - 1, "‹ FY %d-%02d" % (fy - 1, fy % 100), fy - 1 >= 2026), (fy + 1, "FY %d-%02d ›" % (fy + 1, (fy + 2) % 100), fy + 1 <= fy_of(cur_month()))) if ok)
    h = "<div class=tp><h1>The year · FY %d-%02d <span class=sm style='font-weight:400'>%s</span></h1><div>%s<a class=b href='%s/year.xlsx?fy=%d'>Excel</a><button class=b onclick='window.print()'>Print</button></div></div>" % (
        fy, (fy + 1) % 100, esc(("%s to %s" % (mname(Y[0][0]).split()[0], mname(Y[-1][0]))) if Y else ""), nav, BASE, fy)
    h += "<div class=ti>%s%s%s%s</div>" % (
        tile("g", "Net sale so far this year", "₹ " + inr(T["net_sale_p"]), "%d months · %d days" % (n, T["days"])),
        tile("", "Profit from sales so far", "₹ " + inr(T["profit_sales_p"]), "%s of the net sale" % pct(T["profit_sales_p"], T["net_sale_p"])),
        tile("", "Average month", "₹ " + inr(T["net_sale_p"] / n if n else 0), ("best: %s ₹ %s" % (FULL[int(best[0][5:7]) - 1], inr(best[1]))) if best else ""),
        tile("", "Profit after store expenses", "₹ " + inr(pmT), "expenses ₹ %s so far" % inr(T["exp"])))
    h += table(["Month", ">Days", ">Bills", ">Counter sales ₹", ">Returns ₹", ">Home · proc. ₹", ">Losses ₹", ">Net sale ₹", ">Purchase price ₹", ">Profit ₹",
                ">Profit %", ">Expenses ₹", ">After expenses ₹", ">Per day ₹", ">vs last month"], rows, foot, cls="t k yr")
    notes = ["Days = days with a bill. Losses = expired stock and losses at purchase price. Per day and 'vs last month' are on the net sale."]
    if any(f.get("writeoff_p") for _m, f, _e, _p in Y):
        notes.append("† the month carries a share of a stock count's write-off at purchase price, spread over the months since the count before it in proportion to each month's counter sales.")
    if any(m <= "2026-05" for m, _f, _e, _p in Y):
        notes.append("Returns before June are not in the server's copy of Marg (April and May show none).")
    h += "<p class=sm style='margin:0'>%s</p>" % " ".join(notes)
    return shell("The year", "/year", h)


def work_page(con):
    m = month_arg()
    f = month_row(con, m)
    if not f:
        return shell("The month's work", "/work", "<section><h2>No figures for %s.</h2></section>" % esc(mname(m)))
    D = f.get("day") or {}
    rows, sundays, nobill = [], [], []
    upto = f.get("upto") or ""
    for dd in mdays(m):
        d = dd.isoformat()
        if m == cur_month() and d > (upto or today().isoformat()):
            break
        x = D.get(d)
        if dd.weekday() == 6:
            sundays.append(str(dd.day))
        if not x or not x.get("bills") and not x.get("returns_p"):
            if dd.weekday() != 6:
                nobill.append(d)
            continue
        net = x["sales_p"] - x["returns_p"] - x["hp_p"]
        pr = net - x["cost_p"]
        lab = dlabel(d) + (" <span class='tg cs'>Sunday</span>" if dd.weekday() == 6 else "")
        rows.append(("", [lab, str(x["bills"]), str(x["lines"]), inr(x["sales_p"]), inr(x["returns_p"]), inr(x["hp_p"]), inr(net), inr(x["cost_p"]), inr(pr), pct(pr, net)]))
    for d in nobill:
        rows.append(("", ["%s <span class='tg ca'>no bill</span>" % dlabel(d), "0", "", "", "", "", "", "", "", ""]))
    loss = f.get("loss") or []
    h = head("The month's work", m, "/work", "<a class=b href='%s/work.xlsx?m=%s'>Excel</a>" % (BASE, m), upto_words(f, m))
    h += stale_line(f)
    h += "<div class=ch><span class=cg>%d days in</span><span class=cs>Sundays %s</span><span class=cb>%d bills · %d lines</span><span class=%s>%d loss line(s) · ₹ %s</span></div>" % (
        f["days"], ", ".join(sundays) or "—", f["bills"], f["lines"], "cr" if loss else "cs", len(loss), inr(f["losses_p"]))
    h += table(["Day", ">Bills", ">Lines", ">Counter sales ₹", ">Returns ₹", ">Home · proc. ₹", ">Net sale ₹", ">Purchase price ₹", ">Profit ₹", ">%"], rows, cls="t k")
    if loss:
        lr = [("", [esc(x["d"][8:10] + "-" + MON[int(x["d"][5:7]) - 1] if len(x["d"]) > 7 else x["d"]), esc(x["item"]),
                    ("%g" % x["units"]) if x.get("units") is not None else "", inr(x["cost_p"]),
                    {"gap": "Stock watch gap", "nasht": "Expiry watch: destroyed", "writeoff": "count write-off"}.get(x["kind"], x["kind"])]) for x in loss]
        h += "<h2>Losses this month, at purchase price</h2>" + table(["Day", "Item", ">Units short", ">₹ at purchase price", "What"], lr, cls="t k")
    h += ("<p class=sm style='margin:0'>A day's net sale here is counter sales less returns and home · procedure medicines; the month's losses come off the month, not a day. "
          "A day's purchase price = each line's units × its item's purchase price per unit; a return puts its purchase price back.</p>")
    return shell("The month's work", "/work", h)


def expenses_page(con):
    m = month_arg()
    f = month_row(con, m)
    e = expenses(con, m, f=f)
    prof = f["profit_sales_p"] if f else 0
    net = f["net_sale_p"] if f else 0
    spread_p = sum(l["p"] for h in e["by"].values() for l in h["lines"] if (l.get("spread") or 1) > 1)
    h = head("Expenses", m, "/expenses", "<a class=b href='#add'>+ Add an expense</a>", upto_words(f, m) if f else "")
    h += "<div class=ti>%s%s%s%s</div>" % (
        tile("g", "Expenses of the store", "₹ " + inr(e["total_p"]), "salaries, GST, stationery · bags by themselves; the rest as typed in"),
        tile("", "Profit from sales", "₹ " + inr(prof), "from My revenue"),
        tile("", "Profit after expenses", "₹ " + inr(prof - e["total_p"]), "%s of the net sale" % pct(prof - e["total_p"], net)),
        tile("", "Spread payments, this month's share", "₹ " + inr(spread_p), "a quarter's or a year's payment over its months"))
    rows = []
    for k, x in e["by"].items():
        if not x["in_total"]:
            continue
        rows.append(("", [esc(x["name"]), inr(x["p"]), "<span class=sm>%s</span>" % esc(x["src"]), "<span class=sm>%s</span>" % esc(x["how"])]))
    sec1 = "<h2>1 · By head</h2>" + table(["Head", ">%s ₹" % FULL[int(m[5:7]) - 1], "Where the figure comes from", "When"], rows, ["Expenses of the store", inr(e["total_p"]), "", ""], cls="t k")
    if e["apart_p"]:
        sec1 += "<div class=box><div><span>Equipment bought (shown apart)</span><b>₹ %s</b></div></div>" % inr(e["apart_p"])
    sec1 += ("<p class=sm style='margin:0'>An annual or quarterly payment is spread over its months, so a month is never hit by a whole year's fee; the payment itself shows on "
             "the month it went out, in section 3. A new computer, UPS or printer is not an expense of the month: it is shown apart as equipment bought.</p>")
    ans = setting(con, "utilities")
    sec2 = "<h2>2 · Not listed by you — say if they apply</h2><div class=box id=util>"
    if ans:
        sec2 += "<div><span>Electricity · rent · internet · phone</span><b>%s</b></div>" % esc(
            "the clinic pays them — they stay out" if ans == "clinic" else ("the store pays: " + ans))
    else:
        sec2 += ("<div><span>Electricity · rent · internet · phone</span><b>none in the plan yet</b></div>"
                 "<div><span class=sm>If the store pays any of these, tick them and they join the heads; if the clinic pays them, they stay out.</span></div><div>%s</div>"
                 "<div><button class=b data-u=clinic>The clinic pays them</button><button class=b data-u=store>The store pays the ticked ones</button></div><div class=msg id=umsg></div>") % (
            " ".join("<label class=sm><input type=checkbox name=uh value='%s'> %s</label>" % (k, esc(n)) for k, n in UTILITY_HEADS))
    sec2 += "</div>"
    names = dict({"bags": "Carry bags"}, **{x["key"]: x["name"] for x in heads(con)})
    paid = []
    for x in e["paid"]:
        span = months_between(x["covers_from"], x["covers_to"])
        what = "%s · %s" % (names.get(x["head"], x["head"]), x["note"] or "")
        sub = "paid %s from %s%s%s" % (x["on_date"][8:10] + "-" + MON[int(x["on_date"][5:7]) - 1], dict(PAID_FROM).get(x["paid_from"], x["paid_from"] or "—"),
                                     (" · spread %s to %s" % (MON[int(span[0][5:7]) - 1], MON[int(span[-1][5:7]) - 1] + " " + span[-1][:4])) if len(span) > 1 else "",
                                     (" · <a href='%s/expenses/paper/%d'>paper</a>" % (BASE, x["id"])) if x["paper_path"] else " · no paper")
        if x["void_at"]:
            paid.append("<div><span><s>%s</s> <span class=sm>taken back %s</span></span><b><s>%s</s></b></div>" % (esc(what), esc(x["void_at"][:16]), inr(x["amount_p"])))
        else:
            paid.append("<div><span>%s<br><span class=sm>%s</span></span><span><b>%s</b> <button class='b n' data-void='%d'>Take back</button></span></div>" % (esc(what), sub, inr(x["amount_p"]), x["id"]))
    sec3 = "<h2>3 · Paid this month</h2><div class=box>%s<div><span class=sm>Salaries, stationery and carry bags are counted by themselves each month and are not typed here; Darpan's perks are. GST is worked out until you type a challan.</span></div><div class=msg id=vmsg></div></div>" % (
        "".join(paid) or "<div><span class=sm>Nothing typed in for this month yet.</span></div>")
    opts = "".join("<option value='%s'>%s</option>" % (x["key"], esc(x["name"])) for x in heads(con) if x["key"] not in FLAT_KEYS)
    mopts = "".join("<option value='%s'%s>%s</option>" % (x, " selected" if x == m else "", esc(mname(x))) for x in months_between(START, step(cur_month(), 12)))
    sec4 = ("<h2 id=add>4 · Add an expense</h2><div class=box><form class=ad id=af onsubmit='return false'>"
            "<label>Head<select name=head>%s</select></label><label>Amount ₹<input name=amount inputmode=decimal autocomplete=off></label>"
            "<label>Paid on<input type=date name=on_date value='%s'></label><label>Paid from<select name=paid_from>%s</select></label>"
            "<label>Covers from<select name=covers_from>%s</select></label><label>For<select name=n><option value=1>this month</option><option value=3>a quarter (3 months)</option>"
            "<option value=6>6 months</option><option value=12>a year (12 months)</option></select></label>"
            "<label>What it is<input name=note maxlength=120 placeholder='e.g. Darpan perk, CMP-08 Oct–Dec'></label>"
            "<label class=full>Paper (photo or scan)<input type=file name=paper accept='image/*,application/pdf'></label>"
            "<label class=cb><input type=checkbox name=no_paper value=1> no paper</label><span></span>"
            "<div><button class='b y' id=asave>Save</button></div><div class=msg id=amsg></div></form></div>") % (
        opts, today().isoformat(), "".join("<option value='%s'>%s</option>" % (k, esc(n)) for k, n in PAID_FROM), mopts)
    yr = []
    T = collections.Counter()
    for x in fy_months(fy_of(m)):
        fx = month_row(con, x)
        if not fx:
            continue
        ex = expenses(con, x, f=fx)
        sal = ex["by"].get("salaries", {}).get("p", 0)
        oth = ex["total_p"] - sal
        after = fx["profit_sales_p"] - ex["total_p"]
        yr.append(("", [FULL[int(x[5:7]) - 1], inr(fx["net_sale_p"]), inr(fx["profit_sales_p"]), inr(sal), inr(oth), inr(ex["total_p"]), "<b>%s</b>" % inr(after), pct(after, fx["net_sale_p"])]))
        T["net"] += fx["net_sale_p"]
        T["pr"] += fx["profit_sales_p"]
        T["sal"] += sal
        T["oth"] += oth
    sec5 = "<h2>5 · The year · FY %d-%02d</h2>" % (fy_of(m), (fy_of(m) + 1) % 100) + table(
        ["Month", ">Net sale ₹", ">Profit from sales ₹", ">Salaries ₹", ">Other heads ₹", ">Expenses ₹", ">Profit after expenses ₹", ">%"], yr,
        ["FY so far", inr(T["net"]), inr(T["pr"]), inr(T["sal"]), inr(T["oth"]), inr(T["sal"] + T["oth"]), inr(T["pr"] - T["sal"] - T["oth"]), pct(T["pr"] - T["sal"] - T["oth"], T["net"])], cls="t k")
    body = h + "<div class=row><section class=wd>%s%s</section><section class=nr>%s%s</section></div>%s" % (sec1, sec2, sec3, sec4, sec5)
    body += "<script>%s</script>" % EXP_JS.replace("__BASE__", BASE)
    return shell("Expenses", "/expenses", body)


# two taps, never a dialog (his rule of 18-Nov): the first tap turns the button into 'Yes, ...', the second sends
EXP_JS = r"""
(function(){
var B='__BASE__';
function q(s){return document.querySelector(s)}
function arm(btn,label,go){if(btn.dataset.armed){btn.disabled=true;go();return}
 btn.dataset.armed=1;btn.dataset.was=btn.textContent;btn.textContent=label;btn.classList.add('y');
 setTimeout(function(){if(btn.dataset.armed&&!btn.disabled){delete btn.dataset.armed;btn.textContent=btn.dataset.was;}},8000)}
function say(id,t,ok){var e=q(id);if(e){e.textContent=t;e.className='msg '+(ok?'ok':'bad')}}
var f=q('#af'),s=q('#asave');
if(s){s.addEventListener('click',function(){
 var a=(f.amount.value||'').replace(/[, ₹]/g,'');
 if(!/^\d+(\.\d{1,2})?$/.test(a)||+a<=0){say('#amsg','Type the amount in rupees.');return}
 if(!f.paper.files.length&&!f.no_paper.checked){say('#amsg','Add the paper, or tick no paper.');return}
 var n=+f.n.value, hd=f.head.options[f.head.selectedIndex].text;
 arm(s,'Yes — add ₹ '+a+' to '+hd+(n>1?(' over '+n+' months'):''),function(){
  var d=new FormData(f);
  fetch(B+'/expenses/api/add',{method:'POST',body:d,credentials:'same-origin'}).then(function(r){return r.json()}).then(function(j){
   if(j.ok){say('#amsg','Saved.',1);setTimeout(function(){location.reload()},600)}else{s.disabled=false;delete s.dataset.armed;s.textContent='Save';say('#amsg',j.message||'Not saved.')}
  }).catch(function(){s.disabled=false;delete s.dataset.armed;s.textContent='Save';say('#amsg','Not saved — the server did not answer.')})})})}
document.querySelectorAll('[data-void]').forEach(function(b){b.addEventListener('click',function(){
 arm(b,'Yes, take it back',function(){
  fetch(B+'/expenses/api/void',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:+b.dataset.void}),credentials:'same-origin'})
  .then(function(r){return r.json()}).then(function(j){if(j.ok){location.reload()}else{b.disabled=false;say('#vmsg',j.message||'Not taken back.')}})})})});
document.querySelectorAll('[data-u]').forEach(function(b){b.addEventListener('click',function(){
 var hs=[].map.call(document.querySelectorAll('input[name=uh]:checked'),function(x){return x.value});
 if(b.dataset.u==='store'&&!hs.length){say('#umsg','Tick the ones the store pays.');return}
 arm(b,b.dataset.u==='clinic'?'Yes, the clinic pays them':'Yes, add '+hs.join(', '),function(){
  fetch(B+'/expenses/api/utilities',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({answer:b.dataset.u,heads:hs}),credentials:'same-origin'})
  .then(function(r){return r.json()}).then(function(j){if(j.ok){location.reload()}else{b.disabled=false;say('#umsg',j.message||'Not saved.')}})})})});
})();
"""


def settings_page(con):
    m = cur_month()
    f = month_row(con, m) or {}
    n, bad = bills_edited(con, m) if f else (0, 0)
    how = f.get("how") or {}
    tot = sum(how.values()) or 1
    fr = con.execute("SELECT COUNT(*), MAX(frozen_at) FROM sanj_rev_month WHERE state='frozen'").fetchone() if has(con, "sanj_rev_month") else (0, None)
    lv = con.execute("SELECT figured_at FROM sanj_rev_month WHERE state='live' ORDER BY ym DESC LIMIT 1").fetchone() if has(con, "sanj_rev_month") else None
    L = [("What the figures are", [
        ("Accounts start from", "1 April 2026"),
        ("Counter sales", "Marg bills after discount"),
        ("Returns", "Marg credit notes (before June not in the server's copy)"),
        ("Home · procedure medicines", "a pass-through: taken off the counter sales and left out of the purchase price of what was sold"),
        ("Expired stock and losses", "at purchase price: the Stock watch's standing gaps, an Expiry-watch batch on the day it is destroyed, a stock count's write-off "
                                     "spread over the months since the count before it by counter sales"),
        ("Purchase price of a sold line", "its item's purchase bill on or before the sale, else the nearest later; one price per bill line = its amount ÷ everything received, "
                                          "free strips included; no batch matching"),
        ("A name Marg cuts at 20 letters", "matched by its first letters"),
        ("No purchase bill at all", "the shop's average purchase share (%s of the sale value), marked estimated — this month ₹ %s of ₹ %s" % (
            pct(f.get("share", 0) * 100, 100), inr(f.get("est_cost_p")), inr(f.get("cost_sold_p")))),
        ("This month's lines", "%s by the same name · %s by the first letters · %s estimated" % (
            pct(sum(v for k, v in how.items() if k == "same"), tot), pct(how.get("prefix", 0), tot), pct(how.get("estimated", 0), tot))),
        ("Bills edited after Marg's export", "%d of %d this month do not add up to their bill; priced as exported" % (bad, n)),
        ("Store expenses", "the Expenses tab: salaries, GST (%g %% of the month's sales after returns, until a challan is typed in) and stationery with carry bags (₹ 5,500 a month) "
                           "by themselves; everything else typed in its box, spread over the months it covers" % gst_rate(con))]),
        ("What runs by itself", [
            ("Each night at 02:50", "every month still open is re-figured" + ((" — last at %s" % lv[0][:16]) if lv else "")),
            ("A month that has ended", "closed once its last day's report is in (%d closed%s); a closed month never moves" % (fr[0] or 0, (", last at %s" % fr[1][:16]) if fr and fr[1] else "")),
            ("A purchase bill entered late", "re-prices the running month that night"),
            ("Expenses", "read as typed, so a payment typed late still lands in the months it covers"),
            ("Your console's month view", "can read these same figures, once the clinic side links them"),
            ("Last sale day in", esc(f.get("upto") or "—")),
            ("Switched off", "Claude can stop the nightly without a restart; the page then keeps the last figures")])]
    body = "<div class=tp><h1>Settings</h1></div><div class=st>%s</div>" % "".join(
        "<section><h2>%s</h2>%s</section>" % (esc(t), "".join("<div><span>%s</span><b>%s</b></div>" % (esc(a), b) for a, b in rows)) for t, rows in L)
    return shell("Settings", "/settings", body)


# ---------------------------------------------------------------- Excel
def xlsx(sheets, fn):
    from flask import Response
    from openpyxl import Workbook
    wb = Workbook()
    wb.remove(wb.active)
    for name, hd, rows in sheets:
        ws = wb.create_sheet(name[:31])
        ws.append(hd)
        for r in rows:
            ws.append(r)
    b = io.BytesIO()
    wb.save(b)
    return Response(b.getvalue(), mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Cache-Control": "no-store", "Content-Disposition": "attachment; filename=%s" % fn})


def R(p):
    return int(round((p or 0) / 100.0))


def year_xlsx(con):
    fy = fy_arg()
    rows = []
    for m, f, e, _p in year_rows(con, fy):
        rows.append([m, f["days"], f["bills"], R(f["counter_sales_p"]), R(f["returns_p"]), R(f["home_p"] + f["proc_p"]), R(f["losses_p"]), R(f["net_sale_p"]),
                     R(f["cost_sold_p"]), R(f["profit_sales_p"]), R(e["total_p"]), R(f["profit_sales_p"] - e["total_p"])])
    return xlsx([("FY %d-%02d" % (fy, (fy + 1) % 100), ["Month", "Days", "Bills", "Counter sales", "Returns", "Home + proc.", "Expired + losses", "Net sale",
                                                         "Purchase price", "Profit from sales", "Expenses", "Profit after expenses"], rows)], "Sanjeevni_year_%d.xlsx" % fy)


def work_xlsx(con):
    m = month_arg()
    f = month_row(con, m) or {}
    rows = []
    for d, x in sorted((f.get("day") or {}).items()):
        net = x["sales_p"] - x["returns_p"] - x["hp_p"]
        rows.append([d, x["bills"], x["lines"], R(x["sales_p"]), R(x["returns_p"]), R(x["hp_p"]), R(net), R(x["cost_p"]), R(net - x["cost_p"])])
    loss = [[x["d"], x["item"], x.get("units"), R(x["cost_p"]), x["kind"]] for x in f.get("loss") or []]
    return xlsx([("Days", ["Day", "Bills", "Lines", "Counter sales", "Returns", "Home + proc.", "Net sale", "Purchase price", "Profit"], rows),
                 ("Losses", ["Day", "Item", "Units", "At purchase price", "What"], loss)], "Sanjeevni_month_%s.xlsx" % m)


# ---------------------------------------------------------------- the doors that write (expenses), his login only
def _j(ok, code=200, **kw):
    from flask import jsonify
    return jsonify(ok=ok, **kw), code


def api_add(con):
    from flask import request
    ensure(con)
    fm = request.form
    keys = {x["key"] for x in heads(con)}
    head_ = str(fm.get("head") or "")
    if head_ in FLAT_KEYS:
        return _j(False, 400, message="Stationery and carry bags are kept at ₹ 5,500 a month — nothing to type.")
    if head_ not in keys:
        return _j(False, 400, message="Choose a head.")
    a = re.sub(r"[, ₹]", "", str(fm.get("amount") or ""))
    if not re.match(r"^\d{1,8}(\.\d{1,2})?$", a) or float(a) <= 0:
        return _j(False, 400, message="Type the amount in rupees.")
    amt = int(round(float(a) * 100))
    on = str(fm.get("on_date") or "")
    try:
        dt.date.fromisoformat(on)
    except ValueError:
        return _j(False, 400, message="Give the date it was paid.")
    cf = str(fm.get("covers_from") or "")
    if not re.match(r"^20\d\d-(0[1-9]|1[0-2])$", cf) or cf < START:
        return _j(False, 400, message="Choose the month it covers from (April 2026 or later).")
    try:
        n = int(fm.get("n") or 1)
    except ValueError:
        n = 0
    if n not in (1, 3, 6, 12):
        return _j(False, 400, message="Choose how many months it covers.")
    pf = str(fm.get("paid_from") or "")
    if pf not in dict(PAID_FROM):
        return _j(False, 400, message="Say where it was paid from.")
    note = str(fm.get("note") or "").strip()[:120]
    up = request.files.get("paper")
    if (not up or not up.filename) and not fm.get("no_paper"):
        return _j(False, 400, message="Add the paper, or tick no paper.")
    blob, ext = None, None
    if up and up.filename:
        ext = os.path.splitext(up.filename)[1].lower()
        if ext not in (".jpg", ".jpeg", ".png", ".webp", ".heic", ".pdf"):
            return _j(False, 400, message="The paper must be a photo or a PDF.")
        blob = up.read(10 * 1024 * 1024 + 1)
        if len(blob) > 10 * 1024 * 1024:
            return _j(False, 400, message="The paper is over 10 MB.")
    ct = step(cf, n - 1)
    who = _who()
    cur = con.execute("INSERT INTO sanj_expense (head, amount_p, on_date, covers_from, covers_to, paid_from, paper_path, note, by_user, at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                      (head_, amt, on, cf, ct, pf, None, note, who, stamp()))
    eid = cur.lastrowid
    if blob is not None:
        os.makedirs(PAPERS, exist_ok=True)
        p = os.path.join(PAPERS, "exp_%d%s" % (eid, ext))
        with open(p, "wb") as fh:
            fh.write(blob)
        con.execute("UPDATE sanj_expense SET paper_path=? WHERE id=?", (os.path.basename(p), eid))
    con.commit()
    return _j(True, id=eid)


def api_void(con):
    from flask import request
    ensure(con)
    j = request.get_json(silent=True) or {}
    try:
        eid = int(j.get("id"))
    except (TypeError, ValueError):
        return _j(False, 400, message="Which line?")
    r = con.execute("SELECT void_at FROM sanj_expense WHERE id=?", (eid,)).fetchone()
    if not r:
        return _j(False, 404, message="No such line.")
    if r[0]:
        return _j(True, already=True)
    con.execute("UPDATE sanj_expense SET void_at=?, void_by=? WHERE id=?", (stamp(), _who(), eid))
    con.commit()
    return _j(True)


def api_utilities(con):
    from flask import request
    ensure(con)
    j = request.get_json(silent=True) or {}
    a = j.get("answer")
    hs = [h for h in (j.get("heads") or []) if h in dict(UTILITY_HEADS)]
    if a == "clinic":
        val = "clinic"
    elif a == "store" and hs:
        val = ", ".join(dict(UTILITY_HEADS)[h] for h in hs)
        for i, h in enumerate(hs):
            con.execute("INSERT OR IGNORE INTO sanj_expense_head (key, name, seq, src, how, in_total, active, added_at, added_by) VALUES (?,?,?,?,?,1,1,?,?)",
                        (h, dict(UTILITY_HEADS)[h], 105 + i, "the store pays it (your word) — typed in its box", "typed in its box", stamp(), _who()))
    else:
        return _j(False, 400, message="Tick the ones the store pays, or say the clinic pays them.")
    con.execute("INSERT OR REPLACE INTO sanj_rev_setting (key, value, at, by_user) VALUES ('utilities', ?, ?, ?)", (val, stamp(), _who()))
    con.commit()
    return _j(True)


def paper(con, eid):
    from flask import send_file, abort
    r = con.execute("SELECT paper_path FROM sanj_expense WHERE id=?", (eid,)).fetchone() if has(con, "sanj_expense") else None
    if not r or not r[0]:
        abort(404)
    p = os.path.join(PAPERS, os.path.basename(r[0]))
    if not os.path.isfile(p):
        abort(404)
    return send_file(p, max_age=0)


def api_month(con):
    d = month_data(con, month_arg())
    if not d.get("ok"):
        return _j(False, 404, error="no_month")
    return _j(True, **{k: v for k, v in d.items() if k != "ok"})


def api_healthz(con):
    lv = con.execute("SELECT ym, figured_at FROM sanj_rev_month WHERE state='live' ORDER BY ym DESC LIMIT 1").fetchone() if has(con, "sanj_rev_month") else None
    return _j(True, kit=KIT, version=VERSION, live=lv[0] if lv else None, figured_at=lv[1] if lv else None)


# ---------------------------------------------------------------- mount
_user = {"u": None}


def _who():
    return _user["u"] or "manoj"


def closed():
    from flask import Response
    return Response("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><title>Not for this login</title>"
                    "<p style='font:16px system-ui;padding:24px'>This page is not for this login.", status=403, mimetype="text/html", headers={"Cache-Control": "no-store"})


def frame(fn, is_api=False):
    def w(*a, **kw):
        from flask import jsonify
        u, err = _require("checker")
        if err or not u or str(u.get("user") or "").lower() != "manoj":
            return (err or (jsonify(ok=False, error="not_permitted"), 403)) if is_api else closed()
        _user["u"] = u.get("user")
        try:
            con = _db()
            return fn(con, *a, **kw)
        except Exception as ex:                                           # noqa: BLE001 -- said on the page, never a crash
            if getattr(ex, "code", None) in (404,):
                raise
            print("sanjeevni_revenue %s: %r" % (fn.__name__, ex), file=sys.stderr)
            if is_api:
                return jsonify(ok=False, error="not_read", message=str(ex)[:200]), 503
            return shell("Sanjeevni revenue", "", "<section><h2>The figures could not be read just now.</h2><div class=sm>Please try again in a minute.</div></section>", code=503)
    w.__name__ = "s1720_" + fn.__name__
    return w


def init(app, db_getter, require_fn, unit="medical"):
    """Mounted at the end of sanjeevni_day.init (S1720); touches no database."""
    global _db, _require
    from flask import Blueprint
    _db, _require = db_getter, require_fn
    bp = Blueprint("sanjeevni_revenue_s1720", __name__)
    for p, fn, isapi, meth in (("", revenue_page, False, "GET"), ("/year", year_page, False, "GET"), ("/work", work_page, False, "GET"),
                               ("/expenses", expenses_page, False, "GET"), ("/settings", settings_page, False, "GET"),
                               ("/year.xlsx", year_xlsx, False, "GET"), ("/work.xlsx", work_xlsx, False, "GET"),
                               ("/api/month", api_month, True, "GET"), ("/api/healthz", api_healthz, True, "GET"),
                               ("/expenses/api/add", api_add, True, "POST"), ("/expenses/api/void", api_void, True, "POST"),
                               ("/expenses/api/utilities", api_utilities, True, "POST")):
        bp.add_url_rule(BASE + p, "s1720_" + fn.__name__, frame(fn, isapi), methods=[meth])
    bp.add_url_rule(BASE + "/expenses/paper/<int:eid>", "s1720_paper", frame(paper), methods=["GET"])
    app.register_blueprint(bp)
    return bp


# ---------------------------------------------------------------- the nightly (cron, 02:50 IST) and the installer's read-back
def main(argv):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("figure", "check", "reopen"))
    ap.add_argument("--month", default="")
    ap.add_argument("--db", default=os.path.join(HERE, "finance.db"))
    a = ap.parse_args(argv)
    con = sqlite3.connect(a.db, timeout=60, isolation_level=None)
    con.execute("PRAGMA busy_timeout = 60000")
    if a.cmd == "reopen":
        print("reopen %s: %s" % (a.month, "open again" if reopen(con, a.month) else "nothing to reopen"))
        return 0
    if a.cmd == "figure":
        if os.path.exists(os.path.join(HERE, "_off", KIT)):
            print("%s %s: off (%s)" % (stamp(), KIT, os.path.join(HERE, "_off", KIT)))
            return 0
        said = run(con)
        print("%s %s: %d month(s) figured%s" % (stamp(), KIT, len(said), ("; " + " | ".join(said)) if said else ""))
        return 0
    for r in con.execute("SELECT ym, state, net_sale_p, cost_sold_p, profit_sales_p, bills, days FROM sanj_rev_month ORDER BY ym"):
        print("%s %-6s net %s cost %s profit %s bills %d days %d" % (r[0], r[1], inr(r[2]), inr(r[3]), inr(r[4]), r[5], r[6]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
