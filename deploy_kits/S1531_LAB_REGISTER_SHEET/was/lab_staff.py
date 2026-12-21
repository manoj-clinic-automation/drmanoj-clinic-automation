#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_staff.py -- kit S1198_LAB_STAFF_APP (NK Pathology, session 661, 08-Dec-2026). NK PATHOLOGY'S FILE.

THE OWNER, 20:24 08-Dec-2026, "OK" on mock-up v3.1 YCjGkuJFwXMnkjqmbk9Wdx (K3 of S658_NK_BUILD_PLAN_FINAL), for the
lab staff Ranjeet and Sukhveer (20:25: "later might extend to other staff").

  GET  /finance/lab/subah                  the staff's morning list (Devanagari, taps + number boxes):
                                           DTH PAID -- the DTH receipt no. (bills from 01-Nov-2026; those before the
                                           start date as one batch, ?batch=receipt); Ayushman / TPA -- the IPD no.,
                                           UHID + admission date, an IPD open 7 days, "discharge register entry same?";
                                           a company doubt (the answer only informs the owner); the discharge door
  GET  /finance/lab/subah/discharge        discharge step 1: open Ayushman/TPA IPDs, or type one
  GET  /finance/lab/subah/discharge/ipd    step 2: the summary (dates, every lab bill, total) -> confirm -> the stamp
                                           number on the same screen; "galti ho gayi? radd karein" within 24 h
  POST /finance/lab/subah/api              every staff tap (JSON only)
  GET  /finance/lab/fix                    the owner's page (English): company notes (Change / Seen), correct a record,
                                           open items, stamp numbers, billed after discharge, conflicts, audit trail
  POST /finance/lab/fix/api                the owner's taps (JSON only)
  GET  /finance/lab/logo.png               the NK drop

