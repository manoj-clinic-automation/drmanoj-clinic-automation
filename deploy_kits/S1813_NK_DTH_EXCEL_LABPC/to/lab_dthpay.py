#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_dthpay.py -- S1521_LAB_DTH_PAYMENTS (NK Pathology, session 747, 20-Dec-2026; his 20:59 and 21:01 on the drawing v7: Shavez and he enter, Dr Bhawna sees, others are added later by
him; "IPD number is the main thing, and keep a backup field also"). WHAT DTH HAS PAID FOR THE AYUSHMAN AND TPA CASES.

  /finance/lab/dthpay            the statements: a new one, those still open, those closed
  /finance/lab/dthpay/s?id=      one statement: its photos or PDF beside the list; type the IPD number and what DTH paid, the case is found and marked; a second box (name or UHID)
                                 finds a case whose IPD is missing or does not match. It closes only when its lines, sugar and cash patients together are the statement's total.
  /finance/lab/dthpay/old        the cases the discharge Excel holds as unpaid (375 on 20-Dec), checked once against the register and the old statements: paid (month, amount) or not paid
  /finance/lab/dthpay/diff       the cases where DTH paid another amount than ours: he accepts or chases
  /finance/lab/dthpay/file?id=   a photo or PDF of a statement
WHO: setting lab.tool.dthpay.logins ('shavez' until he changes it, on his page Who has what) and he enter; Dr Bhawna sees, changes nothing; only he opens a closed statement again and decides
a difference. The staff's pages are in Hindi, theirs in English. A CASE is a row of the discharge Excel (lab_k2's admissions, loaded once: its id stands), else a discharge marked on the app
(lab_discharge), else an IPD of Labmate not yet discharged. Nothing of these is ever written: a payment is a line in dthpay_line, taken back by a mark, never deleted. The Excel's own paid
month stands. What others read: paid(c) -- {case: the month}, left(c) -- the cases still owed, received(c) -- a month's closed statements. The scans live in lab.db (dthpay_file), so
the nightly encrypted copy carries them. Labmate is never written.
S1522_LAB_DTHPAY_MONTH (21-Dec-2026, his 05:32): for the backfill a statement needs its month alone; the day it was paid and cheque or bank are written when
known, later too (paid_on then holds YYYY-MM). His 05:43: Ayushman and TPA come as separate statements: each statement is one of them; a case of the
other kind is shown and asked, never marked by itself."""
import html
import json
import os
import re
import sys
from urllib.parse import quote

from flask import Response, jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_discharge as LD                                                 # noqa: E402
import lab_journey as J                                                    # noqa: E402
import lab_journey_web as W                                                # noqa: E402
import lab_staff as LS                                                     # noqa: E402
import lab_tools as LT                                                     # noqa: E402

KIT = "S1777_NK_DTH_TREE"
OFF = {"cash": ("मरीज़ ने cash दिया", "Patient paid cash"), "other": ("Ayushman / TPA नहीं था", "Not Ayushman or TPA"), "same": ("दूसरे केस का हिस्सा", "Part of another stay")}       # S1777: settled, DTH owes nothing for it
TREE = 0                                                                   # S1777: lab_dthtree, every unpaid case by year and month, on the statements page
WAITS = "waits for an answer"                                              # S1775: a statement's line that is asked on the page (lab_dthauto)
XL = None                                                                  # S1809: lab_dthxl, the month's DTH Excel, the owner's alone
TOP = None                                                                 # S1762: lab_dthpdf, on top of the statements page: all the PDFs at once
HELD = HELDW = None                                                         # S1773: lab_dthsum, the cases a statement in hand has paid, not confirmed yet
BASE = "/finance/lab/dthpay"
TOOL = ("dthpay", "DTH payments", BASE, "What DTH paid for the Ayushman and TPA cases: the statements, and the old unpaid cases once. Dr Bhawna sees it, and does not change it.")
FIRST = "shavez"                                                           # his 20:59; more are given on Who has what
SCHEMES = {"ayushman": "Ayushman", "tpa": "TPA"}
BIG = 4 * 1000 * 1000                                                      # one photo or PDF
KINDS = {b"\xff\xd8\xff": "image/jpeg", b"\x89PNG": "image/png", b"%PDF": "application/pdf"}
PAGE_N = 40
SCHEMA = (
    "CREATE TABLE IF NOT EXISTS dthpay_stmt (id INTEGER PRIMARY KEY AUTOINCREMENT, paid_on TEXT NOT NULL, mode TEXT, total REAL NOT NULL, tds REAL, credited REAL, sugar REAL, cash REAL, other REAL,"
    " note TEXT, who TEXT, at TEXT NOT NULL, closed_at TEXT, closed_by TEXT, gone_at TEXT, gone_by TEXT)",
    "CREATE TABLE IF NOT EXISTS dthpay_line (id INTEGER PRIMARY KEY AUTOINCREMENT, stmt INTEGER, key TEXT, state TEXT NOT NULL, month TEXT, paid REAL, ours REAL, ipd TEXT, fy TEXT, scheme TEXT,"
    " name TEXT, note TEXT, decided TEXT, who TEXT, at TEXT NOT NULL, gone_at TEXT, gone_by TEXT)",
    "CREATE INDEX IF NOT EXISTS dthpay_line_k ON dthpay_line (key)",
    "CREATE TABLE IF NOT EXISTS dthpay_file (id INTEGER PRIMARY KEY AUTOINCREMENT, stmt INTEGER NOT NULL, mime TEXT NOT NULL, data BLOB NOT NULL, who TEXT, at TEXT NOT NULL, gone_at TEXT, gone_by TEXT)",
    "CREATE TABLE IF NOT EXISTS dthpay_log (id INTEGER PRIMARY KEY AUTOINCREMENT, stmt INTEGER, line INTEGER, what TEXT NOT NULL, was TEXT, who TEXT, at TEXT NOT NULL)")
MON = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
ISO = re.compile(r"^20\d\d-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$")
YM = re.compile(r"^20\d\d-(0[1-9]|1[0-2])$")
esc = lambda x: html.escape(str(x if x is not None else ""), quote=True)   # noqa: E731


class No(ValueError):
    """Said to the one who tapped: (Hindi, English)."""


# ------------------------------------------------------------------------------------------------------------ who
_logins = LT.logins


def logins(tool):
    return [FIRST] if tool == "dthpay" and LS.setting("lab.tool.dthpay.logins", None) is None else _logins(tool)


_links = LT.links


def links(u, here):
    """The row of tools on the Estimate and the rate list: prices only, this one is not among them."""
    h = re.sub(r"<a class='kbt' href='%s'>[^<]*</a>" % BASE, "", _links(u, here))
    return h if "<a " in h else ""


def may_enter(u):
    return bool(u) and (LS.is_owner(u) or (W.on() and u in LT.logins("dthpay")))


def may_see(u):
    return bool(u) and (may_enter(u) or u in W.desk_logins())


def eng(u):
    """He and Dr Bhawna read English; the staff read Hindi."""
    return LS.is_owner(u) or u in W.desk_logins()


# ------------------------------------------------------------------------------------------------------------ the cases and what is said of them
def ensure(c):
    for s in SCHEMA:
        c.execute(s)
    if "scheme" not in J.cols(c, "dthpay_stmt"):                           # S1522: the statement's kind, Ayushman or TPA
        c.execute("ALTER TABLE dthpay_stmt ADD COLUMN scheme TEXT")


def digits(s):
    m = re.search(r"\d+", str(s or "").replace(",", ""))
    return m.group(0).lstrip("0") if m else ""


def fy_of(iso):
    return LS.fy_of(iso) or ""


def cases(c, admitted=False):
    """Every Ayushman / TPA case: the discharge Excel's, then the discharges marked on the app; with `admitted` the IPDs of Labmate that have no discharge yet, too."""
    out, have = [], set()
    if J.has(c, "admissions"):
        for i, fy, sch, mon, nm, doc, doa, dod, ipd, uh, amt, paid in c.execute(
                "SELECT id, fy, scheme, month, name, doctor, doa, dod, ipd, uhid, amount, paid_month FROM admissions WHERE source='excel' AND scheme IN ('ayushman','tpa')"):
            out.append({"key": "x%d" % i, "ipd": str(ipd or ""), "fy": fy or "", "scheme": sch, "month": mon or "", "name": nm or "", "doctor": doc or "", "doa": doa or "", "dod": dod or "", "uhid": uh or "", "ours": amt, "xl": LD.mon_text(paid)})
            have.add((digits(ipd), fy))
    if J.has(c, "lab_discharge"):
        for ipd, fy, sch, nm, uh, doa, dod, amt in c.execute("SELECT ipd, fy, scheme, name, uhid, doa, dod, total FROM lab_discharge WHERE cancelled_at IS NULL AND scheme IN ('ayushman','tpa') ORDER BY id"):
            if (digits(ipd), fy) not in have:
                have.add((digits(ipd), fy))
                out.append({"key": "i%s|%s" % (digits(ipd), fy), "ipd": str(ipd or ""), "fy": fy or "", "scheme": sch, "month": (dod or "")[:7], "name": nm or "", "doctor": "", "doa": doa or "", "dod": dod or "", "uhid": uh or "", "ours": amt, "xl": ""})
    if admitted and J.has(c, "admissions_labmate"):
        for ipd, fy, sch, first, net in c.execute("SELECT ipd_no, fy, class, first_bill, net_total FROM admissions_labmate WHERE class IN ('ayushman','tpa')").fetchall():
            if digits(ipd) and (digits(ipd), fy) not in have:
                nm = c.execute("SELECT name FROM bills WHERE ipd_no=? AND fy=? AND cancelled=0 ORDER BY bill_date DESC LIMIT 1", (ipd, fy)).fetchone()
                out.append({"key": "i%s|%s" % (digits(ipd), fy), "ipd": str(ipd or ""), "fy": fy or "", "scheme": sch, "month": "", "name": nm[0] if nm else "", "doctor": "", "doa": (first or "")[:10], "dod": "", "uhid": "", "ours": net, "xl": "", "in": 1})
    return out


