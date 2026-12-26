"""S1664 -- pull_watchdog.py: while a pull runs (a START with no END after it), judge the previous pull's end (_pull_facts.txt at=),
not 'unknown'. argv[1] live file, argv[2] out file. Each anchor once or the build stops."""
import sys, hashlib
src, out = sys.argv[1], sys.argv[2]
t = open(src, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in t else "\n"
t = t.replace("\r\n", "\n")
def sub(old, new):
    global t
    assert t.count(old) == 1, old[:60]
    t = t.replace(old, new)
sub('''DEF_ALARM = os.path.join(HERE, "_pull_alarm.txt")
''', '''DEF_ALARM = os.path.join(HERE, "_pull_alarm.txt")
FACTS_NAME = "_pull_facts.txt"        # S1664: the last pull's facts; its 'at=' is that pull's end, kept while the next one runs
''')
sub('''def read_stamp(path):''', '''def running_since(path):
    """S1664: the START time of a pull still running (a START line with no END after it), or None.
    The pull rewrites _last_pull.txt with its START first, so while it runs the file has no END at all."""
    try:
        with io.open(path, "r", encoding="utf-8-sig", errors="replace") as fh:
            lines = [l.strip() for l in fh if l.strip()]
    except OSError:
        return None
    for l in reversed(lines):
        if l.startswith("END"):
            return None
        if l.startswith("START"):
            m = END_RE.search(l)
            if not m:
                return None
            d, mo, y, hh, mm, ss = (int(x) for x in m.groups())
            return dt.datetime(y, mo, d, hh, mm, ss, tzinfo=IST)
    return None


def facts_at(path):
    """S1664: the 'at=' time in _pull_facts.txt (written at the end of every pull), or None."""
    try:
        with io.open(path, "r", encoding="utf-8-sig", errors="replace") as fh:
            for l in fh:
                if l.strip().startswith("at="):
                    m = END_RE.search(l)
                    if m:
                        d, mo, y, hh, mm, ss = (int(x) for x in m.groups())
                        return dt.datetime(y, mo, d, hh, mm, ss, tzinfo=IST)
    except OSError:
        pass
    return None


def read_stamp(path):''')
sub('''def check(pull_file, stamp_file, now=None, max_age=MAX_AGE_MIN):
    """The decision, with no side effects. Returns a dict."""
    now = now or now_ist()
    when, note = last_end(pull_file)
    own = read_stamp(stamp_file)
    just_woke = own is None or (now - own).total_seconds() > max_age * 60
    if when is None:
        return {"state": "unknown", "why": note, "age_min": None, "since": None,
                "just_woke": just_woke, "now": now}''', '''def check(pull_file, stamp_file, now=None, max_age=MAX_AGE_MIN, facts_file=None):
    """The decision, with no side effects. Returns a dict.
    S1664: while a pull runs the file holds only its START; the previous pull's end (_pull_facts.txt at=, beside the pull file)
    is judged instead of 'unknown' -- so a pull that hangs still goes 'asleep' 35 minutes after the last one ended. With no facts,
    the START itself is the last sign of life."""
    now = now or now_ist()
    when, note = last_end(pull_file)
    own = read_stamp(stamp_file)
    just_woke = own is None or (now - own).total_seconds() > max_age * 60
    running = None
    if when is None:
        running = running_since(pull_file)
        if running is not None:
            prev = facts_at(facts_file or os.path.join(os.path.dirname(os.path.abspath(pull_file)), FACTS_NAME))
            if prev is not None and prev <= running:
                when, note = prev, "the previous pull (one running since %s)" % running.strftime("%H:%M")
            else:
                when, note = running, "a pull running since %s (the previous end not on file)" % running.strftime("%H:%M")
    if when is None:
        return {"state": "unknown", "why": note, "age_min": None, "since": None,
                "just_woke": just_woke, "now": now, "running": None}''')
sub('''    return {"state": st, "why": note, "age_min": age, "since": when,
            "just_woke": just_woke, "now": now}''', '''    return {"state": st, "why": note, "age_min": age, "since": when,
            "just_woke": just_woke, "now": now, "running": running}''')
sub('''        " (watchdog just woke)" if c["just_woke"] else "")''', '''        " (watchdog just woke)" if c["just_woke"] else "")
    if c.get("running") is not None:
        msg += " (a pull running since %s)" % c["running"].strftime("%H:%M")''')
t = t.replace("\n", nl)
open(out, "w", encoding="utf-8", newline="").write(t)
print(hashlib.md5(open(src, "rb").read()).hexdigest(), "->", hashlib.md5(t.encode("utf-8")).hexdigest())
