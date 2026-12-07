

# ---------------------------------------------------------------------------------------------------------------- S1181
# S1181_FOLLOWUP_LOG_NUDGE (the parent, S645, 07-Dec-2026, kit taken at v3586). THE OWNER 22:30-22:44 IST: reception exported only the
# consultation report one evening and nobody was told but him at 21:45 -- "if followup logs aren't exported ... it should also be
# flagged"; "seconds later, not 10 minutes"; "send 2 messages, one with 1st report, asking for 2nd export, and then the final
# confirmation and prompt to close the reception pc".
#   MESSAGE 1 -- the moment an evening consultation report of today is on the server (a new one, or an evening re-export with the
#     same bytes) and the follow-up log of today is not: "Consultation report aa gayi ✓ / Ab Follow-up log export kijiye". When the
#     parchi check's own push goes out at that moment and would say "PC band kar sakte hain", that push asks for the log instead --
#     one message, not two, and never "PC band" while the log is missing.
#   MESSAGE 2 -- once message 1 went and the follow-up log arrives: "✓ <day>: dono Docterz report aa gayi / Kuch nahi karna -- PC band
#     kar sakte hain" (after the closing; before it, "Kuch nahi karna"; while the parchi check still has work, it says so instead).
#   "The log is on the server" is docterz_missing_alert.read_day's own rule (a current follow-up log of the day reaching the next
#   call day, S507) -- the 21:45 alert and Aaj ka kaam read the same, nothing re-invented here.
#   Each message is CLAIMED in evening_fu_nudge before it is sent (once per day, a crash never sends twice), under the evening
#   check's own lock. Same people and road as the parchi check (EVCHK_TO; callback_clock.send). Pushes only from the live database.
#   Nothing on an off day, a not-sitting day, or before the evening window. EVCHK_FU=0 turns it off (the evening as it was).
#   Runs inside the every-minute sweep (19:00-22:59 Mon-Sat, straight after each Drive pickup) and right after each export's own
#   check (the reception PC's direct upload) -- so within the minute.
S1181_VERSION = "S1181 1"
S1181_DDL = """
CREATE TABLE IF NOT EXISTS evening_fu_nudge (
  day        TEXT PRIMARY KEY,
  asked_at   TEXT NOT NULL DEFAULT '',
  asked_sent TEXT NOT NULL DEFAULT '',
  done_at    TEXT NOT NULL DEFAULT '',
  done_sent  TEXT NOT NULL DEFAULT ''
);
"""
S1181_ASK_T = "Consultation report aa gayi ✓"
S1181_ASK_B = "Ab Follow-up log export kijiye — dono report ke baad PC band karein"


def s1181_on():
    return cfg("EVCHK_FU", "1").lower() not in ("0", "off", "no", "false")


def _s1181_ensure(con):
    con.executescript(S1181_DDL)


def _s1181_db_path(con):
    try:
        return con.execute("PRAGMA database_list").fetchone()[2] or ""
    except Exception:                                     # noqa: BLE001
        return ""


def _s1181_mal():
    if PORTAL_DIR not in sys.path:
        sys.path.insert(0, PORTAL_DIR)
    import docterz_missing_alert as M                     # noqa: PLC0415 -- its read_day is the one rule for 'the log came'
    return M


def s1181_state(con, day):
    """{'cons', 'fu', 'mark'} for `day` by docterz_missing_alert.read_day, or None when it cannot be read."""
    path = _s1181_db_path(con)
    if not path:
        return None
    try:
        st = _s1181_mal().read_day(path, dt.date.fromisoformat(day))
    except Exception:                                     # noqa: BLE001
        return None
    return {"cons": bool(st.get("cons")), "fu": bool(st.get("fu")), "mark": bool(st.get("cons_mark"))}


def s1181_evening_cons(con, day):
    """True when a consultation report of `day` reached the server in the evening window -- a new one or an evening re-export of the
    same bytes (status duplicate) -- and the day has a current consultation report."""
    if not _has(con, "docterz_export"):
        return False
    frm = evening_from(day).strftime("%H:%M")
    try:
        r = con.execute("SELECT 1 FROM docterz_export WHERE kind='consultation' AND business_date=? AND status IN ('current','duplicate') "
                        "AND drive_id NOT LIKE 'offday:%' AND substr(taken_at,1,10)=? AND substr(taken_at,12,5)>=? LIMIT 1",
                        (day, day, frm)).fetchone()
        c = con.execute("SELECT 1 FROM docterz_export WHERE kind='consultation' AND business_date=? AND status='current' LIMIT 1",
                        (day,)).fetchone()
    except sqlite3.Error:
        return False
    return bool(r) and bool(c)