LINE = ("id", "stmt", "key", "state", "month", "paid", "ours", "ipd", "fy", "scheme", "name", "note", "decided", "who", "at")


def lines(c, where="", args=()):
    """The lines that stand, the oldest first."""
    if not J.has(c, "dthpay_line"):
        return []
    return [dict(zip(LINE, r)) for r in c.execute("SELECT %s FROM dthpay_line WHERE gone_at IS NULL%s ORDER BY id" % (", ".join(LINE), where), args)]


def said(c):
    """{case: {"state": 'paid' / 'unpaid', "month", "paid": together, "n": payments, "line"}}."""
    out = {}
    for r in lines(c):
        if not r["key"]:
            continue
        e = out.setdefault(r["key"], {"state": "unpaid", "month": "", "paid": 0.0, "n": 0, "line": r["id"], "stmt": None})
        if r["state"] == "paid":
            e.update(state="paid", month=r["month"], paid=round(e["paid"] + (r["paid"] or 0), 2), n=e["n"] + 1, line=r["id"], stmt=r["stmt"])
        elif r["state"] in OFF and e["state"] != "paid":                   # S1777
            e.update(state=r["state"], line=r["id"])
    return out


def settled(c):
    """S1777: {case: why} of the cases DTH owes nothing for, though it never paid them."""
    return dict((k, OFF[e["state"]][1]) for k, e in said(c).items() if e["state"] in OFF)


def paid(c):
    """{case: the month DTH paid it} -- for the register and the month's accounts."""
    return dict((k, e["month"]) for k, e in said(c).items() if e["state"] == "paid")


def left(c):
    """The cases still owed: not paid in the Excel, nor here, nor settled otherwise."""
    p = set(k for k, e in said(c).items() if e["state"] == "paid" or e["state"] in OFF)
    return [x for x in cases(c) if not x["xl"] and x["key"] not in p]


def received(c):
    """{month: {"total", "tds", "credited", "n"}} of the closed statements, by the day DTH paid."""
    out = {}
    if J.has(c, "dthpay_stmt"):
        for d, t, s, cr in c.execute("SELECT paid_on, total, tds, credited FROM dthpay_stmt WHERE gone_at IS NULL AND closed_at IS NOT NULL"):
            e = out.setdefault(d[:7], {"total": 0.0, "tds": 0.0, "credited": 0.0, "n": 0})
            e["total"] += t or 0
            e["tds"] += s or 0
            e["credited"] += (t or 0) - (s or 0) if cr is None else cr
            e["n"] += 1
    return out


def share(month):
    import lab_month as M                                                  # noqa: PLC0415 -- mounted after this one; read when a page is drawn
    return M.ours(month or M.START)


def differ(r):
    """What DTH paid less ours: ours is the bill, or our share of it where the statement carries the share; the nearer one counts. None = nothing to compare."""
    if r["state"] != "paid" or not r["ours"] or r["paid"] is None:
        return None
    ds = [r["paid"] - r["ours"], r["paid"] - r["ours"] * share(r["month"])]
    d = min(ds, key=abs)
    return 0.0 if abs(d) <= 1 else round(d, 2)


# ------------------------------------------------------------------------------------------------------------ finding a case
def find(c, ipd, alt, cs=None, scheme=None):
    """The cases of this IPD number; where there is none (or no number), those of the second box: a part of the name, or the UHID."""
    cs, n, alt = cases(c, True) if cs is None else cs, digits(ipd), " ".join(str(alt or "").upper().split())
    nums = re.sub(r"\W", "", alt) if len(re.sub(r"\D", "", alt)) >= 3 else ""
    by_alt = lambda x: bool(alt) and (all(w in x["name"].upper() for w in alt.split()) or bool(nums) and nums in re.sub(r"\W", "", str(x["uhid"]).upper()))      # noqa: E731
    hits = [x for x in cs if n and digits(x["ipd"]) == n]
    how = "ipd"
    if len(hits) > 1 and any(by_alt(x) for x in hits):
        hits = [x for x in hits if by_alt(x)]
    if not hits and len(alt) >= 3:
        hits, how = [x for x in cs if by_alt(x)], "alt"
    st = said(c)
    hits = [dict(x, st=st.get(x["key"])) for x in hits]
    owed = lambda x: not x["xl"] and (x["st"] or {}).get("state") != "paid" and (x["st"] or {}).get("state") not in OFF                                                       # noqa: E731
    hits.sort(key=lambda x: (x["dod"] or x["doa"] or ""), reverse=True)
    hits.sort(key=lambda x: not owed(x))
    if scheme and any(x["scheme"] == scheme for x in hits):                # S1522: the statement's own kind first; the other kind only where none is of it
        hits = [x for x in hits if x["scheme"] == scheme]
    return hits, how, len(hits) == 1 and how == "ipd" and owed(hits[0]) and (not scheme or hits[0]["scheme"] == scheme)


def money(v, must=True):
    s = str(v if v is not None else "").replace(",", "").replace("₹", "").strip()
    if not s and not must:
        return None
    try:
        x = round(float(s), 2)
    except ValueError:
        raise No("रक़म अंकों में लिखें।", "Please type the rupees as a number.") from None
    if not 0 <= x <= 10000000 or (must and not x):
        raise No("रक़म सही नहीं है।", "This amount is not right.")
    return x


# ------------------------------------------------------------------------------------------------------------ the statements
STMT = ("id", "scheme", "paid_on", "mode", "total", "tds", "credited", "sugar", "cash", "other", "note", "who", "at", "closed_at", "closed_by")


def stmts(c, i=None):
    ensure(c)
    q = "SELECT %s FROM dthpay_stmt WHERE gone_at IS NULL" % ", ".join(STMT)
    return [dict(zip(STMT, r)) for r in (c.execute(q + " AND id=?", (i,)) if i else c.execute(q + " ORDER BY paid_on DESC, id DESC"))]


def sums(s, ls):
    """(the cases' rupees, all that is written, what is still missing to the statement's total)."""
    a = round(sum(r["paid"] or 0 for r in ls), 2)
    b = round(a + sum(s[k] or 0 for k in ("sugar", "cash", "other")), 2)
    return a, b, round(s["total"] - b, 2)


def log(c, u, what, was="", stmt=None, line=None):
    c.execute("INSERT INTO dthpay_log (stmt, line, what, was, who, at) VALUES (?,?,?,?,?,?)", (stmt, line, what, was, u, J.stamp()))


def open_stmt(c, i):
    s = (stmts(c, J.as_int(i)) or [None])[0] if J.as_int(i) else None
    if not s:
        raise No("ये statement नहीं मिला। पेज फिर से खोलें।", "This statement was not found. Please open the page again.")
    if s["closed_at"]:
        raise No("ये statement बंद हो चुका है। अब सिर्फ़ Dr Manoj बदल सकते हैं।", "This statement is closed. Open it again first.")
    return s


