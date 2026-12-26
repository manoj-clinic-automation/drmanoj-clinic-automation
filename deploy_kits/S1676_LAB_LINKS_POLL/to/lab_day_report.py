#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_day_report.py -- S1605_LAB_DAY_REPORT (NK Pathology, session 770, 25-Dec-2026). His 06:23 - 06:27: "make a report of yesterday's working, so
that is also a part of day check", with the additions he agreed (06:24 - 06:27). NK PATHOLOGY'S FILE.

  the morning report      yesterday's working, made ONCE after 06:00 by the journey's 2-minute tick (or by his first look, whichever is first) and kept
                          in lab.db table lab_day_report: the day's money; reception's entries and the ones missed; the DTH staff; the lab (not printed,
                          test not entered, PS); Dr Bhawna (critical values waiting); Labmate changes waiting his OK; reports lying at reception; his
                          own list. Each line names whose it is. A part that cannot be read says so -- it is never left out in silence.
  /finance/lab/check      the report's card at the top of his check (his login), with the way to the whole report
  /finance/lab/check/report?d=   the whole report of any day kept, a day selector (his login only)
  /finance/lab/r          reception's screen: a box "कल की छूटी एंट्री" -- yesterday's Labmate bills with no reception entry, each going by itself once
                          entered, with the way to yesterday's entry (?din=kal)
  8 pm                    the tick puts each of today's missed entries on reception's own message list (it closes by itself once entered)

The heavy modules are imported only when the report is made or a page is drawn: the 2-minute tick imports this file and reads one row.
Labmate is never written; nothing is sent outside."""
import datetime as dt
import json
import os
import sqlite3
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_journey as J                                                    # noqa: E402

KIT = "S1605_LAB_DAY_REPORT"
# S1676_LAB_LINKS_POLL (the parent, S792, 26-Dec-2026; NK S790's answer, messages/nk_to_parent_S792_answers; board planned_S792_nk_day_report_msg):
# a staff row's link (the reminder that rings the person's phone) goes by the person's JOB, as lab_collect's own lists say who may open
# which page -- DTH staff -> /finance/lab/dth, collectors and the centres' staff -> /finance/lab/c, the NK lab staff -> /finance/lab/pending.
# It went by the DTH morning list, so Sukhveer was sent /finance/lab/c and /finance/lab/dth, both of which refuse him.


def job_url(login, dth_list=()):
    """S1676: the page this staff member opens for his own work."""
    try:
        import lab_collect as LC                                           # noqa: PLC0415
        lo = ("%s" % (login or "")).strip().lower()
        if lo in LC.dth_logins():
            return "/finance/lab/dth"
        if lo in LC.collectors() or lo in LC.centre_logins():
            return "/finance/lab/c"
        return "/finance/lab/pending"
    except Exception as ex:                                                # noqa: BLE001 -- the link as before when the lists cannot be read
        print("lab_day_report: job_url %s" % type(ex).__name__, file=sys.stderr)
        return "/finance/lab/dth" if login in dth_list else "/finance/lab/c"
# S1617_LAB_PATIENTS_RANGE (NK, session 771, 25-Dec-2026; his 'yes' 14:48): reception's row says "N patients not entered"
# (not "bills"); the report and its Send open to Shavez too (finance setting lab.report.logins, default "shavez").
REPORT = "/finance/lab/check/report"
CHECK = "/finance/lab/check"
REC = "/finance/lab/r"
MAKE_HOUR = 6
REMIND_HOUR = 20
KEEP_DAYS = 400
SCHEMA = ("CREATE TABLE IF NOT EXISTS lab_day_report (day TEXT PRIMARY KEY, made_at TEXT NOT NULL, took REAL, data TEXT NOT NULL)",
          "CREATE TABLE IF NOT EXISTS lab_day_report_meta (k TEXT PRIMARY KEY, v TEXT)")


def ensure(c):
    for s in SCHEMA:
        c.execute(s)


def yesterday():
    return (dt.date.fromisoformat(J.today()) - dt.timedelta(days=1)).isoformat()


# ------------------------------------------------------------------------------------------------ the missed entries
def missed_list(c, day):
    """Labmate's bills of `day` (lab PC, the daily series) that no live reception entry claims, as J.missed_entry words them:
    [{"lab_no", "kind", "slip", "words", "bkey", "cash"}]. A TEST patient and today's bill younger than 30 minutes are not."""
    bills = J.day_bills(c, day)
    keys = [b["key"] for bl in bills.values() for b in bl]
    if not keys:
        return []
    have = set()
    if J.has(c, "lab_match") and J.has(c, "lab_sample"):
        for i in range(0, len(keys), 400):
            part = keys[i:i + 400]
            have |= set(r[0] for r in c.execute(
                "SELECT m.bkey FROM lab_match m JOIN lab_sample s ON s.id=m.sample_id WHERE s.cancelled_at IS NULL AND m.bkey IN (%s)"
                % ",".join("?" * len(part)), part))
    out = []
    for k in sorted(bills, key=lambda x: J.as_int(x) or 0):
        for b in bills[k]:
            if b["key"] in have:
                continue
            w = J.missed_entry(c, b, day)
            if w:
                out.append({"lab_no": k, "kind": J._origin(c, None, b), "slip": b.get("req") or "", "words": w, "bkey": b["key"],
                            "cash": float(b.get("receipt") or 0)})
    return out


# ------------------------------------------------------------------------------------------------ the report
def _part(fn):
    try:
        return fn()
    except Exception as ex:                                                # noqa: BLE001 -- said, never left out in silence
        return {"err": "%s: %s" % (type(ex).__name__, str(ex)[:160])}


def _fin_for_tick():
    """Outside the finance app (the tick) the staff module reads the settings from finance.db itself."""
    import lab_staff as LS                                                 # noqa: PLC0415
    if LS._fin_db is None:
        LS._fin_db = lambda: sqlite3.connect(J.FIN_DB, timeout=10)


