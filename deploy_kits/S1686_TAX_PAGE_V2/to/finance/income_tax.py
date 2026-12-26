#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""income_tax.py -- kit S1280_INCOME_TAX_PAGE (the parent, S693, 13-Dec-2026). NEW.

THE OWNER, 13-Dec-2026 (his rulings, memory areas/income-tax.md; his FINAL on mock-up 1s71bDmJMPRyckgMd2v4SV, "looks okay"
20:31 IST): ONE page, his alone (login manoj), in English -- advance tax for the three persons he files for (himself, the HUF,
Dr Bhawna), the accountants' monthly accounts, the CA's figures, his payments, the nudges, and the tax files kept per person
per year.

THE FLOW (his words): the accountants do the entries and make the accounts; the CA (Harshit Goyal) reviews them and sends him
the amounts; he deposits on the Income Tax site and marks it paid here (account, date, amount; challan optional).
  - Advance tax, Income-tax Act 2025 s.408 (Tax Year 2026-27 on): 15-Jun 15% . 15-Sep 45% . 15-Dec 75% . 15-Mar 100%.
    His own income is presumptive (s.58(2), old 44ADA): the CA may choose one payment by 15-Mar -- the card says so.
  - Accountants: nudged every month from the 10th of the next month until he marks that month's accounts received; in a
    due month (Jun/Sep/Dec/Mar) the previous month's entries by the 5th and the data to the CA -- nudged from the 1st.
  - CA: in a due month on the 7th, the 9th, then daily; stops when he presses "CA's figure received" (or marks paid).
  - Him: once a CA figure is in, a reminder each day until marked paid; red on the page after the due date.
  - WhatsApp to the accountants and the CA goes through the reception phone's queue -- Sanjeevni's S1261 door
    (reception_phone_queue.queue, kind 'tax', caller 'income_tax'; PLANNED on the board, planned_S693_tax). Their numbers
    are typed once by him on this page (settings tax.*); none in canon or the repository. His own reminder: ntfy (as GST's).

WHAT IT WRITES: its own tax_* tables in finance.db (made on the first request, F-303) and settings 'tax.*'; the files under
TAX_FILES (default /root/wa/casepack/tax_files -- inside the tree the nightly encrypted state backup carries). Nothing else.
Paths: /finance/packs/tax (unit 'packs' at the front gate; inside, ONLY manoj -- every other login 403).

    python3 income_tax.py --daily [--db <finance.db>] [--today YYYY-MM-DD] [--dry]   cron 10:00 (# S1280_TAX_DAILY)
Off: /root/finance/_off/ALL_OFF (the cron line checks it). No patient data anywhere here.
"""
import datetime as dt
import importlib.util
import json
import os
import re
import sqlite3
import sys
import zipfile

from flask import Blueprint, Response, jsonify, request, send_file

KIT = "S1280_INCOME_TAX_PAGE"
VERSION = "S1686"  # S1280 + S1294 (the e-Pay Tax pre-login link) + S1319 (Save as paid once; a not-yet-open instalment twice; undo on the strip)
#                   + S1610 (25-Dec-2026, his "Yes" 09:38: the CA's zip filed by person / year / kind; the returns card; the ITR nudges)
#                   + S1686 (26-Dec-2026, his FINAL 21:24 on mock-up v4, S799_TAX_PAGE_V2_PLAN: the page rebuilt -- one header line with
#                     Portal / pay / Related pages, ONE advance-tax table, the 12-month strip, Returns / Tax documents / People folded to one
#                     line each, How it works at the end; api/state gains what the screen needs (F-2495: a past year shows counts only);
#                     every door and the daily run unchanged)
bp = Blueprint("income_tax_s1280", __name__)
_db = None
_require = None
UNIT = "packs"
OWNER = "manoj"
BASE = "/finance/packs/tax"
HERE = os.path.dirname(os.path.abspath(__file__))
FILES_DIR = os.environ.get("TAX_FILES", "/root/wa/casepack/tax_files")
PAY_URL = "https://www.incometax.gov.in/iec/foportal/"
EPAY_URL = "https://eportal.incometax.gov.in/iec/foservices/#/tin/pre-login/e-pay-tax-prelogin/user-details"  # S1294: his 23:19 13-Dec -- e-Pay Tax without logging in
PORTAL = "/portal"
UPLOAD_MAX_BYTES = 12 * 1024 * 1024
UPLOAD_EXT = (".pdf", ".jpg", ".jpeg", ".png", ".xls", ".xlsx", ".json", ".txt", ".zip", ".doc", ".docx")
ZIP_MAX_BYTES = 150 * 1024 * 1024    # S1610: the CA's zip (his three were 30-40 MB)
ZIP_MAX_ENTRIES = 600
ZIP_MAX_TOTAL = 400 * 1024 * 1024
# S1610: the returns. All three file ITR-3, no audit (the AY 2026-27 acknowledgements): due 31 August (Finance Act 2026); a
# belated return to 31 December. The nudges start with FY 2026-27 (due 31-Aug-2027); 2025-26 was filed on 26-Aug-2026.
ITR_DUE_MD = (8, 31)
ITR_FORM = "ITR-3"
ITR_FIRST_TY = 2026
ITR_CA_DAYS = ((7, 1), (8, 1), (8, 15))   # then daily from 25-Aug to the due date, and after it to 31-Dec
ITR_DAILY_FROM = (8, 25)
HOUR = "10:00"
NTFY_TITLE = "Advance tax"
CA_OVERDUE_DAYS = 21                 # the CA is nudged daily for an overdue instalment this long, then only the owner is reminded (review 4)

PERSONS = (
    ("manoj", "Dr Manoj Agarwal", "Professional income · presumptive (s.58(2), old 44ADA): the CA may choose one payment by 15-Mar"),
    ("huf", "Manoj Kumar Agarwal HUF", "HUF · Sanjeevni Medicos"),
    ("bhawna", "Dr Bhawna Agarwal", "Individual"),
)
PERSON_NAME = {c: n for c, n, _b in PERSONS}
ACCOUNTS = (("yes", "Yes Bank savings"), ("icici", "ICICI savings"))
ACCOUNT_NAME = dict(ACCOUNTS)
INST = ((1, 6, 15, 15), (2, 9, 15, 45), (3, 12, 15, 75), (4, 3, 15, 100))      # n, month, day, cumulative %
DUE_MONTHS = (6, 9, 12, 3)
FILE_KINDS = (("computation", "Computation"), ("itr", "ITR filed + ack"), ("26as", "26AS / AIS"),
              ("advance", "Advance tax paid"), ("selfassess", "Self-assessment"), ("notice", "Notices / audit"))
FILE_KIND_LABEL = dict(FILE_KINDS)
CONTACTS = (("acct1", "Accountant 1", "Hemant Maurya"), ("acct2", "Accountant 2", ""), ("ca", "Chartered Accountant", "CA Harshit Goyal"))
MON = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
KEY_RE = re.compile(r"^(manoj|huf|bhawna):(20\d\d):([1-4])$")
FY_RE = re.compile(r"^(20\d\d)-(\d\d)$")


def _fy_ok(fy):
    m = FY_RE.match(str(fy or ""))
    return bool(m) and int(m.group(2)) == (int(m.group(1)) + 1) % 100
DAY_RE = re.compile(r"^20\d\d-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$")
YM_RE = re.compile(r"^20\d\d-(0[1-9]|1[0-2])$")


# ============================================================================================ mount
def init(app, db_getter, require_fn, audit_fn=None, unit="packs"):
    """Mount only; touches no database (F-303). audit_fn is accepted for the common mount shape; the module keeps its own log."""
    global _db, _require, UNIT
    _db, _require, UNIT = db_getter, require_fn, unit
    app.register_blueprint(bp)
    return bp


# ============================================================================================ small things
def _now():
    """IST, whatever the box's own zone; TAX_NOW pins it for the walk."""
    v = os.environ.get("TAX_NOW", "")
    if v:
        try:
            return dt.datetime.fromisoformat(v)
        except ValueError:
            pass
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=5, minutes=30)).replace(tzinfo=None, microsecond=0)


def _today():
    return _now().date()


def _stamp():
    return _now().isoformat(sep=" ", timespec="seconds")


