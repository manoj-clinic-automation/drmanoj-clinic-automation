#!/usr/bin/env python3
"""make_s995.py -- kit S995_ADVANCE_REPAY (the parent, S557, 29-Nov-2026).

Builds to/staff_ledger.py from from/staff_ledger.py (0086a952, the 29-Nov bundle) by exact,
counted replacements. Every anchor must occur exactly once, or the build stops.

His words (29-Nov-2026): 14:57 "i added 9000 advance for surendra today, i need to deduct from nov
salary, but its showing to deduct from december salary"; 15:06 "only narration is suffiencient ...
i shd get to fill instalments, how many, same amount or different amounts ... there is no way for
correction entry"; 15:08 "i want 3000 from nov and 2000 each frm dec onwards".

Usage: python3 make_s995.py FROM_FILE TO_FILE
"""
import sys

SRC, DST = sys.argv[1], sys.argv[2]
s = open(SRC, encoding="utf-8").read()
EDITS = []


def rep(old, new, tag):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit("ANCHOR %s found %d times -- build stopped" % (tag, n))
    s = s.replace(old, new)
    EDITS.append(tag)


# ---------------------------------------------------------------- E1 version
rep('APP_VERSION = "4.3-S819-INTEREST"',
    'APP_VERSION = "4.4-S995-REPAY"', "E1 version")

# ---------------------------------------------------------------- E2 ceiling words
rep('''f"already taken Rs {taken}. Above the ceiling it must be "
                    f"entered as a SPECIAL advance, with the signed written "
                    f"application uploaded before approval.")''',
    '''f"already taken Rs {taken}. Above the ceiling tick SPECIAL "
                    f"advance and write why in the narration (S995: the "
                    f"narration is its record).")''', "E2 ceiling words")

# ---------------------------------------------------------------- E2b make_entry: the first instalment's floor
rep('''        if am < date_from[:7]:
            raise ValueError("an advance cannot be attributed to a PAST month "
                             "— that would re-open a quota already spent")''',
    '''        if am < date_from[:7]:
            raise ValueError("an advance cannot be attributed to a PAST month "
                             "— that would re-open a quota already spent")
        # S995 (cold review MUST): a schedule never starts before the month the advance counts
        # against, nor in a month whose close has run -- the close would take two steps at once.
        if sched and min(str(e["month"]) for e in sched) < max(am, next_close_month()):
            raise ValueError("the first instalment cannot be before %s" % max(am, next_close_month()))''', "E2b first floor")

# ---------------------------------------------------------------- E3 decide: narration is enough
rep('''    if approve and r.get("special") and not application_on_file(row_id):
        patch["application_owed"] = True''',
    '''    # S995 (the owner, 29-Nov-2026 15:06: "only narration is sufficient"): a SPECIAL advance
    # whose narration says why owes no signed application. One with no narration (an old row)
    # is still marked, as D374 had it.
    if (approve and r.get("special") and not application_on_file(row_id)
            and not (r.get("narration") or "").strip()):
        patch["application_owed"] = True''', "E3 decide")

# ---------------------------------------------------------------- E3b decide: never a schedule in a closed month
rep('''    patch = {"status": "APPROVED" if approve else "REJECTED",
             "checker": checker, "ts_decision": now()}''',
    '''    # S995 (second look): an advance left PENDING across a close must not start its instalments in
    # that closed month -- the next close would take two steps at once. Approval waits for a new repayment.
    if (approve and r.get("category") == "ADVANCE_ISSUE" and advance_schedule(r)
            and advance_schedule(r)[0]["month"] < next_close_month()):
        raise ValueError("its first instalment (%s) is in a month already closed -- set the repayment again "
                         "first: %s/repay/%s" % (advance_schedule(r)[0]["month"], URL_PREFIX, row_id))
    patch = {"status": "APPROVED" if approve else "REJECTED",
             "checker": checker, "ts_decision": now()}''', "E3b decide floor")