Writes ONLY its own two tables in /root/labdata/lab.db -- lab_answer (every answer: who, when, old, new) and
lab_discharge (stamp numbers, unique per financial year, a cancelled number never reused). Labmate's tables (bills,
...) and lab_k2's (admissions, ...) are READ, never written. Labmate stays the record of bills and money (A-D257);
money is corrected in Labmate only.
Staff gate: the logins in the finance setting lab.staff.logins (default 'ranjeet,sukhveer') while lab.staff.on = 1;
the owner (darpan.owners) always. Every other login: 403.
"""
import datetime as dt
import json
import os
import re
import sqlite3
import sys

from flask import Response, jsonify, request

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab_look as LK                                                     # noqa: E402 -- S1408: the one look

KIT = "S1198_LAB_STAFF_APP"
HERE = os.path.dirname(os.path.abspath(__file__))
LAB_DB = os.environ.get("LAB_DB", "/root/labdata/lab.db")
LOGO = os.path.join(HERE, "lab_logo.png")
BASE = "/finance/lab/subah"
FIX = "/finance/lab/fix"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
RECEIPT_FROM = "2026-11-01"                     # plan rule 9 (his word 15:21 08-Dec): receipt no. from 01-Nov-2026 only
OLD_FROM = "2026-11-01"                         # the IPD batch reaches back to the same day, never further
IPD_RE = re.compile(r"\bI\.?\s*P\.?\s*D\.?\s*(?:N[O0]\.?\s*)?[-:/#.=\s]{0,4}0*(\d{1,7})\b", re.I)   # = lab_reader S1192
RCPT_RE = re.compile(r"(?:^|[^A-Z])R\s*\.?\s*(?:N[O0]\.?\s*)?[-:/#.=\s]{0,4}0*(\d{1,7})\b", re.I)
DIGITS_RE = re.compile(r"^\s*0*(\d{2,7})\s*$")
NUM_RE = re.compile(r"^\d{1,9}$")
ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DASH = "—"
DEVA = ("https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@400;600;700;800&display=swap")
_fin_db = None


# ------------------------------------------------------------------------------------------------------- mounting
def attach(bp, fin_db_getter):
    """Called by lab_door.py at import time, BEFORE finance_app registers the blueprint."""
    global _fin_db
    _fin_db = fin_db_getter
    bp.add_url_rule(BASE, "s1198_subah", subah)
    bp.add_url_rule(BASE + "/discharge", "s1198_dis1", dis_pick)
    bp.add_url_rule(BASE + "/discharge/ipd", "s1198_dis2", dis_view)
    bp.add_url_rule(BASE + "/api", "s1198_api", staff_api, methods=["POST"])
    bp.add_url_rule(FIX, "s1198_fix", fix_page)
    bp.add_url_rule(FIX + "/api", "s1198_fix_api", fix_api, methods=["POST"])
    bp.add_url_rule("/finance/lab/logo.png", "s1198_logo", logo)
    return bp


# ------------------------------------------------------------------------------------------------- who and settings
def _who():
    for name in ("finance_app", "__main__"):
        m = sys.modules.get(name)
        f = getattr(m, "current_user", None) if m is not None else None
        if callable(f):
            try:
                return f() or {}
            except Exception:                                              # noqa: BLE001
                return {}
    return {}


def user():
    return str(_who().get("user") or "").strip().lower()


def _fin():
    try:
        return _fin_db() if _fin_db else None
    except Exception:                                                      # noqa: BLE001
        return None


def setting(key, default=""):
    con = _fin()
    if con is None:
        return default
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
        return (r[0] if r and r[0] is not None else default)
    except Exception:                                                      # noqa: BLE001
        return default


def owners():
    m = sys.modules.get("darpan_app")
    con = _fin()
    if m is not None and con is not None and callable(getattr(m, "_owners", None)):
        try:
            return set(str(x).lower() for x in m._owners(con))
        except Exception:                                                  # noqa: BLE001
            pass
    v = setting("darpan.owners", "manoj") or "manoj"
    return set(w.strip().lower() for w in v.split(",") if w.strip())


def is_owner(u=None):
    u = user() if u is None else u
    return bool(u) and u in owners()


def staff_logins():
    v = setting("lab.staff.logins", "ranjeet,sukhveer")
    return set(w.strip().lower() for w in (v or "").split(",") if w.strip())


def is_staff(u=None):
    u = user() if u is None else u
    if is_owner(u):
        return True
    return bool(u) and str(setting("lab.staff.on", "0")).strip() == "1" and u in staff_logins()


def start_day():
    v = str(setting("lab.staff.since", "") or "").strip()
    return v if ISO_RE.match(v) else today()


def per_day(key, default):
    try:
        return max(0, min(20, int(setting(key, str(default)))))
    except Exception:                                                      # noqa: BLE001
        return default


# ---------------------------------------------------------------------------------------------------- small helpers
def now():
    return dt.datetime.now(IST)


def today():
    return now().date().isoformat()


def stamp():
    return now().strftime("%Y-%m-%d %H:%M:%S")


def days_ago(n, base=None):
    b = dt.date.fromisoformat(base or today())
    return (b - dt.timedelta(days=n)).isoformat()


def fy_of(iso):
    if not iso or not ISO_RE.match(iso[:10]):
        return None
    y, m = int(iso[:4]), int(iso[5:7])
    a = y if m >= 4 else y - 1
    return "%d-%02d" % (a, (a + 1) % 100)


def dm(iso):
    """'14 Dec' (S1408)."""
    return LK.day_s(iso[:10]) if iso and ISO_RE.match(iso[:10]) else DASH


def dmy(iso):
    return ("%s %s" % (dm(iso), iso[:4])) if iso and ISO_RE.match(iso[:10]) else DASH


def esc(s):
    return ("%s" % ("" if s is None else s)).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace(
        '"', "&quot;").replace("'", "&#39;")


def inr(x):
    try:
        v = int(round(float(x or 0)))
    except Exception:                                                      # noqa: BLE001
        return DASH
    s = str(abs(v))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return ("₹ -" if v < 0 else "₹ ") + s


def klass(company):
    t = ("%s" % (company or "")).upper()
    if "AYUSH" in t:
        return "ayushman"
    if "CASHLESS" in t or "TPA" in t:
        return "tpa"
    if "DTH" in t and ("OPD" in t or "IPD" in t):
        return "dth_paid"
    if "NKP" in t:
        return "nkp"
    return "none" if not t.strip() else "other"


def ipd_of(oth):
    m = IPD_RE.search(("%s" % (oth,)) if oth is not None else "")
    return m.group(1) if m else None


def receipt_of(oth):
    """The DTH receipt no. in Labmate's 'other ref no.': R-15.., RNO=.., R.NO ..; or a bare number when no IPD is
    written. Never guessed from an IPD."""
    s = ("%s" % (oth,)).strip() if oth is not None else ""
    if not s:
        return None
    m = RCPT_RE.search(s)
    if m:
        return m.group(1)
    if not IPD_RE.search(s):
        m = DIGITS_RE.match(s)
        if m:
            return m.group(1)
    return None


SCHEME_HI = {"ayushman": "आयुष्मान", "tpa": "TPA", "dth_paid": "DTH PAID", "nkp": "1 NKP", "none": "कोई नहीं",
             "other": "दूसरी"}
SCHEME_EN = {"ayushman": "Ayushman", "tpa": "TPA", "dth_paid": "DTH PAID", "nkp": "1 NKP (Self)", "none": "none",
             "other": "other"}


# ---------------------------------------------------------------------------------------------------- the database
SCHEMA = (
    "CREATE TABLE IF NOT EXISTS lab_answer (id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL,"
    " key TEXT NOT NULL, field TEXT NOT NULL, value TEXT, old TEXT, who TEXT, at TEXT, via TEXT, status TEXT,"
    " note TEXT)",
    "CREATE INDEX IF NOT EXISTS lab_answer_k ON lab_answer (kind, key, field)",
    "CREATE TABLE IF NOT EXISTS lab_discharge (id INTEGER PRIMARY KEY AUTOINCREMENT, ipd TEXT NOT NULL,"
    " fy TEXT NOT NULL, scheme TEXT, name TEXT, uhid TEXT, doa TEXT, dod TEXT, bills INTEGER, total REAL,"
    " detail TEXT, stamp_fy TEXT NOT NULL, stamp_no INTEGER NOT NULL, who TEXT, at TEXT, cancelled_at TEXT,"
    " cancelled_by TEXT, UNIQUE (stamp_fy, stamp_no))",
    "CREATE INDEX IF NOT EXISTS lab_discharge_i ON lab_discharge (ipd, fy)",
)


def con_rw(path=None):
    p = path or LAB_DB
    if not os.path.isfile(p):
        raise FileNotFoundError(p)
    c = sqlite3.connect(p, timeout=20)
    c.execute("PRAGMA busy_timeout=20000")
    for s in SCHEMA:
        c.execute(s)
    c.commit()
    return c


def has(c, t):
    return c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone() is not None


def answers(c):
    """(kind, key, field) -> the newest row, as a dict."""
    out = {}
    for r in c.execute("SELECT id, kind, key, field, value, old, who, at, via, status, note FROM lab_answer ORDER BY id"):
        d = dict(zip(("id", "kind", "key", "field", "value", "old", "who", "at", "via", "status", "note"), r))
        out[(d["kind"], d["key"], d["field"])] = d
    return out


def answer(c, kind, key, field, value, who, via, old=None, status=None, note=None):
    c.execute("INSERT INTO lab_answer (kind, key, field, value, old, who, at, via, status, note)"
              " VALUES (?,?,?,?,?,?,?,?,?,?)", (kind, key, field, value, old, who, stamp(), via, status, note))


def bkey(source, refno):
    return "%s|%s" % (source, refno)


def akey(ipd, fy):
    return "%s|%s" % (ipd, fy)


def bills_rows(c, since):
    return c.execute("SELECT source, refno, bill_date, srlno, name, net, company, oth_refno, ipd_no, receipt, fy, refby"
                     " FROM bills WHERE cancelled=0 AND bill_date>=? ORDER BY bill_date, CAST(srlno AS INTEGER),"
                     " refno", (since,)).fetchall()


def admission_info(c, ans, ipd, fy):
    """UHID and admission date of one IPD + FY: the staff's or owner's answer first, else the discharge workbook's
    row (lab_k2's admissions), else nothing."""
    k = akey(ipd, fy)
    uh = ans.get(("adm", k, "uhid"))
    da = ans.get(("adm", k, "doa"))
    uhid = uh["value"] if uh and uh["value"] else None
    doa = da["value"] if da and da["value"] else None
    row = None
    if has(c, "admissions"):
        row = c.execute("SELECT id, uhid, doa, dod, name, scheme, paid_month FROM admissions WHERE ipd=? AND fy=?"
                        " ORDER BY id DESC LIMIT 1", (str(ipd), fy)).fetchone()
    if row:
        uhid = uhid or (row[1] or None)
        doa = doa or (row[2] or None)
    return {"uhid": uhid, "doa": doa, "excel": row}


def ipd_bills(c, ans, ipd, fy):
    """Every live bill of one IPD + FY: Labmate's own IPD reading, or the staff's answer for a bill Labmate lacks."""
    out = []
    taken = set()
    for r in c.execute("SELECT source, refno, bill_date, srlno, name, net, company FROM bills WHERE cancelled=0"
                       " AND ipd_no=? AND fy=? ORDER BY bill_date, refno", (str(ipd), fy)):
        out.append(r)
        taken.add(bkey(r[0], r[1]))
    for (kind, key, field), a in ans.items():
        if kind == "bill" and field == "ipd" and a["value"] == str(ipd) and key not in taken:
            src, ref = key.split("|", 1)
            r = c.execute("SELECT source, refno, bill_date, srlno, name, net, company FROM bills WHERE source=? AND"
                          " refno=? AND cancelled=0", (src, ref)).fetchone()
            if r and fy_of(r[2]) == fy:
                out.append(r)
                taken.add(key)
    out.sort(key=lambda r: (r[2] or "", r[1]))
    return out


def discharged(c):
    return {akey(i, f): {"id": d, "dod": o, "stamp": "%s/%s" % (sf, sn)} for (d, i, f, o, sf, sn) in c.execute(
        "SELECT id, ipd, fy, dod, stamp_fy, stamp_no FROM lab_discharge WHERE cancelled_at IS NULL")}


# ---------------------------------------------------------------------------------------------- the morning items
def items(c, ans=None, day=None):
    """Everything the staff list asks, plus the batches. Read only."""
    ans = answers(c) if ans is None else ans
    day = day or today()
    start = start_day()
    out = {"receipt": [], "receipt_old": [], "ipd": [], "ipd_old": [], "uhid": [], "open7": [], "register": [],
           "company": []}
    bills = bills_rows(c, min(RECEIPT_FROM, OLD_FROM))
    for (src, ref, d, srl, name, net, comp, oth, ipd, rcpt, fy, refby) in bills:
        if not d or d >= day:                                  # the morning list asks about yesterday and before
            continue
        if LK.J.is_bulk(srl):                                  # S1408 (his word): the 7000 / 8000 sugar series is no
            continue                                           # patient of this list -- no IPD, receipt or company asked
        k = bkey(src, ref)
        cl = klass(comp)
        line = {"key": k, "date": d, "srl": srl, "name": name or "", "net": net, "company": comp or "",
                "class": cl, "oth": oth or "", "doctor": LK.doc(refby)}
        if cl == "dth_paid" and d >= RECEIPT_FROM and not receipt_of(oth) and ("bill", k, "receipt") not in ans:
            (out["receipt"] if d >= start else out["receipt_old"]).append(line)
        if cl in ("ayushman", "tpa") and not ipd and ("bill", k, "ipd") not in ans:
            (out["ipd"] if d >= start else out["ipd_old"]).append(line)
        if cl in ("nkp", "none", "other") and d >= OLD_FROM and (ipd_of(oth) or receipt_of(oth)) \
                and ("company", k, "class") not in ans:
            line["why"] = ("IPD %s" % ipd_of(oth)) if ipd_of(oth) else ("रसीद %s" % receipt_of(oth))
            out["company"].append(line)
    # admissions from Labmate's IPDs (current and last FY), Ayushman / TPA only
    dis = discharged(c)
    fys = [fy_of(day), fy_of(days_ago(365, day))]
    rows = c.execute("SELECT ipd_no, fy, class, first_bill, last_bill, bills, net_total FROM admissions_labmate"
                     " WHERE class IN ('ayushman','tpa') AND fy IN (?,?) AND last_bill>=? ORDER BY first_bill DESC",
                     (fys[0], fys[1], OLD_FROM)).fetchall() if has(c, "admissions_labmate") else []
    uh_new, uh_old, in_old = [], [], []
    for (ipd, fy, cl, first, last, n, net) in rows:
        k = akey(ipd, fy)
        info = admission_info(c, ans, ipd, fy)
        nm = c.execute("SELECT name, refby FROM bills WHERE ipd_no=? AND fy=? AND cancelled=0 ORDER BY bill_date DESC"
                       " LIMIT 1", (str(ipd), fy)).fetchone()
        a = {"doctor": LK.doc(nm[1]) if nm else "", "key": k, "ipd": ipd, "fy": fy, "class": cl, "first": first, "last": last, "bills": n, "net": net,
             "name": (nm[0] if nm else "") or "", "uhid": info["uhid"], "doa": info["doa"]}
        if not info["uhid"] or not info["doa"]:
            (uh_new if (first or "") >= start else uh_old).append(a)
        ex = info["excel"]
        snooze = ans.get(("adm", k, "still_in"))
        snoozed = bool(snooze and (snooze["value"] or "") > day)
        if k not in dis and not (ex and ex[3]) and (first or "9") <= days_ago(7, day) and not snoozed:
            if (first or "") >= start:
                out["open7"].append(a)
            elif (last or "") >= days_ago(OPEN_OLD_DAYS, day):
                in_old.append(a)
    # S1408: the IPDs already open when the app began -- a few a day, the oldest first, beside the new ones
    in_old.sort(key=lambda a: a["first"] or "")
    out["open7"] += in_old[:max(0, per_day("lab.staff.open_old_per_day", 2) - _old_asked(c, ans, start, day))]
    uh_old.sort(key=lambda a: a["first"] or "")
    out["uhid"] = uh_new + uh_old[:per_day("lab.staff.uhid_per_day", 3)]
    out["uhid_waiting"] = len(uh_old) - min(len(uh_old), per_day("lab.staff.uhid_per_day", 3))
    # the discharge register: an unpaid admission of the workbook, oldest discharge first, a few at a time
    if has(c, "admissions"):
        n = per_day("lab.staff.register_per_day", 2)
        for (aid, fy, sch, nm, ipd, doa, dod, amt) in c.execute(
                "SELECT id, fy, scheme, name, ipd, doa, dod, amount FROM admissions WHERE source='excel'"
                " AND scheme IN ('ayushman','tpa') AND COALESCE(TRIM(paid_month),'')='' AND COALESCE(dod,'')<>''"
                " ORDER BY dod DESC, id DESC"):
            if ("register", str(aid), "same") in ans:
                continue
            if len(out["register"]) >= n:
                break
            out["register"].append({"key": str(aid), "fy": fy, "class": sch, "name": nm or "", "ipd": ipd or "",
                                    "doa": doa, "dod": dod, "amount": amt})
    return out


OPEN_OLD_DAYS = 45


def _old_asked(c, ans, start, day):
    """How many of the old open IPDs were answered today (still in, or discharged)."""
    n = 0
    if not has(c, "admissions_labmate"):
        return 0
    for (ipd, fy) in c.execute("SELECT ipd_no, fy FROM admissions_labmate WHERE first_bill<?", (start,)).fetchall():
        x = ans.get(("adm", akey(ipd, fy), "still_in"))
        n += 1 if x and (x["value"] or "") == days_ago(-7, day) else 0
    if has(c, "lab_discharge"):
        n += c.execute("SELECT COUNT(*) FROM lab_discharge d JOIN admissions_labmate a ON a.ipd_no=d.ipd AND a.fy=d.fy"
                       " WHERE d.at>=? AND d.cancelled_at IS NULL AND a.first_bill<?", (day, start)).fetchone()[0]
    return n


def name_key(s):
    """A patient's name for matching one bill to an admission: capitals, no titles, no marks."""
    w = [x for x in re.sub(r"[^A-Z ]+", " ", ("%s" % (s or "")).upper()).split()
         if x not in ("MR", "MRS", "MS", "SMT", "KM", "KUMARI", "SHRI", "SRI", "MD", "MOHD", "BABY", "MASTER", "DR")]
    return " ".join(w)


def same_name_ipd(x, opens):
    """The one open IPD of the same name for a bill with no IPD number, or None (two of a name = no suggestion)."""
    k = name_key(x["name"])
    hit = [a for a in opens if k and name_key(a["name"]) == k and (a["first"] or "") <= x["date"]]
    return hit[0] if len(hit) == 1 else None


def open_ipds(c, ans=None, day=None):
    """Ayushman / TPA IPDs with a lab bill in the last 45 days and no discharge filed."""
    ans = answers(c) if ans is None else ans
    day = day or today()
    dis = discharged(c)
    out = []
    if not has(c, "admissions_labmate"):
        return out
    for (ipd, fy, cl, first, last, n, net) in c.execute(
            "SELECT ipd_no, fy, class, first_bill, last_bill, bills, net_total FROM admissions_labmate WHERE class IN"
            " ('ayushman','tpa') AND last_bill>=? ORDER BY first_bill DESC, ipd_no", (days_ago(45, day),)):
        k = akey(ipd, fy)
        if k in dis:
            continue
        info = admission_info(c, ans, ipd, fy)
        if info["excel"] and info["excel"][3]:
            continue
        nm = c.execute("SELECT name, refby FROM bills WHERE ipd_no=? AND fy=? AND cancelled=0 ORDER BY bill_date DESC"
                       " LIMIT 1", (str(ipd), fy)).fetchone()
        out.append({"doctor": LK.doc(nm[1]) if nm else "", "key": k, "ipd": ipd, "fy": fy, "class": cl, "first": first, "bills": n, "net": net,
                    "name": (nm[0] if nm else "") or "", "uhid": info["uhid"], "doa": info["doa"]})
    return out


def test_words(c, refno, source, names):
    """S1513 (session 746, 20-Dec, his photos of 12:06): the bill's tests in the DISCHARGE REGISTER's own words (lab_discharge.billed_items, S1202:
    what was billed, a package with its tests, full names) -- the words Dr Bhawna's register and both Excel files already show. Before, every result
    line of the bill was listed and a code missing from the old name list stood as the code itself (G01S05, G99S01T01). Where the register cannot
    word a bill, its lines as before, with the complete name list and without Labmate's comment lines and the collection charge."""
    import lab_discharge as D                                              # noqa: PLC0415
    import lab_journey as J                                                # noqa: PLC0415
    k = "%s:%s" % (source, refno)
    try:
        ws = D.billed_items(c, [k]).get(k) or []
    except Exception:                                                      # noqa: BLE001
        ws = []
    if ws:
        return ", ".join(ws)
    codes = [r[0] for r in c.execute("SELECT code FROM bill_tests WHERE source=? AND refno=? ORDER BY code",
                                     (source, refno)) if r[0] and not r[0].startswith("G99") and r[0] not in J.FEE]
    try:
        names = dict(names or {}, **J.test_master(c)[0])
    except Exception:                                                      # noqa: BLE001
        pass
    import lab_one_exam as X                                               # S1466
    return ", ".join(X.words(codes, names)) if codes else DASH


def card_words(c, refno, source):
    """S1513: the bill's tests in the cards' short words (lab_journey.tests_of, as every lab card), for Dr Bhawna's admission page; '' when none."""
    import lab_journey as J                                                # noqa: PLC0415
    try:
        return ", ".join(dict.fromkeys(x[1] for x in J.tests_of(c, source, refno) if x[1]))
    except Exception:                                                      # noqa: BLE001
        return ""


def summary(c, ipd, fy, ans=None):
    ans = answers(c) if ans is None else ans
    rows = ipd_bills(c, ans, ipd, fy)
    names = {}
    try:
        import lab_discharge as _ld                                           # S1196's reader of Labmate's names
        names = _ld.test_names(c)
    except Exception:                                                      # noqa: BLE001
        names = {}
    info = admission_info(c, ans, ipd, fy)
    lab = c.execute("SELECT class FROM admissions_labmate WHERE ipd_no=? AND fy=?", (str(ipd), fy)).fetchone() \
        if has(c, "admissions_labmate") else None
    bl = [{"date": r[2], "srl": r[3], "net": r[5], "tests": test_words(c, r[1], r[0], names), "short": card_words(c, r[1], r[0])} for r in rows]
    nm = rows[-1][4] if rows else (info["excel"][4] if info["excel"] else "")
    first = rows[0][2] if rows else None
    return {"ipd": str(ipd), "fy": fy, "name": nm or "", "class": (lab[0] if lab else (info["excel"][5] if info[
        "excel"] else "")), "uhid": info["uhid"], "doa": info["doa"] or first, "bills": bl,
        "total": round(sum((b["net"] or 0) for b in bl), 2)}


def next_stamp(c, sfy):
    r = c.execute("SELECT MAX(stamp_no) FROM lab_discharge WHERE stamp_fy=?", (sfy,)).fetchone()
    if r and r[0]:
        return int(r[0]) + 1
    try:
        return max(1, int(setting("lab.discharge.first_no." + sfy, "1")))
    except Exception:                                                      # noqa: BLE001
        return 1


def file_discharge(c, ipd, fy, dod, who):
    """Writes one discharge with the next stamp number of the FILING day's financial year (plan rule 4)."""
    s = summary(c, ipd, fy)
    if not s["bills"] and not s["name"]:
        raise ValueError("no such IPD")
    sfy = fy_of(today())
    c.execute("BEGIN IMMEDIATE")
    try:
        if c.execute("SELECT 1 FROM lab_discharge WHERE ipd=? AND fy=? AND cancelled_at IS NULL",
                     (str(ipd), fy)).fetchone():
            raise ValueError("already discharged")
        no = next_stamp(c, sfy)
        c.execute("INSERT INTO lab_discharge (ipd, fy, scheme, name, uhid, doa, dod, bills, total, detail, stamp_fy,"
                  " stamp_no, who, at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                  (str(ipd), fy, s["class"], s["name"], s["uhid"], s["doa"], dod, len(s["bills"]), s["total"],
                   json.dumps(s["bills"], ensure_ascii=False), sfy, no, who, stamp()))
        did = c.execute("SELECT last_insert_rowid()").fetchone()[0]
        c.execute("COMMIT")
    except Exception:
        c.execute("ROLLBACK")
        raise
    return did, no


