#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""darpan_eod.py -- S1726_DARPAN_EOD_SHEET (Sanjeevni session 819, 29-Dec-2026; D1751, the owner's FINAL 20:40 on mock-up v1.3).

DARPAN'S END-OF-DAY SHEET
    In the evening Darpan saves Marg's sale report as he does in the morning; it reaches the server through the
    existing marg-push road and is applied the moment it lands (S243: a push is applied filed day or not).  This
    page reads that day at once:
        the report's total (already net of the sale returns)  -  home medicine  -  procedure medicine
        -  the POS machine's UPI total he types (ONE box)  =  cash to hand over
    and prints it on an A4 sheet.  The last export of the day is the final one: a later export voids the earlier
    sheet and the next print is sheet N+1, FINAL.

WHAT IT REUSES, UNCHANGED
    darpan_kal.compute_day -- THE calculation (net sale, home / procedure, STOCK, the owner's entries, the +/-).
    The evening cash is compute_day's own arithmetic with the typed POS total standing where the online figure
    stands (online_source 'pos'): net - home - proc - upi + adjust - (taken_out + other_account) - stock_net.
    darpan_kal._pending_days -- the earlier days not handed over (one amber line per day on his screen only).
    The typed UPI is kept on the sheet.  While the bank's settlement SMS stands in by itself (S562, bank_sms.standin_on
    '1', as now) nothing else is written: next morning the SMS, then the bank's statement, stand as today.  With that
    switch off, it is also written to the parent's bank_standin as one 'typed' row in type_figure's own shape
    (type_figure refuses a day not yet over), for the owner's confirmation as today (board: planned_S819_bank_standin).

WHAT IT ADDS
    tables darpan_eod_sheet (append-only; void_at, final), darpan_eod_upi (append-only), darpan_eod_gap (a number
    the owner says was cancelled); the screen /finance/darpan/eod, the print view /finance/darpan/eod/sheet/<id>;
    one line on the Hub's day (sanjeevni_day.day_view re-bound at mount) and two columns on the cash month
    (/finance/darpan/kal/month: its api answer gains 'eod' per day; its page gains one script).

    No patient name or number is read or printed: the server keeps none for sale bills (S186).