# ---------------------------------------------------------------- E4 the S995 functions
rep('''def advance_defers(issue_id, rows=None, upto=None):''',
    '''# =============================================================================
#  S995 (the owner, 29-Nov-2026 15:06-15:08): HOW AN ADVANCE IS RECOVERED, CHOSEN
#  AND CHANGED BY HIM.
#    "i shd get to fill instalments, how many, same amount or different amounts"
#    "there is no way for correction entry"
#  An interest-free advance is recovered EITHER in full from one month's salary OR
#  by instalments he lays down: how many, from which month, the same each month or
#  his own amount for each. Instalments are stored as the advance's SCHEDULE (D332),
#  so they are cut in their own lane at each close and never wait behind an older
#  advance (the waterfall's "oldest first" is what pushed Surendra's 29-Nov advance
#  to December). Until anything has been cut, deferred or held against it, the
#  advance's repayment can be changed (the change is kept in the row, with who and
#  when) or the advance cancelled as a wrong entry (the existing contra, one button).
#  Only the repayment is changed -- never the amount, the person or the date.
# =============================================================================
S995_KIT = "S995_ADVANCE_REPAY"
S995_MAX_STEPS = 36


def s995_equal_schedule(amount, n, start):
    """N equal monthly steps from `start`; odd rupees go on the FIRST step."""
    amount, n = int(amount), int(n)
    if amount <= 0:
        raise ValueError("the advance must be a positive amount")
    if n < 1 or n > S995_MAX_STEPS:
        raise ValueError("instalments must be 1 to %d" % S995_MAX_STEPS)
    datetime.date.fromisoformat(start + "-01")
    base = amount // n
    if base <= 0:
        raise ValueError("too many instalments for Rs %d" % amount)
    out = [{"month": _month_plus(start, i), "amount": base} for i in range(n)]
    out[0]["amount"] += amount - base * n
    return out


def s995_can_change(row, rows=None):
    """(True, "") when this advance's repayment may be changed or the advance cancelled:
    an APPROVED, interest-free advance with NOTHING recorded against it yet -- no cut,
    no defer, no hold, no reversal (pending or approved)."""
    rows = rows if rows is not None else load_ledger()
    if not row or row.get("category") != "ADVANCE_ISSUE" or row.get("status") not in ("APPROVED", "PENDING"):
        return False, "not an approved or pending advance"
    if int(row.get("amount") or 0) <= 0:
        return False, "a reversal row, not an advance"
    if row.get("interest"):
        return False, "an interest-bearing loan keeps its monthly instalment"
    if row.get("closed_month"):
        return False, "already taken into a closed month"
    for x in rows:
        if x.get("contra_of") == row["id"] and x.get("status") in ("APPROVED", "PENDING"):
            return False, "something is already recorded against it (a cut, a defer, a hold or a reversal)"
    return True, ""


def s995_first_month(row, rows=None):
    """The earliest month a changed repayment may start: its own month, and never a closed one."""
    rows = rows if rows is not None else load_ledger()
    return max(advance_against_month(row), next_close_month(rows))


def s995_set_repayment(users, checker, row_id, schedule, why=""):
    """Lay down a new repayment for an untouched interest-free advance. `schedule` is a
    list [{"month","amount"}] or the '2026-11:3000,2026-12:2000' text; it must add to the
    advance exactly and start no earlier than s995_first_month(). Returns the schedule."""
    if users.get(checker, {}).get("role") != "checker":
        raise PermissionError("only a doctor (checker) changes how an advance is recovered")
    rows = load_ledger()
    row = next((r for r in rows if r["id"] == row_id), None)
    ok, why_not = s995_can_change(row, rows)
    if not ok:
        raise ValueError("cannot change it: " + why_not)
    amt = int(row["amount"])
    sched = (parse_schedule(schedule, amt) if isinstance(schedule, str)
             else sorted([{"month": str(e["month"]), "amount": int(e["amount"])} for e in (schedule or [])],
                         key=lambda e: e["month"]))
    if not sched:
        raise ValueError("choose how it is recovered")
    if len(sched) > S995_MAX_STEPS:
        raise ValueError("at most %d instalments" % S995_MAX_STEPS)
    if len({e["month"] for e in sched}) != len(sched):
        raise ValueError("a month appears twice")
    if any(int(e["amount"]) <= 0 for e in sched):
        raise ValueError("every instalment must be a positive amount")
    if sum(int(e["amount"]) for e in sched) != amt:
        raise ValueError("the instalments add to Rs %d but the advance is Rs %d -- they must match"
                         % (sum(int(e["amount"]) for e in sched), amt))
    first = s995_first_month(row, rows)
    if sched[0]["month"] < first:
        raise ValueError("the first cut cannot be before %s (that month's close has run, or the advance "
                         "counts against a later month)" % first)
    # 'All from its own month' is the ordinary in-full advance (the quota lane), not a one-step
    # schedule -- so it behaves exactly like one entered that way (the one-tap month skip included).
    store = sched
    if len(sched) == 1 and row.get("against_month") and sched[0]["month"] == row["against_month"]:
        store = []
    hist = list(row.get("repay_changes") or [])
    hist.append({"at": now(), "by": checker, "why": (why or "").strip(),
                 "from_schedule": row.get("schedule") or [], "from_instalment": row.get("instalment"),
                 "to_schedule": sched})
    update_row(row_id, {"schedule": store, "instalment": amt, "repay_changes": hist})
    return sched


def s995_words(sched):
    """'Nov 2026 Rs 3,000 · Dec 2026 Rs 2,000 · ...' for a schedule."""
    return " · ".join("%s Rs %s" % (_month_words(e["month"])[:3] + " " + e["month"][:4],
                                    "{:,}".format(int(e["amount"]))) for e in sched)


def s995_buttons(issue, is_checker, back, rows=None):
    """'Change repayment' and 'Cancel -- wrong entry' beside an open advance (checker only,
    and only while nothing has been recorded against it)."""
    if not is_checker or issue.get("status") != "APPROVED":
        return ""
    ok, _ = s995_can_change(issue, rows)
    if not ok:
        return ""
    from html import escape as _x
    iid = _x(issue["id"])
    return ("<div style='margin-top:6px;display:flex;gap:8px;flex-wrap:wrap'>"
            "<a href='%s/repay/%s?back=%s'><button type='button' class='ok'>Change repayment</button></a>"
            "<form method='post' action='%s/contra' style='display:inline;margin:0'>"
            "<input type='hidden' name='id' value='%s'>"
            "<input type='hidden' name='narration' value='wrong entry (cancelled from the advance card)'>"
            "<input type='hidden' name='back' value='%s'>"
            "<button class='no'>Cancel &mdash; wrong entry</button></form></div>"
            % (URL_PREFIX, iid, _x(back, quote=True), URL_PREFIX, iid, _x(back, quote=True)))


# The chooser's script: plain text (no f-string), put into the entry form and the change page.
S995_REPAY_JS = r"""
function s995Repay(opt) {
  var f = opt.form, box = document.getElementById("rp_box"), rows = document.getElementById("rp_rows"),
      sum = document.getElementById("rp_sum"), sch = document.getElementById("rp_sched"),
      nEl = document.getElementById("rp_n"), stEl = document.getElementById("rp_start"), own = {};
  function amt() { return opt.amountEl ? (parseInt(opt.amountEl.value, 10) || 0) : opt.amount; }
  function pick(n, d) { var r = f.querySelector("input[name=" + n + "]:checked"); return r ? r.value : d; }
  function loan() { return !!(opt.loanEl && opt.loanEl.checked); }
  function mplus(m, i) { var y = +m.slice(0, 4), mo = +m.slice(5, 7) - 1 + i; y += Math.floor(mo / 12);
    mo = ((mo % 12) + 12) % 12; return y + "-" + ("0" + (mo + 1)).slice(-2); }
  function mword(m) { return new Date(+m.slice(0, 4), +m.slice(5, 7) - 1, 1)
    .toLocaleString("en-US", {month: "short", year: "numeric"}); }
  function total() {
    var t = 0; rows.querySelectorAll("input[data-m]").forEach(function (x) { t += parseInt(x.value, 10) || 0; });
    var a = amt();
    sum.textContent = "Adds up to Rs " + t.toLocaleString("en-IN") + " of Rs " + a.toLocaleString("en-IN")
      + (t === a ? "  ✓" : "  — must match the advance");
    sum.style.color = t === a ? "#22c55e" : "#ef4444"; return t === a && a > 0; }
  function draw() {
    var on = pick("rmode", "full") === "inst" && !loan();
    box.style.display = on ? "" : "none";
    if (opt.modesEl) opt.modesEl.style.display = loan() ? "none" : "";
    if (opt.loanBox) opt.loanBox.style.display = loan() ? "" : "none";
    if (!on) { sum.textContent = ""; return; }
    if (!stEl.value) stEl.value = (opt.monthEl && opt.monthEl.value) || opt.month || new Date().toISOString().slice(0, 7);
    var n = Math.max(1, Math.min(36, parseInt(nEl.value, 10) || 1)), a = amt(), st = stEl.value,
        eq = pick("rp_kind", "equal") === "equal", base = Math.floor(a / n), first = a - base * (n - 1), h = "";
    rows.querySelectorAll("input[data-m]").forEach(function (x) { own[x.getAttribute("data-m")] = x.value; });
    for (var i = 0; i < n; i++) {
      var m = mplus(st, i), v = eq ? (i === 0 ? first : base) : (own[m] !== undefined ? own[m] : (i === 0 ? first : base));
      h += "<div style='display:flex;gap:8px;align-items:center;margin:3px 0'><span style='min-width:7em'>"
        + mword(m) + "</span><input type='number' min='0' data-m='" + m + "' value='" + v
        + "' style='width:9em'" + (eq ? " readonly" : "") + "></div>";
    }
    rows.innerHTML = h; total();
  }
  function pack() {
    if (pick("rmode", "full") !== "inst" || loan()) { sch.value = ""; return true; }
    if (!total()) return false;
    var parts = [];
    rows.querySelectorAll("input[data-m]").forEach(function (x) {
      var v = parseInt(x.value, 10) || 0; if (v > 0) parts.push(x.getAttribute("data-m") + ":" + v); });
    sch.value = parts.join(","); return parts.length > 0;
  }
  rows.addEventListener("input", total);
  [nEl, stEl].forEach(function (e) { e.addEventListener("input", draw); e.addEventListener("change", draw); });
  f.querySelectorAll("input[name=rmode],input[name=rp_kind]").forEach(function (e) { e.addEventListener("change", draw); });
  if (opt.amountEl) opt.amountEl.addEventListener("input", draw);
  if (opt.loanEl) opt.loanEl.addEventListener("change", draw);
  f.addEventListener("submit", function (ev) { if (!pack()) { ev.preventDefault(); sum.scrollIntoView(); } });
  draw();
  return {draw: draw, pack: pack};
}
"""

S995_CHOOSER = """<div id="rp_modes">
  <label style="font-weight:normal"><input type="radio" name="rmode" value="full" checked style="width:auto">
    {full_label}</label>
  <label style="font-weight:normal"><input type="radio" name="rmode" value="inst" style="width:auto">
    In instalments</label></div>
  <div id="rp_box" style="display:none;margin:4px 0 6px 18px">
    <div class="row2">
      <div><label>How many instalments</label><input type="number" id="rp_n" min="1" max="36" value="{n}"></div>
      <div><label>First instalment from the salary of</label><input type="month" id="rp_start" value="{start}"></div>
    </div>
    <label style="font-weight:normal"><input type="radio" name="rp_kind" value="equal" {eq_ck} style="width:auto">
      Same amount each month</label>
    <label style="font-weight:normal"><input type="radio" name="rp_kind" value="own" {own_ck} style="width:auto">
      My own amount for each month</label>
    <div id="rp_rows"></div><div id="rp_sum" style="font-weight:bold;margin-top:4px"></div>
  </div>
  <input type="hidden" name="schedule" id="rp_sched" value="">"""


def s995_chooser(full_label, n=3, start="", own=False):
    return S995_CHOOSER.format(full_label=full_label, n=int(n), start=start,
                               eq_ck="" if own else "checked", own_ck="checked" if own else "")


S995_ENTRY_CHOOSER = s995_chooser("All from one month&#39;s salary (the month below)")


def advance_defers(issue_id, rows=None, upto=None):''', "E4 functions")

