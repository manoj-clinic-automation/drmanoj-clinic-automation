#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_register.py -- S1531 + S1532 + S1534 + S1542 + S1544 + S1545 + S1547_LAB_BACKLOG_OTHER_NAMES (NK Pathology, session 753, 22-Dec-2026). NK PATHOLOGY'S FILE.

HIS WORDS (22-Dec): 09:17 the DTH monthly statements first, Labmate the cross-check; 09:46 "optimise an accurate flow as per staff limitations"; 13:44 "let me correct
the IPD number and the figures from the slip ... list all of those, so that we simply tick them and edit the figures from the slips. The hospital slip is the main
data to bank upon"; 13:51 BUILD, on the drawing shown in the chat.

THE BACKLOG = every unpaid Ayushman / TPA case of the discharge workbook (lab_k2's admissions, loaded once, never written): the discharged ones, and from
August 2026 the cases known from DTH's statements alone (one line a patient a month, no IPD or dates).
  THREE RECORDS of each: the Excel, Labmate, DTH's monthly statements (stmt_lines). TWO THAT AGREE settle it, with nobody's work.
  THE OTHERS are done from the hospital's slips, one card a case: the name, the IPD and the kind as on the slip; every test we hold for the patient, the whole stay
    (Labmate's by the IPD and by the name; the statement's lines Labmate has not), each with a tick and its amount; a slip we do not hold is added with its date and
    amount. The total of the ticked ones is the case's figure: final, whatever the records say. It can be opened and changed again; what stood before is kept.
  A test counted in one saved case is taken out of every other and cannot be saved twice.
  ONE IPD, TWO PATIENTS in Labmate (S1547): the test that has a clearly different name is shown, marked, not ticked and not counted (stranger, r['odd']).
  NO SLIP FOUND: Labmate's figure is used (else the statement's, else the Excel's) and the case is marked; with no record at all, DTH's register is asked first.
  ANY CASE, a settled one too, is found by its name or IPD and corrected the same way.
  An IPD the slip has otherwise than Labmate goes to the lab's list (lab_correct.differ reads for_labmate).

  GET  /finance/lab/register        the page (staff: Hindi; him and Dr Bhawna: English); ?q= a name or an IPD, ?id= one case
  POST /finance/lab/register/do     {a: case | look | none | dth | reopen} (JSON only)

THE ANSWERS are lab_answer rows of kind 'register', key = the workbook row's id: name2, ipd2, kind, items (JSON), final (the total; '' = opened again), slips (0 = none
found), dth; the earlier fields (same, amount, note, slips, tick, ipd, final_note) are read as before. Rows are only added, so every earlier figure stays on record.
THE FIGURE USED REACHES the receivable and the DTH payments (lab_dthpay.cases / left, wrapped at mount) and the discharge register and its Excel download
(lab_discharge.lab_con: a TEMP view over admissions on that read-only connection). The admissions table itself is never written. A discharge marked on the app
whose IPD is that of a case from the statement is the same case: it is counted once.
WHO: him, Dr Bhawna (lab.desk.logins), reception and the lab / DTH staff (lab.staff.logins); the setting lab.register.logins names others ('-' = him
alone). A case he or Dr Bhawna saved is changed by the two of them only.
S1572_LAB_PAID_NOT_CASE (NK Pathology, session 761, 23-Dec-2026; his 19:41: "one patient is admitted in Ayushman, but his investigations are as a paid one ... it is
a paid sample then"): every Labmate line on a card says how Labmate billed it (Ayushman, TPA, DTH PAID, 1 NKP). A bill under a PAID company (DTH OPD, DTH IPD paid,
1 NKP; LS.klass) is the patient's own payment: it is shown, marked "Paid sample, not part of this case", never ticked by itself and never in a case's Labmate figure
(nor its IPD, nor two-records agreement). The staff can still tick it from the slip. A case saved from the slips keeps what was saved.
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

KIT = "S1572_LAB_PAID_NOT_CASE"      # on S1531, S1532, S1534, S1542, S1544, S1545, S1547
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


def paid_bill(co):
    """S1572: a bill Labmate holds under a PAID company (DTH OPD, DTH IPD paid, 1 NKP): never part of an Ayushman / TPA case's figure."""
    return LS.klass(co) in ("dth_paid", "nkp")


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