def cancel_discharge(c, did, who, owner=False):
    r = c.execute("SELECT at, cancelled_at FROM lab_discharge WHERE id=?", (did,)).fetchone()
    if not r or r[1]:
        raise ValueError("not open")
    t = dt.datetime.strptime(r[0], "%Y-%m-%d %H:%M:%S").replace(tzinfo=IST)
    if not owner and now() - t > dt.timedelta(hours=24):
        raise ValueError("24 hours over")
    c.execute("UPDATE lab_discharge SET cancelled_at=?, cancelled_by=? WHERE id=? AND cancelled_at IS NULL",
              (stamp(), who, did))
    c.commit()


# ------------------------------------------------------------------------------------------------ staff pages (HI)
CSS = ("body{margin:0;background:#f4f6f8;font-family:'Noto Sans Devanagari',system-ui,sans-serif;color:#1b2430}"
       "a{color:#0B5F5F}*{box-sizing:border-box}input,button{font:inherit}"
       ".wrap{max-width:480px;margin:0 auto}"
       ".hd{background:#0B5F5F;color:#fff;padding:12px 14px;display:flex;align-items:center;gap:10px}"
       ".lg{width:44px;height:44px;background:#fff;border-radius:10px;display:flex;align-items:center;"
       "justify-content:center;flex:none}.lg img{height:36px}"
       ".hd h1{margin:0;font-size:20px;line-height:1.3}.sm{font-size:13px}.o85{opacity:.85}"
       ".back{font-weight:700;font-size:15px;color:#fff;background:rgba(255,255,255,.18);border-radius:8px;"
       "padding:6px 12px;text-decoration:none}"
       ".pill{background:#fff;color:#0B5F5F;border-radius:12px;padding:2px 9px;font-size:13px;font-weight:700}"
       ".pill2{background:#e8f3f3;color:#0B5F5F;border-radius:12px;padding:2px 9px;font-size:12px}"
       ".bd{padding:10px;display:flex;flex-direction:column;gap:14px}"
       "section{display:flex;flex-direction:column;gap:6px}"
       "h2{margin:0;font-size:16px;padding-bottom:3px;border-bottom:2px solid #0B5F5F}h2.am{border-color:#b7791f}"
       "h2.gr{border-color:#9aa5ae}h3{margin:6px 0 0;font-size:14px;color:#0B5F5F}"
       ".cd{background:#fff;border:1px solid #e3e8ec;border-radius:10px;padding:8px 10px;display:flex;"
       "flex-direction:column;gap:6px}.ln{font-size:14px}.ln b{font-size:15px}.mu{color:#56636f}"
       ".row{display:flex;gap:6px;align-items:center;flex-wrap:wrap}"
       ".in{flex:1;min-width:0;height:44px;border:1px solid #c9d2da;border-radius:8px;padding:0 10px;font-size:16px}"
       ".bt{height:44px;border:0;border-radius:8px;background:#0B5F5F;color:#fff;padding:0 16px;font-size:15px;"
       "font-weight:600;cursor:pointer}.bt2{height:44px;border:1px solid #c9d2da;background:#fff;color:#1b2430;"
       "border-radius:8px;padding:0 12px;font-size:14px;cursor:pointer}.bt2.on{border:2px solid #0B5F5F;"
       "background:#e8f3f3;color:#0B5F5F;font-weight:600}.yes{background:#2e8b57}.no{background:#d64545}"
       ".f1{flex:1}.batch{background:#fff8e8;border:1px solid #e7c98a;border-radius:10px;padding:8px 10px;"
       "display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:14px}"
       ".bb{background:#b7791f;color:#fff;border-radius:8px;padding:8px 12px;text-decoration:none;font-weight:600}"
       ".big{height:50px;display:flex;align-items:center;justify-content:center;border-radius:10px;font-size:17px;"
       "font-weight:700;text-decoration:none;border:0;width:100%;cursor:pointer}"
       ".dark{background:#0B5F5F;color:#fff}.ghost{background:#fff;border:2px solid #0B5F5F;color:#0B5F5F}"
       ".msg{font-size:13px;color:#56636f;text-align:center;padding:2px 8px 12px}"
       ".err{background:#fdeeee;border:1px solid #d64545;color:#8a1c1c;border-radius:8px;padding:8px;font-size:14px}"
       ".st{display:flex;align-items:center;gap:8px}.c1{width:32px;height:32px;border-radius:50%;background:#fff;"
       "color:#0B5F5F;font-weight:800;font-size:18px;display:flex;align-items:center;justify-content:center}"
       ".c0{width:28px;height:28px;border-radius:50%;border:2px solid rgba(255,255,255,.6);color:#fff;font-weight:700;"
       "font-size:15px;display:flex;align-items:center;justify-content:center}.bar{width:24px;height:2px;"
       "background:rgba(255,255,255,.5)}.tl{display:flex;justify-content:space-between;gap:8px;"
       "border-top:1px solid #e3e8ec;padding-top:4px;font-size:14px}"
       ".stamp{background:#eaf6ef;border:2px solid #2e8b57;border-radius:12px;padding:10px 12px;display:flex;"
       "align-items:center;gap:12px}.stamp .n{font-size:44px;font-weight:800;line-height:1}"
       ".pk{display:block;text-decoration:none;color:#1b2430}")