# ---------------------------------------------------------------- E5 loans view: narration is enough
rep('''             "app_owed": bool(r.get("special")) and not application_on_file(r["id"]),''',
    '''             "app_owed": (bool(r.get("special")) and not application_on_file(r["id"])
                          and not (r.get("narration") or "").strip()),          # S995''', "E5 app_owed")

# ---------------------------------------------------------------- E6 the "Every advance" words
rep('''    if trs:
        _iss = {r["id"]: r for r in load_ledger()}''',
    '''    # S995: what the next close REALLY takes from each advance (its own dry run), so a later
    # advance waiting behind an older one is never told "to be cut" that month.
    try:
        _s995p = month_plan()
    except Exception:                                             # noqa: BLE001
        _s995p = {"month": "", "closed": True, "rows": []}
    _s995t = {}; _s995h = set()
    for _r9 in _s995p.get("rows") or []:
        if _r9.get("category") == "ADVANCE_INSTALMENT" and _r9.get("staff") == staff:
            _s995t[_r9.get("contra_of")] = _s995t.get(_r9.get("contra_of"), 0) - int(_r9["amount"])
        if _r9.get("category") == "CAPACITY_HOLD" and _r9.get("staff") == staff:   # a held advance keeps its words
            _s995h.add(_r9.get("contra_of"))
    if trs:
        _iss = {r["id"]: r for r in load_ledger()}''', "E6a plan takes")