def stranger(a, b):
    """Two names that are clearly two people: ANJU DEVI and SOHAN LAL. A name written short, or spelt a little otherwise, is the same one."""
    return bool(a and b) and like(a, b) < 0.72 and not a.startswith(b) and not b.startswith(a)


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
    taken, used = set(), set()
    for r in rows:                                                         # a case saved from the slips owns its tests: no other case has them
        for x in r["items"] or ():
            if x["on"]:
                (used.add(int(x["k"][3:])) if x["k"][:3] == "st:" else taken.add(x["k"]))
    whole, rows = rows, [r for r in rows if r["items"] is None]
    has_bills = J.has(c, "bills")
    bill = lambda s, n: c.execute("SELECT srlno, cancelled, ipd_no, name, company FROM bills WHERE source=? AND refno=?", (s, n)).fetchone() if has_bills else None    # noqa: E731
    if J.has(c, "admission_bill"):
        for aid, kind, ref, d, amt, match in c.execute("SELECT admission_id, kind, ref, date, amount, match FROM admission_bill ORDER BY date, rowid").fetchall():
            if kind != "labmate" or not ref:                               # the statement's lines are read whole below
                continue
            if str(ref) in taken:
                continue
            taken.add(str(ref))
            if aid in by and by[aid]["items"] is None:
                b = bill(*str(ref).split(":", 1)) if ":" in str(ref) else None
                if b and paid_bill(b[4]):                                     # S1572: the patient paid for it
                    continue
                by[aid]["visits"].append({"date": (d or "")[:10], "amount": amt, "match": match or "", "lab_no": str(b[0] or "").strip() if b else "", "gone": bool(b and b[1]), "ipd": digits(b[2]) if b else "", "nk": tight(b[3]) if b else "", "k": str(ref)})
    if has_bills:
        for r in rows:
            if r["ipd"] and r["fy"]:
                for x in LS.ipd_bills(c, ans, digits(r["ipd"]), r["fy"]):  # (source, refno, bill_date, srlno, name, net, company)
                    k = "%s:%s" % (x[0], x[1])
                    if k not in taken and not paid_bill(x[6]):                   # S1572
                        taken.add(k)
                        r["visits"].append({"date": str(x[2] or "")[:10], "amount": x[5], "match": "ipd", "lab_no": str(x[3] or "").strip(), "gone": False, "ipd": digits(r["ipd"]), "nk": tight(x[4]), "k": k})
    days = {}                                                              # the day -> DTH's bills on it, not yet anybody's
    want = [r for r in rows if not live_of(r)]
    if has_bills and want:
        for s, n, d, srl, nm, net, ip, co in c.execute("SELECT source, refno, substr(bill_date,1,10), srlno, name, net, ipd_no, company FROM bills WHERE cancelled=0 AND (UPPER(COALESCE(company,'')) LIKE '%DTH%'"
                                                   " OR UPPER(COALESCE(company,'')) LIKE '%AYUSH%' OR UPPER(COALESCE(company,'')) LIKE '%TPA%' OR UPPER(COALESCE(company,'')) LIKE '%CASHLESS%') ORDER BY bill_date, refno"):
            k = "%s:%s" % (s, n)
            if k not in taken and not paid_bill(co):                               # S1572
                days.setdefault(d, []).append([k, tight(nm), {"date": d, "amount": net, "match": "name", "lab_no": str(srl or "").strip(), "gone": False, "ipd": digits(ip), "nk": tight(nm), "k": k}])
    lines = {}
    if J.has(c, "stmt_lines"):
        for i, d, nm, sch, amt in c.execute("SELECT id, date, name, scheme, amount FROM stmt_lines WHERE sheet='CREDIT' AND amount IS NOT NULL AND COALESCE(name,'')<>'' ORDER BY date, id"):
            lines.setdefault(str(d or "")[:10], []).append([i, tight(nm), {"date": str(d or "")[:10], "amount": amt, "kind": sch or "", "k": "st:%d" % i}])

    def inside(table, r, used):
        lo, hi = r["span"]
        out, d = [], lo
        while d and d <= hi:
            out += [e for e in table.get(d, ()) if e[0] not in used]
            d = _day(d, 1)
        return out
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
    for r in whole:
        if r["items"] is not None:
            for x in r["items"]:
                b = bill(*x["k"].split(":", 1)) if x["on"] and x["k"][:3] not in ("st:", "new") and ":" in x["k"] else None
                if x["on"]:
                    r["visits"].append({"date": x["d"], "amount": x["a"], "match": "slip", "lab_no": str(b[0] or "").strip() if b else "", "gone": False, "ipd": digits(b[2]) if b else "", "k": x["k"]})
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
FIELDS = ("same", "amount", "note", "slips", "tick", "dth", "ipd", "final", "kind", "final_note", "name2", "ipd2", "items")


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


def items_said(ans, aid):
    """The tests saved from the slips: [{k, d, a, on}]; None while the case is not saved (or was opened again)."""
    if num(said(ans, aid, "final")) is None:
        return None
    try:
        return [x for x in json.loads(said(ans, aid, "items") or "null") if x.get("k")]
    except (TypeError, ValueError):
        return None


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
             "bill_dates": str(bd or ""), "fromst": not dod, "items": items_said(ans, aid), "ipd2": digits(said(ans, aid, "ipd2")), "xl_name": nm or "", "xl_ipd": str(ipd or ""), "ipd": t if t and bad else "" if bad else str(ipd), "amount": float(amt or 0), "visits": [], "lines": []}
        r["span"] = span(r)
        if r["items"] is not None:
            r["name"], r["ipd"] = said(ans, aid, "name2") or r["name"], r["ipd2"] or r["ipd"]
        rows.append(r)
    evidence_of(c, rows, ans)
    for r in rows:
        aid = str(r["id"])
        r["live"] = live_of(r)
        ips = set(v["ipd"] for v in r["live"] if v["ipd"])
        r["lab_ipds"] = sorted(ips)
        r["lab"], r["st"], r["once"] = summed(r["live"]), summed(r["lines"]), summed(once(r["lines"]))
        n = said(ans, aid, "slips")
        r.update(gap=r["lab"] is not None and not eq(r["lab"], r["amount"]), byname=any(v["match"] == "name" for v in r["live"]), reg=num(said(ans, aid, "amount")),
                 slips=int(n) if n.isdigit() else None, tick=said(ans, aid, "tick"), dth=said(ans, aid, "dth"), final=num(said(ans, aid, "final")), kind=said(ans, aid, "kind"),
                 note=said(ans, aid, "final_note"), who=ans.get(("register", aid, "final")) or ans.get(("register", aid, "dth")) or ans.get(("register", aid, "slips")) or {})
        r["stage"] = stage(r)
        # another patient's bills under the same IPD: not his, unless the case is settled with them in (two records say the same money) or saved from the slips
        r["odd"] = set() if r["stage"] in ("auto", "settled", "closed") else set(v["k"] for v in r["live"] if stranger(v.get("nk", ""), r["key"]))
        r["own"] = summed([v for v in r["live"] if v["k"] not in r["odd"]])
        if not r["ipd"]:                                                   # Labmate's own IPD, where his bills are of one IPD
            mine = set(v["ipd"] for v in r["live"] if v["ipd"] and v["k"] not in r["odd"])
            r["ipd"] = mine.pop() if len(mine) == 1 else ""
        if r["stage"] == "boss" and r["odd"] and r["own"] is None and not r["slips"] and not r["lines"] and not r["fromst"] and not r["dth"]:
            r["stage"] = "reg"                                             # only another patient's bills: no record of his own, DTH's register is asked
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
    settled   the slips, counted before S1545, prove one of the records          reg    no slip and no other record: DTH's register (DTH)
    boss      no slip found: the best figure is used and marked, for a look       closed   saved from the slips"""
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
    return (r["once"] if k == "st" else r["lab"] if k == "lab" else r["own"] if r["own"] is not None else r["once"] if r["once"] is not None else r["amount"]), kind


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
.it{display:grid;grid-template-columns:26px minmax(0,1fr) 110px;gap:12px;align-items:center;padding:10px 0;border-top:1px solid #dfe8e6}.it input[type=checkbox],.noip{width:24px;height:24px;min-height:24px;padding:0;margin:0}
.f3{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:10px 16px;margin:10px 0;align-items:end}.f3 label{display:block;font-size:14px;color:#46605d}input.w{width:100%}.it:not(.y) .a{color:#6d7f7c}
.tt{display:flex;gap:18px;align-items:baseline;margin-top:12px}.tt b{font-size:22px}
:focus-visible{outline:3px solid #e39a2d;outline-offset:1px}
@media print{.bar,.b,.how .np,.np{display:none!important}.top{background:#fff;color:#000}body{background:#fff;font-size:13px}.cd{break-inside:avoid;border-color:#888}}
"""