def make(c, day):
    """Every part of `day`'s working, as data (no patient name)."""
    _fin_for_tick()
    import lab_journey_web as W                                            # noqa: PLC0415
    t0 = time.time()
    try:
        import lab_collect as LC                                           # noqa: PLC0415
        LC.bill_links(c)                                                   # a staff entry joins its bill first (S1604)
    except Exception:                                                      # noqa: BLE001
        c.rollback()
    D = {}

    def money():
        S = W.statement_data(c, day)
        ps = S["ps"]
        return {"patients": len(S["rows"]), "cash": S["cash"], "upi": S["upi"], "dth": S["tot"]["dth"], "disc": S["tot"]["disc"],
                "sugar_lab": S["sugar_lab"], "sugar_dth": S["sugar_dth"], "checks": S["checks"],
                "ps": {p: {"used": ps[p]["used"], "in_hand": ps[p]["in_hand"], "spoilt": ps[p]["spoilt"]} for p in ps}}
    D["money"] = _part(money)

    def reception():
        tiles, rows, seq = J.day_check(c, day)
        miss = [{"lab_no": r["lab_no"], "kind": r["kind"], "slip": r["req"], "words": r["finding"],     # S1611: + bkey, cash
                 "bkey": ((r.get("item") or {}).get("bill") or {}).get("key"), "cash": float(((r.get("item") or {}).get("bill") or {}).get("receipt") or 0),
                 "ipd": J.norm_num(((r.get("item") or {}).get("bill") or {}).get("ipd_no")) or J.ipd_of(((r.get("item") or {}).get("bill") or {}).get("oth_refno")) or ""}   # S1612
                for r in rows if (r.get("finding") or "").startswith("Not entered at reception")]
        look = [{"lab_no": r["lab_no"], "kind": r["kind"], "words": r["finding"], "color": r["color"]} for r in rows
                if r["color"] in ("red", "amber") and not (r.get("finding") or "").startswith("Not entered at reception")]
        lab = [r["item"] for r in rows if isinstance(r.get("item"), dict) and r["item"].get("bill")]
        notp = [d["lab_no"] for d in lab if not d.get("printed") and not d.get("over") and not d.get("no_test") and not d.get("made")
                and not d.get("back") and not d.get("part") and not J.is_test_bill(d.get("bill"))]
        notest = [d["lab_no"] for d in lab if d.get("no_test") and not J.is_test_bill(d.get("bill"))]
        return {"patients": tiles["patients"], "entered": tiles["entered"], "matched": tiles["matched"], "missed": miss, "look": look,
                "seq": list(seq), "not_printed": notp, "no_test": notest}
    D["reception"] = _part(reception)

    def dth():
        import lab_owner as LO                                             # noqa: PLC0415
        logins = LO.watch_logins()
        back = (dt.date.fromisoformat(J.today()) - dt.date.fromisoformat(day)).days + 1
        _ds, cnt = LO.watch_counts(c, logins, max(back, 1))
        return {"staff": [{"login": w, "name": J._staff_name(w), "taps": cnt.get((w, day), [0, 0])[0], "discharges": cnt.get((w, day), [0, 0])[1]}
                          for w in logins]}
    D["dth"] = _part(dth)

    def desk():
        import lab_critical as CR                                          # noqa: PLC0415
        cr = CR.open_list(c)
        return {"critical": [{"lab_no": x["lab_no_short"], "test": x["test"], "value": "%s %s" % (x["value"], x["unit"]), "since": (x["since"] or "")[:16],
                              "check": bool(x.get("check"))} for x in cr]}
    D["desk"] = _part(desk)

    def activity():
        import lab_activity as LA                                          # noqa: PLC0415
        return {"waiting": len(LA.waiting(c))}
    D["activity"] = _part(activity)

    def stock():
        t = J.today()
        out = []
        for x in W._with_us(c):
            if not W._here(x):
                continue
            b = x.get("bill") or {}
            co = ("%s" % (b.get("company") or "")).upper()
            due = 0.0 if ("DTH" in co or "AYUSH" in co or "TPA" in co) else float(b.get("bal") or 0)
            out.append({"lab_no": x.get("lab_no"), "day": x.get("day"), "days": (dt.date.fromisoformat(t) - dt.date.fromisoformat(x["day"])).days
                        if x.get("day") else None, "due": due})
        out.sort(key=lambda r: -(r["days"] or 0))
        return {"at_reception": out}
    D["stock"] = _part(stock)

    def owner():
        return {"alerts": [a["text"] for a in J.alerts(c, "owner")][:12]}
    D["owner"] = _part(owner)
    D["slips"] = _part(lambda: slips(c, day))                              # S1608
    D["v"] = VERSION
    D["took"] = round(time.time() - t0, 2)
    return D


VERSION = 4                                                                # S1608: + slips; S1611: + the missed entries' bills; S1612: + their IPD


def slips(c, day):
    """S1608 (his 08:10): the slip photos NOT taken on `day` -- reception's entries with a booking slip (lab, centre, DTH OPD;
    an indoor DTH entry has no slip) and every collector's and DTH staff's entry; a photo that has since gone by its days
    still counts as taken. {"reception": {"n", "missing": [{lab_no, slip}]}, "staff": [{login, name, n, missing: [..]}]}"""
    if not J.has(c, "lab_slip"):
        return {"reception": {"n": 0, "missing": []}, "staff": [], "off": True}
    cols = J.cols(c, "lab_slip")
    by_sid = set(r[0] for r in c.execute("SELECT sample_id FROM lab_slip WHERE sample_id IS NOT NULL"))
    by_bk = set(r[0] for r in c.execute("SELECT bkey FROM lab_slip WHERE bkey IS NOT NULL"))
    by_cid = set(r[0] for r in c.execute("SELECT collect_id FROM lab_slip WHERE collect_id IS NOT NULL")) if "collect_id" in cols else set()
    staff_sid = set()
    if J.has(c, "lab_collect"):
        staff_sid = set(r[0] for r in c.execute("SELECT sample_id FROM lab_collect WHERE sample_id IS NOT NULL AND id IN (%s)" % (
            ",".join(str(int(x)) for x in by_cid) or "0")))
    rec = {"n": 0, "missing": []}
    for s in J.samples(c, day=day):
        if s["kind"] not in ("lab", "dth_opd"):
            continue
        rec["n"] += 1
        bk = (c.execute("SELECT bkey FROM lab_match WHERE sample_id=?", (s["id"],)).fetchone() or (None,))[0] if J.has(c, "lab_match") else None
        if s["id"] in by_sid or (bk and bk in by_bk) or s["id"] in staff_sid:
            continue
        rec["missing"].append({"lab_no": s["lab_no"], "slip": s.get("slip_no") or ""})
    staff = {}
    if J.has(c, "lab_collect"):
        for rid, kind, login, slip, ipd in c.execute("SELECT id, kind, staff, slip_no, ipd_no FROM lab_collect WHERE day=? AND cancelled_at IS NULL"
                                                     " AND state<>'cancelled' AND kind<>'home'", (day,)).fetchall() + c.execute(
                "SELECT id, kind, staff, slip_no, ipd_no FROM lab_collect WHERE kind='home' AND substr(COALESCE(taken_at, ''), 1, 10)=? AND"
                " cancelled_at IS NULL", (day,)).fetchall():
            x = staff.setdefault((login or "").lower(), {"login": (login or "").lower(), "name": J._staff_name(login or ""), "n": 0, "missing": []})
            x["n"] += 1
            if rid not in by_cid:
                x["missing"].append(("slip %s" % slip) if slip else ("IPD %s" % ipd) if ipd else J.KIND_EN.get(kind, kind))
    return {"reception": rec, "staff": sorted(staff.values(), key=lambda x: x["name"])}


