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
VERSION = "S1610"  # S1280 + S1294 (the e-Pay Tax pre-login link) + S1319 (Save as paid once; a not-yet-open instalment twice; undo on the strip)
#                   + S1610 (25-Dec-2026, his "Yes" 09:38: the CA's zip filed by person / year / kind; the returns card; the ITR nudges)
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
    rows = []
    for code, name, _b in PERSONS:
        for fy in fys:
            cells = []
            for k, lab in FILE_KINDS:
                n = counts.get((code, fy, k), 0)
                if k == "advance":
                    p = paid.get((code, fy), 0)
                    cells.append(dict(kind=k, n=n, words=("%d of 4 paid" % p) + (" · %d file%s" % (n, "" if n == 1 else "s") if n else ""),
                                      tone="ok" if p == 4 else ("amber" if p else "grey")))
                else:
                    cells.append(dict(kind=k, n=n, words=("✓ %d" % n) if n else "—", tone="ok" if n else "grey"))
            rows.append(dict(person=code, name=name, fy=fy, cells=cells))
    return dict(rows=rows, fys=fys, older=older)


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
    nudges = _nudges(con, "%d-04-01" % ty)
    since = since_of(con)
    people = [person_view(con, c, today, rows, nudges, since) for c, _n, _b in PERSONS]
    nd = next_due(today)
    days = (dt.date.fromisoformat(nd["due"]) - today).days
    unpaid_over = [p for p in people if p["cur"]["state"] == "over"]
    return dict(ok=True, today=today.isoformat(), ty=ty, fy=fy_label(ty), pay_url=PAY_URL, epay_url=EPAY_URL, hour=HOUR,
                next=dict(due=nd["due"], pct=nd["pct"], days=days, words="Next: %s · %d%% · %s" % (
                    _dm(nd["due"]), nd["pct"], "today" if days == 0 else ("%d day%s" % (days, "" if days == 1 else "s")))),
                red=bool(unpaid_over), since=since, people=people, months=months_view(con, today, since), contacts=contacts_view(con),
                files=files_view(con, today), accounts=[dict(code=c, name=n) for c, n in ACCOUNTS], returns=returns_view(con, today),
                nudge_words=_nudge_words(con, today))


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


# ============================================================================================ the page
CSS = """
*{box-sizing:border-box}body{margin:0;background:#EEF1F5;color:#17202B;font:15px/1.45 Inter,"Segoe UI",system-ui,sans-serif}
.wrap{max-width:1340px;margin:0 auto;padding:12px 14px 28px;display:flex;flex-direction:column;gap:12px}
a{color:#1F5FBF}h1{margin:0;font-size:19px}h2{margin:0;font-size:15px}
header.top{background:#17202B;color:#fff;border-radius:10px;padding:10px 14px;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px}
header.top a.home{color:#C9D2DD;font-size:13px;text-decoration:none}.sub{font-size:13px;color:#C9D2DD}
.chip{display:inline-block;font-size:12px;font-weight:600;border-radius:999px;padding:5px 10px;background:#F5F7F9;color:#5A6573}
.chip.red{background:#B42318;color:#fff}.chip.amb{background:#FFF6E5;color:#8A5300}.chip.ok{background:#E8F3EC;color:#2E5E3F}
.btn{font:inherit;font-size:13px;font-weight:600;border-radius:8px;padding:0 14px;min-height:44px;display:inline-flex;align-items:center;gap:6px;cursor:pointer;text-decoration:none;border:1px solid #C3CCD7;background:#fff;color:#17202B}
.btn.blue{background:#1F5FBF;color:#fff;border-color:#1F5FBF}.btn.green{background:#2E5E3F;color:#fff;border-color:#2E5E3F}.btn.sm{min-height:36px;font-size:12px;padding:0 10px}
section.card{background:#fff;border:1px solid #DCE2E9;border-radius:10px;padding:12px 14px;display:flex;flex-direction:column;gap:10px}
.row{display:flex;justify-content:space-between;align-items:baseline;gap:8px;flex-wrap:wrap}.mut{font-size:12px;color:#5A6573}
.flow{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:8px}.flow div{border-radius:8px;padding:10px;font-size:13px;line-height:1.4;background:#F5F7F9}
.flow .d{background:#FFF6E5}.flow .g{background:#E8F3EC}
.people{display:flex;flex-wrap:wrap;gap:10px}.people section.card{flex:1 1 380px;min-width:0}
.box{border-radius:8px;padding:10px;display:flex;flex-direction:column;gap:6px}.box .amt{font-size:20px;font-weight:700}.box .st{font-size:12px;color:#3B4552}
.strip{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:4px}.strip div{border-radius:6px;padding:6px;font-size:12px;line-height:1.35;background:#F5F7F9}
.strip .ok{background:#E8F3EC}.strip .red{background:#FDEFEE}.strip .amber{background:#FFF6E5}
.f{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px}.f label{font-size:12px;color:#5A6573;font-weight:600;display:flex;flex-direction:column;gap:4px}
.f select,.f input{font:inherit;font-size:14px;border:1px solid #C3CCD7;border-radius:6px;padding:0 10px;min-height:44px;background:#fff;color:#17202B;width:100%}
.f input[type=file]{padding:8px}
.hid{display:none}.form{border:2px solid #1F5FBF;border-radius:10px;padding:10px;display:flex;flex-direction:column;gap:10px;background:#F8FAFD}
table.t{width:100%;border-collapse:collapse;font-size:13px;min-width:900px}.t th,.t td{padding:8px 10px;border-bottom:1px solid #E6EAF0;text-align:left;vertical-align:top}
.t thead th{background:#F5F7F9;color:#5A6573;font-size:12px}.t td.c{cursor:pointer}.t td.c:hover{background:#F5F7F9}
.ok{color:#2E5E3F}.amb{color:#8A5300}.redt{color:#B42318}.grey{color:#5A6573}
.note{font-size:13px;padding:8px 10px;border-radius:8px;background:#FFF6E5;color:#8A5300;overflow-wrap:anywhere}.note.ok{background:#E8F3EC;color:#2E5E3F}.note.bad{background:#FDEFEE;color:#B42318}
.who span{display:block;font-size:13px;line-height:1.5}.contacts{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px}
.contacts .one{border:1px solid #DCE2E9;border-radius:8px;padding:10px;display:flex;flex-direction:column;gap:6px}
"""