JS = """
function post(o,b){var t=b.closest('[data-row]')||b.parentNode,e=t.querySelector('.err');if(e)e.textContent='';b.disabled=true;
fetch('%BASE%/do',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)})
.then(function(r){return r.json()}).then(function(j){b.disabled=false;if(!j.ok){if(e)e.textContent=j.error||'?';return}
if(j.reload){location.reload();return}t.innerHTML=j.html;var n=document.getElementById('nleft');if(n&&j.left!==undefined)n.textContent=j.left;sum(t)})
.catch(function(){b.disabled=false;if(e)e.textContent='%NET%'})}
function tick(b){[].forEach.call(b.parentNode.querySelectorAll('.tk'),function(x){x.classList.remove('on');x.setAttribute('aria-pressed','false')});b.classList.add('on');b.setAttribute('aria-pressed','true')}
function row(b){return b.closest('[data-row]')}
function val(t){return parseFloat(String(t||'').replace(/[^0-9.]/g,''))||0}
function sum(t){var s=0;[].forEach.call(t.querySelectorAll('.it'),function(e){var o=e.querySelector('.on').checked;e.classList.toggle('y',o);if(o)s+=val(e.querySelector('.a').value)});var x=t.querySelector('.sum');if(x)x.textContent='\u20b9'+Math.round(s).toLocaleString('en-IN')}
function sums(){[].forEach.call(document.querySelectorAll('[data-row]'),sum)}
document.addEventListener('input',function(e){var t=row(e.target);if(t)sum(t)});document.addEventListener('change',function(e){var t=row(e.target);if(t)sum(t)});
function addrow(b){var t=row(b),d=document.createElement('div');d.className='it';d.setAttribute('data-k','new');d.innerHTML="<input type=checkbox class=on checked aria-label='%HERE%'><label class=sm>%DATE% <input type=date class=d style='width:170px'></label><input class=a inputmode=decimal aria-label='\u20b9'>";t.querySelector('.its').appendChild(d);sum(t);d.querySelector('.d').focus()}
function look(k,b){post({a:'look',key:k,ipd:row(b).querySelector('.ip2').value},b)}
function savecase(k,b){var t=row(b),o=t.querySelector('.tk.on');post({a:'case',key:k,name:t.querySelector('.nm2').value,ipd:t.querySelector('.ip2').value,noipd:t.querySelector('.noip').checked?1:0,kind:o?o.getAttribute('data-v'):'',
items:[].map.call(t.querySelectorAll('.it'),function(e){var d=e.querySelector('.d');return {k:e.getAttribute('data-k'),on:e.querySelector('.on').checked?1:0,a:e.querySelector('.a').value,d:d?d.value:''}})},b)}
function dth(k,v,b){var i=row(b).querySelector('.ip');post({a:'dth',key:k,v:v,ipd:i?i.value:''},b)}
sums();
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


def pool(c, rows):
    """What the cards choose from: DTH's bills and the statement's lines by day, and whose they are already."""
    p = {"bills": {}, "days": {}, "lines": {}, "ipd": {}, "of": {}}
    if J.has(c, "bills"):
        for s, n, d, srl, nm, net, ip, fy, co in c.execute("SELECT source, refno, substr(bill_date,1,10), srlno, name, net, ipd_no, fy, UPPER(COALESCE(company,'')) FROM bills WHERE cancelled=0 ORDER BY bill_date, refno"):
            b = {"k": "%s:%s" % (s, n), "d": d or "", "a": float(net or 0), "lab_no": str(srl or "").strip(), "name": nm or "", "key": tight(nm), "ipd": digits(ip), "fy": fy or "", "bk": (n, s),
                 "co": LS.klass(co), "paid": paid_bill(co)}                    # S1572
            dth = any(w in co for w in ("DTH", "AYUSH", "TPA", "CASHLESS"))
            if b["ipd"]:
                p["ipd"].setdefault((b["ipd"], b["fy"]), []).append(b)
            if dth:
                p["days"].setdefault(b["d"], []).append(b)
            if dth or b["ipd"]:
                p["bills"][b["k"]] = b
    if J.has(c, "stmt_lines"):
        for i, d, nm, sch, amt in c.execute("SELECT id, date, name, scheme, amount FROM stmt_lines WHERE sheet='CREDIT' AND amount IS NOT NULL AND COALESCE(name,'')<>'' ORDER BY date, id"):
            p["lines"].setdefault(str(d or "")[:10], []).append({"k": "st:%d" % i, "d": str(d or "")[:10], "a": float(amt or 0), "name": nm, "key": tight(nm)})
    for r in rows:
        for v in r["live"]:
            if v["k"] not in r["odd"]:                                     # another patient's test is not held here: his own card can have it
                p["of"][v["k"]] = r
        for v in r["lines"]:
            p["of"].setdefault(v["k"], r)
    return p


AROUND = 10                                                                # days either side in which a like name is offered


def choices(p, r, ipd=""):
    """Every test we hold that can be this patient's: [{k, d, a, lab_no, src, on, note, sure}]. Ticked: those of his IPD or his own name in his days; the statement's line
    of a day is one with Labmate's of the same day. Not ticked: a like name near those days, and a test that stands in another case."""
    was = dict((x["k"], x) for x in r["items"] or ())
    ips = set(x for x in [digits(ipd), r["ipd"], r["ipd2"]] + r["lab_ipds"] if x)
    lo, hi = r["span"] if r["span"][0] else ("", "")
    out, seen = [], set()

    def put(b, src, sure, note=""):
        if b["k"] in seen:
            return
        seen.add(b["k"])
        if b.get("paid"):                                                  # S1572: the patient paid for it
            sure, note = False, "paid"
        o = p["of"].get(b["k"])
        o = o if o is not None and o["id"] != r["id"] else None
        x = was.get(b["k"])
        out.append({"k": b["k"], "d": b["d"], "a": x["a"] if x else b["a"], "lab_no": b.get("lab_no", ""), "bk": b.get("bk"), "src": src, "sure": sure, "note": note, "other": o, "ipd": b.get("ipd", ""),
                    "name": b["name"] if b["key"] != r["key"] else "", "on": bool(x["on"]) if x else bool(sure and not o and r["items"] is None), "st": None,
                    "co": b.get("co", ""), "paid": bool(b.get("paid"))})
    mine = set(v["k"] for v in r["live"])
    his = lambda b: (b["k"] in mine and b["k"] not in r["odd"]) or not stranger(b["key"], r["key"])    # noqa: E731
    for k in sorted(mine, key=lambda k: p["bills"].get(k, {}).get("d", "")):
        if k in p["bills"]:
            put(p["bills"][k], "lab", his(p["bills"][k]), "" if his(p["bills"][k]) else "odd")
    for i in sorted(ips):
        for b in p["ipd"].get((i, r["fy"]), ()):
            put(b, "lab", his(b), "" if his(b) else "odd")
    a, z = min([x["d"] for x in out if x["d"]] + ([lo] if lo else []), default=""), max([x["d"] for x in out if x["d"]] + ([hi] if hi else []), default="")
    d, end, n = _day(a, -AROUND) if a else "", _day(z, AROUND) if z else "", 0
    ln = []
    while d and d <= end and n < 130:
        for b in p["days"].get(d, ()):
            w = like(b["key"], r["key"])
            if w >= 0.72:
                put(b, "lab", w == 1.0 and bool(lo) and lo <= d <= hi and not (b["ipd"] and ips and b["ipd"] not in ips))
        ln += [x for x in p["lines"].get(d, ()) if like(x["key"], r["key"]) >= 0.72]
        d, n = _day(d, 1), n + 1
    for x in ln:
        o = next((e for e in out if e["src"] == "lab" and not e.get("paid") and e["d"] == x["d"] and e["st"] is None and eq(e["a"] if e["k"] not in was else p["bills"][e["k"]]["a"], x["a"])), None) or next(
            (e for e in out if e["src"] == "lab" and not e.get("paid") and e["d"] == x["d"] and e["st"] is None), None)
        if o and x["k"] not in was:
            o["st"] = x["a"]
        else:
            put(x, "st", x["key"] == r["key"] and bool(lo) and lo <= x["d"] <= hi)
    for x in r["items"] or ():                                             # what was added by hand, and anything the records no longer hold
        if x["k"] not in seen:
            seen.add(x["k"])
            out.append({"k": x["k"], "d": x["d"], "a": x["a"], "lab_no": "", "bk": None, "src": "new", "sure": True, "note": "", "other": None, "ipd": "", "name": "", "on": bool(x["on"]), "st": None})
    out.sort(key=lambda e: (not e["sure"], e["d"], e["k"]))
    return out[:40]