def save(c, day, D):
    ensure(c)
    c.execute("INSERT OR REPLACE INTO lab_day_report (day, made_at, took, data) VALUES (?,?,?,?)",
              (day, J.stamp(), D.get("took"), json.dumps(D, ensure_ascii=False)))
    c.execute("DELETE FROM lab_day_report WHERE day<?", ((dt.date.fromisoformat(J.today()) - dt.timedelta(days=KEEP_DAYS)).isoformat(),))
    c.commit()


def kept(c, day):
    if not J.has(c, "lab_day_report"):
        return None, None
    r = c.execute("SELECT data, made_at FROM lab_day_report WHERE day=?", (day,)).fetchone()
    return (json.loads(r[0]), r[1]) if r else (None, None)


def get(c, day):
    """The kept report of `day`; one of a past day not kept yet is made now and kept (today's is made fresh, never kept)."""
    D, at = kept(c, day)
    if D is not None and (D.get("v") or 1) < VERSION and day == yesterday():
        D = None                                                           # S1608: yesterday's, made before the slips part, made again
    if D is not None:
        return D, at
    D = make(c, day)
    if day < J.today():
        save(c, day, D)
        return D, J.stamp()
    return D, None


# ------------------------------------------------------------------------------------------------ the tick
def _meta(c, k, v=None):
    ensure(c)
    if v is None:
        r = c.execute("SELECT v FROM lab_day_report_meta WHERE k=?", (k,)).fetchone()
        return r[0] if r else None
    c.execute("INSERT OR REPLACE INTO lab_day_report_meta (k, v) VALUES (?,?)", (k, v))
    c.commit()
    return v


def remind(c, day):
    """Each missed entry of `day` on reception's own message list (once; it closes by itself when entered). Returns how many."""
    n = 0
    for m in missed_list(c, day):
        what = ("स्लिप %s" % m["slip"]) if m["slip"] else m["kind"]
        n += J._alert(c, "miss|%s|rec" % m["bkey"], {"sid": None, "bkey": m["bkey"]}, "amber", "reception",
                      "Lab No. %s (%s) — रिसेप्शन पर एंट्री नहीं हुई, आज ही डालें" % (m["lab_no"], what))
    c.commit()
    return n


def tick(c):
    """Called by lab_journey.tick every 2 minutes from 06:00: yesterday's report once; from 20:00 today's missed entries to
    reception once. Cheap when there is nothing to do: one row read."""
    h = J.now().hour
    words = []
    y = yesterday()
    if h >= MAKE_HOUR and kept(c, y)[0] is None:
        D = make(c, y)
        save(c, y, D)
        words.append("report %s made in %ss" % (y, D.get("took")))
    t = J.today()
    if h >= REMIND_HOUR and _meta(c, "remind|" + t) is None:
        n = remind(c, t)
        _meta(c, "remind|" + t, J.stamp())
        words.append("8 pm word: %d" % n)
    return "report: " + (", ".join(words) if words else "nothing due")


# ------------------------------------------------------------------------------------------------ drawing
def _esc(s):
    import html                                                            # noqa: PLC0415
    return html.escape("%s" % (s if s is not None else ""), quote=True)


def _inr(x):
    try:
        return "{:,.0f}".format(float(x or 0))
    except (TypeError, ValueError):
        return "%s" % x


def lines(D):
    """[(tone, who, text)] -- tone 'r' red, 'a' amber, '' plain; the order the report reads in."""
    out = []
    sl = D.get("slips")                                                    # S1608: at the top
    if isinstance(sl, dict) and sl.get("err"):
        out.append(("a", "Slip photos", "could not be read (%s)" % sl["err"]))
    elif isinstance(sl, dict) and not sl.get("off"):
        r0 = sl["reception"]
        if r0["n"]:
            out.append(("a" if r0["missing"] else "", "Slip photos · reception", "%d of %d entries without a slip photo%s" % (
                len(r0["missing"]), r0["n"], (": " + ", ".join("Lab No. %s%s" % (x["lab_no"], (" (slip %s)" % x["slip"]) if x["slip"] else "")
                                                         for x in r0["missing"])) if r0["missing"] else "")))
        for x in sl["staff"]:
            out.append(("a" if x["missing"] else "", "Slip photos · %s" % x["name"], "%d of %d entries without a slip photo%s" % (
                len(x["missing"]), x["n"], (": " + ", ".join(x["missing"])) if x["missing"] else "")))
    m = D.get("money") or {}
    if m.get("err"):
        out.append(("a", "Money", "could not be read (%s)" % m["err"]))
    elif m:
        out.append(("", "The day", "%d patients · cash ₹%s · UPI ₹%s · DTH account ₹%s · discount ₹%s · sugar tests %s" % (
            m["patients"], _inr(m["cash"]), _inr(m["upi"]), _inr(m["dth"]), _inr(m["disc"]),
            (m["sugar_lab"] or 0) + (m["sugar_dth"] or 0))))
        if m.get("checks"):
            out.append(("a", "Reception", "%d bill(s) where reception and Labmate differ on money — the day statement's CHECK" % m["checks"]))
    r = D.get("reception") or {}
    if r.get("err"):
        out.append(("a", "Reception", "could not be read (%s)" % r["err"]))
    elif r:
        out.append(("" if not r["missed"] else "a", "Reception", "%d entered at reception, %d matched to Labmate" % (r["entered"], r["matched"])))
        for x in r["missed"]:
            out.append(("a", "Reception", "Lab No. %s · %s%s — %s" % (x["lab_no"], x["kind"], (" · slip %s" % x["slip"]) if x.get("slip") else "",
                                                                       x["words"])))
        for x in r["look"]:
            out.append(("r" if x["color"] == "red" else "a", "To look at", "Lab No. %s · %s — %s" % (x["lab_no"], x["kind"], x["words"])))
        for s in r["seq"]:
            out.append(("a", "Lab No. series", s))
        if r["not_printed"]:
            out.append(("a", "The lab", "not printed by the end of the day: Lab No. %s" % ", ".join("%s" % x for x in r["not_printed"])))
        if r["no_test"]:
            out.append(("a", "The lab", "bill with no test entered in Labmate: Lab No. %s" % ", ".join("%s" % x for x in r["no_test"])))
    if m and not m.get("err"):
        for p, nm in (("lab", "PSNK"), ("dth", "PSDTH")):
            q = (m.get("ps") or {}).get(p)
            if q and q["in_hand"] < 0:
                out.append(("a", "The lab", "%s: %d used, the issue of sheets not entered" % (nm, q["used"])))
    d = D.get("dth") or {}
    if d.get("err"):
        out.append(("a", "DTH staff", "could not be read (%s)" % d["err"]))
    elif d:
        for s in d["staff"]:
            out.append(("" if s["taps"] or s["discharges"] else "a", s["name"], "morning list %d tap(s) · discharges stamped %d" % (s["taps"], s["discharges"])))
    k = D.get("desk") or {}
    if k.get("err"):
        out.append(("a", "Dr Bhawna", "could not be read (%s)" % k["err"]))
    elif k:
        for x in k["critical"]:
            out.append(("r", "Dr Bhawna", "critical value to approve: Lab No. %s · %s %s (since %s)%s" % (
                x["lab_no"], x["test"], x["value"], x["since"], " — check the entry in Labmate, far outside the normal range" if x["check"] else "")))
    a = D.get("activity") or {}
    if a.get("err"):
        out.append(("a", "Labmate changes", "could not be read (%s)" % a["err"]))
    elif a.get("waiting"):
        out.append(("a", "You", "%d Labmate change(s) waiting for your OK or Check" % a["waiting"]))
    st = D.get("stock") or {}
    if st.get("err"):
        out.append(("a", "Reception", "reports at reception could not be read (%s)" % st["err"]))
    elif st.get("at_reception"):
        x = st["at_reception"]
        due = [y for y in x if y["due"] > 0.5]
        out.append(("a" if any((y["days"] or 0) >= 7 for y in x) else "", "Reception", "%d report(s) at reception not collected; the oldest %s day(s)%s" % (
            len(x), x[0]["days"], ("; with a balance: %s" % ", ".join("Lab No. %s ₹%s" % (y["lab_no"], _inr(y["due"])) for y in due)) if due else "")))
    o = D.get("owner") or {}
    for txt in (o.get("alerts") or [])[:6]:
        out.append(("a", "Your list", txt))
    return out