JS = r"""
function post(body,el){if(el){el.disabled=true;}
 fetch(location.pathname.indexOf('/fix')>0?'%FIX%/api':'%BASE%/api',{method:'POST',credentials:'same-origin',
  headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}).then(function(r){return r.json()})
 .then(function(j){if(j.ok){if(j.go){location.href=j.go}else{location.reload()}}else{alert(j.error||'नहीं हुआ');
  if(el){el.disabled=false;}}}).catch(function(){alert('नेट नहीं है — फिर से कीजिए');if(el){el.disabled=false;}});}
function val(id){var e=document.getElementById(id);return e?e.value.trim():''}
function pick(el,grp){var bs=document.querySelectorAll('[data-g="'+grp+'"]');for(var i=0;i<bs.length;i++){
 bs[i].classList.remove('on')}el.classList.add('on');var o=document.getElementById(grp+'_o');
 if(o){o.style.display=el.getAttribute('data-v')==='other'?'block':'none'}}
function chosen(grp){var e=document.querySelector('[data-g="'+grp+'"].on');if(!e)return '';
 var v=e.getAttribute('data-v');return v==='other'?val(grp+'_d'):v}
""".replace("%FIX%", FIX).replace("%BASE%", BASE)


def shell(title, body, code=200, lang="hi"):
    html = ("<!doctype html><html lang='%s'><head><meta charset='utf-8'><meta name='viewport' "
            "content='width=device-width,initial-scale=1'><title>%s</title><link rel='stylesheet' href='%s'>"
            "<style>%s</style><style>%s</style></head><body><div class='wrap'>%s</div><script>%s</script></body></html>"
            % (lang, esc(title), DEVA, CSS, LK.THEME, body, JS))
    return Response(html, status=code, mimetype="text/html", headers={"Cache-Control": "no-store"})


def header(title, sub="", back=None, right=""):
    """The top bar, one line (S1408, his 13:54): the page at the left, who and the date at the right."""
    b = ("<a class='back' href='%s' aria-label='Back'>‹</a>" % esc(back)) if back else ""
    m = re.match(r"^(\d{1,2} [A-Z][a-z]{2}) · (.+)$", sub or "")
    if m:
        sub = "%s · %s" % (m.group(2), m.group(1))
    return "<div class='hd'>%s<h1>%s</h1>%s%s</div>" % (b, esc(title), ("<span class='sub'>%s</span>" % sub) if sub else "",
                                                      right)


def no_entry():
    return shell("NK Pathology", header("सुबह की लिस्ट") +
                 "<div class='bd'><div class='err'>ये पेज अभी आपके लिए चालू नहीं है।</div></div>", 403)


DAYS = ["सोम", "मंगल", "बुध", "गुरु", "शुक्र", "शनि", "रवि"]


def _bill_row(x, third="", tone="", extra="", right="", below="", attr=""):
    return LK.row(x["name"], " · ".join(v for v in (("Lab No. %s" % x["srl"]) if x["srl"] else "", dm(x["date"]), extra) if v),
                  " · ".join(v for v in (third, x.get("doctor")) if v), tone, right=right, below=below, attr=attr)


def _num_in(fid, ph, js):
    return "<input class='kin' id='%s' inputmode='numeric' aria-label='%s' placeholder='%s'>%s" % (
        fid, ph, ph, LK.btn("सेव", js, "go"))


def _save_num(field, key, fid):
    return "post({a:'%s',key:%s,v:val('%s')},this)" % (field, json.dumps(key), fid)


def card_receipt(x, i):
    return _bill_row(x, inr(x["net"]), right=_num_in("r%d" % i, "रसीद नं.", _save_num("receipt", x["key"], "r%d" % i)))


def card_ipd(x, i, hit=None):
    """S1408: an open IPD of the same name is offered first; another number opens the box."""
    fid = "i%d" % i
    box = _num_in(fid, "IPD नं.", _save_num("ipd", x["key"], fid))
    if not hit:
        return _bill_row(x, extra=SCHEME_HI.get(x["class"], ""), right=box)
    yes = LK.btn("हाँ, IPD %s" % hit["ipd"], "post({a:'ipd',key:%s,v:%s},this)" % (
        json.dumps(x["key"]), json.dumps(str(hit["ipd"]))), "go")
    other = LK.btn("दूसरा नंबर", "this.parentNode.style.display='none';document.getElementById('%sb').style.display='flex'"
                   % fid)
    h = _bill_row(x, "इसी नाम का मरीज़ भर्ती है: IPD %s" % hit["ipd"], "b", SCHEME_HI.get(x["class"], ""), below=yes + other)
    return h[:-len("</div>")] + "<div class='ku' id='%sb' style='display:none'>%s</div></div>" % (fid, box)