rep('''            if x["open"] and x.get("held_now"):                        # S819: the whole instalment held''',
    '''            if (x["open"] and x.get("lane") in ("waterfall", "loan") and not _s995p.get("closed")
                    and not _s995p.get("error") and _s995p.get("month")
                    and x.get("next_month") == _s995p.get("month") and x["id"] not in _s995h):
                _tk9 = _s995t.get(x["id"], 0)                          # S995: the close's own figure
                _old9 = any(y["id"] != x["id"] and y.get("open") and y.get("lane") in ("waterfall", "loan")
                            and y["date"] <= x["date"] and _s995t.get(y["id"], 0) > 0 for y in trs)
                if _tk9 <= 0 and _old9:                                # only this word changes (second look)
                    st = "nothing in %s &mdash; waits for the older advance" % _sh(_s995p["month"])
            if x["open"] and x.get("held_now"):                        # S819: the whole instalment held''', "E6b words")

# ---------------------------------------------------------------- E7 the entry route: read the chooser
rep('''                row = make_entry(users, u, f["staff"], cat, d1, d2, days,
                                 f.get("amount","0") or "0", f.get("narration",""),
                                 instalment=f.get("instalment",""),
                                 interest=bool(f.get("interest")),
                                 against_month=f.get("against_month",""),
                                 special=bool(f.get("special")),
                                 schedule=f.get("schedule", ""),
                                 dup_check=not f.get("dup_ok"))''',
    '''                # S995: how it is recovered -- in full (no instalment, no schedule), by his
                # instalments (a schedule), or, for an interest-bearing loan only, a monthly instalment.
                _s995_int = bool(f.get("interest"))
                _s995_mode = f.get("rmode", "full")
                _s995_sch = f.get("schedule", "") if (_s995_mode == "inst" and not _s995_int) else ""
                _s995_ins = f.get("instalment", "") if _s995_int else ""
                if (cat == "ADVANCE_ISSUE" and _s995_mode == "inst" and not _s995_int
                        and not _s995_sch.strip()):
                    raise ValueError("lay down the instalments (how many, from which month)")
                if _s995_sch.strip():
                    _s995_one = parse_schedule(_s995_sch)
                    _s995_am = (f.get("against_month", "") or "").strip() or d1[:7]
                    if len(_s995_one) == 1 and _s995_one[0]["month"] == _s995_am:
                        _s995_sch = ""                                 # = all from that month (as /repay does)
                row = make_entry(users, u, f["staff"], cat, d1, d2, days,
                                 f.get("amount","0") or "0", f.get("narration",""),
                                 instalment=_s995_ins,
                                 interest=_s995_int,
                                 against_month=f.get("against_month",""),
                                 special=bool(f.get("special")),
                                 schedule=_s995_sch,
                                 dup_check=not f.get("dup_ok"))''', "E7 entry route")

