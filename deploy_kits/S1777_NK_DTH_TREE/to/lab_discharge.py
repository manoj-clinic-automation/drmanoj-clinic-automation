#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_discharge.py -- kit S1194_LAB_DISCHARGE_PAGE (NK Pathology, session 660, 08-Dec-2026). NK PATHOLOGY'S FILE.

THE OWNER, 17:12 08-Dec-2026, on mock-up 9sDniSV5KBFLSwdNs7QqeJ: "Mockup is good, proceed."
K2b of S658_NK_BUILD_PLAN_FINAL: the Ayushman & TPA discharge register, his login only.

  GET /finance/lab/discharge        the page: filters (financial year or any period . scheme . not yet paid . find),
                                    four tiles, three tabs -- Register (each admission one line, its lab visits folded
                                    under it), Not yet paid (patient-wise), Matching report (the three lists)
  GET /finance/lab/discharge.xlsx   the same view as an Excel file: one sheet per year + scheme, each admission one
                                    line with its visits grouped under it (Excel's outline), a Pending sheet per year

Reads /root/labdata/lab.db READ-ONLY (mode=ro): admissions, admission_bill (lab_k2.py, S1193) and bills, test_master,
admissions_labmate (lab_reader.py, S1190). Writes nothing anywhere.
S1202 (session 664, F-2081): a Labmate visit's tests are the items BILLED, each by its Labmate name from lm_master
(lab_masters.py, S1201): a result line inside a package (bill_tests.booked = BookingTestCode, a G00 profile) is shown
under that package's name, folded to the package's own members; a line of a single test is named by the item billed
whole -- its sub-test (subgroup with a Charge), else the test, else its group. Heading lines (G01, a G99 comment) are
not items. A bill whose lines were never read for their package, or no lm_master, keeps S1196's reading.
NO BILL NUMBER is shown or written (D1328): a visit is its date, its tests, its amount and how it was matched.
Mounted on lab_door.py's blueprint by that file's S1194 block -- finance_app.py is not changed. Owner: the logins in
the finance setting darpan.owners (darpan_app._owners), default 'manoj'; every other login gets 403.
Stdlib + Flask; the Excel file is written by this file itself (no openpyxl).
"""
import datetime as dt
import io
import json
import os
import re
import sqlite3
import sys
import zipfile
from urllib.parse import urlencode
from xml.sax.saxutils import escape as _xesc

from flask import Response, request

KIT = "S1194_LAB_DISCHARGE_PAGE"     # + S1196_LAB_TEST_DESC (desc names) + S1202 (billed tests named from lm_master)
LAB_DB = os.environ.get("LAB_DB", "/root/labdata/lab.db")
BASE = "/finance/lab/discharge"
XLSX = "/finance/lab/discharge.xlsx"
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FY_RE = re.compile(r"^\d{4}-\d{2}$")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
# S1196: names ONLY from description-type columns. Labmate's TEST table has a column "name" holding a FONT (Arial,
# Verdana) -- it is never read for a name; a value that is a font name is never taken either.
NAME_KEYS = ("desc", "test_desc", "description", "testname", "test_name", "tname", "tstname", "desc1")
FONTS = set(x.lower() for x in ("Arial", "Verdana", "Tahoma", "Times New Roman", "Calibri", "Courier New", "Courier",
                                "MS Sans Serif", "Microsoft Sans Serif", "Segoe UI", "Garamond", "Georgia", "Book Antiqua",
                                "Arial Black", "Arial Narrow", "Century Gothic", "Trebuchet MS", "Cambria", "Wingdings"))
MATCH_WORD = {"ipd": "IPD", "name": "name only — check", "statement": "DTH statement"}
DASH = "—"
_fin_db = None


def attach(bp, fin_db_getter):
    """Called by lab_door.py at import time, BEFORE finance_app registers the blueprint."""
    global _fin_db
    _fin_db = fin_db_getter
    bp.add_url_rule(BASE, "s1194_discharge", page)
    bp.add_url_rule(XLSX, "s1194_discharge_xlsx", download)
    return bp


# ------------------------------------------------------------------------------------------------ who may look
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


def _owners():
    con = None
    try:
        con = _fin_db() if _fin_db else None
    except Exception:                                                      # noqa: BLE001
        con = None
    m = sys.modules.get("darpan_app")
    if m is not None and con is not None and callable(getattr(m, "_owners", None)):
        try:
            return set(str(x).lower() for x in m._owners(con))
        except Exception:                                                  # noqa: BLE001
            pass
    v = ""
    if con is not None:
        try:
            r = con.execute("SELECT value FROM setting WHERE key='darpan.owners'").fetchone()
            v = (r[0] if r else "") or ""
        except Exception:                                                  # noqa: BLE001
            v = ""
    return set(w.strip().lower() for w in (v or "manoj").split(",") if w.strip())


def is_owner():
    u = str(_who().get("user") or "").strip().lower()
    return bool(u) and u in _owners()


# ------------------------------------------------------------------------------------------------ small helpers
def lab_con(path=None):
    p = path or LAB_DB
    if not os.path.isfile(p):
        raise FileNotFoundError(p)
    c = sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=10)
    c.execute("PRAGMA query_only=1")
    return c


def _has(c, t):
    return bool(c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone())


def esc(s):
    return (str(s if s is not None else "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))


def inr(x, word=True):
    """Indian grouping: 984350 -> 'Rs 9,84,350'; word=False for a count."""
    if x is None:
        return DASH
    n = int(round(float(x)))
    s = str(abs(n))
    if len(s) > 3:
        head, tail, parts = s[:-3], s[-3:], []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return ("-" if n < 0 else "") + ("Rs " if word else "") + s


def dmy(iso):
    if not iso or not ISO.match(str(iso)[:10]):
        return DASH
    s = str(iso)[:10]
    return "%s-%s-%s" % (s[8:10], s[5:7], s[:4])


def as_date(iso):
    try:
        return dt.date.fromisoformat(str(iso)[:10]) if iso and ISO.match(str(iso)[:10]) else None
    except ValueError:
        return None


def mon_text(v):
    """A month cell of the workbook (an Excel day number, a date, or typed text) -> 'Mar-26'."""
    s = ("%s" % (v if v is not None else "")).strip()
    if not s:
        return ""
    if re.fullmatch(r"\d{5}(\.\d+)?", s):
        n = int(float(s))
        if 30000 < n < 60000:
            d = dt.date(1899, 12, 30) + dt.timedelta(days=n)
            return "%s-%02d" % (MON[d.month - 1], d.year % 100)
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", s)
    if m and 1 <= int(m.group(2)) <= 12:
        return "%s-%02d" % (MON[int(m.group(2)) - 1], int(m.group(1)) % 100)
    return s


def today():
    return dt.datetime.now(IST).date()


def months_since(d, t=None):
    if not d:
        return None
    t = t or today()
    n = (t.year - d.year) * 12 + (t.month - d.month) - (1 if t.day < d.day else 0)
    return max(n, 0)


def fy_bounds(fy):
    a = int(fy[:4])
    return "%d-04-01" % a, "%d-03-31" % (a + 1)


def scheme_word(s):
    return {"ayushman": "Ayushman", "tpa": "TPA"}.get((s or "").lower(), (s or "").title() or DASH)


# ------------------------------------------------------------------------------------------------ the view
def fys_of(c):
    return [r[0] for r in c.execute("SELECT DISTINCT fy FROM admissions WHERE source='excel' AND fy IS NOT NULL"
                                    " ORDER BY fy DESC") if r[0] and FY_RE.match(r[0])]


def params(args, fys):
    fy = (args.get("fy") or "").strip()
    if fy != "all" and fy not in fys:
        fy = fys[0] if fys else "all"
    scheme = (args.get("scheme") or "both").strip().lower()
    if scheme not in ("both", "ayushman", "tpa"):
        scheme = "both"
    d_from = (args.get("from") or "").strip()
    d_to = (args.get("to") or "").strip()
    d_from = d_from if ISO.match(d_from) else ""
    d_to = d_to if ISO.match(d_to) else ""
    if fy != "all":
        d_from, d_to = "", ""
    tab = (args.get("tab") or "reg").strip()
    tab = tab if tab in ("reg", "pend", "join") else "reg"
    return {"fy": fy, "scheme": scheme, "from": d_from, "to": d_to,
            "notpaid": (args.get("notpaid") or "") == "1", "q": (args.get("q") or "").strip()[:60], "tab": tab}


def _cv(v):
    s = ("%s" % (v if v is not None else "")).strip()
    return s[:-2] if re.fullmatch(r"\d+\.0", s) else s


def code_column(rows, codes):
    """S1195: the test_master column whose values meet the most of the visits' Labmate codes (None if none meets one).
    The reader keys test_master by a hash when Labmate's test table has no 'code' column, so the column is found by
    the data, not by its name."""
    best, cnt = None, 0
    for col in sorted(set().union(*[set(r) for r in rows]) if rows else ()):
        n = len(set(r.get(col) for r in rows if r.get(col)) & codes)
        if n > cnt:
            best, cnt = col, n
    return best, cnt


def test_names(c):
    """Labmate's test code -> its name, from test_master's raw rows: the code column found by the visits' own codes
    (S1195), the name from desc / name / the like."""
    out = {}
    if not _has(c, "test_master"):
        return out
    rows = []
    for (row,) in c.execute("SELECT row FROM test_master"):
        try:
            j = json.loads(row or "{}")
        except ValueError:
            continue
        if isinstance(j, dict):
            rows.append({str(x).lower(): _cv(v) for x, v in j.items() if _cv(v)})
    codes = set()
    if _has(c, "bill_tests"):
        codes = set(_cv(r[0]) for r in c.execute("SELECT DISTINCT code FROM bill_tests") if _cv(r[0]))
    col, _n = code_column(rows, codes)
    if not col:
        return out
    for r in rows:
        k = r.get(col)
        if not k or k in out:
            continue
        for x in NAME_KEYS:
            v = r.get(x)
            if x != col and v and v != k and v.lower() not in FONTS:
                out[k] = v
                break
    return out


# ------------------------------------------------------------------------------- S1202: the billed items, by name
def _lc(d):
    return {str(k).lower(): _cv(v) for k, v in d.items()}


def _money(v):
    try:
        return float(str(v).replace(",", "").strip() or 0)
    except ValueError:
        return 0.0


def masters(c):
    """Labmate's own lists from lm_master (S1201) -> {'name': {code: desc}, 'charge': {code: rate}, 'members':
    {package code: [member codes]}, 'group': {Gnn: desc}}; None when lm_master is not there or holds no TEST row.
    A code is as Labmate writes it on a result line: G01S01T13 (test), G01S05 (sub-test), G01 (group)."""
    if not _has(c, "lm_master"):
        return None
    by = {}
    for tbl, row in c.execute("SELECT tbl, row FROM lm_master ORDER BY tbl, i"):
        try:
            j = json.loads(row or "{}")
        except ValueError:
            continue
        if isinstance(j, dict):
            by.setdefault(str(tbl).lower(), []).append(_lc(j))
    m = {"name": {}, "charge": {}, "members": {}, "group": {}}
    for r in by.get("test", []):
        code = r.get("group", "") + r.get("subgroup", "") + r.get("tgrpcod", "")
        if re.match(r"^G\d\dS\d\dT\d\d$", code) and r.get("desc") and r["desc"].lower() not in FONTS:
            m["name"][code], m["charge"][code] = r["desc"], _money(r.get("charge"))
    for r in by.get("subgroup", []):
        code = r.get("group", "") + r.get("tgrpcod", "")
        if re.match(r"^G\d\dS\d\d$", code) and r.get("desc") and r["desc"].lower() not in FONTS:
            m["name"][code], m["charge"][code] = r["desc"], _money(r.get("charge"))
    for r in by.get("group", []):
        code = r.get("gcode", "")
        if re.match(r"^G\d\d$", code) and r.get("desc") and r["desc"].lower() not in FONTS:
            m["name"][code], m["charge"][code], m["group"][code] = r["desc"], _money(r.get("charge")), r["desc"]
    for r in by.get("profile", []):
        k = r.get("sub_code", "")
        if k:
            m["members"][k] = [r.get("test%d" % i) for i in range(1, 31) if r.get("test%d" % i)]
    return m if any(k.startswith("G") and len(k) == 9 for k in m["name"]) else None


def _heading(code):
    """A result line that is not an item: a group heading (G01), a comment (G99...)."""
    return bool(re.match(r"^G\d\d$", code)) or code.startswith("G99")


def single_item(m, code):
    """The item billed whole for a line that is in no package: its sub-test when that carries a Charge, else the
    test, else its group when that carries one; a bare sub-test line counts only when billed whole. -> (key, name)
    or None for a heading."""
    if _heading(code):
        return None
    sub, grp = code[:6], code[:3]
    if len(code) == 6:
        return (code, _sub_name(m, code)) if m["charge"].get(code, 0) > 0 else None
    if m["charge"].get(sub, 0) > 0 and sub in m["name"]:
        return sub, _sub_name(m, sub)
    if code in m["name"] and (m["charge"].get(code, 0) > 0 or m["charge"].get(grp, 0) <= 0):
        return code, m["name"][code]
    if m["charge"].get(grp, 0) > 0 and grp in m["name"]:
        return grp, m["name"][grp]
    if code in m["name"]:
        return code, m["name"][code]
    return code, None


def _sub_name(m, sub):
    """A sub-test's name, with its group's in front where the sub-test's own name does not say it (PHYSICAL
    EXAMINATION is urine's and stool's alike)."""
    n, g = m["name"].get(sub, sub), m["group"].get(sub[:3])
    return ("%s: %s" % (g, n)) if g and g.lower() not in n.lower() else n


def _member_of(m, pkg, code, seen=None):
    """Which of a package's members a line belongs to: the member itself, its sub-test, or a package nested inside
    (CBC inside a health package). -> the member's code, or None."""
    seen = seen or set()
    mem = m["members"].get(pkg) or []
    if code in mem:
        return code
    if code[:6] in mem:
        return code[:6]
    for x in mem:
        if x.startswith("G00") and x not in seen and x in m["members"]:
            seen.add(x)
            if _member_of(m, x, code, seen):
                return x
    return None