def _esc(s):
    return (str(s if s is not None else "").replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;").replace("'", "&#39;"))


def _dmy(d):
    try:
        return dt.date.fromisoformat(str(d)[:10]).strftime("%d-%b-%Y")
    except (TypeError, ValueError):
        return str(d or "")


def _dm(d):
    try:
        return dt.date.fromisoformat(str(d)[:10]).strftime("%d-%b")
    except (TypeError, ValueError):
        return str(d or "")


def _inr(p):
    """Paise -> '1,23,456' (Indian grouping); '' for none."""
    if p is None:
        return ""
    v = str(int(round(abs(int(p)) / 100.0)))
    if len(v) > 3:
        h, t = v[:-3], v[-3:]
        parts = []
        while len(h) > 2:
            parts.insert(0, h[-2:])
            h = h[:-2]
        if h:
            parts.insert(0, h)
        v = ",".join(parts) + "," + t
    return ("-" if int(p) < 0 else "") + v


def _paise(text):
    """'1,25,000' / '125000.50' / 'Rs 1,25,000' -> paise, or None when not a number."""
    s = re.sub(r"[^\d.]", "", str(text or ""))
    if not s or s.count(".") > 1 or s == ".":
        return None
    try:
        return int(round(float(s) * 100))
    except ValueError:
        return None


def _who(u):
    return (u or {}).get("user") or (u or {}).get("username") or ""


def _setting(con, key, default=""):
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
        return r[0] if r and r[0] is not None else default
    except sqlite3.Error:
        return default


def _set_setting(con, key, value):
    if con.execute("UPDATE setting SET value=? WHERE key=?", (str(value), key)).rowcount == 0:
        con.execute("INSERT INTO setting (key, value) VALUES (?,?)", (key, str(value)))


def _digits(phone):
    d = re.sub(r"\D", "", str(phone or ""))
    if len(d) == 10:
        d = "91" + d
    elif len(d) == 11 and d.startswith("0"):
        d = "91" + d[1:]
    return d if 12 <= len(d) <= 15 else ""


def _month_name(ym):
    try:
        return "%s %s" % (MONTHS[int(ym[5:7]) - 1], ym[:4])
    except (TypeError, ValueError, IndexError):
        return str(ym)


def _ym_add(ym, k):
    y, m = int(ym[:4]), int(ym[5:7])
    m += k
    y += (m - 1) // 12
    m = (m - 1) % 12 + 1
    return "%04d-%02d" % (y, m)


def _con_own(db_path=None):
    con = sqlite3.connect(db_path or os.environ.get("FINANCE_DB") or os.path.join(HERE, "finance.db"), timeout=30)
    con.row_factory = sqlite3.Row
    return con


# ============================================================================================ the tables
def ensure(con):
    con.execute("CREATE TABLE IF NOT EXISTS tax_inst (key TEXT PRIMARY KEY, person TEXT NOT NULL, ty INTEGER NOT NULL, n INTEGER NOT NULL, "
                "ca_amount_p INTEGER, ca_at TEXT, ca_by TEXT, paid_date TEXT, paid_account TEXT, paid_amount_p INTEGER, paid_at TEXT, "
                "paid_by TEXT, note TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS tax_month (ym TEXT PRIMARY KEY, received_at TEXT, received_by TEXT, note TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS tax_file (id INTEGER PRIMARY KEY, person TEXT NOT NULL, fy TEXT NOT NULL, kind TEXT NOT NULL, "
                "name TEXT NOT NULL, path TEXT NOT NULL, bytes INTEGER, added_at TEXT, added_by TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS tax_nudge (id INTEGER PRIMARY KEY, day TEXT NOT NULL, who TEXT NOT NULL, ref TEXT, how TEXT, "
                "status TEXT, note TEXT, at TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS tax_log (id INTEGER PRIMARY KEY, at TEXT, what TEXT, who TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS tax_itr (key TEXT PRIMARY KEY, person TEXT NOT NULL, fy TEXT NOT NULL, filed_date TEXT, "
                "at TEXT, by_whom TEXT)")                                     # S1610


def _log(con, what, who):
    con.execute("INSERT INTO tax_log (at, what, who) VALUES (?,?,?)", (_stamp(), what, who))


# ============================================================================================ the calendar
def ty_of(d):
    """The tax year a date falls in: 2026 for 01-Apr-2026 .. 31-Mar-2027."""
    return d.year if d.month >= 4 else d.year - 1


def fy_label(ty):
    return "%d-%02d" % (ty, (ty + 1) % 100)


def instalments(ty):
    out = []
    for n, m, d, pct in INST:
        due = dt.date(ty + (1 if m < 4 else 0), m, d)
        out.append(dict(n=n, due=due.isoformat(), pct=pct, label="%s · %d%%" % (_dm(due), pct),
                        opens=dt.date(due.year, due.month, 1).isoformat()))
    return out


def inst_key(person, ty, n):
    return "%s:%d:%d" % (person, ty, n)


def _inst_rows(con, ty):
    rows = {}
    for r in con.execute("SELECT * FROM tax_inst WHERE ty IN (?,?,?)", (ty - 1, ty, ty + 1)):
        rows[r["key"]] = dict(r)
    return rows


def _nudges(con, since):
    out = {}
    for r in con.execute("SELECT day, who, ref, status FROM tax_nudge WHERE day>=? ORDER BY id", (since,)):
        out.setdefault((r["who"], r["ref"] or ""), []).append((r["day"], r["status"]))
    return out


def since_of(con):
    """The day this page began (setting tax.since, set by the kit's data step). Instalments and months that were due before it and
    carry no mark are 'before this page' -- shown grey, never overdue, never nudged."""
    v = str(_setting(con, "tax.since", "") or "")[:10]
    return v if DAY_RE.match(v) else ""


def person_view(con, code, today, rows, nudges, since=""):
    """One person's card: this instalment (the first unpaid one that is due or overdue, else the next), the four-date strip."""
    ty = ty_of(today)
    strip, cur, overdue, carried = [], None, None, []
    for ty_i in (ty - 1, ty, ty + 1):
        for it in instalments(ty_i):
            k = inst_key(code, ty_i, it["n"])
            r = rows.get(k) or {}
            paid = bool(r.get("paid_date"))
            ca = r.get("ca_amount_p")
            if paid:
                state, words, tone = "paid", "paid ✓", "ok"
            elif since and it["due"] < since and ca is None:
                state, words, tone = "old", "before this page", "grey"
            elif it["due"] < today.isoformat():
                state, words, tone = "over", "overdue", "red"
            elif ca is not None:
                state, words, tone = "topay", "to pay", "amber"
            elif it["opens"] <= today.isoformat():
                state, words, tone = "await", "awaiting CA", "red" if today.day > 9 else "amber"
            else:
                state, words, tone = "later", "later", "grey"
            e = dict(it, key=k, ty=ty_i, state=state, words=words, tone=tone, paid=paid, ca_amount_p=ca,
                     ca_at=r.get("ca_at"), paid_date=r.get("paid_date"), paid_account=r.get("paid_account"),
                     paid_amount_p=r.get("paid_amount_p"))
            if ty_i == ty:
                strip.append(e)
            elif ty_i < ty and state == "over":
                carried.append(e)                                      # last year's, still unpaid: stays in view until paid (review 1)
            if cur is None and not paid and state != "old" and it["due"] >= today.isoformat():
                cur = e
            if overdue is None and state == "over" and ty_i <= ty:
                overdue = e
    strip = carried + strip
    cur = overdue or cur or strip[-1]
    ca_nudged = [d for d, st in nudges.get(("ca", ""), []) if d >= cur["opens"] and st in ("queued", "sent")]
    if cur["state"] == "paid":
        status = "Paid %s · %s" % (_dm(cur["paid_date"]), ACCOUNT_NAME.get(cur["paid_account"], cur["paid_account"] or ""))
        bg, fg = "#E8F3EC", "#2E5E3F"
    elif cur["ca_amount_p"] is not None:
        status = "CA figure received %s · not paid yet" % _dm(cur["ca_at"])
        bg, fg = ("#FDEFEE", "#B42318") if cur["state"] == "over" else ("#FFF6E5", "#8A5300")
    elif cur["state"] == "later":
        status = "Not open yet · opens %s" % _dmy(cur["opens"])
        bg, fg = "#F5F7F9", "#5A6573"
    else:
        if ca_nudged:
            status = "Awaiting the CA · nudged " + ", ".join(_dm(d) for d in ca_nudged[:2]) + (", daily since" if len(ca_nudged) > 2 else "")
        else:
            status = "Awaiting the CA" + (" · nudges from the 7th" if today.day < 7 else "")
        bg, fg = ("#FDEFEE", "#B42318") if cur["state"] == "over" or today.day > 9 else ("#FFF6E5", "#8A5300")
    amount = ("₹ " + _inr(cur["paid_amount_p"])) if cur["paid"] else (("₹ " + _inr(cur["ca_amount_p"])) if cur["ca_amount_p"] is not None else "awaiting CA")
    return dict(code=code, name=PERSON_NAME[code], basis=[b for c, _n, b in PERSONS if c == code][0], cur=cur, strip=strip,
                status=status, bg=bg, fg=fg, amount=amount,
                head="%s instalment · %d%% of the year" % (_dm(cur["due"]), cur["pct"]))


def months_view(con, today, since=""):
    """The accountants' strip: every month of this tax year up to the last finished one."""
    ty = ty_of(today)
    first = "%d-04" % ty
    last = _ym_add(today.strftime("%Y-%m"), -1)
    if last < first:
        first = "%d-04" % (ty - 1)
    rec = {r["ym"]: dict(r) for r in con.execute("SELECT * FROM tax_month WHERE ym>=?", (_ym_add(first, -14),))}
    if since:                                                          # review 2: an earlier month still owed stays on the strip
        m = _ym_add(first, -1)
        while m >= _ym_add(since[:7], -1):
            nxt = _ym_add(m, 1)
            start = nxt + ("-01" if int(nxt[5:7]) in DUE_MONTHS else "-10")
            if start >= since and not (rec.get(m) or {}).get("received_at"):
                first = m
            m = _ym_add(m, -1)
    out, ym = [], first
    while ym <= last:
        nxt = _ym_add(ym, 1)
        due_m = int(nxt[5:7]) in DUE_MONTHS
        start = nxt + ("-01" if due_m else "-10")
        r = rec.get(ym)
        if r and r.get("received_at"):
            state, words = "ok", "%s ✓ received %s" % (MON[int(ym[5:7]) - 1], _dm(r["received_at"]))
            if due_m:
                words = "%s entries ✓ updated %s · with the CA" % (MON[int(ym[5:7]) - 1], _dm(r["received_at"]))
        elif since and start < since:
            state, words = "old", "%s · before this page" % MON[int(ym[5:7]) - 1]
        elif today.isoformat() >= start:
            state = "nudge"
            words = "%s · nudged since %s" % (MON[int(ym[5:7]) - 1], _dm(start)) + (" (by the 5th, then to the CA)" if due_m else "")
        else:
            state, words = "wait", "%s · nudges start %s" % (MON[int(ym[5:7]) - 1], _dm(start))
        out.append(dict(ym=ym, name=_month_name(ym), state=state, words=words, due_month=due_m, start=start))
        ym = nxt
    return out


def contacts_view(con):
    out = []
    for code, label, dname in CONTACTS:
        name = _setting(con, "tax.%s_name" % code, "") or dname
        num = _digits(_setting(con, "tax.%s_wa" % code, ""))
        src = "page"
        if not num and code == "acct1":
            num = _digits(_setting(con, "gst.hemant_wa", ""))
            src = "packs" if num else "page"
        out.append(dict(code=code, label=label, name=name, set=bool(num), ends=num[-4:] if num else "", source=src))
    return out


def files_view(con, today, years=2):
    ty = ty_of(today)
    fys = [fy_label(ty - i) for i in range(years)]
    older = sorted({r[0] for r in con.execute("SELECT DISTINCT fy FROM tax_file")} - set(fys), reverse=True)
    fys = fys + older                      # S1610: a year that holds papers gets its rows (the CA's zip brings 2023-24 on)
    counts = {}
    for r in con.execute("SELECT person, fy, kind, COUNT(*) c FROM tax_file GROUP BY person, fy, kind"):
        counts[(r["person"], r["fy"], r["kind"])] = r["c"]
    paid = {}
    for r in con.execute("SELECT person, ty, COUNT(*) c FROM tax_inst WHERE paid_date IS NOT NULL GROUP BY person, ty"):
        paid[(r["person"], fy_label(r["ty"]))] = r["c"]
    rows, totals, cur_fy = [], {}, fy_label(ty)
    for code, name, _b in PERSONS:
        papers, years_n = 0, 0
        for fy in fys:
            cells = []
            for k, lab in FILE_KINDS:
                n = counts.get((code, fy, k), 0)
                papers += n
                if k == "advance" and fy == cur_fy:          # S1686 (F-2495): only the current tax year says 'n of 4 paid'
                    p = paid.get((code, fy), 0)
                    cells.append(dict(kind=k, n=n, paid=p, words=("%d of 4 paid" % p) + (" · %d file%s" % (n, "" if n == 1 else "s") if n else ""),
                                      tone="ok" if p == 4 else ("amber" if p else "grey")))
                else:
                    cells.append(dict(kind=k, n=n, paid=paid.get((code, fy), 0) if k == "advance" else 0, words=("✓ %d" % n) if n else "—", tone="ok" if n else "grey"))
            if any(c["n"] for c in cells):
                years_n += 1
            rows.append(dict(person=code, name=name, fy=fy, cells=cells))
        totals[code] = dict(papers=papers, years=years_n, paid_now=paid.get((code, cur_fy), 0))
    return dict(rows=rows, fys=fys, older=older, totals=totals)


# ============================================================================================ S1610: the returns
def itr_due(ty):
    """The ITR due date for the tax year starting 1-Apr-<ty> (FY ty-ty+1): 31 August of the year after it ends."""
    return dt.date(ty + 1, ITR_DUE_MD[0], ITR_DUE_MD[1])


def itr_state(con, code, ty):
    fy = fy_label(ty)
    r = con.execute("SELECT filed_date FROM tax_itr WHERE key=?", ("%s:%s" % (code, fy),)).fetchone()
    if r and r["filed_date"]:
        return dict(filed=True, how="mark", date=r["filed_date"])
    n = con.execute("SELECT COUNT(*) FROM tax_file WHERE person=? AND fy=? AND kind='itr'", (code, fy)).fetchone()[0]
    if n:
        return dict(filed=True, how="file", date="")
    return dict(filed=False, how="", date="")


def returns_view(con, today):
    """The return of the tax year that has ended most recently (FY 2025-26 until 31-Mar-2027)."""
    ty = ty_of(today) - 1
    due = itr_due(ty)
    days = (due - today).days
    people = []
    for code, name, _b in PERSONS:
        st = itr_state(con, code, ty)
        if st["filed"]:
            words = ("Filed %s" % _dmy(st["date"])) if st["how"] == "mark" else "Filed: the acknowledgement is kept"
            tone = "ok"
        elif days >= 0:
            words, tone = "Not filed yet · due %s" % _dmy(due.isoformat()), ("amber" if days <= 40 else "grey")
        else:
            words, tone = "NOT FILED · was due %s — a late return can still be filed until 31-Dec" % _dmy(due.isoformat()), "red"
        people.append(dict(code=code, name=name, filed=st["filed"], how=st["how"], words=words, tone=tone,
                           key="%s:%s" % (code, fy_label(ty))))
    return dict(fy=fy_label(ty), ty=ty, due=due.isoformat(), form=ITR_FORM, days=days, people=people,
                nudged=ty >= ITR_FIRST_TY)


def _itr_nudge_due(today, ty):
    """Whether the CA is due an ITR message today for tax year ty (and whether the owner is)."""
    due = itr_due(ty)
    if ty < ITR_FIRST_TY or today.year != ty + 1 or today < dt.date(ty + 1, 7, 1) or today > dt.date(ty + 1, 12, 31):
        return False, False
    md = (today.month, today.day)
    daily = today >= dt.date(ty + 1, ITR_DAILY_FROM[0], ITR_DAILY_FROM[1])
    return (md in ITR_CA_DAYS or daily), daily


def itr_ca_body(names, fy, due, late):
    return ("Dr Manoj Agarwal: the income tax returns for FY %s (%s) %s %s. Please prepare them, send me anything you need, and file "
            "them for: %s. Thank you." % (fy, ITR_FORM, "were due on" if late else "are due by", _dmy(due), names))


# ============================================================================================ S1610: the CA's zip
def _yy(a):
    a = int(a)
    return a if a > 1999 else 2000 + a


def paper_fy(parts):
    """The financial year of a paper from its folders, then its own name: 'FY 23-24' / 'FY 2026-27' / 'TY 26-27' -> that year;
    'AY 24-25' -> the year before. None when nothing says."""
    for txt in list(parts[:-1])[::-1] + [parts[-1]]:
        t = txt.upper()
        m = re.search(r"\b(?:FY|TY)\s*(\d{2}|\d{4})\s*-\s*(\d{2})\b", t)
        if m:
            a = _yy(m.group(1))
            if (a + 1) % 100 == int(m.group(2)):
                return fy_label(a)
    for txt in [parts[-1]] + list(parts[:-1])[::-1]:
        m = re.search(r"\bAY\s*(\d{2}|\d{4})\s*-\s*(\d{2})\b", txt.upper())
        if m:
            a = _yy(m.group(1))
            if (a + 1) % 100 == int(m.group(2)):
                return fy_label(a - 1)
    return None


def paper_person(parts):
    t = " ".join(parts).upper()
    if "HUF" in t:
        return "huf"
    if "BHAWNA" in t:
        return "bhawna"
    if "MANOJ" in t:
        return "manoj"
    return None


def paper_kind(name):
    t = " " + re.sub(r"[^A-Z0-9]+", " ", os.path.splitext(name)[0].upper()) + " "
    if " ADV TAX " in t or " ADVANCE " in t:
        return "advance"
    if " SAT " in t or " SELF ASSESS" in t:
        return "selfassess"
    if " 26AS " in t or " AIS " in t or " TIS " in t:
        return "26as"
    if " ITR " in t:
        return "itr"
    if " COMP " in t or " COMPUTATION " in t:
        return "computation"
    if " NOTICE " in t or " ORDER " in t or " INTIMATION " in t:
        return "notice"
    return None


def sort_paper(path):
    """(person, fy, kind, name) for one path inside the zip, or (None, reason)."""
    parts = [x for x in re.split(r"[\\/]+", path) if x]
    if not parts:
        return None, "empty name"
    name = parts[-1]
    if name.startswith(".") or "__MACOSX" in parts:
        return None, "a system file"
    if os.path.splitext(name)[1].lower() not in UPLOAD_EXT or name.lower().endswith(".zip"):
        return None, "not a paper (%s)" % (os.path.splitext(name)[1] or "no extension")
    person, fy, kind = paper_person(parts), paper_fy(parts), paper_kind(name)
    if not person:
        return None, "whose it is not in its name"
    if not fy:
        return None, "the year is not in its name"
    if not kind:
        return None, "what it is is not in its name"
    return (person, fy, kind, name), ""


class _Blob:
    def __init__(self, name, data):
        self.filename, self._d = name, data

    def read(self, n=-1):
        return self._d if n < 0 else self._d[:n]


def import_zip(con, u, stream):
    """Files every paper of the CA's zip into its person / year / kind; a paper of the same name already kept there is skipped.
    Returns the counts. Never raises for a bad paper: it is listed as skipped with why."""
    out = dict(ok=True, filed=0, already=0, skipped=[], by={})
    try:
        z = zipfile.ZipFile(stream)
    except (zipfile.BadZipFile, OSError, ValueError):
        return dict(ok=False, error="bad_zip", message="That file is not a zip that can be opened.")
    infos = [i for i in z.infolist() if not i.is_dir()]
    if len(infos) > ZIP_MAX_ENTRIES or sum(i.file_size for i in infos) > ZIP_MAX_TOTAL:
        return dict(ok=False, error="too_big", message="The zip holds too much (%d files)." % len(infos))
    kept = {(r["person"], r["fy"], r["kind"], r["name"]) for r in con.execute("SELECT person, fy, kind, name FROM tax_file")}
    for i in infos:
        try:
            nm = i.filename.encode("cp437").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            nm = i.filename
        got, why = sort_paper(nm)
        if not got:
            out["skipped"].append(dict(name=os.path.basename(nm)[:80], why=why))
            continue
        person, fy, kind, name = got
        safe = re.sub(r"[^\w .()-]", "_", os.path.basename(name))[:80]
        if (person, fy, kind, safe) in kept:
            out["already"] += 1
            continue
        if i.file_size > UPLOAD_MAX_BYTES:
            out["skipped"].append(dict(name=safe, why="over 12 MB"))
            continue
        with z.open(i) as fh:
            data = fh.read(UPLOAD_MAX_BYTES + 1)
        ok, msg = _save_file(con, u, person, fy, kind, _Blob(name, data))
        if not ok:
            out["skipped"].append(dict(name=safe, why=msg))
            continue
        kept.add((person, fy, kind, safe))
        out["filed"] += 1
        k = "%s · %s" % (PERSON_NAME[person], fy)
        out["by"][k] = out["by"].get(k, 0) + 1
    _log(con, "the CA's zip: %d filed, %d already kept, %d skipped" % (out["filed"], out["already"], len(out["skipped"])), _who(u))
    return out


def next_due(today):
    ty = ty_of(today)
    for ty_i in (ty, ty + 1):
        for it in instalments(ty_i):
            if it["due"] >= today.isoformat():
                return it
    return instalments(ty + 1)[0]


def view(con, today=None):
    today = today or _today()
    ensure(con)
    ty = ty_of(today)
    rows = _inst_rows(con, ty)
    nudges = _nudges(con, "%d-04-01" % (ty - 1))                       # S1686: a year back, so last year's carried instalment shows its nudges
    since = since_of(con)
    people = [person_view(con, c, today, rows, nudges, since) for c, _n, _b in PERSONS]
    nd = next_due(today)
    days = (dt.date.fromisoformat(nd["due"]) - today).days
    unpaid_over = [p for p in people if p["cur"]["state"] == "over"]
    v = dict(ok=True, today=today.isoformat(), ty=ty, fy=fy_label(ty), pay_url=PAY_URL, epay_url=EPAY_URL, hour=HOUR,
             next=dict(due=nd["due"], pct=nd["pct"], days=days, words="Next: %s · %d%% · %s" % (
                 _dm(nd["due"]), nd["pct"], "today" if days == 0 else ("%d day%s" % (days, "" if days == 1 else "s")))),
             red=bool(unpaid_over), since=since, people=people, months=months_view(con, today, since), contacts=contacts_view(con),
             files=files_view(con, today), accounts=[dict(code=c, name=n) for c, n in ACCOUNTS], returns=returns_view(con, today),
             nudge_words=_nudge_words(con, today))
    _s1686_screen(con, today, ty, v, nudges)
    return v


def _s1686_screen(con, today, ty, v, nudges):
    """S1686: what mock-up v4 shows and the older state did not carry -- the CA nudges per instalment, 'Needs you now', the paid total,
    the header's state word, the kept papers' ids (docs), the returns per person per year (itr), the reminders log. Adds keys only."""
    ts = today.isoformat()
    ca_days = [d for d, st in nudges.get(("ca", ""), []) if st in ("queued", "sent", "already")]
    needs = []
    for p in v["people"]:
        for e in p["strip"]:
            hi = (dt.date.fromisoformat(e["due"]) + dt.timedelta(days=CA_OVERDUE_DAYS)).isoformat()
            e["ca_nudged"] = [_dm(d) for d in ca_days if e["opens"] <= d <= hi]
        c = p["cur"]
        if c["paid"]:
            continue
        if c["state"] == "over":
            needs.append("%s: %s instalment overdue%s" % (p["name"], _dm(c["due"]), (" · ₹ %s" % _inr(c["ca_amount_p"])) if c["ca_amount_p"] is not None else ""))
        elif c["ca_amount_p"] is not None:
            needs.append("%s: pay ₹ %s by %s" % (p["name"], _inr(c["ca_amount_p"]), _dm(c["due"])))
    v["needs"] = "; ".join(needs)
    v["paid_total_p"] = sum(int(r["paid_amount_p"] or 0) for r in con.execute("SELECT paid_amount_p FROM tax_inst WHERE ty=? AND paid_date IS NOT NULL", (ty,)))
    cur = [p["cur"] for p in v["people"]]
    if v["red"]:
        state = "%s OVERDUE" % _dm(min(c["due"] for c in cur if c["state"] == "over"))
    elif any(c["ca_amount_p"] is not None and not c["paid"] for c in cur):
        state = "CA’s figure in — to pay"
    elif any(c["state"] == "await" for c in cur):
        state = "awaiting the CA"
    elif all(c["paid"] for c in cur):
        state = "all paid"
    else:
        state = "opens %s" % _dm(min(c["opens"] for c in cur if not c["paid"]))
    v["next"]["state"] = state
    docs = {}
    for r in con.execute("SELECT id, person, fy, kind, name FROM tax_file ORDER BY id"):
        docs.setdefault(r["person"], {}).setdefault(r["fy"], {}).setdefault(r["kind"], []).append(dict(id=r["id"], name=r["name"]))
    v["docs"] = docs
    fys = {fy_label(ty), fy_label(ty - 1)} | {r[0] for r in con.execute("SELECT DISTINCT fy FROM tax_file")} | {r[0] for r in con.execute("SELECT DISTINCT fy FROM tax_itr")}
    itr = {}
    for code, _n, _b in PERSONS:
        out = []
        for fy in sorted((f for f in fys if _fy_ok(f)), reverse=True):
            ty_f = int(fy[:4])
            st = itr_state(con, code, ty_f)
            due = itr_due(ty_f)
            if st["filed"]:
                words, tone = "filed", "ok"
            elif ts <= due.isoformat():
                words, tone = "due %s" % _dmy(due.isoformat()), ("amber" if (due - today).days <= 40 else "grey")
            else:
                words, tone = "NOT FILED · was due %s" % _dmy(due.isoformat()), "red"
            asked = [_dm(d) for d, s in nudges.get(("ca", "itr:" + fy), []) if s in ("queued", "sent", "already")]
            out.append(dict(fy=fy, filed=st["filed"], how=st["how"], date=st["date"], due=due.isoformat(), words=words, tone=tone, ca_asked=asked))
        itr[code] = out
    v["itr"] = itr
    v["nudge_log"] = [dict(day=r["day"], who=r["who"], ref=r["ref"] or "", how=r["how"] or "", status=r["status"] or "", note=(r["note"] or "")[:80])
                      for r in con.execute("SELECT day, who, ref, how, status, note FROM tax_nudge WHERE day>=? ORDER BY day DESC, id DESC LIMIT 80", ("%d-04-01" % ty,))]


def _nudge_words(con, today):
    last = {}
    for r in con.execute("SELECT who, day, status FROM tax_nudge WHERE day<=? ORDER BY id", (today.isoformat(),)):
        last[r["who"]] = (r["day"], r["status"])
    out = {}
    for who in ("acct", "ca", "owner"):
        d = last.get(who)
        out[who] = ("last %s: %s" % (_dm(d[0]), d[1])) if d else "none yet"
    return out


# ============================================================================================ the daily run (cron 10:00)
def _door():
    """Sanjeevni's S1261 door, imported by path (never written to supplier_msg directly). None when it is not there."""
    p = os.environ.get("TAX_DOOR", os.path.join(HERE, "reception_phone_queue.py"))
    if not os.path.isfile(p):
        return None
    try:
        s = importlib.util.spec_from_file_location("reception_phone_queue_s1280", p)
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
        return m
    except Exception:                                                  # noqa: BLE001
        return None


def _ntfy(title, body):
    try:
        import urllib.request                                          # noqa: PLC0415
        sys.path.insert(0, HERE)
        import reports_watch                                           # noqa: PLC0415
        url = reports_watch._conf_url()
        if not url:
            return "ntfy not set"
        urllib.request.urlopen(urllib.request.Request(url, data=body.encode("utf-8"), method="POST",
                                                      headers={"Title": title.encode("ascii", "replace").decode("ascii"),
                                                               "Priority": "default", "Tags": "warning"}), timeout=20).read()
        return "ntfy sent"
    except Exception as ex:                                            # noqa: BLE001
        return "ntfy failed (%s)" % type(ex).__name__


def acct_body(months, today):
    """One message a day to each accountant, naming every month still pending (the due-month one first, with its 5th)."""
    names = ", ".join(n for _c, n, _b in PERSONS)
    due = [m for m in months if m["due_month"]]
    rest = [m for m in months if not m["due_month"]]
    parts = []
    if due:
        when = "by the 5th" if today.day <= 5 else "(it was due by the 5th)"
        parts.append("please update the %s entries %s and present the accounts to the CA for the %s advance tax"
                     % (" and ".join(_month_name(m["ym"]) for m in due), when,
                        " / ".join(_dmy(_ym_add(m["ym"], 1) + "-15") for m in due)))
    if rest:
        parts.append("please send me the updated accounts for %s" % " and ".join(_month_name(m["ym"]) for m in rest))
    return "Dr Manoj Agarwal: %s (%s). Thank you." % ("; ".join(parts), names)


def ca_body(people, due):
    names = ", ".join(p["name"] for p in people)
    return ("Dr Manoj Agarwal: advance tax is due on %s (%d%%). Please review the accounts and send me the amounts to deposit for: %s. "
            "Thank you." % (_dmy(due["due"]), due["pct"], names))


def daily(con=None, today=None, dry=False, door=None, ntfy=None, db_path=None):
    """The 10:00 run. Prints one line; never raises. Returns a dict of what it did."""
    own = con is None
    out = dict(acct=[], ca=[], owner=None, error=None)
    try:
        if own:
            con = _con_own(db_path)
        ensure(con)
        today = today or _today()
        ts = today.isoformat()
        v = view(con, today)
        door = door if door is not None else (_door() if not dry else None)
        contacts = {c["code"]: c for c in v["contacts"]}
        nums = {}
        for code in ("acct1", "acct2", "ca"):
            n = _digits(_setting(con, "tax.%s_wa" % code, ""))
            if not n and code == "acct1":
                n = _digits(_setting(con, "gst.hemant_wa", ""))
            nums[code] = n

        def send(code, text, ref):
            c = contacts[code]
            who = "acct" if code.startswith("acct") else "ca"
            if not nums[code]:
                st, note = "skipped", "number not set"
            elif dry:
                st, note = "dry", "not sent (dry)"
            elif door is None:
                st, note = "skipped", "the reception phone door is not there"
            else:
                con.commit()                                           # nothing of ours pending: the door takes its own short write lock
                try:
                    r = door.queue(kind="tax", vendor=c["name"] or c["label"], to=nums[code], text=text, caller="income_tax",
                                   db_path=db_path or os.environ.get("FINANCE_DB") or None, now=_now())
                except Exception as ex:                                # noqa: BLE001
                    r = dict(ok=False, error=type(ex).__name__, message="door failed")
                if r.get("ok"):
                    st, note = ("already" if r.get("already") else "queued"), "reception phone #%s" % r.get("id")
                else:
                    st, note = "skipped", "%s: %s" % (r.get("error"), str(r.get("message") or "")[:80])
            if not (st == "already"):
                con.execute("INSERT INTO tax_nudge (day, who, ref, how, status, note, at) VALUES (?,?,?,?,?,?,?)",
                            (ts, who, ref, "wa:" + code, st, note, _stamp()))
                if not dry:
                    con.commit()
            return st

        # the accountants: one WhatsApp to each per day while any month is pending ('nudge' state), naming every pending month
        already = {(r["who"], r["ref"], r["how"]) for r in con.execute("SELECT who, ref, how FROM tax_nudge WHERE day=? AND status IN ('queued','already','dry','sent')", (ts,))}
        pending = [m for m in v["months"] if m["state"] == "nudge"]
        done_today = {(w, h) for w, r_, h in already if not str(r_ or "").startswith("itr:")}   # S1610: ITR rows apart
        if pending:
            ref = ",".join(m["ym"] for m in pending)
            for code in ("acct1", "acct2"):
                if ("acct", "wa:" + code) in done_today:
                    continue
                out["acct"].append((ref, code, send(code, acct_body(pending, today), ref)))
        # the CA: a due month, the 7th, the 9th, then daily from the 10th, while a current instalment awaits his figure
        nd = next_due(today)
        in_due_month = today.month in DUE_MONTHS and today.strftime("%Y-%m") == nd["due"][:7]
        awaiting = [p for p in v["people"] if p["cur"]["ca_amount_p"] is None and not p["cur"]["paid"] and p["cur"]["opens"] <= ts]
        over_recent = any(p["cur"]["state"] == "over" and 0 < (today - dt.date.fromisoformat(p["cur"]["due"])).days <= CA_OVERDUE_DAYS for p in awaiting)
        if awaiting and ((in_due_month and (today.day in (7, 9) or today.day >= 10)) or over_recent):
            if ("ca", "wa:ca") not in done_today:
                due = awaiting[0]["cur"]
                out["ca"].append(send("ca", ca_body(awaiting, due), ""))
        # S1610: the returns -- the CA on 1-Jul, 1-Aug, 15-Aug, then daily from 25-Aug (to 31-Dec if late); him daily from 25-Aug;
        # for the year that ended on 31-Mar, while any of the three is not filed (marked, or its ITR acknowledgement kept)
        rv = returns_view(con, today)
        ca_due, own_due = _itr_nudge_due(today, rv["ty"])
        not_filed = [p for p in rv["people"] if not p["filed"]]
        if not_filed and (ca_due or own_due):
            iref = "itr:" + rv["fy"]
            late = today > dt.date.fromisoformat(rv["due"])
            if ca_due and ("ca", iref, "wa:ca") not in already:
                out["ca"].append("itr=" + send("ca", itr_ca_body(", ".join(p["name"] for p in not_filed), rv["fy"], rv["due"], late), iref))
            if own_due and ("owner", iref, "ntfy") not in already:
                body = "Returns for FY %s %s %s: not filed yet for %s.\nMark them filed on your Income tax page once the CA files." % (
                    rv["fy"], "were due" if late else "due", _dmy(rv["due"]), ", ".join(p["name"] for p in not_filed))
                res = ("dry" if dry else (ntfy or _ntfy)("Income tax returns" + (": LATE" if late else ""), body))
                con.execute("INSERT INTO tax_nudge (day, who, ref, how, status, note, at) VALUES (?,?,?,?,?,?,?)",
                            (ts, "owner", iref, "ntfy", "sent" if str(res).startswith("ntfy sent") else ("dry" if res == "dry" else "failed"),
                             str(res)[:80], _stamp()))
                out["itr_owner"] = res
        # him: a CA figure in and not paid -> one reminder a day (ntfy); overdue lines with no figure join it
        to_pay = [p for p in v["people"] if not p["cur"]["paid"] and (p["cur"]["ca_amount_p"] is not None or p["cur"]["state"] == "over")]
        if to_pay and ("owner", "ntfy") not in done_today:
            lines = []
            for p in to_pay:
                if p["cur"]["ca_amount_p"] is not None:
                    lines.append("%s: Rs %s by %s%s" % (p["name"], _inr(p["cur"]["ca_amount_p"]), _dm(p["cur"]["due"]),
                                                       " (OVERDUE)" if p["cur"]["state"] == "over" else ""))
                else:
                    lines.append("%s: %s instalment OVERDUE, no CA figure yet" % (p["name"], _dm(p["cur"]["due"])))
            body = "\n".join(lines) + "\nPay on the Income Tax site, then mark it paid on your Income tax page."
            res = ("dry" if dry else (ntfy or _ntfy)(NTFY_TITLE + (": overdue" if any(p["cur"]["state"] == "over" for p in to_pay) else " to pay"), body))
            con.execute("INSERT INTO tax_nudge (day, who, ref, how, status, note, at) VALUES (?,?,?,?,?,?,?)",
                        (ts, "owner", "", "ntfy", "sent" if str(res).startswith("ntfy sent") else ("dry" if res == "dry" else "failed"), str(res)[:80], _stamp()))
            out["owner"] = res
        if not dry:
            con.commit()
        else:
            con.rollback()
        print("TAX S1280 %s: accountants %s . CA %s . owner %s" % (
            ts, ",".join("%s/%s=%s" % a for a in out["acct"]) or "none", ",".join(out["ca"]) or "none", out["owner"] or "none"))
    except Exception as ex:                                            # noqa: BLE001
        out["error"] = type(ex).__name__
        print("TAX S1280 ERROR %s" % type(ex).__name__)
    finally:
        if own and con is not None:
            con.close()
    return out


# ============================================================================================ the doors
def _owner():
    u, err = _require("checker", unit=UNIT)
    if err:
        return None, err
    if str(_who(u)) != OWNER:
        return None, (jsonify(ok=False, error="not_permitted", message="This page is Dr Manoj's alone."), 403)
    return u, None


def _con():
    con = _db()
    ensure(con)
    return con


@bp.route(BASE + "/api/state")
def api_state():
    u, err = _owner()
    if err:
        return err
    return jsonify(view(_con()))


@bp.route(BASE + "/api/ca", methods=["POST"])
def api_ca():
    """'CA's figure received' -- the amount for one person's current instalment (or clear it with amount '')."""
    u, err = _owner()
    if err:
        return err
    b = request.get_json(silent=True) or request.form
    k = str(b.get("key") or "")
    m = KEY_RE.match(k)
    if not m:
        return jsonify(ok=False, error="bad_request"), 400
    con = _con()
    clear = str(b.get("clear") or "") == "1"
    p = None if clear else _paise(b.get("amount"))
    if not clear and (p is None or p <= 0):
        return jsonify(ok=False, error="bad_amount", message="Type the amount in rupees."), 400
    con.execute("INSERT OR IGNORE INTO tax_inst (key, person, ty, n) VALUES (?,?,?,?)", (k, m.group(1), int(m.group(2)), int(m.group(3))))
    con.execute("UPDATE tax_inst SET ca_amount_p=?, ca_at=?, ca_by=? WHERE key=?", (p, None if clear else _stamp(), None if clear else _who(u), k))
    _log(con, "%s: CA figure %s" % (k, "cleared" if clear else ("Rs " + _inr(p))), _who(u))
    con.commit()
    return jsonify(ok=True, key=k, amount=_inr(p) if p else "")


@bp.route(BASE + "/api/paid", methods=["POST"])
def api_paid():
    """'Mark paid' -- account, date, amount; a challan file is optional. Multipart or JSON."""
    u, err = _owner()
    if err:
        return err
    b = request.form if request.form else (request.get_json(silent=True) or {})
    k = str(b.get("key") or "")
    m = KEY_RE.match(k)
    if not m:
        return jsonify(ok=False, error="bad_request"), 400
    con = _con()
    if str(b.get("undo") or "") == "1":
        con.execute("UPDATE tax_inst SET paid_date=NULL, paid_account=NULL, paid_amount_p=NULL, paid_at=NULL, paid_by=NULL WHERE key=?", (k,))
        _log(con, "%s: paid mark undone" % k, _who(u))
        con.commit()
        return jsonify(ok=True, key=k, undone=True)
    acc = str(b.get("account") or "yes")
    day = str(b.get("date") or "")
    p = _paise(b.get("amount"))
    if acc not in ACCOUNT_NAME or not DAY_RE.match(day) or p is None or p <= 0:
        return jsonify(ok=False, error="bad_request", message="Account, date and the amount in rupees, please."), 400
    try:
        dt.date.fromisoformat(day)
    except ValueError:
        return jsonify(ok=False, error="bad_date", message="That date does not exist."), 400
    # S1319 (his 07:59 14-Dec): an instalment whose month has not opened yet is saved only on a second, deliberate press
    _s1319_it = instalments(int(m.group(2)))[int(m.group(3)) - 1]
    if _s1319_it["opens"] > _now().date().isoformat() and str(b.get("again") or "") != "1":
        return jsonify(ok=False, error="not_open_yet", again=True,
                       message="This is the %s instalment; it opens on %s. If you really paid it now, press Save as paid again."
                       % (_dm(_s1319_it["due"]), _dmy(_s1319_it["opens"])))
    con.execute("INSERT OR IGNORE INTO tax_inst (key, person, ty, n) VALUES (?,?,?,?)", (k, m.group(1), int(m.group(2)), int(m.group(3))))
    con.execute("UPDATE tax_inst SET paid_date=?, paid_account=?, paid_amount_p=?, paid_at=?, paid_by=? WHERE key=?",
                (day, acc, p, _stamp(), _who(u), k))
    _log(con, "%s: paid Rs %s on %s from %s" % (k, _inr(p), day, ACCOUNT_NAME[acc]), _who(u))
    saved = None
    f = request.files.get("file") if request.files else None
    if f is not None and f.filename:
        try:
            ok, msg = _save_file(con, u, m.group(1), fy_label(int(m.group(2))), "advance", f)
        except OSError as ex:
            ok, msg = False, "the file could not be written (%s)" % type(ex).__name__
        if not ok:
            con.commit()
            return jsonify(ok=True, key=k, file_error=msg)
        saved = msg
    con.commit()
    return jsonify(ok=True, key=k, file=saved)


@bp.route(BASE + "/api/month", methods=["POST"])
def api_month():
    u, err = _owner()
    if err:
        return err
    b = request.get_json(silent=True) or request.form
    ym = str(b.get("ym") or "")
    if not YM_RE.match(ym):
        return jsonify(ok=False, error="bad_request"), 400
    con = _con()
    if str(b.get("undo") or "") == "1":
        con.execute("DELETE FROM tax_month WHERE ym=?", (ym,))
        _log(con, "%s: received mark undone" % ym, _who(u))
    else:
        con.execute("INSERT OR REPLACE INTO tax_month (ym, received_at, received_by, note) VALUES (?,?,?,?)", (ym, _stamp(), _who(u), None))
        _log(con, "%s: accounts received" % ym, _who(u))
    con.commit()
    return jsonify(ok=True, ym=ym)


@bp.route(BASE + "/api/contact", methods=["POST"])
def api_contact():
    """A name and a WhatsApp number for accountant 1, accountant 2 or the CA. The number is kept in settings, answered as its last 4."""
    u, err = _owner()
    if err:
        return err
    b = request.get_json(silent=True) or request.form
    code = str(b.get("code") or "")
    if code not in ("acct1", "acct2", "ca"):
        return jsonify(ok=False, error="bad_request"), 400
    con = _con()
    name = re.sub(r"\s+", " ", str(b.get("name") or "")).strip()[:60]
    raw = str(b.get("number") or "")
    if raw.strip() == "":
        num = ""
    else:
        num = _digits(raw)
        if not num or not re.fullmatch(r"91[6-9]\d{9}", num):
            return jsonify(ok=False, error="bad_number", message="A 10-digit Indian mobile number, please."), 400
    _set_setting(con, "tax.%s_name" % code, name)
    _set_setting(con, "tax.%s_wa" % code, num)
    _log(con, "%s: %s, number %s" % (code, name or "(no name)", ("ends " + num[-4:]) if num else "cleared"), _who(u))
    con.commit()
    return jsonify(ok=True, code=code, name=name, ends=num[-4:] if num else "")


def _save_file(con, u, person, fy, kind, f):
    ext = os.path.splitext(f.filename)[1].lower()
    if ext not in UPLOAD_EXT:
        return False, "A PDF, a photo, an Excel, a JSON or a zip file, please."
    blob = f.read(UPLOAD_MAX_BYTES + 1)
    if not blob or len(blob) > UPLOAD_MAX_BYTES:
        return False, "Empty or over 12 MB."
    d = os.path.join(FILES_DIR, person, fy)
    os.makedirs(d, exist_ok=True)
    name = re.sub(r"[^\w .()-]", "_", os.path.basename(f.filename))[:80] or ("file" + ext)
    path = os.path.join(d, "%s_%s_%s" % (kind, _now().strftime("%Y%m%d_%H%M%S"), name))
    with open(path, "wb") as fh:
        fh.write(blob)
    con.execute("INSERT INTO tax_file (person, fy, kind, name, path, bytes, added_at, added_by) VALUES (?,?,?,?,?,?,?,?)",
                (person, fy, kind, name, path, len(blob), _stamp(), _who(u)))
    _log(con, "%s %s %s: file %s" % (person, fy, kind, name), _who(u))
    return True, name


@bp.route(BASE + "/api/upload", methods=["POST"])
def api_upload():
    u, err = _owner()
    if err:
        return err
    person, fy, kind = str(request.form.get("person") or ""), str(request.form.get("fy") or ""), str(request.form.get("kind") or "")
    if person not in PERSON_NAME or not _fy_ok(fy) or kind not in FILE_KIND_LABEL:
        return jsonify(ok=False, error="bad_request"), 400
    f = request.files.get("file")
    if f is None or not f.filename:
        return jsonify(ok=False, error="no_file", message="Choose a file first."), 400
    con = _con()
    try:
        ok, msg = _save_file(con, u, person, fy, kind, f)
    except OSError as ex:
        ok, msg = False, "the file could not be written (%s)" % type(ex).__name__
    if not ok:
        return jsonify(ok=False, error="bad_file", message=msg), 400
    con.commit()
    return jsonify(ok=True, name=msg)


@bp.route(BASE + "/api/zip", methods=["POST"])
def api_zip():
    """S1610: the CA's zip -- every paper filed into its person / year / kind by its folders and file name."""
    u, err = _owner()
    if err:
        return err
    f = request.files.get("file")
    if f is None or not f.filename:
        return jsonify(ok=False, error="no_file", message="Choose the zip first."), 400
    if not f.filename.lower().endswith(".zip"):
        return jsonify(ok=False, error="not_zip", message="A .zip file, please (for one paper use a cell of the table)."), 400
    if (request.content_length or 0) > ZIP_MAX_BYTES + 1024 * 1024:
        return jsonify(ok=False, error="too_big", message="Over 150 MB."), 400
    import tempfile                                                    # noqa: PLC0415
    tmp = tempfile.TemporaryFile()                                     # a real file: zipfile needs to seek (Python 3.9's spooled one cannot)
    n = 0
    while True:
        chunk = f.stream.read(1024 * 1024)
        if not chunk:
            break
        n += len(chunk)
        if n > ZIP_MAX_BYTES:
            tmp.close()
            return jsonify(ok=False, error="too_big", message="Over 150 MB."), 400
        tmp.write(chunk)
    tmp.seek(0)
    con = _con()
    try:
        r = import_zip(con, u, tmp)
    except OSError as ex:
        con.rollback()
        return jsonify(ok=False, error="io", message="Not filed: %s" % type(ex).__name__), 500
    finally:
        tmp.close()
    if not r.get("ok"):
        return jsonify(r), 400
    con.commit()
    return jsonify(r)


@bp.route(BASE + "/api/itr", methods=["POST"])
def api_itr():
    """S1610: a return marked filed (date), or the mark taken back."""
    u, err = _owner()
    if err:
        return err
    b = request.get_json(silent=True) or {}
    person, fy = str(b.get("person") or ""), str(b.get("fy") or "")
    if person not in PERSON_NAME or not _fy_ok(fy):
        return jsonify(ok=False, error="bad_request"), 400
    key = "%s:%s" % (person, fy)
    con = _con()
    if str(b.get("undo") or "") == "1":
        con.execute("DELETE FROM tax_itr WHERE key=?", (key,))
        _log(con, "%s: return mark taken back" % key, _who(u))
        con.commit()
        return jsonify(ok=True, undone=True)
    day = str(b.get("date") or "")
    if not DAY_RE.match(day):
        return jsonify(ok=False, error="bad_date", message="The date it was filed, please."), 400
    try:
        d = dt.date.fromisoformat(day)
    except ValueError:
        return jsonify(ok=False, error="bad_date", message="That date does not exist."), 400
    if d > _now().date():
        return jsonify(ok=False, error="future", message="That date has not come yet."), 400
    con.execute("INSERT OR REPLACE INTO tax_itr (key, person, fy, filed_date, at, by_whom) VALUES (?,?,?,?,?,?)",
                (key, person, fy, day, _stamp(), _who(u)))
    _log(con, "%s: return filed %s" % (key, day), _who(u))
    con.commit()
    return jsonify(ok=True)


@bp.route(BASE + "/api/files")
def api_files():
    u, err = _owner()
    if err:
        return err
    person, fy, kind = str(request.args.get("person") or ""), str(request.args.get("fy") or ""), str(request.args.get("kind") or "")
    if person not in PERSON_NAME or not _fy_ok(fy) or kind not in FILE_KIND_LABEL:
        return jsonify(ok=False, error="bad_request"), 400
    con = _con()
    rows = [dict(id=r["id"], name=r["name"], bytes=r["bytes"], added=str(r["added_at"] or "")[:16])
            for r in con.execute("SELECT id, name, bytes, added_at FROM tax_file WHERE person=? AND fy=? AND kind=? ORDER BY id", (person, fy, kind))]
    return jsonify(ok=True, files=rows, label="%s · %s · %s" % (PERSON_NAME[person], fy, FILE_KIND_LABEL[kind]))


@bp.route(BASE + "/file/<int:fid>")
def tax_file(fid):
    u, err = _owner()
    if err:
        return err
    con = _con()
    r = con.execute("SELECT path, name FROM tax_file WHERE id=?", (fid,)).fetchone()
    if not r or not os.path.isfile(r["path"]) or not os.path.abspath(r["path"]).startswith(os.path.abspath(FILES_DIR) + os.sep):
        return jsonify(ok=False, error="not_found"), 404
    resp = send_file(r["path"], download_name=r["name"], as_attachment=False)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp


# ============================================================================================ the page (S1686: mock-up v4, his FINAL 21:24 IST 26-Dec-2026)
FONT = '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">'
CSS = """
:root{--paper:#fff;--bg:#eef1f6;--fg:#15202e;--sec:#3b4756;--line:#d9dee7;--navy:#17325f;--navy2:#1f4a8f;--accent:#1f5fbf;--ok:#146c3e;--ok-soft:#dcf3e4;--warn:#8a5a00;--warn-soft:#fff1cc;--bad:#b42318;--bad-soft:#fde8e6;--chip:#e7ebf2}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.45 Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
a{color:var(--accent)}h1,h2,h3{margin:0;font-weight:700}.wrap{max-width:1320px;margin:0 auto;padding:0 16px 48px}
.card{background:var(--paper);border:1px solid var(--line);border-radius:12px;margin:14px 0;overflow:hidden;box-shadow:0 1px 2px rgba(21,32,46,.06),0 6px 18px rgba(21,32,46,.05)}
.ch{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:10px 16px;min-height:50px;background:linear-gradient(90deg,#f3f6fb,#fff);border-bottom:1px solid var(--line);border-left:5px solid var(--navy2);flex-wrap:wrap}
.ch h2{font-size:1.05rem;letter-spacing:.01em;color:var(--navy)}.ch .r{font-size:.85rem;color:var(--sec);font-weight:500}.in{padding:10px 16px}.mut{color:var(--sec);font-size:.86rem}
.chip{display:inline-block;font-size:.76rem;font-weight:700;border-radius:6px;padding:2px 8px;background:var(--chip);color:var(--sec);white-space:nowrap}
.ok{background:var(--ok-soft);color:var(--ok)}.warn{background:var(--warn-soft);color:var(--warn)}.bad{background:var(--bad-soft);color:var(--bad)}
.btn{display:inline-flex;align-items:center;gap:5px;font:inherit;font-size:.86rem;font-weight:600;min-height:36px;line-height:34px;padding:0 14px;border-radius:8px;border:1px solid var(--accent);background:var(--paper);color:var(--accent);text-decoration:none;cursor:pointer;white-space:nowrap}
.btn.s{background:var(--accent);color:#fff;border-color:var(--accent)}.btn.w{background:#fff;color:var(--navy);border-color:#fff}.btn.q{border-color:var(--line);color:var(--fg)}.btn.g{background:var(--ok);color:#fff;border-color:var(--ok)}
.btn.sm{min-height:30px;line-height:28px;font-size:.78rem;padding:0 10px}.btn[disabled]{opacity:.6;cursor:default}
details summary{cursor:pointer;list-style:none}details summary::-webkit-details-marker{display:none}
.band{background:linear-gradient(100deg,var(--navy) 0%,var(--navy2) 70%,#2a63b8 100%);color:#fff;padding:10px 0;box-shadow:0 2px 10px rgba(23,50,95,.25)}
.band .wrap{padding-bottom:0}.band .t{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.band .l{display:flex;align-items:center;gap:12px;flex:1 1 auto;min-width:0;flex-wrap:wrap}.band h1{font-size:1.3rem;font-weight:800;letter-spacing:.01em}.band .y{font-size:.86rem;opacity:.9;font-weight:500}
.band .next{background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.3);border-radius:8px;padding:4px 10px;font-size:.84rem;font-weight:600}.band .next b{color:#ffd978}.band .next.bad{background:rgba(180,35,24,.55);border-color:#ffb4ad;color:#fff}.band .next.bad b{color:#fff}
.band .acts{display:flex;gap:8px;flex:0 0 auto;flex-wrap:wrap}.band .btn{min-height:32px;line-height:30px;font-size:.8rem;padding:0 10px}
.rel{margin:0;display:contents}.rel summary{display:inline-block;flex:0 0 auto}.rel summary .btn{background:rgba(255,255,255,.12);border-color:rgba(255,255,255,.45);color:#fff}
.rel .grid{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:10px 0 2px;flex:1 0 100%;width:100%;min-width:0}
.rel .grid a{display:block;text-decoration:none;background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.28);border-radius:8px;padding:8px 10px;color:#fff}
.rel .grid a b{display:block;font-size:.9rem}.rel .grid a span{font-size:.78rem;opacity:.85}.rel .grid a.soon{opacity:.55}
@media (max-width:760px){.rel .grid{grid-template-columns:1fr 1fr}}
.tbl{width:100%;border-collapse:collapse;font-size:.9rem}@media (max-width:760px){.tbl{min-width:760px}}.tbl th,.tbl td{padding:9px 12px;border-top:1px solid var(--line);text-align:left;vertical-align:middle}
.tbl th{font-size:.76rem;letter-spacing:.04em;text-transform:uppercase;color:var(--sec);font-weight:700;border-top:0;background:#f6f8fb}
.tbl td.p{font-weight:700;white-space:nowrap;font-size:.95rem}.tbl td.p i{display:block;font-weight:500;font-size:.78rem;color:var(--sec);white-space:normal;font-style:normal;max-width:250px}.tbl td.p i.bad{color:var(--bad);font-weight:600}
.tbl .d{display:block;font-size:.8rem;color:var(--sec);font-weight:500;margin-top:2px}.tbl .d .amt,.tbl .d .nw{white-space:nowrap}.tbl td.a{text-align:right;white-space:nowrap}
.tbl th.nx{background:#fff1cc;color:var(--warn)}.tbl td.nx{background:#fff8e3}.foot{background:#f6f8fb;font-size:.84rem;color:var(--sec);font-weight:500;padding:9px 16px;border-top:1px solid var(--line)}
.tbl td.c{cursor:pointer}.tbl td.c:hover{background:#f3f6fb}.amt{font-weight:700;color:var(--fg)}.scroll{overflow-x:auto}
.accrow{display:grid;grid-template-columns:auto 1fr auto;gap:14px;align-items:center;padding:10px 16px}
.months{display:grid;grid-template-columns:repeat(12,1fr);gap:5px}.m{font:inherit;border:1px solid var(--line);background:#fff;border-radius:7px;padding:4px 2px;text-align:center;font-size:.74rem;line-height:1.25;font-weight:600;color:var(--sec);cursor:default}
.m b{display:block;font-size:.84rem;color:var(--fg)}.m.ok{background:var(--ok-soft);border-color:#a9dcbb;color:var(--ok)}.m.ca{background:#e3ecfa;border-color:#b7cbee;color:var(--navy2)}.m.due{background:var(--warn-soft);border-color:#ecd58f;color:var(--warn)}
.m.tap{cursor:pointer}.m.tap:hover{box-shadow:0 0 0 2px #b7cbee}.leg{font-size:.8rem;color:var(--sec);font-weight:500}.leg i{display:inline-block;width:10px;height:10px;border-radius:3px;vertical-align:-1px;margin:0 3px 0 8px}
@media (max-width:760px){.accrow{grid-template-columns:1fr}.months{grid-template-columns:repeat(6,1fr)}}
.fold>summary.ch{border-bottom:0}.fold[open]>summary.ch{border-bottom:1px solid var(--line)}
.fold>summary.ch .r::after{content:"  ▾";color:var(--accent)}.fold[open]>summary.ch .r::after{content:"  ▴"}
.line{padding:0 16px}.line>details{border-top:1px solid var(--line)}.line>details:first-child{border-top:0}
.line>details>summary{display:grid;grid-template-columns:1fr auto auto;gap:12px;align-items:center;min-height:46px;font-weight:700;font-size:.94rem}.line>details>summary>span{min-width:0}
.line summary .s{font-weight:500;font-size:.84rem;color:var(--sec)}.line>details>summary::after{content:"▾";color:var(--accent);font-weight:400}.line>details[open]>summary::after{content:"▴"}
.sub{width:100%;border-collapse:collapse;font-size:.86rem;margin:0 0 12px;background:#fafbfd;border:1px solid var(--line);border-radius:8px}
.sub th,.sub td{padding:7px 10px;border-top:1px solid var(--line);text-align:left;vertical-align:middle}.sub th{font-size:.72rem;letter-spacing:.04em;text-transform:uppercase;color:var(--sec);font-weight:700;border-top:0}
.sub{min-width:640px}.sub td:first-child{font-weight:700;white-space:nowrap}.sub td:nth-child(2){white-space:nowrap}.n{display:inline-block;min-width:28px;text-align:center;border-radius:6px;padding:2px 7px;background:var(--ok-soft);color:var(--ok);font-weight:700;font-size:.8rem}.z{color:var(--sec);font-weight:500}
.sub td.c{cursor:pointer}.sub td.c:hover{background:#eef3fb}
.hd{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:8px 0;flex-wrap:wrap}.hd .b{display:flex;gap:6px;flex-wrap:wrap}.hd span.t{font-weight:600;color:var(--navy)}
.ppl{width:100%;border-collapse:collapse;font-size:.9rem}.ppl td{padding:9px 16px;border-top:1px solid var(--line);vertical-align:middle}.ppl tr:first-child td{border-top:0}
.ppl td.w{color:var(--sec);font-weight:500;font-size:.84rem}.ppl td.a{text-align:right;white-space:nowrap}.ppl .who{font-weight:700;color:var(--navy);margin-right:6px}.ppl .num{font-weight:600;color:var(--fg)}
.form{border:2px solid var(--accent);border-radius:10px;padding:10px 12px;display:flex;flex-direction:column;gap:10px;background:#f8fafd;margin:10px 16px}
.f{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px}.f label{font-size:12px;color:var(--sec);font-weight:600;display:flex;flex-direction:column;gap:4px}
.f select,.f input{font:inherit;font-size:14px;border:1px solid #c3ccd7;border-radius:6px;padding:0 10px;min-height:40px;background:#fff;color:var(--fg);width:100%}.f input[type=file]{padding:7px}
.hid{display:none}.note{font-size:13px;padding:8px 10px;border-radius:8px;background:var(--warn-soft);color:var(--warn);overflow-wrap:anywhere;margin:0 16px 10px}.note.ok{background:var(--ok-soft);color:var(--ok)}.note.bad{background:var(--bad-soft);color:var(--bad)}
.note.inb{margin:0}.row{display:flex;gap:8px;flex-wrap:wrap;align-items:center}.lg{width:100%;border-collapse:collapse;font-size:.82rem}.lg td{padding:4px 8px;border-top:1px solid var(--line);color:var(--sec)}.lg td:first-child{white-space:nowrap;color:var(--fg)}
.how p{margin:6px 0;font-size:.9rem}.cue{display:none;font-size:.72rem;color:var(--sec);padding:0 2px 4px}
@media (max-width:760px){.ppl td{display:block;padding:3px 16px}.ppl td.a{text-align:left;padding-bottom:10px}.ppl tr td:first-child{padding-top:10px}.ppl td{border-top:0}.ppl tr+tr td:first-child{border-top:1px solid var(--line)}.cue{display:block}}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
"""

JS = r"""
function post(url, data, isForm){var o={method:'POST',credentials:'same-origin',cache:'no-store'};
 if(isForm){o.body=data;}else{o.headers={'Content-Type':'application/json'};o.body=JSON.stringify(data||{});}
 return fetch(url,o).then(function(r){return r.json().catch(function(){return {ok:false,error:'http '+r.status};});});}
function say(el,msg,cls){var n=document.getElementById(el);if(!n)return;n.className='note '+(n.dataset.inb?'inb ':'')+(cls||'');n.textContent=msg;n.classList.remove('hid');}
function openIn(id){var n=document.getElementById(id);if(!n)return;var d=n.closest('details');while(d){d.open=true;d=d.parentElement?d.parentElement.closest('details'):null;}}
function toggle(id){var n=document.getElementById(id);if(!n)return;var open=n.classList.contains('hid');
 document.querySelectorAll('.form').forEach(function(x){x.classList.add('hid');});if(open){n.classList.remove('hid');openIn(id);n.scrollIntoView({block:'nearest'});}}
function caSave(key){var v=document.getElementById('ca_'+key).value;post(BASE+'/api/ca',{key:key,amount:v}).then(function(j){
 if(j.ok){location.reload();}else{say('msg_'+key,j.message||j.error,'bad');}});}
function caClear(key){post(BASE+'/api/ca',{key:key,clear:'1'}).then(function(j){if(j.ok){location.reload();}else{say('msg_'+key,j.message||j.error,'bad');}});}
function paidSave(key,btn){if(btn&&btn.disabled)return;var f=document.getElementById('pf_'+key);var fd=new FormData(f);fd.append('key',key);
 if(f.dataset.again==='1'){fd.append('again','1');}
 if(btn){btn.disabled=true;btn.dataset.t=btn.textContent;btn.textContent='Saving…';}
 function show(m,c){say('msg_'+key,m,c);var n=document.getElementById('msg_'+key);if(n){n.scrollIntoView({block:'nearest'});}}
 post(BASE+'/api/paid',fd,true).then(function(j){
  if(j.ok){if(btn){btn.textContent='Saved ✓';}
   if(j.file_error){show('Saved as paid. The challan was not kept: '+j.file_error,'');setTimeout(function(){location.reload();},2500);}
   else{show('Saved ✓ — this instalment is marked paid.','ok');setTimeout(function(){location.reload();},1500);}}
  else{if(btn){btn.disabled=false;btn.textContent=btn.dataset.t||'Save as paid';}
   if(j.again){f.dataset.again='1';show(j.message||'Press Save as paid again to confirm.','');}
   else{show(j.message||j.error,'bad');}}}).catch(function(){if(btn){btn.disabled=false;btn.textContent=btn.dataset.t||'Save as paid';}
   show('Not saved — the connection dropped. Press Save as paid again.','bad');});}
function paidUndo(a,key){if(a.dataset.sure!=='1'){a.dataset.sure='1';a.textContent='tap again to undo the paid mark';return false;}
 if(a.dataset.busy==='1'){return false;}a.dataset.busy='1';a.textContent='undoing…';
 post(BASE+'/api/paid',{key:key,undo:'1'}).then(function(j){if(j.ok){location.reload();}else{a.dataset.busy='';a.textContent='could not undo';}});return false;}
function monthMark(el,ym,undo){if(undo){if(el.dataset.sure!=='1'){el.dataset.sure='1';el.lastChild.textContent='tap again: undo';return;}}
 post(BASE+'/api/month',{ym:ym,undo:undo?'1':'0'}).then(function(j){if(j.ok){location.reload();}else{say('msg_months',j.message||j.error,'bad');}});}
function contactSave(code){var n=document.getElementById('cn_'+code).value,p=document.getElementById('cp_'+code).value;
 post(BASE+'/api/contact',{code:code,name:n,number:p}).then(function(j){if(j.ok){location.reload();}else{say('msg_contacts',j.message||j.error,'bad');}});}
function fbShow(person,fy,kind,label,pick){var box=document.getElementById('filebox');document.querySelectorAll('.form').forEach(function(x){x.classList.add('hid');});box.classList.remove('hid');
 document.getElementById('fb_title').textContent=label;document.getElementById('fb_person').value=person;
 var sel=document.getElementById('fb_fy'),txt=document.getElementById('fb_fy_text'),kd=document.getElementById('fb_kind');
 if(fy&&[].some.call(sel.options,function(o){return o.value===fy;})){sel.value=fy;txt.value='';}else{sel.value='other';txt.value=fy||'';}
 if(kind){kd.value=kind;}document.getElementById('fb_pick').classList.toggle('hid',!pick);document.getElementById('fb_undo').classList.add('hid');
 fbList();box.scrollIntoView({block:'nearest'});}
function fbFy(){var sel=document.getElementById('fb_fy');return sel.value==='other'?document.getElementById('fb_fy_text').value.trim():sel.value;}
function fbList(){var person=document.getElementById('fb_person').value,fy=fbFy(),kind=document.getElementById('fb_kind').value,l=document.getElementById('fb_list');
 if(!/^20\d\d-\d\d$/.test(fy)){l.textContent='The year as 2023-24, please.';return;}l.textContent='Reading…';
 fetch(BASE+'/api/files?person='+person+'&fy='+fy+'&kind='+kind,{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.json();}).then(function(j){
  l.innerHTML='';if(!j.ok){l.textContent=j.error||'could not read';return;}document.getElementById('fb_title').textContent=j.label||'';
  if(!j.files.length){l.textContent='No paper kept here yet.';return;}
  j.files.forEach(function(f){var a=document.createElement('a');a.href=BASE+'/file/'+f.id;a.target='_blank';a.className='btn sm q';a.textContent=f.name+' ('+Math.max(1,Math.round((f.bytes||0)/1024))+' KB, '+f.added+')';l.appendChild(a);l.appendChild(document.createTextNode(' '));});
 });}
function cell(person,fy,kind,label){fbShow(person,fy,kind,label,false);}
function paidCell(key,person,fy,label){fbShow(person,fy,'advance',label,false);var u=document.getElementById('fb_undo');u.classList.remove('hid');var a=u.querySelector('a');a.dataset.sure='';a.dataset.busy='';a.textContent='undo this paid mark';a.onclick=function(){return paidUndo(a,key);};}
function onePaper(person,label){fbShow(person,'',null,label,true);}
function anotherYear(person,label){fbShow(person,'other',null,label,true);document.getElementById('fb_fy_text').focus();}
function zipOpen(){toggle('zipbox');}
function zipUp(btn){var f=document.getElementById('zip_form');var inp=f.querySelector('input[type=file]');
 if(!inp.files.length){say('msg_zip','Choose the zip first.','bad');return;}if(btn.disabled)return;btn.disabled=true;btn.textContent='Filing the papers…';
 say('msg_zip','Sending '+inp.files[0].name+' ('+Math.round(inp.files[0].size/1048576)+' MB) and filing each paper — this takes a little while.','');
 post(BASE+'/api/zip',new FormData(f),true).then(function(j){btn.disabled=false;btn.textContent='Add the CA’s zip';
  if(!j.ok){say('msg_zip',j.message||j.error,'bad');return;}
  var by=Object.keys(j.by||{}).map(function(k){return k+': '+j.by[k];}).join(' · ');
  var sk=(j.skipped||[]).map(function(x){return x.name+' ('+x.why+')';}).join('; ');
  say('msg_zip','Filed '+j.filed+' paper'+(j.filed===1?'':'s')+(by?' — '+by:'')+'.'+(j.already?' '+j.already+' were already kept.':'')+(sk?' Not filed: '+sk+'.':''),j.skipped&&j.skipped.length?'':'ok');
  if(j.filed){setTimeout(function(){location.reload();},6000);}}).catch(function(){btn.disabled=false;btn.textContent='Add the CA’s zip';say('msg_zip','Not sent — the connection dropped. Try again.','bad');});}
function itrMark(person,fy){var d=document.getElementById('itrd_'+person+'_'+fy).value;post(BASE+'/api/itr',{person:person,fy:fy,date:d}).then(function(j){
 if(j.ok){location.reload();}else{say('msg_itr',j.message||j.error,'bad');}});}
function itrUndo(a,person,fy){if(a.dataset.sure!=='1'){a.dataset.sure='1';a.textContent='tap again to take back';return false;}
 post(BASE+'/api/itr',{person:person,fy:fy,undo:'1'}).then(function(j){if(j.ok){location.reload();}else{say('msg_itr',j.message||j.error,'bad');}});return false;}
function upload(){var fy=fbFy();if(!/^20\d\d-\d\d$/.test(fy)){say('msg_files','The year as 2023-24, please.','bad');return;}
 var inp=document.getElementById('fb_file');if(!inp.files.length){say('msg_files','Choose the paper first.','bad');return;}
 var fd=new FormData();fd.append('person',document.getElementById('fb_person').value);fd.append('fy',fy);fd.append('kind',document.getElementById('fb_kind').value);fd.append('file',inp.files[0]);
 post(BASE+'/api/upload',fd,true).then(function(j){if(j.ok){location.reload();}else{say('msg_files',j.message||j.error,'bad');}});}
"""

ACCT_SHORT = {"yes": "Yes Bank", "icici": "ICICI"}
RELATED = (("Month-end packs →", "/finance/packs", "the monthly accountant pack, month by month", ""),
           ("Bank & card statements →", "/finance/packs#d_shelf", "the statement shelf: locked and unplaced files", ""),
           ("Sanjeevni GST →", "/finance/packs/gst", "CMP-08 · GSTR-4 · Hemant’s filings", ""),
           ("Shavez’s month checklist →", "/finance/packs/checklist", "the papers scanned for the accountants", ""),
           ("Form 26AS / AIS ↗", PAY_URL, "on the Income Tax site, after login", "ext"),
           ("How it works", "#how", "the flow and the rules, on this page", ""),
           ("Accountants’ Tally — later", "", "entries checked against the system’s data", "soon"),
           ("X-rays page — later", "", "the 44ADA tax as a cost of the X-rays", "soon"))


def _shell(title, body):
    html = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=5">'
            '<title>%s</title>%s<style>%s</style></head><body>%s<script>var BASE=%s;%s</script></body></html>'
            % (_esc(title), FONT, CSS, body, json.dumps(BASE), JS))
    return Response(html, mimetype="text/html", headers={"Cache-Control": "no-store"})


