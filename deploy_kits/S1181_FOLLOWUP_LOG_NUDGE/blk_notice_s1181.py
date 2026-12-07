

# ---------------------------------------------------------------------------------------------------------------- S1181
# S1181_FOLLOWUP_LOG_NUDGE (the parent, S645, 07-Dec-2026). THE OWNER 22:34 IST: an evening with no patients after the afternoon
# export gives an evening export with the same bytes -- "can happen again"; the message stayed silent (a duplicate is QUIET) and
# looked like nothing had come. Now a re-export of the SAME day with the same bytes as a report taken at least S1181_GAP_MIN minutes
# earlier says one line: "Consultation report for Mon 7 Dec -- same as the 2:53 pm export, no new patients -- from <PC>." Said once
# per original report (a second re-export of it stays quiet); the two roads' copies of one export minutes apart stay quiet as before.
# Everything else in the message is exactly as before (compose re-read with taken_at; line_for unchanged).
import re as _s1181_re

S1181_GAP_MIN = 30
S1181_VERSION = "S1181 1"


def _s1181_t(s):
    try:
        return dt.datetime.strptime(str(s or "")[:16], "%Y-%m-%d %H:%M")
    except ValueError:
        return None


def _s1181_clock(t):
    return "%d:%02d %s" % (t.hour % 12 or 12, t.minute, "am" if t.hour < 12 else "pm")


def s1181_same_line(con, r):
    """The 'same as the earlier export' line for one duplicate row, or ''."""
    if r["kind"] not in ("consultation", "followup") or str(r["status"] or "") != "duplicate":
        return ""
    m = _s1181_re.search(r"#(\d+)", str(r["note"] or ""))
    if not m:
        return ""
    o = con.execute("SELECT id, business_date, taken_at FROM docterz_export WHERE id=?", (int(m.group(1)),)).fetchone()
    if o is None or str(o["business_date"] or "") != str(r["business_date"] or ""):
        return ""
    t0, t1 = _s1181_t(o["taken_at"]), _s1181_t(r["taken_at"])
    if t0 is None or t1 is None or (t1 - t0) < dt.timedelta(minutes=S1181_GAP_MIN):
        return ""
    lim = (t0 + dt.timedelta(minutes=S1181_GAP_MIN)).strftime("%Y-%m-%d %H:%M")
    earlier = con.execute("SELECT 1 FROM docterz_export WHERE id<? AND id>? AND status='duplicate' AND note LIKE ? "
                          "AND substr(taken_at,1,16)>=? LIMIT 1", (int(r["id"]), int(o["id"]), "%#" + m.group(1), lim)).fetchone()
    if earlier:
        return ""
    day = _day(r["business_date"])
    src = source(r["drive_id"], r["drive_name"])
    if r["kind"] == "consultation":
        return "Consultation report for %s — same as the %s export, no new patients — from %s." % (dnm(day), _s1181_clock(t0), src)
    return "Follow-up log of %s — same as the %s export, nothing new — from %s." % (dnm(day), _s1181_clock(t0), src)


def compose(con, since, now):                             # noqa: F811 -- S1181: as before, plus the 'same as' line
    """(title, body, last_id, nlines) for the rows after `since`; title '' when there is nothing to say."""
    rows = con.execute("SELECT id, drive_id, drive_name, kind, business_date, rows, status, note, due_from, due_to, taken_at "
                       "FROM docterz_export WHERE id>? ORDER BY id", (since,)).fetchall()
    last = max([since] + [int(r["id"]) for r in rows])
    lines = []
    for r in rows:
        x = line_for(r)
        if not x:
            try:
                x = s1181_same_line(con, r)
            except sqlite3.Error:
                x = ""
        if x:
            lines.append(x)
    if not lines:
        return "", "", last, 0
    more = len(lines) - MAX_LINES
    lines = lines[:MAX_LINES] + (["... and %d more on the Docterz reports page." % more] if more > 0 else [])
    reach = clinical_reach(con)
    if reach:
        nxt = reach + dt.timedelta(days=1)
        lines.append("Clinical data on the server reaches %s — next time export it from %s." % (dnm(reach), dnm(nxt, False)))
    title = "Docterz reports received (%s)" % now.strftime("%H:%M")
    return title, "\n".join(lines), last, len(lines)