CSS = ("body{margin:0;font:15px/1.4 system-ui,-apple-system,Segoe UI,Arial,sans-serif;color:#1c2430;background:#f6f7f9}.w{max-width:860px;margin:0 auto;padding:14px}"
       "h1{font-size:20px;margin:6px 0 4px}.mu{color:#667;font-size:13px}.nav a{margin-right:10px}.ln{display:flex;gap:10px;padding:7px 10px;border-bottom:1px solid #e5e7eb;background:#fff}"
       ".ln b{min-width:110px;flex:none}.ln.r{background:#fdeeee}.ln.a{background:#fff4dc}.bx{border:1px solid #d9dce1;border-radius:8px;overflow:hidden;margin:10px 0}")


def card(D, at, day, title="Yesterday's working"):
    """The card at the top of his check: the lines in amber and red, the rest folded into the whole report."""
    ls = lines(D)
    hot = [x for x in ls if x[0]]
    first = ls[0] if ls else ("", "The day", "")
    body = "".join("<div style='padding:3px 0'><b>%s</b> · %s</div>" % (_esc(w), _esc(t)) for _tn, w, t in hot[:8])
    more = (" · and %d more" % (len(hot) - 8)) if len(hot) > 8 else ""
    return ("<div class='warn' style='background:%s;border:1px solid #e3cf9a;border-radius:8px;padding:10px 12px;margin:8px 0'><b>%s · %s</b> "
            "<span class='mu'>%s</span><div style='padding:3px 0'>%s</div>%s<div><a href='%s?d=%s'>The whole report%s ›</a></div></div>" % (
                "#fff4dc" if hot else "#eef8f2", _esc(title), _esc(J.dm(day)), _esc(("made %s" % at[11:16]) if at else "made now"), _esc(first[2]),
                body or "<div>Nothing to act on.</div>", REPORT, day, _esc(more)))


def page_html(D, at, day, days):
    nav = " ".join("<a href='%s?d=%s'>%s</a>" % (REPORT, d, _esc(J.dm(d))) for d in days)
    rows = "".join("<div class='ln %s'><b>%s</b><span>%s</span></div>" % (tn, _esc(w), _esc(t)) for tn, w, t in lines(D))
    return ("<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<title>The day's working — NK Pathology</title><style>%s</style></head><body><div class='w'><div class='mu'><a href='%s'>‹ Your check</a></div>"
            "<h1>The day's working · %s</h1><div class='mu'>%s · amber and red are to act on</div><div class='nav mu' style='margin-top:6px'>%s</div>"
            "<div class='bx'>%s</div></div></body></html>" % (
                CSS, CHECK, _esc(J.dm(day)), _esc(("made %s" % at) if at else "worked out now; kept from 06:00 tomorrow"), nav, rows))


def rec_box(c):
    """Reception's box: yesterday's missed entries (Hindi), or '' when there are none."""
    ms = missed_list(c, yesterday())
    if not ms:
        return ""
    import lab_look as LK                                                 # noqa: PLC0415
    rows = [LK.row("Lab No. %s" % m["lab_no"], ("स्लिप %s" % m["slip"]) if m["slip"] else m["kind"]) for m in ms]
    return LK.sec("कल की छूटी एंट्री · %d" % len(ms), LK.box(rows, "a") + "<div style='padding:8px 0'><a class='kbt' href='%s?din=kal'>कल की एंट्री में डालें ›</a></div>" % REC, "am")


# ------------------------------------------------------------------------------------------------ the pages
def _report_page_s1605():                                                  # S1611: replaced by report_page below (kept for its text)
    from flask import Response, request                                    # noqa: PLC0415
    import lab_staff as LS                                                 # noqa: PLC0415
    if not LS.is_owner(LS.user()):
        return Response("Not for this login.", status=403, mimetype="text/plain")
    t = J.today()
    day = request.args.get("d") or yesterday()
    if not LS.ISO_RE.match(day) or day > t:
        day = yesterday()
    c = J.con()
    try:
        D, at = get(c, day)
        days = [(dt.date.fromisoformat(t) - dt.timedelta(days=i)).isoformat() for i in range(0, 15)]
        return Response(page_html(D, at, day, days), mimetype="text/html", headers={"Cache-Control": "no-store"})
    finally:
        c.close()


def _html(r):
    try:
        if getattr(r, "mimetype", "") == "text/html" and getattr(r, "status_code", 200) == 200:
            return r.get_data(as_text=True)
    except Exception:                                                      # noqa: BLE001
        pass
    return None


def _w_check(fn):
    def w(*a, **k):
        from flask import request                                         # noqa: PLC0415
        r = fn(*a, **k)
        try:
            h = _html(r)
            if h is not None and "<div class='tiles'>" in h and (request.args.get("d") or J.today()) == J.today():
                y = yesterday()                                            # today's check carries yesterday's working
                c = J.con()
                try:
                    D, at = get(c, y)
                finally:
                    c.close()
                r.set_data(h.replace("<div class='tiles'>", card(D, at, y) + "<div class='tiles'>", 1))
        except Exception as ex:                                            # noqa: BLE001 -- the page exactly as before
            print("lab_day_report: the card %s" % repr(ex)[:160], file=sys.stderr)
        return r
    w.__name__ = getattr(fn, "__name__", "w")
    return w


def _w_rec(fn):
    def w(*a, **k):
        from flask import request                                         # noqa: PLC0415
        r = fn(*a, **k)
        try:
            h = _html(r)
            if h is not None and request.args.get("din") != "kal" and "<div class='bd'>" in h:
                c = J.con()
                try:
                    box = rec_box(c)
                finally:
                    c.close()
                if box:
                    r.set_data(h.replace("<div class='bd'>", "<div class='bd'>" + box, 1))
        except Exception as ex:                                            # noqa: BLE001
            print("lab_day_report: reception's box %s" % repr(ex)[:160], file=sys.stderr)
        return r
    w.__name__ = getattr(fn, "__name__", "w")
    return w