def card_uhid(a, i):
    g = "d%d" % i
    f = a["first"]
    chips = "".join("<button type='button' class='kbt%s' data-g='%s' data-v='%s' onclick=\"pick(this,'%s')\">%s</button>"
                    % (" on" if k == 0 else "", g, v, g, w) for k, (v, w) in enumerate(
                        [(f, dm(f)), (days_ago(1, f) if f else "", dm(days_ago(1, f)) if f else DASH),
                         ("other", "और")]))
    known = a["doa"]
    h = LK.row(a["name"], "IPD %s · %s · पहला बिल %s" % (a["ipd"], SCHEME_HI.get(a["class"], ""), dm(f)), a["doctor"], below=(
        "<input class='kin' style='flex:1' id='u%d' inputmode='numeric' aria-label='UHID' placeholder='UHID' value='%s'>%s" % (
            i, esc(a["uhid"] or ""), LK.btn("सेव", "post({a:'uhid',key:%s,uhid:val('u%d'),doa:chosen('%s')},this)" % (
                json.dumps(a["key"]), i, g), "go"))))
    return h[:-len("</div>")] + (
        "<div class='ku' style='align-items:center'><span class='ks'>भर्ती</span>%s</div><div id='%s_o' style='display:none;"
        "padding-top:6px'><input class='kin' type='date' id='%s_d' value='%s' style='width:100%%'></div></div>" % (
            chips, g, g, esc(known or f or "")))


def card_open7(a):
    since = a["doa"] or a["first"]
    n = (dt.date.fromisoformat(today()) - dt.date.fromisoformat(since[:10])).days if since and ISO_RE.match(since[:10]) else 0
    return LK.row(a["name"], "IPD %s · %s" % (a["ipd"], SCHEME_HI.get(a["class"], "")),
                  " · ".join(v for v in ("भर्ती %s" % dm(since), ("%d दिन" % n) if n > 14 else "", a["doctor"]) if v), "r" if n > 14 else "", right=(
                      "<a class='kbt go' href='%s/discharge/ipd?ipd=%s&amp;fy=%s'>डिस्चार्ज</a>%s" % (
                          BASE, esc(a["ipd"]), esc(a["fy"]),
                          LK.btn("भर्ती है", "post({a:'still_in',key:%s},this)" % json.dumps(a["key"])))))


def card_register(r):
    return LK.row(r["name"], "IPD %s · %s · %s" % (r["ipd"] or DASH, SCHEME_HI.get(r["class"], ""), inr(r["amount"])),
                  "भर्ती %s · डिस्चार्ज %s" % (dm(r["doa"]), dm(r["dod"])), right=(
                      LK.btn("नहीं", "post({a:'register',key:%s,v:'nahi'},this)" % json.dumps(r["key"]), "rd") +
                      LK.btn("हाँ", "post({a:'register',key:%s,v:'haan'},this)" % json.dumps(r["key"]), "gn")))


def card_company(x):
    return _bill_row(x, "Labmate: %s, पर %s लिखा है" % (x["company"] or "—", x["why"]), extra=inr(x["net"]), below="".join(
        LK.btn(w, "post({a:'company',key:%s,v:'%s'},this)" % (json.dumps(x["key"]), v)) for v, w in
        (("nkp", "Self"), ("ayushman", "आयुष्मान"), ("tpa", "TPA"), ("dth_paid", "DTH PAID"))))


def subah():
    u = user()
    if not is_staff(u):
        return no_entry()
    try:
        c = con_rw()
    except Exception as ex:                                                # noqa: BLE001
        return shell("NK Pathology", header("सुबह की लिस्ट") + "<div class='bd'><div class='err'>लैब का डेटा अभी नहीं"
                     " मिला (%s)</div></div>" % esc(type(ex).__name__), 503)
    try:
        it = items(c)
        opens = open_ipds(c) if (it["ipd"] or it["ipd_old"]) else []
        batch = request.args.get("batch", "")
        if batch in ("receipt", "ipd"):
            lst = it["receipt_old" if batch == "receipt" else "ipd_old"]
            cards = [card_receipt(x, i) if batch == "receipt" else card_ipd(x, i, same_name_ipd(x, opens))
                     for i, x in enumerate(lst)]
            ttl = "पुराने बिल: रसीद" if batch == "receipt" else "पुराने बिल: IPD"
            return shell("NK Pathology", header(ttl, "%d पेंडिंग" % len(lst), back=BASE) +
                         "<div class='bd'><section>%s</section></div>" % (
                             LK.box(cards) if cards else "<div class='cd'>सब हो गया।</div>"))
        n = sum(len(it[k]) for k in ("receipt", "ipd", "uhid", "open7", "register", "company"))
        parts = [header("सुबह की लिस्ट", "%s · %s" % (dm(today()), esc(who_name(u))),
                        right="<span class='pill'>%d पेंडिंग</span>" % n), "<div class='bd'>"]
        old, iold = it["receipt_old"], it["ipd_old"]

        def part(title, cards, cls="", tone=""):
            if cards:
                parts.append(LK.sec("%s · %d" % (title, len(cards)), LK.box(cards, tone), cls))
        part("IPD नंबर", [card_ipd(x, i, same_name_ipd(x, opens)) for i, x in enumerate(it["ipd"])], "bl", "b")
        part("DTH PAID: रसीद नंबर", [card_receipt(x, i) for i, x in enumerate(it["receipt"])], "am")
        part("UHID, भर्ती की तारीख", [card_uhid(a, i) for i, a in enumerate(it["uhid"])])
        part("डिस्चार्ज हुआ?", [card_open7(a) for a in it["open7"]])
        part("रजिस्टर में एंट्री वैसी ही है?", [card_register(r) for r in it["register"]])
        part("कंपनी सही है?", [card_company(x) for x in it["company"]], "gr")
        if old or iold:
            links = [LK.row("%s नंबर · %d" % (w, len(x)), "", right="<a class='kbt go' href='%s?batch=%s'>शुरू ›</a>" % (BASE, k))
                     for w, x, k in (("IPD", iold, "ipd"), ("रसीद", old, "receipt")) if x]
            parts.append(LK.fold("पुराने बिल: %s" % " · ".join("%s %d" % (w, len(x)) for w, x in (("IPD", iold), ("रसीद", old))
                                                              if x), LK.box(links), "खोलें"))
        if n == 0 and not old and not iold:
            parts.append("<div class='cd'>आज का सब हो गया।</div>")
        parts.append("<section><a class='big dark' href='/finance/lab/aaya'>सैंपल आया — स्लिप नं. + लैब नं. ›</a>"
                     "</section>")                                         # S1208: reception's slip entry
        parts.append("</div>")
        return shell("सुबह की लिस्ट — NK Pathology", "".join(parts))
    finally:
        c.close()


def who_name(u):
    """A login as people say it: Ranjit, Sukhveer, Dr Bhawna."""
    return LOGIN_NAMES.get((u or "").lower(), (u or "").capitalize())


LOGIN_NAMES = {"ranjeet": "Ranjit", "bhawna": "Dr Bhawna", "manoj": "Dr Manoj"}


def steps(n):
    if n == 1:
        return ("<div class='st' style='padding:0 14px 12px;background:#0B5F5F;color:#fff'><span class='c1'>1</span>"
                "<b>IPD चुनिए</b><span class='bar'></span><span class='c0'>2</span><span class='sm o85'>पक्का</span></div>")
    return ("<div class='st' style='padding:0 14px 12px;background:#0B5F5F;color:#fff'><span class='c0' "
            "style='background:rgba(255,255,255,.35);border:0'>✓</span><span class='sm o85'>IPD चुना</span><span "
            "class='bar'></span><span class='c1'>2</span><b>%s</b></div>" % ("पक्का हो गया" if n == 3 else
                                                                               "देखकर पक्का कीजिए"))