def _deny_html():
    return _shell("Not permitted", '<div class="wrap"><div class="card"><div class="ch"><h2>Not permitted</h2></div><p class="in">This page is Dr Manoj’s alone.</p></div></div>'), 403


def _links(docs, person, fy, kind, words):
    rows = ((docs.get(person) or {}).get(fy) or {}).get(kind) or []
    if not rows:
        return '<span class="z">—</span>'
    return " · ".join('<a href="%s/file/%d" target="_blank" rel="noopener">%s</a>' % (BASE, r["id"], _esc(words if len(rows) == 1 else "%s %d" % (words, i + 1)))
                      for i, r in enumerate(rows))


def _band(v):
    nx = v["next"]
    o = ['<div class="band"><div class="wrap"><div class="t"><div class="l"><a class="btn w" href="%s">⌂ Portal</a><h1>Income tax</h1>'
         '<span class="y">Tax year %s</span><span class="next%s">Next: <b>%s</b> · %s · %s</span></div>'
         % (PORTAL, _esc(v["fy"]), " bad" if v["red"] else "", _dm(nx["due"]), "today" if nx["days"] == 0 else "%d day%s" % (nx["days"], "" if nx["days"] == 1 else "s"), _esc(nx["state"]))]
    o.append('<div class="acts"><a class="btn w" href="%s" target="_blank" rel="noopener">Pay on the IT site ↗</a><a class="btn w" href="%s" target="_blank" rel="noopener">e-Pay Tax ↗</a>'
             '</div><details class="rel" id="related"><summary><span class="btn">Related pages ▾</span></summary><div class="grid">' % (PAY_URL, EPAY_URL))
    for label, href, words, kind in RELATED:
        if kind == "soon":
            o.append('<a class="soon" href="#how"><b>%s</b><span>%s</span></a>' % (_esc(label), _esc(words)))
        else:
            o.append('<a href="%s"%s><b>%s</b><span>%s</span></a>' % (_esc(href), ' target="_blank" rel="noopener"' if kind == "ext" else "", _esc(label), _esc(words)))
    o.append('</div></details></div></div></div>')
    return "".join(o)