def item(c, e, en):
    T = _T(en)
    if e["src"] == "new":
        l1, l2, l3 = dmy(e["d"]), T("आपने जोड़ी", "added from a slip"), ""
    else:
        l1 = dmy(e["d"]) + (" · Lab No. %s" % esc(e["lab_no"]) if e["lab_no"] else "")
        if e.get("co") and e["co"] not in ("none", "other"):              # S1572: how Labmate billed it
            l1 += " · <span class=%s>%s</span>" % ("go" if e.get("paid") else "sm", esc((LS.SCHEME_EN if en else LS.SCHEME_HI)[e["co"]]))
        l2 = esc(LS.card_words(c, e["bk"][0], e["bk"][1])) if e["bk"] else ""
        l3 = "Labmate" if e["src"] == "lab" else T("सिर्फ़ DTH statement में", "only in the DTH statement")
        if e["st"] is not None:
            l3 += T(" और DTH statement", " and the DTH statement") + ("" if eq(e["st"], e["a"]) else " (%s)" % inr(e["st"]))
        elif e["src"] == "lab":
            l3 += T(", DTH statement में नहीं", ", not in the DTH statement")
    m = []
    if e["name"]:
        m.append(T("नाम लिखा है: %s", "written as %s") % esc(e["name"]))
    if e["note"] == "paid":
        m.append(T("पैसे देकर हुई जाँच, इस केस में नहीं गिनी", "Paid sample, not part of this case"))
    elif e["note"] == "odd":
        m.append(T("दूसरे मरीज़ का नाम, गिना नहीं", "another patient's name under this IPD, not counted"))
    elif not e["sure"]:
        m.append(T("शायद इसी का, गिना नहीं", "may be this patient's, not counted"))
    if e["other"] is not None:
        o = e["other"]
        m.append((T("%s (%s, S.No %s) में गिना है", "already in the case of %s (%s, S.No %s)")) % (esc(o["name"]), esc(o["fy"]), esc(o["sno"] if o["sno"] is not None else DASH)))
    return "<div class=it data-k='%s'><input type=checkbox class=on aria-label='%s'%s><div><b>%s</b>%s<div class=sm>%s</div>%s</div><input class=a inputmode=decimal aria-label='₹' value='%s'></div>" % (
        esc(e["k"]), esc(T("पर्ची है", "Its slip is here")), " checked" if e["on"] else "", l1, "<div>%s</div>" % l2 if l2 else "", l3, "<div class='sm go'>%s</div>" % "; ".join(m) if m else "", "%g" % e["a"])