def dis_pick():
    if not is_staff():
        return no_entry()
    c = con_rw()
    try:
        lst = open_ipds(c)
        err = ""
        q = (request.args.get("ipd") or "").strip().lstrip("0")
        if q:
            hit = [a for a in lst if str(a["ipd"]) == q]
            if len(hit) == 1:
                return Response("", 302, {"Location": "%s/discharge/ipd?ipd=%s&fy=%s" % (BASE, hit[0]["ipd"],
                                                                                         hit[0]["fy"])})
            err = "<div class='err'>IPD %s खुले IPD में नहीं मिला।</div>" % esc(q)
        cards = "".join(
            "<a class='pk kr' href='%s/discharge/ipd?ipd=%s&fy=%s'><span class='ln'><b>IPD %s · %s</b><br><span "
            "class='ks'>%s%s · भर्ती %s · %d बिल · %s%s</span></span></a>"
            % (BASE, esc(a["ipd"]), esc(a["fy"]), esc(a["ipd"]), esc(a["name"]), SCHEME_HI.get(a["class"], ""),
               (" · " + esc(a["doctor"])) if a["doctor"] else "", dm(a["doa"] or a["first"]), a["bills"] or 0, inr(a["net"]),
               "" if a["uhid"] else " · <b style='color:#6B4200'>UHID नहीं</b>") for a in lst)
        body = (header("डिस्चार्ज · आयुष्मान / TPA", back=BASE) + steps(1) +
                "<div class='bd' style='gap:8px'>%s<form class='row' method='get' action='%s/discharge'><label for='q' "
                "style='font-weight:600'>IPD</label><input class='in' id='q' name='ipd' inputmode='numeric' "
                "style='font-size:19px;font-weight:600;border:2px solid #0B5F5F'><button class='bt' type='submit'>आगे ›"
                "</button></form><div class='sm mu'>या खुले IPD में से टैप कीजिए</div>%s</div>"
                % (err, BASE, LK.box([cards]) if cards else "<div class='cd'>कोई खुला IPD नहीं।</div>"))
        return shell("डिस्चार्ज — NK Pathology", body)
    finally:
        c.close()


def dis_view():
    if not is_staff():
        return no_entry()
    ipd = (request.args.get("ipd") or "").strip()
    fy = (request.args.get("fy") or "").strip()
    c = con_rw()
    try:
        done = None
        if (request.args.get("done") or "").isdigit():
            r = c.execute("SELECT id, stamp_no, at, cancelled_at, dod FROM lab_discharge WHERE id=? AND ipd=? AND fy=?",
                          (int(request.args["done"]), ipd, fy)).fetchone()
            done = r
        s = summary(c, ipd, fy)
        if not s["bills"]:
            return shell("डिस्चार्ज", header("डिस्चार्ज", back=BASE + "/discharge") +
                         "<div class='bd'><div class='err'>IPD %s के बिल नहीं मिले।</div></div>" % esc(ipd), 404)
        rows = "".join("<div class='tl'><span>%s · %s</span><b>%s</b></div>" % (dm(b["date"]), esc(b["tests"]),
                                                                             inr(b["net"])) for b in s["bills"])
        bills = ("<div class='cd'><b style='font-size:15px'>लैब बिल (%d)</b>%s<div class='tl' style='border-top:2px solid"
                 " #1b2430;font-size:16px'><b>कुल</b><b>%s</b></div></div>" % (len(s["bills"]), rows, inr(s["total"])))
        pat = ("<div class='cd'><div class='ln'><b style='font-size:16px'>%s</b><br><span class='mu'>%s · UHID %s · भर्ती "
               "%s</span></div></div>" % (esc(s["name"]), SCHEME_HI.get(s["class"], ""), esc(s["uhid"] or "नहीं"),
                                          dmy(s["doa"])))
        if done:
            ok = not done[3]
            st = ("<div class='stamp'><div class='n'>%s</div><div class='ln'><b style='color:#2e8b57'>डिस्चार्ज हो गया"
                  "</b><br>ये नंबर डिस्चार्ज बुकिंग स्लिप पर लिखिए।</div></div>" % done[1]) if ok else \
                ("<div class='err'>डिस्चार्ज रद्द हो गया (नंबर %s)।</div>" % done[1])
            acts = ("<div class='row'><a class='big dark f1' href='%s/discharge'>अगला डिस्चार्ज ›</a><a class='big f1' "
                    "style='background:#fff;border:1px solid #c9d2da;color:#1b2430;font-size:15px' href='%s'>सुबह की "
                    "लिस्ट</a></div>" % (BASE, BASE))
            if ok:
                acts += ("<div class='row' style='justify-content:space-between;margin-top:6px'><span class='mu'>गलती हो "
                         "गई?</span><button class='bt2' style='border-color:#d64545;color:#d64545;font-weight:700' "
                         "onclick=\"if(armed(this,'पक्का रद्द करें?'))post({a:'cancel',id:%d},this)\">रद्द करें</button></div>"
                         % done[0])
            body = header("डिस्चार्ज · IPD %s" % ipd, back=BASE + "/discharge") + steps(3) + \
                "<div class='bd' style='gap:8px'>%s%s<div class='ln'>डिस्चार्ज %s</div>%s%s</div>" % (
                    st, pat, dmy(done[4]), bills, acts)
            return shell("डिस्चार्ज — NK Pathology", body)
        dis = discharged(c).get(akey(ipd, fy))
        if dis:
            return Response("", 302, {"Location": "%s/discharge/ipd?ipd=%s&fy=%s&done=%s" % (BASE, ipd, fy, dis["id"])})
        t, y = today(), days_ago(1)
        chips = "".join("<button class='bt2%s' data-g='dd' data-v='%s' onclick=\"pick(this,'dd')\">%s</button>"
                        % (" on" if k == 0 else "", v, w) for k, (v, w) in enumerate(
                            [(t, "आज " + dm(t)), (y, "कल " + dm(y)), ("other", "और")]))
        body = (header("डिस्चार्ज · IPD %s" % ipd, back=BASE + "/discharge") + steps(2) +
                "<div class='bd' style='gap:8px'>%s<div class='row'><span style='font-weight:600'>डिस्चार्ज</span>%s</div>"
                "<div id='dd_o' style='display:none'><input class='in' type='date' id='dd_d' value='%s' "
                "style='width:100%%'></div>%s<button class='big dark' onclick=\"post({a:'discharge',ipd:'%s',fy:'%s',"
                "dod:chosen('dd')},this)\">डिस्चार्ज पक्का करें</button></div>"
                % (pat, chips, t, bills, esc(ipd), esc(fy)))
        return shell("डिस्चार्ज — NK Pathology", body)
    finally:
        c.close()


def _bad(msg, code=400):
    return jsonify({"ok": False, "error": msg}), code


def staff_api():
    u = user()
    if not is_staff(u):
        return _bad("अनुमति नहीं", 403)
    if not request.is_json:
        return _bad("JSON only", 415)
    j = request.get_json(silent=True) or {}
    a = str(j.get("a") or "")
    key = str(j.get("key") or "")[:80]
    v = str(j.get("v") or "").strip()
    c = con_rw()
    try:
        if a in ("receipt", "ipd"):
            v = v.lstrip("0") or v
            if not NUM_RE.match(v):
                return _bad("सिर्फ नंबर लिखिए")
            src, _, ref = key.partition("|")
            r = c.execute("SELECT oth_refno, ipd_no FROM bills WHERE source=? AND refno=?", (src, ref)).fetchone()
            if not r:
                return _bad("बिल नहीं मिला")
            old = receipt_of(r[0]) if a == "receipt" else r[1]
            answer(c, "bill", key, a, v, u, "staff", old=old or None)
        elif a == "uhid":
            uh = str(j.get("uhid") or "").strip()
            doa = str(j.get("doa") or "").strip()
            if not uh or len(uh) > 20 or not re.match(r"^[A-Za-z0-9/-]+$", uh):
                return _bad("UHID लिखिए")
            if not ISO_RE.match(doa) or doa > today():
                return _bad("भर्ती की तारीख चुनिए")
            ipd, _, fy = key.partition("|")
            info = admission_info(c, answers(c), ipd, fy)
            answer(c, "adm", key, "uhid", uh, u, "staff", old=info["uhid"])
            answer(c, "adm", key, "doa", doa, u, "staff", old=info["doa"])
        elif a == "still_in":
            answer(c, "adm", key, "still_in", days_ago(-7), u, "staff")
        elif a == "register":
            if v not in ("haan", "nahi"):
                return _bad("हाँ या नहीं")
            answer(c, "register", key, "same", v, u, "staff")
        elif a == "company":
            if v not in ("nkp", "ayushman", "tpa", "dth_paid"):
                return _bad("चुनिए")
            src, _, ref = key.partition("|")
            r = c.execute("SELECT company FROM bills WHERE source=? AND refno=?", (src, ref)).fetchone()
            if not r:
                return _bad("बिल नहीं मिला")
            answer(c, "company", key, "class", v, u, "staff", old=r[0], status="open")
        elif a == "discharge":
            ipd, fy, dod = str(j.get("ipd") or ""), str(j.get("fy") or ""), str(j.get("dod") or "")
            if not ISO_RE.match(dod) or dod > today():
                return _bad("डिस्चार्ज की तारीख चुनिए")
            try:
                did, _no = file_discharge(c, ipd, fy, dod, u)
            except ValueError as ex:
                return _bad("डिस्चार्ज पहले से है" if "already" in str(ex) else "IPD नहीं मिला")
            return jsonify({"ok": True, "go": "%s/discharge/ipd?ipd=%s&fy=%s&done=%d" % (BASE, ipd, fy, did)})
        elif a == "cancel":
            try:
                cancel_discharge(c, int(j.get("id") or 0), u, owner=is_owner(u))
            except ValueError as ex:
                return _bad("24 घंटे निकल गए — डॉ. साहब से कहिए" if "24" in str(ex) else "नहीं हुआ")
            return jsonify({"ok": True})
        else:
            return _bad("?")
        c.commit()
        return jsonify({"ok": True})
    finally:
        c.close()


