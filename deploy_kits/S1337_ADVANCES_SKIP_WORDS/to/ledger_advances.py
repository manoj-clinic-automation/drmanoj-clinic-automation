"""ledger_advances.py -- S1335_ADVANCES_PAGE (the parent, S704, 14-Dec-2026; the owner's FINAL 15:03 IST on mock-up
7wQcypNMGtY7ri5oDXY4Cm). The Staff Ledger's Advances page, one person at a time:
  * a name strip at the top (open count each; 'All' = the old page, /ledger/advances?view=all);
  * the person: 'Owed: Loan A 1.66 + Loan B 1.80' (lakhs) and what the next close will cut from which salary;
  * recent advances (open), newest first, each with Change repayment / Cancel -- wrong entry while nothing is cut;
  * Loan A (with interest): each month = principal + interest, principal left (and after the coming cut), the months of
    this financial year (paid . skipped . held . due), a two-tap 'Skip <month>', and 'collect for a closed month' folded;
  * Loan B (interest-free, waiting behind Loan A): one line;
  * cleared advances folded.
READ ONLY: every figure comes from the ledger's own functions (loans_view, the close's dry run); every button posts to the
ledger's existing routes (/repay, /contra, /skip-month, /late-collect). Nothing here writes."""
import datetime
import math
from html import escape as _e

VERSION = "S1337"
LAKH = 100000


def _lakh(v):
    return "%.2f" % (int(v) / float(LAKH))


def _rs(v):
    """Indian grouping: Rs 1,66,000."""
    v = int(v); neg = v < 0; s = str(abs(v))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:]); head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return ("Rs -" if neg else "Rs ") + s


def _mw(ns, ym):
    return ns["_month_words"](ym)


def _mshort(ym):
    try:
        return datetime.date(int(ym[:4]), int(ym[5:7]), 1).strftime("%b")
    except Exception:                                    # noqa: BLE001
        return ym


def _mplus(ym, n):
    y, m = int(ym[:4]), int(ym[5:7]) - 1 + n
    y += m // 12
    return "%04d-%02d" % (y, m % 12 + 1)


def _dmy(d):
    try:
        return datetime.date.fromisoformat(d[:10]).strftime("%d %b %Y")
    except Exception:                                    # noqa: BLE001
        return d or ""