def slip_card(c, p, r, en, ipd=None):
    """One case, done from the hospital's slips."""
    T, k = _T(en), esc(json.dumps(str(r["id"])))
    xs = choices(p, r, ipd or "")
    val = digits(ipd) if ipd is not None else r["ipd"]
    kind = r["use"][1]
    labs = sorted(set(e["ipd"] for e in xs if e["sure"] and e["ipd"]))
    msg = ""
    if val and labs and val not in labs:
        msg = T("Labmate में %s लिखा है। पर्ची वाला %s ही रहेगा, और लैब से Labmate ठीक कराया जाएगा।", "Labmate has %s. The slip's %s stands, and the lab is told to correct Labmate.") % (esc(", ".join(labs)), esc(val))
    who = sorted(set(b["name"] for b in p["ipd"].get((val, r["fy"]), ()) if like(b["key"], r["key"]) < 0.72)) if val else []
    if who:
        msg += " " + T("ध्यान दें: IPD %s Labmate में %s के नाम पर है।", "Note: in Labmate IPD %s is %s.") % (esc(val), esc(", ".join(who[:2])))
    kb = "".join("<button type=button class='b tk%s' data-v='%s' aria-pressed='%s' onclick='tick(this)'>%s</button>" % (" on" if kind == v else "", v, "true" if kind == v else "false", SCHEMES[v][1 if en else 0]) for v in ("ayushman", "tpa"))
    st = {"auto": T("अपने आप पक्का", "Settled by itself"), "settled": T("पक्का", "Settled"), "boss": T("पर्ची नहीं मिली थी", "No slip was found"), "closed": T("पर्ची से पक्का", "Saved from the slips"), "reg": T("DTH रजिस्टर में देखना है", "To look for in DTH's register")}.get(r["stage"], "")
    st = "<div class='sm ok'>%s · %s</div>" % (st, inr(r["use"][0])) if st else ""
    held = [{"amount": p["bills"][e["k"]]["a"]} for e in xs if e["sure"] and e["k"] in p["bills"]]
    none = T("कुछ नहीं", "none")
    rec = " · ".join(([] if r["fromst"] else ["Excel %s" % inr(r["amount"])]) + ["Labmate %s" % (inr(summed(held)) if held else none), "DTH statement %s" % (inr(r["amount"]) if r["fromst"] else inr(r["st"]) if r["st"] is not None else none)])
    return ("%s%s<div class=f3><label>%s<input class='nm2 w' maxlength=60 value='%s'></label><label>%s<span class=rw style='margin:0'><input class=ip2 inputmode=numeric maxlength=7 value='%s'><button type=button class=b onclick='look(%s,this)'>%s</button></span></label><div><span class=sm>%s</span><div class=rw style='margin:0'>%s</div></div></div>"
            "<label class='sm rw'><input type=checkbox class=noip> %s</label>%s<div style='margin-top:10px'><b>%s</b></div><div class=its>%s</div><button type=button class=b onclick='addrow(this)'>+ %s</button>"
            "<div class=tt><span>%s</span><b class=sum>₹0</b></div><div class=sm>%s</div><div class=rw><button class='b t' onclick='savecase(%s,this)'>%s</button>%s<span class=err role=alert></span></div>") % (
        head(r, en), st, T("पर्ची पर नाम", "Name on the slip"), esc(r["name"]), T("पर्ची पर IPD", "IPD on the slip"), esc(val), k, T("इसके टेस्ट देखें", "Find its tests"), T("पर्ची पर टिक", "Ticked on the slip"), kb,
        T("पर्ची पर IPD नहीं लिखा", "No IPD is written on the slip"), "<div class='sm go'>%s</div>" % msg.strip() if msg else "", T("जिस टेस्ट की पर्ची मिली, उस पर टिक करें; रकम पर्ची से मिलाएँ", "Tick each test that has a slip; put its amount right from the slip"),
        "".join(item(c, e, en) for e in xs) or "<div class=sm>%s</div>" % T("हमारे पास इसका कोई टेस्ट नहीं है: पर्ची जोड़ें", "We hold no test of this patient: add the slips"), T("पर्ची है, लिस्ट में नहीं", "A slip that is not listed"),
        T("पर्चियों का कुल", "Total from the slips"), rec, k, T("पक्का करें", "Save as final"), "" if r["stage"] in ("closed", "auto", "settled", "boss") else "<button class=b onclick='post({a:\"none\",key:%s},this)'>%s</button>" % (k, T("कोई पर्ची नहीं मिली", "No slip found")))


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
    w = {"closed": ("ok", T("✓ पक्का: IPD %s, %s", "✓ Final: IPD %s, %s") % (esc(r["ipd"] or DASH), inr(r["use"][0]))),
         "reg": ("go", T("सेव हो गया → अब DTH रजिस्टर में देखना है", "Saved → now DTH's register"))}.get(s, ("ok", T("✓ सेव हो गया", "✓ Saved")))
    return "%s<div class=rw><span class=%s>%s</span><a class=b href='%s?id=%d'>%s</a></div>" % (head(r, en), w[0], w[1], BASE, r["id"], T("बदलें", "Change"))