def put_line(c, u, x, state, month, amt, stmt=None, note=""):
    i = c.execute("INSERT INTO dthpay_line (stmt, key, state, month, paid, ours, ipd, fy, scheme, name, note, who, at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                  (stmt, x.get("key"), state, month, amt, x.get("ours"), x.get("ipd"), x.get("fy"), x.get("scheme"), x.get("name"), note, u, J.stamp())).lastrowid
    log(c, u, "line " + state, "", stmt, i)
    return i


def drop_lines(c, u, rows, what):
    for r in rows:
        c.execute("UPDATE dthpay_line SET gone_at=?, gone_by=? WHERE id=? AND gone_at IS NULL", (J.stamp(), u, r["id"]))
        log(c, u, what, r["state"], r["stmt"], r["id"])


def act(c, u, j):
    """One tap; what to say back. Raises No."""
    a, own, t = j.get("a"), LS.is_owner(u), J.today()
    ensure(c)
    if a in ("new", "edit"):
        d, m = str(j.get("on") or "").strip(), str(j.get("month") or "").strip()
        mode = j.get("mode") if j.get("mode") in ("cheque", "bank") else None                          # S1522: not known yet, written later
        if d:
            if not ISO.match(d) or not "2023-04-01" <= d <= t:
                raise No("पैसा आने की तारीख सही नहीं है।", "The day it was paid is not right.")
            if m and m != d[:7]:
                raise No("तारीख चुने हुए महीने की नहीं है।", "The day is not in the month chosen.")
        elif not YM.match(m) or not "2023-04" <= m <= t[:7]:
            raise No("Statement का महीना चुनें।", "Please choose the statement's month.")
        d, kind = d or m, j.get("kind")
        if kind not in SCHEMES:
            raise No("Ayushman या TPA चुनें।", "Please choose Ayushman or TPA.")
        total, tds, cr = money(j.get("total")), money(j.get("tds"), False), money(j.get("credited"), False)
        if (tds or 0) > total or (cr or 0) > total:
            raise No("TDS या bank की रक़म statement के कुल से ज़्यादा है।", "TDS or the bank's amount is more than the statement's total.")
        if a == "new":
            if not j.get("sure") and c.execute("SELECT 1 FROM dthpay_stmt WHERE gone_at IS NULL AND paid_on=? AND total=? AND scheme=?", (d, total, kind)).fetchone():
                return {"ok": False, "sure": 1, "error": ("इसी तारीख और रक़म का statement पहले से है। फिर भी नया बनाना है तो दोबारा दबाएँ।", "A statement of this day and amount is here already. Tap again to make another.")}
            i = c.execute("INSERT INTO dthpay_stmt (scheme, paid_on, mode, total, tds, credited, who, at) VALUES (?,?,?,?,?,?,?,?)", (kind, d, mode, total, tds, cr, u, J.stamp())).lastrowid
            log(c, u, "new", "", i)
            return {"ok": True, "go": "%s/s?id=%d" % (BASE, i)}
        s = open_stmt(c, j.get("id"))
        new = dict(scheme=kind, paid_on=d, mode=mode, total=total, tds=tds, credited=cr, sugar=money(j.get("sugar"), False), cash=money(j.get("cash"), False), other=money(j.get("other"), False), note=str(j.get("note") or "").strip()[:200])
        log(c, u, "edit", json.dumps(dict((k, s[k]) for k in new), ensure_ascii=False), s["id"])
        c.execute("UPDATE dthpay_stmt SET %s WHERE id=?" % ", ".join(k + "=?" for k in new), list(new.values()) + [s["id"]])
        c.execute("UPDATE dthpay_line SET month=? WHERE stmt=? AND gone_at IS NULL", (d[:7], s["id"]))
        return {"ok": True}
    if a == "find":
        s = open_stmt(c, j.get("id"))
        amt = money(j.get("paid"))
        if not digits(j.get("ipd")) and len(str(j.get("alt") or "").strip()) < 3:
            raise No("IPD नंबर लिखें, या नीचे नाम / UHID।", "Please type the IPD number, or the name or UHID below it.")
        hits, how, sure = find(c, j.get("ipd"), j.get("alt"), scheme=s["scheme"])
        if sure and not any(r["key"] == hits[0]["key"] for r in lines(c, " AND stmt=?", (s["id"],))):
            put_line(c, u, hits[0], "paid", s["paid_on"][:7], amt, s["id"])
            return {"ok": True}
        return {"ok": True, "cards": cards(c, hits[:12], how, s, j, amt, eng(u))}
    if a == "add":
        s, amt = open_stmt(c, j.get("id")), money(j.get("paid"))
        if j.get("key"):
            x = next((x for x in cases(c, True) if x["key"] == j["key"]), None)
            if not x:
                raise No("ये केस नहीं मिला। फिर से खोजें।", "This case was not found. Please search again.")
            put_line(c, u, x, "paid", s["paid_on"][:7], amt, s["id"])
        else:                                                              # on DTH's list, not with us: kept as it is written there
            x = {"ipd": str(j.get("ipd") or "").strip()[:20], "name": str(j.get("alt") or "").strip()[:60]}
            if not x["ipd"] and not x["name"]:
                raise No("IPD नंबर या नाम लिखें।", "Please type the IPD number or the name.")
            put_line(c, u, x, "paid", s["paid_on"][:7], amt, s["id"], "not with us")
        return {"ok": True}
    if a == "mark":                                                        # an old case, the register in hand
        x = next((x for x in cases(c) if x["key"] == j.get("key")), None)
        if not x or x["xl"]:
            raise No("ये केस नहीं मिला। पेज फिर से खोलें।", "This case was not found. Please open the page again.")
        mine = [r for r in lines(c, " AND key=?", (x["key"],))]
        if any(r["stmt"] for r in mine):
            raise No("ये केस एक statement में लिखा है। वहीं से बदलें।", "This case stands in a statement. Change it there.")
        v, m = j.get("v"), str(j.get("month") or "")
        if v == "paid" and (not YM.match(m) or m > t[:7]):
            raise No("किस महीने पैसा आया, वो चुनें।", "Please choose the month it was paid.")
        if v not in ("paid", "unpaid", "") and v not in OFF:
            raise No("ये नहीं हो सका।", "Not saved.")
        amt = money(j.get("paid")) if v == "paid" else None
        nt = " ".join(str(j.get("note") or "").split())[:200]              # S1777
        if v == "same" and not nt:
            raise No("किस केस का हिस्सा है? नोट में उसका IPD लिखें।", "Part of which stay? Please write its IPD in the note.")
        drop_lines(c, u, mine, "changed")
        if v:
            put_line(c, u, x, v, m if v == "paid" else "", amt, None, nt[:1].upper() + nt[1:])
        return {"ok": True}
    if a == "gone":
        r = next(iter(lines(c, " AND id=?", (J.as_int(j.get("line")) or 0,))), None)
        if not r or not r["stmt"]:
            raise No("ये लाइन नहीं मिली।", "This line was not found.")
        open_stmt(c, r["stmt"])
        drop_lines(c, u, [r], "taken off")
        return {"ok": True}
    if a == "close":
        s = open_stmt(c, j.get("id"))
        ls = lines(c, " AND stmt=?", (s["id"],))
        miss = sums(s, ls)[2]
        if not ls or abs(miss) > 1:
            raise No("जोड़ अभी नहीं मिलता।", "The total does not match yet.")
        c.execute("UPDATE dthpay_stmt SET closed_at=?, closed_by=? WHERE id=?", (J.stamp(), u, s["id"]))
        log(c, u, "closed", "", s["id"])
        return {"ok": True}
    if a == "drop":
        s = open_stmt(c, j.get("id"))
        if lines(c, " AND stmt=?", (s["id"],)):
            raise No("पहले इसके सब केस हटाएँ।", "Take its cases off first.")
        c.execute("UPDATE dthpay_stmt SET gone_at=?, gone_by=? WHERE id=?", (J.stamp(), u, s["id"]))
        log(c, u, "dropped", "", s["id"])
        return {"ok": True, "go": BASE}
    if a == "nofile":
        r = c.execute("SELECT stmt FROM dthpay_file WHERE id=? AND gone_at IS NULL", (J.as_int(j.get("file")) or 0,)).fetchone()
        if not r:
            raise No("ये फ़ोटो नहीं मिली।", "This page was not found.")
        open_stmt(c, r[0])
        c.execute("UPDATE dthpay_file SET gone_at=?, gone_by=? WHERE id=?", (J.stamp(), u, J.as_int(j["file"])))
        return {"ok": True}
    if a in ("open", "decide") and not own:
        raise No("ये सिर्फ़ Dr Manoj कर सकते हैं।", "Only Dr Manoj can do this.")
    if a == "open":
        s = (stmts(c, J.as_int(j.get("id")) or -1) or [None])[0]
        if not s:
            raise No("", "This statement was not found.")
        c.execute("UPDATE dthpay_stmt SET closed_at=NULL, closed_by=NULL WHERE id=?", (s["id"],))
        log(c, u, "opened again", s["closed_at"] or "", s["id"])
        return {"ok": True}
    if a == "decide":
        r = next(iter(lines(c, " AND id=?", (J.as_int(j.get("line")) or 0,))), None)
        if not r or j.get("v") not in ("ok", "chase", ""):
            raise No("", "This line was not found.")
        c.execute("UPDATE dthpay_line SET decided=? WHERE id=?", (j["v"], r["id"]))
        log(c, u, "decided " + (j["v"] or "nothing"), r["decided"] or "", r["stmt"], r["id"])
        return {"ok": True}
    raise No("ये नहीं हो सका।", "Not saved.")


def do():
    u = LS.user()
    j = request.get_json(silent=True) if request.is_json else None
    if not isinstance(j, dict):
        return jsonify(ok=False, error="JSON only"), 415
    if not may_enter(u):
        return jsonify(ok=False, error="You can see this, not change it." if may_see(u) else "Not for this login."), 403
    c, en = J.con(), eng(u)
    try:
        c.execute("BEGIN IMMEDIATE") if not c.in_transaction else None
        r = act(c, u, j)
        c.commit()
        if isinstance(r.get("error"), tuple):
            r["error"] = r["error"][1 if en else 0]
        return jsonify(r)
    except No as ex:
        c.rollback()
        return jsonify(ok=False, error=ex.args[1 if en else 0]), 400
    finally:
        c.close()


def put_file():
    """One photo or PDF, its bytes as the body."""
    u = LS.user()
    en = eng(u) if u else True
    bad = lambda h, e, code=400: (jsonify(ok=False, error=e if en else h), code)                                                  # noqa: E731
    if not may_enter(u):
        return bad("ये आपके लिए नहीं है।", "You can see this, not change it.", 403)
    if (request.mimetype or "") not in ("image/jpeg", "image/png", "application/pdf"):
        return bad("सिर्फ़ फ़ोटो या PDF।", "A photo or a PDF only.", 415)
    if (request.content_length or 0) > BIG:
        return bad("ये फ़ाइल बहुत बड़ी है (4 MB तक)।", "This file is too big (up to 4 MB).", 413)
    b = request.get_data(cache=False)
    mime = next((m for k, m in KINDS.items() if b.startswith(k)), None)
    if not mime or not 500 < len(b) <= BIG:
        return bad("ये फ़ाइल पढ़ी नहीं जा सकी।", "This file could not be read.")
    c = J.con()
    try:
        ensure(c)
        s = open_stmt(c, request.args.get("id"))
        if c.execute("SELECT COUNT(*) FROM dthpay_file WHERE stmt=? AND gone_at IS NULL", (s["id"],)).fetchone()[0] >= 12:
            return bad("एक statement में 12 पेज तक।", "Up to 12 pages to a statement.")
        c.execute("INSERT INTO dthpay_file (stmt, mime, data, who, at) VALUES (?,?,?,?,?)", (s["id"], mime, b, u, J.stamp()))
        c.commit()
        return jsonify(ok=True)
    except No as ex:
        return jsonify(ok=False, error=ex.args[1 if en else 0]), 400
    finally:
        c.close()


def get_file(c, u):
    r = c.execute("SELECT mime, data FROM dthpay_file WHERE id=? AND gone_at IS NULL", (J.as_int(request.args.get("id")) or 0,)).fetchone() if J.has(c, "dthpay_file") else None
    if not r:
        return Response("", 404, {"Cache-Control": "no-store"})
    return Response(bytes(r[1]), mimetype=r[0], headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff", "Content-Disposition": "inline; filename=statement.%s" % r[0].split("/")[1]})


# ------------------------------------------------------------------------------------------------------------ the pages
CSS = ("*{box-sizing:border-box}[hidden]{display:none!important}body{margin:0;background:#F3F5F5;color:#1E2A2A;font-family:'Noto Sans Devanagari',Inter,system-ui,sans-serif;font-size:15px;line-height:1.45}a{color:#0B5F5F}main{max-width:1240px;margin:0 auto;padding:14px 14px 60px;display:flex;flex-direction:column;gap:14px}"
       ".hd{background:#0B5F5F;color:#fff;min-height:48px;padding:0 10px;display:flex;align-items:center;gap:8px}.hd a{color:#fff;text-decoration:none;font-weight:700;font-size:22px;min-width:40px;min-height:44px;display:flex;align-items:center;justify-content:center}.hd b{font-size:18px}"
       ".tb,.f{display:flex;gap:8px;flex-wrap:wrap}.f{align-items:flex-end;gap:10px}.b,.tb a{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 14px;border-radius:9px;border:1px solid #B9C7C7;background:#fff;color:#0B5F5F;text-decoration:none;font:inherit;font-size:15px;font-weight:600;cursor:pointer}"
       ".b.g,.tb a.on{background:#0B5F5F;color:#fff;border-color:#0B5F5F}.b.r{color:#8A2A1A;border-color:#D9B3AB}.b.big{min-height:52px;font-size:17px;width:100%}.b:disabled{opacity:.5;cursor:default}section{background:#fff;border:1px solid #DDE4E4;border-radius:12px;padding:14px;display:flex;flex-direction:column;gap:10px;min-width:0}"
       "h2{margin:0;font-size:18px}label{display:flex;flex-direction:column;gap:3px;font-size:13px;font-weight:600}input,select{min-height:46px;border:1px solid #7C8F88;border-radius:9px;padding:0 10px;font:inherit;font-size:17px;background:#fff;color:#1E2A2A}input.m{border:2px solid #0B5F5F}.sm{font-size:13px;color:#4A5656}.bad{color:#8A2A1A;font-weight:600}.ok{color:#0B6B3A;font-weight:600}"
       ".w{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px}th{text-align:left;font-weight:600;color:#4A5656;font-size:12px;padding:7px 8px;border-bottom:1px solid #D5DCDC;white-space:nowrap}td{padding:7px 8px;border-bottom:1px solid #E6EBEB;vertical-align:middle}.r{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}.nw{white-space:nowrap}"
       ".two{display:flex;flex-wrap:wrap;gap:14px;align-items:flex-start}.two>.a{flex:1 1 380px;min-width:0}.two>.c{flex:2 1 560px;min-width:0}.sum{background:#E1EEEE;border-radius:9px;padding:10px 12px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;font-weight:600}.sum.no{background:#FFF3DF}"
       ".kd{border:1px solid #B9C7C7;border-radius:10px;padding:10px 12px;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:4px 16px;font-size:14px;background:#FAFCFC}.kd>.t{grid-column:1/-1;display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;font-size:16px;font-weight:700}.kd .y{background:#E1EEEE;padding:2px 8px;border-radius:6px;font-size:14px}.kd>.x{grid-column:1/-1}"
       ".pb{height:10px;background:#E6EBEB;border-radius:5px;overflow:hidden}.pb div{height:100%;background:#0B6B3A}.pg{display:flex;flex-direction:column;gap:10px}.pg img{width:100%;border-radius:8px;border:1px solid #D5DCDC}.nu td{background:#E1EEEE}.pg iframe{width:100%;height:70vh;border:1px solid #D5DCDC;border-radius:8px}:focus-visible{outline:3px solid #E39A2D;outline-offset:1px}"
       "@media(max-width:640px){.kd{grid-template-columns:minmax(0,1fr)}tr.cd{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));border-bottom:2px solid #D5DCDC;padding:8px 0}tr.cd td{border:0;padding:3px 4px;text-align:left}tr.cd td[data-l]:before{content:attr(data-l);display:block;font-size:12px;color:#4A5656}tr.cd td.wd{grid-column:1/-1}tr.cd .nw{white-space:normal}.two>.a{order:2}table.cards thead{display:none}}")
JS = r"""<script>var D='%s/do';function $(i){return document.getElementById(i)}function say(t,c){var s=$('say');s.textContent=t||'';s.className=c||'sm';if(t&&c)s.scrollIntoView({block:'nearest'})}
function po(b,el,cb){if(el)el.disabled=true;say(SV);fetch(D,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json()}).then(function(j){if(el)el.disabled=false;
if(!j.ok){say(j.error||NO,'bad');if(j.sure&&el){el.onclick=function(){b.sure=1;po(b,el,cb)}}return}if(cb&&cb(j)===true)return;if(j.go){location.href=j.go}else{location.reload()}}).catch(function(){if(el)el.disabled=false;say(NC,'bad')})}
function v(i){var e=$(i);return e?e.value:''}
function look(id,el){var b={a:'find',id:id,ipd:v('ipd'),alt:v('alt'),paid:v('amt')};po(b,el,function(j){if(j.cards){$('hit').innerHTML=j.cards;say('');$('hit').scrollIntoView({block:'nearest'});return true}try{sessionStorage.setItem('dthpay','1')}catch(e){}})}
function up(id,inp){var fs=[].slice.call(inp.files||[]);inp.value='';function nx(){var f=fs.shift();if(!f){location.reload();return}say(SV);function send(bl,ty){fetch('%s/file?id='+id,{method:'POST',credentials:'same-origin',headers:{'Content-Type':ty},body:bl}).then(function(r){return r.json()}).then(function(j){if(j.ok)nx();else say(j.error||NO,'bad')}).catch(function(){say(NC,'bad')})}
if(f.type==='application/pdf'){send(f,'application/pdf');return}var u=URL.createObjectURL(f),m=new Image();m.onload=function(){var k=Math.min(1,2000/Math.max(m.width,m.height)),c=document.createElement('canvas');c.width=Math.max(1,Math.round(m.width*k));c.height=Math.max(1,Math.round(m.height*k));c.getContext('2d').drawImage(m,0,0,c.width,c.height);URL.revokeObjectURL(u);c.toBlob(function(x){send(x,'image/jpeg')},'image/jpeg',0.8)};m.onerror=function(){say(NR,'bad')};m.src=u}nx()}
function mk(i,k,val){po({a:'mark',key:k,v:val,month:v('m'+i),paid:v('p'+i)},null)}
document.addEventListener('keydown',function(e){if(e.key==='Enter'&&e.target.getAttribute&&e.target.getAttribute('data-go')){e.preventDefault();var b=$(e.target.getAttribute('data-go'));if(b&&b.focus&&b.tagName==='INPUT'){b.focus();b.select()}else if(b){b.click()}}});
try{if(sessionStorage.getItem('dthpay')&&$('ipd')){sessionStorage.removeItem('dthpay');$('ipd').focus({preventScroll:true});var q=document.querySelector('table.cards tbody tr');if(q){q.className+=' nu';say(OK+' '+q.cells[0].textContent+' · '+q.cells[1].textContent,'ok')}}}catch(e){}</script>""" % (BASE, BASE)


def shell(en, title, at, body, u, code=200):
    T = (lambda h, e: e) if en else (lambda h, e: h)                       # noqa: E731
    back = "/finance/lab/me" if LS.is_owner(u) else "/finance/mine"
    tb = "".join("<a href='%s%s'%s>%s</a>" % (BASE, p, " class=on aria-current=page" if p == at else "", w) for p, w in (("", T("Statements", "Statements")), ("/old", T("पुराने केस", "Old cases")), ("/diff", T("फ़र्क", "Differences"))))
    see = "" if may_enter(u) else "<div class=sm>You can see everything here. Shavez and Dr Manoj enter it.</div>"
    w = "<script>var OK=%s,SV=%s,NO=%s,NC=%s,NR=%s;</script>" % tuple(json.dumps(x) for x in (T("जुड़ गया:", "Added:"), T("सेव हो रहा है…", "Saving…"), T("सेव नहीं हुआ।", "Not saved."), T("नेट नहीं है। सेव नहीं हुआ।", "No connection. Not saved."), T("ये फ़ोटो पढ़ी नहीं जा सकी।", "This photo could not be read.")))
    return Response("<!doctype html><html lang=%s><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>%s — NK Pathology</title><link rel=stylesheet href='%s'><style>%s</style></head><body><div class=hd><a href='%s' aria-label='Back'>‹</a><b>%s</b></div>"
                    "<main><nav class=tb>%s</nav>%s<div id=say role=status class=sm></div>%s</main>%s%s</body></html>" % ("en" if en else "hi", esc(title), LS.DEVA, CSS, back, T("DTH का पैसा — Ayushman / TPA", "DTH payments — Ayushman / TPA"), tb, see, body, w, JS),
                    status=code, mimetype="text/html", headers={"Cache-Control": "no-store"})


when = lambda d: dm(d) if d and len(d) == 10 else mn(d)                   # noqa: E731 -- S1522: a statement of a month alone
dm = lambda d: "%d %s %s" % (int(d[8:10]), MON[int(d[5:7]) - 1], d[:4]) if d and re.match(r"^\d{4}-\d\d-\d\d", d) else "—"                    # noqa: E731
mn = lambda m: "%s %s" % (MON[int(m[5:7]) - 1], m[:4]) if m and YM.match(m) else (m or "—")                                         # noqa: E731
inr = lambda v: J.inr(v).replace("₹", "").strip() if v is not None else "—"                                                       # noqa: E731
js = lambda x: esc(json.dumps(x))                                          # noqa: E731


def bills_of(c, x):
    """The days of its lab bills, in a few words."""
    ds = []
    if x["key"][0] == "x" and J.has(c, "admission_bill"):
        ds = [r[0] for r in c.execute("SELECT DISTINCT date FROM admission_bill WHERE admission_id=? AND date IS NOT NULL ORDER BY date", (int(x["key"][1:]),))]
    if not ds and digits(x["ipd"]):
        ds = [r[0] for r in c.execute("SELECT DISTINCT substr(bill_date,1,10) FROM bills WHERE ipd_no=? AND fy=? AND cancelled=0 ORDER BY 1", (digits(x["ipd"]), x["fy"]))]
    return ", ".join("%d %s" % (int(d[8:10]), MON[int(d[5:7]) - 1]) for d in ds[:8] if re.match(r"^\d{4}-\d\d-\d\d", d or "")) + (" …" if len(ds) > 8 else "") or "—"


def standing(x, en):
    T = (lambda h, e: e) if en else (lambda h, e: h)                       # noqa: E731
    s = x.get("st")
    if x["xl"]:
        return T("Excel में paid: %s", "Paid in the Excel: %s") % esc(x["xl"])
    if s and s["state"] == "paid":
        return T("आ चुका: %s, ₹ %s", "Paid: %s, ₹ %s") % (mn(s["month"]), inr(s["paid"]))
    if s and s["state"] in OFF:
        return T(*OFF[s["state"]])
    return T("अभी बाकी", "Not paid yet") if not s else T("देखा: नहीं आया", "Checked: not paid")


def card(c, x, en, tap=""):
    T = (lambda h, e: e) if en else (lambda h, e: h)                       # noqa: E731
    return ("<div class=kd><div class=t><span>IPD %s · %s</span><span class=y>%s</span></div><div>%s: <b>%s</b></div><div>UHID: <b>%s</b></div><div>%s: <b>%s</b></div><div>%s: <b>%s</b></div><div>%s: <b>%s</b></div><div>Doctor: <b>%s</b></div><div>%s: <b>₹ %s</b></div><div>%s</div>%s</div>" % (
        esc(x["ipd"] or "—"), esc(x["name"] or "—"), esc(x["fy"]), T("किस्म", "Kind"), SCHEMES.get(x["scheme"], "—"), esc(x["uhid"] or "—"), T("भर्ती", "Admitted"), dm(x["doa"]), T("डिस्चार्ज", "Discharged"), T("अभी नहीं लगा", "not marked yet") if x.get("in") else dm(x["dod"]),
        T("Lab बिल", "Lab bills"), esc(bills_of(c, x)), esc(x["doctor"] or "—"), T("हमारा बिल", "Our bill"), inr(x["ours"]), "<b class=%s>%s</b>" % ("bad" if x["xl"] or (x.get("st") or {}).get("state") == "paid" else "ok", standing(x, en)), "<div class=x>%s</div>" % tap if tap else ""))


def cards(c, hits, how, s, j, amt, en):
    """What the search found, to choose from; or nothing, and the way to keep the line all the same."""
    T = (lambda h, e: e) if en else (lambda h, e: h)                       # noqa: E731
    base = {"a": "add", "id": s["id"], "paid": amt}
    h = ""
    if hits:
        h += "<h2>%s</h2>" % (T("%d केस मिले। रजिस्टर से मिलाकर सही वाला चुनें।", "%d found. Choose the right one.") % len(hits))
        for x in hits:
            done = x["xl"] or (x["st"] or {}).get("state") == "paid"
            if s["scheme"] and x["scheme"] != s["scheme"]:
                h += "<div class=bad>%s</div>" % (T("ये केस %s का है, statement %s का।", "This case is %s; the statement is %s.") % (SCHEMES.get(x["scheme"], "—"), SCHEMES[s["scheme"]]))
            h += card(c, x, en, "<button class='b%s' onclick=\"po(%s,this)\">%s</button>" % ("" if done else " g", js(dict(base, key=x["key"])), T("फिर भी यही है, ₹ %s जोड़ें", "It is this one all the same, add ₹ %s") % inr(amt) if done else T("यही है, ₹ %s जोड़ें", "This one, add ₹ %s") % inr(amt)))
    else:
        h += "<h2 class=bad>%s</h2><div class=sm>%s</div>" % (T("ये केस नहीं मिला।", "This case was not found."), T("IPD नंबर फिर से देखें, या नीचे के खाने में नाम का हिस्सा या UHID लिखकर खोजें।", "Check the IPD number, or search by a part of the name or the UHID in the second box."))
    h += "<button class=b onclick=\"po(%s,this)\">%s</button>" % (js(dict(base, ipd=str(j.get("ipd") or ""), alt=str(j.get("alt") or ""))), T("हमारे पास नहीं है, फिर भी statement की लाइन लिखें", "Not with us: keep the statement's line as it is"))
    return "<section style='border:2px solid #0B5F5F'>%s</section>" % h


def stmt_form(T, s=None):
    """The head of a statement: new, or changed. The month is enough (S1522); the day and the way, when known."""
    g = lambda k: esc("%g" % s[k] if s and s[k] is not None else "")       # noqa: E731
    t, ms, cur = J.today()[:7], [], (s["paid_on"][:7] if s else "")
    y = t
    while y >= "2023-04":
        ms.append(y)
        y = "%04d-%02d" % ((int(y[:4]), int(y[5:]) - 1) if y[5:] != "01" else (int(y[:4]) - 1, 12))
    f = ("<label>%s<select id=f_k><option value=''>%s</option>%s</select></label>" % (T("किसका statement", "Which statement"), T("चुनें", "Choose"), "".join("<option value='%s'%s>%s</option>" % (k, " selected" if s and s["scheme"] == k else "", w) for k, w in SCHEMES.items())) +
         "<label>%s<select id=f_m><option value=''>%s</option>%s</select></label>" % (T("Statement का महीना", "Statement's month"), T("चुनें", "Choose"), "".join("<option value='%s'%s>%s</option>" % (x, " selected" if x == cur else "", mn(x)) for x in ms)) +
         "<label>%s<input type=date id=f_on max='%s' value='%s'></label><label>%s<select id=f_mode><option value=''>%s</option><option value=bank%s>Bank transfer</option><option value=cheque%s>Cheque</option></select></label><label>%s<input id=f_total inputmode=decimal value='%s' style='width:150px'></label>"
         "<label>%s<input id=f_tds inputmode=decimal value='%s' style='width:120px'></label><label>%s<input id=f_cr inputmode=decimal value='%s' style='width:150px'></label>") % (
             T("तारीख (पता हो तो)", "Day paid (if known)"), J.today(), s["paid_on"] if s and len(s["paid_on"]) == 10 else "", T("कैसे आया (पता हो तो)", "How (if known)"), T("बाद में", "Later"), " selected" if s and s["mode"] == "bank" else "", " selected" if s and s["mode"] == "cheque" else "", T("Statement का कुल ₹", "Statement's total ₹"), g("total"),
             T("TDS कटा ₹ (लिखा हो तो)", "TDS ₹ (if written)"), g("tds"), T("Bank में आया ₹ (पता हो तो)", "Came into the bank ₹ (if known)"), g("credited"))
    return "<div class=f>%s</div>" % f


HEADV = "kind:v('f_k'),month:v('f_m'),on:v('f_on'),mode:v('f_mode'),total:v('f_total'),tds:v('f_tds'),credited:v('f_cr')"


def home(c, u):
    en = eng(u)
    T = (lambda h, e: e) if en else (lambda h, e: h)                       # noqa: E731
    ss, by = stmts(c), {}
    for r in lines(c, " AND stmt IS NOT NULL"):
        by.setdefault(r["stmt"], []).append(r)
    h = TOP(c, u, T) if TOP else ""
    try:
        h += XL.box(u, BASE) if XL else ""                                 # S1809
    except Exception as ex:                                                # noqa: BLE001 -- the page without the button
        print("lab_dthpay: lab_dthxl: %r" % ex, file=sys.stderr)
    if may_enter(u):
        h += "<section%s><h2>%s</h2>%s%s<div class=f><button class='b g' onclick=\"po({a:'new',%s},this)\">%s</button></div>%s</section>" % (("",) + (T("नया statement", "A new statement"), "", stmt_form(T), HEADV, T("शुरू करें", "Start"), "") if not TOP else (                      # S1762: typed by hand, folded
            " id=byhand", T("PDF न हो तो", "Without a PDF"), "<details><summary style='cursor:pointer;min-height:36px'>%s</summary>" % T("Statement हाथ से लिखें", "Type a statement by hand"), stmt_form(T), HEADV, T("शुरू करें", "Start"), "</details>"))
    h += "" if TREE else "<section id=oldc><h2>%s</h2><div class=f><span>%s</span><a class=b href='%s/old'>%s</a></div></section>" % (
        T("पुराने केस", "Old cases"), T("%d केस किसी statement में नहीं मिले। रजिस्टर हाथ में हो तो देखें।", "%d cases are on no statement in hand. Look them up only when the register is in hand.") % to_check(c, on_paper(c)), BASE, T("खोलें", "Open"))
    for t, xs in ((T("चालू", "Open"), [s for s in ss if not s["closed_at"]]), (T("बंद हो चुके", "Closed"), [s for s in ss if s["closed_at"]])):
        if not xs:                                                         # S1773: nothing to say of an empty list
            continue
        rows = ""
        for s in xs:
            ls = by.get(s["id"], [])
            miss = sums(s, ls)[2]
            rows += "<tr><td class=nw><a href='%s/s?id=%d'><b>%s</b></a></td><td><b>%s</b></td><td>%s</td><td class=r>%s</td><td class=r>%d</td><td class=r>%s</td><td class=r>%s</td><td>%s</td></tr>" % (
                BASE, s["id"], when(s["paid_on"]), SCHEMES.get(s["scheme"], "—"), {"cheque": "Cheque", "bank": "Bank"}.get(s["mode"], T("बाद में लिखें", "To fill")), inr(s["total"]), len(ls), inr(s["tds"]) if s["tds"] else "", "<span class=ok>✓</span>" if abs(miss) <= 1 else "<span class=bad>%s</span>" % inr(miss), esc(LS.who_name(s["closed_by"] or s["who"])))
        h += "<section><h2>%s</h2>" % t + ("<div class=w><table><thead><tr><th>%s</th><th></th><th></th><th class=r>%s</th><th class=r>%s</th><th class=r>TDS ₹</th><th class=r>%s</th><th>%s</th></tr></thead><tbody>%s</tbody></table></div>" % (
            T("पैसा कब आया", "Paid on"), T("कुल ₹", "Total ₹"), T("केस", "Cases"), T("मिलाना बाकी ₹", "Still to match ₹"), T("किसने", "By"), rows) if rows else "<div class=sm>%s</div>" % T("कोई statement चालू नहीं है।", "No statement is open.")) + "</section>"
    return shell(en, "DTH payments", "", h, u)


def one(c, u):
    en = eng(u)
    T = (lambda h, e: e) if en else (lambda h, e: h)                       # noqa: E731
    s = (stmts(c, J.as_int(request.args.get("id")) or -1) or [None])[0]
    if not s:
        return shell(en, "DTH payments", "", "<section><h2>%s</h2></section>" % T("ये statement नहीं मिला।", "This statement was not found."), u, 404)
    ls, can = lines(c, " AND stmt=?", (s["id"],)), may_enter(u) and not s["closed_at"]
    a, b, miss = sums(s, ls)
    fs = c.execute("SELECT id, mime FROM dthpay_file WHERE stmt=? AND gone_at IS NULL ORDER BY id", (s["id"],)).fetchall()
    pg = "".join(("<div><iframe src='%s/file?id=%d' title='PDF'></iframe><a class=b href='%s/file?id=%d' target=_blank rel=noopener>%s</a>" % (BASE, i, BASE, i, T("PDF अलग खोलें", "Open the PDF")) if m == "application/pdf" else "<div><a href='%s/file?id=%d' target=_blank rel=noopener><img loading=lazy alt='%s' src='%s/file?id=%d'></a>" % (BASE, i, T("statement का पेज", "A page of the statement"), BASE, i))
                 + (" <button class='b r' onclick=\"po({a:'nofile',file:%d},this)\">%s</button>" % (i, T("ये पेज हटाएँ", "Take this page off")) if can else "") + "</div>" for i, m in fs)
    L = "<section class=a><h2>%s</h2>" % T("Statement", "The statement")
    if can:
        L += ("<div class=f><label class=b>%s<input type=file accept='image/*' capture=environment hidden onchange='up(%d,this)'></label><label class=b>%s<input type=file accept='image/*,application/pdf' multiple hidden onchange='up(%d,this)'></label></div>" % (T("फ़ोटो खींचें", "Take a photo"), s["id"], T("फ़ाइल जोड़ें (scan या PDF)", "Add a file (scan or PDF)"), s["id"]))
    L += ("<div class=pg>%s</div>" % pg if pg else "<div class=sm>%s</div>" % T("अभी कोई फ़ोटो या PDF नहीं।", "No photo or PDF yet.")) + "</section>"
    R = "<section class=c><h2>%s · %s · ₹ %s</h2>" % (SCHEMES.get(s["scheme"], T("किसका, लिखें", "Kind not written")), when(s["paid_on"]), inr(s["total"]))
    if len(s["paid_on"]) < 10 or not s["mode"]:
        R += "<div class=sm>%s</div>" % T("तारीख या cheque/bank अभी नहीं लिखा: नीचे “तारीख, कुल, TDS बदलें” में बाद में लिखें।", "The day or cheque/bank is not written yet: add it below under “Change the day, total or TDS” when known.")
    if s["closed_at"]:
        R += "<div class=f><span class=ok>%s</span>%s</div>" % (T("बंद, जोड़ मिला हुआ", "Closed, the total matches") + " · %s, %s" % (esc(LS.who_name(s["closed_by"])), dm(s["closed_at"])), "<button class=b onclick=\"po({a:'open',id:%d},this)\">Open it again</button>" % s["id"] if LS.is_owner(u) else "")
    if can:
        R += ("<div class=f><label>IPD no.<input id=ipd class=m inputmode=numeric autocomplete=off data-go=amt style='width:130px'></label><label>%s<input id=amt inputmode=decimal autocomplete=off data-go=add style='width:140px'></label><button id=add class='b g' onclick='look(%d,this)'>%s</button></div>"
              "<div class=f><label style='flex:1 1 260px'>%s<input id=alt autocomplete=off data-go=add placeholder='%s'></label></div><div id=hit aria-live=polite></div>") % (
                  T("DTH ने दिया ₹", "DTH paid ₹"), s["id"], T("जोड़ें", "Add"), T("IPD न हो या न मिले तो: नाम या UHID", "If there is no IPD number, or it is not found: name or UHID"), T("नाम का हिस्सा, या UHID", "A part of the name, or the UHID"))
    rows = ""
    for r in ls[::-1]:
        d = differ(r)
        rows += "<tr class=cd><td data-l='IPD'><b>%s</b></td><td class=wd>%s</td><td data-l='%s'>%s</td><td class=r data-l='%s'>%s</td><td class=r data-l='%s'><b>%s</b></td><td data-l='%s'>%s</td><td class=wd>%s</td></tr>" % (
            esc(r["ipd"] or "—"), esc(r["name"] or "—"), T("किस्म, साल", "Kind, year"), esc(" · ".join(x for x in (SCHEMES.get(r["scheme"] or "", ""), r["fy"]) if x) or "—"), T("हमारा ₹", "Ours ₹"), inr(r["ours"]), T("DTH ने दिया ₹", "DTH paid ₹"), inr(r["paid"]), T("फ़र्क", "Difference"),
            "<span class=bad>%s</span>" % (T("जवाब बाकी", "Waits for an answer") if r["note"] == WAITS else T("हमारे पास नहीं", "Not with us")) if not r["key"] else "" if d is None else "<span class=ok>%s</span>" % T("बराबर", "Same") if not d else "<span class=bad>%s%s</span>" % ("− " if d < 0 else "+ ", inr(abs(d))), "<button class='b r' onclick=\"po({a:'gone',line:%d},this)\">%s</button>" % (r["id"], T("हटाएँ", "Take off")) if can else "")
    R += "<div class=w><table class=cards><thead><tr><th>IPD</th><th>Patient</th><th>%s</th><th class=r>%s</th><th class=r>%s</th><th>%s</th><th></th></tr></thead><tbody>%s</tbody></table></div>" % (T("किस्म, साल", "Kind, year"), T("हमारा ₹", "Ours ₹"), T("DTH ने दिया ₹", "DTH paid ₹"), T("फ़र्क", "Difference"), rows) if rows else "<div class=sm>%s</div>" % T("अभी कोई केस नहीं जोड़ा।", "No case added yet.")
    if can:
        g = lambda k: esc("%g" % s[k] if s[k] is not None else "")         # noqa: E731
        R += ("<h2>%s</h2><div class=f><label>Sugar ₹<input id=f_su inputmode=decimal value='%s' style='width:120px'></label><label>%s<input id=f_ca inputmode=decimal value='%s' style='width:140px'></label><label>%s<input id=f_ot inputmode=decimal value='%s' style='width:120px'></label><label style='flex:1 1 180px'>%s<input id=f_no maxlength=200 value='%s'></label></div>"
              "<details><summary class=sm style='cursor:pointer;min-height:36px'>%s</summary>%s</details><div class=f><button class=b onclick=\"po({a:'edit',id:%d,%s,sugar:v('f_su'),cash:v('f_ca'),other:v('f_ot'),note:v('f_no')},this)\">%s</button></div>") % (
                  T("Statement में और क्या है", "What else the statement has"), g("sugar"), T("Cash patients (OPD, IPD) ₹", "Cash patients (OPD, IPD) ₹"), g("cash"), T("कुछ और ₹", "Anything else ₹"), g("other"), T("नोट", "A note"), esc(s["note"] or ""),
                  T("तारीख, कुल, TDS बदलें", "Change the day, total or TDS"), stmt_form(T, s), s["id"], HEADV, T("ये सेव करें", "Save these"))
    net = (s["total"] or 0) - (s["tds"] or 0)
    R += "<div class='sum%s'><span>%s</span><span>%s</span></div>" % ("" if abs(miss) <= 1 else " no", T("%d केस ₹ %s · Sugar ₹ %s · Cash patients ₹ %s · और ₹ %s", "%d cases ₹ %s · Sugar ₹ %s · Cash patients ₹ %s · Other ₹ %s") % (len(ls), inr(a), inr(s["sugar"] or 0), inr(s["cash"] or 0), inr(s["other"] or 0)),
                                                                      T("statement का जोड़ मिल गया ✓", "The total matches ✓") if abs(miss) <= 1 else T("₹ %s और मिलाना है", "₹ %s still to match") % inr(miss) if miss > 0 else T("₹ %s ज़्यादा लिखा है", "₹ %s too much written") % inr(-miss))
    if s["tds"] is not None or s["credited"] is not None:
        R += "<div class=sm>TDS ₹ %s · %s ₹ %s%s</div>" % (inr(s["tds"] or 0), T("Bank में आया", "Came into the bank"), inr(net if s["credited"] is None else s["credited"]),
                                                          "" if s["credited"] is None or abs(net - s["credited"]) <= 1 else " · <span class=bad>%s</span>" % (T("कुल − TDS से ₹ %s अलग", "₹ %s apart from total less TDS") % inr(abs(net - s["credited"]))))
    if can:
        R += "<button class='b g big'%s onclick=\"po({a:'close',id:%d},this)\">%s</button>" % ("" if ls and abs(miss) <= 1 else " disabled", s["id"], T("Statement पूरा, बंद करें", "The statement is complete, close it"))
        if not ls:
            R += "<button class='b r' onclick=\"po({a:'drop',id:%d},this)\">%s</button>" % (s["id"], T("ग़लती से बना, हटाएँ", "Made by mistake, remove it"))
    return shell(en, "DTH statement", "", "<div class=two>%s%s</div>" % (L, R + "</section>"), u)


def on_paper(c):
    """S1773: the cases which a statement in hand has paid and which wait for the confirm. Never the reason a page does not open."""
    if not HELD:
        return {}
    try:
        return HELD(c)
    except Exception as ex:                                                # noqa: BLE001
        print("lab_dthpay: the matched cases are not known: %s" % type(ex).__name__, file=sys.stderr)
        return {}


def to_check(c, H):
    """How many cases nobody has looked for yet and no statement in hand has."""
    st = said(c)
    return sum(1 for x in cases(c) if not x["xl"] and x["key"] not in st and x["key"] not in H)


def progress(c):
    """(the cases the Excel holds as unpaid, those already checked)."""
    xs, st = [x for x in cases(c) if x["key"][0] == "x" and not x["xl"]], said(c)
    return len(xs), sum(1 for x in xs if x["key"] in st)


def old(c, u):
    en, can, g = eng(u), may_enter(u), lambda k, n=40: (request.args.get(k) or "").strip()[:n]
    T = (lambda h, e: e) if en else (lambda h, e: h)                       # noqa: E731
    st, t = said(c), J.today()[:7]
    xs = [dict(x, st=st.get(x["key"])) for x in cases(c) if not x["xl"]]
    H = on_paper(c)
    ipd, alt, fy, sch, m, show = g("ipd"), g("alt", 60), g("fy"), g("k"), g("m"), g("show") or "left"
    if ipd or alt:
        keys = [x["key"] for x in find(c, ipd, alt, cases(c))[0]]
        hit = dict((x["key"], dict(x, st=st.get(x["key"]))) for x in cases(c))
        xs = [hit[k] for k in keys if k in hit]
    else:
        xs = [x for x in xs if (not fy or x["fy"] == fy) and (not sch or x["scheme"] == sch) and (not m or (x["dod"] or "")[:7] == m) and (show == "all" or ((x["st"] or {}).get("state") or ("held" if x["key"] in H else "left")) == show)]
        xs.sort(key=lambda x: (x["dod"] or x["doa"] or "", x["key"]), reverse=True)
    allx = [x for x in cases(c) if not x["xl"]]
    fys, ms = sorted(set(x["fy"] for x in allx if x["fy"]), reverse=True), sorted(set((x["dod"] or "")[:7] for x in allx if x["dod"]), reverse=True)
    sel = lambda n, cur, ops: "<select name=%s aria-label='%s'>%s</select>" % (n, n, "".join("<option value='%s'%s>%s</option>" % (esc(a), " selected" if a == cur else "", esc(w)) for a, w in ops))      # noqa: E731
    n_h = sum(1 for x in allx if x["key"] in H and x["key"] not in st)
    h = "<section><h2>%s</h2>%s<div class=sm>%s</div>" % (
        T("पुराने केस · %d देखने बाकी", "Old cases · %d to check") % to_check(c, H), "<div class=f><span>%s</span><a class=b href='%s/old?show=held'>%s</a></div>" % (
            T("%d और केस statement में मिल चुके हैं। उन्हें यहाँ नहीं देखना है।", "%d more are on a statement already. They need no check here.") % n_h, BASE, T("वो देखें", "See them")) if n_h else "",
        T("सिर्फ़ वो केस जो discharge Excel में unpaid हैं, और उसके बाद के discharge। Statement हाथ में हो तो Statements में नया statement बनाकर लिखें, चाहे पुराना हो। रजिस्टर हाथ में हो तो यहाँ।", "The cases the discharge Excel holds as unpaid, and the discharges after it. With a statement in hand, make it under Statements, even an old one. With the register in hand, mark them here."))
    h += "<form class=f method=get action='%s/old'><label>IPD no.<input name=ipd class=m inputmode=numeric value='%s' style='width:130px'></label><label style='flex:1 1 220px'>%s<input name=alt value='%s'></label><button class='b g'>%s</button></form>" % (BASE, esc(ipd), T("या नाम का हिस्सा / UHID", "Or a part of the name, or the UHID"), esc(alt), T("खोजें", "Search"))
    h += "<form class=f method=get action='%s/old'>%s%s%s%s<button class=b>%s</button></form></section>" % (BASE, sel("fy", fy, [("", T("सब साल", "All years"))] + [(x, x) for x in fys]), sel("k", sch, [("", "Ayushman + TPA"), ("ayushman", "Ayushman"), ("tpa", "TPA")]), sel("m", m, [("", T("डिस्चार्ज का महीना", "Month of discharge"))] + [(x, mn(x)) for x in ms]),
                                                                                                   sel("show", show, [("left", T("देखना बाकी", "To check")), ("held", T("Statement में मिले, पक्का करना बाकी", "On a statement, to confirm")), ("paid", T("आया", "Paid")), ("unpaid", T("नहीं आया", "Not paid")), ("all", T("सब", "All"))]), T("दिखाएँ", "Show"))
    p = max(0, J.as_int(g("p")) or 0)
    part = xs[p * PAGE_N:(p + 1) * PAGE_N]
    rows = ""
    for i, x in enumerate(part):
        s = x["st"] or {}
        lo = (x["dod"] or x["doa"] or "2023-04-01")[:7]
        months, y = [], t
        while y >= lo and len(months) < 60:
            months.append(y)
            y = "%04d-%02d" % ((int(y[:4]), int(y[5:]) - 1) if y[5:] != "01" else (int(y[:4]) - 1, 12))
        opts = "".join("<option value='%s'%s>%s</option>" % (a, " selected" if a == s.get("month") else "", w) for a, w in [("", T("महीना", "Month"))] + [(a, mn(a)) for a in months])
        if x["xl"] or s.get("stmt"):
            act_ = "<span class=ok>%s</span>" % standing(x, en) + (" <a href='%s/s?id=%d'>%s</a>" % (BASE, s["stmt"], T("statement देखें", "See the statement")) if s.get("stmt") else "")
        elif not can:
            act_ = "<span class=%s>%s</span>" % ("ok" if s.get("state") == "paid" else "sm", standing(x, en))
        else:
            act_ = ("<div class=f style='gap:6px'><select id=m%d aria-label='%s'>%s</select><input id=p%d inputmode=decimal aria-label='%s' value='%s' style='width:100px'><button class='b%s' onclick=\"mk(%d,%s,'paid')\">%s</button><button class='b r' onclick=\"mk(%d,%s,'unpaid')\">%s</button>%s</div>" % (
                i, T("किस महीने आया", "Month paid"), opts, i, T("DTH ने दिया ₹", "DTH paid ₹"), esc("%g" % (s["paid"] if s.get("state") == "paid" else x["ours"] or 0)), " g" if s.get("state") != "unpaid" else "", i, js(x["key"]), T("आया ✓", "Paid ✓") if s.get("state") == "paid" else T("आया", "Paid"), i, js(x["key"]),
                T("नहीं आया ✓", "Not paid ✓") if s.get("state") == "unpaid" else T("नहीं आया", "Not paid"), "<button class=b onclick=\"mk(%d,%s,'')\">%s</button>" % (i, js(x["key"]), T("निशान हटाएँ", "Take the mark off")) if s else ""))
        if s.get("state") in OFF:                                          # S1777
            act_ = "<span class=ok>%s</span>%s" % (standing(x, en), " <button class=b onclick=\"mk(%d,%s,'')\">%s</button>" % (i, js(x["key"]), T("निशान हटाएँ", "Take the mark off")) if can else "")
        if not s and x["key"] in H:
            act_ = "<div>%s</div>" % HELDW(H[x["key"]], T)
        rows += "<tr class=cd><td data-l='IPD'><b>%s</b></td><td data-l='%s'>%s</td><td class=wd><b>%s</b></td><td data-l='%s'>%s</td><td data-l='%s' class=nw>%s → %s</td><td data-l='UHID'>%s</td><td class=r data-l='%s'>%s</td><td class=wd>%s</td></tr>" % (
            esc(x["ipd"] or "—"), T("साल", "Year"), esc(x["fy"]), esc(x["name"] or "—"), T("किस्म", "Kind"), SCHEMES.get(x["scheme"], "—"), T("भर्ती → डिस्चार्ज", "Admitted → discharged"), dm(x["doa"]), dm(x["dod"]), esc(x["uhid"] or "—"), T("हमारा ₹", "Ours ₹"), inr(x["ours"]), act_)
    q = "&amp;".join("%s=%s" % (k, quote(w, safe="")) for k, w in (("ipd", ipd), ("alt", alt), ("fy", fy), ("k", sch), ("m", m), ("show", show)) if w)
    nav = "".join("<a class=b href='%s/old?%s&amp;p=%d'>%s</a>" % (BASE, q, n, w) for n, w, ok in ((p - 1, T("‹ पहले के", "‹ Before"), p > 0), (p + 1, T("और दिखाएँ ›", "More ›"), (p + 1) * PAGE_N < len(xs))) if ok)
    h += "<section><h2>%s</h2>" % (T("%d केस", "%d cases") % len(xs)) + ("<div class=w><table class=cards><thead><tr><th>IPD</th><th>%s</th><th>Patient</th><th>%s</th><th>%s</th><th>UHID</th><th class=r>%s</th><th>%s</th></tr></thead><tbody>%s</tbody></table></div><div class=f>%s</div>" % (
        T("साल", "Year"), T("किस्म", "Kind"), T("भर्ती → डिस्चार्ज", "Admitted → discharged"), T("हमारा ₹", "Ours ₹"), T("पैसा आया?", "Paid?"), rows, nav) if rows else "<div class=sm>%s</div>" % T("यहाँ कुछ नहीं है।", "Nothing here.")) + "</section>"
    return shell(en, "Old cases", "/old", h, u)


def diff(c, u):
    en, own = eng(u), LS.is_owner(u)
    T = (lambda h, e: e) if en else (lambda h, e: h)                       # noqa: E731
    on = dict((s["id"], s["paid_on"]) for s in stmts(c))
    xs = [(r, differ(r)) for r in lines(c, " AND state='paid'") if r["note"] != WAITS and (r["key"] or not r["decided"])]
    xs = [(r, d) for r, d in xs if d or not r["key"]]
    xs.sort(key=lambda x: (bool(x[0]["decided"]), -x[0]["id"]))
    rows = ""
    for r, d in xs:
        now = r["decided"] or ""
        word = {"ok": T("मान लिया", "Accepted"), "chase": T("DTH से पूछना है", "To ask DTH")}.get(now, T("Dr Manoj देखेंगे", "To decide"))
        tap = "".join("<button class='b%s' onclick=\"po({a:'decide',line:%d,v:'%s'},this)\">%s</button> " % (" g" if now == v else "", r["id"], "" if now == v else v, w) for v, w in (("ok", "Accept"), ("chase", "Ask DTH"))) if own else "<b>%s</b>" % word
        rows += "<tr class=cd><td data-l='IPD'><b>%s</b></td><td class=wd>%s</td><td data-l='%s'>%s</td><td class=r data-l='%s'>%s</td><td class=r data-l='%s'>%s</td><td data-l='%s' class=bad>%s</td><td class=wd>%s</td></tr>" % (
            esc(r["ipd"] or "—"), esc(r["name"] or "—"), T("पैसा कब आया", "Paid"), "<a href='%s/s?id=%d'>%s</a>" % (BASE, r["stmt"], when(on.get(r["stmt"]))) if r["stmt"] in on else mn(r["month"]), T("हमारा ₹", "Ours ₹"), inr(r["ours"]), T("DTH ने दिया ₹", "DTH paid ₹"), inr(r["paid"]), T("फ़र्क", "Difference"),
            T("हमारे पास नहीं", "Not with us") if not r["key"] else "%s%s" % ("− " if d < 0 else "+ ", inr(abs(d))), tap)
    h = "<section><h2>%s · %d</h2><div class=sm>%s</div>" % (T("जहाँ DTH की रक़म हमारी रक़म से अलग है", "Where DTH paid another amount than ours"), len(xs), T("हमारी रक़म: पूरा बिल, या उसमें हमारा हिस्सा, जो statement के पास हो।", "Ours is the whole bill, or our share of it, whichever the statement is nearer to."))
    h += "<div class=w><table class=cards><thead><tr><th>IPD</th><th>Patient</th><th>%s</th><th class=r>%s</th><th class=r>%s</th><th>%s</th><th></th></tr></thead><tbody>%s</tbody></table></div>" % (T("पैसा कब आया", "Paid"), T("हमारा ₹", "Ours ₹"), T("DTH ने दिया ₹", "DTH paid ₹"), T("फ़र्क", "Difference"), rows) if rows else "<div class=sm>%s</div>" % T("कोई फ़र्क नहीं।", "None.")
    return shell(en, "Differences", "/diff", h + "</section>", u)


# ------------------------------------------------------------------------------------------------------------ mounting
def frame(fn):
    def w():
        u = LS.user()
        if not may_see(u):
            return LT.closed("DTH payments")
        try:
            c = J.con()
        except Exception as ex:                                            # noqa: BLE001
            return W.broken("DTH payments", ex)
        try:
            ensure(c)
            c.commit()
            return fn(c, u)
        finally:
            c.close()
    w.__name__ = "p" + fn.__name__
    return w


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, after lab_owner, lab_bhawna_more and lab_labmate."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    import lab_bhawna_more as BM                                           # noqa: PLC0415
    import lab_owner as O                                                  # noqa: PLC0415
    if TOOL not in LT.TOOLS:
        LT.TOOLS = LT.TOOLS + (TOOL,)
        LT.logins, LT.links = logins, links
        W.MODULES_VERSION += 1
        btn = '<a class=bt href="/finance/lab/b/saran">Saran Hospital</a>'
        O.BODY = O.BODY.replace(btn, '<a class=bt href="%s">DTH payments</a>' % BASE + btn, 1)                                  # his page, the DTH box
        old_tabs = BM.dtabs
        BM.dtabs = lambda on, it: old_tabs(on, it) + "<a class='kbt' href='%s'>DTH payments</a>" % BASE                           # Dr Bhawna's DTH pages
    for p, fn in (("", home), ("/s", one), ("/old", old), ("/diff", diff), ("/file", get_file)):
        bp.add_url_rule(BASE + p, "s1521_" + fn.__name__, frame(fn))
    global XL
    try:                                                                   # S1809
        import lab_dthxl as XL                                             # noqa: PLC0415
        bp.add_url_rule(BASE + "/excel", "s1809_excel", frame(XL.get))
        bp.add_url_rule(XL.PC_URL, "s1813_dthxl", XL.pc, methods=["POST"])  # S1813
    except Exception as ex:                                                # noqa: BLE001 -- the pages without the Excel
        XL = None
        print("lab_dthpay: lab_dthxl NOT mounted: %r" % ex, file=sys.stderr)
    bp.add_url_rule(BASE + "/do", "s1521_do", do, methods=["POST"])
    bp.add_url_rule(BASE + "/file", "s1521_put_file", put_file, methods=["POST"])
    return bp
