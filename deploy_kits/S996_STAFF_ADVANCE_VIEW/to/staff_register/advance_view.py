#!/usr/bin/env python3
"""
advance_view.py -- v1.0 (kit S996, the parent, S559, 29-Nov-2026; D1143)
THE STAFF-ADVANCE VIEW: before he hands over an advance, what is left of the month's pay.

His words (29-Nov-2026): 14:43 "Staff asks for advance - I need to know the running advances and their updated
attendance and late, overtime etc. to see how much allowance is left in the month, quickly." 15:51 "Absents
amount, Late minutes and overtime fines and allowances should be there to truly assess amount payable. 50 percent
limit to be removed from here." 15:55 "Okay, build" (mock-up v2). 15:57 "overtime is paid".

READ ONLY. Every rupee of a person's month comes from salary_policy.compute(ym) -- the salary sheets' own engine,
pure, running-month aware (cut-off = yesterday). What this page adds is said here, in one place:
  * a RUNNING month counts the days so far: the base and the month's leave allowance are taken for d of n days
    (d = compute's own cut-off day). A closed month is the whole month: every figure is compute's, unchanged.
  * the cuts due this month are the staff ledger's own close dry run (staff_ledger.month_plan + plan_for_staff)
    plus the owner-record manual advances compute already deducts; a closed month is checked against compute's
    adv_ded and a difference is said aloud.
  * Left to give now = earned so far - cuts due (never shown below 0; the shortfall said in red).
  * NO 50 % limit on this page (his word 15:51). The ledger's own ceiling at entry (D331) is unchanged.
Owner only (the register's "salary" capability). Writes nothing anywhere.
"""
import os
import sys
import json
import html
import calendar
import datetime
import urllib.parse

VERSION = "1.1-S996"
LEDGER = "/ledger"
PORTAL = "https://followup.dr-manoj.in/portal"
_MON = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
_MONTHS = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September",
           "October", "November", "December"]
_DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def _esc(x):
    return html.escape(str(x if x is not None else ""), quote=True)


def _r2(x):
    return round(float(x or 0) + 0.0, 2)


def inr(x):
    """Whole rupees, Indian grouping (paise dropped for reading: the view is for a decision, not a payslip)."""
    v = int(round(float(x or 0)))
    neg, s = v < 0, str(abs(v))
    if len(s) > 3:
        head, tail, parts = s[:-3], s[-3:], []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts + [tail])
    return ("-" if neg and v else "") + s


def floor10(x):
    """compute()'s own hand-over rounding (D477): to the last 10 rupees, towards zero."""
    x = round(float(x or 0), 2)
    return float(int(abs(x) / 10) * 10) * (-1.0 if x < 0 else 1.0)


def _today(P):
    return getattr(P, "_TODAY_OVERRIDE", None) or datetime.date.today()


def days_counted(ym, today):
    """(d, n, state): compute()'s own cut-off (yesterday) inside ym. state: 'running' | 'closed' | 'future'."""
    y, m = int(ym[:4]), int(ym[5:7])
    n = calendar.monthrange(y, m)[1]
    cut = today - datetime.timedelta(days=1)
    first, last = datetime.date(y, m, 1), datetime.date(y, m, n)
    if today <= first:
        return 0, n, ("future" if today < first else "running")
    if cut >= last:
        return n, n, "closed"
    return cut.day, n, "running"


def valid_ym(ym):
    try:
        y, m = int(ym[:4]), int(ym[5:7])
        return len(ym) == 7 and ym[4] == "-" and 2020 <= y <= 2100 and 1 <= m <= 12
    except (TypeError, ValueError):
        return False