def _inst_cell(e, is_next):
    """One instalment cell of the advance-tax table."""
    if e["paid"]:
        body = '<span class="chip ok">✓ paid</span><span class="d"><span class="nw">%s · <span class="amt">₹&nbsp;%s</span></span> · %s</span>' % (
            _dm(e["paid_date"]), _inr(e["paid_amount_p"]), _esc(ACCT_SHORT.get(e["paid_account"], e["paid_account"] or "")))
        return '<td class="c%s" onclick="paidCell(\'%s\',\'%s\',\'%s\',\'%s\')" title="the challan · undo">%s</td>' % (
            " nx" if is_next else "", e["key"], e["key"].split(":")[0], fy_label(e["ty"]), _esc("%s · %s instalment" % (PERSON_NAME[e["key"].split(":")[0]], _dm(e["due"]))), body)
    if e["state"] == "old":
        body = '<span class="chip">before this page</span>'
    elif e["state"] == "over":
        body = '<span class="chip bad">overdue</span><span class="d">was due %s · %s</span>' % (
            _dm(e["due"]), ("CA’s figure <span class=\"amt\">₹&nbsp;%s</span>" % _inr(e["ca_amount_p"])) if e["ca_amount_p"] is not None else "no CA figure yet")
    elif e["state"] == "topay":
        body = '<span class="chip warn">to pay</span><span class="d">CA’s figure <span class="amt">₹&nbsp;%s</span> · %s</span>' % (_inr(e["ca_amount_p"]), _dm(e["ca_at"]))
    elif e["state"] == "await":
        asked = e.get("ca_nudged") or []
        body = '<span class="chip warn">awaiting CA</span><span class="d">open since %s%s</span>' % (
            _dm(e["opens"]), (" · CA asked " + ", ".join(asked[:2]) + (" … %d times" % len(asked) if len(asked) > 2 else "")) if asked else "")
    else:
        body = '<span class="chip">awaiting CA</span><span class="d">opens %s</span>' % _dm(e["opens"])
    return '<td%s>%s</td>' % (' class="nx"' if is_next else "", body)


