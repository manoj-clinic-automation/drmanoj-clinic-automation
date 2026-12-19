#!/usr/bin/env python3
"""nightly_guard.py -- kit S415_NIGHTLY_SELFHEAL (F-630), S1481_NIGHTLY_UNFINISHED (19-Dec-2026).
Called by NIGHTLY.bat when the MORNING task starts it (argument 'morning', 07:30 or at log-on).
Exit 3 = today's night is done (or is running now, or was already re-run twice): nothing to do.
Exit 0 = no run today, or today's run was CUT SHORT: NIGHTLY.bat carries on with the whole run.
S1481: it read REBUILD_REPORT_LATEST.txt alone, the FIRST of the night's reports, so a run cut by a PC restart
after it (19-Dec, 03:21) passed for a finished night. Now every report must be today's.
Reads the five reports only; writes one line (and the re-run count) to reports\\."""
import datetime as dt, os, re, sys

REPORTS = ("REBUILD_REPORT_LATEST.txt", "MAINTENANCE_REPORT_LATEST.txt", "PC_STATE_BACKUP_LATEST.txt",
           "CANON_SUMS_LATEST.txt", "UNREAD_LISTS_LATEST.txt")     # in the order the night writes them
RUNNING_MIN = 60     # a whole night takes about 30 minutes
MAX_RERUNS = 2       # a step that can never write its report must not start the night at every log-on


def when_of(path):
    """The report's own 'when' as a datetime; None = no report or no such line."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                m = re.match(r"\s*when\s*:\s*(\d{4}-\d{2}-\d{2})(?:[ T](\d{2}:\d{2}(?::\d{2})?))?", line)
                if m:
                    t = m.group(2) or "00:00:00"
                    return dt.datetime.strptime(m.group(1) + " " + (t if len(t) == 8 else t + ":00"), "%Y-%m-%d %H:%M:%S")
    except (OSError, ValueError):
        pass
    return None


def boot_time(now):
    """When this PC last started; None if it cannot be told."""
    try:
        import ctypes
        fn = ctypes.windll.kernel32.GetTickCount64
        fn.restype = ctypes.c_ulonglong
        return now - dt.timedelta(milliseconds=fn())
    except Exception:
        return None


def reruns(path, today):
    try:
        with open(path, encoding="utf-8") as f:
            d, n = f.read().split()[:2]
        return int(n) if d == today else 0
    except (OSError, ValueError):
        return 0


def decide(tools, now, boot):
    """(exit code, the line for the note). Counts a re-run when it orders one."""
    today = now.date()
    w = [(r, when_of(os.path.join(tools, r))) for r in REPORTS]
    first = w[0][1]
    if first is None or first.date() != today:
        return 0, "no run today yet (last report %s). Running the nightly now." % (first.date().isoformat() if first else "none")
    missing = [r for r, t in w if t is None or t.date() != today]
    if not missing:
        return 3, "the 03:10 run already happened today (%s), all %d reports. Nothing to do." % (today.isoformat(), len(w))
    last = max(t for r, t in w if t is not None and t.date() == today)
    cut = boot is not None and boot > last
    if not cut and (now - last) < dt.timedelta(minutes=RUNNING_MIN):
        return 3, "today's run is still going (last report %s; to come: %s). Nothing to do." % (last.strftime("%H:%M:%S"), ", ".join(missing))
    count = os.path.join(tools, "reports", "NIGHTLY_RERUN_COUNT.txt")
    n = reruns(count, today.isoformat())
    if n >= MAX_RERUNS:
        return 3, "today's run is not complete (missing: %s) and was already run again %d times. Not again today." % (", ".join(missing), n)
    with open(count, "w", encoding="utf-8") as f:
        f.write("%s %d\n" % (today.isoformat(), n + 1))
    return 0, "today's run was CUT SHORT after %s (missing: %s). Running the nightly again now." % (last.strftime("%H:%M:%S"), ", ".join(missing))


def main():
    tools = os.path.dirname(os.path.abspath(__file__))
    now = dt.datetime.now()
    os.makedirs(os.path.join(tools, "reports"), exist_ok=True)
    rc, line = decide(tools, now, boot_time(now))
    with open(os.path.join(tools, "reports", "MORNING_%s.txt" % now.strftime("%Y%m%d_%H%M%S")), "w", encoding="utf-8") as f:
        f.write("MORNING TASK %s -- %s\n" % (now.strftime("%Y-%m-%d %H:%M:%S"), line))
    print(line)
    return rc


if __name__ == "__main__":
    sys.exit(main())