def money_lines(st, d, n, s, part_time=False, covered=True):
    """One person's month in rupees, line by line, from compute()'s own fields.
    Returns (lines, earned, month_est): lines = [(label, signed rupees, kind)], kind 'base'|'minus'|'plus'|'info'."""
    base = float(st.get("base_full", st.get("base", 0)) or 0)
    frac = (float(d) / n) if n else 0.0
    if not base:                                       # compute's net is 0 with no base: so is everything here
        return [("No base salary on file — nothing is worked out", 0.0, "info")], 0.0, 0.0
    lines = []
    lines.append(("Base for %d of %d days" % (d, n) if d < n else "Base (the whole month)",
                  _r2(base * frac), "base"))
    leave = float(st.get("leave_amt") or 0)
    day = base / float(s.get("day_divisor") or 30.5) if base else 0.0
    offs = float(st.get("offs") or 0)
    # compute()'s own zero rules, by name: part-time staff pay no leave charge (S239); no register and no day
    # present means no leave line. Otherwise a running month takes the leave allowance for the days so far.
    zero = part_time or (not covered and not (st.get("leaves_total") or 0) and not (st.get("present") or 0))
    if zero:
        leave = 0.0
    elif d < n:
        leave = round((float(st.get("leaves_weighted") or 0) - offs * frac) * day, 2)
    allowed = offs * frac
    lt = st.get("leaves_total") or 0
    al = ("%g" % round(allowed, 1)) + (" so far" if d < n else "")
    if part_time:
        lines.append(("Part-time: days not rostered are not absences", 0.0, "info"))
    elif leave > 0:
        lines.append(("Absent %s day%s (leave allowed %s)" % (_g(lt), "" if lt == 1 else "s", al), -leave, "minus"))
    elif leave < 0:
        lines.append(("Leave not used: %s of %s allowed" % (_g(lt), al), -leave, "plus"))
    else:
        lines.append(("Absent %s day%s (within the leave allowed)" % (_g(lt), "" if lt == 1 else "s"), 0.0, "info"))
    late = float(st.get("collect") or 0)
    lm, mk = int(st.get("late_min") or 0), int(st.get("marks") or 0)
    held = float(st.get("held") or 0)
    lab = "Late %d min · %d mark%s" % (lm, mk, "" if mk == 1 else "s")
    if held > 0:
        lab += " (Rs %s more held — cancelled if he improves)" % inr(held)
    lines.append((lab, -late, "minus" if late else "info"))
    pc = float(st.get("prior_collect") or 0)
    if pc:
        lines.append(("Last month's held late charge, collected", -pc, "minus"))
    for key, label in (("fine_uninf", "Fine · absent without telling"), ("fine_exc", "Fine · absences beyond the whole month's allowance")):
        v = float(st.get(key) or 0)
        if v:
            lines.append((label, -v, "minus"))
    for key, dk, label in (("dress_rs", "dress_days", "Fine · uniform"), ("icard_rs", "icard_days", "Fine · I-card")):
        v = float(st.get(key) or 0)
        if v:
            lines.append(("%s %s day%s" % (label, st.get(dk) or 0, "" if (st.get(dk) or 0) == 1 else "s"), -v, "minus"))
    otm, otp, otr = int(st.get("ot_min") or 0), float(st.get("ot_paid") or 0), float(st.get("ot_rs") or 0)
    if otp:
        lines.append(("Overtime %d min" % otm, otp, "plus"))
    elif otr:
        lines.append(("Overtime %d min (not paid: the setting is off)" % otm, 0.0, "info"))
    for key, label, dk in (("night_rs", "Allowance · night duty", None), ("extra_rs", "Allowance · extra duty", "extra_days"),
                           ("outst_rs", "Allowance · outstation", "outst_days")):
        v = float(st.get(key) or 0)
        if v:
            k = st.get(dk) if dk else None
            lines.append((label + ((" %s day%s" % (k, "" if k == 1 else "s")) if k else ""), v, "plus"))
    earned = _r2(sum(v for _l, v, _k in lines))
    month_est = _r2(base - (float(st.get("collect") or 0) + float(st.get("leave_amt") or 0)
                            + float(st.get("fine_uninf") or 0) + float(st.get("fine_exc") or 0)
                            + float(st.get("dress_rs") or 0) + float(st.get("icard_rs") or 0) + pc)
                    + float(st.get("duty_credits") or 0) + otp)
    return lines, earned, month_est


def _g(x):
    try:
        return "%g" % float(x)
    except (TypeError, ValueError):
        return str(x)


def _dmy(iso):
    try:
        dt = datetime.date.fromisoformat(str(iso)[:10])
        return "%d %s %d" % (dt.day, _MON[dt.month], dt.year)
    except (TypeError, ValueError):
        return str(iso or "")