def opener(r, en=True):
    return "<a class=b href='%s?id=%d'>%s</a>" % (BASE, r["id"], "Open" if en else "खोलें")


def table(rows, en, last):
    return "<div class=w><table><thead><tr><th>Year</th><th>S.No</th><th>Patient</th><th>IPD</th><th>Admitted → discharged</th><th class=r>Excel</th><th class=r>Labmate</th><th class=r>DTH statement</th><th>%s</th></tr></thead><tbody>%s</tbody></table></div>" % (last[0], "".join(
        "<tr data-row=%d><td>%s</td><td>%s %s</td><td>%s</td><td>%s</td><td>%s → %s</td><td class=r>%s</td><td class=r>%s</td><td class=r>%s</td><td>%s</td></tr>" % (r["id"], esc(r["fy"]), SCHEMES[r["scheme"]][1], esc(r["sno"] if r["sno"] is not None else DASH), esc(r["name"]), esc(r["ipd"] or DASH),
                                                                                                                                         dmy(r["doa"] or (_day(r["span"][0], 1) if r["fromst"] else "")), dmy(r["dod"]), DASH if r["fromst"] else inr(r["amount"]), inr(r["lab"]) if r["lab"] is not None else DASH, inr(r["amount"]) if r["fromst"] else inr(r["st"]) if r["st"] is not None else DASH, last[1](r)) for r in rows))


def how(r):
    """Why a settled row stands, and the figure where it is not the Excel's."""
    a = agree(r)
    w = "%s agree" % a[1] if a else "%d slip%s counted" % (r["slips"], "" if r["slips"] == 1 else "s")
    u, k = r["use"]
    return opener(r) + " " + esc(w) + ("<div class=sm><b>%s used</b></div>" % inr(u) if not eq(u, r["amount"]) else "") + ("<div class=sm>as %s, by the slip</div>" % SCHEMES[k][1] if k != r["scheme"] else "")


def decided(r):
    n = sum(1 for x in r["items"] or () if x["on"])
    return "<b>%s</b>%s%s<div class=sm>%s, %s</div>%s <button class=b onclick='post({a:\"reopen\",key:\"%d\"},this)'>Take it back</button><span class=err role=alert></span>" % (
        inr(r["final"]), " · %d slip%s" % (n, "" if n == 1 else "s") if r["items"] is not None else "", " as %s" % SCHEMES[r["kind"]][1] if r["kind"] in SCHEMES and r["kind"] != r["scheme"] else "", esc(who_word(r["who"].get("who"))), esc(str(r["who"].get("at") or "")[:16]), opener(r), r["id"])