def _advance(v):
    ty, today = v["ty"], v["today"]
    cols = instalments(ty)
    nx = next((it["due"] for it in cols if it["due"] >= today), None)
    o = ['<div class="card" id="adv"><div class="ch"><h2>Advance tax %s</h2><span class="r">paid so far <b>₹&nbsp;%s</b> across the three · 15-Jun 15%% · 15-Sep 45%% · 15-Dec 75%% · 15-Mar 100%%</span></div>'
         '<div class="cue">← scroll sideways →</div><div class="scroll"><table class="tbl"><thead><tr><th>Person</th>' % (_esc(v["fy"]), _inr(v["paid_total_p"]) or "0")]
    for it in cols:
        o.append('<th class="nx">Next · %s · %d%%</th>' % (_dm(it["due"]), it["pct"]) if it["due"] == nx else '<th>%s</th>' % _dm(it["due"]))
    o.append('<th></th></tr></thead><tbody>')
    for p in v["people"]:
        c = p["cur"]
        carried = [e for e in p["strip"] if e["ty"] < ty]
        o.append('<tr><td class="p">%s<i>%s</i>%s</td>' % (_esc(p["name"]), _esc(p["basis"]),
                 "".join('<i class="bad">%s (%s): %s%s</i>' % (_dm(e["due"]), fy_label(e["ty"]), _esc(e["words"]),
                         (" · CA’s figure ₹&nbsp;%s" % _inr(e["ca_amount_p"])) if e["ca_amount_p"] is not None else "") for e in carried)))
        by_n = {e["n"]: e for e in p["strip"] if e["ty"] == ty}
        for it in cols:
            o.append(_inst_cell(by_n[it["n"]], it["due"] == nx))
        if c["paid"]:
            o.append('<td class="a"><span class="chip ok">all paid</span></td>')
        else:
            o.append('<td class="a"><button class="btn sm s" onclick="toggle(\'caf_%s\')">CA’s figure</button> <button class="btn sm" onclick="toggle(\'pdf_%s\')">Mark paid</button></td>' % (c["key"], c["key"]))
        o.append('</tr>')
    o.append('</tbody></table></div><div class="foot">Tap a paid cell for its challan or to undo it · <b>Needs you now: %s</b> · your own reminder comes daily once a CA figure is in, until marked paid.</div>'
             % _esc(v["needs"] or "nothing"))
    for p in v["people"]:
        c = p["cur"]
        if c["paid"]:
            continue
        k = c["key"]
        o.append('<div id="msg_%s" class="note hid"></div>' % k)
        o.append('<div id="caf_%s" class="form hid"><div class="row"><b>CA’s figure — %s · %s instalment (%d%%)</b></div>'
                 '<div class="f"><label>Amount (₹)<input id="ca_%s" type="text" inputmode="numeric" placeholder="Type the amount" value="%s"></label></div>'
                 '<div class="row"><button class="btn g" onclick="caSave(\'%s\')">Save the CA’s figure</button>%s<button class="btn q" onclick="toggle(\'caf_%s\')">Close</button></div></div>'
                 % (k, _esc(p["name"]), _dm(c["due"]), c["pct"], k, _inr(c["ca_amount_p"]) if c["ca_amount_p"] is not None else "", k,
                    ('<button class="btn q" onclick="caClear(\'%s\')">Clear</button>' % k) if c["ca_amount_p"] is not None else "", k))
        o.append('<div id="pdf_%s" class="form hid"><div class="row"><b>Mark paid — %s · %s instalment</b><span class="mut">Yes Bank savings by default; ICICI savings in the list.</span></div>'
                 '<form id="pf_%s" onsubmit="return false"><div class="f"><label>Paid from<select name="account">%s</select></label>'
                 '<label>Date paid<input name="date" type="date" value="%s"></label>'
                 '<label>Amount (₹)<input name="amount" type="text" inputmode="numeric" placeholder="Type the amount" value="%s"></label>'
                 '<label>Challan (optional)<input name="file" type="file" accept=".pdf,.jpg,.jpeg,.png"></label></div></form>'
                 '<div class="row"><button class="btn g" onclick="paidSave(\'%s\',this)">Save as paid</button><button class="btn q" onclick="toggle(\'pdf_%s\')">Close</button></div></div>'
                 % (k, _esc(p["name"]), _dm(c["due"]), k,
                    "".join('<option value="%s">%s (%s)</option>' % (a["code"], _esc(a["name"]), _esc(p["name"].split(" ")[-1] if p["code"] == "huf" else p["name"])) for a in v["accounts"]),
                    today, _inr(c["ca_amount_p"]) if c["ca_amount_p"] is not None else "", k, k))
    o.append('</div>')
    return "".join(o)