rep('''                if row.get("special"):
                    msg_extra = (f"<p style='color:#b45309'><b>SPECIAL advance saved "
                                 f"PENDING.</b> <a href='{URL_PREFIX}/application/"
                                 f"{row['id']}'>Upload the signed application now</a>, "
                                 f"or approve it on <a href='{URL_PREFIX}/pending'>Pending</a> and "
                                 f"attach the application later — it stays marked "
                                 f"<b>application owed</b> until you do (D374).</p>")
                else:
                    msg_extra = ""''',
    '''                if row.get("special"):
                    msg_extra = (f"<p style='color:#b45309'><b>SPECIAL advance saved "
                                 f"PENDING</b> &mdash; approve it on <a href='{URL_PREFIX}/pending'>"
                                 f"Pending</a>. The narration is its record (S995).</p>")
                else:
                    msg_extra = ""
                if row.get("schedule"):
                    msg_extra += (f"<p style='color:green'>Recovered by instalments: "
                                  f"{s995_words(row['schedule'])}</p>")''', "E8 saved words")

# ---------------------------------------------------------------- E9 the entry form's fields
rep('''          <div id="f_inst"><label>Instalment Rs/month (blank = full this month)</label>
            <input type="number" name="instalment" min="0">
            <label style="font-weight:normal;margin-top:4px">… or an agreed schedule (S225): one step per
            line as <code>2026-09:4000</code>, the steps adding up to the advance exactly</label>
            <textarea name="schedule" rows="2" placeholder="2026-09:4000&#10;2026-10:4000&#10;2026-11:5000"></textarea></div>''',
    '''          <div id="f_inst"><label>How is it recovered?</label>
            {S995_ENTRY_CHOOSER}
            <div id="f_li" style="display:none"><label>Loan instalment Rs/month (an interest-bearing loan)</label>
            <input type="number" name="instalment" min="0"></div></div>''', "E9 form fields")