def logo():
    if not os.path.isfile(LOGO):
        return Response("", 404)
    with open(LOGO, "rb") as fh:
        return Response(fh.read(), mimetype="image/png", headers={"Cache-Control": "private, max-age=86400"})


# ------------------------------------------------------------------------------------------------- the owner (EN)
FCSS = ("body{margin:0;background:#f4f6f8;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;"
        "color:#1b2430}*{box-sizing:border-box}a{color:#0B5F5F}.top{background:#0B5F5F;color:#fff;padding:14px 20px}"
        ".top .in{max-width:1200px;margin:0 auto;display:flex;align-items:center;gap:12px;flex-wrap:wrap}"
        ".lg{width:44px;height:44px;background:#fff;border-radius:10px;display:flex;align-items:center;"
        "justify-content:center}.lg img{height:36px}h1{margin:0;font-size:22px}"
        ".main{max-width:1200px;margin:0 auto;padding:18px 20px;display:flex;flex-direction:column;gap:18px}"
        ".tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}"
        ".tile,.box{background:#fff;border:1px solid #e3e8ec;border-radius:12px;padding:14px}"
        ".tile .k{font-size:13px;color:#56636f}.tile .v{font-size:28px;font-weight:700}"
        ".box{display:flex;flex-direction:column;gap:10px}h2{margin:0;font-size:18px}.note{font-size:13px;"
        "color:#56636f}.tw{overflow-x:auto}table{border-collapse:collapse;width:100%}th{text-align:left;"
        "font-weight:600;color:#56636f;font-size:13px;padding:7px;border-bottom:1px solid #c9d2da;white-space:nowrap}"
        "td{padding:7px;border-bottom:1px solid #e3e8ec;font-size:14px;vertical-align:top}"
        "button,.b{height:34px;border:0;background:#0B5F5F;color:#fff;border-radius:8px;padding:0 12px;"
        "font-weight:600;cursor:pointer;font:inherit}button.g{background:#fff;color:#1b2430;border:1px solid #c9d2da;"
        "font-weight:400}input,select{height:36px;border:1px solid #c9d2da;border-radius:8px;padding:0 8px;font:inherit}"
        ".grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px}"
        ".grid label{font-size:13px;color:#56636f;display:block}.grid input,.grid select{width:100%}"
        "tr.red td{background:#fdeeee}")


def fshell(body, code=200):
    html = ("<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-"
            "width,initial-scale=1'><title>Lab corrections — NK Pathology</title><style>%s</style></head><body>%s"
            "<script>%s</script></body></html>" % (FCSS, body, JS))
    return Response(html, status=code, mimetype="text/html", headers={"Cache-Control": "no-store"})


def conflicts(c, ans):
    """An answer Labmate later contradicted: a receipt or IPD now typed in Labmate that differs from the answer."""
    out = []
    for (kind, key, field), a in ans.items():
        if kind != "bill" or field not in ("receipt", "ipd") or a["status"] in ("kept", "labmate"):
            continue
        src, _, ref = key.partition("|")
        r = c.execute("SELECT oth_refno, ipd_no, name, bill_date, srlno FROM bills WHERE source=? AND refno=?",
                      (src, ref)).fetchone()
        if not r:
            continue
        lm = receipt_of(r[0]) if field == "receipt" else r[1]
        if lm and str(lm) != str(a["value"]):
            out.append({"key": key, "field": field, "answer": a["value"], "labmate": lm, "who": a["who"],
                        "at": a["at"], "name": r[2], "date": r[3], "srl": r[4]})
    return out


def counts(c, it):
    rows = []
    for k, w in (("receipt", "Receipt no. — DTH PAID, from the start day"), ("receipt_old", "Receipt no. — DTH PAID,"
                 " the 01-Nov backlog"), ("ipd", "IPD no. — Ayushman / TPA"), ("ipd_old", "IPD no. — the 01-Nov backlog"),
                 ("uhid", "UHID + admission date (shown today)"), ("open7", "IPD open 7 days"),
                 ("register", "Discharge register — entry same? (shown today)"), ("company", "Company doubts")):
        lst = it.get(k, [])
        oldest = min((x.get("date") or x.get("first") or x.get("dod") or "" for x in lst), default="")
        age = (dt.date.fromisoformat(today()) - dt.date.fromisoformat(oldest)).days if ISO_RE.match(oldest or "") else 0
        rows.append((w, len(lst), ("%d days" % age) if lst else DASH))
    return rows


