"""make_s1096 -- kit S1096_AFTERNOON_CHECK (the parent, S606, 05-Dec-2026). Remakes the two TO files from the LIVE bytes by exact,
counted replacements; refuses (exit 1) if any anchor is not found exactly as expected. No patient data in this file (F-185).

THE OWNER, 05-Dec-2026 20:3x IST: "Staff exports consultation report in afternoon, so they need a server check then also, as in
evening."

evening_check.py (S1001 1 -> S1096 1):
  * a second round each weekday: an export of TODAY that reaches the server from EVCHK_NOON_FROM (11:00) up to EVCHK_FROM (17:00)
    is judged as the evening's is -- the same slips-not-in-Docterz, the same money shapes, the same refunds, the same push to
    Shavez and reception, the same desk box -- but only for the slips LOGGED (and last changed) at least EVCHK_NOON_GRACE (5)
    minutes before the export's own time: what was written after it is the evening's to judge. Sunday (one session) unchanged.
  * the two rounds are told apart: the evening's first export is told afresh ('sab theek ... PC band kar sakte hain') even when
    the afternoon was clean; an afternoon answer never says 'PC band'.
  * the words: the afternoon push begins 'Dopahar:'; the desk box says 'Dopahar ka check' / 'Afternoon check'.
  * EVCHK_NOON=0 -> the S1001 evening exactly as it was.
docterz_missing_alert.py (S915 -> S1096): the 21:45 / 08:15 alert counts the consultation report as come only when one reached
  the server from 17:00 of that day (or his not-sitting mark); an afternoon-only report is named as such and still counts as a sign
  the clinic worked.
Usage: make_s1096.py <live evening_check.py> <live docterz_missing_alert.py> <outdir>"""
import hashlib
import os
import sys

FROM = {"evening_check.py": "1b6c79b57356c10d7d097cd59deff337", "docterz_missing_alert.py": "226ef57bc16c2160c546fd578d4e8ca7"}


def sub(src, old, new, n=1, what=""):
    c = src.count(old)
    if c != n:
        sys.stderr.write("ANCHOR %s: found %d, expected %d\n" % (what or old[:60], c, n))
        sys.exit(1)
    return src.replace(old, new)