def _fy_months(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    start = y if m >= 4 else y - 1
    return ["%04d-%02d" % (start + (i >= 9), (i + 3) % 12 + 1) for i in range(12)]


def classify(view_staff):
    """Split one person's tranches: loans A (interest), loans B (interest-free, waiting behind A), advances, cleared."""
    tr = view_staff["tranches"]
    has_a = any(t["open"] and t["interest"] for t in tr)
    a = [t for t in tr if t["open"] and t["interest"]]
    b = [t for t in tr if t["open"] and not t["interest"] and t["lane"] == "waterfall" and has_a]
    taken = {t["id"] for t in a + b}
    adv = sorted([t for t in tr if t["open"] and t["id"] not in taken], key=lambda t: t["date"], reverse=True)
    done = sorted([t for t in tr if not t["open"]], key=lambda t: t["date"], reverse=True)
    return a, b, adv, done


def label(lst, letter):
    return [("Loan %s" % letter) if len(lst) == 1 else ("Loan %s%d" % (letter, i + 1)) for i in range(len(lst))]


def loan_months(ns, loan_id, rows, fy_list, close_month):
    """Each month of the financial year for one loan: paid / skipped / held / old book / due / '' (future or nothing)."""
    paid, held = set(), set()
    for r in rows:
        if r.get("contra_of") != loan_id or r.get("status") != "APPROVED":
            continue
        m = r.get("closed_month") or (r.get("date_from") or "")[:7]
        if r["category"] == "ADVANCE_INSTALMENT" and int(r.get("amount") or 0) != 0:
            paid.add(m)
        elif r["category"] == "CAPACITY_HOLD" and ns["hold_whole"](r):
            held.add(m)
    first = min(paid) if paid else close_month
    out = []
    for m in fy_list:
        skipped = False
        try:
            skipped = bool(ns["is_skipped"](loan_id, m, rows) or ns["is_deferred"](loan_id, m, rows))
        except Exception:                                # noqa: BLE001
            pass
        if m in paid:
            st = "paid"
        elif skipped:
            st = "skipped"
        elif m in held:
            st = "held"
        elif m == close_month:
            st = "due"
        elif m < first:
            st = "old"
        else:
            st = ""
        out.append((m, st))
    return out


def due_line(ns, d, close_month, a, alab, b, blab, adv):
    """What the next close will cut, from which salary, in parts: advances together, each loan by its name (interest inside)."""
    nxt = _mplus(close_month, 1)
    intr = ns["INTEREST_RS"]
    parts = []
    adv_due = sum(int(t["due_this_month"] or 0) for t in adv)
    if adv_due:
        parts.append((adv_due, "advance"))
    for t, lb in list(zip(a, alab)) + list(zip(b, blab)):
        v = int(t["due_this_month"] or 0)
        if t["interest"] and v and not t.get("held_now") and v <= int(t["instalment"]) - intr:
            v += intr                                    # the close's dry run counts the interest row apart
        if v:
            parts.append((v, lb))
    tot = sum(v for v, _ in parts)
    sal, paid = _mw(ns, close_month).split()[0], _mw(ns, nxt).split()[0]
    if not tot:
        return "Nothing is due from %s salary (paid in %s)." % (sal, paid)
    return ("%s salary (paid in %s) will have <b>%s</b> cut = %s"
            % (sal, paid, _rs(tot), " + ".join("%s %s" % (_rs(v), w) for v, w in parts)))


def _sched_words(ns, t, issue):
    sch = ns["advance_schedule"](issue) or []
    if t["lane"] == "schedule" and sch:
        amts = {int(e["amount"]) for e in sch}
        if len(amts) == 1:
            if len(sch) == 1:
                return "All from <b>%s</b> salary" % _mw(ns, sch[0]["month"])
            return ("%s a month · from <b>%s to %s salaries</b>"
                    % (_rs(sch[0]["amount"]), _mw(ns, sch[0]["month"]).split()[0], _mw(ns, sch[-1]["month"])))
        return " · ".join("%s %s" % (_mshort(e["month"]), _rs(e["amount"])) for e in sch) + " (salaries)"
    if t["lane"] == "quota":
        am = t.get("against_month") or ""
        return "All from <b>%s</b> salary" % _mw(ns, am) if len(am) == 7 else "All from one month's salary"
    return "%s a month from salary" % _rs(t["instalment"])


BTN = "margin:0;width:auto;font-size:13px;font-weight:700;border-radius:8px;padding:10px 12px;display:inline-block;text-decoration:none;cursor:pointer;"


def _buttons(ns, issue, rows, back):
    try:
        ok, _ = ns["s995_can_change"](issue, rows)
    except Exception:                                    # noqa: BLE001
        ok = False
    if not ok:
        return ""
    P, iid, b = ns["URL_PREFIX"], _e(issue["id"]), _e(back, quote=True)
    return ("<div style='display:flex;gap:8px;flex-wrap:wrap;padding-top:2px'>"
            "<a href='%s/repay/%s?back=%s' style='%sbackground:#1D5B8C;color:#fff'>Change repayment</a>"
            "<form method='post' action='%s/contra' style='display:inline;margin:0'>"
            "<input type='hidden' name='id' value='%s'>"
            "<input type='hidden' name='narration' value='wrong entry (cancelled from the advance card)'>"
            "<input type='hidden' name='back' value='%s'>"
            "<button style='%sbackground:#fff;color:#B23A2E;border:1px solid #B23A2E'>Cancel — wrong entry</button></form></div>"
            % (P, iid, b, BTN, P, iid, b, BTN))


CARD = "background:#fff;border:1px solid %s;border-radius:12px;padding:10px 12px;display:flex;flex-direction:column;gap:6px;"
CAP = "font-size:11px;font-weight:800;letter-spacing:.1em;text-transform:uppercase;padding:4px 2px 0;color:%s"
CELL = {"paid": ("#E2F0EB", "#0E6E5C", "✓"), "skipped": ("#FBECEA", "#B23A2E", "skipped"), "held": ("#FBF5E8", "#7A520A", "held"),
        "due": ("#fff", "#1D5B8C", "due"), "old": ("#F4F6F5", "#5B6661", "old book"), "": ("#fff", "#5B6661", "")}


def render(ns, pick=None, back_base=None):
    """The page body (HTML) for one person. ns = the ledger module's globals."""
    rows = ns["load_ledger"]()
    close_month = ns["next_close_month"](rows)
    view = ns["loans_view"](rows, close_month)
    people = [d for d in view["staff"] if any(t["open"] for t in d["tranches"]) or d.get("pending")]
    P = ns["URL_PREFIX"]
    if not people:
        return "<p>No open advances.</p>"
    names = [d["staff"] for d in people]
    if pick not in names:
        pick = names[0]
    d = next(x for x in people if x["staff"] == pick)
    a, b, adv, done = classify(d)
    alab, blab = label(a, "A"), label(b, "B")
    back = "%s/advances?staff=%s" % (P, pick)
    h = ["<div style='background:#F4F6F5;color:#161C1A;font-family:Inter,system-ui,sans-serif;border-radius:14px;"
         "padding:14px 12px 20px;max-width:520px;margin:0 auto;display:flex;flex-direction:column;gap:10px'>"]
    h.append("<div style='display:flex;justify-content:space-between;align-items:baseline;padding:0 2px'>"
             "<b style='font-size:18px'>Staff advances</b><span style='font-size:12px;color:#5B6661'>%s</span></div>"
             % datetime.date.today().strftime("%d-%b-%Y"))
    chips = []
    for x in people:
        n = sum(1 for t in x["tranches"] if t["open"])
        on = x["staff"] == pick
        chips.append("<a href='%s/advances?staff=%s' style='font-size:12px;font-weight:%s;border-radius:999px;padding:8px 12px;"
                     "text-decoration:none;%s'>%s · %d</a>"
                     % (P, _e(x["staff"], quote=True), 700 if on else 600,
                        "background:#161C1A;color:#fff" if on else "background:#fff;color:#3B4642;border:1px solid #D9DFDB",
                        _e(x["staff"]), n))
    chips.append("<a href='%s/advances?view=all' style='font-size:12px;font-weight:600;border-radius:999px;padding:8px 12px;"
                 "text-decoration:none;background:#fff;color:#3B4642;border:1px solid #D9DFDB'>All</a>" % P)
    h.append("<div style='display:flex;gap:6px;flex-wrap:wrap'>%s</div>" % "".join(chips))
    if a or b:
        owed = " + ".join("<b>%s %s</b>" % (lb, _lakh(t["balance"])) for t, lb in list(zip(a, alab)) + list(zip(b, blab)))
    else:
        owed = "<b>%s</b> in advances" % _rs(sum(t["balance"] for t in adv))
    h.append("<div style='%s'><span style='font-size:16px;font-weight:800'>%s</span>"
             "<div style='font-size:14px'>Owed: %s</div><div style='font-size:13px;color:#3B4642'>%s</div></div>"
             % (CARD % "#D9DFDB", _e(pick), owed, due_line(ns, d, close_month, a, alab, b, blab, adv)))
    if d.get("pending"):
        h.append("<div style='%s'><span style='font-size:13px'><b>%d advance(s) waiting for approval</b> — "
                 "<a href='%s/pending' style='color:#1D5B8C'>open Pending</a></span></div>" % (CARD % "#B23A2E", d["pending"], P))
    issues = {r["id"]: r for r in rows if r.get("category") == "ADVANCE_ISSUE"}
    if adv:
        h.append("<div style='%s'>Recent advances · open</div>" % (CAP % "#1D5B8C"))
        for t in adv:
            iss = issues.get(t["id"], {})
            sp = " · special" if t["special"] else ""
            cut = int(t["recovered"])
            st = ("Nothing cut yet · %s left" % _rs(t["balance"])) if not cut else ("%s cut so far · %s left" % (_rs(cut), _rs(t["balance"])))
            owe = ""
            if t.get("app_owed"):
                owe = ("<div style='font-size:12px'><b style='color:#B23A2E'>Application owed</b> — "
                       "<a href='%s/application/%s' style='color:#1D5B8C'>attach it</a></div>" % (P, _e(t["id"])))
            h.append("<div style='%s'><div style='display:flex;justify-content:space-between;align-items:baseline'>"
                     "<span style='font-size:15px;font-weight:800'>%s</span><span style='font-size:12px;color:#5B6661'>%s%s</span></div>"
                     "<div style='font-size:13px'>%s</div><div style='font-size:12px;color:#5B6661'>%s</div>%s%s</div>"
                     % (CARD % "#CFE0F2", _rs(t["amount"]), _dmy(t["date"]), sp, _sched_words(ns, t, iss), st, owe,
                        _buttons(ns, iss, rows, back)))
    if a or b:
        h.append("<div style='%s'>Long-term</div>" % (CAP % "#7A520A"))
    fy = _fy_months(close_month)
    for t, lb in zip(a, alab):
        inst = int(t["instalment"])
        intr = ns["INTEREST_RS"]
        prin = max(inst - intr, 0)
        bal = int(t["balance"])
        coming = int(t["due_this_month"] or 0)
        cut_p = (coming if coming <= prin else coming - intr) if (coming and not t.get("held_now")) else 0
        after = bal - cut_p
        months = int(math.ceil(bal / float(prin))) if prin else 0
        cells, skipped, skipped_old, held = [], [], [], []
        for m, stt in loan_months(ns, t["id"], rows, fy, close_month):
            bg, fg, word = CELL[stt]
            bd = "border:1px solid %s;" % ("#1D5B8C" if stt == "due" else "#D9DFDB") if stt in ("due", "") else ""
            cells.append("<div style='border-radius:6px;padding:4px 0;background:%s;color:%s;%sfont-weight:%s'>%s%s</div>"
                         % (bg, fg, bd, 700 if stt in ("paid", "skipped", "held", "due") else 400, _mshort(m),
                            ("<br>" + word) if word else ""))
            if stt == "skipped":                         # S1337: the old book's skip apart from this ledger's own
                try:
                    mine = bool(ns["is_deferred"](t["id"], m, rows))
                except Exception:                        # noqa: BLE001
                    mine = True
                (skipped if mine else skipped_old).append(_mw(ns, m).split()[0])
            if stt == "held":
                held.append(_mw(ns, m).split()[0])
        used = [m for m in ns["fy_defer_months"](pick, close_month, rows) if m != close_month]
        free_left = max(ns["DEFERS_FREE_FY"] - len(used), 0)
        notes = []
        if skipped_old:
            notes.append("Skipped: <b>%s</b> (old book)." % ", ".join(skipped_old))
        if skipped:
            notes.append("Skipped: <b>%s</b> (%d of %d free skips used)." % (", ".join(skipped), len(used), ns["DEFERS_FREE_FY"]))
        if held:
            notes.append("Held: <b>%s</b> — the salary could not carry it; no interest, the loan runs a month longer." % ", ".join(held))
        if not notes:
            notes.append("No month skipped or held this year.")
        skip_html = ""
        try:
            can_skip = bool(ns["skip_month_lines"](pick, close_month, rows))
        except Exception:                                # noqa: BLE001
            can_skip = False
        if can_skip:
            pen = free_left <= 0
            skip_html = ("<details><summary style='%sbackground:#fff;color:#7A520A;border:1px solid #A9730E;list-style:none'>Skip %s</summary>"
                         "<form method='post' action='%s/skip-month' style='display:flex;flex-direction:column;gap:6px;margin-top:8px'>"
                         "<input type='hidden' name='staff' value='%s'><input type='hidden' name='month' value='%s'>"
                         "<span style='font-size:12px;color:#3B4642'>Nothing is cut from %s salary on his long-term loans; each runs a month longer. %s</span>"
                         "<input name='reason' placeholder='reason (required)' required style='padding:8px;border:1px solid #C9D2CC;border-radius:8px;background:#fff;color:#161C1A;font-size:14px;width:100%%;box-sizing:border-box'>"
                         "%s<button style='%sbackground:#A9730E;color:#fff;border:0'>Skip %s — confirm</button></form></details>"
                         % (BTN, _mw(ns, close_month).split()[0], P, _e(pick, quote=True), close_month, _mw(ns, close_month),
                            ("%d free skip%s left this year." % (free_left, "" if free_left == 1 else "s")) if not pen
                            else "No free skip left: Rs %d is added to the loan with interest unless you waive it." % intr,
                            ("<label style='font-size:12px;color:#3B4642;display:flex;gap:6px;align-items:center;margin:0'><input type='checkbox' name='waive' style='width:auto'> waive the Rs %d</label>" % intr) if pen else "",
                            BTN, _mw(ns, close_month).split()[0]))
        late = ""
        try:
            cand = [m for m in ns["closed_months"](rows) if not ns["late_collect_blocked"](issues.get(t["id"], {}), m, rows)]
        except Exception:                                # noqa: BLE001
            cand = []
        if cand:
            opts = "".join("<option value='%s'>%s</option>" % (m, m) for m in sorted(cand))
            late = ("<details><summary style='font-size:12px;font-weight:600;color:#5B6661;cursor:pointer'>More ▸ collect for a closed month</summary>"
                    "<form method='post' action='%s/late-collect' style='display:flex;flex-wrap:wrap;gap:6px;margin-top:6px'>"
                    "<input type='hidden' name='id' value='%s'><select name='month' style='width:auto;background:#fff;color:#161C1A;font-size:14px;padding:8px'>%s</select>"
                    "<input name='amount' value='%d' inputmode='numeric' style='width:7em;background:#fff;color:#161C1A;font-size:14px;padding:8px'>"
                    "<input name='reason' placeholder='reason (required)' required style='width:auto;flex:1;background:#fff;color:#161C1A;font-size:14px;padding:8px'>"
                    "<button style='%sbackground:#fff;color:#3B4642;border:1px solid #D9DFDB'>Collect in that month</button></form></details>"
                    % (P, _e(t["id"]), opts, bal, BTN))
        mon = _mw(ns, close_month).split()[0]
        h.append("<div style='%s'><div style='display:flex;justify-content:space-between;align-items:baseline'>"
                 "<span style='font-size:15px;font-weight:800'>%s · with interest</span><span style='font-size:12px;color:#5B6661'>%s · %s</span></div>"
                 "<div style='display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px'>%s</div>"
                 "<div style='font-size:13px'>Principal left <b>%s</b>%s · about %d months more</div>"
                 "<div style='font-size:11px;font-weight:700;color:#5B6661;padding-top:2px'>THIS YEAR · %s – %s</div>"
                 "<div style='display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:4px;font-size:11px;text-align:center'>%s</div>"
                 "<div style='font-size:12px;color:#3B4642;line-height:1.4'>%s</div>%s%s</div>"
                 % (CARD % "#EEDDB8", lb, _dmy(t["date"]), _rs(t["amount"]),
                    "".join("<div style='background:#FBF5E8;border-radius:8px;padding:6px 8px'><div style='font-size:11px;color:#5B6661'>%s</div>"
                            "<div style='font-size:15px;font-weight:800'>%s</div></div>" % (k, _rs(v))
                            for k, v in (("Each month", inst), ("Principal", prin), ("Interest", intr))),
                    _rs(bal), (" → %s after %s" % (_rs(after), mon)) if after != bal else "", months,
                    _mshort(fy[0]) + " " + fy[0][:4], _mshort(fy[-1]) + " " + fy[-1][:4], "".join(cells),
                    " ".join(notes), skip_html, late))
    a_months = max([int(math.ceil(int(t["balance"]) / float(max(int(t["instalment"]) - ns["INTEREST_RS"], 1)))) for t in a] or [0])
    for t, lb in zip(b, blab):
        start = _mw(ns, _mplus(close_month, a_months)) if a_months else "after the loan with interest"
        h.append("<div style='%s'><span style='font-size:14px;font-weight:800;color:#3B4642'>%s · %s · interest-free</span>"
                 "<span style='font-size:12px;color:#5B6661'>%s · %s left · not started — begins after %s is cleared (about %s)</span></div>"
                 % (CARD % "#D9DFDB", lb, _rs(t["amount"]), _dmy(t["date"]), _rs(t["balance"]), " and ".join(alab) or "the loan", start))
    if done:
        span = "%s – %s" % (_mshort(done[-1]["date"][:7]) + " " + done[-1]["date"][:4], _mshort(done[0]["date"][:7]) + " " + done[0]["date"][:4])
        lis = "".join("<div style='display:flex;justify-content:space-between;font-size:12px;padding:3px 0;border-top:1px solid #EEF0EF'>"
                      "<span>%s · %s</span><span style='color:#0E6E5C'>cleared%s</span></div>"
                      % (_dmy(t["date"]), _rs(t["amount"]), (" " + _mw(ns, t["last_paid"])) if t.get("last_paid") else "")
                      for t in done)
        h.append("<details style='%s'><summary style='font-size:13px;font-weight:700;color:#3B4642;cursor:pointer;min-height:24px'>"
                 "Cleared advances · %d (%s)</summary>%s</details>" % (CARD % "#D9DFDB", len(done), span, lis))
    h.append("<div style='display:flex;gap:14px;font-size:12px;font-weight:600;padding:2px'>"
             "<a href='%s/statement?staff=%s' style='color:#0E6E5C'>Full statement</a>"
             "<a href='%s/perks?staff=%s' style='color:#0E6E5C'>Perks history</a></div>"
             % (P, _e(pick, quote=True), P, _e(pick, quote=True)))
    h.append("</div><!-- %s -->" % VERSION)
    return "".join(h)