ME_BTN = '<a class=bt href="/finance/lab/b/check">Day check</a>'


def _w_me(fn):
    """S1609 (his 09:29 'how to go to this page through the portal buttons'): his NK Pathology page gains the button."""
    def w(*a, **k):
        r = fn(*a, **k)
        try:
            h = _html(r)
            if h is not None and ME_BTN in h and REPORT not in h:
                r.set_data(h.replace(ME_BTN, ME_BTN + '<a class=bt href="%s">Yesterday\'s working</a>' % REPORT, 1))
        except Exception as ex:                                            # noqa: BLE001 -- the page exactly as before
            print("lab_day_report: the button %s" % repr(ex)[:160], file=sys.stderr)
        return r
    w.__name__ = getattr(fn, "__name__", "w")
    return w


def _w_bcheck(fn):
    """S1609: the Day check his NK Pathology page opens (/finance/lab/b/check) carries the card for his login only: the day
    picked when it is a past day, else yesterday. Dr Bhawna's page as before."""
    def w(*a, **k):
        from flask import request                                         # noqa: PLC0415
        import lab_staff as LS                                             # noqa: PLC0415
        r = fn(*a, **k)
        try:
            h = _html(r)
            i = h.find("<main class='bm'>") if h is not None else -1
            j = h.find("</nav>", i) if i >= 0 else -1
            if j > i >= 0 and j - i < 3000 and may_see(LS.user()):              # S1611: Dr Bhawna too
                d = request.args.get("d") or ""
                day = d if (LS.ISO_RE.match(d) and d < J.today()) else yesterday()
                c = J.con()
                try:
                    D, at = get(c, day)
                finally:
                    c.close()
                t = "Yesterday's working" if day == yesterday() else "The day's working"
                r.set_data(h[:j + 6] + card(D, at, day, t) + h[j + 6:])
        except Exception as ex:                                            # noqa: BLE001
            print("lab_day_report: the day check's card %s" % repr(ex)[:160], file=sys.stderr)
        return r
    w.__name__ = getattr(fn, "__name__", "w")
    return w


def _wrap(state):
    vf = state.app.view_functions
    for ep, fn in list(vf.items()):
        tail = ep.rsplit(".", 1)[-1]
        w = {"s1284_check": _w_check, "s1282_samples": _w_rec, "s1458_me": _w_me, "s1446_check": _w_bcheck}.get(tail)
        if w is not None and not getattr(fn, "_s1605", False):
            vf[ep] = w(fn)
            vf[ep]._s1605 = True


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py at import time (MOUNTS S1605, after S1602)."""
    import lab_staff as LS                                                 # noqa: PLC0415
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    c = J.con()
    try:
        ensure(c)
        c.commit()
    finally:
        c.close()
    bp.add_url_rule(REPORT, "s1605_report", report_page)                  # S1611: the phone page
    bp.add_url_rule(SEND, "s1611_send", send_api, methods=["POST"])
    bp.record(_wrap)
    return bp


# ================================================================================================================ S1611 (his 09:46 - 10:03)
# S1611_LAB_REPORT_PHONE: the whole report redrawn for the phone (Dr Bhawna's iPhone, his Fold) from mock-up v4
# (https://claude.ai/artifact/DfBeAEeD6sdZTf2H783XFN): Back and Portal, the day arrows, six tiles, three tables (Staff . Not entered
# at reception . Waiting), every line opening its page; open to his login and Dr Bhawna's. "Send" puts a reminder for one staff row
# (or every row) in lab_day_send; lab_staff_push.py rings each person's phone with it (Hindi), and reception's missed entries also go
# on reception's own message list (they close by themselves once entered).
SEND = REPORT + "/send"
SEND_SCHEMA = "CREATE TABLE IF NOT EXISTS lab_day_send (id INTEGER PRIMARY KEY AUTOINCREMENT, day TEXT NOT NULL, row TEXT NOT NULL, login TEXT NOT NULL, title TEXT, body TEXT, url TEXT, by_whom TEXT, at TEXT NOT NULL)"
LINKS = {"patient": "/finance/lab/b/patient?k=", "kal": "/finance/lab/r?din=kal", "slips": "/finance/lab/slip/photos", "ps": "/finance/lab/b/ps",
         "you": "/finance/lab/b/you", "activity": "/finance/lab/activity", "reception": "/finance/lab/b/reception", "balances": "/finance/lab/balances",
         "statement": "/finance/lab/statement?d=", "check": "/finance/lab/b/check?d=", "me": "/finance/lab/me", "portal": "/portal"}


def may_see(u):
    """His login (always), Dr Bhawna's, and -- S1617 -- the logins of finance setting lab.report.logins (default 'shavez')."""
    import lab_journey_web as W                                            # noqa: PLC0415
    if not u:
        return False
    if W.may_desk(u):
        return True
    try:
        return ("%s" % u).strip().lower() in _logins("lab.report.logins", "shavez")
    except Exception as ex:                                                # noqa: BLE001 -- closed when the setting cannot be read
        print("lab_day_report: the report's logins %s" % type(ex).__name__, file=sys.stderr)
        return False


def _logins(key, default):
    import lab_staff as LS                                                 # noqa: PLC0415
    return [x.strip().lower() for x in (LS.setting(key, default) or default).split(",") if x.strip()]