def build(ym, P, L=None):
    """The whole page's figures. P = salary_policy, L = staff_ledger (or None: P._ledger())."""
    today = _today(P)
    d, n, state = days_counted(ym, today)
    out = {"ym": ym, "d": d, "n": n, "state": state, "today": today.isoformat(), "staff": [], "notes": [],
           "given": 0.0, "given_n": 0, "given_staff": 0, "cut_total": 0.0, "plan_ok": False, "version": VERSION}
    if state == "future":
        out["notes"].append("%s has not started." % _MONTHS[int(ym[5:7])])
        return out
    res = P.compute(ym)
    s = res.get("settings") or P.load_settings()
    out["notes"] += [x for x in (res.get("notes") or []) if "has NOT been closed" not in x]
    if L is None:
        L, err = P._ledger()
        if L is None:
            out["notes"].append("The staff ledger could not be read (%s): cuts and running advances are missing." % err)
    plan, rows, lv = None, [], {}
    if L is not None:
        try:
            rows = L.load_ledger()
            plan = L.month_plan(ym)
            if plan.get("error"):
                out["notes"].append("The %s cuts cannot be worked out yet: %s. Running advances show what each "
                                    "would take." % (_MONTHS[int(ym[5:7])], plan["error"]))
                plan = None
            lv = {x["staff"]: x for x in (L.loans_view(rows, ym).get("staff") or [])}
        except Exception as e:                                       # noqa: BLE001
            out["notes"].append("The staff ledger answered %s: cuts may be missing." % type(e).__name__)
    out["plan_ok"] = plan is not None
    out["unpaid_month"] = bool(state == "closed" and plan is not None and not plan.get("closed"))
    given_staff = set()
    for st in res.get("staff") or []:
        name = st["name"]
        pt = name.strip().lower() in (P.dates_only_names(s) if hasattr(P, "dates_only_names") else set())
        lines, earned, month_est = money_lines(st, d, n, s, part_time=pt, covered=bool(res.get("covered", True)))
        cuts, held = [], []
        take = 0.0
        if plan is not None:
            pf = L.plan_for_staff(name, plan, rows)
            for ln in pf["lines"]:
                (held if ln.get("held") else cuts).append((ln["what"], float(ln["rs"])))
            take = float(pf["take"])
        elif name in lv:
            for t in lv[name]["tranches"]:
                if t["open"] and t.get("due_this_month"):
                    cuts.append(("advance of %s (what the Loans page says falls due)" % _dmy(t["date"]),
                                 float(t["due_this_month"])))
                    take += float(t["due_this_month"])
        m_adv = float(st.get("manual_adv") or 0)
        if m_adv:
            cuts.append(("owner-record advance (this month's list)", m_adv))
        cut = _r2(take + m_adv)
        check = ""
        if plan is not None and plan.get("closed"):
            # a CLOSED ledger month: the salary sheet's own cut (every approved recovery stamped to the month,
            # a late collection too) is the figure; the close's lines are its breakdown, the rest named.
            want = _r2(st.get("adv_ded_full", st.get("adv_ded", 0)))
            if abs(want - cut) >= 0.5:
                cuts.append(("other recoveries stamped to %s (as the salary sheet cuts them)" % _MONTHS[int(ym[5:7])],
                             _r2(want - cut)))
                check = ("The salary sheet cuts Rs %s for %s; the ledger's close rows add to Rs %s — the difference "
                         "is shown as its own line." % (inr(want), _MONTHS[int(ym[5:7])], inr(cut)))
                cut = want
        left = floor10(earned - cut) if st.get("base_full", st.get("base")) else 0.0
        for a in st.get("advances_month") or []:
            out["given"] += float(a.get("amount") or 0)
            out["given_n"] += 1
            given_staff.add(name)
        tr = [t for t in (lv.get(name, {}).get("tranches") or []) if t.get("open")]
        pend = int(lv.get(name, {}).get("pending") or 0)
        priv = st.get("priv") or {}
        out["staff"].append({
            "name": name, "base": float(st.get("base_full", st.get("base", 0)) or 0), "lines": lines,
            "earned": earned, "month_est": month_est, "cuts": cuts, "held": held, "cut": cut, "left": left,
            "check": check, "tranches": tr, "pending": pend, "present": st.get("present"),
            # S996 second look: only a CLOSED ledger month knows what his private page pays him ("paid");
            # before the close the dry run already cuts the instalment, so nothing is added aside.
            "reserve": float(priv.get("paid") or 0) if isinstance(priv, dict) and priv.get("paid") is not None else 0.0,
            "exempt": bool(st.get("exempt")), "no_base": not st.get("base_full", st.get("base")), "part_time": pt})
        out["cut_total"] += cut
    out["given_staff"] = len(given_staff)
    return out