JS = r"""
function post(url, data, isForm){var o={method:'POST',credentials:'same-origin',cache:'no-store'};
 if(isForm){o.body=data;}else{o.headers={'Content-Type':'application/json'};o.body=JSON.stringify(data||{});}
 return fetch(url,o).then(function(r){return r.json().catch(function(){return {ok:false,error:'http '+r.status};});});}
function say(el,msg,cls){var n=document.getElementById(el);if(!n)return;n.className='note '+(cls||'');n.textContent=msg;n.classList.remove('hid');}
function toggle(id){var n=document.getElementById(id);if(!n)return;var open=n.classList.contains('hid');
 document.querySelectorAll('.form').forEach(function(x){x.classList.add('hid');});if(open){n.classList.remove('hid');n.scrollIntoView({block:'nearest'});}}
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
function paidUndo(key){post(BASE+'/api/paid',{key:key,undo:'1'}).then(function(j){if(j.ok){location.reload();}else{say('msg_'+key,j.message||j.error,'bad');}});}
function stripUndo(a,key){if(a.dataset.sure!=='1'){a.dataset.sure='1';a.textContent='tap again to undo';return false;}
 if(a.dataset.busy==='1'){return false;}a.dataset.busy='1';a.textContent='undoing…';
 post(BASE+'/api/paid',{key:key,undo:'1'}).then(function(j){if(j.ok){location.reload();}else{a.dataset.busy='';a.textContent='could not undo';}});return false;}
function monthMark(ym,undo){post(BASE+'/api/month',{ym:ym,undo:undo?'1':'0'}).then(function(j){if(j.ok){location.reload();}else{say('msg_months',j.message||j.error,'bad');}});}
function contactSave(code){var n=document.getElementById('cn_'+code).value,p=document.getElementById('cp_'+code).value;
 post(BASE+'/api/contact',{code:code,name:n,number:p}).then(function(j){if(j.ok){location.reload();}else{say('msg_contacts',j.message||j.error,'bad');}});}
function cell(person,fy,kind,label){var box=document.getElementById('filebox');box.classList.remove('hid');
 document.getElementById('fb_title').textContent=label;document.getElementById('fb_list').textContent='Reading…';
 document.getElementById('fb_person').value=person;document.getElementById('fb_fy').value=fy;document.getElementById('fb_kind').value=kind;
 fetch(BASE+'/api/files?person='+person+'&fy='+fy+'&kind='+kind,{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.json();}).then(function(j){
  var l=document.getElementById('fb_list');l.innerHTML='';if(!j.ok){l.textContent=j.error||'could not read';return;}
  if(!j.files.length){l.textContent='No file kept yet.';return;}
  j.files.forEach(function(f){var a=document.createElement('a');a.href=BASE+'/file/'+f.id;a.target='_blank';a.className='btn sm';a.textContent=f.name+' ('+Math.max(1,Math.round((f.bytes||0)/1024))+' KB, '+f.added+')';l.appendChild(a);l.appendChild(document.createTextNode(' '));});
 });box.scrollIntoView({block:'nearest'});}
function zipUp(btn){var f=document.getElementById('zip_form');var inp=f.querySelector('input[type=file]');
 if(!inp.files.length){say('msg_zip','Choose the zip first.','bad');return;}if(btn.disabled)return;btn.disabled=true;btn.textContent='Filing the papers…';
 say('msg_zip','Sending '+inp.files[0].name+' ('+Math.round(inp.files[0].size/1048576)+' MB) and filing each paper — this takes a little while.','');
 post(BASE+'/api/zip',new FormData(f),true).then(function(j){btn.disabled=false;btn.textContent='Add the CA’s zip';
  if(!j.ok){say('msg_zip',j.message||j.error,'bad');return;}
  var by=Object.keys(j.by||{}).map(function(k){return k+': '+j.by[k];}).join(' · ');
  var sk=(j.skipped||[]).map(function(x){return x.name+' ('+x.why+')';}).join('; ');
  say('msg_zip','Filed '+j.filed+' paper'+(j.filed===1?'':'s')+(by?' — '+by:'')+'.'+(j.already?' '+j.already+' were already kept.':'')+(sk?' Not filed: '+sk+'.':''),j.skipped&&j.skipped.length?'':'ok');
  if(j.filed){setTimeout(function(){location.reload();},6000);}}).catch(function(){btn.disabled=false;btn.textContent='Add the CA’s zip';say('msg_zip','Not sent — the connection dropped. Try again.','bad');});}
function itrMark(person,fy){var d=document.getElementById('itrd_'+person).value;post(BASE+'/api/itr',{person:person,fy:fy,date:d}).then(function(j){
 if(j.ok){location.reload();}else{say('msg_itr',j.message||j.error,'bad');}});}
function itrUndo(a,person,fy){if(a.dataset.sure!=='1'){a.dataset.sure='1';a.textContent='tap again to take back';return false;}
 post(BASE+'/api/itr',{person:person,fy:fy,undo:'1'}).then(function(j){if(j.ok){location.reload();}else{say('msg_itr',j.message||j.error,'bad');}});return false;}
function upload(){var f=document.getElementById('fb_form');var fd=new FormData(f);post(BASE+'/api/upload',fd,true).then(function(j){
 if(j.ok){location.reload();}else{say('msg_files',j.message||j.error,'bad');}});}
"""


