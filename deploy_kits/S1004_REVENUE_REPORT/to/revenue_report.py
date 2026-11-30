#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""revenue_report.py -- kit S1004_REVENUE_REPORT (the parent, S563, 29-Nov-2026; D1109 screen 6). PARENT. NEW.
Mounted by slip_adjust.init() (beside slip_log.py, slip_adjust.py, desk_money.py); run by cron for his evening line.

THE OWNER, 28-Nov-2026 13:10-13:42 IST ("ok" on the six screens, FINAL) -- screen 6, his revenue report: every discount and
refund is a line -- the slip, the head, the amount, who gave it and who approved it (himself within his limit, or you); a day
total and a month-so-far total by person sit under it; the same lines go into his evening summary.

THE PAGE  /finance/slips/revenue?d=<yyyy-mm-dd>   (his own: desk_money.owner_logins, and anyone in slips.revenue_viewers)
  Billed (slips)  every slip of the day at its rate, as the desk reads it (desk_money.slip_lines): an OPD consultation at its
                  Docterz fee (or the usual fee; nothing when Docterz has only a free concession / revisit line for that ID),
                  each X-ray / procedure line at its price. A slip radd "money never taken"
                  is not billed; a slip radd with the money returned is billed, and its refund comes off below.
  Discounts (n)   chhoot and Free rows (slip_adjust) on the day's slips, pending or approved. A part given back in CASH is a
                  refund, not a discount (the month page counted it as a discount until S1004). A rejected chhoot is listed,
                  dimmed, and not counted (the full rate stands, as the day check reads it).
  Refunds (n)     the cash given back ON the day -- clinic_register.desk_refunds, the register's own list (whole and part).
  Revenue         Billed - Discounts - Refunds.
  Then the lines (Slip | Head | Kind | Amount | By | Approved), "By person" (who gave it; "you" always shown), the month so far
  (the 1st to the day), and the own limits (slip_adjust.own_limits).
