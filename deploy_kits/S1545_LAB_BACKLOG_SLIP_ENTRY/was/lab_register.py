#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_register.py -- S1531 + S1532 + S1534 + S1542 + S1544_LAB_BACKLOG_SPELLINGS (NK Pathology, session 753, 22-Dec-2026). NK PATHOLOGY'S FILE.

HIS WORDS (22-Dec): 09:17 the DTH monthly statements first, Labmate the cross-check, slips and registers only where required; 09:25 December too, the slip the
last word; 09:46 "optimise an accurate flow as per staff limitations"; 07:07 mechanical for the staff, who never reopen the old Excel files.

THE BACKLOG = every unpaid Ayushman / TPA case of the discharge workbook (lab_k2's admissions, loaded once, never written): the discharged ones, and from
August 2026 the cases known from DTH's statements alone (one line a patient a month, no IPD or dates).
  THREE RECORDS of each: the Excel, Labmate (by the IPD, else DTH's bills of the name in its days), DTH's monthly statements (stmt_lines).
  TWO THAT AGREE settle it, with nobody's work. Labmate and the statement against the Excel only where the bills are of its own IPD.
  NO TWO AGREE: the staff look for that patient's slips alone, count them, tap the box ticked. As many as a record's visits or days -> that record stands.
    No slip and no record at all: DTH's register. They see no amount and no count of ours, and decide nothing.
  NOTHING PROVES IT: Labmate's figure is used (else the statement's, else the Excel's) and the case is marked, for him and Dr Bhawna to look at if they wish.

  GET  /finance/lab/register        the page (staff: Hindi; him and Dr Bhawna: English)
  POST /finance/lab/register/do     {a: slips | dth | decide | reopen} (JSON only)

THE ANSWERS are lab_answer rows of kind 'register', key = the workbook row's id: slips, tick, dth, ipd (the staff's); final, kind, final_note (a decision;
final '' = opened again); the earlier same / amount / note are read as before.
THE FIGURE USED REACHES the receivable and the DTH payments (lab_dthpay.cases / left, wrapped at mount) and the discharge register and its Excel download
(lab_discharge.lab_con: a TEMP view over admissions on that read-only connection). The admissions table itself is never written. A discharge marked on the app
whose IPD is that of a case from the statement is the same case: it is counted once.
WHO: him, Dr Bhawna (lab.desk.logins), reception and the lab / DTH staff (lab.staff.logins); the setting lab.register.logins names others ('-' = him
alone). Deciding is his and Dr Bhawna's.
"""
import datetime as dt
import difflib
import html
import itertools
import json
import os
import re
import sys

from flask import Response, jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_journey as J                                                    # noqa: E402
import lab_journey_web as W                                                # noqa: E402
import lab_staff as LS                                                     # noqa: E402

KIT = "S1544_LAB_BACKLOG_SPELLINGS"      # on S1531, S1532, S1534, S1542
BASE = "/finance/lab/register"
SCHEMES = {"ayushman": ("आयुष्मान", "Ayushman"), "tpa": ("TPA", "TPA")}
MON = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}")
DASH = "—"
NOTE_MAX = 120
esc = lambda x: html.escape(str(x if x is not None else ""), quote=True)   # noqa: E731


# ------------------------------------------------------------------------------------------------------------ who
def _set(v):
    return set(w.strip().lower() for w in (v or "").split(",") if w.strip())


def logins():
    """The logins besides his; None = the default (Dr Bhawna, reception, the lab staff)."""
    v = LS.setting("lab.register.logins", None)
    if v is None or not str(v).strip():
        return None
    return set() if str(v).strip() == "-" else _set(v)


def boss(u):
    return bool(u) and (LS.is_owner(u) or u in W.desk_logins())


def may(u):
    if not u:
        return False
    if LS.is_owner(u):
        return True
    named = logins()
    if named is not None:
        return u in named
    return u in W.desk_logins() or (W.on() and u in W.rec_logins()) or LS.is_staff(u)


def eng(u):
    return boss(u)


# ------------------------------------------------------------------------------------------------------------ small words
def dmy(d):
    """'3 Oct 2025' -- always with the year."""
    d = str(d or "")
    return "%d %s %s" % (int(d[8:10]), MON[int(d[5:7]) - 1], d[:4]) if ISO.match(d) else DASH


def inr(v):
    return J.inr(v) if v is not None else DASH


def fy_key(fy):
    return str(fy or "")


# ------------------------------------------------------------------------------------------------------------ the rows
def _paid_on_app(c):
    try:
        import lab_discharge as LD                                         # noqa: PLC0415 -- S1521's marks, as the discharge register reads them
        return LD.dth_paid(c) or {}
    except Exception:                                                      # noqa: BLE001
        return {}


def digits(s):
    m = re.search(r"\d+", str(s or ""))
    return m.group(0).lstrip("0") if m else ""


def _day(d, n=0):
    try:
        return (dt.date.fromisoformat(str(d)[:10]) + dt.timedelta(days=n)).isoformat()
    except ValueError:
        return ""


# ------------------------------------------------------------------------------------------------------------ the records of a case (S1542)
def tight(s):
    """A name without its gaps: 'RAM BETI' and 'RAMBETI' are one."""
    return LS.name_key(s).replace(" ", "")


def like(a, b):
    """How alike two names are, 0 to 1 (FAZAL / FAJAL, KAUSHALYA / KOSHALYA; a name written short counts as close). Used only where the money is equal to the rupee, too."""
    if not a or not b or min(len(a), len(b)) < 4:
        return 1.0 if a and a == b else 0.0
    if a == b:
        return 1.0
    w = difflib.SequenceMatcher(None, a, b, autojunk=False)
    if a.startswith(b) or b.startswith(a):
        return 0.8
    return w.ratio() if w.quick_ratio() >= 0.72 else 0.0


def pieced(mine, found, key, aim, least):
    """The entries of names like this one that, with what the case has already, make up one of the amounts: whole names together, the fewest, the closest. Bills of
    two IPDs are never one case; two spellings or more are put together only on the strength of one IPD, or where every one is close."""
    names = {}
    for e in found:
        if e[1] not in names:
            names[e[1]] = [like(e[1], key), []]
        names[e[1]][1].append(e)
    gs = sorted(((w, n, es) for n, (w, es) in names.items() if w >= least), key=lambda g: (-g[0], g[1]))[:6]
    have, ips = summed(mine) or 0.0, set(v["ipd"] for v in mine if v.get("ipd"))
    for n in range(1, len(gs) + 1):
        for some in itertools.combinations(gs, n):
            es = [e for g in some for e in g[2]]
            ip = ips | set(e[2]["ipd"] for e in es if e[2].get("ipd"))
            if len(ip) > 1 or (n > 1 and not mine and min(g[0] for g in some) < 0.84 and not (ip and all(e[2].get("ipd") for e in es))):
                continue
            if any(eq(have + summed([e[2] for e in es]), a) for a in aim):
                return es
    return []


def eq(a, b):
    return a is not None and b is not None and abs(float(a) - float(b)) < 1


def summed(vs):
    return round(sum(float(v["amount"] or 0) for v in vs), 2) if vs else None


def span(r):
    """The days a case's tests can lie in: the stay, two days before to three after; for a case known from the statement alone, its own days, one either side."""
    if r["fromst"]:
        ds = ["%s-%s-%s" % (r["month"][:4], m, d) for d, m in re.findall(r"\b(\d{2})-(\d{2})\b", r["bill_dates"])]
        ds = [d for d in ds if ISO.match(d) and _day(d)]
        return (_day(min(ds), -1), _day(max(ds), 1)) if ds else ("", "")
    lo, hi = str(r["doa"] or r["dod"])[:10], str(r["dod"])[:10]
    if not ISO.match(lo):
        return "", ""
    if not ISO.match(hi) or hi < lo or hi > _day(lo, 60):                  # an Excel discharge date that cannot be right: two weeks from admission
        hi = _day(lo, 15)
    return _day(lo, -2), _day(hi, 3)


def evidence_of(c, rows, ans):
    """Fills each row's 'visits' (Labmate) and 'lines' (DTH's monthly statements), never one bill or line under two rows:
      Labmate:    lab_k2's join and the bills of its IPD; then DTH's bills of the same name in its days, with the others of that IPD; then names spelt nearly
                  so, only where the bills add up to the Excel's or the statement's figure and are of one IPD (pieced).
      statement:  the CREDIT lines of the same name in its days (its own kind first); then names spelt nearly so, only where they add up to the figure."""
    by = dict((r["id"], r) for r in rows)
    taken = set()
    has_bills = J.has(c, "bills")
    bill = lambda s, n: c.execute("SELECT srlno, cancelled, ipd_no FROM bills WHERE source=? AND refno=?", (s, n)).fetchone() if has_bills else None    # noqa: E731
    if J.has(c, "admission_bill"):
        for aid, kind, ref, d, amt, match in c.execute("SELECT admission_id, kind, ref, date, amount, match FROM admission_bill ORDER BY date, rowid").fetchall():
            if kind != "labmate" or not ref:                               # the statement's lines are read whole below
                continue
            taken.add(str(ref))
            if aid in by:
                b = bill(*str(ref).split(":", 1)) if ":" in str(ref) else None
                by[aid]["visits"].append({"date": (d or "")[:10], "amount": amt, "match": match or "", "lab_no": str(b[0] or "").strip() if b else "", "gone": bool(b and b[1]), "ipd": digits(b[2]) if b else ""})
    if has_bills:
        for r in rows:
            if r["ipd"] and r["fy"]:
                for x in LS.ipd_bills(c, ans, digits(r["ipd"]), r["fy"]):  # (source, refno, bill_date, srlno, name, net, company)
                    k = "%s:%s" % (x[0], x[1])
                    if k not in taken:
                        taken.add(k)
                        r["visits"].append({"date": str(x[2] or "")[:10], "amount": x[5], "match": "ipd", "lab_no": str(x[3] or "").strip(), "gone": False, "ipd": digits(r["ipd"])})
    days = {}                                                              # the day -> DTH's bills on it, not yet anybody's
    want = [r for r in rows if not live_of(r)]
    if has_bills and want:
        for s, n, d, srl, nm, net, ip in c.execute("SELECT source, refno, substr(bill_date,1,10), srlno, name, net, ipd_no FROM bills WHERE cancelled=0 AND (UPPER(COALESCE(company,'')) LIKE '%DTH%'"
                                                   " OR UPPER(COALESCE(company,'')) LIKE '%AYUSH%' OR UPPER(COALESCE(company,'')) LIKE '%TPA%' OR UPPER(COALESCE(company,'')) LIKE '%CASHLESS%') ORDER BY bill_date, refno"):
            k = "%s:%s" % (s, n)
            if k not in taken:
                days.setdefault(d, []).append([k, tight(nm), {"date": d, "amount": net, "match": "name", "lab_no": str(srl or "").strip(), "gone": False, "ipd": digits(ip)}])
    lines = {}
    if J.has(c, "stmt_lines"):
        for i, d, nm, sch, amt in c.execute("SELECT id, date, name, scheme, amount FROM stmt_lines WHERE sheet='CREDIT' AND amount IS NOT NULL AND COALESCE(name,'')<>'' ORDER BY date, id"):
            lines.setdefault(str(d or "")[:10], []).append([i, tight(nm), {"date": str(d or "")[:10], "amount": amt, "kind": sch or ""}])

    def inside(table, r, used):
        lo, hi = r["span"]
        out, d = [], lo
        while d and d <= hi:
            out += [e for e in table.get(d, ()) if e[0] not in used]
            d = _day(d, 1)
        return out
    used = set()
    for r in rows:                                                         # the same name
        if not r["fromst"]:
            xs = [e for e in inside(lines, r, used) if e[1] == r["key"]]
            own = [e for e in xs if e[2]["kind"] == r["scheme"]] or xs
            used.update(e[0] for e in own)
            r["lines"] = [e[2] for e in own]
    for r in sorted(want, key=lambda r: not r["fromst"]):                  # a case known by its very days before one whose stay only reaches them
        xs = [e for e in inside(days, r, taken) if e[1] == r["key"]]
        taken.update(e[0] for e in xs)
        r["visits"] += [e[2] for e in xs]
        ip = set(e[2]["ipd"] for e in xs if e[2]["ipd"])
        if len(ip) == 1:                                                   # the other bills of that IPD in its days, whatever name is on them
            xs = [e for e in inside(days, r, taken) if e[2]["ipd"] in ip]
            taken.update(e[0] for e in xs)
            r["visits"] += [e[2] for e in xs]
    for least in (0.84, 0.72):                                             # a name spelt nearly so, the same money to the rupee: the closest spellings first
        for r in rows:
            for table, seen, to in ((lines, used, "lines"), (days, taken, "visits")):
                if to == "lines" and r["fromst"]:
                    continue
                mine = live_of(r) if to == "visits" else r["lines"]
                aim = [a for a in (r["amount"], summed(r["lines"] if to == "visits" else live_of(r))) if a]
                if not aim or any(eq(summed(mine), a) for a in aim):
                    continue
                es = pieced(mine, [e for e in inside(table, r, seen)], r["key"], aim, least)
                if es:
                    seen.update(e[0] for e in es)
                    r[to] = mine + [e[2] for e in es]
    for r in rows:
        r["visits"].sort(key=lambda v: v["date"])


def live_of(r):
    return [v for v in r["visits"] if not v["gone"]]


def once(lines):
    """The statement's lines without one typed twice (the same day and amount)."""
    seen, out = set(), []
    for x in lines:
        k = (x["date"], x["amount"])
        if k not in seen:
            seen.add(k)
            out.append(x)
    return out


# ------------------------------------------------------------------------------------------------------------ the answers and where a row stands
FIELDS = ("same", "amount", "note", "slips", "tick", "dth", "ipd", "final", "kind", "final_note")


def said(ans, aid, f):
    r = ans.get(("register", str(aid), f))
    return str(r["value"] if r and r["value"] is not None else "").strip()


def num(v):
    try:
        return float(str(v).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def bad_ipd(ipd, doa):
    """No IPD in the Excel, or the year written in its place."""
    return not digits(ipd) or str(ipd).strip() == str(doa or "")[:4]


def load(c, ans=None, paid_too=False):
    """Every unpaid Ayushman / TPA case of the workbook -- discharged, or known from DTH's statement alone (August 2026 on: one line a patient a month) --
    with its records, what was said of it and its stage. paid_too: those marked paid on DTH payments as well."""
    ans = LS.answers(c) if ans is None else ans
    if not J.has(c, "admissions"):
        return []
    here = _paid_on_app(c)
    rows = []
    bdc = "bill_dates" if "bill_dates" in J.cols(c, "admissions") else "''"
    for aid, fy, sch, sno, month, nm, doa, dod, ipd, uh, amt, bd in c.execute(
            "SELECT id, fy, scheme, sno, month, name, doa, dod, ipd, uhid, amount, " + bdc + " FROM admissions WHERE source='excel'"
            " AND scheme IN ('ayushman','tpa') AND COALESCE(TRIM(paid_month),'')='' AND (COALESCE(dod,'')<>'' OR COALESCE(" + bdc + ",'')<>'')"
            " ORDER BY fy, scheme, CASE WHEN sno IS NULL THEN 1 ELSE 0 END, sno, id").fetchall():
        if not paid_too and here.get("x%d" % aid):
            continue
        t = digits(said(ans, aid, "ipd"))
        bad = bad_ipd(ipd, doa)
        r = {"id": aid, "fy": fy or "", "scheme": sch, "sno": sno, "month": str(month or "")[:7], "name": nm or "", "key": tight(nm), "doa": doa or "", "dod": dod or "",
             "bill_dates": str(bd or ""), "fromst": not dod, "xl_ipd": str(ipd or ""), "ipd": t if t and bad else "" if bad else str(ipd), "amount": float(amt or 0), "visits": [], "lines": []}
        r["span"] = span(r)
        rows.append(r)
    evidence_of(c, rows, ans)
    for r in rows:
        aid = str(r["id"])
        r["live"] = live_of(r)
        if not r["ipd"]:                                                   # Labmate's own IPD, where its bills are of one IPD
            ips = set(v["ipd"] for v in r["live"] if v["ipd"])
            r["ipd"] = ips.pop() if len(ips) == 1 else ""
        r["lab"], r["st"], r["once"] = summed(r["live"]), summed(r["lines"]), summed(once(r["lines"]))
        n = said(ans, aid, "slips")
        r.update(gap=r["lab"] is not None and not eq(r["lab"], r["amount"]), byname=any(v["match"] == "name" for v in r["live"]), reg=num(said(ans, aid, "amount")),
                 slips=int(n) if n.isdigit() else None, tick=said(ans, aid, "tick"), dth=said(ans, aid, "dth"), final=num(said(ans, aid, "final")), kind=said(ans, aid, "kind"),
                 note=said(ans, aid, "final_note"), who=ans.get(("register", aid, "final")) or ans.get(("register", aid, "dth")) or ans.get(("register", aid, "slips")) or {})
        r["stage"] = stage(r)
        r["use"] = use(r)
    return rows


def agree(r):
    """Two of the three records say the same amount: (the amount, which two); else None. For a case that came from the statement itself the Excel IS the statement."""
    xl = r["amount"]
    if eq(r["lab"], xl):
        return xl, "Labmate and the DTH statement" if r["fromst"] else "Excel and Labmate"
    if r["fromst"]:
        return None
    if eq(r["st"], xl) or eq(r["once"], xl):
        return xl, "Excel and the DTH statement"
    if r["lab"] is not None and not r["byname"] and (eq(r["st"], r["lab"]) or eq(r["once"], r["lab"])):     # against the Excel: only with the bills of its own IPD
        return r["lab"], "Labmate and the DTH statement"
    return None


def counted(r):
    """What the slips prove: 'lab' or 'st' when they are as many as its visits or its days (two bills of one day can come from one slip); else ''."""
    if r["slips"]:
        for k, vs in (("lab", r["live"]), ("st", once(r["lines"]))):
            if vs and r["slips"] in (len(vs), len(set(v["date"] for v in vs))):
                return k
    return ""


def stage(r):
    """auto   two records agree: nobody's work                   slip   no two agree: this patient's slips are to be looked for (NK)
    settled   the slips prove one of the records                 reg    no slip and no other record: DTH's register (DTH)
    boss      nothing proves it: the best figure is used and marked, for a look            closed   decided by him or Dr Bhawna"""
    if r["final"] is not None:
        return "closed"
    if agree(r):
        return "auto"
    if r["slips"] is None:
        return "slip"
    if counted(r):
        return "settled"
    return "reg" if not r["slips"] and not r["live"] and not r["lines"] and not r["fromst"] and not r["dth"] else "boss"


def use(r):
    """(the amount counted, the kind counted): decided; else two records; else what the slips prove; else, once looked for, Labmate's, the statement's, the Excel's."""
    if r["final"] is not None:
        return r["final"], r["kind"] if r["kind"] in SCHEMES else r["scheme"]
    kind = r["tick"] if r["slips"] and r["tick"] in SCHEMES else r["scheme"]
    a = agree(r)
    if a:
        return a[0], kind
    if r["slips"] is None:
        return r["amount"], kind
    k = counted(r)
    return (r["once"] if k == "st" else r["lab"] if r["lab"] is not None else r["once"] if r["once"] is not None else r["amount"]), kind


def why(r):
    """What the records of a marked row say, in words."""
    w = []
    n = len(r["live"])
    if r["slips"] is not None:
        w.append("%d slip%s found" % (r["slips"], "" if r["slips"] == 1 else "s"))
    w.append("%d visit%s in Labmate" % (n, "" if n == 1 else "s"))
    if not r["fromst"]:
        w.append("%d line%s in DTH's statement" % (len(r["lines"]), "" if len(r["lines"]) == 1 else "s"))
    if r["slips"] and r["tick"] == "none":
        w.append("no box is ticked on the slip")
    elif r["slips"] and r["tick"] and r["tick"] != r["scheme"]:
        w.append("the slip is ticked %s, the Excel says %s" % (SCHEMES[r["tick"]][1], SCHEMES[r["scheme"]][1]))
    if r["dth"]:
        w.append("the name is in DTH's register" if r["dth"] == "yes" else "the name is not in DTH's register")
    if r["reg"] is not None:
        w.append("the staff read %s in the register" % inr(r["reg"]))
    return w


def counts(rows):
    rows = [r for r in rows if not r.get("paid")]
    k = dict((s, sum(1 for r in rows if r["stage"] == s)) for s in ("auto", "slip", "settled", "reg", "boss", "closed"))
    k["left"] = k["slip"] + k["reg"]
    k["all"] = len(rows)
    return k


_KEEP = {}


def _mark(c):
    """What the list is made of, as one mark: while it stands the kept list is the list."""
    m = [c.execute("PRAGMA database_list").fetchall()[0][2]]
    for t, q in (("lab_answer", "MAX(id)"), ("stmt_lines", "COUNT(*), MAX(id)"), ("bills", "COUNT(*), MAX(asof), SUM(cancelled), SUM(net), SUM(LENGTH(COALESCE(ipd_no,'')))"),
                 ("admissions", "COUNT(*), MAX(id)"), ("admission_bill", "COUNT(*), SUM(amount)"), ("dthpay_line", "COUNT(*), MAX(id), COUNT(gone_at)")):
        m.append(tuple(c.execute("SELECT %s FROM %s" % (q, t)).fetchone()) if J.has(c, t) else None)
    return repr(m)


def kept(c):
    """load() with the cases paid on DTH payments, worked out once while nothing under it has changed. For reading only."""
    k = _mark(c)
    if _KEEP.get("k") != k:
        rows = load(c, paid_too=True)
        here = _paid_on_app(c)
        for r in rows:
            r["paid"] = bool(here.get("x%d" % r["id"]))
        _KEEP.update(k=k, rows=rows)
    return _KEEP["rows"]


def left_count(c):
    """For the links: how many rows still need the staff (None when it cannot be read)."""
    try:
        return counts(kept(c))["left"]
    except Exception:                                                      # noqa: BLE001
        return None


# ------------------------------------------------------------------------------------------------------------ the page
CSS = """
*{box-sizing:border-box}body{margin:0;font:16px/1.5 'Noto Sans Devanagari',system-ui,Segoe UI,Arial,sans-serif;color:#13302f;background:#f4f7f6}
.top{background:#0B5F5F;color:#fff;padding:12px 18px;display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center}.top h1{font-size:21px;margin:0}.top .sp{flex:1}
.pill{background:#fff;color:#0B5F5F;border-radius:999px;padding:2px 12px;font-weight:700}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:10px 18px;background:#fff;border-bottom:1px solid #d5e2e0}
.bar a,.b{display:inline-flex;align-items:center;min-height:44px;border:1px solid #9db8b4;background:#fff;color:#13302f;border-radius:8px;padding:6px 14px;text-decoration:none;font:inherit;cursor:pointer}
.bar a.on,.b.t{background:#0B5F5F;color:#fff;border-color:#0B5F5F;font-weight:700}.b.on,.b.g{background:#1a7a42;color:#fff;border-color:#1a7a42;font-weight:700}
.how{margin:14px 18px 0;background:#e9f2f0;border-radius:12px;padding:12px 16px}.how b{font-weight:700}
.list{padding:14px 18px 40px;display:flex;flex-direction:column;gap:12px;max-width:1180px}
.cd{background:#fff;border:1px solid #d5e2e0;border-radius:12px;padding:14px 16px}.hd{display:flex;flex-wrap:wrap;gap:4px 18px;align-items:baseline}.nm{font-size:18px;font-weight:700}
.sm{font-size:14px;color:#46605d}.st{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px;margin-top:10px}.st>div{background:#f4f8f7;border-radius:10px;padding:10px 12px}
.rw{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:8px}input{font:inherit;min-height:44px;padding:6px 10px;border:1px solid #7f9b97;border-radius:8px;width:110px}
.ok{color:#17683a;font-weight:700}.go{color:#8a4a00;font-weight:700}.err{color:#a32020;font-weight:700}
.am{display:flex;flex-wrap:wrap;gap:6px 26px;margin-top:8px}.am span{display:block;font-size:13px;color:#46605d}.am b{font-size:18px}
table{border-collapse:collapse;width:100%;background:#fff}th,td{text-align:left;padding:7px 8px;border-bottom:1px solid #dfe8e6;vertical-align:top;font-size:15px}th{font-size:13px;color:#46605d}.r{text-align:right;white-space:nowrap}.w{overflow-x:auto}
:focus-visible{outline:3px solid #e39a2d;outline-offset:1px}
@media print{.bar,.b,.how .np,.np{display:none!important}.top{background:#fff;color:#000}body{background:#fff;font-size:13px}.cd{break-inside:avoid;border-color:#888}}
"""

JS = """
function post(o,b){var t=b.closest('[data-row]')||b.parentNode,e=t.querySelector('.err');if(e)e.textContent='';b.disabled=true;
fetch('%BASE%/do',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)})
.then(function(r){return r.json()}).then(function(j){b.disabled=false;if(!j.ok){if(e)e.textContent=j.error||'?';return}
if(j.reload){location.reload();return}t.innerHTML=j.html;var n=document.getElementById('nleft');if(n)n.textContent=j.left})
.catch(function(){b.disabled=false;if(e)e.textContent='%NET%'})}
function tick(b){[].forEach.call(b.parentNode.querySelectorAll('.tk'),function(x){x.classList.remove('on');x.setAttribute('aria-pressed','false')});b.classList.add('on');b.setAttribute('aria-pressed','true')}
function slips(k,b){var t=b.closest('[data-row]'),o=t.querySelector('.tk.on');post({a:'slips',key:k,n:t.querySelector('.n').value,tick:o?o.getAttribute('data-v'):''},b)}
function dth(k,v,b){var i=b.closest('[data-row]').querySelector('.ip');post({a:'dth',key:k,v:v,ipd:i?i.value:''},b)}
function dec(k,v,b){var t=b.closest('[data-row]'),q=t.querySelector('.kd'),n=t.querySelector('.fn');post({a:'decide',key:k,v:v,amount:v==='other'?t.querySelector('.am2').value:'',kind:q&&q.checked?q.value:'',note:n?n.value:''},b)}
"""


def _T(en):
    return (lambda h, e: e) if en else (lambda h, e: h)


def who_word(login):
    return LS.who_name(login) if login else ""


def month_of(r):
    return r["month"] if r["fromst"] else str(r["doa"] or r["dod"])[:7]


def mon_word(m):
    return "%s %s" % (MON[int(m[5:7]) - 1], m[:4]) if re.match(r"^\d{4}-(0[1-9]|1[0-2])$", m or "") else DASH


def head(r, en):
    T = _T(en)
    lo, hi = (_day(r["span"][0], 1), _day(r["span"][1], -1)) if r["fromst"] and r["span"][0] else ("", "")
    when = "%s %s%s" % (T("जाँच", "Tests"), dmy(lo), " → " + dmy(hi) if hi != lo else "") if r["fromst"] else "%s %s → %s %s" % (T("भर्ती", "Admitted"), dmy(r["doa"]), T("डिस्चार्ज", "discharged"), dmy(r["dod"]))
    return "<div class=hd><span class=nm>%s</span><span>IPD <b>%s</b></span><span>%s</span><span class=sm>%s %s, S.No %s</span></div>" % (
        esc(r["name"] or DASH), esc(r["ipd"]) if r["ipd"] else T("पता नहीं", "not known"), when, SCHEMES[r["scheme"]][1 if en else 0], esc(r["fy"]), esc(r["sno"] if r["sno"] is not None else DASH))


def slip_card(r, en):
    """At NK: count, tick, save. No amount, no count of ours is shown."""
    T, k = _T(en), esc(json.dumps(str(r["id"])))
    m, m2 = month_of(r), "" if r["fromst"] else str(r["dod"])[:7]
    more = "<div class=sm>%s</div>" % (T("वहाँ न मिलें तो %s का बंडल भी देखिए", "Not there? Look in the %s bundle too") % mon_word(m2)) if ISO.match(str(r["dod"])) and m < m2 <= _day(str(r["doa"] or r["dod"]), 92)[:7] else ""
    tk = "".join("<button type=button class='b tk%s' data-v='%s' aria-pressed='%s' onclick='tick(this)'>%s</button>" % (" on" if r["tick"] == v else "", v, "true" if r["tick"] == v else "false", w)
                 for v, w in (("ayushman", T("आयुष्मान", "Ayushman")), ("tpa", "TPA"), ("none", T("टिक नहीं", "No tick"))))
    return "%s<div class=st><div>1. %s<div class=rw><label>%s <input class=n inputmode=numeric value='%s'></label></div>%s</div><div>2. %s<div class=rw>%s</div></div></div><div class=rw><button class='b t' onclick='slips(%s,this)'>%s</button><span class=sm>%s</span><span class=err role=alert></span></div>" % (
        head(r, en), T("इस मरीज़ की पर्चियाँ निकालिए (%s), कितनी हैं", "Find this patient's slips (%s): how many") % ("IPD <b>%s</b>" % esc(r["ipd"]) if r["ipd"] else T("<b>नाम</b> से", "by the <b>name</b>")),
        T("कितनी", "How many"), "" if r["slips"] is None else r["slips"], more, T("पर्ची पर किस पर टिक लगा है", "Which box is ticked on the slip"), tk, k, T("सेव", "Save"), T("एक भी न मिले तो 0 लिखिए", "None found: write 0"))


def reg_card(r, en):
    """At DTH: is the name in the register on these days; for a row without an IPD, the IPD written there."""
    T, k = _T(en), esc(json.dumps(str(r["id"])))
    q = T("DTH रजिस्टर में <b>%s से %s</b> तक यह नाम देखिए", "Look for this name in DTH's register, <b>%s to %s</b>") % (dmy(r["doa"] or r["dod"]), dmy(r["dod"]) if str(r["dod"]) >= str(r["doa"]) else dmy(_day(r["doa"], 15)))
    if not r["ipd"]:
        b = "<label>%s <input class=ip inputmode=numeric></label><button class='b t' onclick=\"dth(%s,'yes',this)\">%s</button>" % (T("वहाँ लिखा IPD", "The IPD written there"), k, T("सेव", "Save"))
    else:
        b = "<button class='b g' onclick=\"dth(%s,'yes',this)\">%s</button>" % (k, T("नाम है", "It is there"))
    return "%s<div class=st><div>%s<div class=rw>%s<button class=b onclick=\"dth(%s,'no',this)\">%s</button></div></div></div><span class=err role=alert></span>" % (head(r, en), q, b, k, T("नाम नहीं है", "It is not there"))


def after(r, en):
    """What the one who saved reads."""
    T = _T(en)
    s = r["stage"]
    w = {"closed": ("ok", T("✓ फ़ैसला हो गया", "✓ Decided")), "slip": ("go", T("सेव हो गया → अब NK में पर्चियाँ गिननी हैं", "Saved → now the slips at NK")),
         "reg": ("go", T("सेव हो गया → अब DTH रजिस्टर में देखना है", "Saved → now DTH's register")), "settled": ("ok", T("✓ सेव हो गया, लाइन पक्की", "✓ Saved: settled"))}.get(s, ("ok", T("✓ सेव हो गया", "✓ Saved")))
    return "%s<div class=rw><span class=%s>%s</span></div>" % (head(r, en), w[0], w[1])


def evidence(r):
    v = "; ".join("%s%s %s%s" % (dmy(x["date"]), (" Lab No. %s" % esc(x["lab_no"])) if x["lab_no"] else "", inr(x["amount"]), " (by name)" if x["match"] == "name" else "") for x in r["live"])
    return v or "none found"


def boss_card(r):
    k = esc(json.dumps(str(r["id"])))
    xl, u = r["amount"], r["use"][0]
    btn = lambda v, t, on: "<button class='b%s' onclick=\"dec(%s,'%s',this)\">%s</button>" % (" g" if on else "", k, v, t)     # noqa: E731
    out = btn("lab", "Labmate %s" % inr(r["lab"]), eq(u, r["lab"])) if r["lab"] is not None else ""
    out += btn("st", "DTH statement %s" % inr(r["once"]), eq(u, r["once"]) and not eq(u, r["lab"])) if r["once"] is not None else ""
    out += btn("xl", "%s %s" % ("DTH statement" if r["fromst"] else "Excel", inr(xl)), eq(u, xl) and not eq(u, r["lab"]) and not eq(u, r["once"])) + btn("zero", "No test, ₹0", False)
    out += "<label>Other ₹ <input class=am2 inputmode=decimal></label>" + btn("other", "Save", False)
    kd = "<label class=rw><input type=checkbox class=kd value='%s' checked style='width:22px;min-height:22px'> Count it as %s, as ticked on the slip</label>" % (r["tick"], SCHEMES[r["tick"]][1]) if r["tick"] in SCHEMES and r["slips"] and r["tick"] != r["scheme"] else ""
    s, w = r["who"], "; ".join(why(r))
    return "%s<div class=am><div><span>%s</span><b>%s</b></div><div><span>Labmate</span><b>%s</b></div>%s<div><span>Figure used</span><b>%s</b></div></div><div class=sm>Lab visits: %s</div><div class=rw><span class=go>%s</span></div>%s<div class=rw>%s</div><div class=rw><label>Note <input class=fn maxlength=%d style='width:260px'></label><span class=sm>%s</span></div><span class=err role=alert></span>" % (
        head(r, True), "DTH statement" if r["fromst"] else "Excel", inr(xl), inr(r["lab"]) if r["lab"] is not None else "none", "" if r["fromst"] else "<div><span>DTH statement</span><b>%s</b></div>" % (inr(r["st"]) if r["st"] is not None else "none"), inr(u), evidence(r),
        esc(w[:1].upper() + w[1:]), kd, out, NOTE_MAX, "%s, %s" % (esc(who_word(s.get("who"))), esc(str(s.get("at") or "")[:16])) if s else "")


def table(rows, en, last):
    return "<div class=w><table><thead><tr><th>Year</th><th>S.No</th><th>Patient</th><th>IPD</th><th>Admitted → discharged</th><th class=r>Excel</th><th class=r>Labmate</th><th class=r>DTH statement</th><th>%s</th></tr></thead><tbody>%s</tbody></table></div>" % (last[0], "".join(
        "<tr data-row=%d><td>%s</td><td>%s %s</td><td>%s</td><td>%s</td><td>%s → %s</td><td class=r>%s</td><td class=r>%s</td><td class=r>%s</td><td>%s</td></tr>" % (r["id"], esc(r["fy"]), SCHEMES[r["scheme"]][1], esc(r["sno"] if r["sno"] is not None else DASH), esc(r["name"]), esc(r["ipd"] or DASH),
                                                                                                                                         dmy(r["doa"] or (_day(r["span"][0], 1) if r["fromst"] else "")), dmy(r["dod"]), DASH if r["fromst"] else inr(r["amount"]), inr(r["lab"]) if r["lab"] is not None else DASH, inr(r["amount"]) if r["fromst"] else inr(r["st"]) if r["st"] is not None else DASH, last[1](r)) for r in rows))


def how(r):
    """Why a settled row stands, and the figure where it is not the Excel's."""
    a = agree(r)
    w = "%s agree" % a[1] if a else "%d slip%s counted" % (r["slips"], "" if r["slips"] == 1 else "s")
    u, k = r["use"]
    return esc(w) + ("<div class=sm><b>%s used</b></div>" % inr(u) if not eq(u, r["amount"]) else "") + ("<div class=sm>as %s, by the slip</div>" % SCHEMES[k][1] if k != r["scheme"] else "")


def decided(r):
    return "<b>%s</b>%s%s<div class=sm>%s, %s</div><button class=b onclick='post({a:\"reopen\",key:\"%d\"},this)'>Open again</button><span class=err role=alert></span>" % (
        inr(r["final"]), " as %s" % SCHEMES[r["kind"]][1] if r["kind"] in SCHEMES and r["kind"] != r["scheme"] else "", " · " + esc(r["note"]) if r["note"] else "", esc(who_word(r["who"].get("who"))), esc(str(r["who"].get("at") or "")[:16]), r["id"])


def page(c, u):
    en, bs = eng(u), boss(u)
    T = _T(en)
    rows = load(c)
    n = counts(rows)
    views = ([("ok", "Settled", n["auto"] + n["settled"]), ("boss", "Marked, for a look", n["boss"])] if bs else []) + [("slip", T("NK में: पर्चियाँ", "At NK: slips"), n["slip"]), ("reg", T("DTH में: रजिस्टर", "At DTH: register"), n["reg"])]
    views += [("closed", "Decided", n["closed"])] if bs else [("mine", T("गिने हुए", "Counted"), sum(1 for r in rows if r["slips"] is not None and r["stage"] != "closed"))]
    v = (request.args.get("v") or "").strip()
    if v not in [x[0] for x in views]:
        v = "ok" if bs else "slip" if n["slip"] or not n["reg"] else "reg"
    m = (request.args.get("m") or "").strip()[:7]
    q = lambda a, b="": BASE + "?v=" + a + (("&amp;m=" + esc(b)) if b else "")                                                # noqa: E731
    tabs = "<div class=bar>%s<span style='flex:1'></span><button class=b onclick='window.print()'>%s</button></div>" % ("".join("<a class='%s' href='%s'>%s · %d</a>" % ("on" if v == a else "", q(a), w, k) for a, w, k in views), T("प्रिंट", "Print"))
    body = ""
    if v in ("slip", "reg", "mine"):
        xs = [r for r in rows if (r["stage"] == v if v != "mine" else r["slips"] is not None and r["stage"] != "closed")]
        if v != "mine":
            ms = sorted(set(month_of(r) for r in xs))
            if m not in ms:
                m = ms[0] if ms else ""
            tabs += "<div class=bar><span class=sm>%s</span>%s</div>" % (T("महीना", "Month"), "".join("<a class='%s' href='%s'>%s · %d</a>" % ("on" if x == m else "", q(v, x), mon_word(x), sum(1 for r in xs if month_of(r) == x)) for x in ms)) if ms else ""
            xs = [r for r in xs if month_of(r) == m]
        if xs and v == "slip":
            body = "<div class=how>%s</div>" % T("<b>सिर्फ़ नीचे लिखे नामों की पर्चियाँ ढूँढिए (%s)।</b> बाकी पर्चियाँ देखनी नहीं हैं। हर नाम पर: पर्चियाँ गिनिए, टिक देखिए, सेव दबाइए। पर्चियाँ वापस वहीं रखिए।", "<b>Find only the slips of the names below (%s).</b> No other slip is needed. For each name: count the slips, see the tick, save. Put them back.") % mon_word(m)
        elif xs and v == "reg":
            body = "<div class=how>%s</div>" % T("<b>DTH का %s का रजिस्टर खोलिए।</b> हर नाम पर बताइए: नाम है या नहीं।", "<b>Open DTH's register of %s.</b> For each name: is it there or not.") % mon_word(m)
        elif xs:
            body = "<div class=how>%s</div>" % T("गिनती ग़लत लिख दी हो तो यहाँ बदलकर सेव कीजिए।", "A wrong count is changed and saved here.")
        f = reg_card if v == "reg" else slip_card
        body += "<div class=list>%s</div>" % ("".join("<div class=cd data-row=%d>%s</div>" % (r["id"], f(r, en)) for r in xs) or "<div class=cd>%s</div>" % T("यहाँ सब हो गया।", "Nothing is left here."))
    elif v == "boss":
        xs = [r for r in rows if r["stage"] == "boss"]
        body = ("<div class=how>Nothing needs doing here. The figure used is shown in green; tap another only if you know better.</div>" if xs else "") + "<div class=list>%s</div>" % ("".join("<div class=cd data-row=%d>%s</div>" % (r["id"], boss_card(r)) for r in xs) or "<div class=cd>None. A case comes here when the staff have looked and still nothing proves a figure.</div>")
    elif v == "closed":
        xs = [r for r in rows if r["stage"] == "closed"]
        body = "<div class=list>%s</div>" % (table(xs, en, ("Decided", decided)) if xs else "<div class=cd>None yet.</div>")
    else:
        xs = [r for r in rows if r["stage"] in ("auto", "settled")]
        xs.sort(key=lambda r: eq(r["use"][0], r["amount"]))                # those whose figure is not the Excel's first
        ch = [r for r in xs if not eq(r["use"][0], r["amount"])]
        body = "<div class=how><b>%d cases settled.</b> %s</div>" % (len(xs), ("In %d the figure used is not the Excel's (first below): %s in place of %s." % (len(ch), inr(sum(r["use"][0] for r in ch)), inr(sum(r["amount"] for r in ch)))) if ch else "In all of them the Excel's figure stands.")
        body += "<div class=list>%s</div>" % (table(xs, en, ("How", how)) if xs else "<div class=cd>None yet.</div>")
    top = "<div class=top><h1>%s</h1><span class=pill><span id=nleft>%d</span> %s</span><span class=sp></span><span>%s</span></div>" % (T("पुराने केस: पर्ची मिलान", "DTH backlog"), n["left"], T("बाकी", "with the staff"), esc(who_word(u)))
    js = JS.replace("%BASE%", BASE).replace("%NET%", T("नेटवर्क नहीं, फिर दबाइए", "No network, tap again"))
    h = ("<!doctype html><html lang='%s'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>%s — NK Pathology</title>"
         "<link rel='stylesheet' href='%s'><style>%s</style></head><body>%s%s%s<script>%s</script></body></html>") % (
        "en" if en else "hi", T("पर्ची मिलान", "DTH backlog"), LS.DEVA, CSS, top, tabs, body, js)
    return Response(h, mimetype="text/html", headers={"Cache-Control": "no-store"})


# ------------------------------------------------------------------------------------------------------------ the taps
def _bad(msg, code=400):
    return jsonify({"ok": False, "error": msg}), code


def do():
    u = LS.user()
    if not may(u):
        return _bad("अनुमति नहीं", 403)
    if not request.is_json:
        return _bad("JSON only", 415)
    en = eng(u)
    T = _T(en)
    j = request.get_json(silent=True) or {}
    a, key = str(j.get("a") or ""), str(j.get("key") or "").strip()[:12]
    if not key.isdigit() or a not in ("slips", "dth", "decide", "reopen"):
        return _bad("?")
    if a in ("decide", "reopen") and not boss(u):
        return _bad(T("अनुमति नहीं", "Not allowed"), 403)
    try:
        c = LS.con_rw()
    except Exception:                                                      # noqa: BLE001
        return _bad(T("लैब का डेटा अभी नहीं मिला", "The lab's data could not be read"), 503)
    try:
        ans = LS.answers(c)

        def put(k, f, v):
            old = ans.get(("register", k, f))
            LS.answer(c, "register", k, f, v, u, "sheet", old=old["value"] if old else None)
        r = next((x for x in load(c, ans) if str(x["id"]) == key), None)
        if not r:                                                          # only a row of the backlog: unpaid, discharged, not paid on DTH payments
            return _bad(T("यह लाइन लिस्ट में नहीं है", "This row is not on the list"), 404)
        if a in ("slips", "dth") and r["stage"] in ("closed", "auto"):
            return _bad(T("इस लाइन का फ़ैसला हो चुका है", "This row is already settled"), 409)
        if a == "slips":
            n, tick = str(j.get("n") if j.get("n") is not None else "").strip(), str(j.get("tick") or "")
            if not re.match(r"^\d{1,2}$", n):
                return _bad(T("कितनी पर्चियाँ, संख्या लिखिए", "Write how many slips"))
            if int(n) and tick not in ("ayushman", "tpa", "none"):
                return _bad(T("टिक किस पर है, बटन दबाइए", "Tap which box is ticked"))
            put(key, "slips", str(int(n)))
            put(key, "tick", tick if int(n) else "")
        elif a == "dth":
            v, ip = str(j.get("v") or ""), digits(j.get("ipd"))
            if v not in ("yes", "no"):
                return _bad("?")
            if v == "yes" and not r["ipd"] and ip:
                if len(ip) > 7:
                    return _bad(T("रजिस्टर में लिखा IPD लिखिए", "Write the IPD from the register"))
                put(key, "ipd", ip)
            put(key, "dth", v)
        elif a == "decide":
            v = str(j.get("v") or "")
            if r["stage"] != "boss":
                return _bad("This row is not on the marked list", 409)
            if v == "other":
                if not str(j.get("amount") or "").strip():
                    return _bad("Write the amount")
                try:
                    amt = J.money(j.get("amount"))
                except ValueError:
                    return _bad("Write the amount")
            elif v == "lab" and r["lab"] is not None:
                amt = r["lab"]
            elif v == "st" and r["once"] is not None:
                amt = r["once"]
            elif v in ("xl", "zero"):
                amt = float(r["amount"] or 0) if v == "xl" else 0.0
            else:
                return _bad("?")
            kind = str(j.get("kind") or "")
            put(key, "kind", kind if kind in SCHEMES and kind == r["tick"] else "")
            put(key, "final_note", re.sub(r"\s+", " ", str(j.get("note") or "")).strip()[:NOTE_MAX])
            put(key, "final", "%.2f" % amt)
        else:
            if r["stage"] != "closed":
                return _bad("This row is not decided", 409)
            put(key, "final", "")
        c.commit()
        rows = load(c)
        if a == "reopen":
            return jsonify({"ok": True, "reload": True})
        r = next(x for x in rows if str(x["id"]) == key)
        return jsonify({"ok": True, "html": after(r, en), "stage": r["stage"], "left": counts(rows)["left"]})
    finally:
        c.close()


# ------------------------------------------------------------------------------------------------------------ a decision reaches the other pages
def fixes(c):
    """{workbook row: (amount or None, kind or '', IPD or '', from the statement alone)}: the figure used where it is not the workbook's, and an IPD the workbook lacks."""
    out = {}
    for r in kept(c):
        a, k = r["use"]
        f = (a if not eq(a, r["amount"]) or r["final"] is not None else None, k if k != r["scheme"] else "", digits(r["ipd"]) if r["ipd"] and bad_ipd(r["xl_ipd"], r["doa"]) else "", r["fromst"])
        if f[0] is not None or f[1] or f[2]:
            out[r["id"]] = f
    return out


def _w_cases(fn):
    def cases(c, *a, **k):
        xs = fn(c, *a, **k)
        try:
            fx = fixes(c)
            mine = {}
            for r in xs if fx else ():
                f = fx.get(int(r["key"][1:])) if r["key"][0] == "x" else None
                if f:
                    r["ours"] = f[0] if f[0] is not None else r["ours"]
                    r["scheme"] = f[1] or r["scheme"]
                    r["ipd"] = f[2] if f[2] and bad_ipd(r["ipd"], r["doa"]) else r["ipd"]
                    r["dropped"] = f[0] == 0
                    if f[3] and f[2]:
                        mine.setdefault((f[2], r["fy"]), []).append(r)
            if mine:                                                       # the discharge marked on the app and the statement's line are one case
                import lab_dthpay as P                                     # noqa: PLC0415
                paid, off = P.paid(c), set()
                for r in xs:
                    e = mine.get((digits(r["ipd"]), r["fy"])) if r["key"][0] == "i" else None
                    if not e:
                        continue
                    if any(x["key"] in paid for x in e) and r["key"] not in paid:
                        off.add(r["key"])
                    elif r["key"] in paid or float(r["ours"] or 0) >= sum(float(x["ours"] or 0) for x in e) - 1:
                        off.update(x["key"] for x in e)                    # the whole stay by its IPD, with its dates
                    else:                                                  # the statement holds more than Labmate's IPD does
                        off.add(r["key"])
                        for x in e:
                            for q in ("doa", "dod", "uhid"):
                                x[q] = x[q] or r[q]
                xs = [r for r in xs if r["key"] not in off]
        except Exception as ex:                                            # noqa: BLE001 -- the list as the workbook has it, and said in the log
            print("lab_register: the figures were not applied to DTH's cases: %r" % ex, file=sys.stderr)
        return xs
    return cases


def _w_left(fn):
    return lambda c: [r for r in fn(c) if not r.get("dropped")]


def _w_con(fn):
    """The discharge register's read-only connection: `admissions` with the decisions laid over it, for this connection alone."""
    def lab_con(*a, **k):
        c = fn(*a, **k)
        try:
            fx = fixes(c)
            if fx and J.has(c, "admissions"):
                c.execute("PRAGMA query_only=0")                           # the file stays mode=ro: only this connection's own temp tables
                c.execute("CREATE TEMP TABLE reg_fix (id INTEGER PRIMARY KEY, amount REAL, scheme TEXT, ipd TEXT)")
                doa = dict(c.execute("SELECT id, doa FROM main.admissions").fetchall())
                ipd = dict(c.execute("SELECT id, ipd FROM main.admissions").fetchall())
                c.executemany("INSERT INTO reg_fix VALUES (?,?,?,?)", [(i, f[0], f[1] or None, f[2] if f[2] and bad_ipd(ipd.get(i), doa.get(i)) else None) for i, f in fx.items()])
                cs = ", ".join("COALESCE(f.%s, a.%s) AS %s" % (x, x, x) if x in ("amount", "scheme", "ipd") else "a.%s" % x for x in [q[1] for q in c.execute("PRAGMA main.table_info(admissions)")])
                c.execute("CREATE TEMP VIEW admissions AS SELECT %s FROM main.admissions a LEFT JOIN reg_fix f ON f.id=a.id" % cs)
                c.commit()
        except Exception as ex:                                            # noqa: BLE001
            print("lab_register: the decisions were not applied to the discharge register: %r" % ex, file=sys.stderr)
        finally:
            c.execute("PRAGMA query_only=1")
        return c
    return lab_con


# ------------------------------------------------------------------------------------------------------------ the links elsewhere, and the year
def dm_year(iso, _old=None):
    """The morning list's short day ('14 Dec'), with the year when it is not this year ('3 Oct 2025')."""
    f = _old or _DM_OLD
    s = f(iso)
    d = str(iso or "")
    if ISO.match(d) and d[:4] != LS.today()[:4] and s != LS.DASH:
        s = "%s %s" % (s, d[:4])
    return s


_DM_OLD = getattr(LS.dm, "_orig", LS.dm)                                  # never this file's own, on a second import


def _link_hi(c):
    n = left_count(c)
    return ("<section><a class='big' href='%s' style='display:block;text-align:center'>पुराने केस: पर्ची मिलान%s ›</a></section>" % (
        BASE, (" · %d बाकी" % n) if n else ""))


def _w_subah(fn):
    def w(*a, **k):
        r = fn(*a, **k)
        try:
            if request.args.get("batch") or getattr(r, "status_code", 0) != 200 or not may(LS.user()):
                return r
            h = r.get_data(as_text=True)
            mark = "<div class='bd'>"                                      # the top of the list (lab_journey_web takes the old 'sample came' button away)
            if mark in h:
                c = J.con()
                try:
                    h = h.replace(mark, mark + _link_hi(c), 1)
                finally:
                    c.close()
                r.set_data(h)
        except Exception:                                                  # noqa: BLE001 -- the morning list as it was
            pass
        return r
    w.__name__ = fn.__name__
    return w


def _wrap(state):
    vf = state.app.view_functions
    for ep, fn in list(vf.items()):
        if ep.rsplit(".", 1)[-1] == "s1198_subah" and not getattr(fn, "_s1531", False):
            vf[ep] = _w_subah(fn)
            vf[ep]._s1531 = True


def _tabs(active, n_rep=None, _old=None):
    """Reception's lab tabs: + the register sheet for a login that has it."""
    h = (_old or _TABS_OLD)(active, n_rep)
    try:
        if may(LS.user()):
            i = h.rfind("</div>")
            if i >= 0:
                h = h[:i] + "<a class='' href='%s'>DTH backlog</a>" % BASE + h[i:]
    except RuntimeError:
        pass
    return h


_TABS_OLD = None


def _ltabs(active, n_pend=None, n_rep=None, _old=None):
    """The lab staff's tabs (morning list, pending, reports, discharge): + the register sheet."""
    h = (_old or _LTABS_OLD)(active, n_pend, n_rep)
    try:
        if may(LS.user()):
            i = h.rfind("</div>")
            if i >= 0:
                h = h[:i] + "<a class='' href='%s'>पुराने केस</a>" % BASE + h[i:]
    except RuntimeError:
        pass
    return h


_LTABS_OLD = None


def frame(fn):
    def w():
        u = LS.user()
        if not may(u):
            import lab_tools as LT                                         # noqa: PLC0415
            return LT.closed("पुराने केस: पर्ची मिलान")
        try:
            c = J.con()
        except Exception as ex:                                            # noqa: BLE001
            return W.broken("DTH backlog", ex)
        try:
            return fn(c, u)
        finally:
            c.close()
    w.__name__ = "r" + fn.__name__
    return w


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, after lab_dthpay (S1521)."""
    global _TABS_OLD, _LTABS_OLD
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    if not getattr(LS.dm, "_s1531", False):
        dm_year._orig, dm_year._s1531 = LS.dm, True
        LS.dm = dm_year
    if not getattr(W.rec_tabs, "_s1531", False):
        _TABS_OLD = W.rec_tabs
        _tabs._s1531 = True
        W.rec_tabs = _tabs
    if not getattr(W.lab_tabs, "_s1531", False):
        _LTABS_OLD = W.lab_tabs
        _ltabs._s1531 = True
        W.lab_tabs = _ltabs
    import lab_discharge as LD                                             # noqa: PLC0415
    import lab_dthpay as P                                                 # noqa: PLC0415
    if not getattr(P.cases, "_s1534", False):                              # S1534: what was decided reaches the receivable, DTH payments, the discharge register
        P.cases, P.left, LD.lab_con = _w_cases(P.cases), _w_left(P.left), _w_con(LD.lab_con)
        P.cases._s1534 = True
    import lab_owner as O                                                  # noqa: PLC0415
    btn = '<a class=bt href="/finance/lab/dthpay">DTH payments</a>'
    if btn in O.BODY and BASE not in O.BODY:
        O.BODY = O.BODY.replace(btn, btn + '<a class=bt href="%s">DTH backlog</a>' % BASE, 1)          # his page, the DTH box
    try:
        import lab_bhawna_more as BM                                       # noqa: PLC0415
        if not getattr(BM.dtabs, "_s1531", False):
            old_tabs = BM.dtabs
            BM.dtabs = lambda on, it: old_tabs(on, it) + "<a class='kbt' href='%s'>DTH backlog</a>" % BASE                 # Dr Bhawna's DTH pages
            BM.dtabs._s1531 = True
    except Exception:                                                      # noqa: BLE001
        pass
    bp.add_url_rule(BASE, "s1531_page", frame(page))
    bp.add_url_rule(BASE + "/do", "s1531_do", do, methods=["POST"])
    bp.record(_wrap)
    return bp