def page(c, u):
    en, bs = eng(u), boss(u)
    T = _T(en)
    rows = load(c)
    n = counts(rows)
    views = [("slip", T("पर्ची से मिलाना बाकी", "To do from the slips"), n["slip"])] + ([("reg", T("DTH में: रजिस्टर", "At DTH: register"), n["reg"])] if n["reg"] else []) + [("closed", T("पर्ची से पक्के", "Done from the slips"), n["closed"])]
    views += [("boss", T("पर्ची नहीं मिली", "No slip found"), n["boss"])] if n["boss"] or bs else []
    views += [("ok", "Settled by themselves", n["auto"] + n["settled"])] if bs else []
    v = (request.args.get("v") or "").strip()
    if v not in [x[0] for x in views]:
        v = "slip"
    m, find, one = (request.args.get("m") or "").strip()[:7], re.sub(r"\s+", " ", request.args.get("q") or "").strip()[:60], (request.args.get("id") or "").strip()[:9]
    q = lambda a, b="": BASE + "?v=" + a + (("&amp;m=" + esc(b)) if b else "")                                                # noqa: E731
    on = "" if find or one else v
    tabs = "<div class=bar>%s<span style='flex:1'></span><form method=get action='%s' class=rw style='margin:0'><input name=q class=w style='width:230px' aria-label='%s' placeholder='%s' value='%s'><button class=b>%s</button></form></div>" % (
        "".join("<a class='%s' href='%s'>%s · %d</a>" % ("on" if on == a else "", q(a), w, k) for a, w, k in views), BASE, T("नाम या IPD", "Name or IPD"), T("कोई भी केस: नाम या IPD", "Any case: name or IPD"), esc(find), T("ढूँढें", "Find"))
    cards = lambda xs: "".join("<div class=cd data-row=%d>%s</div>" % (r["id"], reg_card(r, en) if r["stage"] == "reg" and not (find or one) else slip_card(c, p, r, en)) for r in xs)      # noqa: E731
    body, p = "", None
    if find or one or v in ("slip", "reg", "boss"):
        p = pool(c, rows)
    if find or one:
        d = digits(find) if re.match(r"^[\d\s]+$", find) else ""
        xs = [r for r in rows if (str(r["id"]) == one if one else (d in [r["ipd"], r["ipd2"], digits(r["xl_ipd"])] + r["lab_ipds"]) if d else tight(find) and (tight(find) in tight(r["name"]) or tight(find) in r["key"] or like(tight(find), r["key"]) >= 0.72))]
        if not one and not d:
            xs = [r for r in xs if tight(find) in tight(r["name"]) or tight(find) in r["key"]] or xs
        more = len(xs) - 25
        body = "<div class=list>%s%s</div>" % (cards(xs[:25]) or "<div class=cd>%s</div>" % T("ऐसा कोई unpaid केस नहीं मिला।", "No unpaid case was found for this."), "<div class=cd>%s</div>" % (T("और %d हैं: नाम पूरा लिखें", "%d more: write more of the name") % more) if more > 0 else "")
    elif v in ("slip", "reg", "boss"):
        xs = [r for r in rows if r["stage"] == v]
        ms = sorted(set(month_of(r) for r in xs), reverse=True)
        if m not in ms:
            m = ms[0] if ms else ""
        tabs += "<div class=bar><span class=sm>%s</span>%s</div>" % (T("महीना", "Month"), "".join("<a class='%s' href='%s'>%s · %d</a>" % ("on" if x == m else "", q(v, x), mon_word(x), sum(1 for r in xs if month_of(r) == x)) for x in ms)) if ms else ""
        xs = [r for r in xs if month_of(r) == m]
        if xs and v == "slip":
            body = "<div class=how>%s</div>" % T("<b>अस्पताल की पर्ची ही सही मानी जाएगी।</b> हर मरीज़ की पर्चियाँ निकालिए: नाम, IPD और टिक पर्ची से मिलाइए, जिस टेस्ट की पर्ची है उस पर टिक कीजिए, रकम ठीक कीजिए, फिर पक्का कीजिए।", "<b>The hospital slip is final.</b> Take out this patient's slips: put the name, the IPD and the kind right, tick each test that has a slip, put its amount right, save.")
        elif xs and v == "reg":
            body = "<div class=how>%s</div>" % T("<b>DTH का %s का रजिस्टर खोलिए।</b> हर नाम पर बताइए: नाम है या नहीं।", "<b>Open DTH's register of %s.</b> For each name: is it there or not.") % mon_word(m)
        elif xs:
            body = "<div class=how>%s</div>" % T("इनकी पर्ची नहीं मिली थी। मिल जाए तो यहीं भरिए।", "No slip was found for these: the figure shown is used and marked. Nothing needs doing; when a slip turns up, it is entered here.")
        body += "<div class=list>%s</div>" % (cards(xs) or "<div class=cd>%s</div>" % T("यहाँ सब हो गया।", "Nothing is left here."))
    elif v == "closed":
        xs = sorted((r for r in rows if r["stage"] == "closed"), key=lambda r: str(r["who"].get("at") or ""), reverse=True)
        body = "<div class=list>%s</div>" % (table(xs, en, ("Saved", decided)) if xs and en else "".join("<div class=cd data-row=%d>%s</div>" % (r["id"], after(r, en)) for r in xs) or "<div class=cd>%s</div>" % T("अभी कोई नहीं।", "None yet."))
    else:
        xs = [r for r in rows if r["stage"] in ("auto", "settled")]
        xs.sort(key=lambda r: eq(r["use"][0], r["amount"]))                # those whose figure is not the Excel's first
        ch = [r for r in xs if not eq(r["use"][0], r["amount"])]
        body = "<div class=how><b>%d cases settled.</b> %s</div>" % (len(xs), ("In %d the figure used is not the Excel's (first below): %s in place of %s." % (len(ch), inr(sum(r["use"][0] for r in ch)), inr(sum(r["amount"] for r in ch)))) if ch else "In all of them the Excel's figure stands.")
        body += "<div class=list>%s</div>" % (table(xs, en, ("How", how)) if xs else "<div class=cd>None yet.</div>")
    top = "<div class=top><h1>%s</h1><span class=pill><span id=nleft>%d</span> %s</span><span class=sp></span><span>%s</span></div>" % (T("पुराने केस: पर्ची मिलान", "DTH backlog"), n["left"], T("बाकी", "left"), esc(who_word(u)))
    js = JS.replace("%BASE%", BASE).replace("%DATE%", T("पर्ची की तारीख", "Date on the slip")).replace("%HERE%", T("पर्ची है", "Its slip is here")).replace("%NET%", T("नेटवर्क नहीं, फिर दबाइए", "No network, tap again"))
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
    if not key.isdigit() or a not in ("case", "look", "none", "dth", "reopen"):
        return _bad("?")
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
        if r["stage"] == "closed" and a != "look" and not boss(u) and boss(str(r["who"].get("who") or "")):
            return _bad(T("ये डॉ. साहब ने पक्का किया है", "Saved by him or Dr Bhawna: only they change it"), 403)
        if a in ("none", "dth") and r["stage"] in ("closed", "auto"):
            return _bad(T("ये केस पक्का हो चुका है", "This case is already settled"), 409)
        if a == "look":
            ip = digits(j.get("ipd"))
            if not ip or len(ip) > 7:
                return _bad(T("पर्ची पर लिखा IPD लिखिए", "Write the IPD from the slip"))
            return jsonify({"ok": True, "html": slip_card(c, pool(c, load(c, ans)), r, en, ip)})
        if a == "none":
            put(key, "slips", "0")
            put(key, "tick", "")
        elif a == "case":
            bad = lambda h, e: _bad(T(h, e))                               # noqa: E731
            ip, kind, nm = digits(j.get("ipd")), str(j.get("kind") or ""), re.sub(r"\s+", " ", str(j.get("name") or "")).strip()[:60]
            if not tight(nm):
                return bad("पर्ची पर लिखा नाम लिखिए", "Write the name from the slip")
            if len(ip) > 7 or (not ip and not j.get("noipd")):
                return bad("पर्ची पर लिखा IPD लिखिए, या 'IPD नहीं लिखा' पर टिक कीजिए", "Write the IPD from the slip, or tick that none is written")
            if kind not in SCHEMES:
                return bad("आयुष्मान या TPA दबाइए", "Tap Ayushman or TPA")
            p = pool(c, load(c, ans))
            have = dict((e["k"], e) for e in choices(p, r, ip))
            saved, n_new, seen = [], 0, set()
            for x in (j.get("items") if isinstance(j.get("items"), list) else [])[:60]:
                k, on = str((x or {}).get("k") or "")[:40], bool((x or {}).get("on"))
                fresh = k == "new"
                if fresh and not on:
                    continue
                if not fresh and (k not in have or k in seen):
                    return bad("लिस्ट बदल गई है, पेज दोबारा खोलिए", "The list has changed: open the page again")
                try:
                    amt = J.money(x.get("a"))
                except ValueError:
                    return bad("रकम सही लिखिए", "An amount is not right")
                d = str(x.get("d") or "")[:10] if fresh else have[k]["d"]
                if on and amt <= 0:
                    return bad("टिक किए टेस्ट की रकम लिखिए", "Write the amount of each ticked test")
                if fresh:
                    if not ISO.match(d) or not _day(d) or d > J.today() or d < "2023-01-01":
                        return bad("जोड़ी गई पर्ची की तारीख लिखिए", "Write the date of the slip you added")
                    n_new += 1
                    k = "new:%s:%d" % (J.stamp().replace(" ", "T"), n_new)
                elif on and have[k]["other"] is not None and have[k]["other"]["stage"] == "closed":
                    o = have[k]["other"]
                    return _bad(T("%s का टेस्ट %s के केस में पक्का हो चुका है", "The test of %s is already saved in the case of %s") % (dmy(d), o["name"]), 409)
                seen.add(k)
                saved.append({"k": k, "d": d, "a": amt, "on": 1 if on else 0})
            if not any(x["on"] for x in saved):
                return bad("जिस टेस्ट की पर्ची है उस पर टिक कीजिए; एक भी न हो तो 'कोई पर्ची नहीं मिली'", "Tick the tests that have a slip; if there is none, tap 'No slip found'")
            put(key, "name2", nm)
            put(key, "ipd2", ip)
            put(key, "kind", kind)
            put(key, "items", json.dumps(saved, separators=(",", ":")))
            put(key, "final", "%.2f" % sum(x["a"] for x in saved if x["on"]))
        elif a == "dth":
            v, ip = str(j.get("v") or ""), digits(j.get("ipd"))
            if v not in ("yes", "no"):
                return _bad("?")
            if v == "yes" and not r["ipd"] and ip:
                if len(ip) > 7:
                    return _bad(T("रजिस्टर में लिखा IPD लिखिए", "Write the IPD from the register"))
                put(key, "ipd", ip)
            put(key, "dth", v)
        else:
            if r["stage"] != "closed":
                return _bad("This case is not saved", 409)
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
    """{workbook row: {amt, kind, ipd, name, st, closed, ips}}: the figure used where it is not the workbook's, what the slip has, and the IPDs the case is known by."""
    out = {}
    for r in kept(c):
        a, k = r["use"]
        shut = r["items"] is not None
        f = {"amt": a if not eq(a, r["amount"]) or r["final"] is not None else None, "kind": k if k != r["scheme"] else "", "st": r["fromst"], "closed": shut,
             "ipd": digits(r["ipd"]) if r["ipd"] and (bad_ipd(r["xl_ipd"], r["doa"]) or (shut and digits(r["ipd"]) != digits(r["xl_ipd"]))) else "",
             "name": r["name"] if shut and r["name"] != r["xl_name"] else "", "ips": set(x for x in [digits(r["ipd"])] + (r["lab_ipds"] if r["fromst"] or shut else []) if x)}
        if f["amt"] is not None or f["kind"] or f["ipd"] or f["name"]:
            out[r["id"]] = f
    return out