def staff_rows(D, day):
    """The Staff table of the report: [{key, who, sub, dot, slips, slips_url, slips_tone, miss, miss_url, to: [logins], title, body, url}]."""
    y = day == yesterday()
    r = D.get("reception") if isinstance(D.get("reception"), dict) else {}
    sl = D.get("slips") if isinstance(D.get("slips"), dict) else {}
    m = D.get("money") if isinstance(D.get("money"), dict) else {}
    dth = {x["login"]: x for x in ((D.get("dth") or {}).get("staff") or [])} if isinstance(D.get("dth"), dict) else {}
    out = []
    rs = (sl.get("reception") or {}) if not sl.get("err") else {}
    miss = [x["lab_no"] for x in (r.get("missed") or [])]
    rs_miss = rs.get("missing") or []
    out.append({"key": "rec", "who": "Reception", "dot": "a" if (miss or rs_miss) else "g",
                "slips": ("%d/%d" % (rs.get("n", 0) - len(rs_miss), rs.get("n", 0))) if rs.get("n") else "—", "slips_bad": bool(rs_miss),
                "slips_url": LINKS["slips"], "miss": ("%d patient%s not entered" % (len(miss), "" if len(miss) == 1 else "s")) if miss else "All entered",
                "miss_url": LINKS["kal"] if y else LINKS["check"] + day, "to": _logins("lab.reception.logins", "shivani,alisha,shavez"),
                "title": "कल की छूटी एंट्री", "body": ("Lab No. %s — रिसेप्शन पर एंट्री नहीं हुई, अभी डालें" % ", ".join(miss)) if miss else "",
                "url": LINKS["kal"]})
    staff = {x["login"]: x for x in (sl.get("staff") or [])} if not sl.get("err") else {}
    for login in sorted(set(dth) | set(staff), key=lambda k: (k not in dth, k)):
        a, b = dth.get(login) or {}, staff.get(login) or {}
        name = a.get("name") or b.get("name") or login.capitalize()
        bad = b.get("missing") or []
        words = []
        if bad:
            words.append("Slip photo: %s" % ", ".join(bad[:3]))
        if login in dth and not (a.get("taps") or a.get("discharges")):
            words.append("Morning list: no taps")
        body = " · ".join(x for x in (("स्लिप फोटो नहीं ली: %s" % ", ".join(bad)) if bad else "",
                                       "सुबह की लिस्ट पर कोई टैप नहीं" if login in dth and not (a.get("taps") or a.get("discharges")) else "") if x)
        out.append({"key": "s:" + login, "who": name, "dot": "r" if bad else ("a" if words else "g"),
                    "slips": ("%d/%d" % (b.get("n", 0) - len(bad), b.get("n", 0))) if b.get("n") else "—", "slips_bad": bool(bad),
                    "slips_url": LINKS["slips"], "miss": " · ".join(words) or "Nothing missing", "miss_url": LINKS["slips"] if bad else LINKS["me"],
                    "to": [login], "title": "%s का काम · %s" % (name, J.dm(day)), "body": body,
                    "url": job_url(login, dth)})                                                  # S1676: by job
    ps = (m.get("ps") or {}) if not m.get("err") else {}
    psw = [("%s: %d used, issue not entered" % (nm, ps[p]["used"])) for p, nm in (("lab", "PSNK"), ("dth", "PSDTH")) if ps.get(p) and ps[p]["in_hand"] < 0]
    notp = r.get("not_printed") or []
    lw = psw + (["Not printed: %s" % ", ".join("%s" % x for x in notp)] if notp else [])
    out.append({"key": "lab", "who": "Lab", "dot": "a" if lw else "g", "slips": "—", "slips_bad": False, "slips_url": "",
                "miss": " · ".join(lw) or "Nothing missing", "miss_url": LINKS["ps"] if psw else LINKS["check"] + day,
                "to": _logins("lab.staff.logins", "ranjit,sukhveer"), "title": "लैब · %s" % J.dm(day),
                "body": " · ".join(x for x in (("PS शीट: %s" % "; ".join(psw)) if psw else "", ("नहीं छपी: Lab No. %s" % ", ".join("%s" % x for x in notp)) if notp else "") if x),
                "url": "/finance/lab/pending"})
    k = D.get("desk") if isinstance(D.get("desk"), dict) else {}
    cr = k.get("critical") or []
    out.append({"key": "desk", "who": "Dr Bhawna", "dot": "r" if cr else "g", "slips": "—", "slips_bad": False, "slips_url": "",
                "miss": ("Critical: " + " · ".join("Lab %s · %s %s" % (x["lab_no"], x["test"].split(" · ")[-1].strip(), x["value"].strip()) for x in cr[:2])) if cr else "Nothing waiting",
                "miss_url": LINKS["you"], "to": [], "title": "", "body": "", "url": "", "auto": True})
    return out


def ensure_send(c):
    ensure(c)
    c.execute(SEND_SCHEMA)


def sent_of(c, day):
    """{row key: last send time 'HH:MM'} for the day's report."""
    if not J.has(c, "lab_day_send"):
        return {}
    return {r[0]: r[1][11:16] for r in c.execute("SELECT row, MAX(at) FROM lab_day_send WHERE day=? GROUP BY row", (day,))}


def send(c, day, key, who):
    """Queue the reminder of one staff row (or every row with something missing, key 'all'): (rows queued, people)."""
    D, _at = get(c, day)
    ensure_send(c)
    n, ppl = 0, set()
    for s in staff_rows(D, day):
        if s.get("auto") or not s["body"] or not s["to"] or (key != "all" and key != s["key"]):
            continue
        for login in s["to"]:
            c.execute("INSERT INTO lab_day_send (day, row, login, title, body, url, by_whom, at) VALUES (?,?,?,?,?,?,?,?)",
                      (day, s["key"], login, s["title"], s["body"], s["url"], who, J.stamp()))
            ppl.add(login)
        if s["key"] == "rec":                                              # reception's own message list too (closes once entered)
            for x in ((D.get("reception") or {}).get("missed") or []):
                if x.get("bkey"):
                    J._alert(c, "miss|%s|rec" % x["bkey"], {"sid": None, "bkey": x["bkey"]}, "amber", "reception",
                             "Lab No. %s (%s) — रिसेप्शन पर एंट्री नहीं हुई, अभी डालें" % (x["lab_no"], ("स्लिप %s" % x["slip"]) if x.get("slip") else x["kind"]))
        n += 1
    c.commit()
    return n, sorted(ppl)