# ------------------------------------------------------------------------------------------------------------- evening_check.py
def make_ev(s):
    s = sub(s, 'VERSION = "S1001 1"\n', 'VERSION = "S1096 1"\n', what="version")
    s = sub(s, 'SUN_CLOSE_DEFAULT = "14:30"\n',
            'SUN_CLOSE_DEFAULT = "14:30"\n'
            'NOON_FROM_DEFAULT = "11:00"                               # S1096: the afternoon round opens (weekdays; EVCHK_NOON_FROM)\n'
            'NOON_GRACE_DEFAULT = 5                                   # S1096: minutes before the export a slip must be written by\n',
            what="constants")
    s = sub(s, '''def is_on():
    return cfg("EVCHK_ON", "1").lower() not in ("0", "off", "no", "false")
''', '''def noon_from(day_iso):
    """S1096: the afternoon round's opening on a weekday (EVCHK_NOON_FROM, 11:00). None on a Sunday (one session, one round), when
    EVCHK_NOON=0 (the S1001 evening exactly as it was), or when the setting is not before the evening's own opening."""
    if cfg("EVCHK_NOON", "1").lower() in ("0", "off", "no", "false"):
        return None
    d = dt.date.fromisoformat(day_iso)
    if d.weekday() == 6:
        return None
    t = _hm(cfg("EVCHK_NOON_FROM", NOON_FROM_DEFAULT), NOON_FROM_DEFAULT)
    return t if t < evening_from(day_iso) else None


def round_of(e, day_iso):
    """S1096: 'evening' | 'noon' | None -- the round an export of `day_iso` belongs to, by the time it reached the server."""
    try:
        taken = dt.datetime.strptime(str((e or {}).get("taken_at") or "")[:19], "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None
    if taken.date().isoformat() != day_iso:
        return None
    if taken.time() >= evening_from(day_iso):
        return "evening"
    nf = noon_from(day_iso)
    if nf is not None and taken.time() >= nf:
        return "noon"
    return None


def _noon_cut(e):
    """S1096: the afternoon export's own time (its file time in IST, else when it reached the server) less EVCHK_NOON_GRACE
    minutes, as 'YYYY-MM-DD HH:MM:SS' -- a slip written or changed after it is the evening's to judge."""
    t = utc_to_ist(e.get("drive_mtime"))
    if t is None:
        try:
            t = dt.datetime.strptime(str(e.get("taken_at") or "")[:19], "%Y-%m-%d %H:%M:%S")
        except ValueError:
            return ""
    try:
        g = max(0, int(str(cfg("EVCHK_NOON_GRACE", str(NOON_GRACE_DEFAULT))).strip() or NOON_GRACE_DEFAULT))
    except ValueError:
        g = NOON_GRACE_DEFAULT
    return (t - dt.timedelta(minutes=g)).strftime("%Y-%m-%d %H:%M:%S")


def _late_slips(con, day, cut):
    """S1096: {slip_id} of `day` written or last changed after `cut` -- left to the evening. Every slip of the day when the cut is
    unknown (an afternoon answer then names nothing rather than something wrong)."""
    if not _has(con, "slip"):
        return set()
    out = set()
    for r in con.execute("SELECT id, logged_at, updated_at FROM slip WHERE day=?", (day,)):
        la, ua = str(r[1] or "")[:19], str(r[2] or "")[:19]
        if not cut or la > cut or ua > cut:
            out.add(int(r[0]))
    return out


def is_on():
    return cfg("EVCHK_ON", "1").lower() not in ("0", "off", "no", "false")
''', what="is_on")
    # evening_export: the afternoon round too
    s = sub(s, '''    """The current consultation report of `day`, when `day` is today and it was taken in the evening window -- else None."""''',
            '''    """The current consultation report of `day`, when `day` is today and it was taken in the evening window -- or, S1096, in the
    afternoon round (round_of) -- else None."""''', what="evening_export doc")
    s = sub(s, '''    try:
        taken = dt.datetime.strptime(str(e.get("taken_at") or "")[:19], "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None
    if taken.date().isoformat() != day or taken.time() < evening_from(day):
        return None
    return e
''', '''    if round_of(e, day) is None:                          # S1096: the evening window, or the afternoon round
        return None
    return e
''', what="evening_export body")
    # check(): the afternoon judges only the slips written before its export
    s = sub(s, '''        sys.stderr.write("evening_check S1001: the refunds were not read (%s)\\n" % type(ex).__name__)
        out["refunds"] = []
    return out
''', '''        sys.stderr.write("evening_check S1001: the refunds were not read (%s)\\n" % type(ex).__name__)
        out["refunds"] = []
    out["round"] = round_of(e, day) or "evening"          # S1096
    if out["round"] == "noon" and day == now_ist().date().isoformat():   # today's afternoon: only what was written before it
        late = _late_slips(con, day, _noon_cut(e))
        if late:                                          # a patient with a late slip is the evening's, every line of his
            lc = {str(r[0] or "").strip() for r in con.execute("SELECT clinic_id FROM slip WHERE day=? AND id IN (%s)"
                                                                % ",".join("?" * len(late)), [day] + sorted(late))}
            gone = lambda x: x.get("slip_id") in late or str(x.get("cid") or "").strip() in lc   # noqa: E731
            out["rows"] = [r for r in out["rows"] if not gone(r)]
            out["shapes"] = [x for x in out["shapes"] if not gone(x)]
            out["refunds"] = [x for x in out["refunds"] if not gone(x)]
    return out
''', what="check tail")
    # _on_export: two rounds, each told afresh
    s = sub(s, '''    prev = con.execute("SELECT outcome FROM evening_check_push WHERE day=? AND export_id<>? AND outcome IN ('missing','clean','cleared','quiet') "
                       "ORDER BY export_id DESC LIMIT 1", (day, e["id"])).fetchone()
    prev = prev[0] if prev else None
''', '''    rnd = round_of(e, day) or "evening"                   # S1096: the afternoon and the evening are two rounds, each told afresh
    prev = None
    for _r in con.execute("SELECT p.outcome, x.taken_at FROM evening_check_push p LEFT JOIN docterz_export x ON x.id=p.export_id "
                          "WHERE p.day=? AND p.export_id<>? AND p.outcome IN ('missing','clean','cleared','quiet') "
                          "ORDER BY p.export_id DESC", (day, e["id"])):
        if (round_of({"taken_at": _r[1]}, day) or "evening") == rnd:
            prev = _r[0]
            break
''', what="prev")
    s = sub(s, 'if at.time() >= closing(day) else', 'if at.time() >= closing(day) and rnd == "evening" else', n=3, what="closing words")
    s = sub(s, '''    sent = ""
    now_cur = current_export(con, day)
''', '''    if rnd == "noon" and title:                           # S1096: the afternoon's answer says so
        title = "Dopahar: " + title
    sent = ""
    now_cur = current_export(con, day)
''', what="noon title")
    # the desk box
    s = sub(s, '''    E = _h.escape
    rfs = chk.get("refunds") or []                        # S1001
''', '''    E = _h.escape
    noon = chk.get("round") == "noon"                     # S1096
    rfs = chk.get("refunds") or []                        # S1001
''', what="panel noon")
    s = sub(s, '''        head, color = ("Evening check" if eng else "Shaam ka check"), "#9c2a20"''',
            '''        head, color = (("Afternoon check" if noon else "Evening check") if eng else ("Dopahar ka check" if noon else "Shaam ka check")), "#9c2a20"''',
            what="panel head err")
    s = sub(s, '''        head, color = (("✓ Every slip of today is in Docterz, the money agrees" if eng else "✓ Aaj ki sab parchi Docterz mein, paise mile")
                       if shapes_on() else ("✓ Every slip of today is in Docterz" if eng else "✓ Aaj ki sab parchi Docterz mein")), "#1f6b3a"
        body = '<p style="margin:4px 0">%s</p>' % ("Nothing to do — the PC can be switched off." if eng else
                                                  "Kuch nahi karna — PC band kar sakte hain.")
''', '''        head, color = (("✓ Every slip of today is in Docterz, the money agrees" if eng else "✓ Aaj ki sab parchi Docterz mein, paise mile")
                       if shapes_on() else ("✓ Every slip of today is in Docterz" if eng else "✓ Aaj ki sab parchi Docterz mein")), "#1f6b3a"
        body = '<p style="margin:4px 0">%s</p>' % ("Nothing to do — the PC can be switched off." if eng else
                                                  "Kuch nahi karna — PC band kar sakte hain.")
        if noon:                                          # S1096: the afternoon's all-clear -- the evening export is still to come
            head = ("Afternoon check: " if eng else "Dopahar ka check: ") + head
            body = '<p style="margin:4px 0">%s</p>' % ("Nothing to do now — the evening export is checked again." if eng else
                                                      "Abhi kuch nahi karna — shaam ke export par phir jaanch.")
''', what="panel clean")
    s = sub(s, '''            head, color = ((("Evening check: %d job left — cancel the refund's bill in Docterz" if eng else
                             "Shaam ki jaanch: %d kaam baaki — refund ka radd Docterz mein") % _n), "#8A5200")''',
            '''            head, color = ((("%s check: %d job left — cancel the refund's bill in Docterz" if eng else
                             "%s ki jaanch: %d kaam baaki — refund ka radd Docterz mein")
                            % ((("Afternoon" if noon else "Evening") if eng else ("Dopahar" if noon else "Shaam")), _n)), "#8A5200")''',
            what="panel refund head")
    s = sub(s, '''        head, color = (("Docterz and the slips differ: %d" if eng else "Docterz aur parchi mein farq: %d") % len(chk["shapes"])), "#9c2a20"''',
            '''        head, color = ((("Docterz and the slips differ: %d" if eng else "Docterz aur parchi mein farq: %d") % len(chk["shapes"])), "#9c2a20")
        if noon:                                          # S1096
            head = ("Afternoon check: " if eng else "Dopahar ka check: ") + head''', what="panel shapes head")
    s = sub(s, '''        head, color = (("Slips of today not in Docterz: %d · %s" if eng else "Aaj ki parchi jo Docterz mein nahi: %d · %s")
                       % (len(rows), _rs(tot))), "#9c2a20"''',
            '''        head, color = (("Slips of today not in Docterz: %d · %s" if eng else "Aaj ki parchi jo Docterz mein nahi: %d · %s")
                       % (len(rows), _rs(tot))), "#9c2a20"
        if noon:                                          # S1096
            head = ("Afternoon check: " if eng else "Dopahar ka check: ") + head''', what="panel rows head")
    s = sub(s, '''    """The every-minute safety net at closing: today's current evening export judged if no check judged it''',
            '''    """The every-minute safety net at closing: today's current evening (S1096: or afternoon) export judged if no check judged it''',
            what="sweep doc")
    s = sub(s, '''        e = evening_export(con, day, at)
        if e is None:
            return ""
''', '''        e = evening_export(con, day, at)
        if e is None or round_of(e, day) != "evening":    # S1096: the closing's safety net judges the evening round only
            return ""
''', what="sweep evening only")
    return s


