#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  purchase_statement.py  ·  v1.0  ·  kit S1007_BILLWISE_STATEMENT  ·  Session 564 (Sanjeevni)
#
#  THE BILL-WISE PURCHASE STATEMENT, MADE BY THE SYSTEM, CHECKED AGAINST THE PAPER BILLS (the owner, 30-Nov-2026 08:24-09:28, his 'Looks ok'
#  on the screens https://claude.ai/artifact/C6ynKK3e7wojVxjNcUuG63):
#    * the statement is Marg's own BILL WISE PURCHASE STATEMENT layout -- date-wise, BILL NO. . PARTY NAME . AMOUNT, no item lines, no
#      grand total -- made from the bills the system holds (purchase_bill, the live exports only: purchase_app.EFF_BILL). A month is READY
#      once it has ended and Marg's bill-wise report covering the WHOLE month (Amir's month-end export) is on the server. Returns are their
#      own minus group; pharmacy scans with no Marg bill are their own group ('scanned, not yet entered in Marg').
#    * reception prints it (A4), ticks it with a pen against the month's file, and on the screen (phone or PC) SEARCHES only the bills that
#      differ and marks them (amount . bill no . date . dealer . paper not in the file), adds a paper that is in the file but not on the
#      list, sees every mark made, and finalises: every bill not marked counts as matched.
#    * Darpan supervises: he sees the counts and every mark and taps 'Dekh liya' -- or sends it back to reception with a note.
#    * each mark goes to whoever fixes it: a Marg entry -> Amir's card; a paper missing -> reception (found / rescan); Amir's 'Marg is
#      right' (the dealer's own paper differs) -> the owner (Accept . Ask the dealer . Carry to next month). A Marg correction closes ONLY
#      when a bill-wise export that came after the mark shows the paper's figure -- a tap never closes it.
#    * every change in the bills makes a new VERSION of the statement; when every mark is closed the newest version is the FINAL LIST.
#    * this is STEP 1 of his purchase check (it proves our entries only); the dealer summaries (step 2) and the rest follow; the month
#      lock -- and so the NEFT -- waits for it (purchase_app._lock_gate, from bws.from_month on; bws.gate = 0 switches the wait off).
#  Writes only its own bws_* tables and setting rows bws.*. Nothing here prints a phone number, an account number or a key.
#
#  v1.1 · kit S1009_STATEMENT_FROM_FIRST · Session 565 (Sanjeevni) · the owner's word 10:37 (D1156) and his 'Ok , build' 11:13 on
#  artboards 5 + 5a of the same canvas: THE STATEMENT NO LONGER WAITS FOR AMIR'S MONTH-END EXPORT.
#    * version 1 is made from the 1st, from the bills the system already holds (Amir's routine month-to-date exports); the pharmacy scans
#      with no Marg bill stay their own group, as before. Reception and Darpan start that day.
#    * Marg's month-end report (taken after the last day) only PROVES the list: it stamps bws_month.proved_at; step 1 (and so the lock and
#      the NEFT) waits for that proof as well (stage 'proof'). From bws.export_ask_day (3) Amir's card asks for the report until it is in.
#    * when that report brings bills reception saw only as scans, the server compares, not reception: a new Marg bill that matches a scan
#      reception had in front of it when it finished (the scan's own link, else the same bill no.; the amount within Rs 1) counts as
#      matched (carried); any other new or changed bill goes back to reception, named, as before.
#
#  v2.0 · kit S1789_MONTH_LISTS · S830 · the owner's D1794 - D1796 (01-Jan-2027; mock-up UemeUe2fcVghg3pB2M9qxz): TWO LISTS, THEN THE FINAL.
#    * from bws.two_from (2026-12) on. THE FIRST LIST is the month's version 1 and does not change under reception's hands: what Marg gets
#      after it waits for the second. Reception checks it and sends it on; nothing goes to Darpan yet.
#    * THE SECOND LIST makes itself when reception has finished the first AND nothing of the month is left with Amir: no scanned bill to
#      enter, no mark of reception's to correct, Marg's whole-month bill-wise report taken after its last day is in. It carries EVERY bill:
#      those already checked with their tick, the new and the corrected ones boxed, with the old figure. She verifies those; Darpan; FINAL.
#    * a bill still wrong on it goes to Amir and comes back to her alone. A bill that comes later comes back the same way, by name.
#    * a bill she has checked that a later Marg report leaves out STAYS on the list; it is told to the owner (his Remove), never to her.
#    * not ready by the morning of the 6th: one notice to the owner, with what it waits for.
#    The lines and the settling once layered by S1041, S1043, S1044, S1045 and S1152 are written here once each.
# =============================================================================
import datetime as dt
import hashlib
import json
import re
import sqlite3
import sys
import threading
import time
from datetime import timedelta, timezone

VERSION = "2.0"
KIT_S1789 = "S1789_MONTH_LISTS"
KIT_S1009 = "S1009_STATEMENT_FROM_FIRST"
KIT = "S1007_BILLWISE_STATEMENT"
IST = timezone(timedelta(hours=5, minutes=30))
NOISE_P = 100                                                   # Rs 1: an amount within it is the same amount

DEFAULTS = (
    ("bws.on", "1", "S1007: the staff paper check of the bill-wise statement (0 = off: no page, no card, no gate)"),
    ("bws.gate", "1", "S1007: the month lock waits for the staff paper check (step 1) from bws.from_month on (0 = no wait)"),
    ("bws.from_month", "2026-11", "S1007: the first month checked by staff against the paper bills"),
    ("bws.reception_logins", "reception,shavez,shivani,alisha", "S1007: the logins that tick and mark the statement"),
    ("bws.darpan_logins", "darpan", "S1007: the logins that supervise the check ('Dekh liya')"),
    ("bws.amir_logins", "amir", "S1007: the logins that answer a mark on Amir's card"),
    ("bws.export_ask_day", "3", "S1009: from this day of the next month Amir's card asks for Marg's month-end bill-wise report until it is in"),
    ("bws.two_from", "2026-12", "S1789: the first month with a first list, a second list after Amir's work, and then the final one"),
    ("bws.second_late_day", "6", "S1789: on the morning of this day of the next month the owner is told once if the second list is not ready"),
)
MONTH_COLS = (("proved_at", "TEXT"), ("proved_md5", "TEXT"), ("rec_scans_json", "TEXT"),                     # S1009
              ("first_ver", "INTEGER"), ("first_by", "TEXT"), ("first_at", "TEXT"), ("second_ver", "INTEGER"), ("second_at", "TEXT"),
              ("dropped_json", "TEXT"))                                                                     # S1789
DDL = (
    "CREATE TABLE IF NOT EXISTS bws_month (month TEXT PRIMARY KEY, ready_at TEXT, rec_done_by TEXT, rec_done_at TEXT, darpan_ok_by TEXT,"
    " darpan_ok_at TEXT, back_note TEXT, back_by TEXT, back_at TEXT, step1_done_at TEXT, rec_ver INTEGER, recheck_json TEXT)",
    "CREATE TABLE IF NOT EXISTS bws_version (month TEXT NOT NULL, ver INTEGER NOT NULL, made_at TEXT NOT NULL, export_md5 TEXT,"
    " n_rows INTEGER NOT NULL, sig TEXT NOT NULL, rows_json TEXT NOT NULL, PRIMARY KEY (month, ver))",
    "CREATE TABLE IF NOT EXISTS bws_mark (id INTEGER PRIMARY KEY, month TEXT NOT NULL, bill_id INTEGER, kind TEXT NOT NULL, paper TEXT,"
    " list_json TEXT, extra_json TEXT, by TEXT, at TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'open', amir_said TEXT, amir_by TEXT,"
    " amir_at TEXT, owner_said TEXT, owner_by TEXT, owner_at TEXT, closed_how TEXT, closed_by TEXT, closed_at TEXT, closed_export TEXT)",
    "CREATE INDEX IF NOT EXISTS bws_mark_month ON bws_mark (month, state)",
    "CREATE TABLE IF NOT EXISTS bws_audit (id INTEGER PRIMARY KEY, at TEXT NOT NULL, who TEXT, action TEXT NOT NULL, ref TEXT, detail TEXT)",
)
KINDS = ("amount", "bill_no", "date", "dealer", "no_paper", "extra")
KIND_HI = {"amount": "रकम अलग", "bill_no": "बिल नंबर अलग", "date": "तारीख़ अलग", "dealer": "डीलर अलग",
           "no_paper": "कागज़ फ़ाइल में नहीं मिला", "extra": "फ़ाइल में है, लिस्ट में नहीं"}
KIND_EN = {"amount": "Amount differs", "bill_no": "Bill no. differs", "date": "Date differs", "dealer": "Dealer differs",
           "no_paper": "Paper not in the file", "extra": "In the file, not on the list"}
KIND_AMIR = {"amount": "Rakam alag", "bill_no": "Bill number alag", "date": "Tareekh alag", "dealer": "Dealer alag",
             "extra": "File mein hai, Marg mein nahi"}
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
MONTHS_HI = ("जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर")


# ------------------------------------------------------------------ small things
def now_s():
    return dt.datetime.now(IST).replace(tzinfo=None, microsecond=0).isoformat()


TODAY = None                                                    # the walk's own clock (a date); None = today in IST


def today():
    return TODAY or dt.datetime.now(IST).date()


def _rows(con, sql, args=()):
    cur = con.execute(sql, args)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, tuple(r))) for r in cur.fetchall()]


def _one(con, sql, args=()):
    r = _rows(con, sql, args)
    return r[0] if r else None


def _pa():
    import purchase_app                                        # noqa: PLC0415
    return purchase_app


def _sr():
    import scan_register                                       # noqa: PLC0415
    return scan_register


