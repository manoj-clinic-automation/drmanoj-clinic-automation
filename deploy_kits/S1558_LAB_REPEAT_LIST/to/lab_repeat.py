#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_repeat.py -- S1558_LAB_REPEAT_LIST (NK Pathology, session 759, 23-Dec-2026; his 'B ok' of 22-Dec 20:2x, his 'Ok' 06:51 on mock-up v1
https://claude.ai/artifact/SRfbkWijjsstyWTGFqVPuD). WHO IS DUE A REPEAT TEST: a list to look at. NOTHING IS SENT, NOTHING IS WRITTEN.

  /finance/lab/repeat?t=hba1c|tsh|vitd|b12&w=now|soon|late     him and Dr Bhawna (the desk logins), English

THE RESULT is read out of the typed report (lm_letter) by lab_typed.read -- the same reading as the patient's card, and only for a test whose
letters lab_typed.good() reads well enough; a letter not read is left out, never guessed.
THE RULE (his look, 23-Dec):  HbA1c 6.5 % or more -> 3 months; 5.7 - 6.4 % -> 6 months.   TSH outside the report's own range -> 3 months.
                              Vitamin D below 30 ng/mL -> 3 months.                        B12 below the report's own range -> 3 months.
THE PATIENT: Labmate has no patient number. The same patient is the clinic ID in Labmate's name when there is one, else the name (titles
dropped) and the sex. Only a patient's LATEST result of a test counts, and a patient booked for that test again at NK since is not listed.
LEFT OUT: DTH's and the schemes' bills (DTH, Ayushman, cashless, TPA), a collection centre's (its doctor, or its slip book). Cancelled bills.
THE WINDOWS: due now = fell due in the last 60 days; soon = falls due in the next 30; late = fell due 60 days to a year ago. Results of the
last two years are read.
CAN WE REACH THEM: reception's entry in lab_mob for any bill of the patient ('may be reminded' ticked, or not), else the clinic's own number
by the clinic ID when the first name agrees (lab_msg's rule). Every number shows its last four digits only."""
import datetime as dt
import html
import re
import sys

import lab_bhawna_pages as B
import lab_journey as J
import lab_journey_web as W
import lab_msg as M
import lab_staff as LS
import lab_typed as T

KIT = "S1558_LAB_REPEAT_LIST"
PAGE = "/finance/lab/repeat"
TESTS = (                                                                  # key, title, Labmate's codes, the rule in words, unit
    ("hba1c", "HbA1c", ("G01S03T18",), "Due 3 months after a result of 6.5 % or more; 6 months after 5.7 \u2013 6.4 %.", "%"),
    ("tsh", "Thyroid (TSH)", ("G06S02T03", "G06S02T10", "G06S02T12"), "Due 3 months after a TSH outside the report\u2019s normal range.", ""),
    ("vitd", "Vitamin D", ("G06S01T35",), "Due 3 months after a result below 30 ng/mL.", "ng/mL"),
    ("b12", "Vitamin B12", ("G07S01T01",), "Due 3 months after a result below the report\u2019s normal range.", "pg/mL"),
)
WINDOWS = (("now", "Due now"), ("soon", "Due in the next 30 days"), ("late", "Late over 60 days"))
SOON, LATE, DROP, LOOK = 30, 60, 365, 730                                   # days
SHOW = 150                                                                 # rows drawn at most
SCHEME = ("DTH", "AYUSH", "CASHLESS", "TPA")
TITLES = ("MR", "MRS", "MS", "SMT", "DR", "KM", "BABY", "MASTER", "MD", "MOHD", "SHRI", "SH", "KUMARI")
esc = html.escape
CD = "background:#fff;border:1px solid #A9BAB3;border-radius:12px;padding:13px 14px;display:flex;flex-direction:column;gap:8px;margin-bottom:12px"
MON = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def num(v):
    """('<' | '>' | '', float) of a read value, or None."""
    m = re.match(r"\s*([<>]?)\s*(\d+(?:\.\d+)?)\s*$", "%s" % (v or ""))
    return (m.group(1), float(m.group(2))) if m else None


def months(key, code, x):
    """Days until the repeat is due after this result, or None when this result asks for none."""
    n = num(x.get("v"))
    if n is None:
        return None
    sign, v = n
    if key == "hba1c":
        return 90 if v >= 6.5 or (sign == ">" and v >= 5.7) else None if sign == "<" else 180 if v >= 5.7 else None
    if key == "vitd":
        return 90 if v < 30 or (sign == "<" and v <= 30) else None
    w = T.way(x, code)
    if key == "tsh":
        return 90 if w in ("low", "high", "out") else None
    return 90 if w == "low" else None                                      # b12


def pick(key, xs):
    """The one value of a letter this list is about: the TSH line of a thyroid profile, else the letter's own (TSH alone included)."""
    for x in xs:
        if (key == "tsh" and (x.get("name") or "").upper() == "TSH") or not x.get("name"):
            return x
    return None


def norm(name):
    ws = [w for w in re.sub(r"[^A-Z ]", " ", ("%s" % (name or "")).upper()).split() if w not in TITLES]
    return " ".join(ws)


def who_key(cid, name, sex):
    c = re.sub(r"\D", "", "%s" % (cid or "")).lstrip("0")
    return "c:" + c if c else "n:%s|%s" % (norm(name), ("%s" % (sex or "")).strip().upper()[:1])


def left_out(company, refby, req):
    co = ("%s" % (company or "")).upper()
    if any(w in co for w in SCHEME):
        return True
    if J.centre_of_ref(refby, company):
        return True
    fam = J.family_of(req) if req else None
    return bool(fam) and fam[0] != "Lab counter"


def day(s):
    try:
        return dt.date.fromisoformat(("%s" % s)[:10])
    except ValueError:
        return None


def show_day(d, today):
    return "%02d %s%s" % (d.day, MON[d.month - 1], "" if d.year == today.year else " %d" % d.year)


def gather(c, today):
    """{key: [row]} of every patient's latest result that asks for a repeat, with its window; and {key: False} for a test not read well."""
    since = (today - dt.timedelta(days=LOOK)).isoformat()
    have = J.cols(c, "bills")
    cid_col = "b.clinic_id" if "clinic_id" in have else "NULL"
    req_col = "b.req_no" if "req_no" in have else "NULL"
    out, good = {}, {}
    for key, _t, codes, _r, _u in TESTS:
        good[key] = any(T.good(c, cd) for cd in codes)
        ok = [cd for cd in codes if T.good(c, cd)]
        latest, booked = {}, {}
        if ok:
            q = ",".join("?" * len(ok))
            for code, text, ref, bd, name, age, sex, co, rb, cid, req in c.execute(
                    "SELECT l.code, l.text, l.refno, b.bill_date, b.name, b.age, b.sex, b.company, b.refby, %s, %s FROM lm_letter l JOIN bills b ON b.source=l.source AND b.refno=l.refno "
                    "WHERE l.source=? AND l.code IN (%s) AND b.bill_date>=? AND IFNULL(b.cancelled,0)=0 ORDER BY b.bill_date, l.id" % (cid_col, req_col, q), (J.MACHINE,) + tuple(ok) + (since,)):
                d = day(bd)
                if d is None or left_out(co, rb, req) or T.state(code, text) != "read":
                    continue
                x = pick(key, T.read(code, text, sex or ""))
                if x is None:
                    continue
                pk = who_key(cid, name, sex)
                p = latest.get(pk)
                if p is None or (d, ref) >= (p["d"], p["ref"]):
                    latest[pk] = {"pk": pk, "d": d, "ref": ref, "code": code, "x": x, "name": name or "", "age": age or "", "sex": sex or "", "refby": rb or "", "cid": cid}
        if latest:
            q = ",".join("?" * len(codes))
            for bd, name, sex, cid in c.execute(
                    "SELECT b.bill_date, b.name, b.sex, %s FROM bill_tests t JOIN bills b ON b.source=t.source AND b.refno=t.refno WHERE t.source=? AND t.code IN (%s) AND b.bill_date>=? "
                    "AND IFNULL(b.cancelled,0)=0" % (cid_col, q), (J.MACHINE,) + tuple(codes) + (since,)):
                d, pk = day(bd), who_key(cid, name, sex)
                if d and pk in latest and d > booked.get(pk, d.min):
                    booked[pk] = d
        rows = []
        for pk, r in latest.items():
            if booked.get(pk) and booked[pk] > r["d"]:                     # booked again since: not listed
                continue
            n = months(key, r["code"], r["x"])
            if n is None:
                continue
            due = r["d"] + dt.timedelta(days=n)
            late = (today - due).days
            w = "soon" if 0 < -late <= SOON else "now" if 0 <= late < LATE else "late" if LATE <= late <= DROP else None
            if w:
                r.update(due=due, w=w)
                rows.append(r)
        out[key] = rows
    return out, good


def reach_map(c):
    """{patient key: (mobile, remind)} from reception's entries, the newest last."""
    if not J.has(c, "lab_mob"):
        return {}
    have = J.cols(c, "bills")
    cid_col = "b.clinic_id" if "clinic_id" in have else "NULL"
    mjoin = "LEFT JOIN lab_match m ON m.sample_id=o.sample_id" if J.has(c, "lab_match") else ""
    mkey = "COALESCE(o.bkey, m.bkey)" if mjoin else "o.bkey"
    out = {}
    for mob, remind, bk in c.execute("SELECT o.mobile, o.remind, %s FROM lab_mob o %s ORDER BY o.id" % (mkey, mjoin)).fetchall():
        if not mob or not bk or "|" not in bk:
            continue
        b = c.execute("SELECT b.name, b.sex, %s FROM bills b WHERE b.source=? AND b.refno=?" % cid_col, tuple(bk.split("|", 1))).fetchone()
        if b:
            out[who_key(b[2], b[0], b[1])] = (M.ten(mob), remind)
    return out


def reach(r, rm):
    """('yes' | 'no' | 'clinic' | 'none', the last four digits)."""
    got = rm.get(r["pk"])
    if got and got[0]:
        return ("yes" if got[1] else "no"), got[0][-4:]
    if r["cid"]:
        p = M.clinic_row(r["cid"])
        if p and p[1] and M.same_first(p[0], r["name"]):
            return "clinic", p[1][-4:]
    return "none", ""


REACH = {"yes": ("Yes, said at reception \u00b7\u00b7%s", "#E3F1EC", "#0B4A3B"), "no": ("Number given, no yes to reminders \u00b7\u00b7%s", "#FFF4DC", "#6B4200"),
         "clinic": ("Your patient, clinic number \u00b7\u00b7%s", "#E8EEFA", "#1D3F7A"), "none": ("No number yet%s", "#F1EFE9", "#4F4A3C")}
REACH_SUM = (("yes", "Can be reminded (said yes at reception)"), ("no", "Number given, no yes"), ("clinic", "Your patients, clinic number, not yet asked"), ("none", "No number with us yet"))


def link(t, w):
    return "%s?t=%s&amp;w=%s" % (PAGE, t, w)


def page():
    u = LS.user()
    if not W.may_desk(u):
        return B.page("Repeat tests due", B.head("Repeat tests due"), B.none("This page is not for this login."), 403)
    from flask import request                                              # noqa: PLC0415
    keys = [k for k, *_x in TESTS]
    t = request.args.get("t") if request.args.get("t") in keys else keys[0]
    w = request.args.get("w") if request.args.get("w") in dict(WINDOWS) else "now"
    today = J.now().date()
    c = J.con()
    try:
        try:
            rows, good = gather(c, today)
            rm = reach_map(c)
        except Exception as ex:                                            # noqa: BLE001 -- the page says so; the log carries it
            print("lab_repeat: %s: %s" % (type(ex).__name__, ex), file=sys.stderr)
            return B.page("Repeat tests due", B.head("Repeat tests due"), B.none("The list could not be read just now (%s)." % type(ex).__name__))
        cnt = dict((k, dict((x, sum(1 for r in rows[k] if r["w"] == x)) for x, _l in WINDOWS)) for k in keys)
        h = "<div style='font-size:15px;margin-bottom:12px'>A list to look at. Nothing is sent from this page. DTH and the centres' patients are left out.</div>"
        h += "<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px;margin-bottom:12px'>%s</div>" % "".join(
            "<a href='%s' style='display:flex;flex-direction:column;gap:2px;padding:12px 14px;border-radius:12px;text-decoration:none;color:#101C19;%s'>"
            "<b style='font-size:15px'>%s</b><b style='font-size:30px;line-height:1.1'>%s</b><span style='font-size:13px'>%s</span></a>" % (
                link(k, w), "border:2px solid #0B5F5F;background:#E3F1EC" if k == t else "border:1px solid #A9BAB3;background:#fff", esc(tt),
                cnt[k]["now"] if good[k] else "\u2014", "due now \u00b7 %d more in 30 days" % cnt[k]["soon"] if good[k] else "not read well enough yet")
            for k, tt, *_x in TESTS)
        title, rule = [(tt, rr) for k, tt, _c, rr, _u in TESTS if k == t][0]
        h += "<div style='%s'><b style='font-size:18px'>%s \u2014 who is due</b><div style='font-size:14px'>%s</div>" % (CD, esc(title), esc(rule))
        h += "<div style='display:flex;flex-wrap:wrap;gap:8px'>%s</div>" % "".join(
            "<a href='%s' style='min-height:44px;display:inline-flex;align-items:center;padding:0 14px;border-radius:999px;text-decoration:none;font-size:14px;%s'>%s</a>" % (
                link(t, x), "background:#0B5F5F;color:#fff;font-weight:700" if x == w else "border:1px solid #A9BAB3;background:#fff;color:#101C19", esc(lb)) for x, lb in WINDOWS)
        sel = sorted([r for r in rows[t] if r["w"] == w], key=lambda r: (r["due"], r["d"]), reverse=(w != "soon"))
        for r in sel:
            r["reach"] = reach(r, rm)
        rc = dict((k, sum(1 for r in sel if r["reach"][0] == k)) for k, _l in REACH_SUM)
        h += "<div style='display:flex;flex-wrap:wrap;gap:8px;font-size:14px'>%s</div>" % "".join(
            "<span style='background:%s;color:%s;border-radius:999px;padding:6px 12px'>%s: %d</span>" % (REACH[k][1], REACH[k][2], esc(lb), rc[k]) for k, lb in REACH_SUM if rc[k] or k != "no")
        unit = [u_ for k, _t, _c, _r, u_ in TESTS if k == t][0]
        if not good[t]:
            h += "<div style='font-size:14px'>This test's typed reports are not read well enough yet to make a list.</div>"
        elif not sel:
            h += "<div style='font-size:14px'>Nobody here.</div>"
        else:
            th = "".join("<th style='padding:8px 6px;text-align:left;font-weight:700'>%s</th>" % x for x in ("Patient", "Age / sex", "Last test", "Result", "Due from", "Referred by", "Can we reach them?"))
            td = "padding:9px 6px;border-top:1px solid #DCE4E1;vertical-align:top"
            body = "".join(
                "<tr><td style='%s;font-weight:700'>%s</td><td style='%s'>%s</td><td style='%s'>%s</td><td style='%s;font-weight:700;color:#8A2E10'>%s</td><td style='%s'>%s</td><td style='%s'>%s</td>"
                "<td style='%s'><span style='background:%s;color:%s;border-radius:6px;padding:3px 8px;white-space:nowrap'>%s</span></td></tr>" % (
                    td, esc(r["name"]), td, esc(("%s %s" % (re.sub(r"\s*(?:Yrs?|Years?)\.?$", "", "%s" % r["age"], flags=re.I), r["sex"])).strip()), td, show_day(r["d"], today),
                    td, esc(("%s %s" % (r["x"]["v"], unit)).strip()), td, show_day(r["due"], today),
                    td, esc("Dr Manoj Agarwal (you)" if M.MINE.match(("%s" % r["refby"]).strip()) else r["refby"] or "Self"),
                    td, REACH[r["reach"][0]][1], REACH[r["reach"][0]][2], esc(REACH[r["reach"][0]][0] % r["reach"][1]))
                for r in sel[:SHOW])
            h += "<div style='overflow-x:auto'><table style='width:100%%;border-collapse:collapse;font-size:14px;min-width:760px'><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>" % (th, body)
        h += "<div style='font-size:13px'>Showing %d of %d \u00b7 %s \u00b7 a patient booked again at NK since is not listed \u00b7 results of the typed reports since %s</div></div>" % (
            min(len(sel), SHOW), len(sel), "soonest first" if w == "soon" else "newest due first", show_day(today - dt.timedelta(days=LOOK), today))
        h += "<div style='font-size:14px'>Nothing is sent from here. Reminders come later, one at a time from the lab mobile, only to patients who said yes at reception, and only on your word.</div>"
        r_ = B.page("Repeat tests due", B.head("Repeat tests due"), h)
        r_.headers["Cache-Control"] = "no-store"
        return r_
    finally:
        c.close()


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, after lab_msg (S1554). One page, read only; a line on his own page."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    import lab_owner as O                                                  # noqa: PLC0415
    if not any(x[1] == PAGE for x in O.TOOLS):
        O.TOOLS = O.TOOLS + (("Repeat tests due", PAGE, ""),)
    bp.add_url_rule(PAGE, "s1558_repeat", page)
    return bp