def billed_items(c, refs, m=None):
    """S1202: {'source:refno': ['CBC (HAEMOGLOBIN, ...)', 'ESR (WINTROBE)', ...]} for the bills whose result lines
    were read for their package (bill_tests.booked not NULL), in the order billed. A bill with any line not read,
    or no lm_master, is left out -- its visit keeps S1196's reading. A code Labmate's lists do not carry is shown as
    the code itself (counted by the install's gate)."""
    m = masters(c) if m is None else m
    out = {}
    if not (refs and m and _has(c, "bill_tests")
            and "booked" in [r[1] for r in c.execute("PRAGMA table_info(bill_tests)")]):
        return out
    by_src = {}
    for r in refs:
        if ":" in r:
            s_, n_ = r.split(":", 1)
            by_src.setdefault(s_, []).append(n_)
    lines = {}
    for s_, ns in by_src.items():
        for i in range(0, len(ns), 400):
            part = ns[i:i + 400]
            for rf, code, bk in c.execute("SELECT refno, code, booked FROM bill_tests WHERE source=? AND refno IN (%s)"
                                          " ORDER BY rowid" % ",".join("?" * len(part)), [s_] + part):
                lines.setdefault("%s:%s" % (s_, rf), []).append((_cv(code), bk))
    for ref, ls in lines.items():
        if any(bk is None for _c, bk in ls):
            continue
        order, pk = [], {}
        for code, bk in ls:
            b = _cv(bk)
            if not code or _heading(code):
                continue
            if b:
                if b not in pk:
                    pk[b] = []
                    order.append(("p", b))
                mem = _member_of(m, b, code) or code
                if mem not in pk[b]:
                    pk[b].append(mem)
            else:
                it = single_item(m, code)
                if it and ("s", it) not in order:
                    order.append(("s", it))
        words = []
        import lab_one_exam as X                                           # S1466
        pl = X.plan([x[0] for kind, x in order if kind == "s"], [x for x, _b in ls if x], m["name"])
        for kind, x in order:
            if kind == "s":
                w = X.BIL_LONG if x[0] in pl and x[0] in X.BIL else pl[x[0]][1] if x[0] in pl else X.say(x[1]) or x[0]
                if x[0] not in pl or w not in words:
                    words.append(w)
                continue
            mem = m["members"].get(x) or []
            pos = {k: i for i, k in enumerate(mem)}
            got = sorted(pk[x], key=lambda k: (pos.get(k, len(mem)), k))
            names = X.words(got, m["name"])                             # inside a package: the member's own name
            words.append("%s (%s)" % (m["name"].get(x, x), ", ".join(names)) if names else m["name"].get(x, x))
        out[ref] = words
    return out