# ---------------------------------------------------------------- page ---------------------------------------
_CSS = """
*{box-sizing:border-box} body{margin:0;background:#0f2233;color:#eaf2fa;font-family:Inter,Segoe UI,system-ui,Arial,sans-serif;font-size:15px;line-height:1.45}
.w{max-width:640px;margin:0 auto;padding:16px 14px 28px;display:flex;flex-direction:column;gap:12px}
a{color:#8fc3ff} .top{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}
.pill{display:inline-flex;align-items:center;gap:6px;background:#16324a;border:1px solid #274b66;color:#eaf2fa;text-decoration:none;font-weight:600;font-size:14px;padding:10px 14px;border-radius:999px;min-height:44px}
.pill.blue{background:#2563eb;border-color:#2563eb;color:#fff;font-weight:700}
.muted{color:#9fb6cc;font-size:13px} h1{margin:4px 0 2px;font-size:23px;font-weight:800;color:#fff} h2{margin:0 0 6px;font-size:16px}
.tiles{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
.tile,.card{background:#16324a;border:1px solid #274b66;border-radius:14px;padding:12px 14px}
.tile .v{font-size:20px;font-weight:800;margin-top:2px}
a.card{display:block;text-decoration:none;color:#eaf2fa} a.card.red{border-color:#f87171}
.row{display:flex;justify-content:space-between;align-items:baseline;gap:8px}
.nm{font-size:17px;font-weight:700} .big{font-size:20px;font-weight:800}
.g{color:#4ade80} .r{color:#f87171} .rm{color:#fca5a5} .pm{color:#86efac} .y{color:#fcd34d}
.left{background:#13402f;border:1px solid #22c55e;border-radius:14px;padding:14px}
.left.red{background:#3b1717;border-color:#f87171}
.grid{display:grid;grid-template-columns:minmax(0,1.7fr) minmax(0,1fr);gap:6px 10px;font-size:14px}
.grid .a{text-align:right;font-variant-numeric:tabular-nums} .tot{font-weight:800;border-top:1px solid #274b66;padding-top:7px}
input[type=number]{flex:1;min-width:0;font-size:22px;font-weight:700;padding:10px 12px;border-radius:10px;border:1px solid #3b6a8c;background:#0f2233;color:#fff;min-height:48px;font-family:inherit}
.q{background:#0f2233;color:#eaf2fa;border:1px solid #3b6a8c;border-radius:999px;padding:8px 14px;font-size:14px;min-height:44px;cursor:pointer;font-family:inherit}
.give{display:inline-flex;align-items:center;justify-content:center;gap:8px;background:#2563eb;color:#fff;text-decoration:none;font-weight:700;font-size:16px;padding:12px 16px;border-radius:999px;min-height:48px}
.tr{border-top:1px solid #274b66;padding-top:8px;margin-top:8px}
.note{background:#3a2f12;border:1px solid #b88a1b;border-radius:10px;padding:8px 12px;font-size:13.5px}
"""
_SVG_HOME = ('<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" '
             'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 11l9-7 9 7"></path>'
             '<path d="M5 10v10h14V10"></path></svg>')
_SVG_BACK = ('<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" '
             'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 18l-6-6 6-6"></path></svg>')
_SVG_PLUS = ('<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" '
             'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14"></path><path d="M5 12h14">'
             '</path></svg>')
_SVG_LIST = ('<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" '
             'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 6h16"></path><path d="M4 12h16">'
             '</path><path d="M4 18h10"></path></svg>')


def _shell(title, body):
    return ("<!doctype html><html lang='en'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'><title>%s</title><style>%s</style>"
            "</head><body><div class='w'>%s</div></body></html>" % (_esc(title), _CSS, body))


def _when(out):
    t = datetime.date.fromisoformat(out["today"])
    head = "%s %d %s" % (_DAYS[t.weekday()], t.day, _MON[t.month])
    if out["state"] == "running":
        return "%s · %d of %d days counted (to yesterday)" % (head, out["d"], out["n"])
    return "%s · the whole month" % head


def _ym_shift(ym, k):
    y, m = int(ym[:4]), int(ym[5:7]) + k
    while m < 1:
        y, m = y - 1, m + 12
    while m > 12:
        y, m = y + 1, m - 12
    return "%04d-%02d" % (y, m)