def esc(s):
    return (str("" if s is None else s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
            .replace("'", "&#39;"))


def rs(p):
    """paise -> 'Rs' figure in Indian grouping, no decimals unless paise."""
    if p is None:
        return ""
    p = int(p)
    neg, p = p < 0, abs(p)
    r, ps = divmod(p, 100)
    s = str(r)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        head = ",".join([head[max(0, i - 2):i] for i in range(len(head), 0, -2)][::-1])
        s = head + "," + tail
    return ("−" if neg else "") + s + ("" if ps == 0 else ".%02d" % ps)


def dmy(iso):
    iso = str(iso or "")[:10]
    return "%s-%s-%s" % (iso[8:10], iso[5:7], iso[:4]) if re.match(r"^\d{4}-\d\d-\d\d$", iso) else iso


def month_en(m):
    return "%s %s" % (MONTHS[int(m[5:7]) - 1], m[:4])


def month_hi(m):
    return MONTHS_HI[int(m[5:7]) - 1]


def last_day(m):
    y, mo = int(m[:4]), int(m[5:7])
    nxt = dt.date(y + (mo == 12), mo % 12 + 1, 1)
    return (nxt - timedelta(days=1)).isoformat()


def billno(s):
    s = str(s if s is not None else "").strip().strip("'").upper()
    s = re.sub(r"\s+", "", s)
    try:
        return str(int(float(s)))
    except (TypeError, ValueError):
        return s.lstrip("0") or s


def sup_key(s):
    try:
        return _pa().supplier_key(s)
    except Exception:                                          # noqa: BLE001
        return re.sub(r"\s+", " ", str(s or "").upper()).strip()


def parse_amount_p(v):
    s = str(v if v is not None else "").replace(",", "").replace("₹", "").replace("Rs", "").replace("rs", "").strip()
    if not re.match(r"^-?\d+(\.\d{1,2})?$", s):
        return None
    p = int(round(float(s) * 100))
    return abs(p) if p else None


def parse_date(v):
    s = str(v or "").strip()
    m = re.match(r"^(\d{1,2})[-/.](\d{1,2})[-/.](\d{2}|\d{4})$", s)
    if m:
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        y = y + 2000 if y < 100 else y
    else:
        m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", s)
        if not m:
            return None
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    try:
        return dt.date(y, mo, d).isoformat()
    except ValueError:
        return None


def setting(con, key):
    d = dict((k, v) for k, v, _n in DEFAULTS).get(key, "")
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
    except sqlite3.Error:
        r = None
    return str(r[0]).strip() if r and r[0] not in (None, "") else d


def logins(con, key):
    return {x.strip().lower() for x in re.split(r"[,;\s]+", setting(con, key)) if x.strip()}


def is_on(con):
    return setting(con, "bws.on") != "0"


def ensure(con):
    """The tables and the settings. DDL needs no transaction; the settings are written (and committed) only when missing."""
    for d in DDL:
        con.execute(d)
    have_c = {r[1] for r in con.execute("PRAGMA table_info(bws_month)")}
    for c, ty in MONTH_COLS:                                        # no transaction needed
        if c not in have_c and not con.in_transaction:
            try:
                con.execute("ALTER TABLE bws_month ADD COLUMN %s %s" % (c, ty))
            except sqlite3.OperationalError as e:               # another worker added it a moment before
                if "duplicate column" not in str(e).lower():
                    raise
    con.execute("CREATE TABLE IF NOT EXISTS setting (key TEXT PRIMARY KEY, value TEXT NOT NULL, note TEXT)")
    have = {r[0] for r in con.execute("SELECT key FROM setting WHERE key LIKE 'bws.%'")}
    miss = [x for x in DEFAULTS if x[0] not in have]
    if miss and not con.in_transaction:
        for k, v, n in miss:
            con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES (?,?,?)", (k, v, n))
        con.commit()


def _audit(con, who, action, ref, detail):
    con.execute("INSERT INTO bws_audit (at, who, action, ref, detail) VALUES (?,?,?,?,?)",
                (now_s(), who, action, str(ref if ref is not None else ""), json.dumps(detail, ensure_ascii=False, sort_keys=True)[:2000]))


# ------------------------------------------------------------------ the months, the export, the rows
def checked_months(con):
    """The months from bws.from_month that have ended, newest first."""
    first = setting(con, "bws.from_month")
    cur = today().isoformat()[:7]
    out = []
    try:
        for r in con.execute("SELECT DISTINCT month FROM purchase_bill WHERE month IS NOT NULL AND month>=? AND month<? ORDER BY month DESC",
                             (first, cur)):
            out.append(str(r[0]))
    except sqlite3.Error:
        pass
    y, mo = int(cur[:4]), int(cur[5:7])
    prev = "%04d-%02d" % (y - (mo == 1), 12 if mo == 1 else mo - 1)
    if prev >= first and prev not in out:
        out.insert(0, prev)
    return sorted(set(out), reverse=True)


def _taken_day(e):
    """The day an export was TAKEN: Marg's own stamp (YYYYMMDD-HHMMSS), else its arrival."""
    st = str((e or {}).get("export_stamp") or "")
    if len(st) >= 8 and st[:8].isdigit():
        return "%s-%s-%s" % (st[:4], st[4:6], st[6:8])
    return str((e or {}).get("received_at") or "")[:10]


def month_export(con, month):
    """The newest LIVE statement export (bill-wise, or supplier-wise -- one family, purchase_app._s864_statement) covering the WHOLE month
    (Amir's month-end report), TAKEN after the month's last day, or None."""
    e = _one(con, "SELECT md5, type, export_stamp, received_at, n_rows FROM purchase_export WHERE type IN ('BILLWISE','SUPPLIERWISE') "
                  "AND superseded_by IS NULL "
                  "AND period_from<=? AND period_to>=? ORDER BY export_stamp DESC, received_at DESC LIMIT 1", (month + "-01", last_day(month)))
    if e and _taken_day(e) <= last_day(month):              # taken on the last day itself: bills keyed later that day would be missing
        return None
    return e


def newest_billwise_at(con):
    r = con.execute("SELECT MAX(received_at) FROM purchase_export WHERE type IN ('BILLWISE','SUPPLIERWISE')").fetchone()
    return str(r[0] or "") if r else ""


def current_rows(con, month):
    """The month's bills as the system holds them now (the live exports only), in Marg's order: by date, then as entered."""
    pa = _pa()
    rows = _rows(con, "SELECT b.id, b.bill_date, b.bill_no, b.supplier, b.supplier_norm, b.amount_p FROM purchase_bill b WHERE b.month=? AND "
                 + pa.EFF_BILL + " ORDER BY b.bill_date, b.id", (month,))
    out = []
    for b in rows:
        out.append(dict(id=int(b["id"]), date=str(b["bill_date"] or "")[:10], bill_no=str(b["bill_no"] or "").strip(),
                        supplier=sup_key(b["supplier"]), sn=str(b["supplier_norm"] or ""), amount_p=int(b["amount_p"] or 0)))
    return out


def _sig(rows):
    keep = [[r["id"], r["date"], r["bill_no"], r["supplier"], r["amount_p"]] for r in rows]
    return hashlib.md5(json.dumps(keep, sort_keys=True).encode()).hexdigest()


def unentered_scans(con, month):
    """The month's pharmacy scans with no Marg bill (the purchase check's own list, a second scan left out), or None when unreadable."""
    rf = con.row_factory
    try:
        con.row_factory = sqlite3.Row                          # the purchase check reads rows by name
        r = _sr().register(con, month)
    except Exception as e:                                     # noqa: BLE001 -- the statement never waits on the scans
        print("purchase_statement: the scans could not be read: %s" % str(e)[:200], file=sys.stderr)
        return None
    finally:
        con.row_factory = rf
    out = []
    for s in r.get("scans") or []:
        if s.get("state") == "second":
            continue
        out.append(dict(id=s.get("id"), stamp=str(s.get("stamp") or ""), vendor=str(s.get("vendor") or ""), bill_no=str(s.get("bill_no") or ""),
                        amount_p=s.get("amount_p"), amount=(rs(s["amount_p"]) if s.get("amount_p") else ""), day=str(s.get("day") or "")[:10]))
    return out


def versions(con, month):
    return _rows(con, "SELECT ver, made_at, export_md5, n_rows, sig FROM bws_version WHERE month=? ORDER BY ver", (month,))


def version_rows(con, month, ver=None):
    if ver is None:
        r = _one(con, "SELECT ver, made_at, rows_json FROM bws_version WHERE month=? ORDER BY ver DESC LIMIT 1", (month,))
    else:
        r = _one(con, "SELECT ver, made_at, rows_json FROM bws_version WHERE month=? AND ver=?", (month, int(ver)))
    if not r:
        return None, None, []
    return int(r["ver"]), r["made_at"], json.loads(r["rows_json"] or "[]")


def _mrow(con, month):
    con.execute("INSERT OR IGNORE INTO bws_month (month) VALUES (?)", (month,))
    return _one(con, "SELECT * FROM bws_month WHERE month=?", (month,))


def marks(con, month, open_only=False):
    out = _rows(con, "SELECT * FROM bws_mark WHERE month=? %s ORDER BY id" % ("AND state='open'" if open_only else "AND state<>'cancelled'"),
                (month,))
    for m in out:
        m["list"] = json.loads(m.get("list_json") or "{}")
        m["extra"] = json.loads(m.get("extra_json") or "{}")
        m["whose"] = whose(m)
    return out


def whose(m):
    if m.get("state") != "open":
        return "closed"
    if m["kind"] == "no_paper":
        return "reception"
    if m.get("amir_said") == "marg_right":
        return "owner"
    return "amir"


# ------------------------------------------------------------------ settle: versions, proofs, step 1 (the only write on a read)
def _strict(n):
    """A dealer name for an exact comparison: the supplier key, punctuation and the words PVT LTD CO M/S AND dropped, single spaces."""
    k = re.sub(r"[^A-Z0-9 ]+", " ", sup_key(n).replace("&", " AND "))
    return " ".join(w for w in k.split() if w not in ("PVT", "LTD", "P", "CO", "M", "S", "MS", "AND", "THE"))


def _month_bills(con, month, pad_days=5):
    """The live bills dated in the month (a few days either side), as dicts."""
    a = (dt.date.fromisoformat(month + "-01") - timedelta(days=pad_days)).isoformat()
    b = (dt.date.fromisoformat(last_day(month)) + timedelta(days=pad_days)).isoformat()
    return _rows(con, "SELECT b.id, b.bill_no, b.bill_date, b.supplier, b.supplier_norm, b.amount_p FROM purchase_bill b WHERE b.bill_date>=? "
                      "AND b.bill_date<=? AND " + _pa().EFF_BILL, (a, b))


def _proved(con, m):
    """True only when the bills held now show the PAPER's figure on the marked bill itself (the live exports only). A Marg edit of a
    bill number, a date or a dealer makes a new row (they are its key) and drops the old one: both are asked. Never another bill."""
    L, E = m.get("list") or {}, m.get("extra") or {}
    k = m["kind"]
    bills = _month_bills(con, m["month"])
    live = {int(b["id"]) for b in bills}
    if k == "extra":
        bn = billno(E.get("bill_no"))
        known = set(E.get("known_ids") or [])
        if not bn or not (E.get("amount_p") or E.get("date")):
            return False
        for b in bills:
            if int(b["id"]) in known or billno(b["bill_no"]) != bn:
                continue
            if E.get("supplier") and _strict(E["supplier"]) != _strict(b["supplier"]):
                continue
            if E.get("amount_p") and abs(abs(int(b["amount_p"] or 0)) - int(E["amount_p"])) > NOISE_P:
                continue
            if E.get("date") and str(b["bill_date"] or "")[:10] != E["date"]:
                continue
            return True
        return False
    bid, sn, bn = int(m.get("bill_id") or 0), L.get("sn") or "", billno(L.get("bill_no"))
    d0, a0 = str(L.get("date") or "")[:10], int(L.get("amount_p") or 0)
    if k == "amount":
        paper = int(m.get("paper") or 0)
        for b in bills:
            same = int(b["id"]) == bid or (b["supplier_norm"] == sn and billno(b["bill_no"]) == bn and str(b["bill_date"] or "")[:10] == d0)
            if same and abs(abs(int(b["amount_p"] or 0)) - paper) <= NOISE_P:
                return True
        return False
    if k == "date":                                             # Marg moves the date of the SAME row (purchase_app._store_bills)
        want = str(m.get("paper") or "")
        own = _rows(con, "SELECT b.id, b.bill_no, b.bill_date, b.supplier, b.supplier_norm, b.amount_p FROM purchase_bill b WHERE b.id=? AND "
                    + _pa().EFF_BILL, (bid,))
        for b in own + bills:
            same = int(b["id"]) == bid or (b["supplier_norm"] == sn and billno(b["bill_no"]) == bn and abs(int(b["amount_p"] or 0) - a0) <= NOISE_P)
            if same and str(b["bill_date"] or "")[:10] == want:
                return True
        return False
    if bid in live:                                             # the marked row is still in Marg as it was: nothing was corrected
        return False
    for b in bills:
        same_amt = abs(int(b["amount_p"] or 0) - a0) <= NOISE_P
        bd = str(b["bill_date"] or "")[:10]
        if k == "bill_no" and b["supplier_norm"] == sn and bd == d0 and same_amt and billno(b["bill_no"]) == billno(m.get("paper")):
            return True
        if k == "dealer" and billno(b["bill_no"]) == bn and bd == d0 and same_amt and b["supplier_norm"] != sn \
                and _strict(b["supplier"]) == _strict(m.get("paper")):
            return True
    return False


def is_final(con, month):
    try:
        r = con.execute("SELECT status FROM purchase_month WHERE month=?", (month,)).fetchone()
    except sqlite3.Error:
        return False
    return bool(r and str(r[0]) == "final")


def _explains(m, r):
    """True when row r is the Marg correction a mark asked for: a bill no / date / dealer mark whose ONE differing field now carries the
    paper's value (all else the same), or an extra's bill entered (its bill no, and its amount / date when typed)."""
    L, E, k = m.get("list") or {}, m.get("extra") or {}, m["kind"]
    if k == "extra":
        if billno(r.get("bill_no")) != billno(E.get("bill_no")):
            return False
        if E.get("supplier") and _strict(E["supplier"]) != _strict(r.get("supplier")):
            return False
        if E.get("amount_p") and abs(abs(int(r.get("amount_p") or 0)) - int(E["amount_p"])) > NOISE_P:
            return False
        return not E.get("date") or r.get("date") == E["date"]
    if not L:
        return False
    sn_ok, bn_ok = r.get("sn") == L.get("sn"), billno(r.get("bill_no")) == billno(L.get("bill_no"))
    d_ok, a_ok = r.get("date") == str(L.get("date") or "")[:10], abs(int(r.get("amount_p") or 0) - int(L.get("amount_p") or 0)) <= NOISE_P
    if k == "bill_no":
        return sn_ok and d_ok and a_ok and billno(r.get("bill_no")) == billno(m.get("paper"))
    if k == "date":
        return sn_ok and bn_ok and a_ok and r.get("date") == str(m.get("paper") or "")
    if k == "dealer":
        return bn_ok and d_ok and a_ok and _strict(r.get("supplier")) == _strict(m.get("paper"))
    return False


def _int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _dealer_word(n):
    w = _strict(n).split()
    return w[0] if w else ""


def _carried(con, r, scans, used=None):
    """S1009: True when bill r -- new in Marg since reception finished -- is one of the scans reception had in front of it then: the scan's
    own link to this bill (purchase_scan_link), else the same bill no. AND the same dealer (the first word of the name); the scan's amount
    within Rs 1 of Marg's; a purchase, never a return. ONE scan carries ONE bill (used: the scan ids already spent in this pass). A scan
    with no amount read, or any other difference, is not carried: the bill goes back to reception as before."""
    if not scans or int(r.get("amount_p") or 0) <= 0:
        return False
    used = used if used is not None else set()
    amt, bn = int(r.get("amount_p") or 0), billno(r.get("bill_no"))
    linked = set()
    try:
        linked = {_int(x[0]) for x in con.execute("SELECT asset_bill_id FROM purchase_scan_link WHERE bill_id=?", (int(r["id"]),))}
    except sqlite3.Error:
        linked = set()
    for want_link in (True, False):                            # the scan's own link first, then the bill no. + dealer
        for s in scans:
            a = _int((s or {}).get("amount_p"))
            sid = _int(s.get("id"))
            if not a or a <= 0 or abs(amt - a) > NOISE_P or sid is None or sid in used:
                continue
            if want_link:
                ok = sid in linked
            else:
                dw = _dealer_word(s.get("vendor"))
                ok = bool(bn and billno(s.get("bill_no")) == bn and dw and dw == _dealer_word(r.get("supplier")))
            if ok:
                used.add(sid)
                return True
    return False


# ------------------------------------------------------------------ S1789: the first list, the second list
def two(con, month):
    return str(month) >= (setting(con, "bws.two_from") or "9999")


def _jl(v):
    try:
        x = json.loads(v or "[]")
    except (TypeError, ValueError):
        return []
    return x if isinstance(x, list) else []


def _same(o, r):
    return all(o.get(x) == r.get(x) for x in ("date", "bill_no", "supplier")) and \
        abs(int(o.get("amount_p") or 0) - int(r.get("amount_p") or 0)) <= NOISE_P


def _twin(o, r):
    """The same bill under a new row of Marg's: one dealer, and two of number, date and amount alike."""
    if o.get("sn") != r.get("sn"):
        return False
    return (int(billno(o.get("bill_no")) == billno(r.get("bill_no"))) + int(o.get("date") == r.get("date"))
            + int(abs(int(o.get("amount_p") or 0) - int(r.get("amount_p") or 0)) <= NOISE_P)) >= 2


def compare(base, now, ms):
    """What reception has checked (base) against the bills now -> ({bill id: ('new' | 'fixed', the old row or None)}, [bills gone from Marg]).
    A mark that moved a bill to a new row (its number, date or dealer corrected) names its old one; so does a twin."""
    was, ids = {int(r["id"]): r for r in base}, {int(r["id"]) for r in now}
    left = [o for i, o in was.items() if i not in ids]
    moved = [m for m in ms if m["kind"] in ("bill_no", "date", "dealer") and m["state"] != "cancelled"]
    flags = {}
    for r in now:
        o = was.get(int(r["id"]))
        if o is not None:
            if not _same(o, r):
                flags[int(r["id"])] = ("fixed", o)
            continue
        m = next((x for x in moved if _explains(x, r)), None)
        o = next((x for x in left if m and _int(m.get("bill_id")) == int(x["id"])), None) or next((x for x in left if _twin(x, r)), None)
        if o is not None:
            left.remove(o)
        flags[int(r["id"])] = ("fixed", o or m["list"]) if (o is not None or m) else ("new", None)
    told = {_int(m.get("bill_id")) for m in ms if m["kind"] in ("bill_no", "date", "dealer", "no_paper") and m["state"] != "cancelled"}
    return flags, [o for o in left if int(o["id"]) not in told]


def _base(con, month, mr):
    """The rows reception last finished on: the second list's, before it the first's; none before she has finished anything."""
    v = mr.get("rec_ver") or (mr.get("first_ver") if mr.get("first_at") else None)
    return version_rows(con, month, v)[2] if v else []


def list_rows(con, month, mr, ms):
    """The month's bills as the list carries them: Marg's -- and, of a two-list month, each bill reception has checked that Marg's newest
    report leaves out, until the owner removes it."""
    now = current_rows(con, month)
    base = _base(con, month, mr) if two(con, month) else []
    if not base:
        return now
    gone = compare(base, now, ms)[1]
    drop = {_int(x) for x in _jl(mr.get("dropped_json"))}
    return sorted(now + [o for o in gone if int(o["id"]) not in drop], key=lambda r: (str(r["date"]), int(r["id"])))


_SCANS, _BUSY = {}, threading.local()
SCANS_KEEP_S = 60


def pending_scans(con, month):
    """The month's scanned bills Amir has still to enter (a paper on which neither a number nor an amount could be read is not his: it is
    scanned again), or None when they cannot be read. Kept a minute. Never inside another's transaction."""
    k = _SCANS.get(month)
    if k and time.monotonic() - k[0] < SCANS_KEEP_S:
        return k[1]
    if con.in_transaction or getattr(_BUSY, "on", False):
        return None
    _BUSY.on = True
    try:
        sc = unentered_scans(con, month)
        if con.in_transaction:                                     # the scan read never writes for this read
            con.rollback()
    finally:
        _BUSY.on = False
    if sc is not None:
        sc = [x for x in sc if str(x.get("bill_no") or "").strip() or x.get("amount_p")]
    _SCANS[month] = (time.monotonic(), sc)
    return sc


def waits(con, month, exp, ms):
    """What the second list still waits for -> dict(scans, fixes, report, unread); every one empty = it can be made."""
    sc = pending_scans(con, month)
    return dict(scans=sc or [], fixes=[m for m in ms if m["state"] == "open" and m["whose"] == "amir"], report=exp is None, unread=sc is None)


def _ready(w):
    return not (w["scans"] or w["fixes"] or w["report"] or w["unread"])


def waits_text(w, month, lang="en"):
    n, k, mon = len(w["scans"]), len(w["fixes"]), month_en(month).split()[0]
    if lang == "hi":
        bits = (["%d bill Marg में डालने हैं" % n] if n else []) + (["%d bill सुधारना है" % k] if k else []) + (
            ["%s की report निकालनी है" % month_hi(month)] if w["report"] else []) + (["scan अभी नहीं पढ़े जा सके"] if w["unread"] else [])
    elif lang == "ro":
        bits = (["%d bill Marg mein daalne hain" % n] if n else []) + (["%d bill sudharna hai" % k] if k else []) + (
            ["%s ki report nikaalni hai" % mon] if w["report"] else []) + (["scan abhi nahi padhe ja sake"] if w["unread"] else [])
    else:
        bits = (["%d bill%s to enter" % (n, "" if n == 1 else "s")] if n else []) + (["%d correction%s" % (k, "" if k == 1 else "s")] if k else []) + (
            ["%s reports" % mon] if w["report"] else []) + (["the scans could not be read just now"] if w["unread"] else [])
    return bits


def _bill_word(r):
    return "%s %s · %s · ₹%s" % (str(r.get("supplier") or r.get("vendor") or "").strip(), str(r.get("bill_no") or "").strip(),
                                 dmy(r.get("date") or r.get("day"))[:5], rs(r.get("amount_p") or 0))


def _lists(con, month, mr, exp, rows, ver):
    """settle()'s step for a two-list month: the second list made when nothing is left with Amir; the bills reception has to look at kept in
    recheck_json; a month she had finished sent back to her, by name, when a bill of it is new or corrected since."""
    ms, late = marks(con, month), None
    if not mr.get("second_at"):
        w = waits(con, month, exp, ms) if mr.get("first_at") else None
        if w is None or not _ready(w):
            late = w if w is not None else dict(first=True)
        else:
            flags = compare(_base(con, month, mr), rows, ms)[0]
            con.execute("UPDATE bws_month SET second_at=?, second_ver=?, back_by='server', back_at=?, back_note=?, recheck_json=? WHERE month=? AND "
                        "second_at IS NULL", (now_s(), ver, now_s(), "दूसरी लिस्ट", json.dumps(sorted(flags)), month))
            _audit(con, "server", "bws_second_list", month, dict(ver=ver, ids=sorted(flags), kit=KIT_S1789))
    else:
        held = {_int(m.get("bill_id")) for m in ms if m["state"] == "open"}
        ids = sorted(i for i in compare(_base(con, month, mr), rows, ms)[0] if i not in held)
        if not mr.get("rec_done_at"):
            if ids != _jl(mr.get("recheck_json")):
                con.execute("UPDATE bws_month SET recheck_json=? WHERE month=?", (json.dumps(ids), month))
        elif ids:
            con.execute("UPDATE bws_month SET rec_done_by=NULL, rec_done_at=NULL, darpan_ok_by=NULL, darpan_ok_at=NULL, back_note=?, "
                        "back_by='server', back_at=?, recheck_json=? WHERE month=?", ("लिस्ट बदली", now_s(), json.dumps(ids), month))
            _audit(con, "server", "bws_back_to_reception", month, dict(ids=ids, kit=KIT_S1789))
    if late is not None:
        _tell_late(con, month, late)


def _tell_late(con, month, w):
    """One notice to the owner, from the morning of bws.second_late_day on, by his own road (owner_notice sends and retries it)."""
    y, mo = int(month[:4]), int(month[5:7])
    try:
        d = dt.date(y + (mo == 12), mo % 12 + 1, int(setting(con, "bws.second_late_day") or 6))
    except ValueError:
        return
    n = now_s()
    if today() < d or today() > d + timedelta(days=20) or (TODAY is None and n[11:16] < "08:30"):
        return
    try:
        if con.execute("SELECT 1 FROM owner_notice WHERE key=?", ("bws_second:" + month,)).fetchone():
            return
        mon = month_en(month).split()[0]
        body = "Reception has not finished the first list." if w.get("first") else (
            "Pending: " + ", ".join(waits_text(w, month)) + "." + "".join("\n" + _bill_word(x) for x in w["scans"][:5]))
        con.execute("INSERT OR IGNORE INTO owner_notice (key, kind, title, body, made_at) VALUES (?,?,?,?,?)",
                    ("bws_second:" + month, "bws_second", "%s's second bill list is not ready" % mon, body, n.replace("T", " ")))
    except sqlite3.Error as e:                                     # his page says it as well
        print("purchase_statement: the owner's notice: %s" % str(e)[:160], file=sys.stderr)


def _recheck(con, month, mr, rows):
    """A new version after reception finished (or after the list already went back to it for a change): the bills it did not see -- new,
    changed, or gone from Marg -- that no mark explains go back to reception: its 'done' and Darpan's are cleared and the bills named.
    The comparison is with the version reception last finished on (rec_ver)."""
    _v, _m, seen = version_rows(con, month, mr.get("rec_ver")) if mr.get("rec_ver") else version_rows(con, month)
    old = {int(r["id"]): r for r in seen}
    now_ids = {int(r["id"]) for r in rows}
    ms = marks(con, month)
    marked_ids = {int(m["bill_id"]) for m in ms if m.get("bill_id") is not None}
    try:
        seen_scans = json.loads(mr.get("rec_scans_json") or "[]")
    except (TypeError, ValueError):
        seen_scans = []
    out, carried, used = [], [], set()
    for r in rows:
        o = old.get(int(r["id"]))
        if o is not None and all(o.get(x) == r.get(x) for x in ("date", "bill_no", "supplier")) and \
                abs(int(o.get("amount_p") or 0) - int(r.get("amount_p") or 0)) <= NOISE_P:
            continue
        if int(r["id"]) in marked_ids or any(_explains(m, r) for m in ms):
            continue
        if o is None and _carried(con, r, seen_scans, used):           # S1009: a scan reception checked, now in Marg with the same figure
            carried.append(int(r["id"]))
            continue
        out.append(int(r["id"]))
    if carried:
        _audit(con, "server", "bws_carried", month, dict(ids=carried, kit=KIT_S1009))
    gone = [o for i, o in old.items() if i not in now_ids and i not in marked_ids]
    try:
        prev = json.loads(mr.get("recheck_json") or "[]")
    except (TypeError, ValueError):
        prev = []
    out = sorted(set(out) | {int(x) for x in prev if isinstance(x, int) and x in now_ids})
    darpan = (mr.get("back_note") or "") if mr.get("back_by") not in (None, "", "server") else ""
    if not out and not gone:
        if mr.get("back_by") == "server":                        # it went back for a change that is no longer there
            con.execute("UPDATE bws_month SET back_note=?, recheck_json='[]' WHERE month=?",
                        ("लिस्ट फिर बदली — अब कोई बिल अलग नहीं; 'मिलान पूरा' दबाइए", month))
        return
    bits = []
    if out:
        bits.append("नई लिस्ट में %d बिल नए या बदले हैं — उन्हें कागज़ से मिलाइए" % len(out))
    if gone:
        bits.append("Marg से हटे (कागज़ हो तो 'फ़ाइल में है, लिस्ट में नहीं' में लिखें): " +
                    ", ".join("%s %s" % (g.get("supplier") or "", g.get("bill_no") or "") for g in gone[:8]) + (" …" if len(gone) > 8 else ""))
    note = ("Darpan जी: %s · " % darpan if darpan else "") + " · ".join(bits) + " — फिर 'मिलान पूरा' दबाइए"
    con.execute("UPDATE bws_month SET rec_done_by=NULL, rec_done_at=NULL, darpan_ok_by=NULL, darpan_ok_at=NULL, back_note=?, back_by='server', "
                "back_at=?, recheck_json=? WHERE month=?", (note[:600], now_s(), json.dumps(out), month))
    _audit(con, "server", "bws_recheck", month, dict(ids=out, gone=[int(g["id"]) for g in gone], kit=KIT))


def settle(con, month):
    """Keeps the month in step: a new version when the bills changed, a Marg correction closed by an export after it, step 1's stamp.
    Writes only bws_* rows and commits them. Nothing is written -- the stored state is read as it stands -- for a FINAL month (nothing
    changes in it), or on a connection that comes with its own transaction open (a caller mid-write, e.g. the lock gate inside a
    finalise: it is never committed for it). A failure rolls back what this call wrote and is raised. -> the month row."""
    mr = _one(con, "SELECT * FROM bws_month WHERE month=?", (month,))
    if con.in_transaction or is_final(con, month):
        return mr or dict(month=month)
    pair = two(con, month)
    scans = pending_scans(con, month) if pair and month < today().isoformat()[:7] and mr and mr.get("first_at") else []   # read before any write
    try:
        if mr is None:
            con.execute("INSERT OR IGNORE INTO bws_month (month) VALUES (?)", (month,))
            mr = _one(con, "SELECT * FROM bws_month WHERE month=?", (month,))
        if pair and mr.get("rec_done_at") and not mr.get("first_at"):      # she had finished the one list before this month got two: that was the first
            con.execute("UPDATE bws_month SET first_ver=COALESCE(rec_ver, 1), first_by=rec_done_by, first_at=rec_done_at, rec_done_by=NULL, rec_done_at=NULL, "
                        "rec_ver=NULL, darpan_ok_by=NULL, darpan_ok_at=NULL, back_by=NULL, back_note=NULL, recheck_json=NULL WHERE month=?", (month,))
            _audit(con, "server", "bws_first_list", month, dict(was="the one list", kit=KIT_S1789))
            mr = _one(con, "SELECT * FROM bws_month WHERE month=?", (month,))
        exp = month_export(con, month)
        if month < today().isoformat()[:7]:                       # S1009: from the 1st, whatever Marg's month-end report has done
            rows = list_rows(con, month, mr, marks(con, month))
            sig = _sig(rows)
            last = _one(con, "SELECT ver, sig FROM bws_version WHERE month=? ORDER BY ver DESC LIMIT 1", (month,))
            if not last or last["sig"] != sig:
                ver = (int(last["ver"]) + 1) if last else 1
                cur = con.execute("INSERT OR IGNORE INTO bws_version (month, ver, made_at, export_md5, n_rows, sig, rows_json) "
                                  "VALUES (?,?,?,?,?,?,?)", (month, ver, now_s(), exp["md5"] if exp else None, len(rows), sig,
                                                             json.dumps(rows, ensure_ascii=False)))
                if cur.rowcount:
                    _audit(con, "server", "bws_version", month, dict(ver=ver, n=len(rows), export=(exp["md5"][:8] if exp else ""), kit=KIT_S1009))
                    if mr.get("rec_ver") and not pair:
                        _recheck(con, month, mr, rows)
            if not mr.get("ready_at"):
                con.execute("UPDATE bws_month SET ready_at=? WHERE month=? AND ready_at IS NULL", (now_s(), month))
            if exp and mr.get("proved_md5") != exp["md5"]:         # Marg's month-end report: the list now as Marg has it (a new version above if it differed)
                con.execute("UPDATE bws_month SET proved_at=?, proved_md5=? WHERE month=?", (now_s(), exp["md5"], month))
                _audit(con, "server", "bws_proved", month, dict(export=exp["md5"][:8], taken=_taken_day(exp), kit=KIT_S1009))
        newest = newest_billwise_at(con)
        for m in marks(con, month, open_only=True):
            if m["kind"] == "no_paper" or not newest or (str(newest) <= str(m["at"]) and not pair):   # S1789: the first list may be older than Marg
                continue
            if _proved(con, m):
                con.execute("UPDATE bws_mark SET state='closed', closed_how='export', closed_by='server', closed_at=?, closed_export=? "
                            "WHERE id=? AND state='open'", (now_s(), newest, m["id"]))
                _audit(con, "server", "bws_proved", m["id"], dict(kind=m["kind"], export=newest, kit=KIT))
        mr = _one(con, "SELECT * FROM bws_month WHERE month=?", (month,))
        if pair and month < today().isoformat()[:7]:
            last = _one(con, "SELECT ver FROM bws_version WHERE month=? ORDER BY ver DESC LIMIT 1", (month,))
            _lists(con, month, mr, exp, rows, int(last["ver"]))
            mr = _one(con, "SELECT * FROM bws_month WHERE month=?", (month,))
        n_open = con.execute("SELECT COUNT(*) FROM bws_mark WHERE month=? AND state='open'", (month,)).fetchone()[0]
        done = bool(mr.get("ready_at") and mr.get("rec_done_at") and mr.get("darpan_ok_at") and n_open == 0 and exp is not None and mr.get("proved_md5") == exp["md5"])
        if done and pair and (scans or (scans is None and not mr.get("step1_done_at"))):       # a bill of the month is still to be entered
            done = False
        if done and not mr.get("step1_done_at"):
            con.execute("UPDATE bws_month SET step1_done_at=? WHERE month=?", (now_s(), month))
            _audit(con, "server", "bws_step1_done", month, dict(kit=KIT))
        elif not done and mr.get("step1_done_at"):
            con.execute("UPDATE bws_month SET step1_done_at=NULL WHERE month=?", (month,))
            _audit(con, "server", "bws_step1_reopened", month, dict(kit=KIT))
        if con.in_transaction:
            con.commit()
    except Exception:
        if con.in_transaction:
            con.rollback()
        raise
    try:
        _s1045_extras(con, month)
    except Exception as e:                                    # noqa: BLE001 -- the month as it was
        if con.in_transaction:
            con.rollback()
        print("purchase_statement S1045: %r" % (e,), file=sys.stderr)
    return _one(con, "SELECT * FROM bws_month WHERE month=?", (month,))


# ------------------------------------------------------------------ the one reading
def summary(con, month):
    """READ (after settle): the facts every screen draws from. Inside ONE web request a repeated read shares one result (flask.g, keyed
    by the connection, the month and its change count)."""
    memo = None
    try:
        from flask import g, has_request_context              # noqa: PLC0415
        if has_request_context():
            memo = g.__dict__.setdefault("_s1007_memo", {})
    except Exception:                                         # noqa: BLE001
        memo = None
    if memo is not None:
        key = (id(con), month, con.total_changes, con.in_transaction)
        if key in memo:
            return memo[key]
    out = _summary(con, month)
    if memo is not None:
        memo[(id(con), month, con.total_changes, con.in_transaction)] = out
    return out


def _summary(con, month):
    ensure(con)
    mr = settle(con, month)
    ver, made, rows = version_rows(con, month)
    exp = month_export(con, month)
    ms = marks(con, month)
    by_bill = {}
    for m in ms:
        if m.get("bill_id") is not None:
            by_bill.setdefault(int(m["bill_id"]), []).append(m)
    n_open = sum(1 for m in ms if m["state"] == "open")
    wh = {}
    for m in ms:
        if m["state"] == "open":
            wh[m["whose"]] = wh.get(m["whose"], 0) + 1
    if ver is None:                                           # read only (a caller's transaction): the bills as held now, no version yet
        rows = current_rows(con, month)
    proved = bool(exp is not None and mr.get("proved_md5") == exp["md5"]) or is_final(con, month)
    pair, lst, flags, left_out, later, w = two(con, month), 0, {}, [], [], None
    stage = ("not_ready" if ver is None else "reception" if not mr.get("rec_done_at") else
             "darpan" if not mr.get("darpan_ok_at") else "marks" if n_open else "proof" if not proved else "done")
    if pair and ver is not None:
        lst = 2 if mr.get("second_at") else 1
        base = _base(con, month, mr)
        if lst == 1:                                          # the first list stands as it was made; what came since waits for the second
            fv = mr.get("first_ver") or con.execute("SELECT MIN(ver) FROM bws_version WHERE month=?", (month,)).fetchone()[0]
            newest = rows
            ver, made, rows = version_rows(con, month, fv)
            new = compare(rows, newest, ms)[0]
            later = [r for r in newest if new.get(int(r["id"]), ("",))[0] == "new"]
            if mr.get("first_at") and not is_final(con, month):
                stage, w = "amir", waits(con, month, exp, ms)
        else:
            flags = compare(base, rows, ms)[0]
            if stage == "done" and not mr.get("step1_done_at") and not is_final(con, month):
                stage, w = "late", waits(con, month, exp, ms)
        if base:
            live = {int(r["id"]) for r in current_rows(con, month)}
            left_out = [r for r in rows if int(r["id"]) not in live and int(r["id"]) in {int(b["id"]) for b in base}] if lst == 2 else []
    return dict(month=month, mrow=mr, ver=ver, made_at=made, rows=rows, export=exp, marks=ms, by_bill=by_bill, n_open=n_open, whose=wh,
                stage=stage, proved=proved, proved_at=mr.get("proved_at") or "", n_bills=sum(1 for r in rows if r["amount_p"] >= 0), n_returns=sum(1 for r in rows if r["amount_p"] < 0),
                versions=versions(con, month), list=lst, flags=flags, left_out=left_out, later=later, waits=w)

def gate_reason(con, month):
    """'' when the lock may go on (as far as step 1 is concerned), else one English line. A FINAL month is never asked (the caller)."""
    if not is_on(con) or setting(con, "bws.gate") == "0" or month < setting(con, "bws.from_month"):
        return ""
    if month >= today().isoformat()[:7]:
        return "the staff paper check of %s (step 1) starts once the month has ended" % month_en(month)
    s = summary(con, month)
    head = "the staff paper check of %s (step 1) is not complete: " % month_en(month)
    if s["stage"] == "not_ready":
        return head + "the list has not been made yet (it is made when the statement is first opened after the month ends)"
    if s["stage"] == "amir":
        return head + "the first list is checked; the second list waits for Amir (%s)" % ", ".join(waits_text(s["waits"], month))
    if s["stage"] == "late":
        return head + "a bill of the month came after the second list and is still to be entered in Marg (%s)" % ", ".join(waits_text(s["waits"], month))
    if s["stage"] == "reception" and s["list"] == 2 and s["mrow"].get("back_by") == "server":
        return head + "the second list is with reception -- %d new or corrected bill%s to verify" % (len(s["flags"]), "" if len(s["flags"]) == 1 else "s")
    if s["stage"] == "reception":
        if s["mrow"].get("back_by") == "server":
            try:
                n = len(json.loads(s["mrow"].get("recheck_json") or "[]"))
            except (TypeError, ValueError):
                n = 0
            return head + "Marg's list changed after reception finished -- %s to match again (reception)" % (
                "%d bill%s" % (n, "" if n == 1 else "s") if n else "bills gone from Marg")
        return head + "reception has not finished matching the bills with the paper"
    if s["stage"] == "darpan":
        return head + "Darpan has not seen reception's check yet"
    if s["stage"] == "marks":
        bits = []
        for k, lab in (("amir", "with Amir"), ("reception", "with reception"), ("owner", "with you")):
            if s["whose"].get(k):
                bits.append("%d %s" % (s["whose"][k], lab))
        return head + "%d mark%s open (%s)" % (s["n_open"], "" if s["n_open"] == 1 else "s", ", ".join(bits))
    if s["stage"] == "proof":
        return head + "Marg's month-end bill-wise report has not reached the server yet to prove the list (Amir)"
    return ""


# ------------------------------------------------------------------ the doors' one writer
def _role(con, kind, login):
    login = (login or "").lower()
    if kind == "owner":
        return "owner"
    if login in logins(con, "bws.darpan_logins"):
        return "darpan"
    if login in logins(con, "bws.reception_logins"):
        return "reception"
    return "viewer"


def _bill_of(rows, bill_id):
    for r in rows:
        if int(r["id"]) == int(bill_id):
            return r
    return None


def act(con, role, who, b):
    """One tap -> (ok, message, http code). role: reception . darpan . amir . owner. Every write audited and committed."""
    if con.in_transaction:
        return False, ("Please try again." if role == "owner" else "दोबारा दबाइए।"), 409
    ensure(con)
    if not is_on(con):
        return False, "यह अभी बंद है।", 409
    month = str(b.get("month") or "")
    if not re.match(r"^\d{4}-\d\d$", month) or month not in checked_months(con):
        return False, "यह महीना नहीं मिला।", 400
    if is_final(con, month):
        return False, "This month is finalised -- nothing changes in it." if role == "owner" else "यह महीना बंद हो चुका है।", 409
    s = summary(con, month)
    mr, a = s["mrow"], str(b.get("action") or "")
    now = now_s()

    def _m(mid):
        try:
            mid = int(mid)
        except (TypeError, ValueError):
            return None
        return next((x for x in s["marks"] if int(x["id"]) == mid), None)

    if role == "reception":
        if s["stage"] == "not_ready":
            return False, "लिस्ट अभी तैयार नहीं है।", 409
        if s["stage"] == "amir" and a not in ("found",):
            return False, "पहली लिस्ट मिल चुकी है — दूसरी लिस्ट Amir जी के काम के बाद यहीं आएगी।", 409
        if mr.get("rec_done_at") and a not in ("found",):
            return False, "मिलान पूरा हो चुका है — Darpan जी लौटाएँ तो ही बदलेगा।", 409
        if a == "mark":
            r = _bill_of(s["rows"], b.get("bill_id") or 0)
            k = str(b.get("kind") or "")
            if r is None:
                return False, "यह बिल लिस्ट में नहीं है।", 400
            if k not in KINDS or k == "extra":
                return False, "क्या अलग है — चुनिए।", 400
            if any(x["state"] == "open" for x in s["by_bill"].get(int(r["id"]), [])):
                return False, "इस बिल पर पहले से लिखा है — नीचे 'बदलें' दबाइए।", 409
            paper, err = _paper_value(k, b.get("value"))
            if err:
                return False, err, 400
            if _same_as_list(k, paper, r):
                return False, "कागज़ पर भी यही लिखा है? तो यह बिल मिला हुआ है — कुछ न लिखें।", 400
            cur = con.execute("INSERT INTO bws_mark (month, bill_id, kind, paper, list_json, by, at) VALUES (?,?,?,?,?,?,?)",
                              (month, int(r["id"]), k, paper, json.dumps(r, ensure_ascii=False), who, now))
            _audit(con, who, "bws_mark", cur.lastrowid, dict(kind=k, paper=paper, bill=r, kit=KIT))
            con.commit()
            return True, "सेव हो गया।", 200
        if a == "extra":
            sup = re.sub(r"\s+", " ", str(b.get("supplier") or "")).strip()[:60]
            bn = re.sub(r"\s+", "", str(b.get("bill_no") or "")).strip()[:24]
            if not sup or not bn:
                return False, "डीलर और बिल नंबर लिखिए।", 400
            d = parse_date(b.get("date")) if str(b.get("date") or "").strip() else ""
            if d is None:
                return False, "तारीख़ ऐसे लिखिए: 15-11-2026", 400
            amt = parse_amount_p(b.get("amount")) if str(b.get("amount") or "").strip() else None
            if str(b.get("amount") or "").strip() and amt is None:
                return False, "रकम सिर्फ़ अंकों में लिखिए।", 400
            if not d and amt is None:
                return False, "तारीख़ या रकम — कम से कम एक लिखिए।", 400
            E = dict(supplier=sup, bill_no=bn, date=d or "", amount_p=amt, ver=s["ver"], known_ids=[int(x["id"]) for x in s["rows"]])
            cur = con.execute("INSERT INTO bws_mark (month, bill_id, kind, extra_json, by, at) VALUES (?,?,?,?,?,?)",
                              (month, None, "extra", json.dumps(E, ensure_ascii=False), who, now))
            _audit(con, who, "bws_extra", cur.lastrowid, dict(extra=E, kit=KIT))
            con.commit()
            return True, "सेव हो गया।", 200
        m = _m(b.get("mark_id"))
        if a in ("change", "cancel", "found") and (m is None or m["state"] != "open"):
            return False, "यह लिखा हुआ नहीं मिला।", 404
        if a == "cancel":
            con.execute("UPDATE bws_mark SET state='cancelled', closed_how='cancelled', closed_by=?, closed_at=? WHERE id=?", (who, now, m["id"]))
            _audit(con, who, "bws_cancel", m["id"], dict(kit=KIT))
            con.commit()
            return True, "हटा दिया।", 200
        if a == "change":
            k = str(b.get("kind") or "")
            if k not in KINDS or k == "extra" or m["kind"] == "extra":
                return False, "क्या अलग है — चुनिए।", 400
            paper, err = _paper_value(k, b.get("value"))
            if err:
                return False, err, 400
            if _same_as_list(k, paper, m.get("list") or {}):
                return False, "कागज़ पर भी यही लिखा है? तो यह बिल मिला हुआ है — इसे हटाइए।", 400
            con.execute("UPDATE bws_mark SET kind=?, paper=?, at=?, amir_said=NULL, amir_by=NULL, amir_at=NULL WHERE id=?", (k, paper, now, m["id"]))
            _audit(con, who, "bws_change", m["id"], dict(kind=k, paper=paper, kit=KIT))
            con.commit()
            return True, "बदल दिया।", 200
        if a == "found":
            if m["kind"] != "no_paper":
                return False, "यह कागज़ वाला नहीं है।", 400
            con.execute("UPDATE bws_mark SET state='closed', closed_how='found', closed_by=?, closed_at=? WHERE id=?", (who, now, m["id"]))
            _audit(con, who, "bws_found", m["id"], dict(kit=KIT))
            con.commit()
            return True, "मिल गया — ठीक है।", 200
        if a == "finalise":
            if str(b.get("ver") or "") != str(s["ver"] or ""):
                return False, "लिस्ट बदल गई है (Version %s) — नई लिस्ट देखकर फिर दबाइए।" % s["ver"], 409
            sc = unentered_scans(con, month)                       # S1009: the scans in front of reception now (read only)
            if con.in_transaction:                                # the scan read never writes for this tap
                con.rollback()
            if s["list"] == 1:                                     # S1789: the first list -- on to Amir's work, not to Darpan
                con.execute("UPDATE bws_month SET first_ver=?, first_by=?, first_at=?, back_note=NULL, back_by=NULL, "
                            "rec_scans_json=COALESCE(?, rec_scans_json) WHERE month=? AND first_at IS NULL",
                            (s["ver"], who, now, json.dumps(sc, ensure_ascii=False) if sc is not None else None, month))
                _audit(con, who, "bws_first_list", month, dict(ver=s["ver"], marks=len(s["marks"]), kit=KIT_S1789))
                con.commit()
                _SCANS.pop(month, None)
                settle(con, month)
                return True, "पहली लिस्ट मिल गई ✓ — Amir जी के काम के बाद दूसरी लिस्ट यहीं आएगी।", 200
            con.execute("UPDATE bws_month SET rec_done_by=?, rec_done_at=?, back_note=NULL, rec_ver=?, recheck_json=NULL, "
                        "rec_scans_json=COALESCE(?, rec_scans_json) WHERE month=?",
                        (who, now, s["ver"], json.dumps(sc, ensure_ascii=False) if sc is not None else None, month))
            _audit(con, who, "bws_finalise", month, dict(ver=s["ver"], marks=len(s["marks"]), kit=KIT))
            con.commit()
            settle(con, month)
            return True, "मिलान पूरा — Darpan जी को दिख रहा है।", 200
        return False, "यह काम नहीं पहचाना।", 400

    if role == "darpan":
        if not mr.get("rec_done_at"):
            return False, "Reception ने अभी मिलान पूरा नहीं किया।", 409
        if a == "ok":
            if mr.get("darpan_ok_at"):
                return True, "पहले ही देख लिया।", 200
            con.execute("UPDATE bws_month SET darpan_ok_by=?, darpan_ok_at=? WHERE month=?", (who, now, month))
            _audit(con, who, "bws_darpan_ok", month, dict(kit=KIT))
            con.commit()
            settle(con, month)
            return True, "देख लिया ✓", 200
        if a == "back":
            note = re.sub(r"\s+", " ", str(b.get("note") or "")).strip()[:300]
            if not note:
                return False, "क्या दोबारा देखना है — लिखिए।", 400
            con.execute("UPDATE bws_month SET rec_done_by=NULL, rec_done_at=NULL, darpan_ok_by=NULL, darpan_ok_at=NULL, back_note=?, back_by=?, "
                        "back_at=? WHERE month=?", (note, who, now, month))
            _audit(con, who, "bws_back", month, dict(note=note, kit=KIT))
            con.commit()
            settle(con, month)
            return True, "Reception को लौटा दिया।", 200
        return False, "यह काम नहीं पहचाना।", 400

    if role == "owner" and a == "drop_left_out":                  # S1789: a checked bill Marg's report leaves out (mark_id carries the bill's id)
        r = next((x for x in s["left_out"] if str(x["id"]) == str(b.get("mark_id"))), None)
        if r is None:
            return False, "Not found.", 404
        con.execute("UPDATE bws_month SET dropped_json=? WHERE month=?", (json.dumps(sorted({*map(_int, _jl(mr.get("dropped_json"))), int(r["id"])})), month))
        _audit(con, who, "bws_owner_drop", r["id"], dict(bill=r, kit=KIT_S1789))
        con.commit()
        settle(con, month)
        return True, "Removed from the list.", 200
    m = _m(b.get("mark_id"))
    if m is None:
        return False, "Not found." if role == "owner" else "Yeh line nahi mili.", 404
    if role == "amir":
        if m["state"] != "open" or m["kind"] == "no_paper":
            return False, "Yeh line ab khuli nahi hai.", 409
        if a == "marg_right":
            con.execute("UPDATE bws_mark SET amir_said='marg_right', amir_by=?, amir_at=? WHERE id=?", (who, now, m["id"]))
        elif a == "undo":
            con.execute("UPDATE bws_mark SET amir_said=NULL, amir_by=NULL, amir_at=NULL WHERE id=?", (m["id"],))
        else:
            return False, "Yeh kaam nahi pehchana.", 400
        _audit(con, who, "bws_amir_" + a, m["id"], dict(kit=KIT))
        con.commit()
        return True, "Theek hai.", 200
    if role == "owner":
        if a in ("accept", "carry"):
            if m["state"] != "open":
                return False, "This mark is already closed.", 409
            con.execute("UPDATE bws_mark SET state='closed', closed_how=?, closed_by=?, closed_at=?, owner_said=?, owner_by=?, owner_at=? WHERE id=?",
                        (a, who, now, a, who, now, m["id"]))
        elif a == "ask_dealer":
            if m["state"] != "open":
                return False, "This mark is already closed.", 409
            con.execute("UPDATE bws_mark SET owner_said='ask_dealer', owner_by=?, owner_at=? WHERE id=?", (who, now, m["id"]))
        elif a == "reopen":
            if m["state"] != "closed" or m.get("closed_how") not in ("accept", "carry"):
                return False, "Only your own Accept or Carry can be undone.", 409
            con.execute("UPDATE bws_mark SET state='open', closed_how=NULL, closed_by=NULL, closed_at=NULL, owner_said=NULL, owner_by=NULL, "
                        "owner_at=NULL WHERE id=?", (m["id"],))
        else:
            return False, "Not an action.", 400
        _audit(con, who, "bws_owner_" + a, m["id"], dict(kit=KIT))
        con.commit()
        settle(con, month)
        return True, {"accept": "Accepted.", "carry": "Carried to next month.", "ask_dealer": "Marked: ask the dealer.",
                      "reopen": "Open again."}[a], 200
    return False, "Not permitted.", 403


def _same_as_list(kind, paper, r):
    if kind == "amount":
        return abs(int(paper or 0) - abs(int(r.get("amount_p") or 0))) <= NOISE_P
    if kind == "bill_no":
        return billno(paper) == billno(r.get("bill_no"))
    if kind == "date":
        return str(paper or "") == str(r.get("date") or "")[:10]
    if kind == "dealer":
        return _strict(paper) == _strict(r.get("supplier"))
    return False


def _paper_value(kind, v):
    """(stored paper value, error in Hindi)."""
    if kind == "amount":
        p = parse_amount_p(v)
        return (str(p), "") if p else (None, "कागज़ पर रकम अंकों में लिखिए।")
    if kind == "bill_no":
        s = re.sub(r"\s+", "", str(v or "")).strip()[:24]
        return (s, "") if s else (None, "कागज़ पर बिल नंबर लिखिए।")
    if kind == "date":
        d = parse_date(v)
        return (d, "") if d else (None, "कागज़ पर तारीख़ ऐसे लिखिए: 15-11-2026")
    if kind == "dealer":
        s = re.sub(r"\s+", " ", str(v or "")).strip()[:60]
        return (s, "") if s else (None, "कागज़ पर डीलर का नाम लिखिए।")
    return ("", "")


# ------------------------------------------------------------------ the payloads
def _mark_out(m, lang="hi"):
    L, E = m.get("list") or {}, m.get("extra") or {}
    k = m["kind"]
    if k == "amount":
        paper_s = rs(int(m["paper"] or 0))
    elif k == "date":
        paper_s = dmy(m.get("paper"))
    else:
        paper_s = str(m.get("paper") or "")
    if m["state"] == "open":
        st_hi = {"amir": "Amir जी के पास (Marg में ठीक होना है)", "reception": "Reception के पास (कागज़ ढूँढना है)",
                 "owner": "डॉक्टर साहब के पास"}[m["whose"]]
        st_en = {"amir": "with Amir: correct in Marg" + (" (you: ask the dealer)" if m.get("owner_said") == "ask_dealer" else ""),
                 "reception": "with reception: find or rescan the paper",
                 "owner": "with you: Amir says Marg is right" + (" · asked the dealer" if m.get("owner_said") == "ask_dealer" else "")}[m["whose"]]
    else:
        how = m.get("closed_how")
        st_hi = {"export": "Marg में ठीक हो गया ✓", "found": "कागज़ मिल गया ✓", "accept": "डॉक्टर साहब ने मान लिया ✓",
                 "carry": "अगले महीने में ✓"}.get(how, "बंद ✓")
        st_en = {"export": "proved by Marg's export of %s ✓" % dmy(m.get("closed_export")), "found": "paper found by reception ✓",
                 "accept": "accepted by you ✓", "carry": "carried to next month ✓"}.get(how, "closed ✓")
    return dict(id=int(m["id"]), kind=k, kind_hi=KIND_HI[k], kind_en=KIND_EN[k], bill_id=m.get("bill_id"),
                date=dmy(L.get("date") if k != "extra" else E.get("date")), bill_no=(L.get("bill_no") if k != "extra" else E.get("bill_no")) or "",
                supplier=(L.get("supplier") if k != "extra" else E.get("supplier")) or "",
                amount=rs(L.get("amount_p")) if k != "extra" else (rs(E.get("amount_p")) if E.get("amount_p") else ""),
                paper=paper_s, open=m["state"] == "open", whose=m["whose"], state_hi=st_hi, state_en=st_en, by=m.get("by") or "",
                at=str(m.get("at") or "")[:16].replace("T", " "), amir_said=m.get("amir_said") or "", owner_said=m.get("owner_said") or "",
                closed_how=m.get("closed_how") or "")


def was_word(r, o):
    """What a corrected bill said before, in the staff's words."""
    if not o:
        return ""
    bits = []
    if abs(int(o.get("amount_p") or 0) - int(r.get("amount_p") or 0)) > NOISE_P:
        bits.append("₹%s" % rs(o.get("amount_p")))
    if billno(o.get("bill_no")) != billno(r.get("bill_no")):
        bits.append("नं. %s" % o.get("bill_no"))
    if str(o.get("date") or "") != str(r.get("date") or ""):
        bits.append(dmy(o.get("date"))[:5])
    if o.get("supplier") != r.get("supplier"):
        bits.append(str(o.get("supplier") or ""))
    return ("पहले " + ", ".join(bits)) if bits else ""


LIST_HI = {1: "पहली लिस्ट", 2: "दूसरी लिस्ट"}


def payload(con, month, role, who=""):
    s = summary(con, month)
    mr = s["mrow"]
    scans = unentered_scans(con, month) if s["ver"] is not None else []
    rows = []
    try:
        again = set(json.loads(mr.get("recheck_json") or "[]"))
    except (TypeError, ValueError):
        again = set()
    if s["list"]:
        again = set(s["flags"]) if s["list"] == 2 and not mr.get("rec_done_at") else set()
    for r in s["rows"]:
        fl = s["flags"].get(int(r["id"])) or ("", None)
        mk = [x for x in s["by_bill"].get(int(r["id"]), []) if x["state"] == "open"] or s["by_bill"].get(int(r["id"]), [])[-1:]
        rows.append(dict(id=r["id"], date=dmy(r["date"]), bill_no=r["bill_no"], supplier=r["supplier"], amount=rs(r["amount_p"]),
                         ret=r["amount_p"] < 0, mark=(_mark_out(mk[0])["kind_hi"] if mk else ""), mark_open=bool(mk and mk[0]["state"] == "open"),
                         mark_id=(int(mk[0]["id"]) if mk else None), again=int(r["id"]) in again, tag=({"new": "नया", "fixed": "सुधरा"}.get(fl[0], "") if int(r["id"]) in again else ""),
                         was=(was_word(r, fl[1]) if int(r["id"]) in again else "")))
    return dict(ok=True, kit=KIT, version=VERSION, month=month, month_hi=month_hi(month), month_en=month_en(month), role=role, who=who,
                stage=s["stage"], ver=s["ver"], made_at=dmy(s["made_at"]) + (" " + str(s["made_at"])[11:16] if s["made_at"] else ""),
                n_bills=s["n_bills"], n_returns=s["n_returns"], rows=rows, scans=scans, scans_ok=scans is not None,
                marks=[_mark_out(m) for m in s["marks"]], n_open=s["n_open"], whose=s["whose"],
                rec_done=bool(mr.get("rec_done_at")), rec_done_by=mr.get("rec_done_by") or "",
                rec_done_at=str(mr.get("rec_done_at") or "")[:16].replace("T", " "),
                darpan_ok=bool(mr.get("darpan_ok_at")), darpan_ok_by=mr.get("darpan_ok_by") or "",
                back_note=mr.get("back_note") or "", back_by=mr.get("back_by") or "",
                step1=bool(mr.get("step1_done_at")), months=checked_months(con), proved=s["proved"],
                proved_at=dmy(str(s["proved_at"])[:10]) if s["proved_at"] else "",
                final=is_final(con, month),
                can_mark=(role == "reception" and s["stage"] == "reception" and not is_final(con, month)),
                can_ok=(role == "darpan" and s["stage"] == "darpan" and not is_final(con, month)),
                list=s["list"], list_hi=(("फ़ाइनल लिस्ट" if s["stage"] == "done" else LIST_HI[s["list"]]) if s["list"] else ""),
                first_by=mr.get("first_by") or "", first_at=str(mr.get("first_at") or "")[:16].replace("T", " "),
                waits=waits_text(s["waits"], month, "hi") if s["waits"] else [],
                later=[dict(date=dmy(r["date"]), bill_no=r["bill_no"], supplier=r["supplier"], amount=rs(r["amount_p"])) for r in s["later"]],
                print_url="/finance/porders/bws/print?month=%s" % month)


def staff_banner(con, login):
    """One Hindi line for the porders page, or ''."""
    if not is_on(con):
        return ""
    login = (login or "").lower()
    r = "darpan" if login in logins(con, "bws.darpan_logins") else "reception" if login in logins(con, "bws.reception_logins") else ""
    if not r:
        return ""
    for m in checked_months(con):
        s = summary(con, m)
        if r == "reception" and s["stage"] == "reception":
            t = ("%s की %s — %d बिल कागज़ से मिलाइए" % (month_hi(m), LIST_HI[s["list"]], len(s["flags"]) if s["list"] == 2 and s["mrow"].get("back_by") == "server"
                                                        else len(s["rows"]))) if s["list"] else "%s के बिल — कागज़ से मिलान करना है%s" % (month_hi(m), (" (लिस्ट बदली)" if s["mrow"].get("back_by") == "server" else " (Darpan जी ने लौटाया)") if s["mrow"].get("back_note") else "")
        elif r == "darpan" and s["stage"] == "darpan":
            t = "%s के बिल — Reception का मिलान देखना है" % month_hi(m)
        else:
            continue
        return ('<a href="/finance/porders/bws?month=%s" style="display:block;margin:10px auto;max-width:1080px;background:#0F5F5F;color:#fff;'
                'text-decoration:none;border-radius:12px;padding:14px 16px;font-weight:700;font-size:16px">%s ›</a>' % (m, esc(t)))
    return ""


# ------------------------------------------------------------------ Amir's card (Hinglish, as his card is written)
def amir_lines(con):
    """The open marks that are Amir's (or answered by him, waiting on the owner), oldest first, for his Marg sudhar card."""
    if not is_on(con):
        return []
    ensure(con)
    out = []
    for m in checked_months(con):
        if is_final(con, m):
            continue
        settle(con, m)
        for x in marks(con, m, open_only=True):
            if x["kind"] == "no_paper":
                continue
            out.append(dict(_mark_out(x), month=m))
    return export_asks(con) + out


def export_asks(con):
    """S1009: from bws.export_ask_day of the next month, one line per ended month not yet proved by Marg's month-end bill-wise report."""
    try:
        day = int(setting(con, "bws.export_ask_day") or 3)
    except (TypeError, ValueError):
        day = 3
    t = today()
    out = []
    for m in checked_months(con):
        y, mo = t.year, t.month
        prev = "%04d-%02d" % (y - (mo == 1), 12 if mo == 1 else mo - 1)
        if is_final(con, m) or t.isoformat()[:7] <= m or (m == prev and t.day < day):
            continue
        if month_export(con, m) is not None:
            continue
        # amir_said 'marg_right' only so his day's tick never waits on a report (amir_day counts a line as his unless it says so)
        out.append(dict(id=0, kind="export_ask", month=m, month_en=month_en(m), last=dmy(last_day(m)), amir_said="marg_right", supplier="", bill_no="",
                        date="", amount="", paper=""))
    return out


# ------------------------------------------------------------------ the owner's step-1 card (English, on his purchase check)
OWNER_CSS = ("<style>#bws1{background:#fff;border:2px solid #0F5F5F;border-radius:12px;padding:14px 16px;margin:12px 0}"
             "#bws1 h2{margin:0 0 6px;font-size:18px}#bws1 .st{font-weight:700}#bws1 .open{color:#B4561B}#bws1 .ok{color:#0F5F5F}"
             "#bws1 table{border-collapse:collapse;width:100%;font-size:14px;margin-top:8px}#bws1 td,#bws1 th{padding:7px 8px;"
             "border-bottom:1px solid #E3E6EA;text-align:left;vertical-align:top}#bws1 th{font-size:12px;color:#4A5057}"
             "#bws1 button{min-height:36px;padding:0 10px;border:1px solid #0F5F5F;background:#fff;color:#0F5F5F;border-radius:8px;"
             "margin:2px 4px 2px 0;cursor:pointer;font:inherit}#bws1 button.armed{background:#0F5F5F;color:#fff}#bws1 a.p{display:inline-block;"
             "border:1px solid #0F5F5F;border-radius:8px;padding:6px 12px;color:#0F5F5F;text-decoration:none;margin:6px 6px 0 0}</style>")
OWNER_JS = ("<script>(function(){var c=document.getElementById('bws1');if(!c)return;var armed=null;c.addEventListener('click',function(e){"
            "var b=e.target.closest('button[data-a]');if(!b)return;if(armed!==b){if(armed){armed.classList.remove('armed');armed.textContent="
            "armed.dataset.l;}armed=b;b.dataset.l=b.textContent;b.classList.add('armed');b.textContent='Tap again: '+b.dataset.l;return;}"
            "b.disabled=true;fetch('/finance/purchase/api/bws/act',{method:'POST',headers:{'Content-Type':'application/json'},credentials:"
            "'same-origin',body:JSON.stringify({month:c.dataset.m,mark_id:+b.dataset.id,action:b.dataset.a})}).then(function(r){return r.json()})"
            ".then(function(j){var s=document.getElementById('bws1msg');s.textContent=j.message||'';if(j.ok)location.reload();else b.disabled=false;})"
            ".catch(function(){b.disabled=false;});});})();</script>")


def _cap(n):
    n = str(n or "").split(" (")[0].strip() or "reception"
    return n[:1].upper() + n[1:]


def owner_card(con, month):
    if not is_on(con) or month < setting(con, "bws.from_month"):
        return ""
    if month >= today().isoformat()[:7]:
        return ('<div id="bws1"><h2>Step 1 · Our entries vs the paper bills</h2><div class="muted">Reception checks %s against the paper bills '
                'from the 1st of next month; Marg\'s month-end bill-wise report, when it comes, proves the list. The lock waits for both.</div></div>%s'
                % (month_en(month), OWNER_CSS))
    s = summary(con, month)
    st = {"not_ready": ("open", "the list is made when this page is next opened"),
          "reception": ("open", "reception is matching the bills with the paper" + (
              (" — the list changed after reception finished: %d bill(s) to match again" % len(json.loads(s["mrow"].get("recheck_json") or "[]"))
               if s["mrow"].get("back_by") == "server" else " — sent back by Darpan: %s" % s["mrow"].get("back_note"))
              if s["mrow"].get("back_note") else "")),
          "amir": ("open", "first list checked by %s · waiting for Amir: %s" % (_cap(s["mrow"].get("first_by")),
                                                                               ", ".join(waits_text(s["waits"] or dict(scans=[], fixes=[], report=False, unread=False), month)) or "the second list is being made")),
          "late": ("open", "verified; a bill of the month came after the second list and waits for Amir: %s" % ", ".join(
              waits_text(s["waits"] or dict(scans=[], fixes=[], report=False, unread=False), month))),
          "darpan": ("open", "reception has finished (%s); Darpan to see it" % (s["mrow"].get("rec_done_by") or "")),
          "marks": ("open", "%d mark%s open" % (s["n_open"], "" if s["n_open"] == 1 else "s")),
          "proof": ("open", "reception and Darpan have finished; waiting for Marg's month-end bill-wise report to prove the list (Amir)"),
          "done": ("ok", "done ✓ — the final list is version %s" % s["ver"])}[s["stage"]]
    if s["list"] and s["stage"] == "done":
        st = ("ok", "FINAL ✓ — verified by %s, seen by %s" % (_cap(s["mrow"].get("rec_done_by")), _cap(s["mrow"].get("darpan_ok_by"))))
    elif s["list"] and s["stage"] == "reception":
        st = ("open", "first list: reception is matching the bills with the paper" if s["list"] == 1 else
              "second list: sent back by Darpan: %s" % s["mrow"].get("back_note") if s["mrow"].get("back_by") not in (None, "", "server") else
              "second list: %d new or corrected bill%s for reception to verify" % (len(s["flags"]), "" if len(s["flags"]) == 1 else "s"))
    final = is_final(con, month)
    rows = []
    for m in s["marks"]:
        o = _mark_out(m)
        btn = ""
        if final:
            pass
        elif o["open"]:
            btn = ('<button data-a="accept" data-id="%d">Accept</button>' % o["id"]) + (
                ('<button data-a="ask_dealer" data-id="%d">Ask dealer</button>' % o["id"]) if o["whose"] == "owner" and o["owner_said"] != "ask_dealer" else "") + (
                ('<button data-a="carry" data-id="%d">Carry</button>' % o["id"]) if o["whose"] == "owner" else "")
        elif o["closed_how"] in ("accept", "carry"):
            btn = '<button data-a="reopen" data-id="%d">Undo</button>' % o["id"]
        what = o["kind_en"] + ((": list %s · paper %s" % (o["amount"] if o["kind"] == "amount" else o["bill_no"] if o["kind"] == "bill_no" else
                                                        o["date"] if o["kind"] == "date" else o["supplier"], o["paper"])) if o["kind"] in
                               ("amount", "bill_no", "date", "dealer") else "")
        rows.append('<tr><td>%s%s · %s%s</td><td>%s</td><td class="%s">%s</td><td>%s</td></tr>'
                    % ("+ " if o["kind"] == "extra" else "", esc(o["supplier"]), esc(o["bill_no"]), (" · " + esc(o["date"])) if o["date"] else "",
                       esc(what), "open" if o["open"] else "ok", esc(o["state_en"]), btn))
    table = ('<table><thead><tr><th>Bill</th><th>What staff found</th><th>State</th><th></th></tr></thead><tbody>%s</tbody></table>'
             % "".join(rows)) if rows else ('<div class="muted">No mark%s.</div>' % (" yet" if s["stage"] in ("not_ready", "reception") else ""))
    if s["left_out"]:                                          # S1789: checked with the paper, yet not in Marg's newest report
        table += ('<div class="st open" style="margin-top:10px">Marg\'s newest report leaves out %d bill%s reception has already checked. '
                  '%s on the list; staff are not asked.</div><table><tbody>%s</tbody></table>'
                  % (len(s["left_out"]), "" if len(s["left_out"]) == 1 else "s", "It stays" if len(s["left_out"]) == 1 else "They stay",
                     "".join('<tr><td>%s</td><td>%s</td></tr>' % (esc(_bill_word(r)), "" if final else
                             '<button data-a="drop_left_out" data-id="%d">Remove from the list</button>' % int(r["id"])) for r in s["left_out"])))
    links = ""
    if s["ver"] is not None:
        links = ('<a class="p" href="/finance/porders/bws/print?month=%s" target="_blank">Print the %slist (version %s)</a>'
                 '<a class="p" href="/finance/porders/bws?month=%s">Open reception\'s screen</a>'
                 % (month, "final " if s["stage"] == "done" else "", s["ver"], month))
        if s["list"]:
            links = links.replace("Print the %slist (version %s)" % ("final " if s["stage"] == "done" else "", s["ver"]),
                                  "Print the %s list" % ("final" if s["stage"] == "done" else "first" if s["list"] == 1 else "second"))
    return ('<div id="bws1" data-m="%s"><h2>Step 1 · Our entries vs the paper bills (staff paper check)</h2>'
            '<div class="st %s">%s</div><div class="muted">%d bills%s on Marg\'s statement · reception marks only what differs · '
            'a Marg correction closes only when Marg\'s next bill-wise export shows the paper\'s figure · %s. The dealer summaries (step 2) and the lock follow.</div>'
            '%s%s<div id="bws1msg" class="muted"></div></div>%s%s'
            % (month, st[0], esc(st[1]), s["n_bills"], (" and %d return%s" % (s["n_returns"], "" if s["n_returns"] == 1 else "s")) if s["n_returns"] else "",
               ("proved by Marg's month-end report (%s)" % dmy(str(s["proved_at"])[:10])) if s["proved"] else
               "the first list is made on the 1st, the second by itself once Amir's work for the month is in" if s["list"] else
               "made from the 1st; Marg's month-end report, when it comes, proves it",
               table, links, OWNER_CSS, OWNER_JS))


# ------------------------------------------------------------------ the printed statement (A4)
def print_html(con, month, ver=None, role="viewer"):
    s = summary(con, month)
    if s["list"]:
        return print_two(con, month, s, ver)
    v, made, rows = version_rows(con, month, ver)
    if v is None:
        return ("<!doctype html><meta charset=utf-8><title>Bill-wise statement</title><body style='font-family:sans-serif;padding:30px'>"
                "%s के बिल की लिस्ट अभी नहीं बनी — महीना ख़त्म होने के बाद पेज खोलते ही बनेगी।</body>" % esc(month_hi(month)))
    final = s["stage"] == "done" and v == s["ver"]
    scans = unentered_scans(con, month) if v == s["ver"] else []
    open_by = {}
    for m in s["marks"]:
        if m.get("bill_id") is not None:
            open_by.setdefault(int(m["bill_id"]), m)
    body, cur = [], None
    for r in [x for x in rows if x["amount_p"] >= 0]:
        if r["date"] != cur:
            cur = r["date"]
            body.append('<tr class="d"><td colspan="5">%s</td></tr>' % esc(dmy(cur)))
        body.append('<tr><td class="b">☐</td><td>%s</td><td>%s</td><td class="r">%s</td><td></td></tr>'
                    % (esc(r["bill_no"]), esc(r["supplier"]), esc(rs(r["amount_p"]))))
    rets = [x for x in rows if x["amount_p"] < 0]
    if rets:
        body.append('<tr class="g"><td colspan="5">RETURN — minus (पर्चेज़ रिटर्न)</td></tr>')
        for r in rets:
            body.append('<tr><td class="b">☐</td><td>%s</td><td>%s · %s</td><td class="r">%s</td><td></td></tr>'
                        % (esc(r["bill_no"]), esc(r["supplier"]), esc(dmy(r["date"])), esc(rs(r["amount_p"]))))
    if scans:
        body.append('<tr class="g"><td colspan="5">स्कैन हुआ, Marg में अभी नहीं (Scanned, not yet entered in Marg)</td></tr>')
        for x in scans:
            body.append('<tr><td class="b">☐</td><td>%s</td><td>%s · scan %s · %s</td><td class="r">%s</td><td></td></tr>'
                        % (esc(x["bill_no"] or "—"), esc(x["vendor"] or "डीलर नहीं पढ़ा"), esc(x["stamp"]), esc(dmy(x["day"])),
                           esc(rs(x["amount_p"]) if x["amount_p"] else "—")))
    n = sum(1 for x in rows if x["amount_p"] >= 0)
    head_note = ("FINAL LIST — every mark closed (step 1 ✓)" if final else
                 "हर बिल को फ़ाइल के कागज़ से मिलाएँ — मिले तो ✓ । न मिले तो \"क्या अलग है\" में लिखें, और स्क्रीन पर खोजकर दर्ज करें । "
                 "फ़ाइल में कोई बिल जो इस लिस्ट में नहीं है — सबसे नीचे लिखें ।")
    css = ("@page{size:A4;margin:14mm 12mm}body{font-family:Inter,'Noto Sans Devanagari',Arial,sans-serif;color:#1F2328;font-size:12.5px;margin:0}"
           ".top{display:flex;justify-content:space-between;align-items:flex-end;border-bottom:2px solid #1F2328;padding-bottom:6px}"
           "h1{font-size:18px;margin:0}.note{background:#F1F3F5;border-radius:6px;padding:7px 9px;margin:8px 0}"
           "table{border-collapse:collapse;width:100%}td,th{padding:4px 7px;border-bottom:1px solid #DADDE1;text-align:left}"
           "th{font-size:11px;border-bottom:2px solid #1F2328}td.r,th.r{text-align:right}td.b{width:24px}tr.d td{font-weight:700;background:#F7F7F5}"
           "tr.g td{font-weight:700;background:#FFF4E5}thead{display:table-header-group}tr{page-break-inside:avoid}"
           ".ln{border-bottom:1px solid #9AA0A6;height:22px}.sig{display:flex;justify-content:space-between;margin-top:18px}"
           ".noprint{margin:10px 0}@media print{.noprint{display:none}}")
    extra_lines = "" if final else ('<div style="margin-top:10px;font-weight:700">फ़ाइल में है, लिस्ट में नहीं</div>'
                                    + '<div class="ln"></div>' * 4)
    return ("<!doctype html><html lang=hi><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            "<title>Bill-wise purchase statement %s v%s</title><style>%s</style></head><body>"
            "<div class=noprint><button onclick='window.print()' style='min-height:44px;padding:0 18px;font:inherit'>प्रिंट करें</button></div>"
            "<div class=top><div><h1>BILL WISE PURCHASE STATEMENT</h1><div>Sanjeevni · %s to %s</div></div>"
            "<div style='text-align:right'><b>Version %s%s</b><div>made %s · %d bills</div></div></div>"
            "<div class=note>%s</div>"
            "<table><thead><tr><th>✓</th><th style='width:90px'>BILL NO.</th><th>PARTY NAME</th><th class=r style='width:86px'>AMOUNT</th>"
            "<th style='width:170px'>क्या अलग है</th></tr></thead><tbody>%s</tbody></table>%s"
            "<div class=sig><div>जाँचा — Reception: ____________</div><div>देखा — Darpan: ____________</div></div></body></html>"
            % (esc(month), v, css, dmy(month + "-01"), dmy(last_day(month)), v, " · FINAL" if final else "",
               esc(dmy(made) + " " + str(made or "")[11:16]), n, esc(head_note), "".join(body), extra_lines))


def print_two(con, month, s, ver=None):
    """S1789: the first list, the second (every bill; those already checked ticked, the new and the corrected boxed with the word, so that a
    black-and-white print shows them too), the final one (every bill ticked, who checked it and when). An older version: as it was, no tick."""
    mr, lst, final = s["mrow"], s["list"], s["stage"] == "done"
    rows, made, old = s["rows"], s["made_at"], ver is not None and ver != s["ver"]
    if old:
        v, made, rows = version_rows(con, month, ver)
        if v is None:
            return "<!doctype html><meta charset=utf-8><body style='font-family:sans-serif;padding:30px'>यह लिस्ट नहीं मिली।</body>"
        lst = 2 if mr.get("second_ver") and v >= int(mr["second_ver"]) else 1
    flags = {} if old or mr.get("rec_done_at") else s["flags"]
    held = {} if old else {int(m["bill_id"]): m for m in s["marks"] if m["state"] == "open" and m.get("bill_id") is not None}
    tick = lst == 2 and not old
    body, cur, n_box = [], None, 0

    def line(r, who):
        k, was = flags.get(int(r["id"])) or ("", None)
        m = held.get(int(r["id"]))
        box = bool(k) or bool(m and tick)
        note = ('<b class="tag">%s</b> %s' % ({"new": "नया", "fixed": "सुधरा"}[k], esc(was_word(r, was)))) if k else (esc(KIND_HI[m["kind"]]) if m and tick else "")
        return box, '<tr%s><td class="b">%s</td><td>%s</td><td>%s</td><td class="r">%s</td><td>%s</td></tr>' % (
            ' class="hl"' if box else "", "✓" if tick and not box else "☐", esc(r["bill_no"]), who, esc(rs(r["amount_p"])), note)
    for r in [x for x in rows if x["amount_p"] >= 0]:
        if r["date"] != cur:
            cur = r["date"]
            body.append('<tr class="d"><td colspan="5">%s</td></tr>' % esc(dmy(cur)))
        box, h = line(r, esc(r["supplier"]))
        n_box += box
        body.append(h)
    rets = [x for x in rows if x["amount_p"] < 0]
    if rets:
        body.append('<tr class="g"><td colspan="5">RETURN — minus (पर्चेज़ रिटर्न)</td></tr>')
        for r in rets:
            box, h = line(r, "%s · %s" % (esc(r["supplier"]), esc(dmy(r["date"]))))
            n_box += box
            body.append(h)
    scans = [] if old or final else (unentered_scans(con, month) or [])
    if con.in_transaction:
        con.rollback()
    extra = [(x["bill_no"] or "—", x["vendor"] or "डीलर नहीं पढ़ा", dmy(x["day"]), rs(x["amount_p"]) if x["amount_p"] else "—", "scan " + x["stamp"]) for x in scans]
    extra += [] if old else [(r["bill_no"], r["supplier"], dmy(r["date"]), rs(r["amount_p"]), "Marg में आ गया") for r in s["later"]]
    if extra:
        body.append('<tr class="g"><td colspan="5">%s</td></tr>' % ("पहली लिस्ट के बाद के बिल — दूसरी लिस्ट में आएँगे" if lst == 1 else "स्कैन हुआ, Marg में अभी नहीं"))
        for bn, v, d, a, x in extra:
            body.append('<tr><td class="b">☐</td><td>%s</td><td>%s · %s</td><td class="r">%s</td><td>%s</td></tr>' % tuple(esc(z) for z in (bn, v, d, a, x)))
    n = len(rows)
    note = ("%d बिल · सब मिल गए ✓" % n if final else
            "%d बिल: %d मिल चुके ✓ · %d मिलाने हैं ☐" % (n, n - n_box, n_box) if tick and n_box else
            "%d बिल · सब मिल गए ✓" % n if tick else "हर बिल कागज़ से मिलाइए। जो अलग हो, वह screen पर लिखिए।")

    def sign(word, by, at, blank):
        return "%s — %s" % (word, ("%s · %s %s" % (esc(_cap(by)), esc(dmy(at)), esc(str(at)[11:16]))) if at and tick else blank)
    css = ("@page{size:A4;margin:14mm 12mm}body{font-family:Inter,'Noto Sans Devanagari',Arial,sans-serif;color:#1F2328;font-size:12.5px;margin:0;"
           "-webkit-print-color-adjust:exact;print-color-adjust:exact}.top{display:flex;justify-content:space-between;align-items:flex-end;"
           "border-bottom:2px solid #1F2328;padding-bottom:6px}h1{font-size:18px;margin:0}.lb{display:inline-block;border:2px solid #1F2328;padding:1px 10px;"
           "font-weight:800;font-size:15px}.note{background:#F1F3F5;padding:7px 9px;margin:8px 0;font-size:14px;font-weight:700}"
           "table{border-collapse:collapse;width:100%}td,th{padding:4px 7px;border-bottom:1px solid #DADDE1;text-align:left}"
           "th{font-size:11px;border-bottom:2px solid #1F2328}td.r,th.r{text-align:right}td.b{width:24px}tr.d td{font-weight:700;background:#F7F7F5}"
           "tr.g td{font-weight:700;background:#FFF4E5}tr.hl td{background:#FFE58A;font-weight:700;border-top:2.5px solid #000;border-bottom:2.5px solid #000}"
           "tr.hl td:first-child{border-left:2.5px solid #000}tr.hl td:last-child{border-right:2.5px solid #000}.tag{background:#000;color:#fff;padding:0 7px}"
           "thead{display:table-header-group}tr{page-break-inside:avoid}.ln{border-bottom:1px solid #9AA0A6;height:22px}"
           ".sig{display:flex;justify-content:space-between;margin-top:18px}.noprint{margin:10px 0}@media print{.noprint{display:none}}")
    return ("<!doctype html><html lang=hi><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            "<title>Bill-wise purchase statement %s</title><style>%s</style></head><body>"
            "<div class=noprint><button onclick='window.print()' style='min-height:44px;padding:0 18px;font:inherit'>प्रिंट करें</button></div>"
            "<div class=top><div><h1>BILL WISE PURCHASE STATEMENT</h1><div>Sanjeevni · %s to %s</div></div>"
            "<div style='text-align:right'><span class=lb>%s</span><div>%d बिल · %s</div></div></div><div class=note>%s</div>"
            "<table><thead><tr><th>✓</th><th style='width:90px'>BILL NO.</th><th>PARTY NAME</th><th class=r style='width:86px'>AMOUNT</th>"
            "<th style='width:170px'>%s</th></tr></thead><tbody>%s</tbody></table>%s<div class=sig><div>%s</div><div>%s</div></div></body></html>"
            % (esc(month), css, dmy(month + "-01"), dmy(last_day(month)), "फ़ाइनल लिस्ट" if final else LIST_HI[lst], n, esc(dmy(made) + " " + str(made or "")[11:16]),
               esc(note), "" if final else "क्या अलग है", "".join(body),
               "" if final or old else '<div style="margin-top:10px;font-weight:700">फ़ाइल में है, लिस्ट में नहीं</div>' + '<div class="ln"></div>' * 3,
               sign("जाँचा", mr.get("rec_done_by"), mr.get("rec_done_at"), "Reception: ____________"),
               sign("देखा", mr.get("darpan_ok_by"), mr.get("darpan_ok_at"), "Darpan: ____________")))


# ------------------------------------------------------------------ the staff page (Hindi; phone and PC)
STAFF_HTML = r"""<!doctype html><html lang="hi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>बिल मिलान</title><style>
body{margin:0;background:#F6F5F1;font-family:'Noto Sans Devanagari',Inter,Arial,sans-serif;color:#1F2328;font-size:15px}
.wrap{max-width:1240px;margin:0 auto;padding:14px 14px 40px}h1{font-size:20px;margin:0}.sub{font-size:13px;color:#4A5057}
.card{background:#fff;border-radius:12px;padding:12px;margin:10px 0}.hint{background:#E8F1F0;border-radius:12px;padding:10px 12px;font-size:13px;margin:10px 0}
.warn{background:#FFF4E5;border-radius:12px;padding:10px 12px;margin:10px 0}
button{font:inherit;cursor:pointer;min-height:44px;border-radius:10px;border:1px solid #C9CED4;background:#fff;padding:0 12px}
button.pri{background:#0F5F5F;color:#fff;border:0;font-weight:700}button.dark{background:#1F2328;color:#fff;border:0;font-weight:700}
button.sel{background:#B4561B;color:#fff;border:0}button.armed{background:#B4561B;color:#fff;border:0}
button.link{border:0;background:none;color:#0F5F5F;min-height:32px;padding:0 4px}
input,textarea{font:inherit;min-height:44px;border:1px solid #C9CED4;border-radius:10px;padding:0 12px;box-sizing:border-box;width:100%}
textarea{padding:10px 12px;min-height:70px}input.q{border:2px solid #0F5F5F;font-size:16px}
label{display:flex;flex-direction:column;gap:4px;font-size:13px}.row{display:flex;gap:8px;flex-wrap:wrap}.grow{flex:1}
.bill{display:flex;justify-content:space-between;gap:8px;padding:10px 4px;border-bottom:1px solid #E3E6EA;cursor:pointer}
.bill:hover{background:#F7F7F5}.bill.hl{background:#FFE58A;border:2px solid #000;margin:8px 0;padding:10px}.tag{background:#000;color:#fff;padding:0 7px}.bill b{font-family:Inter,Arial,sans-serif}.small{font-size:13px;color:#4A5057}.bad{color:#B4561B;font-weight:600}
.good{color:#0F5F5F;font-weight:600}.grid2{display:grid;grid-template-columns:1fr 1fr;gap:8px}.mk{padding:9px 2px;border-bottom:1px solid #E3E6EA}
.list{max-height:none}.cols{display:block}.gh{font-weight:700;margin:12px 0 2px;font-size:14px}
@media (min-width:960px){.cols{display:grid;grid-template-columns:1.5fr 1fr;gap:16px;align-items:start}.list{max-height:70vh;overflow:auto}}
</style></head><body><div class="wrap" id="app">लोड हो रहा है…</div>
<script>
var M=new URLSearchParams(location.search).get('month')||'';var S=null,SEL=null,KIND=null,EDIT=null,ONLY=false,Q='',ARM=null,WIDE=window.matchMedia('(min-width:960px)').matches;
window.matchMedia('(min-width:960px)').addEventListener('change',function(e){WIDE=e.matches;draw();});
function V(i){var x=document.getElementById(i);return x?x.value:'';}
function e(s){return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');}
function load(cb){fetch('/finance/porders/bws/api/state'+(M?'?month='+M:''),{credentials:'same-origin'}).then(function(r){return r.json()}).then(function(j){
 if(!j.ok){document.getElementById('app').innerHTML='<div class="warn">'+e(j.message||'नहीं खुला')+'</div>';return;}S=j;M=j.month;if(!window.__s1152){window.__s1152=1;if(S.stage==='reception'&&S.back_by==='server'&&nAgain())ONLY=true;}draw();if(cb)cb();})
 .catch(function(){document.getElementById('app').innerHTML='<div class="warn">नहीं खुला — दोबारा खोलिए।</div>';});}
function post(b,cb){b.month=M;fetch('/finance/porders/bws/api/act',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},
 body:JSON.stringify(b)}).then(function(r){return r.json().then(function(j){j._code=r.status;return j;})}).then(function(j){
 if(j._code===428){alert0('पहले Purchase orders पेज पर अपना नाम चुनिए, फिर यहाँ आइए।');return;}
 if(!j.ok){if(j._code===409){var kv=keepVals();MSG=j.message||'';load(function(){putVals(kv);});return;}alert0(j.message||'नहीं हुआ');return;}SEL=null;KIND=null;EDIT=null;msg(j.message||'');load();if(cb)cb();})
 .catch(function(){alert0('नहीं हुआ — इंटरनेट देखिए।');});}
var MSG='';function msg(t){MSG=t;}
var KEEP=['pv','xs','xb','xd','xa','bn','q'];
function keepVals(){var v={};KEEP.forEach(function(i){var x=document.getElementById(i);if(x)v[i]=x.value;});return v;}
function putVals(v){KEEP.forEach(function(i){var x=document.getElementById(i);if(x&&v[i]!=null)x.value=v[i];});}
function alert0(t){MSG=t;var v=keepVals();draw();putVals(v);}
function two(btn,fn){if(ARM!==btn.id){ARM=btn.id;draw();return;}ARM=null;fn();}
function bid(id){return S.rows.filter(function(r){return r.id===id;})[0];}
function nOpenBills(){var b={};S.marks.forEach(function(m){if(m.open&&m.bill_id)b[m.bill_id]=1;});return Object.keys(b).length;}
function nAgain(){return S.rows.filter(function(r){return r.again;}).length;}
function kinds(){return [['amount','रकम'],['bill_no','बिल नंबर'],['date','तारीख़'],['dealer','डीलर'],['no_paper','कागज़ फ़ाइल में नहीं मिला']];}
function panel(){var r=bid(SEL);if(!r&&EDIT){var mm=S.marks.filter(function(x){return x.id===EDIT;})[0];if(mm)r={id:SEL,supplier:mm.supplier,bill_no:mm.bill_no,date:mm.date,amount:mm.amount};}if(!r)return '';var h='<div class="card" style="border:2px solid #B4561B"><div class="row" style="justify-content:space-between"><div><b>'+e(r.supplier)+
 '</b><div class="small">बिल '+e(r.bill_no)+' · '+e(r.date)+'</div></div><b>₹'+e(r.amount)+'</b></div><div style="font-weight:600;margin:8px 0">क्या अलग है?</div><div class="grid2">';
 kinds().forEach(function(k){h+='<button '+(k[0]==='no_paper'?'style="grid-column:span 2" ':'')+'class="'+(KIND===k[0]?'sel':'')+'" onclick="KIND=\''+k[0]+'\';draw()">'+k[1]+'</button>';});
 h+='</div>';if(KIND&&KIND!=='no_paper'){var lab={amount:'कागज़ पर रकम',bill_no:'कागज़ पर बिल नंबर',date:'कागज़ पर तारीख़ (जैसे 15-11-2026)',dealer:'कागज़ पर डीलर'}[KIND];
 h+='<label style="margin-top:10px">'+lab+'<input id="pv" inputmode="'+(KIND==='amount'?'decimal':'text')+'"></label>';}
 if(KIND)h+='<div class="row" style="margin-top:10px"><button class="dark grow" onclick="save()">सेव करें</button><button onclick="SEL=null;KIND=null;EDIT=null;draw()">छोड़ें</button></div>';
 return h+'</div>';}
function save(){var v=(document.getElementById('pv')||{}).value||'';if(EDIT)post({action:'change',mark_id:EDIT,kind:KIND,value:v});else post({action:'mark',bill_id:SEL,kind:KIND,value:v});}
var XO=false;function extra(){if(!XO)return '<button class="grow" style="width:100%;border:2px dashed #0F5F5F;color:#0F5F5F;font-weight:700" onclick="XO=true;draw()">+ फ़ाइल में है, लिस्ट में नहीं</button>';
 return '<div class="card" style="border:2px dashed #0F5F5F"><b>फ़ाइल में है, लिस्ट में नहीं</b><label>डीलर<input id="xs"></label><label>बिल नंबर<input id="xb"></label>'+
 '<div class="grid2"><label>तारीख़<input id="xd" placeholder="15-11-2026"></label><label>रकम<input id="xa" inputmode="decimal"></label></div>'+
 '<div class="row" style="margin-top:10px"><button class="dark grow" onclick="post({action:\'extra\',supplier:V(\'xs\'),bill_no:V(\'xb\'),date:V(\'xd\'),amount:V(\'xa\')},function(){XO=false})">सेव करें</button><button onclick="XO=false;draw()">छोड़ें</button></div></div>';}
function rowsHtml(){var q=Q.trim().toLowerCase(),out='',cur=null,n=0;var list=S.rows.filter(function(r){if(ONLY&&!r.mark&&!r.again)return false;if(!q)return true;
 return (r.bill_no+'').toLowerCase().indexOf(q)>=0||(r.supplier+'').toLowerCase().indexOf(q)>=0||(r.amount+'').replace(/,/g,'').indexOf(q.replace(/,/g,''))===0;});
 if(!WIDE&&!q&&!ONLY)return '<div class="small" style="padding:8px 2px">बिल नंबर या डीलर का नाम लिखिए — वही बिल दिखेंगे।</div>';
 list.forEach(function(r){var d=r.ret?'RETURN — minus':r.date;if(d!==cur){cur=d;out+='<div class="gh">'+e(d)+'</div>';}n++;
 out+='<div class="bill'+(r.tag?' hl':'')+'" onclick="pick('+r.id+')"><div><b>'+e(r.supplier)+'</b><div class="small">बिल '+e(r.bill_no)+(r.ret?' · '+e(r.date):'')+
 (r.mark&&(r.mark_open||!r.tag)?' · <span class="'+(r.mark_open?'bad':'good')+'">'+e(r.mark)+'</span>':'')+(r.again?(r.tag?' · <b class="tag">'+e(r.tag)+'</b> '+e(r.was):' · <span class="bad">नया / बदला — मिलाएँ</span>'):'')+'</div></div><div style="text-align:right"><b>₹'+e(r.amount)+'</b>'+(r.tag&&!r.mark_open?'<div class="small"><u>अलग है?</u></div>':'')+'</div></div>';});
 return out||'<div class="small" style="padding:8px 2px">कोई बिल नहीं मिला।</div>';}
function pick(id){var r=bid(id);if(!S.can_mark)return;if(r.mark_open){var m=S.marks.filter(function(x){return x.id===r.mark_id;})[0];EDIT=m?m.id:null;KIND=m?m.kind:null;}else{EDIT=null;KIND=null;}SEL=id;draw();
 if(!WIDE)window.scrollTo(0,0);}
function marksHtml(edit){var ms=S.marks;if(!ms.length)return '<div class="small">अभी कुछ नहीं लिखा।</div>';var h='';ms.forEach(function(m){
 h+='<div class="mk"><div class="row" style="justify-content:space-between"><span><b>'+(m.kind==='extra'?'+ ':'')+e(m.supplier)+' '+e(m.bill_no)+'</b> · '+e(m.kind_hi)+(m.paper?' · कागज़: '+e(m.paper):'')+
 '</span>'+(edit&&m.open?'<span>'+(m.kind!=='extra'?'<button class="link" onclick="SEL='+m.bill_id+';EDIT='+m.id+';KIND=\''+m.kind+'\';draw()">बदलें</button>':'')+
 '<button class="link" id="c'+m.id+'" onclick="two(this,function(){post({action:\'cancel\',mark_id:'+m.id+'})})">'+(ARM==='c'+m.id?'हटाएँ? दोबारा दबाइए':'हटाएँ')+'</button></span>':'')+
 '</div><div class="small '+(m.open?'bad':'good')+'">'+e(m.state_hi)+'</div>'+
 (m.kind==='no_paper'&&m.open&&S.role==='reception'?'<button id="f'+m.id+'" onclick="two(this,function(){post({action:\'found\',mark_id:'+m.id+'})})">'+(ARM==='f'+m.id?'दोबारा दबाइए':'कागज़ मिल गया')+'</button>':'')+'</div>';});return h;}
function laterHtml(){if(!S.later||!S.later.length)return '';return '<div class="gh">पहली लिस्ट के बाद Marg में आए — दूसरी लिस्ट में मिलाइएगा ('+S.later.length+')</div>'+S.later.map(function(x){
 return '<div class="mk small">'+e(x.supplier)+' · बिल '+e(x.bill_no)+' · '+e(x.date)+' · ₹'+e(x.amount)+'</div>';}).join('');}
function scansHtml(){return laterHtml()+scansOnly();}
function scansOnly(){if(!S.scans||!S.scans.length)return '';var h='<div class="gh">स्कैन हुआ, Marg में अभी नहीं ('+S.scans.length+')</div>';S.scans.forEach(function(x){
 h+='<div class="mk small">'+e(x.vendor||'डीलर नहीं पढ़ा')+' · बिल '+e(x.bill_no||'—')+' · scan '+e(x.stamp)+(x.amount?' · ₹'+e(x.amount):'')+'</div>';});return h;}
function draw(){var a=document.getElementById('app');if(!S)return;var h='<div class="row" style="justify-content:space-between;align-items:center"><div><h1>'+e(S.month_hi)+' के बिल — मिलान</h1><div class="sub">'+
 (S.ver?S.n_bills+' बिल'+(S.n_returns?' · '+S.n_returns+' रिटर्न':'')+(S.list?' · '+e(S.list_hi):' · Version '+S.ver)+' ('+e(S.made_at)+')':'')+'</div></div>'+
 (S.ver?'<a href="'+S.print_url+'" target="_blank"><button>लिस्ट प्रिंट करें</button></a>':'')+'</div>';
 if(S.months.length>1){h+='<div class="row" style="margin-top:8px">';S.months.forEach(function(m){h+='<button class="'+(m===S.month?'sel':'')+'" onclick="M=\''+m+'\';SEL=null;KIND=null;EDIT=null;XO=false;Q=\'\';load()">'+m+'</button>';});h+='</div>';}
 if(MSG)h+='<div class="hint">'+e(MSG)+'</div>';
 if(S.stage==='not_ready'){a.innerHTML=h+'<div class="warn">लिस्ट अभी नहीं बनी — थोड़ी देर में फिर खोलिए।</div>';return;}
 var open=S.marks.filter(function(m){return m.open;}).length;
 if(S.list===2&&S.stage==='reception'&&S.back_by==='server'){h+='<div class="warn"><b>'+(nAgain()?'ये '+nAgain()+' बिल कागज़ से मिलाइए':'अब कोई बिल अलग नहीं — नीचे का बटन दबाइए')+'</b> · बाकी '+(S.rows.length-nAgain())+' मिल चुके ✓</div>';}
 else if(S.back_note&&S.stage==='reception')h+='<div class="warn">'+(S.back_by==='server'?'लिस्ट बदली: ':'Darpan जी ने लौटाया: ')+e(S.back_note)+'</div>';
 if(S.role==='reception'&&S.stage==='reception'){
  h+='<div class="hint">प्रिंट पर पेन से मिलाएँ । यहाँ सिर्फ़ वो बिल खोजें जो अलग हैं ।</div><div class="cols"><div><div class="card"><label>बिल नंबर या डीलर खोजें<input class="q" id="q" type="search" value="'+e(Q)+'" oninput="Q=this.value;redrawList()"></label>'+
  '<div class="row" style="margin-top:8px"><button class="'+(ONLY?'':'dark')+'" onclick="ONLY=false;draw()">'+(S.list===2?'पूरी लिस्ट ('+S.rows.length+')':'सब')+'</button><button class="'+(ONLY?'dark':'')+'" onclick="ONLY=true;draw()">'+(S.list===2?'मिलाने वाले ('+nAgain()+')'+(nOpenBills()?' · अलग '+nOpenBills():''):'सिर्फ़ अलग वाले ('+nOpenBills()+')'+(nAgain()?' · नए '+nAgain():''))+'</button></div>'+
  '<div class="list" id="lst">'+rowsHtml()+scansHtml()+'</div></div></div><div>'+(SEL?panel():'')+extra()+
  '<div class="card"><b>आपने जो लिखे ('+S.marks.length+')</b>'+marksHtml(true)+'</div>'+
  '<div class="small">बाक़ी '+(S.n_bills+S.n_returns-nOpenBills())+' बिल "मिले" माने जाएँगे ।</div>'+
  '<button class="pri" style="width:100%;margin-top:6px" id="fin" onclick="two(this,function(){post({action:\'finalise\',ver:S.ver})})">'+(ARM==='fin'?'पक्का? दोबारा दबाइए':S.list===1?'पहली लिस्ट मिला ली ✓':S.list===2&&!nOpenBills()?'सब मिल गए — Darpan जी को भेजिए':'मिलान पूरा — Darpan जी को भेजें')+'</button></div></div>';
 } else if(S.role==='darpan'&&S.stage==='darpan'){
  var mk=nOpenBills(),ex=S.marks.filter(function(m){return m.kind==='extra'&&m.open;}).length;
  h+='<div class="sub">Reception ('+e(S.rec_done_by)+') ने '+e(S.rec_done_at)+' को पूरा किया</div><div class="card grid2" style="grid-template-columns:repeat(3,1fr);text-align:center">'+
  '<div><b style="font-size:22px">'+(S.n_bills+S.n_returns-mk)+'</b><div class="small">मिले</div></div><div><b class="bad" style="font-size:22px">'+mk+'</b><div class="small">अलग</div></div>'+
  '<div><b class="bad" style="font-size:22px">'+ex+'</b><div class="small">लिस्ट में नहीं</div></div></div><div class="gh">अलग वाले — फ़ाइल में एक बार देखें</div><div class="card">'+marksHtml(false)+'</div>'+
  '<button class="pri" style="width:100%" id="dok" onclick="two(this,function(){post({action:\'ok\'})})">'+(ARM==='dok'?'दोबारा दबाइए':'✓ देख लिया')+'</button>'+
  '<div class="card"><label>Reception को लौटाएँ — क्या दोबारा देखना है<textarea id="bn"></textarea></label><button style="margin-top:8px;width:100%" onclick="post({action:\'back\',note:V(\'bn\')})">Reception को लौटाएँ</button></div>';
 } else {
  if(S.stage==='amir'){h+='<div class="card"><b>पहली लिस्ट मिला ली ✓</b><div class="small">'+e(S.first_by)+' · '+e(S.first_at)+'</div><div class="hint"><b>Amir जी का काम बाकी है</b>'+(S.waits||[]).map(function(x){return '<div>'+e(x)+'</div>';}).join('')+'</div><div class="small">काम होते ही दूसरी लिस्ट यहीं आएगी।</div></div>';}
  var w={amir:'',late:'मिलान पूरा ✓ — महीने का एक बिल बाद में आया: '+(S.waits||[]).join(', ')+' (Amir जी)',reception:'Reception मिलान कर रहा है',darpan:'Reception ने पूरा किया — Darpan जी देखेंगे',marks:'Darpan जी ने देख लिया — '+open+' बातें खुली हैं',proof:'मिलान पूरा ✓ — अब Marg की महीने की पूरी रिपोर्ट (Amir जी) आने पर लिस्ट पक्की होगी',done:'मिलान पूरा ✓ — यही आख़िरी लिस्ट है'}[S.stage]||'';
  h+=(w?'<div class="hint">'+e(w)+'</div>':'')+'<div class="card"><b>लिखी हुई बातें ('+S.marks.length+')</b>'+marksHtml(false)+'</div>';
  if(S.marks.some(function(m){return m.kind==='no_paper'&&m.open;})&&S.role==='reception'){}
 }
 a.innerHTML=h;}
function redrawList(){var l=document.getElementById('lst');if(l)l.innerHTML=rowsHtml()+scansHtml();}
load();
</script></body></html>"""


def staff_page():
    return STAFF_HTML


# ------------------------------------------------------------------ mounting
# ------------------------------------------------------------------ the lines on the staff's Aaj ka kaam
#  GET /finance/porders/bws/api/line (Amir: /finance/amir/api/bws_line). One answer for a login: print_* and mark_* (reception's two),
#  status_* (reception, once it is no longer hers), darpan_*, amir_*; `green` names the fields to draw green. First written by S1041
#  (D: beside the attendance correction), S1043 (the done line for everyone), S1044 (Amir), S1152 (the changed bills by name).
KIT_S1041, KIT_S1043, KIT_S1044 = "S1041_BILLS_BESIDE_ATTENDANCE", "S1043_BILLS_DONE_LINE", "S1044_BILLS_LINE_AMIR"
KIT_S1045, KIT_S1152 = "S1045_AMIR_BWS_CARD", "S1152_BWS_NAMED_RECHECK"
S1041_BACK = ('<a href="/register/attcorr/enter" style="display:block;margin:8px auto 0;max-width:1240px;padding:4px 14px;font-size:15px;'
              'color:#0F5F5F;text-decoration:none">&larr; Attendance correction</a>')



def _s1043_hm(v):
    s = str(v or "").replace("T", " ")
    return ("%s-%s %s" % (s[8:10], s[5:7], s[11:16])) if len(s) >= 16 else s


def _s1043_k(s):
    """The bills reception found different: one per bill (a bill marked twice is one), each 'in the file, not on the list' one."""
    return len({(m.get("bill_id") if m.get("bill_id") is not None else ("x", m.get("id"))) for m in s["marks"]})


def _s1043_by(mr):
    """Who sent it, as stored, before any ' (Reception)' tail."""
    n = str(mr.get("rec_done_by") or "").split(" (")[0].strip() or "Reception"
    return n[:1].upper() + n[1:]                              # a login ('shivani') begins with a capital; the rest as stored


def _s1043_window(m):
    try:
        y, mo = int(m[:4]), int(m[5:7])
        return today() <= dt.date(y + (mo == 12), mo % 12 + 1, 10)
    except (TypeError, ValueError):
        return False


def s1152_changed(con, month, s=None):
    """(changed, gone): the bills the server sent back to reception, as they stand now (recheck_json), and the bills of the version
    reception finished on that Marg no longer carries and no mark explains. Each a row dict (id . date . bill_no . supplier . amount_p)."""
    s = s or summary(con, month)
    mr = s["mrow"]
    if s["list"]:                                             # S1789: the second list's own; a bill Marg leaves out is the owner's, not hers
        return sorted((r for r in s["rows"] if int(r["id"]) in s["flags"]), key=lambda r: (str(r.get("date") or ""), int(r["id"]))), []
    try:
        ids = [int(x) for x in json.loads(mr.get("recheck_json") or "[]")]
    except (TypeError, ValueError):
        ids = []
    now = {int(r["id"]): r for r in s["rows"]}
    changed = sorted((now[i] for i in ids if i in now), key=lambda r: (str(r.get("date") or ""), int(r["id"])))
    gone = []
    if mr.get("rec_ver"):
        _v, _m, seen = version_rows(con, month, mr.get("rec_ver"))
        marked = {int(m["bill_id"]) for m in s["marks"] if m.get("bill_id") is not None}
        gone = [r for r in seen if int(r["id"]) not in now and int(r["id"]) not in marked]
    return changed, gone


def _s1152_bill(r):
    return "%s %s · %s · ₹%s" % (str(r.get("supplier") or "").strip(), str(r.get("bill_no") or "").strip(), dmy(r.get("date"))[:5], rs(r.get("amount_p") or 0))


def s1152_text(mon, changed, gone, second=False):
    if second and changed:
        return ("Bill milan (%s ki doosri list): %s kagaz se milaiye: %s%s — phir 'Sab mil gaye' dabaiye" % (
            mon, "yeh 1 bill" if len(changed) == 1 else "yeh %d bill" % len(changed), " ; ".join(_s1152_bill(r) for r in changed[:3]),
            (" +%d aur" % (len(changed) - 3)) if len(changed) > 3 else ""))
    if not changed and not gone:
        return "Bill milan (%s): list badli thi, ab koi bill alag nahi — sirf 'Milan poora' dabaiye" % mon
    named = [_s1152_bill(r) for r in changed] + ["Marg se hata: " + _s1152_bill(r) for r in gone]
    n = len(named)
    more = (" +%d aur" % (n - 3)) if n > 3 else ""
    return ("Bill milan (%s): list badli — sirf %s kagaz se milaiye: %s%s — phir 'Milan poora' dabaiye"
            % (mon, ("yeh 1 bill" if n == 1 else "yeh %d bill" % n), " ; ".join(named[:3]), more))


def _line_reception(con, out, m, s):
    """Her two lines while the month is at her step."""
    mon, mr = month_en(m).split()[0], s["mrow"]
    n = int(s["n_bills"] or 0) + int(s["n_returns"] or 0)
    sent_back, listed = mr.get("back_by") == "server", s["list"]
    changed, gone = s1152_changed(con, m, s) if sent_back else ([], [])
    out.update(month=m, mark_open=max(1, n))
    if listed == 2:
        out.update(print_open=max(1, n), print_text="%s ki doosri list print kijiye — %d bill, %d milane hain" % (mon, n, len(changed)))
    elif not sent_back:
        out.update(print_open=max(1, n), print_text="%s ke bill ki %slist print kijiye — %d bill, file ke kagaz se pen se milaiye" % (mon, "pehli " if listed else "", n))
    if sent_back:
        out.update(mark_open=max(1, len(changed) + len(gone)), mark_text=s1152_text(mon, changed, gone, listed == 2), kit_s1152=KIT_S1152)
    elif listed == 1:
        out.update(mark_text="Bill milan (%s ki pehli list): jo bill alag mile, woh likhiye, phir 'Pehli list mila li' dabaiye — %d bill" % (mon, n))
    else:
        out.update(mark_text="Bill milan (%s): jo bill alag mile, woh likhiye aur Darpan ji ko bhejiye — %d bill%s"
                             % (mon, n, " (wapas aaya: Darpan ji ne lautaya)" if mr.get("back_note") else ""))


def s1041_line(con, login):
    out = dict(ok=True, kit=KIT_S1041, month="", print_open=0, print_text="", mark_open=0, mark_text="", kit_s1043=KIT_S1043, status_open=0,
               status_text="", darpan_open=0, darpan_text="", green=[], kit_s1044=KIT_S1044, amir_open=0, amir_text="")
    lg = (login or "").lower()
    if not is_on(con) or not lg:
        return out
    rec, dar = lg in logins(con, "bws.reception_logins"), lg in logins(con, "bws.darpan_logins")
    ami = not rec and not dar and lg in logins(con, "bws.amir_logins")
    if not (rec or dar or ami):
        return out

    def green(field, text):
        out.update({field + "_open": 1, field + "_text": text})
        out["green"].append(field + "_open")
    S = [(m, summary(con, m)) for m in checked_months(con)]
    if rec:                                                       # the newest month at her step, wherever it stands in the list
        mine = next(((m, s) for m, s in S if s["stage"] == "reception"), None)
        if mine:
            _line_reception(con, out, *mine)
    for m, s in S:
        st, mr = s["stage"], s["mrow"]
        if st in ("not_ready", "reception"):
            if rec:
                break                                             # her two open lines say it
            continue
        mon, k, by, ok = month_en(m).split()[0], _s1043_k(s), _s1043_by(mr), _s1043_hm(mr.get("darpan_ok_at"))
        if st == "amir":
            left = " · ".join(waits_text(s["waits"], m, "ro"))
            if rec:
                green("status", "✓ %s ki pehli list mil gayi · Amir ji ka kaam baaki: %s · doosri list apne aap aayegi" % (mon, left or "—"))
            elif ami:
                green("amir", "✓ %s ki pehli list mil gayi · aapka kaam baaki: %s" % (mon, left or "—"))
            if rec or ami:
                break
            continue
        if st == "darpan" and dar:
            out.update(darpan_open=1, darpan_text="%s ke bill: reception ka milan dekhiye — %s ne %s par bheja, %d bill alag"
                                                  % (mon, by, _s1043_hm(mr.get("rec_done_at")), k))
            break
        if not _s1043_window(m):
            if st == "darpan" and rec:
                break
            continue
        if st == "darpan":
            green("status" if rec else "amir", "✓ %s ke bill: milan poora — %s ne %s par Darpan ji ko bheja (%d bill alag) · Darpan ji ka dekhna baaki"
                  % (mon, by, _s1043_hm(mr.get("rec_done_at")), k))
        elif dar:
            green("darpan", "✓ %s ke bill: aapne reception ka milan dekh liya (%s)" % (mon, ok))
        elif rec:
            green("status", "✓ %s ke bill: milan poora, Darpan ji ne dekh liya (%s)" % (mon, ok))
        else:
            mine = int((s.get("whose") or {}).get("amir") or 0)
            green("amir", "✓ %s ke bill: milan poora, Darpan ji ne dekh liya (%s)%s" % (mon, ok, (" · Marg sudhar aapke paas: %d" % mine) if mine else ""))
        break
    return out


def red_jobs(con, login):
    """S1789: what of the month's list stands in this login's red 'Check karein' line -> [dict(key, short, text, sub, href)]."""
    lg = (login or "").lower()
    if not is_on(con) or not lg:
        return []
    want = "reception" if lg in logins(con, "bws.reception_logins") else "darpan" if lg in logins(con, "bws.darpan_logins") else ""
    out = []
    for m in checked_months(con) if want else []:
        s = summary(con, m)
        if not s["list"] or s["stage"] != want:
            continue
        mr, href = s["mrow"], "/finance/porders/bws?month=%s" % m
        if want == "darpan":
            out.append(dict(key="bws:" + m, short="%s list" % month_en(m).split()[0], text="%s ki list: dekh kar OK kijiye" % month_en(m).split()[0], href=href,
                            sub="%s ne mila li ✓" % _cap(mr.get("rec_done_by")), since=str(mr.get("rec_done_at") or "")[:10]))
            continue
        n = len(s["flags"]) if s["list"] == 2 and mr.get("back_by") == "server" else len(s["rows"])
        out.append(dict(key="bws:" + m, short="%s list" % month_en(m).split()[0], text="%s %s: %d बिल मिलाइए" % (month_hi(m), LIST_HI[s["list"]], n), sub="", href=href,
                        since=str((mr.get("back_at") if s["list"] == 2 else s["made_at"]) or "")[:10]))
    return out


def s1043_owner(con):
    """The owner's console line (English): None when nothing is worth a line. -> dict(dot, text, href)."""
    if not is_on(con):
        return None
    for m in checked_months(con):
        s = summary(con, m)
        st, mr = s["stage"], s["mrow"]
        if st == "not_ready":
            continue
        mon = month_en(m).split()[0]
        k = _s1043_k(s)
        n = int(s["n_bills"] or 0) + int(s.get("n_returns") or 0)
        by = _s1043_by(mr)
        href = "/finance/porders/bws?month=%s" % m
        if s["list"] and st in ("reception", "amir", "late"):
            first = s["list"] == 1
            return dict(dot="w", href=href, text="%s bill list: %s" % (mon, "first list with reception — %d bills" % n if st == "reception" and first else
                        "second list with reception — %d to verify" % len(s["flags"]) if st == "reception" else
                        "%s · waiting for Amir: %s" % ("first list checked" if st == "amir" else "one bill came late", ", ".join(waits_text(s["waits"], m)) or "—")))
        if st == "reception":
            return dict(dot="w", text="%s bills (staff paper check): at reception's step — %d bills" % (mon, n), href=href)
        if st == "darpan":
            return dict(dot="w", text="%s bills (staff paper check): %s sent it %s · %d differ%s · Darpan to see"
                                      % (mon, by, _s1043_hm(mr.get("rec_done_at")), k, "s" if k == 1 else ""), href=href)
        if st == "marks":
            return dict(dot="w", text="%s bills (staff paper check): Darpan saw it %s · %d mark%s open for correction"
                                      % (mon, _s1043_hm(mr.get("darpan_ok_at")), s["n_open"], "" if s["n_open"] == 1 else "s"), href=href)
        if not _s1043_window(m):
            continue
        if st == "proof":
            return dict(dot="g", text="✓ %s bills (staff paper check): reception and Darpan done · waiting for Marg's month-end report" % mon, href=href)
        return dict(dot="g", text=("✓ %s bill list: FINAL" % mon) if s["list"] else "✓ %s bills (staff paper check): done — final list version %s" % (mon, s["ver"]), href=href)
    return None
# ------------------------------------------------------------------ S1045: what reception typed against Marg's list; Amir's card
def _s1045_extras(con, month):
    """S1045: a bill reception wrote as 'in the file, not on the list' that IS on Marg's list of the month (the same dealer, the same bill number)
    is that bill with a difference: the mark becomes the bill's own, audited 'auto'. A same-figure one is left as written."""
    if con.in_transaction or is_final(con, month):
        return 0
    ver, _made, rows = version_rows(con, month)
    if ver is None or not rows:
        return 0
    n = 0
    taken = {int(r[0]) for r in con.execute("SELECT bill_id FROM bws_mark WHERE month=? AND state='open' AND bill_id IS NOT NULL", (month,))}
    for mid, ej in con.execute("SELECT id, extra_json FROM bws_mark WHERE month=? AND kind='extra' AND state='open'", (month,)).fetchall():
        try:
            E = json.loads(ej or "{}")
        except ValueError:
            continue
        sk, bn = sup_key(E.get("supplier")), billno(E.get("bill_no"))
        hit = [r for r in rows if billno(r.get("bill_no")) == bn and _s1045_same_dealer(E.get("supplier"), sk, r.get("supplier"))]
        if len(hit) != 1 or int(hit[0]["id"]) in taken:
            continue
        r = hit[0]
        if E.get("amount_p") is not None and not _same_as_list("amount", int(E["amount_p"]), r):
            kind, paper = "amount", int(E["amount_p"])
        elif E.get("date") and not _same_as_list("date", E["date"], r):
            kind, paper = "date", E["date"]
        else:
            continue
        k = con.execute("UPDATE bws_mark SET kind=?, bill_id=?, paper=?, list_json=? WHERE id=? AND kind='extra' AND state='open'",
                        (kind, int(r["id"]), paper, json.dumps(r, ensure_ascii=False), int(mid))).rowcount
        if k:
            _audit(con, "auto", "bws_extra_is_bill", mid, dict(kind=kind, paper=paper, bill=r, was=E, kit=KIT_S1045))
            taken.add(int(r["id"]))
            n += 1
    if n:
        con.commit()
    return n


def _s1045_same_dealer(typed, typed_key, listed):
    """Reception types the dealer as she reads it ('Yuvika' for YUVIKA SURGICALS): the same key, the same strict name, or the same first
    word (three letters at least) -- with the bill number equal and only one such bill on the list."""
    if sup_key(listed) == typed_key or _strict(listed) == _strict(typed):
        return True
    a, b = _strict(typed).split(), _strict(listed).split()
    return bool(a and b and len(a[0]) >= 3 and a[0] == b[0])


def _s1045_period(m):
    return "01-%s-%s se %s" % (m[5:7], m[:4], dmy(last_day(m)))


def amir_card(lines):
    asks = [f for f in lines if f.get("kind") == "export_ask"]
    lines = [f for f in lines if f.get("kind") != "export_ask"]
    parts = []
    for f in asks:                                            # S1009: Marg's month-end bill-wise report, asked until it is in
        parts.append("<div class=bill data-bws-ask='%s'><div class=who>%s ki poori Bill-wise purchase report</div><div style='font-size:15px'>"
                     "Marg se <b>%s</b> ki Bill-wise purchase report export karein. Reception ki list isi se pakki hogi; "
                     "aate hi yeh line khud hat jayegi.</div></div>" % (esc(f["month"]), esc(f["month_en"]), esc(_s1045_period(f["month"]))))
    for f in lines:
        what = ("Marg mein &#8377;%s &middot; kaagaz par <b>&#8377;%s</b>" % (esc(f["amount"]), esc(f["paper"])) if f["kind"] == "amount" else
                "Marg mein %s &middot; kaagaz par <b>%s</b>" % (esc(f["bill_no"]), esc(f["paper"])) if f["kind"] == "bill_no" else
                "Marg mein %s &middot; kaagaz par <b>%s</b>" % (esc(f["date"]), esc(f["paper"])) if f["kind"] == "date" else
                "Marg mein %s &middot; kaagaz par <b>%s</b>" % (esc(f["supplier"]), esc(f["paper"])) if f["kind"] == "dealer" else
                "yeh bill Marg mein nahi mila%s" % ((" &middot; kaagaz par &#8377;%s" % esc(f["amount"])) if f["amount"] else ""))
        head = "<div class=who>%s &middot; Bill %s%s</div>" % (esc(f["supplier"]), esc(f["bill_no"]), (" &middot; " + esc(f["date"])) if f["date"] else "")
        m = str(f.get("month") or "")
        do = ("Marg mein yeh bill daaliye" if f["kind"] == "extra" else "Marg mein kaagaz jaisa kijiye")
        if f["amir_said"] == "marg_right":
            act_html = ("<p class=sub>Aapne kaha: Marg sahi hai &mdash; doctor sahab ke paas.</p>"
                        "<form method=post action='/finance/amir/bws/act' style='margin:0'><input type=hidden name=mark_id value='%d'>"
                        "<input type=hidden name=action value=undo><button class='btn plain' style='width:auto'>Wapas lein</button></form>" % f["id"])
        else:
            act_html = ("<p class=good><b>%s</b>, phir Step 4 mein <b>%s</b> ki Bill-wise purchase report export kijiye &mdash; usmein sahi aate hi "
                        "yeh line khud hat jayegi.</p>"
                        "<form method=post action='/finance/amir/bws/act' style='margin:0'><input type=hidden name=mark_id value='%d'>"
                        "<input type=hidden name=action value=marg_right><button class='btn plain' style='width:auto'>Marg sahi hai, kaagaz alag hai"
                        "</button></form>" % (do, esc(_s1045_period(m)) if m else "us mahine", f["id"]))
        parts.append("<div class=bill data-bws='%d'>%s<div style='font-size:15px'>%s: %s</div>%s</div>"
                     % (f["id"], head, esc(KIND_AMIR.get(f["kind"], f["kind"])), what, act_html))
    months = sorted({str(f.get("month") or "") for f in lines + asks if f.get("month")}, reverse=True)
    mon = " · ".join(month_en(x) for x in months)
    if not lines:
        return ("<div class=line id=bws><span class=big>Bill-wise report%s: Marg se export karein</span>%s</div>"
                % ((" &mdash; " + esc(mon)) if mon else "", "".join(parts)))
    return ("<div class=line id=bws><span class=big>Bill-wise milaan%s: Marg mein theek karein &middot; %d</span>"
            "<p class=sub>Reception ne mahine ki list kaagaz ke bill se milayi. Yeh bill alag mile.</p>%s</div>"
            % ((" &mdash; " + esc(mon)) if mon else "", len(lines), "".join(parts)))


def init(app, auth):
    """The staff doors on the porders unit (auth = porders._auth -> (u, con, kind, err)): the page, the state, the taps, the print."""
    from flask import jsonify, request, Response                  # noqa: PLC0415

    try:                                                           # S1791: the page of a wrong paper scanned, on the same staff door
        import wrong_paper                                         # noqa: PLC0415 -- beside this file
        wrong_paper.init(app, auth)
    except Exception as e:                                         # noqa: BLE001 -- this page stands without it
        print("purchase_statement: wrong_paper NOT mounted: %r" % (e,), file=sys.stderr)

    def _who(u):
        return str((u or {}).get("user") or "")

    def _login(u):
        return str((u or {}).get("login") or (u or {}).get("user") or "").lower()

    def _month(con):
        ms = checked_months(con)
        m = str(request.args.get("month") or "")
        if m in ms:
            return m
        for x in ms:
            if summary(con, x)["stage"] != "done":
                return x
        return ms[0] if ms else ""

    def bws_page():
        u, con, kind, err = auth()
        if err:
            return err
        if con.in_transaction:                                     # the door's own bookkeeping (porders.ensure_schema) first, as S1005
            con.commit()
        ensure(con)
        if not is_on(con):
            return Response("यह अभी बंद है।", mimetype="text/plain; charset=utf-8")
        h = staff_page()
        if request.args.get("from") == "attcorr":                  # opened from the attendance screen: a link back to it
            h = h.replace("<body>", "<body>" + S1041_BACK, 1)
        return Response(h, mimetype="text/html; charset=utf-8")

    def bws_state():
        u, con, kind, err = auth()
        if err:
            return err
        if con.in_transaction:                                     # the door's own bookkeeping (porders.ensure_schema) first, as S1005
            con.commit()
        ensure(con)
        if not is_on(con):
            return jsonify(ok=False, message="यह अभी बंद है।")
        m = _month(con)
        if not m:
            return jsonify(ok=False, message="अभी कोई महीना नहीं।")
        try:
            return jsonify(payload(con, m, _role(con, kind, _login(u)), _who(u)))
        except Exception as e:                                     # noqa: BLE001
            print("purchase_statement state: %r" % (e,), file=sys.stderr)
            return jsonify(ok=False, message="लिस्ट नहीं पढ़ी जा सकी।"), 500

    def bws_act():
        u, con, kind, err = auth()
        if err:
            return err
        if con.in_transaction:                                     # the door's own bookkeeping (porders.ensure_schema) first, as S1005
            con.commit()
        role = _role(con, kind, _login(u))
        if role not in ("reception", "darpan"):
            return jsonify(ok=False, message="आप सिर्फ़ देख सकते हैं।"), 403
        try:
            ok, msg, code = act(con, role, _who(u), request.get_json(silent=True) or {})
        except Exception as e:                                     # noqa: BLE001
            if con.in_transaction:
                con.rollback()
            print("purchase_statement act: %r" % (e,), file=sys.stderr)
            return jsonify(ok=False, message="नहीं हुआ।"), 500
        return jsonify(ok=ok, message=msg), code

    def bws_print():
        u, con, kind, err = auth()
        if err:
            return err
        if con.in_transaction:                                     # the door's own bookkeeping (porders.ensure_schema) first, as S1005
            con.commit()
        ensure(con)
        m = _month(con)
        if not m:
            return Response("अभी कोई महीना नहीं।", mimetype="text/plain; charset=utf-8")
        v = request.args.get("v")
        return Response(print_html(con, m, int(v) if v and v.isdigit() else None), mimetype="text/html; charset=utf-8")

    def bws_healthz():
        u, con, kind, err = auth()
        if err:
            return err
        if con.in_transaction:                                     # the door's own bookkeeping (porders.ensure_schema) first, as S1005
            con.commit()
        ensure(con)
        return jsonify(ok=True, kit=KIT, version=VERSION, s1009=KIT_S1009, on=is_on(con), months=checked_months(con))

    def bws_line():
        u, con, kind, err = auth()
        if err:
            return err
        if con.in_transaction:
            con.commit()
        try:
            ensure(con)
            r = jsonify(s1041_line(con, str((u or {}).get("login") or (u or {}).get("user") or "")))
        except Exception as e:                                     # noqa: BLE001
            print("purchase_statement line: %r" % (e,), file=sys.stderr)
            r = jsonify(ok=False, print_open=0, mark_open=0)
            r.status_code = 500                                    # the list shows the door failed, never a quiet 'nothing to do'
        r.headers["Cache-Control"] = "no-store"
        return r

    for rule, ep, fn, meth in (("/finance/porders/bws", "s1007_bws_page", bws_page, ["GET"]),
                               ("/finance/porders/bws/api/line", "s1041_bws_line", bws_line, ["GET"]),
                               ("/finance/porders/bws/api/state", "s1007_bws_state", bws_state, ["GET"]),
                               ("/finance/porders/bws/api/act", "s1007_bws_act", bws_act, ["POST"]),
                               ("/finance/porders/bws/print", "s1007_bws_print", bws_print, ["GET"]),
                               ("/finance/porders/bws/api/healthz", "s1007_bws_healthz", bws_healthz, ["GET"])):
        if ep not in app.view_functions:
            app.add_url_rule(rule, ep, fn, methods=meth)

    view = app.view_functions.get("porders.page")                  # the banner on the Purchase orders page (reception and Darpan)
    if view is not None and not getattr(view, "_s1007", False):
        def page_with_banner(*a, **k):
            rv = view(*a, **k)
            try:
                u, con, kind, err = auth()
                if err or kind == "owner":
                    return rv
                if con.in_transaction:                             # S1037: the login check's own bookkeeping (porders.ensure_schema) first --
                    con.commit()                                   # with a write open, settle() never makes the new month's list (no banner)
                ban = staff_banner(con, _login(u))
                if not ban:
                    return rv
                if isinstance(rv, tuple) and rv and isinstance(rv[0], str):
                    t = rv[0]
                    i = t.find("<body")
                    j = t.find(">", i) if i >= 0 else -1
                    return ((t[:j + 1] + ban + t[j + 1:]) if j >= 0 else (ban + t),) + tuple(rv[1:])
                if isinstance(rv, str):
                    i = rv.find("<body")
                    j = rv.find(">", i) if i >= 0 else -1
                    return rv[:j + 1] + ban + rv[j + 1:] if j >= 0 else ban + rv
                if hasattr(rv, "get_data") and getattr(rv, "status_code", 200) == 200 and "html" in str(getattr(rv, "mimetype", "")):
                    t = rv.get_data(as_text=True)
                    i = t.find("<body")
                    j = t.find(">", i) if i >= 0 else -1
                    if j >= 0:
                        rv.set_data(t[:j + 1] + ban + t[j + 1:])
            except Exception as e:                                 # noqa: BLE001 -- the page as before
                print("purchase_statement banner: %r" % (e,), file=sys.stderr)
            return rv
        page_with_banner._s1007 = True
        app.view_functions["porders.page"] = page_with_banner
    return True


def selftest():
    assert rs(1234567) == "12,345.67" and rs(31338300) == "3,13,383" and rs(-13500) == "−135" and rs(0) == "0"
    assert parse_amount_p("14,298") == 1429800 and parse_amount_p("abc") is None and parse_amount_p("0") is None
    assert parse_date("15-11-2026") == "2026-11-15" and parse_date("5/1/26") == "2026-01-05" and parse_date("31-02-2026") is None
    assert billno("0748") == "748" and billno("A000471") == "A000471" and billno(" 748.0 ") == "748"
    assert last_day("2026-11") == "2026-11-30" and last_day("2026-12") == "2026-12-31" and last_day("2028-02") == "2028-02-29"
    assert dmy("2026-11-02") == "02-11-2026"
    return True

if __name__ == "__main__":
    print("selftest ok" if selftest() else "selftest FAILED")