rep('''          name="special" value="1" id="sp" style="width:auto"> SPECIAL advance —
          above the ceiling. Needs the signed written application
          (Dr Manoj / Dr Bhawna) uploaded before it can be approved.</label></div>''',
    '''          name="special" value="1" id="sp" style="width:auto"> SPECIAL advance —
          above the ceiling. Write why in the narration; that is its record.</label></div>''', "E10 special label")

rep('''        cat.addEventListener("change", refresh);
        form.date_from.addEventListener("input", preview);
        form.date_to.addEventListener("input", preview);
        refresh();
        </script>"""
        return page("New entry", body, u)''',
    '''        cat.addEventListener("change", refresh);
        form.date_from.addEventListener("input", preview);
        form.date_to.addEventListener("input", preview);
        refresh();
        {S995_REPAY_JS}
        var s995 = s995Repay({{form: form, amountEl: form.amount, monthEl: document.getElementById("am"),
                              loanEl: form.interest || null, modesEl: document.getElementById("rp_modes"),
                              loanBox: document.getElementById("f_li")}});
        if (amEl) amEl.addEventListener("change", function () {{
          var st = document.getElementById("rp_start"); if (st) {{ st.value = amEl.value; s995.draw(); }} }});
        </script>"""
        return page("New entry", body, u)''', "E11 form script")

# ---------------------------------------------------------------- E12 contra: back to where he was
rep('''        <form method="post" action="{URL_PREFIX}/contra2" style="display:inline">
          <input type="hidden" name="id" value="{rid}">
          <input type="hidden" name="narration" value="{narr}">''',
    '''        <form method="post" action="{URL_PREFIX}/contra2" style="display:inline">
          <input type="hidden" name="id" value="{rid}">
          <input type="hidden" name="narration" value="{narr}">
          <input type="hidden" name="back" value="{html_esc(_s995_back(request.form.get('back', '')))}">''', "E12a contra back")
