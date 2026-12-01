# ---------------------------------------------------------------- S1040 (S587, 01-Dec-2026; the owner's YES 12:14 IST): THE X-RAY NAME BOX COMES
# BACK. A box closed by a stray Enter (or a click) while its photo still sits in the X-ray inbox with the same bad name is shown again
# xray_name_remind_seconds (120) after it was closed, at most xray_name_remind_max (5) times -- with one line on top saying it is a
# reminder. Renaming the photo, or the mailbox moving it out of the inbox, ends the reminders (a new name is judged afresh as before).
# Never while a box is open; only on a pass that has just looked at a still folder; counts to the log, never names. Off with the flag.
XN_CLOSED = [0.0]                                         # when the last box was closed (time.time())
_s1040_box_before = xn_box


def xn_box(t):                                            # noqa: F811 -- S1040: note when it was closed
    try:
        _s1040_box_before(t)
    finally:
        XN_CLOSED[0] = time.time()


def xn_remind_text(bad):
    return "Yaad dila rahe hain -- yeh photo abhi bhi theek nahi hui:\r\n\r\n" + xn_text(bad)


_s1040_pass_before = xray_name_pass


def xray_name_pass(st, cfg, now=None):                    # noqa: F811 -- S1040: the reminders
    now = time.time() if now is None else now
    bad = _s1040_pass_before(st, cfg, now=now)
    try:
        flag = cfg.get("xray_name_flag", True)
        if not flag or str(flag).strip().lower() in ("false", "0", "no", "off"):
            return bad
        xn = st.get("xn")
        if not xn or xn.get("last") != now:               # this pass did not look at the folder
            return bad
        rem = xn.setdefault("remind", {})                 # name -> [shown at, reminders given, why]
        for n, why in bad:
            rem[n] = [now, 0, why]
        my_drive = st.get("my_drive")                    # cold review: list the inbox here -- the base pass can stop early
        inbox = drive_sub(my_drive, cfg["xray_inbox_rel"]) if my_drive else None   # (no Drive, no inbox) with an old picture
        if not inbox:
            return bad
        times = {}
        try:
            for e in os.scandir(inbox):
                if e.is_file() and XN_IMG.search(e.name):
                    times[e.name] = e.stat().st_mtime
        except OSError:
            return bad
        names = set(times)
        for n in list(rem):
            if n not in names:                            # renamed or moved out: done with it
                del rem[n]
        if bad or xn.get("open") or not rem:
            return bad
        if now - xn.get("still_since", now) < max(5, int(cfg.get("xray_name_settle_seconds", 20) or 20)):
            return bad
        every = max(30, int(cfg.get("xray_name_remind_seconds", 120) or 120))
        most = max(0, int(cfg.get("xray_name_remind_max", 5) if cfg.get("xray_name_remind_max", 5) is not None else 5))
        due = sorted((n, v[2]) for n, v in rem.items() if v[1] < most and now - max(v[0], XN_CLOSED[0]) >= every)
        if due:
            verdict = xn_judge(sorted(names), times)      # still bad by the same rule, with the photos' own days?
            due = [(n, why) for n, why in due if verdict.get(n)]
        if due:
            for n, _w in due:
                rem[n][0] = now
                rem[n][1] += 1
            log("x-ray name check: %d photo(s) still not renamed, box shown again (no names in this log)" % len(due))
            xn_show(st, xn_remind_text(due))
    except Exception as ex:                               # noqa: BLE001 -- the reminder never stops the agent
        log("x-ray name reminder FAILED: %s" % ex.__class__.__name__)
    return bad