def load(c, p):
    """Everything the page and the Excel file show, for the filters p."""
    where, args = ["a.source='excel'"], []
    if p["fy"] != "all":
        where.append("a.fy=?")
        args.append(p["fy"])
    else:
        if p["from"]:
            where.append("a.doa>=?")
            args.append(p["from"])
        if p["to"]:
            where.append("a.doa<=?")
            args.append(p["to"])
    if p["scheme"] != "both":
        where.append("a.scheme=?")
        args.append(p["scheme"])
    if p["notpaid"]:
        where.append("COALESCE(TRIM(a.paid_month),'')=''")
    if p["q"]:
        qq = p["q"].upper()
        where.append("(UPPER(COALESCE(a.name,'')) LIKE ? OR COALESCE(a.ipd,'')=? OR UPPER(COALESCE(a.uhid,'')) LIKE ?)")
        args += ["%" + qq + "%", p["q"].lstrip("0") or p["q"], "%" + qq + "%"]
    rows = c.execute("SELECT a.id, a.fy, a.scheme, a.sno, a.month, a.name, a.doctor, a.doa, a.dod, a.ipd, a.uhid,"
                     " a.amount, a.paid_month FROM admissions a WHERE " + " AND ".join(where) +
                     " ORDER BY a.fy DESC, a.scheme, a.sno, a.id", args).fetchall()
    import lab_one_exam as X                                               # S1466: urine's parts are one test
    names = test_names(c)
    visits = {}
    if _has(c, "admission_bill"):
        ids = set(r[0] for r in rows)
        ab = [r for r in c.execute("SELECT admission_id, kind, ref, date, amount, tests, match FROM admission_bill"
                                   " ORDER BY date, rowid") if r[0] in ids]
        billed = billed_items(c, [r[2] for r in ab if r[1] == "labmate"])      # S1202; the ref is a key, never shown
        for aid, kind, ref, d, amt, tests, match in ab:
            if kind == "statement":
                tw = ("DTH statement (%s)" % str(tests).strip().lower()) if tests else "DTH statement"
            elif billed.get(ref):
                tw = "; ".join(billed[ref])
            else:
                codes = [x.strip() for x in str(tests or "").split(",") if x.strip()]
                tw = ", ".join(X.words(codes, names)) if codes else DASH
            visits.setdefault(aid, []).append({"date": d, "tests": tw, "amount": amt, "match": match})
    adm, here = [], dth_paid(c)
    for (aid, fy, scheme, sno, month, name, doctor, doa, dod, ipd, uhid, amount, paid) in rows:
        if not str(paid or "").strip() and here.get("x%d" % aid):          # S1521: marked as paid on DTH payments
            if p["notpaid"]:
                continue
            paid = here["x%d" % aid]
            paid += "-01" if re.match(r"20\d\d-\d\d$", paid) else ""         # S1777: a month, or why DTH owes nothing for it
        vs = visits.get(aid, [])
        kinds = set(x["match"] for x in vs)
        if "ipd" in kinds or "name" in kinds:
            src = "Workbook + Labmate" + (" + statement" if "statement" in kinds else "")
        elif "statement" in kinds:
            src = "Workbook + DTH statement"
        else:
            src = "Workbook only"
        adm.append({"id": aid, "fy": fy, "scheme": scheme, "sno": sno, "month": mon_text(month), "name": name or "",
                    "doctor": doctor or "", "doa": doa, "dod": dod, "ipd": ipd or "", "uhid": uhid or "",
                    "amount": amount, "paid": mon_text(paid), "visits": vs, "kinds": kinds, "source": src,
                    "check": ("name" in kinds) or not ipd})
    t = {"n": len(adm), "ayushman": sum(1 for a in adm if a["scheme"] == "ayushman"),
         "tpa": sum(1 for a in adm if a["scheme"] == "tpa"),
         "amount": sum(a["amount"] or 0 for a in adm),
         "unpaid": [a for a in adm if not a["paid"]],
         "check": sum(1 for a in adm if a["check"]),
         "check_name": sum(1 for a in adm if "name" in a["kinds"]),
         "check_ipd": sum(1 for a in adm if not a["ipd"])}
    t["unpaid_amount"] = sum(a["amount"] or 0 for a in t["unpaid"])
    j = {"both": [a for a in adm if "ipd" in a["kinds"]],
         "name": [a for a in adm if "name" in a["kinds"] and "ipd" not in a["kinds"]],
         "stmt": [a for a in adm if "statement" in a["kinds"]],
         "none": [a for a in adm if not a["visits"]],
         "lm": labmate_only(c, p)}
    joined = None
    if _has(c, "k2_state"):
        r = c.execute("SELECT v FROM k2_state WHERE k='joined'").fetchone()
        joined = r[0] if r else None
    return {"adm": adm, "tiles": t, "join": j, "joined": joined}