rep('''        try:
            make_contra(users, u, request.form["id"].strip(), request.form["narration"])
        except Exception as e:
            return page("Contra", f"<p style='color:red'>{e}</p>", u)
        return redirect(URL_PREFIX + "/book")''',
    '''        try:
            make_contra(users, u, request.form["id"].strip(), request.form["narration"])
        except Exception as e:
            return page("Contra", f"<p style='color:red'>{e}</p>", u)
        return redirect(_s995_back(request.form.get("back", "")) or (URL_PREFIX + "/book"))

    def _s995_back(b):
        """S995: a back address only inside this app (never an outside link)."""
        b = (b or "").strip()
        return b if (b.startswith(URL_PREFIX + "/") and "//" not in b and "\\\\" not in b) else ""

    # ---- S995: change how an untouched advance is recovered -----------------
    @app.route(URL_PREFIX + "/repay/<rid>", methods=["GET", "POST"])
    def repay(rid):
        u, users = user()
        if not u: return redirect(URL_PREFIX + "/login")
        if users[u]["role"] != "checker": abort(403)
        rows = load_ledger()
        r = next((x for x in rows if x["id"] == rid), None)
        if not r or r.get("category") != "ADVANCE_ISSUE":
            return page("Change repayment", "<p style='color:red'>no such advance</p>", u)
        back = _s995_back(request.values.get("back", "")) or (
            URL_PREFIX + "/statement?staff=" + urllib.parse.quote(r["staff"]))
        msg = ""
        if request.method == "POST":
            try:
                f = request.form
                if f.get("rmode", "full") == "inst":
                    sch = f.get("schedule", "")
                    if not sch.strip():
                        raise ValueError("lay down the instalments (how many, from which month)")
                else:
                    fm = (f.get("full_month", "") or "").strip()
                    datetime.date.fromisoformat(fm + "-01")
                    sch = [{"month": fm, "amount": int(r["amount"])}]
                done = s995_set_repayment(users, u, rid, sch, f.get("why", ""))
                return redirect(back)
            except Exception as e:                                # noqa: BLE001
                msg = f"<p style='color:red'>NOT changed: {html_esc(str(e))}</p>"
        ok, why_not = s995_can_change(r, rows)
        first = s995_first_month(r, rows)
        cur = (s995_words(advance_schedule(r)) if advance_schedule(r) else _how(r))
        _amt_w = "{:,}".format(int(r["amount"]))
        _sp_w = " &middot; SPECIAL" if r.get("special") else ""
        _nr_w = ("<br><small>" + html_esc(r.get("narration") or "") + "</small>") if r.get("narration") else ""
        head = (f"<div class='card'><b>{html_esc(r['staff'])}</b> &middot; advance <b>Rs "
                f"{_amt_w}</b> of {_dmy(r['date_from'])}{_sp_w}<br>"
                f"<small>now recovered: {html_esc(cur)}</small>{_nr_w}</div>")
        if not ok:
            return page("Change repayment", head + f"<p style='color:#b45309'>This advance cannot be changed: "
                        f"{html_esc(why_not)}.</p><p><a href='{html_esc(back)}'>Back</a></p>", u)
        _sch0 = advance_schedule(r)
        _own0 = bool(_sch0) and len({int(e["amount"]) for e in _sch0}) > 1
        _ch_html = s995_chooser("All from the salary of <input type='month' name='full_month' value='"
                                + first + "' style='width:auto'>",
                                n=len(_sch0) if _sch0 else 3,
                                start=(_sch0[0]["month"] if _sch0 else first), own=_own0)
        _own_js = json.dumps({e["month"]: int(e["amount"]) for e in _sch0})
        _amt_i = int(r["amount"])
        _first_w = html_esc(_month_words(first))
        body = msg + head + f"""<div class="card"><form method="post" id="rf">
          <input type="hidden" name="back" value="{html_esc(back)}">
          <label>How is it recovered?</label>
          {_ch_html}
          <label>Why (optional)</label><input name="why" placeholder="e.g. as agreed with him">
          <p><small>The first cut can be no earlier than {_first_w}. Only how it is
          recovered changes &mdash; the amount, the person and the date stay as they are. The change is kept
          on the advance, with who and when.</small></p>
          <button class="ok">Save the repayment</button>
          <a href="{html_esc(back)}"><button type="button">Back</button></a></form></div>
          <script>{S995_REPAY_JS}
          (function () {{
            var f = document.getElementById("rf"), own = {_own_js};
            var api = s995Repay({{form: f, amount: {_amt_i}, month: "{first}"}});
            if (Object.keys(own).length) {{
              f.querySelector("input[name=rmode][value=inst]").checked = true; api.draw();
              document.querySelectorAll("#rp_rows input[data-m]").forEach(function (x) {{
                var m = x.getAttribute("data-m"); if (own[m] !== undefined) x.value = own[m]; }});
              api.draw();
            }}
          }})();
          </script>"""
        return page("Change repayment", body, u)''', "E12b repay route")