def _s1181_row(con, day):
    if not _has(con, "evening_fu_nudge"):
        _s1181_ensure(con)
    r = con.execute("SELECT asked_at, asked_sent, done_at, done_sent FROM evening_fu_nudge WHERE day=?", (day,)).fetchone()
    if r is None:
        con.execute("INSERT OR IGNORE INTO evening_fu_nudge (day) VALUES (?)", (day,))
        con.commit()
        r = con.execute("SELECT asked_at, asked_sent, done_at, done_sent FROM evening_fu_nudge WHERE day=?", (day,)).fetchone()
    return r


def _s1181_claim(con, day, col, at):
    """Claim one message for the day: True only for the run that writes the stamp."""
    cur = con.execute("UPDATE evening_fu_nudge SET %s=? WHERE day=? AND %s=''" % (col, col), (_stamp(at), day))
    con.commit()
    return cur.rowcount == 1


def _s1181_note(con, day, col, text):
    con.execute("UPDATE evening_fu_nudge SET %s=? WHERE day=?" % col, (text[:200], day))
    con.commit()


def _s1181_push(con, title, body, day, push):
    who = [w.strip() for w in cfg("EVCHK_TO", TO_DEFAULT).split(",") if w.strip()]
    if not push:
        return "not pushed (asked not to)"
    if not _live(con):
        return "not pushed (not the live database)"
    if not who:
        return "not pushed (no login in EVCHK_TO)"
    res, why = _s1181_send_raw(who, title, body, "evening-fu-" + day)
    return ("sent %d, failed %d, ntfy %d" % tuple(res)) if res else ("not pushed (%s)" % why)


def _s1181_parchi_open(con, day):
    """The latest evening parchi-check outcome of the day is 'missing' (work still open)."""
    try:
        r = con.execute("SELECT outcome FROM evening_check_push WHERE day=? AND outcome IN ('missing','clean','cleared','quiet') "
                        "ORDER BY export_id DESC LIMIT 1", (day,)).fetchone()
    except sqlite3.Error:
        return False
    return bool(r) and r[0] == "missing"


def _s1181_off(con, day):
    """The day is on the clinic's off list (off_days.py's table)."""
    try:
        return bool(con.execute("SELECT 1 FROM clinic_off_day WHERE day=?", (day,)).fetchone())
    except sqlite3.Error:
        return False


def s1181_step(con, push=True, at=None):
    """One look at today: message 1 or message 2 when due. '' when nothing was done."""
    at = at or now_ist()
    day = at.date().isoformat()
    if not s1181_on() or not is_on():
        return ""
    if at.weekday() == 6 or at.time() < evening_from(day):    # never on a Sunday (no call day, no evening sweep)
        return ""
    if _s1181_off(con, day):
        return ""
    if not s1181_evening_cons(con, day):
        return ""
    st = s1181_state(con, day)
    if st is None:
        return "fu: the report state could not be read (docterz_missing_alert) -- nothing sent"
    if not st["cons"] or st["mark"]:
        return ""
    if not push or not _live(con):                        # a no-push look or a copy: say what is due, write nothing
        return "" if st["fu"] else ("fu: ask due, not pushed (%s)" % ("asked not to" if not push else "not the live database"))
    row = _s1181_row(con, day)
    if not st["fu"]:
        if row[0]:
            return ""
        if not _s1181_claim(con, day, "asked_at", at):
            return ""
        sent = _s1181_push(con, S1181_ASK_T, S1181_ASK_B, day, push)
        _s1181_note(con, day, "asked_sent", sent)
        return "fu-ask (%s)" % sent
    if not row[0] or row[2]:
        return ""
    if not _s1181_claim(con, day, "done_at", at):
        return ""
    title = "✓ %s: dono Docterz report aa gayi" % dm(day)
    if _s1181_parchi_open(con, day):
        body = "Follow-up log aa gaya ✓ — parchi ka kaam baaki, desk dekhein"
    elif at.time() >= closing(day):
        body = "Kuch nahi karna — PC band kar sakte hain"
    else:
        body = "Kuch nahi karna"
    sent = _s1181_push(con, title, body, day, push)
    _s1181_note(con, day, "done_sent", sent)
    return "fu-done (%s)" % sent