def dth_paid(c):
    """S1521: {"x<admission>": the month DTH paid it}, as marked under DTH payments."""
    try:
        import lab_dthpay as P                                             # noqa: PLC0415
        return dict(P.settled(c), **P.paid(c))                             # S1777: settled otherwise is not pending either
    except Exception:                                                      # noqa: BLE001 -- the register as the workbook has it
        return {}


def labmate_only(c, p):
    """Ayushman/TPA IPDs on Labmate bills that no workbook admission carries (IPD + financial year)."""
    if not _has(c, "admissions_labmate"):
        return []
    where = ["l.class IN ('ayushman','tpa')",
             "NOT EXISTS (SELECT 1 FROM admissions a WHERE a.source='excel' AND a.ipd=l.ipd_no AND a.fy=l.fy)"]
    args = []
    if p["fy"] != "all":
        where.append("l.fy=?")
        args.append(p["fy"])
    else:
        if p["from"]:
            where.append("l.last_bill>=?")
            args.append(p["from"])
        if p["to"]:
            where.append("l.first_bill<=?")
            args.append(p["to"])
    if p["scheme"] != "both":
        where.append("l.class=?")
        args.append(p["scheme"])
    out = []
    has_bills = _has(c, "bills")
    for fy, ipd, klass, first, last, n, net in c.execute(
            "SELECT l.fy, l.ipd_no, l.class, l.first_bill, l.last_bill, l.bills, l.net_total FROM admissions_labmate l"
            " WHERE " + " AND ".join(where) + " ORDER BY l.fy DESC, l.first_bill, l.ipd_no", args).fetchall():
        nm = ""
        if has_bills:
            r = c.execute("SELECT name FROM bills WHERE ipd_no=? AND fy=? AND cancelled=0 ORDER BY bill_date LIMIT 1",
                          (ipd, fy)).fetchone()
            nm = (r[0] if r else "") or ""
        if p["q"]:
            if p["q"].upper() not in nm.upper() and (p["q"].lstrip("0") or p["q"]) != str(ipd):
                continue
        out.append({"fy": fy, "ipd": ipd, "scheme": klass, "first": first, "last": last, "bills": n, "net": net,
                    "name": nm})
    return out


# ------------------------------------------------------------------------------------------------ the page
CSS = """
body{margin:0;background:#F4F5F7;font-family:Inter,system-ui,-apple-system,'Segoe UI',sans-serif;color:#111827}
a{color:#1D4ED8}a:hover{color:#1E3A8A}
.wrap{max-width:1240px;margin:0 auto;padding:24px 20px 48px;display:flex;flex-direction:column;gap:18px}
.top{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:12px}
.sub{font-size:13px;color:#4B5563}h1{margin:4px 0 0;font-size:28px;color:#111827}
.btn{display:inline-flex;align-items:center;min-height:44px;padding:0 18px;border-radius:8px;border:1px solid #1D4ED8;
 background:#1D4ED8;color:#fff;font-size:15px;font-weight:600;text-decoration:none}.btn:hover{color:#fff;background:#1E40AF}
form.f{display:flex;flex-wrap:wrap;gap:12px;align-items:flex-end;background:#fff;border:1px solid #E5E7EB;border-radius:10px;padding:14px}
form.f label{display:flex;flex-direction:column;gap:4px;font-size:13px;color:#374151}
form.f select,form.f input[type=date],form.f input[type=search]{min-height:40px;padding:0 10px;border:1px solid #D1D5DB;border-radius:6px;font-size:14px;background:#fff}
form.f input:disabled{background:#F3F4F6;color:#6B7280}
form.f label.ck{flex-direction:row;align-items:center;gap:8px;min-height:44px;font-size:14px;color:#111827}
form.f label.grow{flex:1 1 200px}
.show{min-height:40px;padding:0 16px;border-radius:6px;border:1px solid #D1D5DB;background:#fff;font-size:14px;font-weight:600}
.tiles{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}
.tile{background:#fff;border:1px solid #E5E7EB;border-radius:10px;padding:14px}
.tile .k{font-size:13px;color:#4B5563}.tile .v{font-size:26px;font-weight:700;color:#111827}.tile .v.am{color:#B45309}
.tabs{display:flex;gap:8px;flex-wrap:wrap}
.tab{display:inline-flex;align-items:center;min-height:44px;padding:0 16px;border-radius:8px;font-size:14px;font-weight:600;
 text-decoration:none;background:#fff;color:#111827;border:1px solid #D1D5DB}.tab.on{background:#111827;color:#fff;border-color:#111827}
.box{background:#fff;border:1px solid #E5E7EB;border-radius:10px;overflow-x:auto}
table{border-collapse:collapse;width:100%}
th{font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:#4B5563;text-align:left;padding:8px 10px;border-bottom:1px solid #D1D5DB;background:#F9FAFB}
td{font-size:14px;padding:9px 10px;border-bottom:1px solid #E5E7EB;color:#111827;vertical-align:top}
td.r,th.r{text-align:right}td.nm{font-weight:600}td.src{font-size:12px;color:#4B5563}
tr.open{background:#EFF6FF}.tg{width:30px;height:30px;border-radius:6px;border:1px solid #D1D5DB;background:#fff;font-size:14px;cursor:pointer}
td.vis{background:#F9FAFB;padding:6px 10px 12px}.vh{font-size:12px;color:#4B5563;margin-bottom:4px}
.ok{color:#166534}.warn{color:#B45309;font-weight:600}.mut{color:#6B7280}
.note{padding:12px 14px;font-size:14px;color:#374151;margin:0}
.jn{padding:16px;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}
.jn .v{font-size:26px;font-weight:700}.jn .k{font-size:14px;color:#374151}
h2{font-size:17px;margin:0;padding:14px 14px 4px}
.foot{font-size:13px;color:#6B7280}
@media (max-width:760px){.tiles,.jn{grid-template-columns:repeat(2,minmax(0,1fr))}h1{font-size:22px}}
"""