THE EVENING LINE  revenue_report.py --evening   (cron # S1004_REVENUE_EVENING, 21:30 and 21:45 IST, every day)
  One Web Push to his own devices (desk_money.owner_logins; day_check._s962_push: never the staff topic, only from the live
  database) per day: "Revenue 28-11: Rs 40,000", the day's sums and up to three lines; a tap opens the day's page. When the
  day's Docterz export is not in at 21:30 the line waits for 21:45, and then says "Docterz not in yet". A day with
  no slip and no entry is recorded and nothing is sent (looked at again at 21:45). Once per day; a push no device took is
  tried once more (21:45).
  REVREP_EVENING=0 turns it off.

ONE TABLE OF ITS OWN, created on first use (F-303):
  revenue_evening  day (PRIMARY KEY), at, outcome (sent | unsent | quiet | off | pushing -- a push whose answer was not
                   recorded: never pushed again), tries, body (sums only, no names)
Reads slip, slip_item, slip_adjust, setting, clinic_day_line through the modules beside it; writes only revenue_evening.
Flask and the standard library only. No patient name, no number, no secret (F-185).
"""
import datetime as dt
import os
import sqlite3
import sys

from flask import Blueprint, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
VERSION = "S1004 1"
bp = Blueprint("revenue_report", __name__)
_U = {"db": None, "require": None, "unit": "slips"}
PUSHER = None                                              # the walk hands in a stub: (who, title, body, url, tag) -> (sent, why)
DB_DEFAULT = os.environ.get("FINANCE_DB", os.path.join(HERE, "finance.db"))
PAGE = "/finance/slips/revenue"
HEAD = {"consult": "Consultation", "cons": "Consultation", "xray": "X-ray", "proc": "Procedure", "dress": "Dressing"}
SCHEMA = """
CREATE TABLE IF NOT EXISTS revenue_evening (
  day      TEXT PRIMARY KEY,
  at       TEXT NOT NULL,
  outcome  TEXT NOT NULL,
  tries    INTEGER NOT NULL DEFAULT 0,
  body     TEXT NOT NULL DEFAULT ''
);
"""
STYLE = ("<style>.rv-c{background:#fff;border:2px solid var(--line);border-radius:10px;padding:10px 12px;margin:0 0 10px}"
         ".rv-c h2{font-size:17px;margin:0 0 8px;color:var(--accent)}.rv{width:100%;border-collapse:collapse;font-size:18px}"
         ".rv td{padding:5px 4px}.rv .n,.grid .n{text-align:right;white-space:nowrap}.rv .neg td{color:#8a4b14}"
         ".rv .tot td{border-top:2px solid var(--ink);font-weight:700}tr.byyou td{color:#8a4b14;font-weight:700}"
         ".lim{display:flex;gap:8px;flex-wrap:wrap}.lim div{flex:1 1 150px;border:1px solid var(--line);border-radius:8px;padding:8px}"
         ".lim b{display:block;color:var(--accent)}</style>")


def init(app, db_getter, require_fn, audit_fn=None, unit="slips"):
    """Mount only; touches no database (F-303)."""
    _U.update(db=db_getter, require=require_fn, unit=unit)
    app.register_blueprint(bp)
    return bp


def _SL():
    import slip_log                                        # noqa: PLC0415 -- beside this file
    return slip_log


def _SA():
    import slip_adjust                                     # noqa: PLC0415
    return slip_adjust


def _DM():
    import desk_money                                      # noqa: PLC0415
    return desk_money


def _rs(p):
    return "₹{:,}".format(int(round((p or 0) / 100.0)))


def _esc(s):
    return _SL()._esc(s)


def owners(con):
    try:
        return _DM().owner_logins(con)
    except Exception:                                      # noqa: BLE001
        return ["manoj"]


def _who_word(con, who):
    w = (who or "").strip().lower()
    if not w:
        return "—"
    return "you" if w in owners(con) else w.title()


def _approved(con, a):
    """(the words, the row's class) for who approved an entry."""
    st = a.get("state") or ""
    if st == "pending":
        return "waiting for you", "wait"
    if st == "rejected":
        return "rejected by %s — not counted" % _who_word(con, a.get("checked_by")), "dim"
    note = (a.get("check_note") or "").strip().lower()
    cb, mb = (a.get("checked_by") or "").strip().lower(), (a.get("made_by") or "").strip().lower()
    at = (a.get("checked_at") or "")[11:16]
    if note.startswith("owner's own entry") or (cb and cb == mb and cb in owners(con)):
        return "you (your own entry)", ""
    if note.startswith("own limit") and cb == mb:
        return "himself", ""
    if cb in owners(con):
        return ("by you %s" % at).strip(), "byyou"
    return ("by %s %s" % (_who_word(con, cb), at)).strip(), ""


# ---------------------------------------------------------------- reading
def _opd_gross(con, s, live, lines):
    """An OPD consultation's gross fee (A = the Docterz fee the desk reads, X = the live chhoot / cash given back, F = the
    usual fee). A = F - X is read as F (Docterz lowered, as the day check reads it); A = F as F. Otherwise a chhoot is read
    as lowered in Docterz too -- the desk asks for that ("Docterz mein bhi chhoot lagaiye") -- so A + X; a part given back in
    cash leaves Docterz as it was (S1001), so A."""
    rate = sum(int(x["rate_p"] or 0) for x in lines)
    row = next((a for a in live if a["kind"] == "discount" and a.get("item_id") is None), None)
    if row is None:
        return rate
    x = int(row.get("amount_p") or 0)
    try:
        fee = int(_SL().usual_fee(con, s["day"]) or 0)
    except Exception:                                      # noqa: BLE001
        fee = 0
    if fee and x and rate == fee - x:
        return fee
    if (fee and rate == fee) or (row.get("refund_t") or "") == "cash":
        return rate
    return rate + x


def billed(con, d, ids=None):
    """(paise, n slips) -- the day's slips at their gross rates, as the desk reads them. ids (a set), when given, gets the
    id of every slip billed: only their discounts are counted (a never-taken radd, a void slip bills and discounts nothing)."""
    DM = _DM()
    tot = n = 0
    for s in [dict(r) for r in con.execute("SELECT * FROM slip WHERE day=? AND state IN ('ok','cancelled') ORDER BY id", (d,))]:
        live = DM._live_rows(con, s["id"])
        radd = next((a for a in live if a["kind"] == "cancel"), None)
        if radd is not None and radd.get("cancel_how") != "returned":
            continue                                       # radd, money never taken: nothing was billed
        if s["state"] == "cancelled" and radd is None:
            continue                                       # cancelled with no radd in force: no money
        if s["series"] == "opd" and not live and not DM._cdl(con, s["day"], s.get("clinic_id") or "", ("consult",)) \
                and DM._cdl(con, s["day"], s.get("clinic_id") or "", ("concession", "revisit")):
            continue                                       # Docterz has it as a free concession / revisit and nothing was given back
        n += 1
        if ids is not None:
            ids.add(s["id"])
        lines = DM.slip_lines(con, s, live)
        tot += _opd_gross(con, s, live, lines) if s["series"] == "opd" else sum(int(x["rate_p"] or 0) for x in lines)
    return tot, n


def discount_rows(con, d0, d1=None, ids=None):
    """Chhoot / Free on the slips of d0..d1 (not a part given back in cash), pending, approved or rejected -- only on the slips
    in ids when given (the slips billed)."""
    has_t = "refund_t" in {r[1] for r in con.execute("PRAGMA table_info(slip_adjust)")}
    q = ("SELECT a.*, s.series, s.slip_no, i.kind AS item_kind FROM slip_adjust a JOIN slip s ON s.id=a.slip_id "
         "LEFT JOIN slip_item i ON i.id=a.item_id WHERE a.day BETWEEN ? AND ? AND a.kind IN ('discount','free') "
         "AND a.state IN ('pending','approved','rejected')%s ORDER BY a.day, a.id"
         % (" AND COALESCE(a.refund_t,'')<>'cash'" if has_t else ""))
    out = []
    for a in [dict(r) for r in con.execute(q, (d0, d1 or d0))]:
        if ids is not None and a["slip_id"] not in ids:
            continue
        head = HEAD.get(a.get("item_kind") or "", "Procedure") if a.get("item_id") is not None else "Consultation"
        words, cls = _approved(con, a)
        out.append(dict(id=a["id"], slip_no=a["slip_no"], series=a["series"], head=head,
                        kind="Free" if a["kind"] == "free" else "Discount", amount_p=int(a["amount_p"] or 0),
                        by=(a.get("made_by") or "").lower(), approved=words, cls=cls, counted=a["state"] != "rejected",
                        at=a.get("made_at") or "", refund=False))
    return out


def refund_rows(con, d):
    """The cash given back on day d -- the register's own list (clinic_register.desk_refunds). None when unread."""
    try:
        import clinic_register as CR                       # noqa: PLC0415
        rs = CR.desk_refunds(con, d)
    except Exception:                                      # noqa: BLE001
        return None
    DM = _DM()
    out = []
    for r in rs:
        a = con.execute("SELECT * FROM slip_adjust WHERE id=?", (r["id"],)).fetchone()
        a = dict(a) if a is not None else {"state": r.get("state")}
        s = con.execute("SELECT * FROM slip WHERE id=?", (r["slip_id"],)).fetchone()
        s = dict(s) if s is not None else {}
        tender = (a.get("refund_t") or "").lower()
        if r["whole"] and tender == "upi":
            kind = "Refund · UPI"
        else:
            kind = ("Refund" if r["whole"] else "Refund (part)") + ("" if (r["whole"] and not tender) else " · cash")
            try:
                if tender != "upi" and s and DM._paid_mode(con, s) == "upi":
                    kind += " (paid UPI)"
            except Exception:                              # noqa: BLE001
                pass
        if s.get("day") and s["day"] != d:
            kind += " · slip of %s" % dt.date.fromisoformat(s["day"]).strftime("%d-%b")
        heads = [HEAD.get(k, k.title()) for k, p in sorted(r["heads"].items(), key=lambda x: -x[1]) if p]
        words, cls = _approved(con, a)
        out.append(dict(id=r["id"], slip_no=r.get("slip_no"), series=r.get("series") or "", head=" + ".join(heads) or "—",
                        kind=kind, amount_p=int(r["amount_p"] or 0), by=(a.get("made_by") or "").lower(), approved=words,
                        cls=cls, counted=True, at=a.get("made_at") or "", refund=True))
    return out


def day_report(con, d):
    """Everything the page and the evening line say about day d."""
    _SA().ensure(con)
    ids = set()
    b, n = billed(con, d, ids)
    disc = discount_rows(con, d, ids=ids)
    refs = refund_rows(con, d)
    lines = disc + (refs or [])
    lines.sort(key=lambda x: (x["at"], x["id"]))
    dp = sum(x["amount_p"] for x in disc if x["counted"])
    rp = sum(x["amount_p"] for x in (refs or []))
    by = {}
    for x in lines:
        if x["counted"]:
            k = _who_word(con, x["by"])
            p, c = by.get(k, (0, 0))
            by[k] = (p + x["amount_p"], c + 1)
    by.setdefault("you", (0, 0))
    m0 = d[:8] + "01"
    mids = set(ids)
    day = dt.date.fromisoformat(m0)
    while day.isoformat() < d:
        billed(con, day.isoformat(), mids)
        day += dt.timedelta(days=1)
    mdisc = [x for x in discount_rows(con, m0, d, ids=mids) if x["counted"]]
    mref, unread = [], refs is None
    day = dt.date.fromisoformat(m0)
    while day.isoformat() <= d:
        rr = refund_rows(con, day.isoformat())
        if rr is None:
            unread = True
        else:
            mref.extend(rr)
        day += dt.timedelta(days=1)
    try:
        docterz = con.execute("SELECT 1 FROM clinic_day_line WHERE business_date=? LIMIT 1", (d,)).fetchone() is not None
    except Exception:                                      # noqa: BLE001
        docterz = False
    return dict(day=d, billed_p=b, n_slips=n, docterz=docterz, disc=disc, refs=refs, lines=lines, disc_p=dp,
                n_disc=len([x for x in disc if x["counted"]]), ref_p=rp, n_ref=len(refs or []), revenue_p=b - dp - rp,
                by=by, m_disc_p=sum(x["amount_p"] for x in mdisc), m_n_disc=len(mdisc),
                m_ref_p=sum(x["amount_p"] for x in mref), m_n_ref=len(mref), unread=unread,
                waiting=len([x for x in lines if x["cls"] == "wait"]), rejected=len([x for x in lines if x["cls"] == "dim"]))


# ---------------------------------------------------------------- the page
def _by_line(r):
    parts = sorted(r["by"].items(), key=lambda kv: (kv[0] == "you", -kv[1][0]))
    return " · ".join("%s %s%s" % (_esc(k), _rs(p), (" (%d)" % c) if c else "") for k, (p, c) in parts)


def page_html(con, d):
    SA = _SA()
    r = day_report(con, d)
    day = dt.date.fromisoformat(d)
    prev, nxt = (day - dt.timedelta(days=1)).isoformat(), (day + dt.timedelta(days=1)).isoformat()
    out = [STYLE, '<p class="nav"><a href="%s?d=%s">← %s</a> · <b>%s</b> · <a href="%s?d=%s">%s →</a>'
           ' · <a href="/finance/slips/discounts?m=%s">the month page</a> · <span class="sm">your page</span></p>'
           % (PAGE, prev, (day - dt.timedelta(days=1)).strftime("%d-%b"), day.strftime("%A %d-%m"), PAGE, nxt,
              (day + dt.timedelta(days=1)).strftime("%d-%b"), d[:7])]
    notes = []
    if r["waiting"]:
        notes.append('%d waiting for your approval (counted — the patient already paid less) · '
                     '<a href="/finance/slips?s=approve">Chhoot / Radd manzoori</a>' % r["waiting"])
    if r["rejected"]:
        notes.append("%d rejected, not counted" % r["rejected"])
    if r["unread"]:
        notes.append("the refunds could not be read (the register module is not beside this page)")
    if r["n_slips"] and not r["docterz"]:
        notes.append("Docterz not in yet for this day — consultations at the usual fee")
    out.append('<div class="rv-c"><table class="rv">'
               '<tr><td>Billed (slips)</td><td class="n">%s</td></tr>'
               '<tr class="neg"><td>Discounts (%d)</td><td class="n">− %s</td></tr>'
               '<tr class="neg"><td>Refunds (%d)</td><td class="n">− %s</td></tr>'
               '<tr class="tot"><td>Revenue</td><td class="n">%s</td></tr></table>'
               '<p class="sm">%d slip%s billed at their rates%s</p></div>'
               % (_rs(r["billed_p"]), r["n_disc"], _rs(r["disc_p"]), r["n_ref"], _rs(r["ref_p"]), _rs(r["revenue_p"]),
                  r["n_slips"], "" if r["n_slips"] == 1 else "s", "".join(" · " + x for x in notes)))
    body = "".join('<tr class="%s"><td>%s</td><td>%s</td><td>%s</td><td class="n">%s</td><td>%s</td><td>%s</td></tr>' % (
        x["cls"], _esc(x["slip_no"]), _esc(x["head"]), _esc(x["kind"]), _rs(x["amount_p"]), _esc(_who_word(con, x["by"])),
        _esc(x["approved"])) for x in r["lines"])
    out.append('<div class="rv-c"><h2>Discounts and refunds — who and how much</h2><div class="tw"><table class="grid">'
               '<tr><th>Slip</th><th>Head</th><th>Kind</th><th class="n">Amount</th><th>By</th><th>Approved</th></tr>%s</table></div>'
               '<p class="sm" style="margin:8px 0 0"><b>By person:</b> %s</p>'
               '<p class="sm" style="margin:2px 0 0"><b>Month so far:</b> discounts %s (%d) · refunds %s (%d)</p></div>'
               % (body or '<tr><td colspan="6">No discount or refund on this day.</td></tr>', _by_line(r),
                  _rs(r["m_disc_p"]), r["m_n_disc"], _rs(r["m_ref_p"]), r["m_n_ref"]))
    lim = SA.own_limits(con)
    who = [x for x in SA.own_logins(con) if x not in owners(con)]
    whose = (" / ".join(x.title() for x in who) + "'s") if who else "The"
    out.append('<div class="rv-c"><h2>%s own limits (per slip line)</h2><div class="lim">'
               '<div><b>Consultation</b>discount %s · refund %s</div><div><b>X-ray</b>discount %s</div>'
               '<div><b>Procedure</b>discount %s</div></div>'
               '<p class="sm" style="margin:8px 0 0">Within the limit: done at once, and you get a notice. Above it: it waits for you on '
               '<a href="/finance/slips?s=approve">Chhoot / Radd manzoori</a>.</p></div>'
               % (_esc(whose), _rs(lim["consult"]), _rs(lim["refund"]), _rs(lim["xray"]), _rs(lim["proc"])))
    out.append('<p class="sm">A refund is counted on the day the cash went back; a discount on its slip\'s day. '
               'The same lines come to your phone each evening.</p>')
    return "".join(out)


def viewers(con):
    """His page: the owner's logins (desk_money.owner_logins) and anyone named in setting slips.revenue_viewers."""
    out = list(owners(con))
    try:
        r = con.execute("SELECT value FROM setting WHERE key='slips.revenue_viewers'").fetchone()
        out += [x.strip().lower() for x in ((r[0] if r else "") or "").replace(";", ",").split(",") if x.strip()]
    except Exception:                                      # noqa: BLE001
        pass
    return out


@bp.route(PAGE)
def page():
    SL, SA = _SL(), _SA()
    u, err = _U["require"]("checker", "maker", unit=_U["unit"])
    if err:
        return SL._shell("Revenue report", SL._denied(), "en")
    con = _U["db"]()
    SL.ensure(con)
    SA.ensure(con)
    if ((u or {}).get("user") or "").lower() not in viewers(con):
        return SL._shell("Revenue report", SL._denied(), "en")
    d = (request.args.get("d") or "").strip()[:10]
    if not SL._iso_ok(d):
        d = SL._today()
    try:
        body = page_html(con, d)
    except Exception as ex:                                # noqa: BLE001 -- the page never fails: it says so
        body = '<div class="rv-c"><p>This day could not be read (%s). The month page still works: ' \
               '<a href="/finance/slips/discounts">Discounts</a>.</p></div>' % _esc(type(ex).__name__)
    return SL._shell("Revenue report — %s" % dt.date.fromisoformat(d).strftime("%a %d-%b"), body, "en",
                     back="/finance/clinic/money", back_label="← Money")


# ---------------------------------------------------------------- the evening line
def evening_text(r):
    dm = dt.date.fromisoformat(r["day"]).strftime("%d-%m")
    title = "Revenue %s: %s" % (dm, _rs(r["revenue_p"]))
    head = "Discounts %d %s · refunds %d %s · billed %s" % (r["n_disc"], _rs(r["disc_p"]), r["n_ref"], _rs(r["ref_p"]),
                                                                     _rs(r["billed_p"]))
    rows = [x for x in r["lines"] if x["counted"]]
    lines = ["%s %s · %s · slip %s · %s" % (x["kind"].split(" · ")[0], _rs(x["amount_p"]), x["head"], x["slip_no"],
                                                       x["approved"]) for x in rows[:3]]
    if len(rows) > 3:
        lines.append("+ %d more" % (len(rows) - 3))
    if not rows:
        lines.append("No discount or refund.")
    if r["waiting"]:
        lines.append("%d waiting for you" % r["waiting"])
    if r["n_slips"] and not r["docterz"]:
        lines.append("Docterz not in yet — consultations at the usual fee.")
    if r["refs"] is None:
        head += " · refunds not read"
        lines.append("Refunds could not be read — open the page.")
    return title, "\n".join([head] + lines), head


def _push(con, logins, title, body, url, tag):
    if PUSHER is not None:
        return PUSHER(logins, title, body, url, tag)
    try:
        import day_check                                   # noqa: PLC0415 -- his own devices only, only from the live db
        return day_check._s962_push(con, logins, title, body, url, tag)
    except Exception as ex:                                # noqa: BLE001
        return 0, "push: %s" % str(ex)[:80]


def evening(con, d=None, push=True):
    """His evening line for day d (default today), once. Returns words for the log -- never raises on a push."""
    SL = _SL()
    if con.row_factory is None:
        con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    d = d or SL._today()
    now = SL._stamp()
    row = con.execute("SELECT * FROM revenue_evening WHERE day=?", (d,)).fetchone()
    if row is not None and (row["outcome"] not in ("unsent", "quiet") or int(row["tries"] or 0) >= 2):
        return "%s already %s" % (d, row["outcome"])
    tries = int(row["tries"] or 0) if row is not None else 0
    up = ("INSERT INTO revenue_evening (day, at, outcome, tries, body) VALUES (?,?,?,?,?) ON CONFLICT(day) DO UPDATE SET "
          "at=excluded.at, outcome=excluded.outcome, tries=excluded.tries, body=excluded.body")
    if os.environ.get("REVREP_EVENING", "1").strip() == "0":
        outcome, why, summ = "off", "REVREP_EVENING=0", ""
    else:
        r = day_report(con, d)
        hm = SL._now().strftime("%H:%M")
        if r["n_slips"] == 0 and not r["lines"]:
            outcome, why, summ = "quiet", "no slip, no entry", ""
        elif r["n_slips"] and not r["docterz"] and d == SL._today() and "21:00" <= hm < "21:45" and tries == 0:
            return "%s waiting for Docterz (asked again at 21:45)" % d   # nothing written: the 21:45 run sends, with a note
        else:
            title, body, summ = evening_text(r)
            con.execute(up, (d, now, "pushing", tries + 1, summ))  # recorded before the push: a lock after it never sends twice
            con.commit()
            if push:
                sent, why = _push(con, owners(con), title, body, "%s?d=%s" % (PAGE, d), "s1004-%s" % d)
            else:
                sent, why = 0, "no push asked"
            outcome = "sent" if sent else "unsent"
    for _i in (0, 1):                                      # a lock: once more after a breath; the log says what happened
        try:
            con.execute(up, (d, now, outcome, tries + 1, summ))
            con.commit()
            break
        except sqlite3.OperationalError as ex:
            if _i:
                return "%s %s, NOT recorded (%s)" % (d, outcome, str(ex)[:60])
            import time                                    # noqa: PLC0415
            time.sleep(2)
    return "%s %s%s" % (d, outcome, (" (%s)" % why) if why else "")


def main(argv=None):
    import argparse                                        # noqa: PLC0415
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=DB_DEFAULT)
    ap.add_argument("--evening", action="store_true")
    ap.add_argument("--day")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--no-push", action="store_true")
    a = ap.parse_args(argv)
    if not os.path.isfile(a.db):
        print("revenue_report %s: no database at %s" % (VERSION, a.db))
        return 2
    con = sqlite3.connect("file:%s?mode=rw" % a.db, uri=True, timeout=30)
    con.row_factory = sqlite3.Row
    if a.status:
        con.executescript(SCHEMA)
        rows = con.execute("SELECT outcome, COUNT(*) FROM revenue_evening GROUP BY outcome ORDER BY outcome").fetchall()
        print("REVREP %s: %s" % (VERSION, " . ".join("%s %d" % (r[0], r[1]) for r in rows) or "no evening yet"))
        return 0
    if a.evening:
        print("%s revenue_report %s evening %s" % (_SL()._stamp(), VERSION, evening(con, a.day, push=not a.no_push)))
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