def _short(p):
    bits = []
    for lab, v, k in p["lines"][1:]:
        if k == "minus" and v:
            bits.append("%s − Rs %s" % (lab.split(" (")[0], inr(-v)))
        elif k == "plus" and v:
            bits.append("%s + Rs %s" % (lab.split(" (")[0], inr(v)))
    return " · ".join(bits[:4]) or "No charge and no allowance so far"


def page_main(out, prefix="/register"):
    ym = out["ym"]
    mw = "%s %s" % (_MONTHS[int(ym[5:7])], ym[:4])
    b = ["<div class='top'><a class='pill blue' href='%s'>%s Portal</a>"
         "<a class='pill' href='%s/salary?ym=%s'>Salary desk</a></div>" % (PORTAL, _SVG_HOME, prefix, ym)]
    b.append("<div><h1>Staff advances</h1><div class='muted'>%s · %s · %s</div></div>"
             % (_esc(mw), "running month" if out["state"] == "running" else "closed month", _esc(_when(out))))
    b.append("<div class='muted'><a href='%s/salary/advances?ym=%s'>‹ %s</a> &nbsp; <a href='%s/salary/advances?ym=%s'>%s ›</a></div>"
             % (prefix, _ym_shift(ym, -1), _MON[int(_ym_shift(ym, -1)[5:7])], prefix, _ym_shift(ym, 1),
                _MON[int(_ym_shift(ym, 1)[5:7])]))
    for nt in out["notes"]:
        b.append("<div class='note'>%s</div>" % _esc(nt))
    if out.get("unpaid_month"):
        b.append("<div class='note'>%s has ended and its ledger close has not run yet: 'left to give' here is the "
                 "pay still due for %s, not room for a new advance. The running month is one tap on ›.</div>"
                 % (_MONTHS[int(ym[5:7])], _MONTHS[int(ym[5:7])]))
    if out["state"] == "future":
        return _shell("Staff advances", "".join(b))
    b.append("<div class='tiles'><div class='tile'><div class='muted'>Advances given in %s</div><div class='v'>Rs %s</div>"
             "<div class='muted'>%d advance%s · %d staff</div></div>"
             "<div class='tile'><div class='muted'>Cut at the %s close</div><div class='v'>Rs %s</div>"
             "<div class='muted'>this month's + instalments</div></div></div>"
             % (_MON[int(ym[5:7])], inr(out["given"]), out["given_n"], "" if out["given_n"] == 1 else "s",
                out["given_staff"], _MON[int(ym[5:7])], inr(out["cut_total"])))
    b.append("<div class='muted'>Tap a name to see the detail%s.</div>"
             % (" and to give an advance" if out["state"] == "running" else ""))
    for p in out["staff"]:
        red = p["left"] <= 0 and not p["no_base"]
        href = "%s/salary/advances?ym=%s&amp;staff=%s" % (prefix, ym, urllib.parse.quote(p["name"]))
        ntr = len(p["tranches"])
        if p["no_base"]:
            foot = "<span class='y'>No base salary on file</span>"
        elif p["left"] < 0:
            foot = ("<span class='rm'>Cuts due (Rs %s) are more than earned so far (Rs %s)</span>"
                    % (inr(p["cut"]), inr(p["earned"])))
        else:
            foot = ("Earned so far <b>Rs %s</b> · cut in %s Rs %s · %s"
                    % (inr(p["earned"]), _MON[int(ym[5:7])], inr(p["cut"]),
                       ("%d running advance%s" % (ntr, "" if ntr == 1 else "s")) if ntr else "no running advance"))
        b.append("<a class='card%s' href='%s'><div class='row'><div class='nm'>%s</div><div style='text-align:right'>"
                 "<div class='muted' style='font-size:11px'>left to give now</div><div class='big %s'>Rs %s</div></div></div>"
                 "<div class='muted' style='margin-top:6px'>%s</div><div style='font-size:13px;margin-top:4px'>%s</div></a>"
                 % (" red" if red else "", href, _esc(p["name"]), "r" if red else "g", inr(max(0, p["left"])),
                    _esc(_short(p)), foot))
    b.append("<div class='muted' style='line-height:1.5'><b style='color:#eaf2fa'>Earned so far</b> = base for the days "
             "so far, less absent days, late minutes and fines, plus overtime and allowances (extra duty, night duty, "
             "outstation) — the salary sheet's own rules, the leave allowance counted for the days so far. "
             "<b style='color:#eaf2fa'>Left to give now</b> = earned so far − everything the %s close will cut "
             "(this month's advances and instalments due). No 50%% limit on this page. View %s · nothing is written.</div>"
             % (_MON[int(ym[5:7])], VERSION))
    return _shell("Staff advances — %s" % mw, "".join(b))