JS = """
(function(){
  document.querySelectorAll('button.tg').forEach(function(b){b.addEventListener('click',function(){
    var id=b.getAttribute('data-id'),row=document.getElementById('v'+id),tr=b.closest('tr'),open=row.hidden;
    row.hidden=!open;b.textContent=open?'\\u2212':'+';b.setAttribute('aria-expanded',open?'true':'false');
    tr.classList.toggle('open',open);});});
  var f=document.getElementById('f'),fy=document.getElementById('fy');
  function dates(){var any=fy.value==='all';['from','to'].forEach(function(n){var e=document.getElementById(n);if(e)e.disabled=!any;});}
  if(f&&fy){fy.addEventListener('change',function(){dates();f.submit();});dates();}
  ['scheme','notpaid'].forEach(function(n){var e=document.getElementById(n);if(e&&f)e.addEventListener('change',function(){f.submit();});});
})();
"""


def _qs(p, **over):
    d = {"fy": p["fy"], "scheme": p["scheme"], "tab": p["tab"]}
    if p["fy"] == "all":
        if p["from"]:
            d["from"] = p["from"]
        if p["to"]:
            d["to"] = p["to"]
    if p["notpaid"]:
        d["notpaid"] = "1"
    if p["q"]:
        d["q"] = p["q"]
    d.update(over)
    return urlencode([(k, v) for k, v in d.items() if v not in (None, "")])


def _view_word(p):
    if p["fy"] != "all":
        return "financial year %s" % p["fy"]
    return "%s to %s" % (dmy(p["from"]) if p["from"] else "the start", dmy(p["to"]) if p["to"] else "today")


def _filters(p, fys):
    opts = "".join("<option value='%s'%s>%s</option>" % (esc(f), " selected" if f == p["fy"] else "", esc(f)) for f in fys)
    opts += "<option value='all'%s>Any period…</option>" % (" selected" if p["fy"] == "all" else "")
    lo, hi = fy_bounds(p["fy"]) if p["fy"] != "all" else (p["from"], p["to"])
    sch = "".join("<option value='%s'%s>%s</option>" % (v, " selected" if v == p["scheme"] else "", w)
                  for v, w in (("both", "Ayushman + TPA"), ("ayushman", "Ayushman"), ("tpa", "TPA")))
    return ("<form class='f' id='f' method='get' action='%s'>"
            "<input type='hidden' name='tab' value='%s'>"
            "<label>Financial year<select id='fy' name='fy'>%s</select></label>"
            "<label>Scheme<select id='scheme' name='scheme'>%s</select></label>"
            "<label>From<input type='date' id='from' name='from' value='%s'></label>"
            "<label>To<input type='date' id='to' name='to' value='%s'></label>"
            "<label class='ck'><input type='checkbox' id='notpaid' name='notpaid' value='1'%s> Not yet paid only</label>"
            "<label class='grow'>Find patient / IPD / UHID<input type='search' name='q' value='%s' placeholder='Name, IPD or UHID'></label>"
            "<button class='show' type='submit'>Show</button></form>"
            % (BASE, esc(p["tab"]), opts, sch, esc(lo), esc(hi), " checked" if p["notpaid"] else "", esc(p["q"])))


def _tiles(v, p):
    t = v["tiles"]
    return ("<div class='tiles'>"
            "<div class='tile'><div class='k'>Admissions</div><div class='v'>%s</div><div class='k'>Ayushman %s · TPA %s</div></div>"
            "<div class='tile'><div class='k'>Lab amount</div><div class='v'>%s</div><div class='k'>from the register</div></div>"
            "<div class='tile'><div class='k'>Not yet paid</div><div class='v am'>%s · %s</div><a class='k' href='%s?%s'>Patient-wise list ›</a></div>"
            "<div class='tile'><div class='k'>To check</div><div class='v'>%s</div><div class='k'>name-only match %s · IPD blank %s</div></div>"
            "</div>" % (inr(t["n"], False), inr(t["ayushman"], False), inr(t["tpa"], False), inr(t["amount"]),
                        inr(len(t["unpaid"]), False), inr(t["unpaid_amount"]), BASE, esc(_qs(p, tab="pend")),
                        inr(t["check"], False), inr(t["check_name"], False), inr(t["check_ipd"], False)))


def _tabs(v, p):
    out = []
    for tid, word in (("reg", "Register (%s)" % inr(v["tiles"]["n"], False)),
                      ("pend", "Not yet paid (%s)" % inr(len(v["tiles"]["unpaid"]), False)),
                      ("join", "Matching report")):
        out.append("<a class='tab%s' href='%s?%s'>%s</a>" % (" on" if tid == p["tab"] else "", BASE,
                                                               esc(_qs(p, tab=tid)), esc(word)))
    return "<nav class='tabs' aria-label='Views'>%s</nav>" % "".join(out)