def _accounts(v):
    ty = v["ty"]
    by = {m["ym"]: m for m in v["months"]}
    yms = sorted(ym for ym in by if ym < "%d-04" % ty) + ["%d-%02d" % (ty + (1 if mm < 4 else 0), mm) for mm in (4, 5, 6, 7, 8, 9, 10, 11, 12, 1, 2, 3)]
    o = ['<div class="card" id="acc"><div class="ch"><h2>Accounts &amp; the CA</h2><span class="r">accountants asked from the 10th each month until you mark the month received · in a due month the entries go to the CA by the 5th</span></div>'
         '<div id="msg_months" class="note hid"></div><div class="accrow"><span class="leg">Apr–Mar</span><div class="months">']
    for ym in yms:
        m = by.get(ym)
        lab = MON[int(ym[5:7]) - 1] + ("" if ym >= "%d-04" % ty else " ’%s" % ym[2:4])
        if m is None:
            o.append('<div class="m"><b>%s</b>—</div>' % _esc(lab))
        elif m["state"] == "ok":
            o.append('<button type="button" class="m tap %s" onclick="monthMark(this,\'%s\',1)"><b>%s</b>%s</button>'
                     % ("ca" if m["due_month"] else "ok", ym, _esc(lab), "with CA" if m["due_month"] else "received"))
        elif m["state"] == "nudge":
            o.append('<button type="button" class="m tap due" onclick="monthMark(this,\'%s\',0)"><b>%s</b>asked since %s</button>' % (ym, _esc(lab), _dm(m["start"])))
        elif m["state"] == "wait":
            o.append('<button type="button" class="m tap" onclick="monthMark(this,\'%s\',0)"><b>%s</b>from %s</button>' % (ym, _esc(lab), _dm(m["start"])))
        else:
            o.append('<div class="m"><b>%s</b>earlier</div>' % _esc(lab))
    o.append('</div><span class="leg"><i style="background:#a9dcbb"></i>received by you<i style="background:#b7cbee"></i>with the CA<i style="background:#ecd58f"></i>being asked · tap a month to mark or undo</span></div></div>')
    return "".join(o)


