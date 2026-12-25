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
        miss = [{"lab_no": r["lab_no"], "kind": r["kind"], "slip": r["req"], "words": r["finding"]} for r in rows
                if (r.get("finding") or "").startswith("Not entered at reception")]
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


VERSION = 2                                                                # S1608: + slips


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
def report_page():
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
            if j > i >= 0 and j - i < 3000 and LS.is_owner(LS.user()):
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
    bp.add_url_rule(REPORT, "s1605_report", report_page)
    bp.record(_wrap)
    return bp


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