def _visit_rows(a):
    rows = "".join("<tr><td>%s</td><td>%s</td><td class='r'>%s</td><td class='%s'>%s</td></tr>"
                   % (dmy(x["date"]), esc(x["tests"]), inr(x["amount"]), "ok" if x["match"] == "ipd" else "warn",
                      esc(MATCH_WORD.get(x["match"], x["match"] or ""))) for x in a["visits"])
    if not rows:
        rows = "<tr><td colspan='4' class='mut'>No lab visit found for this admission.</td></tr>"
    return ("<div class='vh'>Lab visits in this admission (from Labmate · no bill numbers)</div>"
            "<table><thead><tr><th>Date</th><th>Tests</th><th class='r'>Amount</th><th>Match</th></tr></thead>"
            "<tbody>%s</tbody></table>" % rows)


def _register(v):
    if not v["adm"]:
        return "<div class='box'><p class='note'>No admission in this view.</p></div>"
    body = []
    for a in v["adm"]:
        body.append("<tr><td><button class='tg' type='button' data-id='%d' aria-expanded='false' aria-label='Show visits'>+</button></td>"
                    "<td>%s</td><td class='nm'>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td>"
                    "<td class='r'>%s</td><td class='%s'>%s</td><td class='src'>%s</td></tr>"
                    % (a["id"], esc(a["month"]), esc(a["name"]), scheme_word(a["scheme"]), esc(a["doctor"] or DASH),
                       dmy(a["doa"]), dmy(a["dod"]), esc(a["ipd"] or DASH), esc(a["uhid"] or DASH), inr(a["amount"]),
                       "ok" if a["paid"] else "warn", esc(a["paid"] or "Not yet"), esc(a["source"])))
        body.append("<tr id='v%d' hidden><td></td><td colspan='11' class='vis'>%s</td></tr>" % (a["id"], _visit_rows(a)))
    return ("<div class='box'><table><thead><tr><th style='width:34px'></th><th>Month</th><th>Patient</th><th>Scheme</th>"
            "<th>Doctor in charge</th><th>Admitted</th><th>Discharged</th><th>IPD</th><th>UHID</th><th class='r'>Lab amount</th>"
            "<th>Paid</th><th>Source</th></tr></thead><tbody>%s</tbody></table></div>" % "".join(body))


def _pending(v, p):
    rows = []
    for a in v["tiles"]["unpaid"]:
        n = months_since(as_date(a["doa"]))
        rows.append("<tr><td class='nm'>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td class='r'>%s</td><td>%s</td>"
                    "<td class='mut'>not checked yet</td><td>%s</td></tr>"
                    % (esc(a["name"]), scheme_word(a["scheme"]), dmy(a["doa"]), esc(a["ipd"] or DASH),
                       esc(a["uhid"] or DASH), inr(a["amount"]),
                       ("%d month%s" % (n, "" if n == 1 else "s")) if n is not None else DASH, DASH))
    if not rows:
        rows = ["<tr><td colspan='9' class='mut'>Nothing waiting for payment in this view.</td></tr>"]
    return ("<div class='box' id='pending'><p class='note'>Not yet paid, %s — patient-wise, for the physical-register "
            "check. Staff will mark <b>Haan / Nahi</b> on the lab app (it comes with the staff app); you will see it here.</p>"
            "<table><thead><tr><th>Patient</th><th>Scheme</th><th>Admitted</th><th>IPD</th><th>UHID</th><th class='r'>Lab amount</th>"
            "<th>Pending for</th><th>In physical register?</th><th>Register shows</th></tr></thead><tbody>%s</tbody></table></div>"
            % (esc(_view_word(p)), "".join(rows)))


def _adm_table(lst):
    if not lst:
        return "<p class='note mut'>None in this view.</p>"
    rows = "".join("<tr><td>%s</td><td class='nm'>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td>"
                   "<td class='r'>%s</td><td class='r'>%d</td></tr>"
                   % (esc(a["fy"]), esc(a["name"]), scheme_word(a["scheme"]), dmy(a["doa"]), dmy(a["dod"]),
                      esc(a["ipd"] or DASH), esc(a["uhid"] or DASH), inr(a["amount"]), len(a["visits"])) for a in lst)
    return ("<table><thead><tr><th>Year</th><th>Patient</th><th>Scheme</th><th>Admitted</th><th>Discharged</th><th>IPD</th>"
            "<th>UHID</th><th class='r'>Lab amount</th><th class='r'>Visits</th></tr></thead><tbody>%s</tbody></table>" % rows)


def _join(v):
    j = v["join"]
    lm = j["lm"]
    lmrows = "".join("<tr><td>%s</td><td>%s</td><td class='nm'>%s</td><td>%s</td><td>%s</td><td>%s</td>"
                     "<td class='r'>%d</td><td class='r'>%s</td></tr>"
                     % (esc(x["fy"]), esc(x["ipd"]), esc(x["name"] or DASH), scheme_word(x["scheme"]), dmy(x["first"]),
                        dmy(x["last"]), x["bills"] or 0, inr(x["net"])) for x in lm)
    lmtab = ("<table><thead><tr><th>Year</th><th>IPD</th><th>Patient (on the bill)</th><th>Scheme</th><th>First bill</th>"
             "<th>Last bill</th><th class='r'>Bills</th><th class='r'>Amount</th></tr></thead><tbody>%s</tbody></table>" % lmrows
             ) if lm else "<p class='note mut'>None in this view.</p>"
    return ("<div class='box'><div class='jn'>"
            "<div><div class='v'>%s</div><div class='k'>admissions in both your workbook and Labmate (IPD + year)</div></div>"
            "<div><div class='v'>%s</div><div class='k'>in your workbook, IPD not on any Labmate bill — bills joined on name "
            "inside the dates, marked <b>check</b></div></div>"
            "<div><div class='v'>%s</div><div class='k'>in your workbook with no lab visit found</div></div>"
            "<div><div class='v'>%s</div><div class='k'>in Labmate only — an IPD on lab bills with no line in your workbook</div></div>"
            "</div><p class='note mut'>%s admissions have visits from the DTH monthly statements (25-04-2025 to 25-03-2026, "
            "where Labmate has no copy).</p></div>"
            "<div class='box'><h2>Name-only matches — to check (%s)</h2>%s</div>"
            "<div class='box'><h2>No lab visit found (%s)</h2>%s</div>"
            "<div class='box'><h2>In Labmate only (%s)</h2>%s</div>"
            % (inr(len(j["both"]), False), inr(len(j["name"]), False), inr(len(j["none"]), False), inr(len(lm), False),
               inr(len(j["stmt"]), False),
               inr(len(j["name"]), False), _adm_table(j["name"]),
               inr(len(j["none"]), False), _adm_table(j["none"]),
               inr(len(lm), False), lmtab))


