#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""expense_feed.py -- S1741_EXPENSE_TABLE (the parent, session 828, 30-Dec-2026; D1768, plan S824_EXPENSE_SINGLE_SOURCE_PLAN).
ONE EXPENSE TABLE FOR THE ESTATE. His word 11:06, 30-Dec-2026: "all this expense data should be a single source for populating everywhere".

  finance.db, table expense_month: one row per (month, business, head). This file is its only writer; every page that shows an expense reads it.
    unit   clinic | sanjeevni | lab | dth
    basis  feed   read by itself from the page that owns it
           spread the owner's page spreads a yearly bill, a battery or a set-aside over its months
           std    a figure he set once, used until a bill or a feed replaces it
           wait   the owner's door is not made yet: no figure, and it says what it waits for
           part   S1746: a figure that is there but not whole yet (bills still missing); it is counted, and every page says so
           apart  shown, never in a month's net (construction, the DTH lab's own lines, equipment bought new)
    amount_p is NULL when there is no figure yet -- never 0 for 'not known'.

It never adds up another page's figures: each source below asks its owner for the month and writes the answer.
    salaries     the staff register's door (salary_door.month): a LOCKED month's base salaries, by business
    xray         the X-ray page's own costs (xray_place.month_costs) + the Scan App's /scanapp/xray/api/fy (films, machine, batteries), read here on
                 the server (F-2545). Its staff, electricity, cleaning and income tax are left out: they stand on their own lines.
    clinic_std   his two figures in the X-ray costs box: electricity and generator, cleaning
    petty        the petty book: each monthly payee; construction apart
    sanjeevni    the Sanjeevni Expenses page, head by head (sanjeevni_revenue.expenses)
    lab          NK's expenses sheet (lab_costs.month); its salaries give way to the register's from the first locked month on; its reagent figure is not taken
    lab_bills    S1746: NK's scanned bills in the pathology lane (lab_expense.month_bills): reagents, advertisements, any other
    lab_misc     S1746: what he types by hand on NK's My revenue page (lab_expense.misc; table lab_expense_entry)
    lab_out      S1748: what outside labs charge for the tests NK sends (lab_expense.outside): Agilus's own bills, then the rate of each test not on a bill
    procroom     the Scan App's /procroom/api/fy: the Procedure room's own 'Bought'
    lanes        the Scan App's /papers/api/lanes: a month's papers and repair jobs, paid or not (an expense belongs to the month it was made in)
    stationery   the Scan App's /stationery/api/month: a statement counts in the month its payment is recorded
                 (S1742's three doors; until they answer, these lines wait and carry no figure)

ONCE ONLY. The pathology lane's bills are NK's reagents (S1746, in place of the sheet's 53,700); what has its own line (waste, a machine's AMC) is left out of them. The
doctors' own papers and a repair done for Sanjeevni are kept apart: Sanjeevni's Expenses page is the one source of the store's expenses.

A MONTH'S EXPENSE COUNTS AGAINST THAT MONTH ONLY. Every run reads every month from April 2026; a source's rows of a month are replaced together. A source
that cannot be read leaves its rows as they were, and the run says so (table expense_run; the Net profit page shows it).

  python3 expense_feed.py read [--by night]     cron 02:56 IST (# S1741_EXPENSE_FEED); off: /root/finance/_off/S1741_EXPENSE_FEED
  python3 expense_feed.py show [--ym YYYY-MM]   the table in words (reads only)"""
import datetime as dt
import fcntl
import importlib.util
import json
import os
import re
import sqlite3
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
E = os.environ.get
KIT = "S1748_NK_OUTSIDE_LABS"
START = "2026-04"
DB = E("FINANCE_DB") or os.path.join(HERE, "finance.db")
REG_DB = E("FEED_REGISTER_DB") or "/root/staff_register/staff_register.db"
REG_PY = E("FEED_REGISTER_DOOR") or "/root/staff_register/salary_door.py"
WALK_PY = E("FEED_WALK_PY") or "/root/portal/login_walk.py"
SCAN = "/scanapp"
LOCK = E("FEED_LOCK") or "/tmp/s1741_feed.lock"
OFF = os.path.join(HERE, "_off", "S1741_EXPENSE_FEED")
UNITS = ("clinic", "sanjeevni", "lab", "dth")
MON = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
DDL = (
    "CREATE TABLE IF NOT EXISTS expense_month (ym TEXT NOT NULL, unit TEXT NOT NULL, head TEXT NOT NULL, name TEXT NOT NULL, amount_p INTEGER, "
    "basis TEXT NOT NULL, source TEXT NOT NULL, src TEXT NOT NULL, note TEXT NOT NULL DEFAULT '', locked INTEGER NOT NULL DEFAULT 0, read_at TEXT NOT NULL, "
    "PRIMARY KEY (ym, unit, head))",
    "CREATE TABLE IF NOT EXISTS expense_run (id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT NOT NULL, by_whom TEXT NOT NULL, secs REAL, rows INTEGER, "
    "failed TEXT NOT NULL DEFAULT '{}')",
    "CREATE TABLE IF NOT EXISTS lab_expense_entry (id INTEGER PRIMARY KEY AUTOINCREMENT, ym TEXT NOT NULL, kind TEXT NOT NULL, what TEXT NOT NULL DEFAULT '', "
    "amount_p INTEGER NOT NULL DEFAULT 0, who TEXT NOT NULL, at TEXT NOT NULL, gone_at TEXT, gone_by TEXT)",
    "CREATE TABLE IF NOT EXISTS lab_outside_month (ym TEXT NOT NULL, key TEXT NOT NULL, name TEXT NOT NULL, lab TEXT NOT NULL, n INTEGER NOT NULL, billed INTEGER NOT NULL, "
    "rate_p INTEGER, rate_from TEXT NOT NULL DEFAULT '', save_id TEXT NOT NULL DEFAULT '', PRIMARY KEY (ym, key))",
)


def now():
    return (dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)).replace(microsecond=0)


def today():
    v = E("FEED_TODAY")
    return dt.date.fromisoformat(v) if v else now().date()


def step(m, k):
    n = int(m[:4]) * 12 + int(m[5:7]) - 1 + k
    return "%04d-%02d" % (n // 12, n % 12 + 1)


def months():
    out, m, cur = [], START, today().isoformat()[:7]
    while m <= cur:
        out.append(m)
        m = step(m, 1)
    return out


def words(m):
    return "%s %s" % (MON[int(m[5:7]) - 1], m[:4])


def _p(rupees):
    return None if rupees is None else int(round(float(rupees) * 100))


def _rs(p):
    return "{:,}".format(int(round((p or 0) / 100.0)))


def row(unit, head, name, p, basis, source, note="", locked=0):
    return dict(unit=unit, head=head, name=name, amount_p=p, basis=basis, source=source, note=note, locked=locked)


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ---------------------------------------------------------------------------------------------- one run's shared readings
class Run:
    """What one run reads once and every month uses."""

    def __init__(self, con):
        self.con, self._scan, self._door, self._reg, self._w = con, {}, None, None, None

    def scan(self, door, m):
        """The Scan App's own door for the owner, for one month; None when it has no such door yet (404). Read with this machine's own short sign-in as
        the nightly login walk does (login_walk.get: GET only, sent to this host alone; the sign-in is never printed or kept)."""
        k = (door, m)
        if k not in self._scan:
            if self._scan.get((door, "gone")):
                return None
            if self._w is None:
                W = _load("s1741_walk", WALK_PY)
                self._w = (W, _load("s1741_sso", os.path.join(W.PORTAL, "clinic_sso.py")), W.store(), W.secret())
            W, sso, st, sec = self._w
            u = st["users"].get(W.OWNER) or {}
            code, _loc, body = W.get("%s%s?ym=%s" % (SCAN, door, m), sso.make_token(W.OWNER, u.get("role") or "doctor", int(st.get("epoch", 1)), sec, ttl=60))
            if code == 404:
                self._scan[(door, "gone")] = True
                return None
            if code != 200:
                raise RuntimeError("the Scan App's door answered %s" % code)
            d = json.loads(body)
            if not d.get("ok"):
                raise RuntimeError("the Scan App's door: %s" % (d.get("why") or "no answer"))
            self._scan[k] = d
        return self._scan[k]

    def scan_fy(self, door, m):
        """{ym: row} of the financial year that holds m; None when there is no such door."""
        d = self.scan(door, "%04d-04" % (int(m[:4]) - (int(m[5:7]) < 4)))
        return None if d is None else dict((r["ym"], r) for r in d["rows"])

    def salary(self, ym):
        if self._door is None:
            self._door = _load("s1741_salary_door", REG_PY)
            self._reg = sqlite3.connect("file:%s?mode=ro" % REG_DB, uri=True, timeout=20)
        d = self._door.month(self._reg, ym)
        if not d.get("ok"):
            raise RuntimeError("the register: %s" % (d.get("note") or d.get("error")))
        return d

    def first_locked(self):
        self.salary(START)
        return self._door.first_locked(self._reg)

    def close(self):
        if self._reg is not None:
            self._reg.close()


# ---------------------------------------------------------------------------------------------- the sources, one function each: (run, month) -> rows
REGISTER = "the staff register, the locked salary month"


def s_salaries(R, m):
    d, cur = R.salary(m), today().isoformat()[:7]
    if not d["locked"]:
        if m < (R.first_locked() or "9999"):
            n = "no salary month was locked in the register before %s" % (words(R.first_locked()) if R.first_locked() else "now")
        else:
            nx = step(m, 1)
            n = "locks from 1 %s" % MON[int(nx[5:7]) - 1] if m == cur else "%s is not locked yet" % words(m)
        return [row("clinic", "salaries", "Salaries — clinic staff", None, "feed", REGISTER, n)] + (
            [row("lab", "salaries", "Salaries — lab staff", None, "feed", REGISTER, n)] if m >= (R.first_locked() or "9999") else [])
    who = lambda u: " · ".join("%s %s" % (p["name"].split()[0], _rs(p["base_p"])) for p in d["people"] if p["unit"] == u)            # noqa: E731
    more = "" if d["adds_up"] else " · " + d["note"]
    # S1744 (his word 17:23, 30-Dec-2026): a person who works for all three is paid by the three, a third each, as the electricity is
    sh = int(d["units"].get("shared") or 0)
    third = [sh // 3 + (k < sh % 3) for k in range(3)]
    part = "".join(" · %s %s" % (p["name"].split()[0], _rs(p["base_p"] / 3.0)) for p in d["people"] if p["unit"] == "shared")
    part += " (shared, a third)" if part else ""
    out = [row("clinic", "salaries", "Salaries — clinic staff", d["units"]["clinic"] + third[0], "feed", REGISTER, who("clinic") + part + more, 1),
           row("lab", "salaries", "Salaries — lab staff", d["units"]["lab"] + third[1], "feed", REGISTER, who("lab") + part + more, 1)]
    if sh:
        out.append(row("sanjeevni", "salaries_shared", "Shared staff — Sanjeevni's part", third[2], "feed", REGISTER, part[3:], 1))
    if d["units"]["unplaced"]:
        out.append(row("clinic", "salaries_unplaced", "Salaries — not placed with a business yet", d["units"]["unplaced"], "feed", REGISTER, who("unplaced"), 1))
    return out


XPAGE = "the X-ray page, Income & costs"
XBILL = (("films", "xray_films", "films", "feed"), ("papers", "xray_papers", "papers marked for X-ray", "feed"),
         ("machines", "xray_machines", "machine", "spread"), ("batteries", "xray_batteries", "batteries", "spread"))
X_ELSEWHERE = ("Income tax", "Staff", "Electricity and generator", "Cleaning and maintenance")   # their own lines, or never a month's expense


def s_xray_bills(R, m):
    r = (R.scan_fy("/xray/api/fy", m) or {}).get(m)
    if r is None:
        raise RuntimeError("the Scan App's X-ray door has no row for %s" % words(m))
    return [row("clinic", h, n, _p(r[k]), b, "the Scan App's X-ray costs, read by the X-ray page") for k, h, n, b in XBILL]


def s_xray_page(R, m):
    import xray_place as X                                                # noqa: PLC0415
    import clinic_lists as CL                                             # noqa: PLC0415
    S = X.cost_settings(R.con)
    if not S.get("ok"):
        raise RuntimeError("his X-ray settings could not be read")
    e = X.income_month(R.con, CL, m, today())
    v, f, _notes = X.month_costs(S, X._revenue(R.con), m, e["n"] if e else None)
    out, odd = [], 0
    for label, tag, rs, _muted in v + f:
        if str(tag).startswith("bill:") or label.startswith(X_ELSEWHERE):
            continue
        if label.startswith("Envelopes"):
            known = "no X-ray count" not in label and "not set" not in label
            out.append(row("clinic", "xray_envelopes", "envelopes", _p(rs) if known else None, "std", XPAGE, label.partition(" · ")[2]))
        elif label.startswith("Replacement fund"):
            out.append(row("clinic", "xray_fund", "replacement fund", _p(rs), "spread", XPAGE, label.partition(" · ")[2]))
        elif "paid back with interest" in label or label.startswith("Bought once"):
            if rs:
                out.append(row("clinic", "xray_payback", "the machine paid back", _p(rs), "spread", XPAGE, label))
        elif rs:                                                          # a line of his X-ray page this file does not know: counted, and named
            odd += 1
            out.append(row("clinic", "xray_more%d" % odd, label.partition(" · ")[0], _p(rs), "std", XPAGE, label))
    return out


def s_clinic_std(R, m):
    import xray_place as X                                                # noqa: PLC0415
    S = X.cost_settings(R.con)
    if not S.get("ok"):
        raise RuntimeError("his X-ray settings could not be read")
    src = "your figure in the X-ray costs box"
    return [row("clinic", "power", "Electricity and generator", _p(S["power_month"]), "std", src, "until the two electricity bills on the packs shelf are read"),
            row("clinic", "clean", "Cleaning and maintenance", _p(S["clean_month"]), "std", src)]


def s_petty(R, m):
    c, cur, out = R.con, today().isoformat()[:7], []
    first = (c.execute("SELECT MIN(entry_date) FROM petty_entry").fetchone()[0] or "9999")[:7]
    got = dict((r[0], int(r[1])) for r in c.execute("SELECT party, SUM(amount_p) FROM petty_entry WHERE kind='pay' AND void_at='' AND substr(entry_date,1,7)=? GROUP BY party", (m,)))
    for code, nm, what in c.execute("SELECT code, name, what_en FROM petty_payee WHERE head='monthly' ORDER BY sort, code").fetchall():
        p = got.get(code)
        n = "" if p is not None else ("the petty book begins in %s" % words(first)) if m < first else "not paid in the book yet" if m == cur else "no payment in the book"
        if p is None and first <= m < cur:
            p = 0
        out.append(row("clinic", "petty_" + code, "%s — %s" % (nm, what or "monthly"), p, "feed", "the petty book, monthly payee", n))
    con_ = [r[0] for r in c.execute("SELECT code FROM petty_payee WHERE head='construction'")]
    oth = got.get("other", 0)
    out.append(row("clinic", "construction", "Construction payments", sum(got.get(k, 0) for k in con_), "apart", "the petty book",
                   ("payments to others by name ₹ %s are not in it" % _rs(oth)) if oth else ""))
    return out


def s_sanjeevni(R, m):
    import sanjeevni_revenue as SR                                        # noqa: PLC0415
    e, out = SR.expenses(R.con, m), []
    for k, h in e["by"].items():
        L = h.get("lines") or []
        if k == "salaries":
            b, n = "feed", " · ".join("%s %s" % (str(x.get("what") or "").partition(" · ")[0], _rs(x["p"])) for x in L)
        elif k in ("gst", "stationery") and L and all(x.get("auto") for x in L):
            b, n = "std", h.get("src") or ""
        else:
            b = "spread" if any(int(x.get("spread") or 1) > 1 or x.get("back") for x in L) else "feed"
            n = " · ".join(sorted(set(str(x.get("what") or "") for x in L)))
        out.append(row("sanjeevni", k, h["name"], int(round(h["p"])), b if h["in_total"] else "apart", "the Sanjeevni Expenses page", n[:240]))
    if abs(sum(r["amount_p"] for r in out if r["basis"] != "apart") - e["total_p"]) > 50 * max(len(out), 1):
        raise RuntimeError("its heads do not add up to its own total")
    return out


def s_lab(R, m):
    import lab_masters_page as P                                          # noqa: PLC0415
    import lab_costs as L                                                 # noqa: PLC0415
    keep = P._fin_db
    c = P.con_ro()
    try:
        P._fin_db = lambda: R.con                                         # noqa: E731 -- the bank's lines, from this run's own connection
        d = L.month(c, m)
    finally:
        P._fin_db = keep
        c.close()
    out, first = [], R.first_locked() or "9999"
    for h in d["heads"]:
        if h["id"] == "sal":
            if m < first:                                                 # before the first locked month: the sheet's own figure stands
                out.append(row("lab", "salaries", "Salaries — lab staff", _p(h["amount"]), h["basis"], "NK's expenses sheet",
                               "the sheet's figure: the register's locked months begin in %s" % words(first)))
            continue
        if h["id"] == "reag":                                             # S1746: the scanned bills (lab_bills) stand here now
            continue
        dth = h["lab"] == "DTH"
        out.append(row("dth" if dth else "lab", h["id"], h["name"], _p(h["amount"]), "apart" if dth else h["basis"], "NK's expenses sheet", h["note"]))
    return out


def s_lab_bills(R, m):
    import lab_expense as X                                               # noqa: PLC0415
    return X.month_bills(R, m)


def s_lab_out(R, m):
    import lab_expense as X                                               # noqa: PLC0415
    return X.outside(R, m)


def s_lab_misc(R, m):
    import lab_expense as X                                               # noqa: PLC0415
    return X.misc(R, m)


WAITS = "to come from the Scan App: its monthly totals are being added there"
PROC, LANES, STAT = "Procedure room — Fibrecast and consumables bought", "the Scan App's papers and repair jobs of the month", "the Scan App's statements, in the month the payment is recorded"


def s_procroom(R, m):
    d, src = R.scan_fy("/procroom/api/fy", m), "the Scan App's Procedure room"
    if d is None:
        return [row("clinic", "procroom", PROC, None, "wait", src, WAITS)]
    r = d.get(m)
    if r is None:
        raise RuntimeError("the Procedure room's door has no row for %s" % words(m))
    k = int(r.get("no_rate") or 0)
    return [row("clinic", "procroom", PROC, int(r["bought_p"]), "feed", src, ("%d slip%s with a rate still to come" % (k, "" if k == 1 else "s")) if k else "")]


def s_lanes(R, m):
    d = R.scan("/papers/api/lanes", m)
    if d is None:
        return [row("clinic", "lanes", "Clinic consumables · repair & maintenance", None, "wait", LANES, WAITS)]
    by, out, seen = dict(((x["lane"], x["unit"]), x) for x in d["lanes"]), [], set()

    def tot(lane, unit):
        seen.add((lane, unit))
        x = by.get((lane, unit)) or {}
        n = []
        if x.get("unpaid_p"):
            n.append("₹ %s of it not paid yet" % _rs(x["unpaid_p"]))
        if x.get("no_amount"):
            n.append("%d with no amount read yet" % x["no_amount"])
        return int(x.get("paid_p") or 0) + int(x.get("unpaid_p") or 0), " · ".join(n)
    left = sum(int(x["paid_p"]) + int(x["unpaid_p"]) for x in d.get("apart") or [] if x["lane"] == "to_sort")
    for lane, unit, head, name in (("consumables", "clinic", "lane_consumables", "consumables"), ("repair_maintenance", "clinic", "lane_repair", "repair & maintenance"),
                                   ("stationery", "clinic", "stationery_papers", "from other shops")):
        p, n = tot(lane, unit)
        if head == "lane_consumables" and left:
            n = (n + " · " if n else "") + "papers of ₹ %s are not sorted yet, so not in it" % _rs(left)
        out.append(row("clinic", head, name, p, "feed", LANES, n))
    p, n = tot("repair_maintenance", "lab")
    out.append(row("lab", "lane_repair", "repairs of the lab", p, "feed", LANES, n))
    seen.add(("pathology", "lab"))                                       # S1746: NK reads these bills itself (lab_bills)
    own = sum(int(x["paid_p"]) + int(x["unpaid_p"]) for k, x in by.items() if k[1] in ("mk", "bhawna"))
    seen |= set(k for k in by if k[1] in ("mk", "bhawna"))
    out.append(row("clinic", "doctors_own", "The doctors' own papers", own, "apart", LANES, ("the doctors' own papers ₹ %s" % _rs(own)) if own else ""))
    p, n = tot("repair_maintenance", "sanjeevni")
    out.append(row("sanjeevni", "lane_repair", "Repairs done for Sanjeevni", p, "apart", LANES, ("repairs done for the store ₹ %s: type them on its Expenses page if it paid" % _rs(p)) if p else ""))
    for i, k in enumerate(sorted(set(by) - seen)):                        # a lane this file does not know: counted where it belongs, and named
        x = by[k]
        out.append(row(k[1] if k[1] in ("clinic", "lab") else "clinic", "lane_more%d" % (i + 1), k[0].replace("_", " "), int(x["paid_p"]) + int(x["unpaid_p"]),
                       "feed" if k[1] in ("clinic", "lab") else "apart", LANES))
    return out


def s_stationery(R, m):
    d = R.scan("/stationery/api/month", m)
    if d is None:
        return [row("clinic", "stationery", "Stationery", None, "wait", STAT, WAITS)]
    out = []
    for unit in ("clinic", "lab"):
        mine, due = [x for x in d["rows"] if x["unit"] == unit], sum(int(x.get("due_p") or 0) for x in d.get("waiting") or [] if x["unit"] == unit)
        n = " · ".join("%s, %s" % (x["supplier"], words(x["statement"]) if re.match(r"^20\d\d-\d\d$", str(x["statement"] or "")) else x["statement"]) for x in mine)
        if any(x.get("basis") == "part" for x in mine):
            n += " · some rates are still to come"
        if due and m == today().isoformat()[:7]:
            n = (n + " · " if n else "") + "statements of ₹ %s wait for their payment" % _rs(due)
        out.append(row(unit, "stationery", "statements paid" if unit == "clinic" else "Stationery", sum(int(x["paid_p"]) for x in mine), "feed", STAT, n[:240]))
    return out


SOURCES = (("salaries", "The staff register", s_salaries), ("xray_bills", "The Scan App's X-ray costs", s_xray_bills), ("xray_page", "The X-ray page", s_xray_page),
           ("clinic_std", "Your clinic figures", s_clinic_std), ("petty", "The petty book", s_petty), ("sanjeevni", "The Sanjeevni Expenses page", s_sanjeevni),
           ("lab", "NK's expenses sheet", s_lab), ("lab_bills", "NK's scanned bills", s_lab_bills), ("lab_misc", "NK's typed expenses", s_lab_misc),
           ("lab_out", "NK's tests sent to outside labs", s_lab_out),
           ("procroom", "The Procedure room", s_procroom), ("lanes", "The scanned papers and repairs", s_lanes),
           ("stationery", "The stationery statements", s_stationery))


# ---------------------------------------------------------------------------------------------- the reading and the writing
SCAN_SAID = ("lanes", "stationery", "procroom")                            # sources whose small print a grouped line shows


def connect(path=None):
    c = sqlite3.connect(path or DB, timeout=60, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA busy_timeout = 60000")
    return c


def ensure(c):
    for q in DDL:
        c.execute(q)


def read_all(by="night", path=None, only=None, ms=None, wait=0):
    """only / ms (S1746): these sources, these months alone -- a tap on a page; the night's record in expense_run stays as it is. wait: seconds for another reading to end.
    Every month from every source, then one short write. -> {ok, at, rows, failed: {source: why}, secs}; ok False with 'busy' when another run is on."""
    t0 = time.time()
    lk = open(LOCK, "a")
    while True:
        try:
            fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
            break
        except OSError:
            if time.time() - t0 >= wait:
                lk.close()
                return dict(ok=False, error="busy")
            time.sleep(0.3)
    c = connect(path)
    R, got, failed = Run(c), {}, {}
    try:
        for src, _label, fn in SOURCES:
            if only and src not in only:
                continue
            for m in ms or months():
                try:
                    got[(src, m)] = fn(R, m)
                except Exception as ex:                                   # noqa: BLE001 -- that source's rows stay as they were, and the run says so
                    failed.setdefault(src, "%s%s" % (("%s: " % words(m)) if src in [k[0] for k in got] else "", (str(ex) or type(ex).__name__)[:160]))
        if c.in_transaction:
            c.execute("COMMIT")
        at, n = now().strftime("%Y-%m-%d %H:%M:%S"), 0
        ensure(c)
        c.execute("BEGIN IMMEDIATE")
        try:
            for (src, m), rows in got.items():
                c.execute("DELETE FROM expense_month WHERE ym=? AND src=?", (m, src))
            for (src, m), rows in got.items():
                for r in rows:
                    c.execute("INSERT OR REPLACE INTO expense_month (ym, unit, head, name, amount_p, basis, source, src, note, locked, read_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                              (m, r["unit"], r["head"], r["name"], r["amount_p"], r["basis"], r["source"], src, r["note"], r["locked"], at))
                    n += 1
            secs = round(time.time() - t0, 1)
            if not only:
                c.execute("INSERT INTO expense_run (at, by_whom, secs, rows, failed) VALUES (?,?,?,?,?)", (at, by, secs, n, json.dumps(failed, ensure_ascii=False)))
            c.execute("DELETE FROM expense_run WHERE id <= (SELECT MAX(id) FROM expense_run) - 400")
            c.execute("COMMIT")
        except Exception:
            c.execute("ROLLBACK")
            raise
    finally:
        R.close()
        c.close()
        lk.close()
    return dict(ok=True, at=at, rows=n, failed=failed, secs=secs)


def last_run(con):
    try:
        r = con.execute("SELECT at, by_whom, secs, rows, failed FROM expense_run ORDER BY id DESC LIMIT 1").fetchone()
    except sqlite3.OperationalError:
        return None
    return dict(at=r[0], by=r[1], secs=r[2], rows=r[3], failed=json.loads(r[4] or "{}")) if r else None


def month_rows(con, m):
    """THE reader every page uses: {(unit, head): row} of one month; {} before the first run."""
    cols = ("unit", "head", "name", "amount_p", "basis", "source", "src", "note", "locked", "read_at")
    try:
        return dict(((r[0], r[1]), dict(zip(cols, r))) for r in con.execute("SELECT %s FROM expense_month WHERE ym=? ORDER BY rowid" % ", ".join(cols), (m,)))
    except sqlite3.OperationalError:
        return {}


def main(argv):
    if argv[:1] == ["read"]:
        if os.path.exists(OFF):
            print("%s %s: off (%s)" % (now(), KIT, OFF))
            return 0
        d = read_all(argv[2] if argv[1:2] == ["--by"] and len(argv) > 2 else "night")
        if not d["ok"]:
            print("%s %s: another reading is on" % (now(), KIT))
            return 0
        print("%s %s: %d rows, %d months, %.1f s%s" % (d["at"], KIT, d["rows"], len(months()), d["secs"], "".join(" | NOT READ %s: %s" % x for x in sorted(d["failed"].items()))))
        return 1 if d["failed"] else 0
    if argv[:1] == ["show"]:
        c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
        for m in ([argv[2]] if argv[1:2] == ["--ym"] and len(argv) > 2 else months()):
            for (u, h), r in sorted(month_rows(c, m).items()):
                print("%s %-9s %-18s %10s %-6s %s" % (m, u, h, "-" if r["amount_p"] is None else _rs(r["amount_p"]), r["basis"], r["note"][:90]))
        print(last_run(c))
        return 0
    print(__doc__.split("\n")[0])
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