def _returns(v):
    rv, docs, itr = v["returns"], v["docs"], v["itr"]
    filed = [p for p in rv["people"] if p["filed"]]
    dates = {p["date"] for p in itr_dates(v, rv["fy"]) if p}
    if len(filed) == 3:
        head = "FY %s: all three filed%s" % (rv["fy"], (" " + _dmy(list(dates)[0])) if len(dates) == 1 else ", acknowledgements kept")
    else:
        head = "FY %s: %d of 3 filed · due %s" % (rv["fy"], len(filed), _dmy(rv["due"]))
    nxt_ty = rv["ty"] + 1
    o = ['<div class="card" id="ret"><details class="fold"><summary class="ch"><h2>Returns filed</h2><span class="r">%s, no audit · %s · next FY %s, due %s</span></summary>'
         '<div id="msg_itr" class="note hid"></div><div class="line">' % (_esc(rv["form"]), _esc(head), fy_label(nxt_ty), _dmy(itr_due(nxt_ty).isoformat()))]
    for code, name, _b in PERSONS:
        rows = itr.get(code) or []
        words = " · ".join("FY %s %s" % (r["fy"], ("filed " + _dmy(r["date"])) if r["how"] == "mark" else ("ack kept" if r["how"] == "file" else r["words"]))
                           for r in rows if r["fy"] != fy_label(nxt_ty))[:160]
        cur = next((r for r in rows if r["fy"] == rv["fy"]), None)
        chip = ('<span class="chip ok">filed</span>' if cur and cur["filed"] else ('<span class="chip bad">not filed</span>' if cur and cur["tone"] == "red" else '<span class="chip warn">due</span>'))
        o.append('<details><summary><span>%s <span class="s">· %s</span></span>%s</summary><div class="cue">← scroll sideways →</div><div class="scroll"><table class="sub"><thead><tr><th>FY</th><th>Filed</th><th>Acknowledgement</th><th>Computation</th><th>26AS / AIS</th><th></th></tr></thead>'
                 % (_esc(name), _esc(words or "nothing kept yet"), chip))
        for r in rows:
            if r["how"] == "mark":
                filed_w, act = _dmy(r["date"]), '<a href="#" class="btn sm q" onclick="return itrUndo(this,\'%s\',\'%s\')">undo filed</a>' % (code, r["fy"])
            elif r["how"] == "file":
                filed_w, act = "acknowledgement kept", ""
            else:
                filed_w = '<span class="z">%s</span>' % _esc(r["words"])
                act = ""
                if r["fy"] == rv["fy"]:
                    act = ('<span class="row"><input id="itrd_%s_%s" type="date" value="%s" style="font:inherit;font-size:.82rem;border:1px solid #c3ccd7;border-radius:6px;padding:3px 6px">'
                           '<button class="btn sm g" onclick="itrMark(\'%s\',\'%s\')">Mark filed</button></span>' % (code, r["fy"], v["today"], code, r["fy"]))
                elif r["ca_asked"]:
                    act = '<span class="z">CA asked %s</span>' % _esc(", ".join(r["ca_asked"][:3]))
            o.append('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
                r["fy"], filed_w, _links(docs, code, r["fy"], "itr", "ITR-3 ack"), _links(docs, code, r["fy"], "computation", "computation"),
                _links(docs, code, r["fy"], "26as", "26AS / AIS"), act))
        o.append('</table></div></details>')
    o.append('</div></details></div>')
    return "".join(o)