def pushes(c, now, payload):
    """For lab_staff_push.py (every 2 minutes): [(pkey, login, payload)] of the reminders queued in the last day."""
    if not J.has(c, "lab_day_send"):
        return []
    since = (now - dt.timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")
    return [("dayrep|%d" % i, login, payload(t or "NK Pathology", b or "", u or REC, "lab-dayrep-%d" % i))
            for i, login, t, b, u in c.execute("SELECT id, login, title, body, url FROM lab_day_send WHERE at>=? ORDER BY id", (since,))]


PCSS = (
    "body{margin:0;background:#eef2f3;font:14px/1.35 Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#17262b}"
    "a{color:#0e5b8f;text-decoration:none;font-weight:600}a:active{opacity:.7}"
    ".hd{background:#0f4c55;color:#fff;padding:8px 10px 10px;position:sticky;top:0;z-index:5}"
    ".hr{display:flex;align-items:center;gap:6px}.hb{display:flex;align-items:center;justify-content:center;min-width:34px;height:34px;padding:0 9px;"
    "border-radius:9px;background:rgba(255,255,255,.15);color:#fff;font-size:13px;font-weight:600;border:0;box-sizing:border-box}"
    ".hd h1{margin:6px 0 0;font-size:20px;font-weight:800;letter-spacing:-.01em;display:flex;justify-content:space-between;align-items:flex-end;gap:8px}"
    ".ch{padding:3px 8px;border-radius:999px;font-size:11px;font-weight:700;white-space:nowrap}.cr{background:#ffd9d6;color:#8a1a15}.ca{background:#ffe7bf;color:#7a4300}"
    ".cg{background:#d8f1e2;color:#17542f}.mu{color:#5c6f74;font-size:11px;font-weight:500}"
    ".wrap{padding:8px 10px 14px;display:grid;gap:9px;max-width:1100px;margin:0 auto}"
    ".tl{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}.ti{background:#fff;border-radius:10px;padding:6px 8px;color:#17262b;"
    "box-shadow:0 1px 2px rgba(16,40,60,.08);font-weight:400}.ti b{display:block;font-size:18px;font-weight:800}.ti span{font-size:10.5px;color:#5c6f74;font-weight:600}"
    ".ti.cash{background:#e3f4ea}.ti.cash span{color:#2c6a45}.ti.upi{background:#e3eefa}.ti.upi span{color:#2b5687}"
    "h2{margin:0 0 4px;font-size:13px;font-weight:800;color:#0f4c55;display:flex;justify-content:space-between;align-items:center}"
    ".t{width:100%;border-collapse:separate;border-spacing:0;overflow:clip;background:#fff;border-radius:10px;font-size:12.5px;line-height:1.3;box-shadow:0 1px 2px rgba(16,40,60,.08)}"
    ".t th,.t td{padding:5px 7px;border-bottom:1px solid #edf0f2;text-align:left;vertical-align:middle}"
    ".t thead th{background:#e7eff1;font-size:10.5px;font-weight:700;color:#355055;letter-spacing:.02em;text-transform:uppercase;padding:4px 7px}"
    ".t tbody tr:last-child td,.t tbody tr:last-child th{border-bottom:0}.t tfoot td,.t tfoot th{background:#fff7ea;color:#7a4300;border-top:1px solid #dfe6e8;font-weight:700}"
    ".n{text-align:right}.dim{color:#8a989c}.ok{color:#1f7a46}.bad{color:#b3261e}"
    ".dot{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:5px;vertical-align:1px}.d-r{background:#c62a22}.d-a{background:#e09a1f}.d-g{background:#3aa66a}"
    ".sb{height:26px;padding:0 8px;border:0;border-radius:8px;background:#0f4c55;color:#fff;font:600 11px Inter,system-ui,sans-serif;white-space:nowrap}"
    ".sb.done{background:#fff;color:#0f4c55;border:1px solid #0f4c55}.all{height:40px;border:0;border-radius:10px;background:#e09a1f;color:#2b1800;font:700 13px Inter,system-ui,sans-serif;width:100%}"
    ".cols{display:grid;gap:9px}@media(min-width:700px){.tl{grid-template-columns:repeat(6,minmax(0,1fr))}.cols{grid-template-columns:repeat(2,minmax(0,1fr));align-items:start}}"
    ".err{background:#fff7ea;color:#7a4300;border-radius:10px;padding:6px 9px;font-size:12px}")


def _a(url, text, cls=""):
    return "<a href='%s'%s>%s</a>" % (_esc(url), (" class='%s'" % cls) if cls else "", _esc(text)) if url else "<span%s>%s</span>" % ((" class='%s'" % cls) if cls else "", _esc(text))


def phone_html(D, at, day, sent, can_send):
    t = J.today()
    d0 = dt.date.fromisoformat(day)
    prev, nxt = (d0 - dt.timedelta(days=1)).isoformat(), (d0 + dt.timedelta(days=1)).isoformat()
    S = staff_rows(D, day)
    nr = len([s for s in S if s["dot"] == "r"])
    na = len([s for s in S if s["dot"] == "a"])
    m = D.get("money") if isinstance(D.get("money"), dict) else {}
    r = D.get("reception") if isinstance(D.get("reception"), dict) else {}
    chips = "".join(x for x in (("<span class='ch cr'>%d urgent</span>" % nr) if nr else "", ("<span class='ch ca'>%d to do</span>" % na) if na else "",
                                 "<span class='ch cg'>All in order</span>" if not (nr or na) else ""))
    head = ("<div class='hd'><div class='hr'><button type='button' class='hb' onclick=\"if(history.length>1)history.back();else location.href='%s'\">‹ Back</button>"
            "<a class='hb' href='%s' aria-label='Portal'><svg aria-hidden='true' width='17' height='17' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2.2' "
            "stroke-linecap='round' stroke-linejoin='round'><path d='M3 11l9-8 9 8'/><path d='M5 10v10h14V10'/></svg></a><span style='flex:1'></span>"
            "<a class='hb' href='%s?d=%s' aria-label='Day before'>‹</a><span style='font-size:13px;font-weight:700;padding:0 4px'>%s</span>%s</div>"
            "<h1><span>The day's working</span><span style='display:flex;gap:4px'>%s</span></h1><div class='mu' style='color:#c7dadd'>%s</div></div>") % (
        LINKS["me"], LINKS["portal"], REPORT, prev, _esc(d0.strftime("%a %d %b")),
        ("<a class='hb' href='%s?d=%s' aria-label='Next day'>›</a>" % (REPORT, nxt)) if nxt < t else "<span class='hb' style='opacity:.35'>›</span>",
        chips, _esc(("Made %s" % at[11:16]) if at else "Worked out now"))
    if m.get("err") or not m:
        tiles = "<div class='err'>The day's money could not be read (%s)</div>" % _esc(m.get("err") or "not made")
    else:
        st = LINKS["statement"] + day
        tiles = "<div class='tl'>%s</div>" % "".join("<a class='ti %s' href='%s'><span>%s</span><b>%s</b></a>" % (c_, _esc(u_), w_, _esc(v_)) for c_, u_, w_, v_ in (
            ("", LINKS["check"] + day, "Patients", "%d" % m["patients"]), ("cash", st, "Cash", "₹" + _inr(m["cash"])), ("upi", st, "UPI", "₹" + _inr(m["upi"])),
            ("", st, "DTH account", "₹" + _inr(m["dth"])), ("", st, "Discount", "₹" + _inr(m["disc"])), ("", st, "Sugar tests", "%d" % ((m["sugar_lab"] or 0) + (m["sugar_dth"] or 0)))))
    rows = ""
    for s in S:
        if s.get("auto"):
            btn = "<span class='dim' style='font-size:11px'>auto</span>"
        elif not s["body"]:
            btn = "<span class='dim'>—</span>"
        elif not can_send:
            btn = "<span class='dim'>—</span>"
        else:
            w = sent.get(s["key"])
            btn = "<button type='button' class='sb%s' onclick=\"rsend('%s',this)\">%s</button>" % (" done" if w else "", _esc(s["key"]), ("Sent %s" % w) if w else "Send")
        rows += "<tr><th scope='row'><span class='dot d-%s'></span>%s</th><td>%s</td><td>%s</td><td>%s</td></tr>" % (
            s["dot"], _esc(s["who"]), _a(s["slips_url"], s["slips"] + (" ✗" if s["slips_bad"] else (" ✓" if "/" in s["slips"] else "")),
                                         "bad" if s["slips_bad"] else ("ok" if "/" in s["slips"] else "dim")), _a(s["miss_url"], s["miss"]), btn)
    staff = ("<section><h2>Staff</h2><table class='t'><thead><tr><th scope='col' style='width:27%%'>Who</th><th scope='col' style='width:17%%'>Slips</th>"
             "<th scope='col' style='width:41%%'>Missing</th><th scope='col' style='width:15%%'>Tell</th></tr></thead><tbody>%s</tbody></table></section>") % rows
    todo = [s for s in S if s["body"] and s["to"] and not s.get("auto") and not sent.get(s["key"])]
    if can_send and todo:
        staff += "<button type='button' class='all' onclick=\"rsend('all',this)\">Send every reminder to its staff (%d)</button>" % len(todo)
    miss = r.get("missed") or []
    mrows = "".join("<tr><th scope='row'>%s</th><td>%s</td><td>%s</td><td>%s</td><td class='n'>%s</td></tr>" % (
        _a((LINKS["patient"] + x["bkey"]) if x.get("bkey") else "", x["lab_no"]), _esc(x["kind"]), _esc(x.get("slip") or (("IPD %s" % x["ipd"]) if x.get("ipd") else "—")),
        _esc(x["words"].split("taken by ", 1)[1].split(" (")[0].replace(" · ", " ") if "taken by " in x["words"] else "—"),
        _esc(_inr(x["cash"])) if x.get("cash") else "<span class='dim'>—</span>") for x in miss)
    cash = sum(float(x.get("cash") or 0) for x in miss)
    missed = ("<section><h2><span>Not entered at reception · %d</span>%s</h2><table class='t'><thead><tr><th scope='col' style='width:12%%'>Lab</th>"
              "<th scope='col' style='width:26%%'>Kind</th><th scope='col' style='width:22%%'>Slip / IPD</th><th scope='col' style='width:26%%'>Taken by</th>"
              "<th scope='col' class='n' style='width:14%%'>₹</th></tr></thead><tbody>%s</tbody>%s</table></section>") % (
        len(miss), ("<a href='%s' style='font-size:11.5px'>Enter now ›</a>" % LINKS["kal"]) if (miss and day == yesterday()) else "",
        mrows or "<tr><td colspan='5' class='ok'>Every patient was entered at reception.</td></tr>",
        ("<tfoot><tr><th scope='row'>All</th><td><br></td><td><br></td><td>cash not recorded</td><td class='n'>%s</td></tr></tfoot>" % _inr(cash)) if cash else "") if r and not r.get("err") else (
        "<div class='err'>Reception's entries could not be read (%s)</div>" % _esc(r.get("err") or "not made"))
    a = D.get("activity") if isinstance(D.get("activity"), dict) else {}
    stck = (D.get("stock") or {}).get("at_reception") or [] if isinstance(D.get("stock"), dict) else []
    due = [x for x in stck if x.get("due", 0) > 0.5]
    own = [x for x in ((D.get("owner") or {}).get("alerts") or []) if x.lower().startswith("old balance")] if isinstance(D.get("owner"), dict) else []
    wl = [(LINKS["activity"], "Labmate changes for OK", a.get("waiting") or 0, "open ›"),
          (LINKS["reception"], "Reports at reception", len(stck), (("%s d" % stck[0]["days"]) if stck else "") + ((" · ₹" + _inr(sum(x["due"] for x in due))) if due else "") + " ›"),
          (LINKS["balances"], "Old balance to let go", len(own), "open ›")]
    wait = "<section><h2>Waiting</h2><table class='t'><tbody>%s</tbody></table></section>" % "".join(
        "<tr><th scope='row' style='width:60%%'>%s</th><td class='n' style='width:14%%;font-weight:800'>%d</td><td class='n mu' style='width:26%%'>%s</td></tr>" % (
            _a(u_, w_), n_, _esc(x_)) for u_, w_, n_, x_ in wl)
    js = ("<script>function rsend(k,b){b.disabled=true;var t=b.textContent;b.textContent='Sending…';fetch('%s',{method:'POST',headers:{'Content-Type':'application/json'},"
          "body:JSON.stringify({d:'%s',k:k})}).then(function(r){return r.json()}).then(function(j){if(j.ok){location.reload()}else{alert(j.error||'Not sent');b.disabled=false;b.textContent=t}})"
          ".catch(function(){alert('Not sent: no network');b.disabled=false;b.textContent=t})}</script>") % (SEND, day)
    return ("<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1,viewport-fit=cover'>"
            "<title>The day's working · %s</title><style>%s</style></head><body>%s<main class='wrap'>%s<div class='cols'><div style='display:grid;gap:9px'>%s</div>"
            "<div style='display:grid;gap:9px'>%s%s</div></div><div class='mu' style='text-align:center'>Lab Nos only — no patient names on this page.</div></main>%s</body></html>") % (
        _esc(d0.strftime("%d %b")), PCSS, head, tiles, staff, missed, wait, js)


def report_page():                                                         # S1611: the phone page, his and Dr Bhawna's
    from flask import Response, request                                    # noqa: PLC0415
    import lab_staff as LS                                                 # noqa: PLC0415
    u = LS.user()
    if not may_see(u):
        return Response("Not for this login.", status=403, mimetype="text/plain")
    t = J.today()
    day = request.args.get("d") or yesterday()
    if not LS.ISO_RE.match(day) or day >= t:
        day = yesterday()
    c = J.con()
    try:
        D, at = get(c, day)
        return Response(phone_html(D, at, day, sent_of(c, day), may_see(u)), mimetype="text/html", headers={"Cache-Control": "no-store"})
    finally:
        c.close()


def send_api():
    from flask import jsonify, request                                     # noqa: PLC0415
    import lab_staff as LS                                                 # noqa: PLC0415
    u = LS.user()
    if not may_see(u):
        return jsonify(ok=False, error="This is not for this login."), 403
    j = request.get_json(silent=True)
    if not isinstance(j, dict):
        return jsonify(ok=False, error="JSON only"), 415
    day, key = str(j.get("d") or ""), str(j.get("k") or "")[:40]
    if not LS.ISO_RE.match(day) or day >= J.today() or not key:
        return jsonify(ok=False, error="Which day?"), 400
    c = J.con()
    try:
        n, ppl = send(c, day, key, u)
    finally:
        c.close()
    if not n:
        return jsonify(ok=False, error="Nothing to send for this row."), 400
    return jsonify(ok=True, rows=n, people=ppl)


def main(argv):
    """`time`: yesterday's report worked out on the lab.db this process is given (LAB_DB), not kept: 'TOOK n s'. For the installer."""
    if len(argv) > 1 and argv[1] == "time":
        c = J.con()
        try:
            D = make(c, yesterday())
        finally:
            c.rollback()
            c.close()
        bad = [k for k in ("money", "reception", "dth", "desk", "activity", "stock", "owner") if (D.get(k) or {}).get("err")]
        print("TOOK %s s%s" % (D.get("took"), (" · not read: " + ", ".join("%s (%s)" % (k, D[k]["err"][:60]) for k in bad)) if bad else ""))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