def _shell(body, code=200):
    html = ("<!doctype html><html lang='en'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<title>Discharge register · NK Pathology</title><style>%s</style></head><body><div class='wrap'>%s</div>"
            "<script>%s</script></body></html>" % (CSS, body, JS))
    return Response(html, status=code, mimetype="text/html", headers={"Cache-Control": "no-store"})


def _head(p, dl=True):
    btn = ("<a class='btn' href='%s?%s'>Download Excel (this view)</a>" % (XLSX, esc(_qs(p, tab=None)))) if dl else ""
    return ("<div class='top'><div><div class='sub'>NK Pathology · Lab records</div>"
            "<h1>Ayushman &amp; TPA discharge register</h1></div>%s</div>" % btn)


def page():
    if not is_owner():
        return _shell("<div class='box'><p class='note'><b>Not permitted.</b> This page is Dr Manoj's alone.</p></div>", 403)
    p0 = {"fy": "all", "scheme": "both", "from": "", "to": "", "notpaid": False, "q": "", "tab": "reg"}
    try:
        c = lab_con()
    except Exception:                                                      # noqa: BLE001
        return _shell(_head(p0, False) + "<div class='box'><p class='note'>The lab database cannot be read just now. "
                                         "Nothing is lost; try again in a few minutes.</p></div>", 503)
    try:
        if not _has(c, "admissions"):
            return _shell(_head(p0, False) + "<div class='box'><p class='note'>The discharge register is not on the server yet.</p></div>")
        fys = fys_of(c)
        p = params(request.args, fys)
        v = load(c, p)
    finally:
        c.close()
    body = [_head(p), _filters(p, fys), _tiles(v, p), _tabs(v, p)]
    body.append(_register(v) if p["tab"] == "reg" else _pending(v, p) if p["tab"] == "pend" else _join(v))
    when = (dmy(v["joined"][:10]) + " " + v["joined"][11:16]) if v["joined"] else DASH
    body.append("<div class='foot'>The Excel download keeps your v2 workbook's layout: one sheet per year and scheme, each "
                "admission one line with its visits grouped (collapsible) under it, and a Pending sheet per year. "
                "Lab visits last matched %s IST. Read only — nothing here changes Labmate or the register.</div>" % esc(when))
    return _shell("".join(body))


# ------------------------------------------------------------------------------------------------ the Excel file
class _Sheet(object):
    def __init__(self, name, widths):
        self.name, self.widths, self.rows = name, widths, []

    def add(self, cells, level=0):
        """cells: [(value, style)] from column A; None = an empty cell."""
        self.rows.append((cells, level))


_EPOCH = dt.date(1899, 12, 30)
B, DT, AM, BAM, G, GDT, GAM = 1, 2, 3, 4, 5, 6, 7


def _col(i):
    s, i = "", i + 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def _num(v):
    f = round(float(v), 2)
    return str(int(f)) if f == int(f) else repr(f)


def _cell_xml(ref, v, st):
    if v is None or v == "":
        return ""
    if isinstance(v, dt.date):
        return "<c r='%s' s='%d'><v>%d</v></c>" % (ref, st, (v - _EPOCH).days)
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return "<c r='%s' s='%d'><v>%s</v></c>" % (ref, st, _num(v))
    txt = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(v))
    return "<c r='%s' s='%d' t='inlineStr'><is><t xml:space='preserve'>%s</t></is></c>" % (ref, st, _xesc(txt))


def _sheet_xml(sh):
    out = ["<?xml version='1.0' encoding='UTF-8' standalone='yes'?>",
           "<worksheet xmlns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'>",
           "<sheetPr><outlinePr summaryBelow='0'/></sheetPr>",
           "<sheetViews><sheetView workbookViewId='0'><pane ySplit='1' topLeftCell='A2' activePane='bottomLeft' state='frozen'/>"
           "</sheetView></sheetViews>",
           "<sheetFormatPr defaultRowHeight='15' outlineLevelRow='1'/>",
           "<cols>%s</cols>" % "".join("<col min='%d' max='%d' width='%s' customWidth='1'/>" % (i + 1, i + 1, w)
                                       for i, w in enumerate(sh.widths)),
           "<sheetData>"]
    for r, (cells, level) in enumerate(sh.rows, 1):
        xs = "".join(_cell_xml("%s%d" % (_col(i), r), v, st) for i, (v, st) in enumerate(cells))
        out.append("<row r='%d'%s>%s</row>" % (r, " outlineLevel='1'" if level else "", xs))
    out.append("</sheetData></worksheet>")
    return "".join(out)


STYLES = ("<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
          "<styleSheet xmlns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'>"
          "<numFmts count='1'><numFmt numFmtId='164' formatCode='dd-mm-yyyy'/></numFmts>"
          "<fonts count='3'><font><sz val='11'/><name val='Calibri'/></font><font><b/><sz val='11'/><name val='Calibri'/></font>"
          "<font><sz val='10'/><color rgb='FF4B5563'/><name val='Calibri'/></font></fonts>"
          "<fills count='2'><fill><patternFill patternType='none'/></fill><fill><patternFill patternType='gray125'/></fill></fills>"
          "<borders count='1'><border><left/><right/><top/><bottom/><diagonal/></border></borders>"
          "<cellStyleXfs count='1'><xf numFmtId='0' fontId='0' fillId='0' borderId='0'/></cellStyleXfs>"
          "<cellXfs count='8'>"
          "<xf numFmtId='0' fontId='0' fillId='0' borderId='0' xfId='0'/>"
          "<xf numFmtId='0' fontId='1' fillId='0' borderId='0' xfId='0' applyFont='1'/>"
          "<xf numFmtId='164' fontId='0' fillId='0' borderId='0' xfId='0' applyNumberFormat='1'/>"
          "<xf numFmtId='3' fontId='0' fillId='0' borderId='0' xfId='0' applyNumberFormat='1'/>"
          "<xf numFmtId='3' fontId='1' fillId='0' borderId='0' xfId='0' applyNumberFormat='1' applyFont='1'/>"
          "<xf numFmtId='0' fontId='2' fillId='0' borderId='0' xfId='0' applyFont='1'/>"
          "<xf numFmtId='164' fontId='2' fillId='0' borderId='0' xfId='0' applyNumberFormat='1' applyFont='1'/>"
          "<xf numFmtId='3' fontId='2' fillId='0' borderId='0' xfId='0' applyNumberFormat='1' applyFont='1'/>"
          "</cellXfs><cellStyles count='1'><cellStyle name='Normal' xfId='0' builtinId='0'/></cellStyles></styleSheet>")