OFF: /root/finance/_off/S1726_DARPAN_EOD_SHEET -> not mounted; every other page exactly as before.
"""
import datetime as dt
import json
import os
import re
import sqlite3

from flask import Blueprint, Response, jsonify, request

KIT = "S1726_DARPAN_EOD_SHEET"
VERSION = "S1756 1.4"                     # S1728: the tab on Kal ka hisaab; S1730: Save without Print, the bills on the screen
OFF_FILE = "/root/finance/_off/" + KIT
NO_SHEET_HHMM = "21:00"                    # a day with sales and no sheet by then is a line on the owner's Hub day
GAP_SHOW = 12                              # the most missing numbers named one by one
START = "2026-12-30"                       # the first day the sheet is asked for; older days are never "no sheet"

bp = Blueprint("darpan_eod", __name__)
_db = None
_require = None
_unit = "medical"
_kal = None

SCHEMA = """
CREATE TABLE IF NOT EXISTS darpan_eod_sheet (
  id            INTEGER PRIMARY KEY,
  unit          TEXT NOT NULL,
  business_date TEXT NOT NULL,
  seq           INTEGER NOT NULL,
  export_stamp  TEXT NOT NULL DEFAULT '',
  export_md5    TEXT NOT NULL DEFAULT '',
  bills_n       INTEGER NOT NULL DEFAULT 0,
  first_bill    TEXT NOT NULL DEFAULT '',
  last_bill     TEXT NOT NULL DEFAULT '',
  sale_p        INTEGER NOT NULL DEFAULT 0,
  home_p        INTEGER NOT NULL DEFAULT 0,
  proc_p        INTEGER NOT NULL DEFAULT 0,
  upi_typed_p   INTEGER NOT NULL DEFAULT 0,
  cash_p        INTEGER NOT NULL DEFAULT 0,
  bills_json    TEXT NOT NULL DEFAULT '[]',
  figures_json  TEXT NOT NULL DEFAULT '{}',
  printed_at    TEXT NOT NULL DEFAULT '',
  by_user       TEXT NOT NULL DEFAULT '',
  void_at       TEXT NOT NULL DEFAULT '',
  final         INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS ix_darpan_eod_sheet_day ON darpan_eod_sheet(unit, business_date, seq);
CREATE TABLE IF NOT EXISTS darpan_eod_upi (
  id            INTEGER PRIMARY KEY,
  unit          TEXT NOT NULL,
  business_date TEXT NOT NULL,
  amount_p      INTEGER NOT NULL,
  typed_by      TEXT NOT NULL DEFAULT '',
  typed_at      TEXT NOT NULL DEFAULT '',
  standin_id    INTEGER,
  standin_note  TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS ix_darpan_eod_upi_day ON darpan_eod_upi(unit, business_date, id);
CREATE TABLE IF NOT EXISTS darpan_eod_gap (
  id            INTEGER PRIMARY KEY,
  unit          TEXT NOT NULL,
  number        TEXT NOT NULL,
  business_date TEXT NOT NULL DEFAULT '',
  first_seen    TEXT NOT NULL DEFAULT '',
  resolved_at   TEXT NOT NULL DEFAULT '',
  how           TEXT NOT NULL DEFAULT '',
  by_user       TEXT NOT NULL DEFAULT ''
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_darpan_eod_gap ON darpan_eod_gap(unit, number);
"""


# ------------------------------------------------------------------ small helpers
def now_iso():
    return dt.datetime.now().replace(microsecond=0).isoformat()


def _today():
    return dt.date.today().isoformat()


def _valid_date(s):
    return bool(re.match(r"^\d{4}-\d{2}-\d{2}$", s or ""))


def ensure_schema(con):
    con.executescript(SCHEMA)
    con.commit()


def rs(p):
    """paise -> '26,430' (Indian grouping, rupees, no paise when whole)."""
    if p is None:
        return "—"
    p = int(p)
    neg, p = p < 0, abs(p)
    r, ps = divmod(p, 100)
    s = str(r)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    if ps:
        s += ".%02d" % ps
    return ("−" if neg else "") + s


def _wd(iso):
    try:
        return dt.date.fromisoformat(iso).strftime("%A")
    except ValueError:
        return ""


def _dmy(iso):
    try:
        return dt.date.fromisoformat(iso).strftime("%d-%b")
    except ValueError:
        return iso


def _hhmm(ts):
    m = re.search(r"(\d{2}):(\d{2})", str(ts or "")[10:] if len(str(ts or "")) > 10 else "")
    return "%s:%s" % (m.group(1), m.group(2)) if m else ""


def _stamp_hhmm(stamp):
    m = re.match(r"^\d{8}-(\d{2})(\d{2})\d{2}$", stamp or "")
    return "%s:%s" % (m.group(1), m.group(2)) if m else ""


def _num(bill):
    m = re.match(r"^A0*(\d+)$", str(bill or "").strip().upper())
    return int(m.group(1)) if m else None


def _a(n):
    return "A%06d" % n


def is_off():
    return os.path.exists(OFF_FILE)


# ------------------------------------------------------------------ mount
def init(app, db_getter, require_fn, unit="medical", kal=None):
    """Called once from darpan_kal.init (one guarded block).  Off file present -> nothing mounted."""
    global _db, _require, _unit, _kal
    if is_off():
        print("%s: off (%s)" % (KIT, OFF_FILE))
        return None
    _db, _require, _unit, _kal = db_getter, require_fn, unit, kal
    app.register_blueprint(bp)
    try:
        import sanjeevni_day                                       # noqa: PLC0415 -- mounted just before us by darpan_kal.init
        _hub_bind(sanjeevni_day)
    except Exception as ex:                                        # noqa: BLE001 -- the Hub day as it was
        print("%s: Hub day line not bound: %s" % (KIT, ex))
    try:
        _month_bind(app)
    except Exception as ex:                                        # noqa: BLE001 -- the cash month as it was
        print("%s: cash month columns not bound: %s" % (KIT, ex))
    try:
        _kal_tab_bind(app)
    except Exception as ex:                                        # noqa: BLE001 -- Kal ka hisaab as it was
        print("%s: Kal ka hisaab tab not bound: %s" % (KIT, ex))
    return bp


# ------------------------------------------------------------------ S1728: Darpan's door -- a tab on Kal ka hisaab
TAB_ANCHOR = '<div class="tab" id="tabOrder">आज का ऑर्डर</div>'
TAB_HTML = ('<a class="tab" id="tabEod" href="/finance/darpan/eod" style="color:inherit;text-decoration:none;display:block">'
            'आज का हिसाब</a>')


def kal_with_tab(t):
    """Kal ka hisaab's page with the third tab after 'आज का ऑर्डर' -- or exactly as it was (anchor not once, or already there).
    The page hides its tabs for the owner and the cash recipients, so only Darpan's view shows it."""
    if t.count(TAB_ANCHOR) != 1 or 'id="tabEod"' in t:
        return t
    return t.replace(TAB_ANCHOR, TAB_ANCHOR + TAB_HTML, 1)


def _kal_tab_bind(app):
    vf = app.view_functions
    k = "darpan_kal.page_kal"
    if k not in vf or getattr(vf[k], "_s1728", False):
        return
    orig = vf[k]

    def page_kal_s1728(*a, **kw):
        rv = orig(*a, **kw)
        try:
            if not isinstance(rv, Response) or rv.status_code != 200 or not (rv.mimetype or "").startswith("text/html") \
                    or rv.direct_passthrough:
                return rv
            t = rv.get_data(as_text=True)
            n = kal_with_tab(t)
            if n is not t:
                rv.set_data(n)
            return rv
        except Exception:                                          # noqa: BLE001 -- the page exactly as it was
            return rv
    page_kal_s1728._s1728 = True
    page_kal_s1728._s1728_orig = orig
    vf[k] = page_kal_s1728


EXTRA_KEY = "darpan_eod.extra_logins"     # S1730: logins that work the sheet as staff (the reception mobile), with a porders maker row
EXTRA_DEF = ""                              # his 05:41: the reception mobile is used by personal logins now -- none by default


def _extra(con):
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (EXTRA_KEY,)).fetchone()
        v = r[0] if r is not None else EXTRA_DEF
    except sqlite3.OperationalError:
        v = EXTRA_DEF
    return {x.strip().lower() for x in str(v or "").split(",") if x.strip()}


def _auth():
    u, err = _require("maker", "checker", "viewer")
    if err:                                                        # S1730: the reception mobile -- named, and a porders maker
        try:
            u2, err2 = _require("maker", unit="porders")
        except Exception:                                          # noqa: BLE001
            u2, err2 = None, err
        if err2 is None and u2 and str(u2.get("user") or "").lower() in _extra(_db()):
            con = _db()
            ensure_schema(con)
            return dict(u2, roles=["maker"]), con, ("staff", None), None
        return None, None, None, err
    con = _db()
    ensure_schema(con)
    kind, party = _kal._who(con, u)
    if kind is None:
        return None, None, None, (jsonify(ok=False, error="not_permitted", message="यह page आपके नाम पर नहीं है।"), 403)
    return u, con, (kind, party), None


# ------------------------------------------------------------------ the day's reading
def _day_iso(stamp):
    return "%s-%s-%s" % (stamp[:4], stamp[4:6], stamp[6:8]) if re.match(r"^\d{8}-", stamp or "") else ""


def book_of(con, iso):
    """S1756 (D1775): the newest sound CONSOLIDATED SALES BOOK (Darpan's evening report) covering this day, or None."""
    try:
        r = con.execute("SELECT md5, stamp, stored_at FROM mi_sale_book WHERE ok=1 AND d_from<=? AND d_to>=? ORDER BY stamp DESC, stored_at DESC LIMIT 1",
                        (iso, iso)).fetchone()
    except sqlite3.OperationalError:                                # no book has ever come
        return None
    return dict(md5=r["md5"], stamp=r["stamp"] or "", received_at=r["stored_at"] or "") if r else None


def book_in_use(con, iso, ex=None):
    """The book when the day's figures stand on it: no bill-wise report yet -- or one exported the same day, before the book. A bill-wise
    report exported on a later day is the whole day's record and always wins."""
    b = book_of(con, iso)
    if not b:
        return None
    d = ex or _detail_state(con, iso)
    e = con.execute("SELECT 1 FROM day_entry WHERE unit=? AND business_date=?", (_unit, iso)).fetchone()
    if e and not (d["came"] and _day_iso(d["stamp"]) == iso and b["stamp"] > d["stamp"]):
        return None
    return b


def book_lines(con, md5, iso):
    """The day's lines of a book: bill, cn, head ('home' | 'proc' | 'stock' | ''), amount -- the label words are the same lists day_resync
    reads (settings noncash.home_words / noncash.proc_words)."""
    import day_resync as DR                                        # noqa: PLC0415 -- beside this file
    hw, pw = DR.words(con, "noncash.home_words", DR.HOME_DEFAULT), DR.words(con, "noncash.proc_words", DR.PROC_DEFAULT)
    out = []
    for r in con.execute("SELECT bill_no, is_return, label, amount_p FROM mi_sale_book_line WHERE md5=? AND day=? ORDER BY seq", (md5, iso)):
        h = "stock" if r["label"] == "STOCK" else {"home_medicine": "home", "procedure_medicine": "proc"}.get(DR.head_for(r["label"], hw, pw), "")
        out.append(dict(bill=str(r["bill_no"]).upper(), cn=bool(r["is_return"]), head=h, amount_p=int(r["amount_p"])))
    return out


def book_bills(con, md5, iso):
    """day_bills' own shape; the book does not say cash or UPI, so mode is ''."""
    xs = [dict(bill=x["bill"], cn=x["cn"], mode="", amount_p=x["amount_p"]) for x in book_lines(con, md5, iso)]
    return sorted((x for x in xs if not x["cn"]), key=lambda x: (_num(x["bill"]) is None, _num(x["bill"]) or 0, x["bill"])) + \
        sorted((x for x in xs if x["cn"]), key=lambda x: x["bill"])


def bills_now(con, iso):
    """The day's bills from whatever its figures stand on: the book of the evening, else the books."""
    b = book_in_use(con, iso)
    if b:
        return book_bills(con, b["md5"], iso)
    e = con.execute("SELECT id FROM day_entry WHERE unit=? AND business_date=?", (_unit, iso)).fetchone()
    return day_bills(con, e["id"]) if e else []


def book_calc(con, md5, iso):
    """compute_day's shape from the book, by compute_day's own rules: net of the credit notes; the home / procedure bills off; a credit note on
    such a bill moved no cash, so it goes back (+/-); the STOCK bills their own line."""
    xs = book_lines(con, md5, iso)
    s = lambda cn, *h: sum(x["amount_p"] for x in xs if x["cn"] is cn and (not h or x["head"] in h))          # noqa: E731
    pick = lambda h: [dict(bill=x["bill"], amount_p=x["amount_p"]) for x in xs if not x["cn"] and x["head"] == h]   # noqa: E731
    ret = s(True)
    return dict(applied=True, net_sale_p=s(False) - ret, returns_p=ret, home_bills=pick("home"), proc_bills=pick("proc"), stock_bills=pick("stock"),
                home_p=s(False, "home"), proc_p=s(False, "proc"), stock_net_p=s(False, "stock") - s(True, "stock"), adjust_p=s(True, "home", "proc"),
                marg_online_p=None, statement_in=False, online_p=0, online_source="book", expected_p=None, day_entry_id=None)


def wrong_day(con, iso):
    """Today, nothing for today yet, but a book of ANOTHER day was exported this evening: that day -- the date in Marg was not today's."""
    try:
        r = con.execute("SELECT d_to, stamp FROM mi_sale_book WHERE ok=1 AND substr(stamp,1,8)=? ORDER BY stamp DESC LIMIT 1", (iso.replace("-", ""),)).fetchone()
    except sqlite3.OperationalError:
        return None
    return dict(day=r["d_to"], label=_dmy(r["d_to"]), hhmm=_stamp_hhmm(r["stamp"])) if r and r["d_to"] < iso else None


def export_state(con, iso):
    """The report the day's figures stand on: Darpan's evening book (S1756) while it is the newest, else the bill-wise report."""
    d = _detail_state(con, iso)
    b = book_in_use(con, iso, d)
    if b:
        return dict(came=True, stamp=b["stamp"], hhmm=_stamp_hhmm(b["stamp"]), md5=b["md5"], status="applied", received_at=b["received_at"],
                    rejected=False, book=True)
    if not d["came"]:
        d["wrong_day"] = wrong_day(con, iso)
    return d


def _detail_state(con, iso):
    """The newest sale report pushed for this day: came / not yet, its export time, md5, status."""
    out = dict(came=False, stamp="", hhmm="", md5="", status="", received_at="", rejected=False)
    try:
        rows = con.execute("SELECT file_md5, filename_hint, status, received_at, applied_at FROM marg_push_staging "
                           "WHERE unit=? AND filename_hint LIKE ? ORDER BY id DESC",
                           (_unit, "SALE_BILLWISE_DETAIL__%s__%%" % iso)).fetchall()
    except sqlite3.OperationalError:
        rows = []
    for r in rows:
        m = re.match(r"^SALE_BILLWISE_DETAIL__\d{4}-\d{2}-\d{2}__(\d{8}-\d{6})__", r["filename_hint"] or "")
        st = m.group(1) if m else ""
        if r["status"] == "applied":
            out.update(came=True, stamp=st, hhmm=_stamp_hhmm(st), md5=r["file_md5"] or "", status="applied",
                       received_at=r["received_at"] or "")
            return out
        if not out["status"]:
            out.update(stamp=st, hhmm=_stamp_hhmm(st), md5=r["file_md5"] or "", status=r["status"] or "",
                       received_at=r["received_at"] or "", rejected=(r["status"] == "rejected"))
    return out


def day_bills(con, eid):
    """The day's bills from the books as the report filed them: one row per bill number, in number order,
    credit notes after.  Fields: bill, cn, mode, amount_p.  No name -- the server keeps none."""
    acc = {}
    order = []
    for r in con.execute("SELECT source_ref, service, mode, amount_p FROM sale_item WHERE day_entry_id=? ORDER BY id", (eid,)):
        b = str(r["source_ref"] or "?").strip().upper()
        cn = "return" in str(r["service"] or "")
        k = (b, cn)
        if k not in acc:
            acc[k] = dict(bill=b, cn=cn, mode=str(r["mode"] or "cash").lower(), amount_p=0)
            order.append(k)
        acc[k]["amount_p"] += int(r["amount_p"] or 0)
        if str(r["mode"] or "cash").lower() != "cash":
            acc[k]["mode"] = str(r["mode"]).lower()
    sales = sorted((acc[k] for k in order if not acc[k]["cn"]), key=lambda x: (_num(x["bill"]) is None, _num(x["bill"]) or 0, x["bill"]))
    rets = sorted((acc[k] for k in order if acc[k]["cn"]), key=lambda x: x["bill"])
    return sales + rets


def _prev_last(con, iso):
    """The last A-number of the counter day before this one (any day of this unit with bills)."""
    r = con.execute("SELECT e.id, e.business_date FROM day_entry e WHERE e.unit=? AND e.business_date<? AND EXISTS "
                    "(SELECT 1 FROM sale_item s WHERE s.day_entry_id=e.id AND s.service NOT LIKE '%return%') "
                    "ORDER BY e.business_date DESC LIMIT 1", (_unit, iso)).fetchone()
    try:                                                            # S1756: a later evening whose only report is Darpan's book
        k = con.execute("SELECT MAX(l.day) FROM mi_sale_book_line l JOIN mi_sale_book b ON b.md5=l.md5 WHERE b.ok=1 AND l.is_return=0 AND l.day<?",
                        (iso,)).fetchone()[0]
        if k and (not r or k > r["business_date"]):
            ks = [_num(x["bill"]) for x in bills_now(con, k) if not x["cn"] and _num(x["bill"]) is not None]
            if ks:
                return max(ks), k
    except sqlite3.OperationalError:
        pass
    if not r:
        return None, None
    nums = [_num(x[0]) for x in con.execute("SELECT source_ref FROM sale_item WHERE day_entry_id=? AND service NOT LIKE '%return%'",
                                           (r["id"],))]
    nums = [n for n in nums if n is not None]
    return (max(nums) if nums else None), r["business_date"]


def _known_elsewhere(con, numbers):
    """Numbers that turned up on some other day of the books, or that the owner said were cancelled."""
    if not numbers:
        return set()
    names = [_a(n) for n in numbers]
    seen = set()
    for i in range(0, len(names), 400):
        part = names[i:i + 400]
        q = ",".join("?" * len(part))
        seen |= {str(x[0]).upper() for x in con.execute(
            "SELECT DISTINCT s.source_ref FROM sale_item s JOIN day_entry e ON e.id=s.day_entry_id WHERE e.unit=? "
            "AND upper(s.source_ref) IN (" + q + ")", [_unit] + part)}
        seen |= {str(x[0]).upper() for x in con.execute(
            "SELECT number FROM darpan_eod_gap WHERE unit=? AND resolved_at<>'' AND number IN (" + q + ")", [_unit] + part)}
    return {_num(b) for b in seen if _num(b) is not None}


def bill_check(con, iso, bills):
    """The bill-number check: numbers missing inside the day, and across the day before."""
    nums = sorted({_num(b["bill"]) for b in bills if not b["cn"] and _num(b["bill"]) is not None})
    out = dict(first="", last="", count=len([b for b in bills if not b["cn"]]), missing=[], more=0, ok=True,
               prev_last="", prev_date="")
    if not nums:
        return out
    out["first"], out["last"] = _a(nums[0]), _a(nums[-1])
    miss = [n for n in range(nums[0], nums[-1] + 1) if n not in set(nums)]
    pl, pd = _prev_last(con, iso)
    if pl is not None:
        out["prev_last"], out["prev_date"] = _a(pl), pd
        if nums[0] > pl + 1 and nums[0] - pl <= 500:
            miss = list(range(pl + 1, nums[0])) + miss
    miss = sorted(set(miss) - _known_elsewhere(con, miss))
    out["missing"] = [_a(n) for n in miss[:GAP_SHOW]]
    out["more"] = max(0, len(miss) - GAP_SHOW)
    out["missing_all"] = [_a(n) for n in miss]
    out["ok"] = not miss
    return out


def latest_upi(con, iso):
    r = con.execute("SELECT * FROM darpan_eod_upi WHERE unit=? AND business_date=? ORDER BY id DESC LIMIT 1",
                    (_unit, iso)).fetchone()
    return dict(r) if r else None


def evening_figures(con, iso, upi_p=None):
    """compute_day unchanged, with the typed POS total standing for the online figure."""
    bk = book_in_use(con, iso)                                     # S1756: his evening report
    calc = book_calc(con, bk["md5"], iso) if bk else _kal.compute_day(con, iso)
    oth, tak, _any = _kal._s879_owner(con, iso)
    f = dict(applied=bool(calc["applied"]), sale_p=int(calc["net_sale_p"]), returns_p=int(calc["returns_p"]),
             home_p=int(calc["home_p"]), proc_p=int(calc["proc_p"]), home_n=len(calc["home_bills"]), proc_n=len(calc["proc_bills"]),
             home_bills=[x["bill"] for x in calc["home_bills"]], proc_bills=[x["bill"] for x in calc["proc_bills"]],
             home_list=[dict(bill=x["bill"], amount_p=int(x["amount_p"])) for x in calc["home_bills"]],      # S1730: on the screen
             proc_list=[dict(bill=x["bill"], amount_p=int(x["amount_p"])) for x in calc["proc_bills"]],
             stock_p=int(calc.get("stock_net_p") or 0), stock_n=len(calc.get("stock_bills") or []),
             stock_bills=[x["bill"] for x in (calc.get("stock_bills") or [])],
             adjust_p=int(calc["adjust_p"] or 0), owner_p=int(tak + oth),
             marg_online_p=calc.get("marg_online_p"), statement_in=bool(calc["statement_in"]),
             online_p=int(calc["online_p"] or 0), online_source=calc.get("online_source"),
             expected_p=calc.get("expected_p"), upi_p=upi_p, cash_p=None)
    if not calc["applied"]:
        return f
    f["net_p"] = f["sale_p"] - f["home_p"] - f["proc_p"]
    if f["marg_online_p"] is None and not bk:                       # the bank is in: Marg's own UPI bills, read for the line
        r = con.execute("SELECT COALESCE(SUM(amount_p),0) FROM sale_item WHERE day_entry_id=? AND service NOT LIKE '%return%' "
                        "AND COALESCE(mode,'cash')<>'cash'", (calc["day_entry_id"],)).fetchone()
        f["marg_online_p"] = int(r[0] or 0)
    if upi_p is not None:
        f["cash_p"] = f["net_p"] - int(upi_p) + f["adjust_p"] - f["owner_p"] - f["stock_p"]
    f["day_entry_id"] = calc["day_entry_id"]
    return f


def sheets_of(con, iso):
    return [dict(r) for r in con.execute("SELECT id, seq, export_stamp, export_md5, bills_n, first_bill, last_bill, cash_p, "
                                         "upi_typed_p, printed_at, by_user, void_at, final FROM darpan_eod_sheet "
                                         "WHERE unit=? AND business_date=? ORDER BY seq", (_unit, iso))]


def final_sheet(con, iso):
    r = con.execute("SELECT * FROM darpan_eod_sheet WHERE unit=? AND business_date=? AND final=1 AND void_at='' "
                    "ORDER BY seq DESC LIMIT 1", (_unit, iso)).fetchone()
    return dict(r) if r else None


def after_sheet(con, iso, sheet=None):
    """Bills in the books now that the day's final sheet did not carry (billed after the sheet)."""
    sheet = sheet or final_sheet(con, iso)
    if not sheet:
        return None
    e = con.execute("SELECT id FROM day_entry WHERE unit=? AND business_date=?", (_unit, iso)).fetchone()
    if not e:
        return None
    had = set(json.loads(sheet["bills_json"] or "[]"))
    now = day_bills(con, e["id"])
    extra = [b for b in now if b["bill"] not in had]
    sales_now = [b for b in now if not b["cn"]]
    return dict(same=not extra, now_n=len(sales_now), sheet_n=int(sheet["bills_n"]),
                extra=[dict(bill=b["bill"], cn=b["cn"], mode=b["mode"], amount_p=b["amount_p"]) for b in extra],
                cash_p=sum((-1 if b["cn"] else 1) * b["amount_p"] for b in extra if b["mode"] == "cash"))


def pending_lines(con, who):
    """Earlier days whose cash is not yet handed over (Kal ka hisaab's own reading), one line per day."""
    try:
        days = _kal._pending_days(con, who)
    except Exception:                                               # noqa: BLE001 -- no line rather than a broken page
        return []
    return [dict(date=d["date"], label=_dmy(d["date"]), expected_p=d.get("expected_p")) for d in days
            if d.get("kind") == "unlogged" and d["date"] < _today()]


def _yesterday_notes(con, iso):
    """For Darpan's screen: the counter day before -- a bill after its sheet, or no sheet at all."""
    pl, pd = _prev_last(con, iso)
    if not pd:
        return []
    out = []
    sh = final_sheet(con, pd)
    if sh is None:
        if pd >= START:                                     # the sheet began on 30-Dec; older days are not asked
            out.append(dict(kind="no_sheet", date=pd, label=_dmy(pd)))
        return out
    a = after_sheet(con, pd, sh)
    if a and a["extra"]:
        for b in a["extra"][:5]:
            out.append(dict(kind="after", date=pd, label=_dmy(pd), bill=b["bill"], amount_p=b["amount_p"], mode=b["mode"], cn=b["cn"]))
    return out


def day_payload(con, iso, who):
    ex = export_state(con, iso)
    up = latest_upi(con, iso)
    f = evening_figures(con, iso, up["amount_p"] if up else None)
    bills, chk = [], None
    if f["applied"]:
        bills = bills_now(con, iso)
        chk = bill_check(con, iso, bills)
    sheets = sheets_of(con, iso)
    fin = final_sheet(con, iso)
    current = bool(fin and f["applied"] and up is not None and fin["export_md5"] == ex["md5"] and int(fin["upi_typed_p"]) == int(up["amount_p"])
                   and f.get("cash_p") is not None and int(fin["cash_p"]) == int(f["cash_p"])
                   and json.loads(fin["bills_json"] or "[]") == [b["bill"] for b in bills])
    return dict(ok=True, kit=KIT, date=iso, sheet_current=current, saved_at=(fin["printed_at"] if fin else ""), weekday=_wd(iso), label=_dmy(iso), today=(iso == _today()),
                me=dict(kind=who[0], owner=(who[0] == "owner")),
                export=ex, figures=f, check=chk, upi=up, sheets=sheets,
                pending=pending_lines(con, who) if iso == _today() else [],
                yesterday=_yesterday_notes(con, iso) if iso == _today() else [],
                can_type=bool(f["applied"] and who[0] in ("staff", "owner")),
                can_print=bool(f["applied"] and up is not None and who[0] in ("staff", "owner")))


# ------------------------------------------------------------------ the typed UPI -> the bank stand-in
def _write_standin(con, iso, amount_p, user):
    """One 'typed' bank_standin row in type_figure's own shape (the parent's table; bank_standin.py unchanged).
    -> (id or None, note)."""
    try:
        import bank_standin as BS                                  # noqa: PLC0415
    except Exception:                                              # noqa: BLE001
        return None, "no bank_standin"
    try:
        BS.ensure(con)
        if not BS.is_on(con):
            return None, "bank_standin.on is 0"
        if BS.sms_on(con):                                         # S562: the bank's SMS stands in by itself next morning --
            return None, "bank SMS stands in"                      # a typed row would only be a line waiting on the owner
        if BS.bank_in(BS.bank_state(con, _unit, iso)):
            return None, "bank in"
        if BS._rows(con, _unit, iso, "confirmed"):
            return None, "already confirmed"
        stamp = BS._stamp(BS._now())
        con.execute("UPDATE bank_standin SET status='superseded', note=CASE WHEN note='' THEN ? ELSE note END "
                    "WHERE unit=? AND business_date=? AND status='typed'",
                    ("typed again by %s, %s (evening sheet)" % (user, stamp), _unit, iso))
        cur = con.execute("INSERT INTO bank_standin (unit, business_date, amount_p, typed_by, typed_at, by_owner, status, note) "
                          "VALUES (?,?,?,?,?,0,'typed',?)", (_unit, iso, int(amount_p), user, stamp, "evening sheet (S1726)"))
        return cur.lastrowid, "typed"
    except Exception as ex:                                        # noqa: BLE001 -- the sheet keeps its own figure
        return None, ("not written: %s" % ex)[:120]


# ------------------------------------------------------------------ doors
@bp.route("/finance/darpan/eod/api/healthz")
def api_healthz():
    return jsonify(ok=True, kit=KIT, version=VERSION, unit=_unit)


@bp.route("/finance/darpan/eod")
@bp.route("/finance/darpan/eod/<iso>")
def page_eod(iso=None):
    u, con, who, err = _auth()
    if err:
        return err
    return Response(PAGE_HTML.replace("__LANG__", "en" if who[0] == "owner" else "hi"),
                    mimetype="text/html", headers={"Cache-Control": "no-store"})


@bp.route("/finance/darpan/eod/api/day")
def api_day():
    u, con, who, err = _auth()
    if err:
        return err
    iso = str(request.args.get("d") or "").strip() or _today()
    if not _valid_date(iso):
        return jsonify(ok=False, error="bad_date"), 400
    if who[0] != "owner" and (iso > _today() or iso < (dt.date.today() - dt.timedelta(days=7)).isoformat()):
        iso = _today()                                             # staff: today and the week before only
    return jsonify(day_payload(con, iso, who))


@bp.route("/finance/darpan/eod/api/upi", methods=["POST"])
def api_upi():
    u, con, who, err = _auth()
    if err:
        return err
    if who[0] not in ("staff", "owner"):
        return jsonify(ok=False, error="not_permitted"), 403
    b = request.get_json(silent=True) or {}
    iso = str(b.get("d") or "").strip() or _today()
    if not _valid_date(iso) or iso > _today():
        return jsonify(ok=False, error="bad_date", message="तारीख़ ठीक नहीं।"), 400
    if who[0] != "owner" and iso != _today():
        return jsonify(ok=False, error="today_only", message="सिर्फ़ आज का UPI यहाँ लिखें।"), 409
    try:
        amount = int(b.get("amount_p"))
    except (TypeError, ValueError):
        return jsonify(ok=False, error="bad_amount", message="रकम ठीक नहीं।"), 400
    if amount < 0 or amount > 100_000_000:
        return jsonify(ok=False, error="bad_amount", message="रकम ठीक नहीं।"), 400
    if not (book_in_use(con, iso) or _kal.compute_day(con, iso)["applied"]):
        return jsonify(ok=False, error="no_report", message="रिपोर्ट नहीं आई — Marg से export करें।"), 409
    sid, note = _write_standin(con, iso, amount, u["user"])
    con.execute("INSERT INTO darpan_eod_upi (unit, business_date, amount_p, typed_by, typed_at, standin_id, standin_note) "
                "VALUES (?,?,?,?,?,?,?)", (_unit, iso, amount, u["user"], now_iso(), sid, note))
    try:
        _kal._audit(con, u["user"], "eod_upi", {"date": iso, "amount_p": amount, "standin": sid, "note": note})
    except Exception:                                              # noqa: BLE001
        pass
    con.commit()
    try:
        _kal._refresh_if_needed(con, iso, u["user"])
    except Exception:                                              # noqa: BLE001 -- the day stands as it was
        pass
    try:
        write_sheet(con, iso, u, who)                              # S1730: Save is the day's record; Print only when wanted
    except Exception:                                              # noqa: BLE001 -- the figure is saved; Print still writes the sheet
        pass
    return jsonify(day_payload(con, iso, who))


def write_sheet(con, iso, u, who):
    """The day's sheet as it stands now: the same one again when nothing changed, else the earlier one void and sheet N+1 FINAL.
    -> (ok, dict).  Called by Save (the UPI) and by Print -- printing is not needed for the day's record (his 05:41)."""
    p = day_payload(con, iso, who)
    f = p["figures"]
    if not f["applied"]:
        return False, dict(error="no_report", message="रिपोर्ट नहीं आई — Marg से export करें।")
    if p["upi"] is None:
        return False, dict(error="no_upi", message="पहले POS का UPI total लिखें।")
    bills = bills_now(con, iso)
    names = [x["bill"] for x in bills]
    chk = p["check"] or {}
    cur = final_sheet(con, iso)
    if cur and cur["export_md5"] == p["export"]["md5"] and int(cur["upi_typed_p"]) == int(f["upi_p"]) \
            and int(cur["cash_p"]) == int(f["cash_p"]) and json.loads(cur["bills_json"] or "[]") == names:
        return True, dict(id=cur["id"], seq=cur["seq"], again=True)        # the same sheet
    seq = int((con.execute("SELECT COALESCE(MAX(seq),0) FROM darpan_eod_sheet WHERE unit=? AND business_date=?",
                           (_unit, iso)).fetchone()[0]) or 0) + 1
    stamp = now_iso()
    con.execute("UPDATE darpan_eod_sheet SET void_at=?, final=0 WHERE unit=? AND business_date=? AND void_at=''",
                (stamp, _unit, iso))
    figs = {k: f.get(k) for k in ("sale_p", "returns_p", "home_p", "proc_p", "home_n", "proc_n", "home_bills", "proc_bills",
                                  "stock_p", "stock_n", "stock_bills", "adjust_p", "owner_p", "marg_online_p", "net_p",
                                  "upi_p", "cash_p")}
    figs["missing"] = chk.get("missing_all") or []
    figs["export_hhmm"] = p["export"]["hhmm"]
    cur2 = con.execute("INSERT INTO darpan_eod_sheet (unit, business_date, seq, export_stamp, export_md5, bills_n, first_bill, "
                       "last_bill, sale_p, home_p, proc_p, upi_typed_p, cash_p, bills_json, figures_json, printed_at, by_user, "
                       "final) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1)",
                       (_unit, iso, seq, p["export"]["stamp"], p["export"]["md5"], int(chk.get("count") or 0),
                        chk.get("first") or "", chk.get("last") or "", f["sale_p"], f["home_p"], f["proc_p"], int(f["upi_p"]),
                        int(f["cash_p"]), json.dumps(names), json.dumps(figs), stamp, u["user"]))
    for n in figs["missing"]:                                       # first seen, kept until it turns up or he says cancelled
        con.execute("INSERT OR IGNORE INTO darpan_eod_gap (unit, number, business_date, first_seen) VALUES (?,?,?,?)",
                    (_unit, n, iso, stamp))
    try:
        _kal._audit(con, u["user"], "eod_sheet", {"date": iso, "seq": seq, "cash_p": f["cash_p"], "upi_p": f["upi_p"]})
    except Exception:                                              # noqa: BLE001
        pass
    con.commit()
    return True, dict(id=cur2.lastrowid, seq=seq, again=False)


@bp.route("/finance/darpan/eod/api/save", methods=["POST"])
@bp.route("/finance/darpan/eod/api/print", methods=["POST"])
def api_print():
    u, con, who, err = _auth()
    if err:
        return err
    if who[0] not in ("staff", "owner"):
        return jsonify(ok=False, error="not_permitted"), 403
    b = request.get_json(silent=True) or {}
    iso = str(b.get("d") or "").strip() or _today()
    if not _valid_date(iso) or iso > _today() or (who[0] != "owner" and iso != _today()):
        return jsonify(ok=False, error="bad_date", message="सिर्फ़ आज की sheet।"), 400
    ok, res = write_sheet(con, iso, u, who)
    if not ok:
        return jsonify(ok=False, **res), 409
    return jsonify(ok=True, **res)


@bp.route("/finance/darpan/eod/api/gap", methods=["POST"])
def api_gap():
    """The owner's word on a missing number: it was cancelled in Marg.  Owner only; the page asks twice."""
    u, con, who, err = _auth()
    if err:
        return err
    if who[0] != "owner":
        return jsonify(ok=False, error="owner_only", message="Only Dr Manoj marks a number cancelled."), 403
    b = request.get_json(silent=True) or {}
    n = _num(b.get("number"))
    iso = str(b.get("d") or "").strip()
    if n is None:
        return jsonify(ok=False, error="bad_number"), 400
    num = _a(n)
    stamp = now_iso()
    con.execute("INSERT OR IGNORE INTO darpan_eod_gap (unit, number, business_date, first_seen) VALUES (?,?,?,?)",
                (_unit, num, iso if _valid_date(iso) else "", stamp))
    con.execute("UPDATE darpan_eod_gap SET resolved_at=?, how='cancelled', by_user=? WHERE unit=? AND number=? AND resolved_at=''",
                (stamp, u["user"], _unit, num))
    con.commit()
    return jsonify(ok=True, number=num, how="cancelled")


@bp.route("/finance/darpan/eod/sheet/<int:sid>")
def page_sheet(sid):
    u, con, who, err = _auth()
    if err:
        return err
    r = con.execute("SELECT * FROM darpan_eod_sheet WHERE id=? AND unit=?", (sid, _unit)).fetchone()
    if not r:
        return Response("No such sheet.", status=404, mimetype="text/plain")
    return Response(sheet_html(con, dict(r)), mimetype="text/html", headers={"Cache-Control": "no-store"})


# ------------------------------------------------------------------ the A4 sheet
def _esc(s):
    return (str(s if s is not None else "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def sheet_html(con, s):
    f = json.loads(s.get("figures_json") or "{}")
    iso = s["business_date"]
    e = con.execute("SELECT id FROM day_entry WHERE unit=? AND business_date=?", (_unit, iso)).fetchone()
    have = {b["bill"]: b for b in (day_bills(con, e["id"]) if e else bills_now(con, iso))}      # S1756: the evening's book until the books have it
    names = json.loads(s.get("bills_json") or "[]")
    rows = []
    home, proc, stock = set(f.get("home_bills") or []), set(f.get("proc_bills") or []), set(f.get("stock_bills") or [])
    for n in names:
        b = have.get(n)
        cn = n.startswith("CN")
        amt = b["amount_p"] if b else None
        mode = (b["mode"] if b else "")
        note, grey = "", False
        if n in home:
            note, grey = "Home medicine · not cash", True
        elif n in proc:
            note, grey = "Procedure · not cash", True
        elif n in stock:
            note = "STOCK · batch swap"
        elif cn:
            note, grey = "sale return", True
        if n == s["last_bill"]:
            note = (note + " · " if note else "") + "last bill"
        rows.append('<tr%s><td>%s</td><td class="n">%s</td><td>%s</td><td>%s</td></tr>' % (
            ' class="gy"' if grey else "", _esc(n), ("−" if cn else "") + rs(amt) if amt is not None else "—",
            _esc("—" if (n in home or n in proc or not mode) else ("UPI" if mode != "cash" else "Cash")), _esc(note)))
    sheets = sheets_of(con, iso)
    void = bool(s["void_at"])
    others = [x for x in sheets if x["id"] != s["id"]]
    was = "; ".join("sheet %d of %s %s" % (x["seq"], _hhmm(x["printed_at"]), "void" if x["void_at"] else "") for x in others)
    head = ("VOID — replaced by a later sheet (%s)" % _hhmm(s["void_at"])) if void else "FINAL"
    miss = f.get("missing") or []
    chk = ("Bill numbers %s to %s: %d bills, no gap." % (s["first_bill"], s["last_bill"], s["bills_n"])) if not miss else \
          ("Bill numbers %s to %s: %d bills. NOT FOUND in Marg's report: %s." % (s["first_bill"], s["last_bill"], s["bills_n"],
                                                                               ", ".join(miss[:GAP_SHOW]) + (" and %d more" % (len(miss) - GAP_SHOW) if len(miss) > GAP_SHOW else "")))
    mo = f.get("marg_online_p")
    upi_line = ""
    if mo is not None:
        d = int(s["upi_typed_p"]) - int(mo)
        upi_line = " Marg's own UPI-marked bills total %s; POS says %s%s. The bank's statement decides tomorrow morning." % (
            rs(mo), rs(s["upi_typed_p"]), ("" if d == 0 else " (%s %s)" % (rs(abs(d)), "more" if d > 0 else "less")))
    extra = []
    if f.get("stock_p"):
        extra.append(("less STOCK · %d bill%s" % (f.get("stock_n", 0), "" if f.get("stock_n") == 1 else "s"), rs(f["stock_p"])))
    if f.get("owner_p"):
        extra.append(("less Dr Manoj's entries of the day", rs(f["owner_p"])))
    if f.get("adjust_p"):
        extra.append(("± adjustment (a return on a home / procedure bill)", rs(f["adjust_p"])))
    ext = "".join('<span>%s</span><b class="n">%s</b>' % (_esc(a), b) for a, b in extra)
    hb = ", ".join(f.get("home_bills") or [])
    pb = ", ".join(f.get("proc_bills") or [])
    return SHEET_HTML.format(
        date=_esc(iso), wd=_esc(_wd(iso)), dmy=_esc(dt.date.fromisoformat(iso).strftime("%d-%b-%Y")),
        exp=_esc(f.get("export_hhmm") or _stamp_hhmm(s["export_stamp"])), last=_esc(s["last_bill"]),
        printed=_esc(_hhmm(s["printed_at"])), by=_esc(s["by_user"]), seq=s["seq"], was=_esc((" · " + was) if was else ""),
        head=_esc(head), headcls=("void" if void else "fin"),
        first=_esc(s["first_bill"]), n=s["bills_n"], sale=rs(s["sale_p"]),
        hn=len(f.get("home_bills") or []), hb=_esc((" (%s)" % hb) if hb else ""), home=rs(s["home_p"]),
        hs=("" if len(f.get("home_bills") or []) == 1 else "s"), ps=("" if len(f.get("proc_bills") or []) == 1 else "s"),
        pn=len(f.get("proc_bills") or []), pb=_esc((" (%s)" % pb) if pb else ""), proc=rs(s["proc_p"]),
        net=rs(f.get("net_p")), ext=ext, upi=rs(s["upi_typed_p"]), cash=rs(s["cash_p"]),
        chk=_esc(chk + upi_line), rows="".join(rows), kit=KIT)


# ------------------------------------------------------------------ the owner's Hub day: one line
def hub_lines(con, iso):
    """-> (checks, needs) for sanjeevni_day.day_view, in English."""
    checks, needs = [], []
    sheets = sheets_of(con, iso)
    fin = final_sheet(con, iso)
    if fin:
        f = json.loads(fin["figures_json"] or "{}")
        miss = f.get("missing") or []
        still = [m for m in miss if _num(m) not in _known_elsewhere(con, [_num(x) for x in miss])]
        gap = "no gap" if not still else ("gap " + ", ".join(still[:GAP_SHOW]) + (" (+%d)" % (len(still) - GAP_SHOW) if len(still) > GAP_SHOW else ""))
        checks.append(dict(ok=not still, text="Evening sheet %s · %s · cash Rs %s · UPI (POS) Rs %s · bills %s–%s, %s" % (
            _hhmm(fin["printed_at"]), "final" + (" (sheet %d)" % fin["seq"] if fin["seq"] > 1 else ""), rs(fin["cash_p"]),
            rs(fin["upi_typed_p"]), fin["first_bill"], fin["last_bill"], gap)))
        if still:
            needs.append("Bill number(s) %s missing from Marg's report for %s — mark cancelled on https://followup.dr-manoj.in/finance/darpan/eod/%s, or they stay listed" % (
                ", ".join(still[:GAP_SHOW]), iso, iso))
        a = after_sheet(con, iso, fin)
        if a is not None and iso < _today():
            if a["same"]:
                checks.append(dict(ok=True, text="Morning export: the same %d bills as the evening sheet" % a["now_n"]))
            else:
                checks.append(dict(ok=False, text="After the evening sheet: " + ", ".join(
                    "%s %s Rs %s" % (x["bill"], x["mode"], rs(x["amount_p"])) for x in a["extra"][:8]) +
                    (" — the evening cash was short by Rs %s" % rs(a["cash_p"]) if a["cash_p"] else "")))
    else:
        e = con.execute("SELECT id FROM day_entry WHERE unit=? AND business_date=?", (_unit, iso)).fetchone()
        due = dt.datetime.fromisoformat(iso + "T" + NO_SHEET_HHMM + ":00")
        if e and iso >= START and dt.datetime.now() >= due:
            has = con.execute("SELECT 1 FROM sale_item WHERE day_entry_id=? LIMIT 1", (e["id"],)).fetchone()
            if has:
                checks.append(dict(ok=False, text="No evening sheet for this day" + (" (%d void)" % len(sheets) if sheets else "")))
                needs.append("No evening cash sheet from Darpan for %s" % iso)
    return checks, needs


def _hub_bind(sd):
    if getattr(sd.day_view, "_s1726", False):
        return
    orig = sd.day_view

    def day_view(con, iso, unit="medical"):
        out = orig(con, iso, unit)
        try:
            if isinstance(out, dict) and out.get("ok") and unit == _unit and _valid_date(iso):
                ensure_schema(con)
                c, n = hub_lines(con, iso)
                if c:
                    out.setdefault("checks", [])
                    out["checks"].extend(c)
                if n:
                    out.setdefault("needs_you", [])
                    out["needs_you"].extend(n)
        except Exception:                                          # noqa: BLE001 -- the Hub day exactly as it was
            pass
        return out
    day_view._s1726 = True
    day_view._s1726_orig = orig
    sd.day_view = day_view


# ------------------------------------------------------------------ the cash month: two columns
def month_eod(con, ym):
    out = {}
    for r in con.execute("SELECT business_date FROM darpan_eod_sheet WHERE unit=? AND business_date LIKE ? GROUP BY business_date",
                         (_unit, ym + "%")):
        iso = r["business_date"]
        fin = final_sheet(con, iso)
        if not fin:
            out[iso] = dict(state="void only", cash_p=None)
            continue
        a = after_sheet(con, iso, fin)
        out[iso] = dict(state="final", cash_p=int(fin["cash_p"]), upi_typed_p=int(fin["upi_typed_p"]), seq=int(fin["seq"]),
                        after=[dict(bill=x["bill"], amount_p=x["amount_p"]) for x in (a["extra"] if a else [])],
                        after_cash_p=(a["cash_p"] if a else 0))
    return out


def _month_bind(app):
    vf = app.view_functions
    k_api, k_page = "darpan_kal.api_month", "darpan_kal.page_month"
    if k_api in vf and not getattr(vf[k_api], "_s1726", False):
        orig_api = vf[k_api]

        def api_month_s1726(*a, **kw):
            rv = orig_api(*a, **kw)
            try:
                resp = rv if isinstance(rv, Response) else None
                if resp is None or resp.status_code != 200 or not resp.is_json:
                    return rv
                j = resp.get_json()
                if not j.get("ok") or not j.get("ym"):
                    return rv
                con = _db()
                ensure_schema(con)
                eod = month_eod(con, j["ym"])
                for d in j.get("days") or []:
                    d["eod"] = eod.get(d.get("date"))
                j["eod_kit"] = KIT
                return jsonify(j)
            except Exception:                                      # noqa: BLE001 -- the answer exactly as it was
                return rv
        api_month_s1726._s1726 = True
        api_month_s1726._s1726_orig = orig_api
        vf[k_api] = api_month_s1726
    if k_page in vf and not getattr(vf[k_page], "_s1726", False):
        orig_page = vf[k_page]

        def page_month_s1726(*a, **kw):
            rv = orig_page(*a, **kw)
            try:
                if not isinstance(rv, Response) or rv.status_code != 200 or not (rv.mimetype or "").startswith("text/html"):
                    return rv
                t = rv.get_data(as_text=True)
                if 'id="s1726js"' in t:
                    return rv
                i = t.lower().rfind("</body>")
                if i < 0:
                    return rv
                rv.set_data(t[:i] + MONTH_JS + t[i:])
                return rv
            except Exception:                                      # noqa: BLE001
                return rv
        page_month_s1726._s1726 = True
        page_month_s1726._s1726_orig = orig_page
        vf[k_page] = page_month_s1726


MONTH_JS = r"""<script id="s1726js">
(function(){
 const R=p=>p==null?"—":"₹"+(Math.round(p)/100).toLocaleString("en-IN",{maximumFractionDigits:0});
 let last=null;
 async function add(){
  const t=document.querySelector("#days table"); if(!t||t.dataset.s1726)return;
  t.dataset.s1726="1";
  const ym=(document.getElementById("ym")||{}).value||"";
  let j={};try{j=await (await fetch("/finance/darpan/kal/api/month?ym="+encodeURIComponent(ym)+"&_="+Date.now(),{cache:"no-store"})).json();}catch(e){}
  const by={};(j.days||[]).forEach(d=>by[d.date]=d.eod);
  const rows=t.querySelectorAll("tr");
  rows.forEach((tr,i)=>{
   if(i===0){tr.insertAdjacentHTML("beforeend",'<th class="n">Cash on sheet</th><th>After the sheet</th>');return;}
   const day=(tr.cells[0]||{}).textContent||""; const e=by[day.trim()];
   let a="—",c="—";
   if(e){ if(e.state==="final"){c=R(e.cash_p)+(e.seq>1?' <span class="badge">sheet '+e.seq+'</span>':'');
          a=(e.after&&e.after.length)?e.after.map(x=>x.bill+" · "+R(x.amount_p)).join(", "):"—";}
          else{c='<span class="amber">void only</span>';} }
   tr.insertAdjacentHTML("beforeend",'<td class="n">'+c+'</td><td>'+a+'</td>');
  });
 }
 const box=document.getElementById("days");
 if(box){new MutationObserver(()=>add()).observe(box,{childList:true});add();}
})();
</script>"""


SHEET_HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sanjeevni — day sheet {date} · sheet {seq}</title>
<style>
 @page{{size:A4;margin:12mm}}
 body{{margin:0;background:#f2f2f2;font-family:Georgia,"Times New Roman",serif;color:#000;font-size:13.5px}}
 .a4{{background:#fff;max-width:760px;margin:12px auto;padding:24px 30px}}
 h1{{font-size:19px;margin:0}} .sub{{font-size:12px;color:#222;margin:4px 0 10px}}
 .fin{{font-weight:700}} .void{{font-weight:700;text-decoration:underline}}
 table{{width:100%;border-collapse:collapse;margin:8px 0}} th,td{{border:1px solid #000;padding:3px 7px;text-align:left;vertical-align:top}}
 th{{background:#eee;font-size:12px}} .n{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}
 tr.gy td{{background:#d9d9d9}}
 .box{{border:2px solid #000;padding:8px 12px;margin:10px 0;display:grid;grid-template-columns:1fr auto;gap:4px 16px}}
 .box b{{font-size:15px}} .box .big{{font-size:20px;border-top:2px solid #000;padding-top:6px}}
 .mini{{font-size:11.5px}} tr,.box,.sign{{page-break-inside:avoid}}
 @media print{{td,th{{padding:2px 6px}} table{{font-size:12.5px}}}}
 .sign{{display:grid;grid-template-columns:1fr 1fr 1fr;gap:20px;margin-top:30px;font-size:12px}} .sign div{{border-top:1px solid #000;padding-top:4px}}
 .bar{{max-width:760px;margin:10px auto 0;display:flex;gap:8px}} .bar button,.bar a{{min-height:44px;padding:0 16px;font:inherit;font-size:15px;border:1px solid #0E6E5C;background:#0E6E5C;color:#fff;border-radius:9px;cursor:pointer;text-decoration:none;display:inline-flex;align-items:center}}
 .bar a{{background:#fff;color:#0E6E5C}}
 @media print{{body{{background:#fff}} .a4{{margin:0;max-width:none;padding:0}} .bar{{display:none}} tr.gy td{{-webkit-print-color-adjust:exact;print-color-adjust:exact}}}}
</style></head><body>
<div class="bar"><button onclick="window.print()">Print</button><a href="/finance/darpan/eod">Back</a></div>
<div class="a4">
<h1>Sanjeevni Medicos — दिन का हिसाब · {wd} {dmy}</h1>
<div class="sub">Marg report exported {exp} (bills to {last}) · printed {printed} by {by} · sheet {seq} of the day{was} · <span class="{headcls}">{head}</span></div>
<div class="box">
<span>Day's sale as on the report (net of returns) · bills {first} to {last} · {n} bills</span><b class="n">{sale}</b>
<span>less Home medicine · {hn} bill{hs}{hb}</span><b class="n">{home}</b>
<span>less Procedure medicine · {pn} bill{ps}{pb}</span><b class="n">{proc}</b>
<span>Net sale (cash + UPI)</span><b class="n">{net}</b>
{ext}
<span>less UPI — POS machine total, typed by {by}</span><b class="n">{upi}</b>
<span class="big">Cash handed over</span><b class="n big">{cash}</b>
</div>
<div class="mini">{chk}</div>
<table><tr><th>Bill</th><th class="n">Amount</th><th>Mode</th><th>Note</th></tr>{rows}</table>
<div class="sign"><div>Darpan</div><div>Cash received — Dr Bhawna</div><div>Checked — Dr Manoj</div></div>
</div></body></html>"""


PAGE_HTML = r"""<!doctype html>
<html lang="__LANG__"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>दिन का हिसाब</title>
<style>
 :root{--teal:#0E6E5C;--ink:#1c1c1c;--line:#dfe6e6;--amber:#FFF1D6;--amberink:#7A4B00;--green:#E3F4EA;--greenink:#1F6B3F;--red:#FDE4E1;--redink:#9B2A1E}
 body{margin:0;background:#f4f6f6;font-family:system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans Devanagari",sans-serif;color:var(--ink);font-size:15px}
 .ph{max-width:430px;margin:0 auto;background:#fff;min-height:100vh}
 .gb{background:#1F7A4D;color:#fff;padding:10px 12px;font-weight:700;display:flex;justify-content:space-between;align-items:center;font-size:15px;gap:8px}
 .gb a{color:#fff}
 section{padding:10px 12px;border-bottom:1px solid var(--line)}
 .row{display:flex;justify-content:space-between;gap:8px;align-items:baseline;padding:4px 0}.row b{font-size:17px;font-variant-numeric:tabular-nums}
 .row.tot{border-top:2px solid var(--ink);margin-top:4px;padding-top:8px}.row.tot b{font-size:24px;color:var(--teal)}
 .mut{color:#5b6b6b;font-size:13px}
 .chip{display:inline-block;border-radius:999px;padding:4px 11px;font-size:13px;font-weight:600;margin:2px 0}
 .cg{background:var(--green);color:var(--greenink)}.ca{background:var(--amber);color:var(--amberink)}.cr{background:var(--red);color:var(--redink)}
 .note{background:var(--amber);color:var(--amberink);padding:8px 12px;font-size:14px;border-bottom:1px solid #f1dcae}
 .in{display:flex;gap:8px;align-items:center}.in input{font:inherit;font-size:20px;min-height:48px;width:150px;padding:4px 10px;border:2px solid var(--teal);border-radius:10px;text-align:right}
 .btn{display:inline-flex;align-items:center;justify-content:center;min-height:48px;padding:0 16px;border-radius:10px;border:1px solid #B9C7C7;background:#fff;color:var(--teal);font:inherit;font-size:16px;font-weight:700;cursor:pointer}
 .btn.y{background:var(--teal);color:#fff;border-color:var(--teal)}.btn.g{background:#1F7A4D;color:#fff;border-color:#1F7A4D;width:100%}
 .btn[disabled]{opacity:.45;cursor:default}
 .err{color:var(--redink);font-size:14px;min-height:18px}
 .gap{display:flex;gap:6px;align-items:center;flex-wrap:wrap}
 .sm{min-height:44px;font-size:14px;padding:0 12px}
 .sh{display:inline-flex;align-items:center;min-height:44px;padding:0 12px;margin:4px 6px 0 0;border:1px solid #B9C7C7;border-radius:9px;color:var(--teal);text-decoration:none;font-weight:600}
</style></head><body><div class="ph">
<div class="gb"><span id="hd">…</span><span id="who"></span></div>
<div id="notes"></div>
<section id="ex"></section>
<section id="sale"></section>
<section id="upi"></section>
<section id="cash"></section>
<section id="chk"></section>
<section id="pr"></section>
</div>
<script>
const LANG=document.documentElement.lang;
const T={hi:{title:"दिन का हिसाब",pend:"पिछला cash अभी देना बाकी",after:"sheet के बाद बना",nosheet:"की sheet नहीं बनी",
 came:"Marg की रिपोर्ट आई",upto:"तक",notcame:"रिपोर्ट नहीं आई — Marg से export करें",wrong:"%s की report आई — Marg में आज की date लगाएँ",rej:"रिपोर्ट नहीं ली गई — फिर से export करें",
 reexp:"आखिरी bill के बाद फिर से export करें — आखिरी रिपोर्ट ही final है।",sale:"दिन की sale (रिपोर्ट का total)",from:"से",bill:"bill",
 home:"Home medicine",proc:"Procedure medicine",stock:"STOCK",owner:"Dr Manoj की entry",adj:"± Adj.",net:"Net sale (cash + UPI)",
 posq:"POS machine का आज का total (UPI)",save:"Save",yes:"हाँ, %s UPI",margupi:"Marg में UPI लिखे bill",more:"POS से %s ज़्यादा — सुबह bank से मिलान होगा",
 less:"POS से %s कम — सुबह bank से मिलान होगा",upi:"UPI (POS)",cash:"Cash देना है",writeupi:"UPI लिखें",bn:"Bill नंबर",nogap:"कोई गैप नहीं",
 miss:"नहीं मिला — Marg में देखें",andmore:"और %s",print:"Print — A4 sheet",reprint:"बाद में bill बना? फिर export करें, sheet फिर print करें।",
 sheets:"आज की sheet",void:"void",final:"final",open:"खोलें",cancel:"Cancelled मानें",sure:"हाँ, cancelled",busy:"…",
 saved:"✓ Save हो गया",resave:"नई रिपोर्ट आई — Save फिर दबाएँ"},
 en:{title:"Day sheet",pend:"Cash not yet handed over",after:"billed after the sheet",nosheet:": no evening sheet",
 came:"Marg report in",upto:"",notcame:"Report not in — export from Marg",wrong:"The report that came is of %s — set today's date in Marg",rej:"Report refused — export again",
 reexp:"Export again after the last bill — the last report is the final one.",sale:"Day's sale (the report's total)",from:"to",bill:"bill",
 home:"Home medicine",proc:"Procedure medicine",stock:"STOCK",owner:"Your entries of the day",adj:"± Adj.",net:"Net sale (cash + UPI)",
 posq:"POS machine's day total (UPI)",save:"Save",yes:"Yes, %s UPI",margupi:"Marg's UPI-marked bills",more:"POS %s more — the bank decides tomorrow",
 less:"POS %s less — the bank decides tomorrow",upi:"UPI (POS)",cash:"Cash to hand over",writeupi:"type the UPI",bn:"Bill numbers",nogap:"no gap",
 miss:"not found — check in Marg",andmore:"and %s more",print:"Print — A4 sheet",reprint:"A bill after this? Export again, print again.",
 sheets:"Sheets of the day",void:"void",final:"final",open:"open",cancel:"Mark cancelled",sure:"Yes, cancelled",busy:"…",
 saved:"✓ Saved",resave:"A newer report came — press Save again"}}[LANG]||{};
const el=id=>document.getElementById(id);
const esc=s=>(s==null?"":String(s)).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const R=p=>p==null?"—":(p<0?"−":"")+(Math.abs(Math.round(p))/100).toLocaleString("en-IN",{maximumFractionDigits:2});
const fmt=(s,a)=>s.replace("%s",a);
const BL=n=>(LANG==="en"&&n!==1)?"bills":T.bill;
const D=(location.pathname.match(/\/eod\/(\d{4}-\d{2}-\d{2})/)||[])[1]||"";
let J=null, armed=null, timer=null;
async function load(){
 let j={};try{j=await (await fetch("/finance/darpan/eod/api/day?d="+D+"&_="+Date.now(),{cache:"no-store"})).json();}catch(e){}
 if(!j.ok){el("ex").innerHTML='<span class="chip cr">'+esc(j.message||j.error||"—")+'</span>';return;}
 J=j; draw();
 clearTimeout(timer); timer=setTimeout(load, j.figures.applied?60000:15000);
}
function line(a,b,cls){return '<div class="row'+(cls?" "+cls:"")+'"><span>'+a+'</span><b>'+b+'</b></div>';}
function bl(xs){return (xs&&xs.length)?'<div style="color:#333;font-size:14px">'+xs.map(x=>esc(x.bill)+" · "+R(x.amount_p)).join(" &nbsp; ")+'</div>':"";}
function draw(){
 const j=J,f=j.figures,x=j.export,c=j.check;
 el("hd").textContent=T.title+" · "+j.weekday+" "+j.label;
 el("who").textContent=j.me.owner?"Dr Manoj":"";
 let n="";
 (j.pending||[]).forEach(p=>{n+='<div class="note">'+T.pend+" "+esc(p.label)+" · "+R(p.expected_p)+'</div>';});
 (j.yesterday||[]).forEach(y=>{n+='<div class="note">'+(y.kind==="after"?esc(y.label)+": "+esc(y.bill)+" "+T.after+" — ₹"+R(y.amount_p)+" "+esc(y.mode):esc(y.label)+" "+T.nosheet)+'</div>';});
 el("notes").innerHTML=n;
 el("ex").innerHTML=f.applied?('<span class="chip cg">'+T.came+" · "+esc(x.hhmm)+(c&&c.last?" · Bill "+esc(c.last)+(T.upto?" "+T.upto:""):"")+'</span><div class="mut">'+T.reexp+'</div>')
  :('<span class="chip ca">'+(x.wrong_day?fmt(T.wrong,esc(x.wrong_day.label))+" · "+esc(x.wrong_day.hhmm):(x.rejected?T.rej:T.notcame))+'</span>');
 if(!f.applied){["sale","upi","cash","chk","pr"].forEach(k=>el(k).innerHTML="");el("sale").innerHTML=line(T.sale,"—");el("cash").innerHTML=line(T.cash,"—","tot");return;}
 let s=line(T.sale+'<div class="mut">'+(c&&c.first?"Bill "+esc(c.first)+" "+T.from+" "+esc(c.last)+" · "+c.count+" "+BL(c.count):"")+'</div>',R(f.sale_p));
 s+=line("− "+T.home+" · "+f.home_n+" "+BL(f.home_n)+bl(f.home_list),R(f.home_p));
 s+=line("− "+T.proc+" · "+f.proc_n+" "+BL(f.proc_n)+bl(f.proc_list),R(f.proc_p));
 s+=line("= "+T.net,R(f.net_p));
 if(f.stock_p)s+=line("− "+T.stock+" · "+f.stock_n+" "+BL(f.stock_n),R(f.stock_p));
 if(f.owner_p)s+=line("− "+T.owner,R(f.owner_p));
 if(f.adjust_p)s+=line(T.adj,R(f.adjust_p));
 el("sale").innerHTML=s;
 const typed=j.upi?j.upi.amount_p:null;
 let u='<div>'+T.posq+'</div><div class="in"><span>₹</span><input id="amt" inputmode="decimal" value="'+(typed!=null?(typed/100):"")+'"'+(j.can_type?"":" disabled")+'><button class="btn y" id="sv"'+(j.can_type?"":" disabled")+'>'+T.save+'</button></div><div class="err" id="ue"></div>'
  +(typed!=null?(j.sheet_current?'<span class="chip cg">'+T.saved+" "+esc((j.saved_at||"").slice(11,16))+'</span>':'<span class="chip ca">'+T.resave+'</span>'):"");
 if(f.marg_online_p!=null){let d=(typed!=null)?typed-f.marg_online_p:null;
  u+='<div class="mut">'+T.margupi+": ₹ "+R(f.marg_online_p)+(d?" · "+fmt(d>0?T.more:T.less,R(Math.abs(d))):"")+'</div>';}
 el("upi").innerHTML=u;
 el("cash").innerHTML=line("− "+T.upi,typed!=null?R(typed):"—")+line(T.cash,f.cash_p!=null?R(f.cash_p):'<span class="mut">'+T.writeupi+'</span>',"tot");
 let k="";
 if(c){ if(c.ok)k='<span class="chip cg">'+T.bn+" "+esc(c.first)+" – "+esc(c.last)+" · "+c.count+" "+BL(c.count)+" · "+T.nogap+'</span>';
  else{ c.missing.forEach(m=>{k+='<div class="gap"><span class="chip cr">'+esc(m)+" "+T.miss+'</span>'+(j.me.owner?'<button class="btn sm" data-gap="'+esc(m)+'">'+T.cancel+'</button>':'')+'</div>';});
   if(c.more)k+='<div class="mut">'+fmt(T.andmore,c.more)+'</div>'; } }
 el("chk").innerHTML=k;
 let p='<button class="btn" style="width:100%" id="pb"'+(j.can_print?"":" disabled")+'>'+T.print+'</button><div class="err" id="pe"></div><div class="mut">'+T.reprint+'</div>';
 if(j.sheets&&j.sheets.length){p+='<div class="mut" style="margin-top:8px">'+T.sheets+": "+j.sheets.map(h=>'<a class="sh" href="/finance/darpan/eod/sheet/'+h.id+'">Sheet '+h.seq+" · "+esc((h.printed_at||"").slice(11,16))+" · "+(h.void_at?T.void:T.final)+'</a>').join("")+'</div>';}
 el("pr").innerHTML=p;
 wire();
}
function wire(){
 const sv=el("sv"),amt=el("amt");
 if(sv)sv.onclick=async()=>{
  const v=parseFloat(String(amt.value||"").replace(/,/g,""));
  if(!(v>=0)){el("ue").textContent="—";return;}
  const ps=Math.round(v*100);
  if(armed!=="upi:"+ps){armed="upi:"+ps;sv.textContent=fmt(T.yes,R(ps));return;}
  armed=null;sv.disabled=true;sv.textContent=T.busy;
  let r={};try{r=await (await fetch("/finance/darpan/eod/api/upi",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({d:J.date,amount_p:ps})})).json();}catch(e){}
  if(r.ok){J=r;draw();}else{el("ue").textContent=r.message||r.error||"—";sv.disabled=false;sv.textContent=T.save;}
 };
 if(amt)amt.oninput=()=>{armed=null;if(sv)sv.textContent=T.save;};
 const pb=el("pb");
 if(pb)pb.onclick=async()=>{
  pb.disabled=true;
  let r={};try{r=await (await fetch("/finance/darpan/eod/api/print",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({d:J.date})})).json();}catch(e){}
  if(r.ok){location.href="/finance/darpan/eod/sheet/"+r.id;}else{el("pe").textContent=r.message||r.error||"—";pb.disabled=false;}
 };
 document.querySelectorAll("[data-gap]").forEach(b=>b.onclick=async()=>{
  const m=b.dataset.gap;
  if(armed!=="gap:"+m){armed="gap:"+m;b.textContent=T.sure;return;}
  armed=null;b.disabled=true;
  let r={};try{r=await (await fetch("/finance/darpan/eod/api/gap",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({d:J.date,number:m})})).json();}catch(e){}
  load();
 });
}
load();
</script></body></html>"""
