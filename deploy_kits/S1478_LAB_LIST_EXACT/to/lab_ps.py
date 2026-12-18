# -*- coding: utf-8 -*-
"""lab_ps.py -- S1478_LAB_LIST_EXACT (NK Pathology, session 737, 18-Dec-2026). His 20:09: 'For DTH, all reports are on PS'. So nobody at DTH taps anything: every report the DTH lab's
Labmate printed is one PSDTH used (F-2287). PSNK is counted as before, by the lab's own tap.

  /finance/lab/b/ps   Dr Bhawna's and his PS page (moved here from lab_bhawna_pages, which keeps the old one behind it)
In hand at DTH = given - printed since the first PS was given - spoilt. The DTH laptop's copy (dth/lab.db) is only read; when it cannot be read the figures say so and nothing falls.
Mounted BEFORE lab_bhawna_pages. Labmate is never written."""
import datetime as dt
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_bhawna_pages as B                                               # noqa: E402
import lab_journey as J                                                    # noqa: E402
import lab_journey_web as W                                                # noqa: E402
import lab_look as LK                                                      # noqa: E402
import lab_staff as LS                                                     # noqa: E402

KIT = "S1478_LAB_LIST_EXACT"
esc = LK.esc


def _db():
    return os.environ.get("LAB_DTH_DB", os.path.join(J.LAB_HOME, "dth", "lab.db"))


def _ask(q, *a):
    try:
        c = sqlite3.connect("file:%s?mode=ro" % _db(), uri=True, timeout=5)
        try:
            return c.execute(q, a).fetchone()
        finally:
            c.close()
    except sqlite3.Error:
        return None


def printed(frm, to=None):
    """How many reports the DTH lab printed from one moment up to another ('YYYY-MM-DD[ HH:MM:SS]'); None = its copy cannot be read."""
    r = _ask("SELECT COUNT(*) FROM lm_report WHERE first_print>=?" + (" AND first_print<?" if to else ""), *([frm, to] if to else [frm]))
    return None if r is None else int(r[0] or 0)


def day(d):
    return printed(d, (dt.date.fromisoformat(d) + dt.timedelta(days=1)).isoformat())


def read_till():
    r = _ask("SELECT MAX(asof) FROM lm_report")
    return J.parse_t(r[0]) if r and r[0] else None


_state = J.ps_state


def ps_state(c, place):
    p = _state(c, place)
    if place != "dth":
        return p
    d0 = J.today()
    p.update(used_today=day(d0) or 0, month=dict(p["month"], used=printed(d0[:8] + "01") or 0), known=day(d0) is not None)
    r = c.execute("SELECT MIN(at), COALESCE(SUM(qty), 0) FROM lab_ps WHERE place='dth' AND kind='issue'").fetchone()
    if r and r[0]:
        sp = c.execute("SELECT COALESCE(SUM(p.qty),0) FROM lab_ps p WHERE p.place='dth' AND p.kind='spoilt' AND NOT EXISTS (SELECT 1 FROM lab_ps r WHERE r.ref_id=p.id AND r.kind='reject')").fetchone()[0]
        p["in_hand"] = r[1] - (printed(r[0]) or 0) - sp
        p["issue_due"] = p["in_hand"] <= J.PS_ISSUE_AT
    return p


_stmt = W.statement_data


def statement_data(c, d):
    D = _stmt(c, d)
    n = day(d)
    if n is not None and "dth" in (D.get("ps") or {}):
        D["ps"]["dth"]["used"] = n
    return D


def _ps(c, u):
    h = B.owner_line(u) + B.tabs("ps", B.count(c, u)[0]) + B.h2("In hand")
    for place in J.PS_PLACES:
        p = J.ps_state(c, place)
        li, hand = p["last_issue"], p["in_hand"]
        spoilt = c.execute("SELECT COUNT(*) FROM lab_ps WHERE place=? AND kind='spoilt' AND at LIKE ?", (place, J.today() + "%")).fetchone()[0]
        chip = LK.chip("given not entered" if hand < 0 else "none given yet" if not li else "%d left%s" % (hand, " · give more" if p["issue_due"] else ""), "A" if p["issue_due"] else "G")
        last = " · last given %s, %d" % (J.dm(li[0]), li[1]) if li else ""
        line = "%d used and %d spoilt today%s" % (p["used_today"], spoilt, last)
        if place == "dth":
            t = read_till()
            line = ("%d used and %d spoilt today · %d used this month%s. Every report the DTH lab prints counts as one%s." % (p["used_today"], spoilt, p["month"]["used"], last, ", read till %s" % LK.when(t) if t else "")
                    if p.get("known") else "The DTH lab's reports could not be read just now%s" % last)
            if not li:
                line += " Write how many it has in hand now; the count runs from there."
        if hand < 0:
            line += " Write how many are in hand and the %d already used, together." % -hand if line.endswith(".") else ". Write how many are in hand and the %d already used, together." % -hand
        give = "" if not p["issue_due"] else (
            "<div class='ln1'><label class='lbl3' for='q%s'>How many</label><input id='q%s' class='bi' inputmode='numeric' value='50' style='flex:none;width:84px'>%s</div>" % (
                place, place, LK.btn("Give PS", "jpost({a:'ps',k:'issue',place:'%s',qty:document.getElementById('q%s').value},this)" % (place, place), "go")))
        h += "<div class='cr'><div class='ln1'><b>%s</b>%s</div><div class='sm3'>%s</div>%s</div>" % (B.PS_NAME[place], chip, esc(line), give)
    rows = []
    for x in J.ps_used_today(c):
        d = J.item_of(c, x["sample_id"], x["bkey"]) if x["sample_id"] or x["bkey"] else None
        if d:
            rows.append(B.cp(d, B.stage(d, 1), B.ps_tag(True), B.small("%s · %s, %s" % (B.PS_NAME.get(x["place"], ""), W.display(x["who"]), LK.t12(x["at"]))), sub=B.tests_s(d)))
    h += B.h2("PSNK used today · %d" % len(rows)) + ("<div class='sk'>%s</div>" % "".join(rows) if rows else "<div class='sm3'>None yet.</div>")
    sp = J.ps_spoilt_open(c)
    h += B.h2("Spoilt, to approve · %d" % len(sp), "am") + ("".join(
        "<div class='cr'><b style='font-size:14px'>1 %s · %s, %s</b><div class='sm3'>%s</div><div class='r2'>%s%s</div></div>" % (
            B.PS_NAME.get(x["place"], ""), esc(W.display(x["who"])), esc(LK.when(J.parse_t(x["at"]))), esc(x["note"] or "No reason written"),
            LK.btn("Not approved", "jpost({a:'ps',k:'reject',ref:%d},this)" % x["id"]), LK.btn("Approve", "jpost({a:'ps',k:'approve',ref:%d},this)" % x["id"], "gn"))
        for x in sp) or "<div class='sm3'>None.</div>")
    return B.page("PS", B.head("PS"), h)


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, before lab_bhawna_pages."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    J.ps_state, W.statement_data = ps_state, statement_data
    bp.add_url_rule(B.PS, "s1478_ps", B._open(_ps))
    return bp