_s1181_send_raw = _send


def _s1181_rewrite(title, body):
    """The parchi check's all-clear / cleared body asking for the follow-up log instead of 'PC band' or 'Kuch nahi karna'; None when
    the body is not one of those (a list of slips, a refund's radd: sent as it is, message 1 goes separately)."""
    b = body or ""
    if str(title or "").startswith("Dopahar:"):
        return None                                       # the afternoon round asks nothing of the log
    if b.startswith("Kuch nahi karna"):
        return "Parchi theek — ab Follow-up log export kijiye"
    m = re.match(r"Dobara export (\S+) — kaam poora", b)
    if m:
        return "Dobara export %s — parchi poori, ab Follow-up log export kijiye" % m.group(1)
    if "PC band kar sakte hain" in b:
        return b.replace("PC band kar sakte hain", "ab Follow-up log export kijiye")
    return None


def _send(who, title, body, tag):                         # noqa: F811 -- S1181: never 'PC band' while the log is missing
    sent_once = None
    try:
        day = tag[len("evening-"):] if str(tag).startswith("evening-") and not str(tag).startswith("evening-fu-") else ""
        con = _S1181_CON.get("con")
        nb = _s1181_rewrite(title, body) if (day and con is not None and s1181_on()) else None
        if nb is not None:
            dd = dt.date.fromisoformat(day)
            st = s1181_state(con, day) if dd.weekday() != 6 and not _s1181_off(con, day) else None
            if st is not None and st["cons"] and not st["fu"] and not st["mark"]:
                body = nb                                 # set first: a busy database below still never sends 'PC band'
                _s1181_row(con, day)
                if _s1181_claim(con, day, "asked_at", now_ist()):
                    sent_once = _s1181_send_raw(who, title, nb, tag)
                    try:
                        _s1181_note(con, day, "asked_sent", ("parchi push: sent %d, failed %d, ntfy %d" % tuple(sent_once[0]))
                                    if sent_once[0] else ("parchi push: not pushed (%s)" % sent_once[1]))
                    except Exception:                     # noqa: BLE001 -- the note only; the push has gone
                        pass
                    return sent_once
    except Exception:                                     # noqa: BLE001 -- the parchi push always goes, once
        if sent_once is not None:
            return sent_once
    return _s1181_send_raw(who, title, body, tag)


_S1181_CON = {"con": None}
_s1181_on_export_raw = _on_export
_s1181_sweep_raw = sweep


def _on_export(con, export_id, push=True, at=None):       # noqa: F811 -- S1181: the parchi push knows the database
    _S1181_CON["con"] = con
    try:
        return _s1181_on_export_raw(con, export_id, push, at)
    finally:
        _S1181_CON["con"] = None


def _s1181_locked_step(con, push, at):
    lk = _day_lock(con)
    try:
        return s1181_step(con, push, at)
    except Exception as ex:                               # noqa: BLE001 -- one line, the evening check unharmed
        return "fu: %s" % str(ex)[:80]
    finally:
        try:
            fcntl.flock(lk, fcntl.LOCK_UN)
            lk.close()
        except Exception:                                 # noqa: BLE001
            pass


_s1181_on_export_pub = on_export


def on_export(con, export_id, push=True, at=None):        # noqa: F811 -- S1181: the follow-up log looked at straight after
    out = _s1181_on_export_pub(con, export_id, push, at)
    w = _s1181_locked_step(con, push, at)
    return out + ((" · " + w) if w else "")


def sweep(con, push=True, at=None):                       # noqa: F811 -- S1181: every minute at closing, after each Drive pickup
    w0 = _s1181_sweep_raw(con, push, at)
    w1 = _s1181_locked_step(con, push, at)
    return " · ".join(x for x in (w0, w1) if x)