def fix_page():
    if not is_owner():
        return fshell("<div class='main'><div class='box'><b>Not permitted.</b> This page is Dr Manoj's alone.</div>"
                      "</div>", 403)
    c = con_rw()
    try:
        ans = answers(c)
        it = items(c, ans)
        notes = [a for (k, _key, f), a in ans.items() if k == "company" and f == "class" and a["status"] == "open"]
        conf = conflicts(c, ans)
        y = days_ago(1)
        yday = c.execute("SELECT COUNT(*) FROM lab_answer WHERE via='staff' AND at>=? AND at<?", (y, today())).fetchone()[0]
        total = sum(len(it[k]) for k in ("receipt", "receipt_old", "ipd", "ipd_old", "uhid", "open7", "register",
                                         "company"))
        P = ["<div class='top'><div class='in'><div class='lg'><img src='/finance/lab/logo.png' alt='NK Pathology'>"
             "</div><h1>NK Pathology · Lab corrections</h1><span style='margin-left:auto;font-size:13px'>staff list "
             "%s · start day %s</span></div></div><div class='main'>" % (
                 "ON" if str(setting("lab.staff.on", "0")) == "1" else "OFF (staff see nothing yet)", dmy(start_day()))]
        P.append("<div class='tiles'>%s</div>" % "".join(
            "<div class='tile'><div class='k'>%s</div><div class='v' style='color:%s'>%s</div></div>" % x for x in (
                ("Company notes from staff", "#b7791f", len(notes)), ("Open on the staff list", "#1b2430", total),
                ("Answered yesterday", "#2e8b57", yday), ("Labmate changed after an answer", "#d64545", len(conf)))))
        # company notes
        tr = []
        for a in notes:
            src, _, ref = a["key"].partition("|")
            r = c.execute("SELECT name, bill_date, srlno, net, company, receipt, oth_refno FROM bills WHERE source=? AND "
                          "refno=?", (src, ref)).fetchone()
            if not r:
                continue
            blocked = (r[5] or 0) > 0
            act = ("<span class='note'>Labmate receipt exists — change in Labmate</span> <button class='g' "
                   "onclick=\"post({a:'seen',id:%d},this)\">Seen</button>" % a["id"]) if blocked else (
                "<button onclick=\"post({a:'change',id:%d},this)\">Change to %s</button> <button class='g' "
                "onclick=\"post({a:'seen',id:%d},this)\">Seen</button>" % (a["id"], SCHEME_EN.get(a["value"], ""), a["id"]))
            tr.append("<tr><td>%s</td><td>%s · %s · %s</td><td>%s</td><td><b>%s</b></td><td>%s</td><td>%s · %s</td>"
                      "<td style='white-space:nowrap'>%s</td></tr>" % (
                          esc(r[0]), dm(r[1]), esc(r[2] or DASH), inr(r[3]), esc(r[4] or DASH),
                          SCHEME_EN.get(a["value"], a["value"]), esc(ipd_of(r[6]) and "IPD %s typed" % ipd_of(r[6]) or
                                                                     "receipt %s typed" % (receipt_of(r[6]) or "")),
                          esc(a["who"]), esc(a["at"][:16]), act))
        P.append("<div class='box'><h2>Company — what the staff said (for your information)</h2><div class='note'>The "
                 "staff's tap only informs you. Nothing changes unless you press Change; a bill with a Labmate receipt "
                 "is changed in Labmate.</div>%s</div>" % (
                     ("<div class='tw'><table><tr><th>Patient</th><th>Date · Lab No. · ₹</th><th>Labmate says</th><th>"
                      "Staff says</th><th>Why asked</th><th>Staff · when</th><th></th></tr>%s</table></div>" % "".join(tr))
                     if tr else "<div class='note'>None open.</div>"))
        # correct a record
        q = (request.args.get("ipd") or "").strip().lstrip("0")
        qfy = (request.args.get("fy") or fy_of(today())).strip()
        form = ""
        if q:
            info = admission_info(c, ans, q, qfy)
            s = summary(c, q, qfy, ans)
            reg = None
            if info["excel"]:
                rg = ans.get(("register", str(info["excel"][0]), "same"))
                reg = rg["value"] if rg else None
            form = ("<div class='note'>IPD %s · %s · %s · %d lab bills · %s</div><div class='grid'>"
                    "<div><label for='fu'>UHID</label><input id='fu' value='%s'></div>"
                    "<div><label for='fd'>Admitted on</label><input id='fd' type='date' value='%s'></div>"
                    "<div><label for='fr'>Same in Ayushman / TPA discharge register?</label><select id='fr'%s>"
                    "<option value=''>— not asked yet</option><option value='haan'%s>Haan</option><option value='nahi'%s>"
                    "Nahi</option></select></div></div><div><button onclick=\"post({a:'adm',ipd:'%s',fy:'%s',"
                    "uhid:val('fu'),doa:val('fd'),reg:val('fr'),aid:'%s'},this)\">Save — recorded in the audit trail"
                    "</button> <span class='note'>Bills and money are corrected in Labmate only.</span></div>"
                    % (esc(q), esc(qfy), esc(s["name"] or DASH), len(s["bills"]), inr(s["total"]),
                       esc(info["uhid"] or ""), esc(info["doa"] or ""), "" if info["excel"] else " disabled",
                       " selected" if reg == "haan" else "", " selected" if reg == "nahi" else "", esc(q), esc(qfy),
                       esc(str(info["excel"][0]) if info["excel"] else "")))
        P.append("<div class='box'><h2>Correct a record</h2><form method='get' action='%s' style='display:flex;gap:8px;"
                 "flex-wrap:wrap;align-items:center'><label for='qi'>IPD</label><input id='qi' name='ipd' value='%s'>"
                 "<label for='qf'>Year</label><input id='qf' name='fy' value='%s' style='width:90px'><button "
                 "type='submit'>Find</button></form>%s</div>" % (FIX, esc(q), esc(qfy), form))
        # open on the staff list
        P.append("<div class='box'><h2>Open on the staff list</h2><div class='tw'><table><tr><th>Kind</th><th>Open</th>"
                 "<th>Oldest</th></tr>%s</table></div><div class='note'>UHID waiting beyond today's few: %d.</div></div>"
                 % ("".join("<tr><td>%s</td><td>%d</td><td>%s</td></tr>" % r for r in counts(c, it)),
                    it.get("uhid_waiting", 0)))
        # stamps
        sfy = fy_of(today())
        issued = c.execute("SELECT COUNT(*), MAX(stamp_no) FROM lab_discharge WHERE stamp_fy=?", (sfy,)).fetchone()
        nxt = next_stamp(c, sfy)
        setter = ("<span class='note'>Before the first discharge of %s you may set the starting number (the paper "
                  "series' next):</span> <input id='sn' value='%d' inputmode='numeric' style='width:90px'> <button "
                  "onclick=\"post({a:'stamp_start',fy:'%s',v:val('sn')},this)\">Set</button>" % (sfy, nxt, sfy)) \
            if not issued[0] else ""
        P.append("<div class='box'><h2>Discharge stamp numbers</h2><div>%s: %d issued · next <b>%d</b> · restarts "
                 "every 1 April</div>%s</div>" % (sfy, issued[0] or 0, nxt, setter))
        # billed after discharge
        after = []
        for (did, ipd, fy, dod, sno, sfy2) in c.execute("SELECT id, ipd, fy, dod, stamp_no, stamp_fy FROM lab_discharge"
                                                        " WHERE cancelled_at IS NULL"):
            late = [b for b in ipd_bills(c, ans, ipd, fy) if (b[2] or "") > (dod or "9")]
            if late:
                after.append("<tr><td>IPD %s · %s</td><td>%s</td><td>%s / %s</td><td>%s</td></tr>" % (
                    esc(ipd), esc(fy), dmy(dod), sno, sfy2, ", ".join("%s %s" % (dm(b[2]), inr(b[5])) for b in late)))
        P.append("<div class='box'><h2>Billed after discharge</h2>%s</div>" % (
            ("<div class='tw'><table><tr><th>IPD</th><th>Discharged</th><th>Stamp</th><th>Later bills</th></tr>%s"
             "</table></div>" % "".join(after)) if after else "<div class='note'>None.</div>"))
        # audit trail
        au = []
        for cf in conf:
            au.append("<tr class='red'><td>now</td><td>Labmate copy</td><td>%s · %s · Lab No. %s</td><td>%s</td><td>%s "
                      "(%s)</td><td>%s</td><td><b>Labmate changed after an answer</b> <button class='g' onclick=\"post("
                      "{a:'keep',key:'%s',f:'%s'},this)\">Keep %s</button> <button class='g' onclick=\"post({a:'take',"
                      "key:'%s',f:'%s'},this)\">Take %s</button></td></tr>" % (
                          esc(cf["name"]), dm(cf["date"]), esc(cf["srl"] or DASH), cf["field"], esc(cf["answer"]),
                          esc(cf["who"]), esc(cf["labmate"]), esc(cf["key"]), cf["field"], esc(cf["answer"]),
                          esc(cf["key"]), cf["field"], esc(cf["labmate"])))
        for (aid, kind, key, field, value, old, who, at, via, status) in c.execute(
                "SELECT id, kind, key, field, value, old, who, at, via, status FROM lab_answer ORDER BY id DESC LIMIT 60"):
            au.append("<tr><td>%s</td><td>%s</td><td>%s %s</td><td>%s</td><td>%s</td><td>%s</td><td>%s%s</td></tr>" % (
                esc(at[:16]), esc(who), esc(kind), esc(key), esc(field), esc(old or DASH), esc(value or DASH), esc(via),
                (" · " + esc(status)) if status else ""))
        for (did, ipd, fy, dod, sno, sfy2, who, at, cat, cby) in c.execute(
                "SELECT id, ipd, fy, dod, stamp_no, stamp_fy, who, at, cancelled_at, cancelled_by FROM lab_discharge "
                "ORDER BY id DESC LIMIT 30"):
            au.append("<tr><td>%s</td><td>%s</td><td>IPD %s · %s</td><td>Discharge</td><td>%s</td><td>%s · stamp %s</td>"
                      "<td>%s</td></tr>" % (esc(at[:16]), esc(who), esc(ipd), esc(fy), DASH, dmy(dod), sno,
                                            ("cancelled %s by %s" % (esc(cat[:16]), esc(cby))) if cat else "staff app"))
        P.append("<div class='box'><h2>Audit trail</h2><div class='tw'><table><tr><th>When (IST)</th><th>Who</th><th>"
                 "Record</th><th>Field</th><th>Old</th><th>New</th><th>Note</th></tr>%s</table></div></div>"
                 % "".join(au))
        P.append("</div>")
        return fshell("".join(P))
    finally:
        c.close()


def fix_api():
    u = user()
    if not is_owner(u):
        return _bad("Not permitted.", 403)
    if not request.is_json:
        return _bad("JSON only", 415)
    j = request.get_json(silent=True) or {}
    a = str(j.get("a") or "")
    c = con_rw()
    try:
        if a in ("change", "seen"):
            r = c.execute("SELECT kind, key, field, value, status FROM lab_answer WHERE id=?", (int(j.get("id") or 0),)
                          ).fetchone()
            if not r or r[0] != "company" or r[4] != "open":
                return _bad("Not open.")
            c.execute("UPDATE lab_answer SET status=? WHERE id=?", ("changed" if a == "change" else "seen",
                                                                    int(j["id"])))
            if a == "change":
                answer(c, "company", r[1], "set", r[3], u, "fix", note="after the staff's note %s" % j["id"])
        elif a == "adm":
            ipd, fy = str(j.get("ipd") or ""), str(j.get("fy") or "")
            ans = answers(c)
            info = admission_info(c, ans, ipd, fy)
            k = akey(ipd, fy)
            uh, doa, reg = str(j.get("uhid") or "").strip(), str(j.get("doa") or "").strip(), str(j.get("reg") or "")
            if uh and uh != (info["uhid"] or ""):
                answer(c, "adm", k, "uhid", uh, u, "fix", old=info["uhid"])
            if doa and ISO_RE.match(doa) and doa != (info["doa"] or ""):
                answer(c, "adm", k, "doa", doa, u, "fix", old=info["doa"])
            aid = str(j.get("aid") or "")
            if reg in ("haan", "nahi") and aid.isdigit():
                prev = ans.get(("register", aid, "same"))
                if not prev or prev["value"] != reg:
                    answer(c, "register", aid, "same", reg, u, "fix", old=prev["value"] if prev else None)
        elif a in ("keep", "take"):
            ans = answers(c)
            row = ans.get(("bill", str(j.get("key") or ""), str(j.get("f") or "")))
            if not row:
                return _bad("Not found.")
            c.execute("UPDATE lab_answer SET status=? WHERE id=?", ("kept" if a == "keep" else "labmate", row["id"]))
        elif a == "stamp_start":
            sfy, v = str(j.get("fy") or ""), str(j.get("v") or "").strip()
            if not NUM_RE.match(v) or not re.match(r"^\d{4}-\d{2}$", sfy):
                return _bad("A number.")
            if c.execute("SELECT 1 FROM lab_discharge WHERE stamp_fy=?", (sfy,)).fetchone():
                return _bad("Numbers already issued this year.")
            con = _fin()
            if con is None:
                return _bad("Settings unavailable.")
            con.execute("INSERT INTO setting (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded."
                        "value", ("lab.discharge.first_no." + sfy, str(int(v))))
            con.commit()
            answer(c, "stamp", sfy, "first_no", str(int(v)), u, "fix")
        else:
            return _bad("?")
        c.commit()
        return jsonify({"ok": True})
    finally:
        c.close()