def for_labmate(c):
    """[(bill, the slip's IPD, Labmate's)]: the tests of a saved case whose IPD in Labmate is not the slip's (lab_correct.differ puts them on the lab's list)."""
    if not J.has(c, "lab_answer") or not c.execute("SELECT 1 FROM lab_answer WHERE kind='register' AND field='ipd2' LIMIT 1").fetchone():
        return []
    out = []
    for r in kept(c):
        for x in (r["items"] or ()) if r["ipd2"] else ():
            if x["on"] and ":" in x["k"] and x["k"][:3] not in ("st:", "new"):
                b = c.execute("SELECT ipd_no FROM bills WHERE source=? AND refno=? AND cancelled=0", tuple(x["k"].split(":", 1))).fetchone()
                if b and digits(b[0]) != r["ipd2"]:
                    out.append((x["k"].replace(":", "|", 1), r["ipd2"], digits(b[0])))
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
                    r["ours"] = f["amt"] if f["amt"] is not None else r["ours"]
                    r["scheme"], r["ipd"], r["name"] = f["kind"] or r["scheme"], f["ipd"] or r["ipd"], f["name"] or r["name"]
                    r["dropped"], r["shut"] = f["amt"] == 0, f["closed"]
                    if (f["st"] or f["closed"]):
                        for ip in f["ips"]:
                            mine.setdefault((ip, r["fy"]), []).append(r)
            if mine:                                                       # the discharge marked on the app and the statement's line are one case
                import lab_dthpay as P                                     # noqa: PLC0415
                paid, off = P.paid(c), set()
                for r in xs:
                    e = mine.get((digits(r["ipd"]), r["fy"])) if r["key"][0] == "i" else None
                    if not e:
                        continue
                    if r["key"] not in paid and any(x["key"] in paid or x.get("shut") for x in e):
                        off.add(r["key"])                                  # paid, or saved from the slips: that figure stands
                        for x in e:
                            for q in ("doa", "dod", "uhid"):
                                x[q] = x[q] or r[q]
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
                c.execute("CREATE TEMP TABLE reg_fix (id INTEGER PRIMARY KEY, amount REAL, scheme TEXT, ipd TEXT, name TEXT)")
                c.executemany("INSERT INTO reg_fix VALUES (?,?,?,?,?)", [(i, f["amt"], f["kind"] or None, f["ipd"] or None, f["name"] or None) for i, f in fx.items()])
                cs = ", ".join("COALESCE(f.%s, a.%s) AS %s" % (x, x, x) if x in ("amount", "scheme", "ipd", "name") else "a.%s" % x for x in [q[1] for q in c.execute("PRAGMA main.table_info(admissions)")])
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