# ------------------------------------------------------------------------------------------------------- docterz_missing_alert.py
def make_al(s):
    s = sub(s, '''SLIP_SQL = "SELECT COUNT(*) FROM slip WHERE day=? AND state='ok'"
''', '''SLIP_SQL = "SELECT COUNT(*) FROM slip WHERE day=? AND state='ok'"
# S1096 (the owner, 05-Dec: staff export the consultation report in the afternoon too): the report counts as the day's only when one
# reached the server from EVENING_FROM of that day (or his not-sitting mark); an afternoon-only report is named as such.
def _s1096_hm(v, d="17:00"):
    for x in (v, d):
        try:
            hh, mm = str(x or "").strip().split(":")
            if 0 <= int(hh) < 24 and 0 <= int(mm) < 60:
                return "%02d:%02d" % (int(hh), int(mm))
        except ValueError:
            continue
    return d


EVENING_FROM = _s1096_hm(os.environ.get("DMA_EVENING_FROM", "17:00"))
CONS_EVE_SQL = ("SELECT taken_at, drive_id FROM docterz_export WHERE kind='consultation' AND business_date=? AND status='current' "
                "ORDER BY id DESC LIMIT 1")
''', what="alert sql")
    s = sub(s, '''        f = con.execute(FU_SQL % (", due_to" if "due_to" in cols else ""), (iso,)).fetchone()
''', '''        noon_at = ""                                                   # S1096: only an afternoon report came
        if c and not cm:
            try:
                ce = con.execute(CONS_EVE_SQL, (iso,)).fetchone()
                ta, di = (str(ce[0] or ""), str(ce[1] or "")) if ce else ("", "")
                if ce and not di.startswith("offday:") and ta[:10] == iso and ta[11:16] < EVENING_FROM:
                    later = con.execute("SELECT COUNT(*) FROM slip WHERE day=? AND state='ok' AND logged_at>?", (iso, ta[:19])).fetchone()[0]
                    if later:                                          # a half day (no slip after it) keeps its earlier report
                        c, noon_at = None, ta[11:16]
            except sqlite3.Error:
                pass
        f = con.execute(FU_SQL % (", due_to" if "due_to" in cols else ""), (iso,)).fetchone()
''', what="alert read")
    s = sub(s, '''        return {"first": first, "cons": bool(c), "cons_mark": cm, "fu_row": bool(f), "fu": bool(f) and not short,
                "short_to": due_to if short else "", "slips": slips}''',
            '''        return {"first": first, "cons": bool(c), "cons_mark": cm, "fu_row": bool(f), "fu": bool(f) and not short,
                "short_to": due_to if short else "", "slips": slips, "cons_noon": noon_at}''', what="alert return")
    s = sub(s, '''    if st["fu_row"]:
        signs.append("a follow-up log came")
''', '''    if st.get("cons_noon"):                                            # S1096: an afternoon report is a sign the clinic worked
        signs.append("an earlier consultation report came")
    if st["fu_row"]:
        signs.append("a follow-up log came")
''', what="alert judge")
    s = sub(s, '''        title = "Docterz export missing at %s (%s)" % (_clock(now), _dnm(day))
    return title, " ".join([lead] + effects)
''', '''        title = "Docterz export missing at %s (%s)" % (_clock(now), _dnm(day))
    if cons_missing and st.get("cons_noon"):                           # S1096: say what did come
        try:
            hh, mm = st["cons_noon"].split(":")
            na = _clock(dt.time(int(hh), int(mm)))
        except (ValueError, AttributeError):
            na = "an earlier hour"
        ev = "the evening consultation report (only an earlier one came, at %s)" % na
        lead = lead.replace("the consultation report", ev, 1).replace("The consultation report", ev[0].upper() + ev[1:], 1)
        effects = [x.replace("today's visits", "today's evening visits").replace("that day's visits", "that day's evening visits")
                   for x in effects]
    return title, " ".join([lead] + effects)
''', what="alert wording")
    return s


def main():
    ev_in, al_in, outd = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(outd, exist_ok=True)
    for path, name, fn in ((ev_in, "evening_check.py", make_ev), (al_in, "docterz_missing_alert.py", make_al)):
        raw = open(path, "rb").read()
        h = hashlib.md5(raw).hexdigest()
        if h != FROM[name]:
            sys.stderr.write("FROM %s is %s, not %s\n" % (name, h[:8], FROM[name][:8]))
            sys.exit(1)
        out = fn(raw.decode("utf-8"))
        with open(os.path.join(outd, name), "wb") as fh:
            fh.write(out.encode("utf-8"))
        print("MADE %s %s" % (name, hashlib.md5(out.encode("utf-8")).hexdigest()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