def _shell(title, body):
    html = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=5">'
            '<title>%s</title><style>%s</style></head><body><div class="wrap">%s</div><script>var BASE=%s;%s</script></body></html>'
            % (_esc(title), CSS, body, json.dumps(BASE), JS))
    return Response(html, mimetype="text/html", headers={"Cache-Control": "no-store"})


def _deny_html():
    return _shell("Not permitted", '<section class="card"><h2>Not permitted</h2><p>This page is Dr Manoj’s alone.</p></section>'), 403


def render(v):
    o = []
    o.append('<header class="top"><div style="display:flex;align-items:baseline;gap:10px;flex-wrap:wrap"><a class="home" href="%s">← Home</a>'
             '<h1>Income tax</h1><span class="sub">Tax year %s · Income-tax Act, 2025</span></div>'
             '<div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center"><span class="chip %s">%s</span>'
             '<a class="btn blue" href="%s" target="_blank" rel="noopener">Pay on the Income Tax site ↗</a>'
             '<a class="btn" href="%s" target="_blank" rel="noopener">e-Pay Tax (without login) ↗</a></div></header>'
             % (PORTAL, _esc(v["fy"]), "red" if (v["red"] or v["next"]["days"] <= 7) else "amb", _esc(v["next"]["words"]), PAY_URL, EPAY_URL))
    # how it flows
    o.append('<section class="card"><div class="row"><h2>How it flows</h2><span class="mut">Due months: June · September · December · March</span></div>'
             '<div class="flow"><div><b>Every month · from the 10th</b><br>Accountants are nudged to send you the updated accounts, until you mark them received.</div>'
             '<div class="d"><b>Due month · by the 5th</b><br>Accountants update the previous month’s entries and present the data to the CA.</div>'
             '<div class="d"><b>Due month · 7th, 9th, then daily</b><br>CA is nudged to review, raise queries to the accountants and you, and send the amounts.</div>'
             '<div class="d"><b>You: “CA’s figure received”</b><br>Type the amount on each card. The CA’s nudges stop.</div>'
             '<div class="g"><b>You pay · mark paid</b><br>Pick the account, the date and the amount. Challan optional. Your reminders stop.</div></div></section>')
    # the accountants' strip
    o.append('<section class="card"><div class="row"><h2>Accountants — updated accounts to you</h2><span class="mut">Nudged from the 10th each month until marked received · in a due month from the 1st (entries by the 5th)</span></div>'
             '<div id="msg_months" class="note hid"></div><div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center">')
    for m in v["months"]:
        cls = {"ok": "ok", "nudge": "amb"}.get(m["state"], "")
        o.append('<span class="chip %s">%s</span>' % (cls, _esc(m["words"])))
        if m["state"] == "ok":
            o.append('<button class="btn sm" onclick="monthMark(\'%s\',1)">undo</button>' % m["ym"])
        else:
            o.append('<button class="btn sm" onclick="monthMark(\'%s\',0)">Mark %s received</button>' % (m["ym"], MON[int(m["ym"][5:7]) - 1]))
    if not v["months"]:
        o.append('<span class="mut">The first month of this tax year is not over yet.</span>')
    o.append('</div></section>')
    # the three cards
    o.append('<div class="people">')
    for p in v["people"]:
        c = p["cur"]
        k = c["key"]
        o.append('<section class="card"><div class="row"><h2 style="font-size:16px">%s</h2><span class="mut">%s</span></div>'
                 '<span class="mut">%s</span><div class="box" style="background:%s"><span style="font-size:12px;font-weight:700;color:%s">%s</span>'
                 '<span class="amt">%s</span><span class="st">%s</span></div><div id="msg_%s" class="note hid"></div>'
                 % (_esc(p["name"]), _esc(p["basis"]), "", p["bg"], p["fg"], _esc(p["head"]), _esc(p["amount"]), _esc(p["status"]), k))
        o.append('<div style="display:flex;gap:6px;flex-wrap:wrap">')
        o.append('<a class="btn blue" href="%s" target="_blank" rel="noopener">Pay ↗</a>' % PAY_URL)
        o.append('<a class="btn" href="%s" target="_blank" rel="noopener">e-Pay Tax ↗</a>' % EPAY_URL)
        if c["paid"]:
            o.append('<button class="btn" onclick="paidUndo(\'%s\')">Undo paid</button>' % k)
        else:
            o.append('<button class="btn" onclick="toggle(\'caf_%s\')">CA’s figure %s</button>' % (k, "received" if c["ca_amount_p"] is None else "— change"))
            o.append('<button class="btn" onclick="toggle(\'pdf_%s\')">Mark paid</button>' % k)
        o.append('</div>')
        if not c["paid"]:
            o.append('<div id="caf_%s" class="form hid"><div class="row"><b>CA’s figure — %s · %s instalment</b></div>'
                     '<div class="f"><label>Amount (₹)<input id="ca_%s" type="text" inputmode="numeric" placeholder="Type the amount" value="%s"></label></div>'
                     '<div style="display:flex;gap:8px;flex-wrap:wrap"><button class="btn green" onclick="caSave(\'%s\')">Save the CA’s figure</button>%s'
                     '<button class="btn" onclick="toggle(\'caf_%s\')">Close</button></div></div>'
                     % (k, _esc(p["name"]), _dm(c["due"]), k, _inr(c["ca_amount_p"]) if c["ca_amount_p"] is not None else "", k,
                        ('<button class="btn" onclick="caClear(\'%s\')">Clear</button>' % k) if c["ca_amount_p"] is not None else "", k))
            o.append('<div id="pdf_%s" class="form hid"><div class="row"><b>Mark paid — %s · %s instalment</b><span class="mut">Yes Bank savings by default; ICICI savings in the list.</span></div>'
                     '<form id="pf_%s" onsubmit="return false"><div class="f"><label>Paid from<select name="account">%s</select></label>'
                     '<label>Date paid<input name="date" type="date" value="%s"></label>'
                     '<label>Amount (₹)<input name="amount" type="text" inputmode="numeric" placeholder="Type the amount" value="%s"></label>'
                     '<label>Challan (optional)<input name="file" type="file" accept=".pdf,.jpg,.jpeg,.png"></label></div></form>'
                     '<div style="display:flex;gap:8px;flex-wrap:wrap"><button class="btn green" onclick="paidSave(\'%s\',this)">Save as paid</button>'
                     '<button class="btn" onclick="toggle(\'pdf_%s\')">Close</button></div></div>'
                     % (k, _esc(p["name"]), _dm(c["due"]), k,
                        "".join('<option value="%s">%s (%s)</option>' % (a["code"], _esc(a["name"]), _esc(p["name"].split(" ")[-1] if p["code"] == "huf" else p["name"])) for a in v["accounts"]),
                        v["today"], _inr(c["ca_amount_p"]) if c["ca_amount_p"] is not None else "", k, k))
        o.append('<div class="strip">')
        for s in p["strip"]:
            o.append('<div class="%s"><b>%s</b><br>%s%s</div>' % (s["tone"], _esc(s["label"]), _esc(s["words"]),
                     (' <a href="#" class="mut" onclick="return stripUndo(this,\'%s\')">undo</a>' % s["key"]) if s.get("paid") else ""))
        o.append('</div></section>')
    o.append('</div>')
    # S1610: the returns of the year just ended
    rv = v["returns"]
    o.append('<section class="card"><div class="row"><h2>Returns — FY %s</h2><span class="mut">%s, no audit · due %s%s</span></div>'
             '<div id="msg_itr" class="note hid"></div><div class="contacts">'
             % (_esc(rv["fy"]), _esc(rv["form"]), _dmy(rv["due"]), "" if rv["nudged"] else " · nudges start with FY 2026-27"))
    for p in rv["people"]:
        o.append('<div class="one"><b>%s</b><span class="%s">%s</span>' % (_esc(p["name"]), {"ok": "ok", "amber": "amb", "red": "redt"}.get(p["tone"], "grey"), _esc(p["words"])))
        if p["how"] == "mark":
            o.append('<a href="#" class="mut" onclick="return itrUndo(this,\'%s\',\'%s\')">take back the mark</a>' % (p["code"], rv["fy"]))
        elif not p["filed"]:
            o.append('<div class="f"><label>Filed on<input id="itrd_%s" type="date" value="%s"></label></div>'
                     '<button class="btn sm green" onclick="itrMark(\'%s\',\'%s\')">Mark filed</button>' % (p["code"], v["today"], p["code"], rv["fy"]))
        o.append('</div>')
    o.append('</div></section>')
    # who is nudged
    o.append('<section class="card"><h2>Who is nudged, and when it stops</h2><div class="who">'
             '<span><b>Accountants</b> — every month from the 10th: send the updated accounts to you. Stops when you mark the month received. In a due month: previous month’s entries updated by the 5th and presented to the CA (nudged from the 1st). <span class="mut">%s</span></span>'
             '<span><b>CA</b> — in a due month only: on the 7th, again on the 9th, then daily if needed. Stops when you save “CA’s figure received” or mark the tax paid. <span class="mut">%s</span></span>'
             '<span><b>You</b> — once the CA’s figures are in: a reminder each day until marked paid; red here after the due date. <span class="mut">%s</span></span>'
             '<span><b>Returns</b> — ITR-3, no audit: due 31 August. The CA on 1-Jul, 1-Aug and 15-Aug, then daily from 25-Aug; you daily from 25-Aug. Stops when each return is marked filed or its acknowledgement is kept. <span class="mut">From the FY 2026-27 returns on.</span></span>'
             '<span class="mut">WhatsApp goes from the reception phone at %s; your own reminder is a notification.</span></div>'
             % (_esc(v["nudge_words"]["acct"]), _esc(v["nudge_words"]["ca"]), _esc(v["nudge_words"]["owner"]), HOUR))
    o.append('<div id="msg_contacts" class="note hid"></div><div class="contacts">')
    for c in v["contacts"]:
        words = ("number ends %s" % c["ends"] + (" (from the packs page)" if c["source"] == "packs" else "")) if c["set"] else "number not set — not nudged"
        o.append('<div class="one"><b>%s</b><span class="mut">%s</span><div class="f"><label>Name<input id="cn_%s" type="text" value="%s"></label>'
                 '<label>WhatsApp number<input id="cp_%s" type="tel" placeholder="10 digits" value=""></label></div>'
                 '<button class="btn sm" onclick="contactSave(\'%s\')">Save</button></div>'
                 % (_esc(c["label"]), _esc(words), c["code"], _esc(c["name"]), c["code"], c["code"]))
    o.append('</div></section>')
    # tax files
    f = v["files"]
    o.append('<section class="card"><div class="row"><h2>Tax files — kept for each person, year by year</h2><span class="mut">Tap a cell to open or upload</span></div>'
             '<div id="msg_files" class="note hid"></div>'
             '<form id="zip_form" onsubmit="return false" class="row" style="justify-content:flex-start"><div class="f" style="flex:1 1 320px"><label>The CA’s zip — every paper filed by person, year and kind<input name="file" type="file" accept=".zip"></label></div>'
             '<button class="btn green" onclick="zipUp(this)">Add the CA’s zip</button></form><div id="msg_zip" class="note hid"></div>'
             '<div style="overflow-x:auto"><table class="t"><thead><tr><th style="width:22%%">Person · year</th>%s</tr></thead><tbody>'
             % "".join('<th style="width:13%%">%s</th>' % _esc(lab) for _k, lab in FILE_KINDS))
    for r in f["rows"]:
        o.append('<tr><th scope="row">%s · <span style="white-space:nowrap">%s</span></th>' % (_esc(r["name"]), r["fy"]))   # S1610: the year in one piece
        for c in r["cells"]:
            cls = {"ok": "ok", "amber": "amb", "grey": "grey"}[c["tone"]]
            o.append('<td class="c %s" onclick="cell(\'%s\',\'%s\',\'%s\',\'%s\')">%s</td>'
                     % (cls, r["person"], r["fy"], c["kind"], _esc("%s · %s · %s" % (r["name"], r["fy"], FILE_KIND_LABEL[c["kind"]])), _esc(c["words"])))
        o.append('</tr>')
    o.append('</tbody></table></div>')
    o.append('<div class="row"><span class="mut">Older years: %s. A whole year’s papers come in with the CA’s zip above; one paper at a time through its cell.</span>'
             '<form onsubmit="return false" style="display:flex;gap:6px;align-items:center;flex-wrap:wrap"><span class="mut">Another year:</span>'
             '<select id="oy_person" class="btn sm">%s</select><input id="oy_fy" class="btn sm" type="text" placeholder="2023-24" style="width:110px">'
             '<select id="oy_kind" class="btn sm">%s</select><button class="btn sm" onclick="var p=document.getElementById(\'oy_person\').value,y=document.getElementById(\'oy_fy\').value,k=document.getElementById(\'oy_kind\').value;'
             'if(!/^20\\d\\d-\\d\\d$/.test(y)){say(\'msg_files\',\'The year as 2023-24, please.\',\'bad\');return;}cell(p,y,k,p+\' \\u00b7 \'+y+\' \\u00b7 \'+k);">Open</button></form></div>'
             % (_esc(", ".join(f["older"])) if f["older"] else "none kept yet",
                "".join('<option value="%s">%s</option>' % (c, _esc(n)) for c, n, _b in PERSONS),
                "".join('<option value="%s">%s</option>' % (k, _esc(lab)) for k, lab in FILE_KINDS)))
    o.append('<div id="filebox" class="form hid"><div class="row"><b id="fb_title"></b></div><div id="fb_list" style="display:flex;flex-wrap:wrap;gap:6px"></div>'
             '<form id="fb_form" onsubmit="return false"><input type="hidden" name="person" id="fb_person"><input type="hidden" name="fy" id="fb_fy"><input type="hidden" name="kind" id="fb_kind">'
             '<div class="f"><label>Add a file<input name="file" type="file"></label></div></form>'
             '<div style="display:flex;gap:8px;flex-wrap:wrap"><button class="btn green" onclick="upload()">Upload</button><button class="btn" onclick="document.getElementById(\'filebox\').classList.add(\'hid\')">Close</button></div></div>')
    o.append('</section>')
    o.append('<div class="mut">Amounts are never guessed: a line waits as “awaiting CA” until the CA’s figure is typed. Phone numbers are shown as their last 4 only.</div>')
    return "".join(o)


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