def itr_dates(v, fy):
    return [next((r for r in (v["itr"].get(code) or []) if r["fy"] == fy), None) for code, _n, _b in PERSONS]


def _documents(v):
    f, tot = v["files"], v["files"]["totals"]
    all_n = sum(t["papers"] for t in tot.values())
    yrs = sorted({r["fy"] for r in f["rows"] if any(c["n"] for c in r["cells"])})
    span = ("%s to %s" % (yrs[0], yrs[-1])) if len(yrs) > 1 else (yrs[0] if yrs else "none yet")
    o = ['<div class="card" id="files"><details class="fold"><summary class="ch"><h2>Tax documents</h2><span class="r">every paper, by person and year — computations, returns, 26AS/AIS, advance-tax challans, notices · %d paper%s kept, %s</span></summary>'
         '<div id="msg_files" class="note hid"></div><div id="msg_zip" class="note hid"></div><div class="line">' % (all_n, "" if all_n == 1 else "s", _esc(span))]
    for code, name, _b in PERSONS:
        t = tot[code]
        rows = [r for r in f["rows"] if r["person"] == code]
        o.append('<details><summary><span>%s <span class="s">· %d paper%s · %d year%s · %s: %d of 4 instalments paid</span></span><span class="chip">%d year%s</span></summary>'
                 '<div class="hd"><span class="t">%s — tap a number to open or add a paper</span><span class="b"><button class="btn sm s" onclick="zipOpen()">Add the CA’s zip</button>'
                 '<button class="btn sm" onclick="onePaper(\'%s\',\'%s\')">Add one paper</button><button class="btn sm q" onclick="anotherYear(\'%s\',\'%s\')">Another year</button></span></div>'
                 '<div class="cue">← scroll sideways →</div><div class="scroll"><table class="sub"><thead><tr><th>Year</th>%s</tr></thead>'
                 % (_esc(name), t["papers"], "" if t["papers"] == 1 else "s", t["years"], "" if t["years"] == 1 else "s", v["fy"], t["paid_now"], t["years"], "" if t["years"] == 1 else "s",
                    _esc(name), code, _esc(name + " — a paper"), code, _esc(name + " — another year"),
                    "".join('<th>%s</th>' % _esc(lab) for _k, lab in FILE_KINDS)))
        for r in rows:
            o.append('<tr><td>%s</td>' % r["fy"])
            for c in r["cells"]:
                label = _esc("%s · %s · %s" % (name, r["fy"], FILE_KIND_LABEL[c["kind"]]))
                inner = ('<span class="n">%d</span>' % c["n"]) if c["n"] else '<span class="z">—</span>'
                if c["kind"] == "advance" and r["fy"] == v["fy"]:
                    inner = (inner + ' <span class="z">· %d of 4 paid</span>' % c["paid"]) if c["n"] else '<span class="z">%d of 4 paid</span>' % c["paid"]
                o.append('<td class="c" onclick="cell(\'%s\',\'%s\',\'%s\',\'%s\')">%s</td>' % (code, r["fy"], c["kind"], label, inner))
            o.append('</tr>')
        o.append('</table></div></details>')
    o.append('</div>')
    o.append('<div id="zipbox" class="form hid"><div class="row"><b>The CA’s zip — every paper filed by person, year and kind</b><span class="mut">from the folder and file names; a paper already kept is skipped</span></div>'
             '<form id="zip_form" onsubmit="return false"><div class="f"><label>The zip<input name="file" type="file" accept=".zip"></label></div></form>'
             '<div class="row"><button class="btn g" onclick="zipUp(this)">Add the CA’s zip</button><button class="btn q" onclick="toggle(\'zipbox\')">Close</button></div></div>')
    o.append('<div id="filebox" class="form hid"><div class="row"><b id="fb_title"></b></div><div id="fb_list" class="row"></div>'
             '<div id="fb_undo" class="hid"><a href="#" class="btn sm q" onclick="return false">undo this paid mark</a></div>'
             '<input type="hidden" id="fb_person"><div id="fb_pick" class="f hid"><label>Year<select id="fb_fy" onchange="document.getElementById(\'fb_fy_text\').classList.toggle(\'hid\',this.value!==\'other\');fbList()">%s<option value="other">another year…</option></select>'
             '<input id="fb_fy_text" type="text" placeholder="2023-24" class="hid" onchange="fbList()"></label><label>Kind<select id="fb_kind" onchange="fbList()">%s</select></label></div>'
             '<div class="f"><label>Add a paper<input id="fb_file" type="file"></label></div>'
             '<div class="row"><button class="btn g" onclick="upload()">Upload</button><button class="btn q" onclick="document.getElementById(\'filebox\').classList.add(\'hid\')">Close</button></div></div>'
             % ("".join('<option value="%s">%s</option>' % (fy, fy) for fy in f["fys"]), "".join('<option value="%s">%s</option>' % (k, _esc(lab)) for k, lab in FILE_KINDS)))
    o.append('</details></div>')
    return "".join(o)


def _people(v):
    cs = {c["code"]: c for c in v["contacts"]}
    sent = [r for r in v["nudge_log"] if r["status"] in ("queued", "sent", "already")]

    def num(c):
        return ("ends %s" % c["ends"]) if c["set"] else "no number"
    o = ['<div class="card" id="people"><details class="fold"><summary class="ch"><h2>People &amp; reminders</h2><span class="r">2 accountants · %s · you · WhatsApp from the reception phone at %s · sent this year: %s</span></summary>'
         '<div id="msg_contacts" class="note hid"></div><table class="ppl">'
         % (_esc(cs["ca"]["name"] or "the CA"), HOUR, ("%d" % len(sent)) if sent else "none yet")]
    o.append('<tr><td><span class="who">Accountants</span> <span class="num">1 · %s · %s</span> &nbsp; <span class="num">2 · %s · %s</span></td>'
             '<td class="w">asked every month from the 10th until you mark the month received · in a due month the entries go to the CA by the 5th</td>'
             '<td class="a"><button class="btn sm q" onclick="toggle(\'cf_acct\')">Edit</button></td></tr>'
             % (_esc(cs["acct1"]["name"] or "—"), num(cs["acct1"]), _esc(cs["acct2"]["name"] or "—"), num(cs["acct2"])))
    o.append('<tr><td><span class="who">CA</span> <span class="num">%s · %s</span> &nbsp; <span class="who">You</span> <span class="chip ok">on</span></td>'
             '<td class="w">CA: in a due month on the 7th, the 9th, then daily until the figure is in; returns 1-Jul, 1-Aug, 15-Aug, daily from 25-Aug · You: daily once a CA figure is in, until marked paid; red here after the due date</td>'
             '<td class="a"><button class="btn sm q" onclick="toggle(\'cf_ca\')">Edit</button></td></tr></table>'
             % (_esc(cs["ca"]["name"] or "—"), num(cs["ca"])))
    for fid, codes in (("cf_acct", ("acct1", "acct2")), ("cf_ca", ("ca",))):
        o.append('<div id="%s" class="form hid"><div class="f">' % fid)
        for code in codes:
            c = cs[code]
            o.append('<label>%s — name<input id="cn_%s" type="text" value="%s"></label><label>%s — WhatsApp number (%s)<input id="cp_%s" type="tel" placeholder="10 digits, blank to keep" value=""></label>'
                     '<span class="row"><button class="btn sm g" onclick="contactSave(\'%s\')">Save %s</button></span>'
                     % (_esc(c["label"]), code, _esc(c["name"]), _esc(c["label"]), num(c) + (", from the packs page" if c["source"] == "packs" else ""), code, code, _esc(c["label"])))
        o.append('</div><div class="row"><button class="btn q" onclick="toggle(\'%s\')">Close</button></div></div>' % fid)
    o.append('<details><summary class="in mut" style="display:block;font-weight:600">Reminders sent this year — %s ▾</summary>' % ("%d line%s" % (len(v["nudge_log"]), "" if len(v["nudge_log"]) == 1 else "s") if v["nudge_log"] else "none yet"))
    if v["nudge_log"]:
        o.append('<div class="in scroll"><table class="lg">')
        for r in v["nudge_log"]:
            o.append('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (_dm(r["day"]), _esc({"acct": "accountants", "ca": "the CA", "owner": "you"}.get(r["who"], r["who"])),
                     _esc(("returns " + r["ref"][4:]) if str(r["ref"] or "").startswith("itr:") else ("months " + r["ref"] if r["ref"] else "advance tax")), _esc(r["status"]), _esc(r["note"] or "")))
        o.append('</table></div>')
    else:
        o.append('<div class="in mut">Each one will be listed here: date · who · what · sent or failed.</div>')
    o.append('</details></details></div>')
    return "".join(o)


def _how():
    return ('<div class="card" id="how"><details class="fold"><summary class="ch"><h2>How it works</h2><span class="r">the flow and the rules</span></summary><div class="in how">'
            '<p><b>Due months:</b> June · September · December · March (15-Jun 15% · 15-Sep 45% · 15-Dec 75% · 15-Mar 100%). Income-tax Act, 2025 (s.408); advance tax for the three persons you file for. '
            'Dr Manoj’s own income is presumptive (s.58(2), old 44ADA): the CA may choose one payment by 15-Mar.</p>'
            '<p><b>Every month, from the 10th:</b> the accountants are asked to send you the updated accounts, until you mark the month received.</p>'
            '<p><b>Due month, by the 5th:</b> the accountants update the previous month’s entries and present the data to the CA (asked from the 1st).</p>'
            '<p><b>Due month, 7th, 9th, then daily:</b> the CA reviews, raises queries to the accountants and you, and sends the amounts.</p>'
            '<p><b>You — “CA’s figure”:</b> type the amount; the CA’s reminders stop. <b>Mark paid:</b> account, date, amount; challan optional; your reminders stop.</p>'
            '<p><b>Returns:</b> ITR-3, no audit, due 31 August; a belated return to 31 December. Nudges from FY 2026-27.</p>'
            '<p><b>Later, on this page:</b> the accountants’ Tally entries checked against the system’s data; the 44ADA tax as a cost on the X-rays page.</p>'
            '<p class="mut">Amounts are never guessed: a cell waits as “awaiting CA” until the CA’s figure is typed. Phone numbers are shown as their last 4 only.</p>'
            '</div></details></div>')


def render(v):
    return _band(v) + '<div class="wrap">' + _advance(v) + _accounts(v) + _returns(v) + _documents(v) + _people(v) + _how() + '</div>'


@bp.route(BASE)
def page():
    u, err = _owner()
    if err:
        return _deny_html()
    return _shell("Income tax", render(view(_con())))


# ============================================================================================ CLI
def main(argv):
    if "--daily" in argv:
        db = argv[argv.index("--db") + 1] if "--db" in argv else None
        today = dt.date.fromisoformat(argv[argv.index("--today") + 1]) if "--today" in argv else None
        r = daily(today=today, dry="--dry" in argv, db_path=db)
        return 1 if r.get("error") else 0
    if "--view" in argv:
        db = argv[argv.index("--db") + 1] if "--db" in argv else None
        today = dt.date.fromisoformat(argv[argv.index("--today") + 1]) if "--today" in argv else None
        con = _con_own(db)
        try:
            print(json.dumps(view(con, today), ensure_ascii=False, indent=1, default=str))
        finally:
            con.close()
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