# ---------------------------------------------------------------- E13 buttons on the Advances page
rep('''                     f"{sched_note}{def_band}{defer_form}{late_form}{skiprow}"
                     f"<br><small>id {iid}</small></div>")''',
    '''                     f"{sched_note}{def_band}{defer_form}{late_form}{skiprow}"
                     f"{s995_buttons(a['issue'], True, URL_PREFIX + '/advances', _rows_all)}"
                     f"<br><small>id {iid}</small></div>")''', "E13 advances buttons")

# special note on the Advances page: narration is enough
rep('''                sp_note = (" · <b style='color:#b45309'>SPECIAL</b> "
                           + (f"<a href='{URL_PREFIX}/application/{iid}/file'>📄 application</a>"
                              if application_on_file(iid)
                              else f"<b style='color:red'>application owed</b> — <a href='{URL_PREFIX}/application/{iid}'>attach it</a>"))''',
    '''                sp_note = (" · <b style='color:#b45309'>SPECIAL</b> "
                           + (f"<a href='{URL_PREFIX}/application/{iid}/file'>📄 application</a>"
                              if application_on_file(iid)
                              else ("" if (a["issue"].get("narration") or "").strip()          # S995
                                    else f"<b style='color:red'>application owed</b> — <a href='{URL_PREFIX}/application/{iid}'>attach it</a>")))''',
    "E14 advances special note")

# ---------------------------------------------------------------- E15 buttons on the statement card
rep('''                       + ded + f" · <b>{_mw}: Rs {_per_adv.get(a['issue']['id'], 0)}</b></div>")''',
    '''                       + ded + f" · <b>{_mw}: Rs {_per_adv.get(a['issue']['id'], 0)}</b>"
                       + s995_buttons(a["issue"], role == "checker",
                                      URL_PREFIX + "/statement?staff=" + urllib.parse.quote(staff))
                       + "</div>")''', "E15 statement buttons")

# ---------------------------------------------------------------- E16 selftest: D374 now owes nothing with a narration
rep('''    ck(_r32a["status"] == "APPROVED" and _r32a.get("application_owed") is True,
       "D374: a SPECIAL advance approves without the application and is marked application_owed")''',
    '''    ck(_r32a["status"] == "APPROVED" and not _r32a.get("application_owed"),
       "S995: a SPECIAL advance with its narration approves and owes no application")''', "E16 selftest D374")

# urllib.parse is used by the new route + buttons
rep('''import os, sys, json, csv, hashlib, secrets, datetime, tempfile, getpass, urllib.request''',
    '''import os, sys, json, csv, hashlib, secrets, datetime, tempfile, getpass, urllib.request
import urllib.parse                                   # S995: the back address on the advance buttons''', "E17 import")

# ---------------------------------------------------------------- E18 the Pending page: narration is enough
rep('''                  if application_on_file(r['id'])
                  else f'<b style="color:red">application NOT uploaded</b> — '
                       f'<a href="{URL_PREFIX}/application/' + r['id'] + '">attach it</a>')''',
    '''                  if application_on_file(r['id'])
                  else ('narration: ' + html_esc(r.get('narration') or '') if (r.get('narration') or '').strip()
                        else f'<b style="color:red">application NOT uploaded</b> — '
                             f'<a href="{URL_PREFIX}/application/' + r['id'] + '">attach it</a>'))''', "E18 pending note")

open(DST, "w", encoding="utf-8").write(s)
print("MAKE S995: %d edits ok -> %s" % (len(EDITS), DST))