def page_person(out, name, prefix="/register"):
    ym = out["ym"]
    p = next((x for x in out["staff"] if x["name"] == name), None)
    back = "%s/salary/advances?ym=%s" % (prefix, ym)
    if p is None:
        return _shell("Not found", "<a class='pill' href='%s'>%s All staff</a><div class='note'>No such staff in %s.</div>"
                      % (back, _SVG_BACK, _esc(ym)))
    mn = _MON[int(ym[5:7])]
    running = out["state"] == "running"
    b = ["<div class='top'><a class='pill' href='%s'>%s All staff</a><div class='muted'>%s</div></div>"
         % (back, _SVG_BACK, _esc(_when(out)))]
    b.append("<div><h1>%s</h1><div class='muted'>Base salary Rs %s · %s %s%s</div></div>"
             % (_esc(p["name"]), inr(p["base"]), _MONTHS[int(ym[5:7])], ym[:4], " so far" if running else ""))
    for nt in out["notes"]:
        b.append("<div class='note'>%s</div>" % _esc(nt))
    if p["check"]:
        b.append("<div class='note'>%s</div>" % _esc(p["check"]))
    red = p["left"] <= 0 or p["no_base"]
    if p["reserve"]:
        b.append("<div class='note'>Left to give includes Rs %s that his private loan page pays him this month.</div>"
                 % inr(p["reserve"]))
    rows = "<div>Earned so far (below)</div><div class='a'>Rs %s</div>" % inr(p["earned"])
    for what, rs in p["cuts"]:
        rows += "<div>− %s</div><div class='a'>Rs %s</div>" % (_esc(what), inr(rs))
    for what, rs in p["held"]:
        rows += "<div class='muted'>%s</div><div class='a muted'>Rs %s</div>" % (_esc(what), inr(rs))
    short = ("<div class='rm' style='margin-top:8px;font-size:14px'>The cuts are Rs %s more than he has earned so far.</div>"
             % inr(-p["left"])) if p["left"] < 0 else ""
    b.append("<div class='left%s'><div style='font-size:13px;font-weight:600' class='%s'>LEFT TO GIVE NOW</div>"
             "<div style='font-size:34px;font-weight:800;margin:2px 0 8px' class='%s'>Rs %s</div>"
             "<div class='grid'>%s</div>%s</div>"
             % (" red" if red else "", "rm" if red else "pm", "r" if red else "g", inr(max(0, p["left"])), rows, short))
    if p["pending"]:
        b.append("<div class='note'>%d advance%s waiting for approval in the ledger — not counted above.</div>"
                 % (p["pending"], "" if p["pending"] == 1 else "s"))
    if running and not p["no_base"]:
        left0 = int(round(p["left"]))
        q = urllib.parse.quote(p["name"])
        b.append("<div class='card' style='display:flex;flex-direction:column;gap:10px'>"
                 "<label for='give' style='font-size:15px;font-weight:700'>If I give now</label>"
                 "<div style='display:flex;align-items:center;gap:8px'><span class='muted' style='font-size:18px'>Rs</span>"
                 "<input id='give' type='number' inputmode='numeric' min='0' step='500' value='%d'></div>"
                 "<div style='display:flex;gap:8px;flex-wrap:wrap'>%s</div>"
                 "<div>Left after: <b id='la'></b></div><div id='lm' style='font-size:14px'></div>"
                 "<a id='gv' class='give' href='%s/?staff=%s&amp;category=ADVANCE_ISSUE'>%s <span id='gt'>Give now</span></a>"
                 "<div class='muted' style='font-size:12px'>Opens New entry with %s and the amount filled in — there you "
                 "choose all from %s or instalments.</div></div>"
                 % (min(3000, max(0, left0)) if left0 > 0 else 0,
                    "".join("<button type='button' class='q' data-v='%d'>%s</button>" % (v, inr(v))
                            for v in (1000, 2000, 3000, 5000)),
                    LEDGER, q, _SVG_PLUS, _esc(p["name"]), mn))
        b.append("<script>(function(){var L=%d,N=%s,B=%s;var i=document.getElementById('give');"
                 "function f(n){return Number(n).toLocaleString('en-IN');}"
                 "function d(){var g=Math.max(0,parseInt(i.value,10)||0),l=L-g,la=document.getElementById('la'),"
                 "lm=document.getElementById('lm');la.textContent=l<0?'Rs 0 (Rs '+f(-l)+' short)':'Rs '+f(l);"
                 "la.className=l<0?'r':'g';if(g>L){lm.textContent='More than he has earned so far — it would run into the next month\\u2019s pay.';"
                 "lm.className='rm';}else{lm.textContent=g?'Covered by what he has earned so far.':'';lm.className='pm';}"
                 "document.getElementById('gt').textContent='Give Rs '+f(g)+' now';"
                 "document.getElementById('gv').href=B+'/?staff='+encodeURIComponent(N)+'&amount='+g+'&category=ADVANCE_ISSUE';}"
                 "i.addEventListener('input',d);Array.prototype.forEach.call(document.querySelectorAll('button.q'),"
                 "function(x){x.addEventListener('click',function(){i.value=x.getAttribute('data-v');d();});});d();})();</script>"
                 % (left0, json.dumps(p["name"]).replace("</", "<\\/"), json.dumps(LEDGER)))
    rows = ""
    for lab, v, k in p["lines"]:
        cls = {"minus": "rm", "plus": "pm"}.get(k, "")
        sign = "− " if v < 0 else ("+ " if (v > 0 and k != "base") else "")
        rows += "<div class='%s'>%s</div><div class='a %s'>%sRs %s</div>" % (cls, _esc(lab), cls, sign, inr(abs(v)))
    rows += "<div class='tot'>Earned so far</div><div class='a tot'>Rs %s</div>" % inr(p["earned"])
    est = ""
    if running and abs(p["month_est"] - p["earned"]) >= 1:
        est = ("<div class='muted' style='margin-top:10px'>Present %s days so far. If the rest of %s has no absence "
               "and no late: <b style='color:#eaf2fa'>about Rs %s</b> for the month, before cuts.</div>"
               % (_esc(p["present"]), mn, inr(p["month_est"])))
    b.append("<div class='card'><h2>Earned so far — line by line</h2><div class='muted' style='margin-bottom:8px'>"
             "The salary sheet's own rules · %s</div><div class='grid'>%s</div>%s</div>"
             % ("to yesterday" if running else "the whole month", rows, est))
    tr = ""
    for t in p["tranches"]:
        nxt = ("%s Rs %s" % (_MON[int(t["next_month"][5:7])], inr(t["next_amount"]))) if t.get("next_month") and t.get("next_amount") else ""
        tr += ("<div class='tr'><div class='row'><b>%s · Rs %s%s</b><span>left Rs %s</span></div>"
               "<div class='muted' style='margin-top:2px'>%s%s</div></div>"
               % (_esc(_dmy(t["date"])), inr(t["amount"]), " · special" if t.get("special") else "", inr(t["balance"]),
                  _esc(t.get("how") or ""), (" · next: " + _esc(nxt)) if nxt else ""))
    b.append("<div class='card'><h2>Running advances</h2>%s<a class='pill' style='margin-top:12px' href='%s/statement?staff=%s'>"
             "%s Full statement</a></div>"
             % (tr or "<div class='muted'>No running advance.</div>", LEDGER, urllib.parse.quote(p["name"]), _SVG_LIST))
    return _shell("%s — before you give an advance" % p["name"], "".join(b))


def render(ym, staff, P, L=None, prefix="/register"):
    """(html, status). ym '' = this month."""
    today = _today(P)
    if not ym:
        ym = today.strftime("%Y-%m")
        try:                                    # until the last month's ledger close has run, open on that month
            LL = L or P._ledger()[0]
            nx = LL.next_close_month() if LL is not None else ""
            if valid_ym(nx) and nx < ym:
                ym = nx
        except Exception:                       # noqa: BLE001
            pass
    ym = ym.strip()
    if not valid_ym(ym):
        return "Month must be YYYY-MM.", 400
    out = build(ym, P, L)
    if staff:
        return page_person(out, staff, prefix), 200
    return page_main(out, prefix), 200


if __name__ == "__main__":
    print("advance_view", VERSION, "-- a module of the Staff Register; it has no command line.")