def _safe_name(n, used):
    n = re.sub(r"[\[\]:*?/\\]", "-", n)[:31] or "Sheet"
    base, k = n, 2
    while n.lower() in used:
        suf = " (%d)" % k
        n = base[:31 - len(suf)] + suf
        k += 1
    used.add(n.lower())
    return n


def workbook_sheets(v):
    """[_Sheet] for the view: one per year + scheme (the page's order), then a Pending sheet per year."""
    groups, order = {}, []
    for a in v["adm"]:
        k = (a["fy"], a["scheme"])
        if k not in groups:
            groups[k] = []
            order.append(k)
        groups[k].append(a)
    sheets, used = [], set()
    hdr = ["S.No", "Month", "Patient", "Doctor in charge", "Admitted", "Discharged", "IPD", "UHID", "Lab amount",
           "Paid (month)", "Source"]
    for fy, scheme in order:
        sh = _Sheet(_safe_name("%s %s" % (scheme_word(scheme), fy), used), [7, 9, 30, 22, 12, 12, 9, 13, 12, 12, 24])
        sh.add([(h, B) for h in hdr])
        tot = 0.0
        for a in sorted(groups[(fy, scheme)], key=lambda x: (x["sno"] if x["sno"] is not None else 10 ** 9, x["id"])):
            tot += a["amount"] or 0
            sh.add([(a["sno"], 0), (a["month"], 0), (a["name"], B), (a["doctor"], 0), (as_date(a["doa"]), DT),
                    (as_date(a["dod"]), DT), (a["ipd"], 0), (a["uhid"], 0), (a["amount"], AM), (a["paid"] or "Not yet", 0),
                    (a["source"], 0)])
            for x in a["visits"]:
                sh.add([(None, 0), ("visit", G), (x["tests"], G), (None, 0), (as_date(x["date"]), GDT), (None, 0), (None, 0),
                        (None, 0), (x["amount"], GAM), (None, 0), (MATCH_WORD.get(x["match"], x["match"] or ""), G)], level=1)
        sh.add([(None, 0), (None, 0), ("Total (%d admissions)" % len(groups[(fy, scheme)]), B), (None, 0), (None, 0),
                (None, 0), (None, 0), (None, 0), (round(tot, 2), BAM)])
        sheets.append(sh)
    fys = []
    for a in v["tiles"]["unpaid"]:
        if a["fy"] not in fys:
            fys.append(a["fy"])
    for fy in fys:
        sh = _Sheet(_safe_name("Pending %s" % fy, used), [30, 10, 12, 9, 13, 12, 12, 20, 22])
        sh.add([(h, B) for h in ("Patient", "Scheme", "Admitted", "IPD", "UHID", "Lab amount", "Pending (months)",
                                 "In physical register?", "Register shows")])
        tot = 0.0
        for a in [x for x in v["tiles"]["unpaid"] if x["fy"] == fy]:
            tot += a["amount"] or 0
            sh.add([(a["name"], B), (scheme_word(a["scheme"]), 0), (as_date(a["doa"]), DT), (a["ipd"], 0), (a["uhid"], 0),
                    (a["amount"], AM), (months_since(as_date(a["doa"])), 0), ("not checked yet", G), (None, 0)])
        sh.add([("Total", B), (None, 0), (None, 0), (None, 0), (None, 0), (round(tot, 2), BAM)])
        sheets.append(sh)
    if not sheets:
        sh = _Sheet("Register", [60])
        sh.add([("No admission in this view.", 0)])
        sheets.append(sh)
    return sheets


def xlsx_bytes(sheets):
    n = len(sheets)
    ct = ("<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
          "<Types xmlns='http://schemas.openxmlformats.org/package/2006/content-types'>"
          "<Default Extension='rels' ContentType='application/vnd.openxmlformats-package.relationships+xml'/>"
          "<Default Extension='xml' ContentType='application/xml'/>"
          "<Override PartName='/xl/workbook.xml' ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml'/>"
          "<Override PartName='/xl/styles.xml' ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml'/>"
          + "".join("<Override PartName='/xl/worksheets/sheet%d.xml' ContentType='application/vnd.openxmlformats-officedocument."
                    "spreadsheetml.worksheet+xml'/>" % (i + 1) for i in range(n)) + "</Types>")
    rels = ("<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
            "<Relationships xmlns='http://schemas.openxmlformats.org/package/2006/relationships'>"
            "<Relationship Id='rId1' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument'"
            " Target='xl/workbook.xml'/></Relationships>")
    wb = ("<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
          "<workbook xmlns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'"
          " xmlns:r='http://schemas.openxmlformats.org/officeDocument/2006/relationships'>"
          "<bookViews><workbookView/></bookViews><sheets>"
          + "".join("<sheet name='%s' sheetId='%d' r:id='rId%d'/>" % (_xesc(s.name, {"'": "&apos;"}), i + 1, i + 1)
                    for i, s in enumerate(sheets)) + "</sheets></workbook>")
    wrels = ("<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
             "<Relationships xmlns='http://schemas.openxmlformats.org/package/2006/relationships'>"
             + "".join("<Relationship Id='rId%d' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet'"
                       " Target='worksheets/sheet%d.xml'/>" % (i + 1, i + 1) for i in range(n))
             + "<Relationship Id='rId%d' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles'"
               " Target='styles.xml'/></Relationships>" % (n + 1))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("xl/workbook.xml", wb)
        z.writestr("xl/_rels/workbook.xml.rels", wrels)
        z.writestr("xl/styles.xml", STYLES)
        for i, s in enumerate(sheets):
            z.writestr("xl/worksheets/sheet%d.xml" % (i + 1), _sheet_xml(s))
    return buf.getvalue()


def download():
    if not is_owner():
        return Response("Not permitted.", status=403, mimetype="text/plain", headers={"Cache-Control": "no-store"})
    try:
        c = lab_con()
    except Exception:                                                      # noqa: BLE001
        return Response("The lab database cannot be read just now.", status=503, mimetype="text/plain",
                        headers={"Cache-Control": "no-store"})
    try:
        if not _has(c, "admissions"):
            return Response("The discharge register is not on the server yet.", status=404, mimetype="text/plain",
                            headers={"Cache-Control": "no-store"})
        p = params(request.args, fys_of(c))
        v = load(c, p)
    finally:
        c.close()
    data = xlsx_bytes(workbook_sheets(v))
    what = p["fy"] if p["fy"] != "all" else "period"
    fname = "NK_discharge_register_%s_%s_%s.xlsx" % (what, p["scheme"], today().strftime("%Y%m%d"))
    return Response(data, status=200, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": "attachment; filename=%s" % fname, "Cache-Control": "no-store"})
