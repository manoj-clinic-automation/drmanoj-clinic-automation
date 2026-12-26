#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""job_marks.py -- kit S1624_JOB_PULSE (the parent, S776, 25-Dec-2026; the doctor plan's D8a + D7b items 2 and 4;
CLINIC_DOCTOR_PROTOCOL_v1 §5 items 2 and 4, §8 'job pulse'). NEW.

HIS WORDS: "a loop of automatic resolution as far as possible and automatic detection and escalation comes only when needed";
"build max clubbed together" (25-Dec 19:36).

THE FAULT THIS EXISTS FOR. job_pulse.py (S279) can only see a job's LOG move. A job that runs and prints nothing looks dead; a job
that crashes after printing one line looks alive. At 01:17 on 25-Dec 27 of its 135 jobs read not ALIVE, and nobody could say which
of them were really down. So it was never a check.

WHAT IT DOES
  1. THE MARK. Every clinic cron line ends with one appended piece:  ; /root/finance/pulse_mark.sh <key> $?
     which writes /root/finance/pulse/<key> = "<end epoch> <exit code> <last good end> <failures in a row>". The job itself is not
     touched; the mark runs after it, always exits 0, and prints nothing. Taking the piece away gives the line back byte for byte
     (--unmark), so the crontab can always be put back exactly. Off: /root/finance/_off/S1624_PULSE_OFF (the marks stop being written).
  2. THE CHECK 'jobs' (read by doctor_core.py every 15 minutes). For each marked line, from its own schedule: the slot it should have
     ended after (its last fire time + the sleep it starts with + a grace by how often it runs), and whether a mark has come since.
       missed its slot            S2   (S1 for a backup or the money road; for a job that runs every few minutes, S1 only after 3 slots)
       its last run failed        S2   (S1 likewise)  -- exit 1 of a line that guards itself with flock -n / set -C is BUSY, not failed
       a line with no mark        S3   (a cron line added later without the piece: the kit that added it should carry it)
       a timer whose last run failed (the four clinic systemd timers)  S2
     For the first 48 hours a FAILED reads S3 (some jobs end non-zero by design -- the parent reads them and writes their exits into
     rules.json), and for the first 24 hours a MISSED is at most S2. A line whose first slot since the marks began has not come yet,
     and a job still running, is not judged.
  3. THE TREATMENT (allow-list items 2 and 4, each ONCE per slot and at most once an hour for a job; written on the finding as
     'treated'):
       item 2  a job on the re-run list (the backups; the nightly readers) that MISSED its slot -- or a BACKUP whose last run FAILED --
               is run again, once, exactly as its cron line says (detached; its own mark stamps the end). Only jobs that run once a
               day or less often.
       item 4  a day report (the attendance mails, the call digest, the X-ray day messages, the Docterz-missing alert, the evening
               revenue report, the clean-up plan's morning) that MISSED its slot is run once -- only between 07:00 and 21:45 and within
               3 hours of its slot, never after a FAILED run (a sender that stopped half-way is not sent twice).
     Neither runs until the marks have one clean night: 20 hours since they began, and 4 in 5 of the lines whose slot has come
     carrying a mark. Off: /root/finance/_off/S1624_RERUN_OFF.

  python3 job_marks.py --mark   <crontab file>   the crontab with the marks (stdout); what was marked / left, on stderr
  python3 job_marks.py --unmark <crontab file>   the crontab with every mark taken away, byte for byte (stdout)
  python3 job_marks.py --syntax <crontab file>   sh -n on every marked line; exit 1 if any line does not parse
  python3 job_marks.py --list                    the live crontab's jobs and their marks, in text
No patient data: a script's name, a time, an exit code.

S1638_CAUSES_AND_BOOKS (the parent's S781, 26-Dec-2026). A failed job's finding said only "exit 1" -- the cause sat in the job's own
log on the server, which nobody reads. Now the finding carries it: the log the line writes to (its '>> file'), and from its last lines
the cause. Only the jobs on SAY_CAUSE (backups and tools that print book names, counts and refusals -- never a patient's) are quoted,
digit runs masked, its last three fault lines -- what was held (HOLD / MISS / RATE: the tab and its counts) first (S1639), their own time stamps dropped -- 190 characters; for any other job only the error's kind is given (a Traceback's class, e.g. sqlite3.OperationalError),
never its words. A log that cannot be read says so."""
import datetime as dt
import json
import os
import re
import subprocess
import sys

KIT = "S1624_JOB_PULSE"                                          # + S1631 (each line judged from when it came) + S1638 (the cause) + S1639 (what was held first)
FIN = os.path.dirname(os.path.abspath(__file__))
E = os.environ.get
PULSE = E("PULSE_DIR") or os.path.join(FIN, "pulse")
MARK = E("PULSE_MARK") or "/root/finance/pulse_mark.sh"          # the path written INTO the crontab: never a test path
SINCE = os.path.join(PULSE, ".since")
SEEN = ".seen.json"                                              # S1631: when each marked line first stood in the crontab
RULES = os.path.join(PULSE, "rules.json")
RERUN_OFF = E("PULSE_RERUN_OFF") or os.path.join(FIN, "_off", "S1624_RERUN_OFF")
CRONTAB_CMD = (E("PULSE_CRONTAB") or "crontab -l").split()
NOT_OURS = ("CyberCP", "cleansessions", "acme.sh", "public_html")  # the host's own housekeeping (as job_pulse.py)
TIMERS = ("clinic-certwatch", "clinic-watchdog", "clinic-health-report", "clinic-followup-push")
IST = dt.timedelta(hours=5, minutes=30)

# --- the defaults; rules.json (optional) adds to each list or names the exits that mean 'done' for a key
S1_JOBS = ("finance_backup.sh", "finance_drive_backup.py", "clinic_state_backup.py", "code_bundle.py", "assetapp_backup.py",
           "sheets_pull.py", "petty_backup.py", "docterz_ingest.py", "marg_ingest.py", "bank_match.py", "payments_register.py",
           "docterz_pickup.py")
BACKUPS = ("finance_backup.sh", "finance_drive_backup.py", "clinic_state_backup.py", "code_bundle.py", "assetapp_backup.py",
           "sheets_pull.py", "petty_backup.py", "family_backup.py", "backup_fitlog.py", "backup.sh")
READERS = ("freshness.py", "error_watch.py", "page_crawl.py", "att_source_summary.py")
REPORTS = ("att_mailer.py", "daily_digest.py", "xray_day_messages.py", "docterz_missing_alert.py", "revenue_report.py", "cleanup_plan.py")
REPORT_HOURS = ((7, 0), (21, 45))
REPORT_WITHIN_H = 3
ONCE_A_DAY_MIN = 360                 # a re-run only for a job whose shortest gap is 6 hours or more
CLEAN_NIGHT_H = 20
CLEAN_SHARE = 0.8
FAILED_CALIBRATE_H = 48
MISSED_CALIBRATE_H = 24
TREAT_WAIT_MIN = 90                  # a re-run has this long to leave its mark before the finding opens again

SAY_CAUSE = ("sheets_pull.py", "health_mirror.py", "code_bundle.py", "clinic_state_backup.py", "finance_drive_backup.py",
             "assetapp_backup.py", "petty_backup.py", "finance_backup.sh", "family_backup.py", "backup_fitlog.py")   # S1638
STOP_ONLY = ("push_patient_mirror.py",)   # S1658: a job that handles patients -- only its own 'STOP:' line (and a path on the next) is quoted
CAUSE_WORDS = re.compile(r"(?i)\b(error|fail|failed|refus\w*|denied|cannot|can't|not marking|shrank|zero|exit|exited|missing|hold|miss|"
                         r"rows last run|fall of more|is gone now|"
                         r"not installed|no configuration|timed? ?out|quota|rate limit|unreachable)\b")
EXC_RE = re.compile(r"^([A-Za-z_][\w.]*(?:Error|Exception|Exit|Interrupt))\b")
STAMP_RE = re.compile(r"^\d{4}-\d\d-\d\d \d\d:\d\d(?::\d\d)?(?: IST)?\s*\|?\s*")          # S1639: a log line's own time
SPECIFIC = re.compile(r"\b(HOLD|MISS|RATE)\b|rows last run|is gone now")                  # S1639
LOG_RE = re.compile(r"(?:^|\s)(?:1|2|&)?>>?\s*(/\S+)")
MARK_RE = re.compile(r" ; (\S+/pulse_mark\.sh) ([A-Za-z0-9._-]+) \$\?")
SCRIPT_RE = re.compile(r'((?:/[A-Za-z0-9_.\-]+)*/)?([A-Za-z0-9_\-]+\.(?:py|sh))')
SLEEP_RE = re.compile(r"^\s*sleep\s+(\d+)\s*;")
BUSY_RE = re.compile(r"flock\s+(?:-\S+\s+)*-n\b|flock\s+-n|set\s+-C")


def now():
    v = E("DOCTOR_NOW", "")
    return dt.datetime.fromisoformat(v) if v else (dt.datetime.utcnow() + IST).replace(microsecond=0)


def stamp(t):
    return t.strftime("%Y-%m-%d %H:%M:%S")


def ist_of(epoch):
    return (dt.datetime.utcfromtimestamp(float(epoch)) + IST).replace(microsecond=0)


# =============================================================================================== reading one crontab line
def split_line(raw):
    """A crontab line -> dict(sched=[5 fields], cmd_start, cmd_end) with the command's span in `raw`, or None for a line that is
    not a schedule (blank, comment, NAME=value, @reboot ...). cmd_end is where the command stops: before the trailing whitespace
    and a shell comment that is outside quotes."""
    s = raw.rstrip("\n")
    if not s.strip() or s.lstrip().startswith("#") or not re.match(r"^\s*[0-9*]", s):
        return None
    m = re.match(r"^(\s*(?:\S+\s+){5})", s)
    if not m:
        return None
    sched = m.group(1).split()
    if len(sched) != 5 or not all(re.match(r"^[0-9*,/\-]+$", f) for f in sched):
        return None
    a = m.end()
    q, i, cut = None, a, len(s)
    while i < len(s):
        c = s[i]
        if c == "\\" and q != "'":
            i += 2
            continue
        if q:
            if c == q:
                q = None
        elif c in ("'", '"'):
            q = c
        elif c == "#" and i > a and s[i - 1] in " \t":
            cut = i
            break
        i += 1
    e = cut
    while e > a and s[e - 1] in " \t":
        e -= 1
    return dict(sched=sched, start=a, end=e, cmd=s[a:e], quote_open=q is not None)


def label_of(cmd, tail=""):
    """The script a line runs (as job_pulse.py names it): its name, and the folder it sits in when the line says one. A line that
    names no .py / .sh (python -c '...') is named by its tag comment (# S1103_GST -> S1103_GST), else by its first word."""
    c = re.sub(r"\d?>>?\s*\S+", " ", MARK_RE.sub("", cmd))              # redirect targets (logs, /dev/null) are not the job
    best = None
    for m in SCRIPT_RE.finditer(c):
        if m.group(2) != "pulse_mark.sh":
            best = m
            break
    if best is None:
        tag = re.search(r"#\s*([A-Za-z0-9_\-]+)", tail or "")
        if tag:
            return tag.group(1), ""
        w = [x for x in c.split() if not x.startswith(("[", "-", "("))] or ["job"]
        return w[0].split("/")[-1], ""
    folder = (best.group(1) or "").rstrip("/").split("/")[-1]
    if not folder:
        d = re.search(r"\bcd\s+(\S+)", c)
        folder = d.group(1).rstrip("/").split("/")[-1] if d else ""
    return best.group(2), folder


def log_of(cmd):
    """S1638: the file a cron line writes its output to (the first '>> /path' or '> /path' that is not /dev/null), or ''."""
    for m in LOG_RE.finditer(MARK_RE.sub("", cmd or "")):
        if m.group(1) != "/dev/null":
            return m.group(1)
    return ""


def _mask(s):
    return re.sub(r"\d{5,}", lambda m: "#" * 3 + m.group(0)[-2:], s)        # no number of five digits or more is carried whole


def cause_of(name, path, tail_bytes=8192):
    """S1638: -> the cause of a failed run, in a few words, from the end of its log; '' when there is nothing to say.
    SAY_CAUSE jobs: the last line that names a fault (CAUSE_WORDS), masked, 140 characters. Any other job: the kind of the last
    Python error in the log only (its class), never its message."""
    if not path:
        return ""
    try:
        with open(path, "rb") as fh:
            fh.seek(0, 2)
            n = fh.tell()
            fh.seek(max(0, n - tail_bytes))
            lines = [x.strip() for x in fh.read().decode("utf-8", "replace").splitlines() if x.strip()]
    except OSError as ex:
        return "its log %s could not be read (%s)" % (path, type(ex).__name__)
    if not lines:
        return "its log %s is empty" % path
    if any(name == x or name.endswith("/" + x) for x in STOP_ONLY):          # S1658: never any other line of its log
        for i in range(len(lines) - 1, max(-1, len(lines) - 81), -1):
            if lines[i].startswith("STOP:"):
                nxt = lines[i + 1] if i + 1 < len(lines) and re.match(r"^/[\w./-]+$", lines[i + 1]) else ""
                return "log: " + _mask((lines[i] + (" " + nxt if nxt else "")))[:190]
        return "its log is %s (no STOP line)" % path
    if any(name == x or name.endswith("/" + x) for x in SAY_CAUSE):
        said = [STAMP_RE.sub("", x) for x in lines[-40:] if CAUSE_WORDS.search(x)][-3:]   # the specific lines and the summary
        said.sort(key=lambda x: 0 if SPECIFIC.search(x) else 1)             # S1639: what was held (the tab, its counts) first
        return "log: " + _mask(" / ".join(said) if said else STAMP_RE.sub("", lines[-1]))[:190]
    for x in reversed(lines[-80:]):
        m = EXC_RE.match(x)
        if m:
            return "log: a %s (words not shown)" % m.group(1)[:60]
    return "its log is %s" % path


def ours(raw):
    return not any(k in raw for k in NOT_OURS)


def why_not_markable(raw, sp):
    cmd = sp["cmd"]
    if sp["quote_open"]:
        return "a quote is not closed"
    if re.search(r"(?<!\\)%", cmd):
        return "an unescaped % (cron cuts the line there)"
    t = cmd.rstrip()
    if t.endswith(";") or t.endswith("|") or t.endswith("\\") or t.endswith("&&") or t.endswith("||"):
        return "the command ends with %r" % t[-2:]
    if re.search(r"(?<![&>|])&\s*$", t):
        return "the command ends in the background (&)"
    return ""


def marks_in(text):
    """[(line_no, key)] of every mark in a crontab text."""
    out = []
    for n, raw in enumerate(text.splitlines(), 1):
        for m in MARK_RE.finditer(raw):
            out.append((n, m.group(2)))
    return out


def add_marks(text):
    """The crontab text with the mark appended to each clinic line that has none -> (new_text, report lines). The key is the
    script's name; the same name from another folder is prefixed with the folder; the second, third ... line of the same script
    gets .2, .3 (in the order of the crontab). Keys already written are kept and never handed out again."""
    lines = text.split("\n")
    taken = {k for _n, k in marks_in(text)}
    plan, folders = [], {}
    for i, raw in enumerate(lines):
        sp = split_line(raw)
        if sp is None or not ours(raw) or MARK_RE.search(raw):
            continue
        name, folder = label_of(sp["cmd"], raw[sp["end"]:])
        folders.setdefault(name, set()).add(folder)
        plan.append((i, raw, sp, name, folder))
    report, uses = [], {}
    for i, raw, sp, name, folder in plan:
        why = why_not_markable(raw, sp)
        if why:
            report.append("LEFT   line %d (%s): %s" % (i + 1, name, why))
            continue
        base = name if len(folders.get(name, ())) <= 1 or not folder else "%s-%s" % (folder, name)
        base = re.sub(r"[^A-Za-z0-9._-]", "_", base)[:60] or "job"
        n = uses.get(base, 0) + 1
        key = base if n == 1 else "%s.%d" % (base, n)
        while key in taken:
            n += 1
            key = "%s.%d" % (base, n)
        uses[base] = n
        taken.add(key)
        lines[i] = raw[:sp["end"]] + " ; %s %s $?" % (MARK, key) + raw[sp["end"]:]
        report.append("MARKED line %d: %s" % (i + 1, key))
    return "\n".join(lines), report


def strip_marks(text):
    return "\n".join(MARK_RE.sub("", raw) for raw in text.split("\n"))


def syntax(text, sh="/bin/sh"):
    """sh -n on every marked line's command -> [(line_no, error)]."""
    bad = []
    for n, raw in enumerate(text.split("\n"), 1):
        sp = split_line(raw)
        if sp is None or not MARK_RE.search(raw):
            continue
        cmd = sp["cmd"].replace("\\%", "%")
        p = subprocess.run([sh, "-n", "-c", cmd], capture_output=True, text=True, timeout=20)
        if p.returncode != 0:
            bad.append((n, (p.stderr or "error").strip()[:160]))
    return bad


# =============================================================================================== a schedule's times (IST, as cron)
def _field(spec, lo, hi):
    out = set()
    for part in str(spec).split(","):
        step = 1
        if "/" in part:
            part, _, st = part.partition("/")
            if not st.isdigit() or int(st) == 0:
                return None
            step = int(st)
        if part in ("*", ""):
            a, b = lo, hi
        elif "-" in part:
            a, _, b = part.partition("-")
            if not (a.isdigit() and b.isdigit()):
                return None
            a, b = int(a), int(b)
        elif part.isdigit():
            a = b = int(part)
            if "/" in str(spec):
                b = hi
        else:
            return None
        if a > b or a < lo or b > hi:
            return None
        out.update(range(a, b + 1, step))
    return out or None


class Sched:
    def __init__(self, f):
        self.ok = True
        S = [_field(f[0], 0, 59), _field(f[1], 0, 23), _field(f[2], 1, 31), _field(f[3], 1, 12), _field(f[4], 0, 7)]
        if any(s is None for s in S):
            self.ok = False
            return
        self.mi, self.ho, self.dom, self.mon, dw = S
        self.dow = {0 if d == 7 else d for d in dw}
        self.dom_star, self.dow_star = f[2] == "*", f[4] == "*"
        self.mi_desc, self.ho_desc = sorted(self.mi, reverse=True), sorted(self.ho, reverse=True)
        self.mi_asc, self.ho_asc = sorted(self.mi), sorted(self.ho)

    def day_ok(self, d):
        if d.month not in self.mon:
            return False
        dok, wok = d.day in self.dom, ((d.weekday() + 1) % 7) in self.dow
        if self.dom_star and self.dow_star:
            return True
        if self.dom_star:
            return wok
        if self.dow_star:
            return dok
        return dok or wok

    def last_fire(self, before, days=400):
        """The newest fire time <= before (to the minute), or None."""
        b = before.replace(second=0, microsecond=0)
        d = b.date()
        for k in range(days):
            day = d - dt.timedelta(days=k)
            if not self.day_ok(day):
                continue
            for h in self.ho_desc:
                if k == 0 and h > b.hour:
                    continue
                for m in self.mi_desc:
                    if k == 0 and h == b.hour and m > b.minute:
                        continue
                    return dt.datetime(day.year, day.month, day.day, h, m)
        return None

    def fires(self, a, b, limit=5000):
        """Fire times in (a, b], oldest first."""
        out, d = [], a.date()
        while d <= b.date() and len(out) < limit:
            if self.day_ok(d):
                for h in self.ho_asc:
                    for m in self.mi_asc:
                        t = dt.datetime(d.year, d.month, d.day, h, m)
                        if a < t <= b:
                            out.append(t)
            d += dt.timedelta(days=1)
        return out

    def min_gap(self, t):
        f = self.fires(t - dt.timedelta(days=8), t)
        g = [int((y - x).total_seconds() // 60) for x, y in zip(f, f[1:])]
        return min(g) if g else 10080


def grace_min(gap, sleep_s):
    base = 10 if gap <= 15 else (20 if gap <= 60 else 90)
    return base + int(sleep_s // 60) + 1


# =============================================================================================== the marks on disk
def read_pulse(key, d=None):
    try:
        with open(os.path.join(d or PULSE, key), encoding="ascii", errors="replace") as fh:
            p = fh.read().split()
        end, rc = int(p[0]), int(p[1])
        ok = int(p[2]) if len(p) > 2 else 0
        n = int(p[3]) if len(p) > 3 else 0
        return dict(end=ist_of(end), rc=rc, ok=ist_of(ok) if ok else None, fails=n)
    except (OSError, ValueError, IndexError):
        return None


def read_since(d=None):
    try:
        with open(os.path.join(d or PULSE, ".since"), encoding="ascii") as fh:
            return ist_of(int(fh.read().split()[0]))
    except (OSError, ValueError, IndexError):
        return None


def read_seen(d=None):
    """S1631: {key: epoch} -- when each marked line was first seen in the crontab (0 = as old as the marks). None when the file is
    not there."""
    try:
        with open(os.path.join(d or PULSE, SEEN), encoding="utf-8") as fh:
            x = json.load(fh)
        return {str(k): int(v) for k, v in x.items()} if isinstance(x, dict) else None
    except (OSError, ValueError, TypeError):
        return None


def write_seen(m, d=None):
    """Atomic; best effort (a read-only folder, a walk: nothing written, nothing raised)."""
    try:
        p = os.path.join(d or PULSE, SEEN)
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(m, fh, sort_keys=True)
        os.replace(tmp, p)
        return True
    except OSError:
        return False


def _epoch(t):
    return int((t - IST - dt.datetime(1970, 1, 1)).total_seconds())


def rules(d=None):
    r = dict(s1=list(S1_JOBS), backups=list(BACKUPS), readers=list(READERS), reports=list(REPORTS), ok_exit={})
    try:
        with open(os.path.join(d or PULSE, "rules.json"), encoding="utf-8") as fh:
            x = json.load(fh)
        for k in ("s1", "backups", "readers", "reports"):
            r[k] += [str(v) for v in (x.get(k) or [])]
        r["ok_exit"] = {str(k): [int(c) for c in v] for k, v in (x.get("ok_exit") or {}).items()}
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return r


def running(name, procs=None):
    """True when a process other than this one runs the script `name` now."""
    me = os.getpid()
    if procs is not None:
        return any(name in c for c in procs)
    try:
        for p in os.listdir("/proc"):
            if not p.isdigit() or int(p) == me:
                continue
            try:
                with open("/proc/%s/cmdline" % p, "rb") as fh:
                    c = fh.read().replace(b"\0", b" ").decode("utf-8", "replace")
            except OSError:
                continue
            if name in c and "job_marks.py" not in c and "doctor_core.py" not in c:
                return True
    except OSError:
        pass
    return False


def crontab_text():
    try:
        p = subprocess.run(CRONTAB_CMD, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError) as ex:
        raise RuntimeError("the crontab could not be read (%s)" % type(ex).__name__)
    if p.returncode != 0:
        raise RuntimeError("the crontab could not be read (%s)" % (p.stderr or "").strip()[:80])
    return p.stdout


def cron_env(text):
    env = {"HOME": "/root", "LOGNAME": "root", "USER": "root", "SHELL": "/bin/sh", "PATH": "/usr/bin:/bin"}
    for raw in text.splitlines():
        m = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$", raw)
        if m and not re.match(r"^\s*[0-9*@]", raw):
            v = m.group(2).strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
                v = v[1:-1]
            env[m.group(1)] = v
    return env


def _in(name, lst):
    return any(name == x or name.endswith("-" + x) or name.split("-")[-1] == x for x in lst)


def is_s1(name, r):
    return _in(name, r["s1"]) or "backup" in name


# =============================================================================================== the check
def judge(text, t, pulse_dir=None, procs=None, systemd=None):
    """The crontab text + the marks -> (items, jobs). items: the findings now (the doctor's shape); jobs: every marked line's facts
    (for the treatment and --list)."""
    since = read_since(pulse_dir)
    if since is None:
        raise RuntimeError("the marks have not begun (%s is not there)" % os.path.join(pulse_dir or PULSE, ".since"))
    r = rules(pulse_dir)
    age_h = (t - since).total_seconds() / 3600.0
    items, jobs = [], []
    seen0 = read_seen(pulse_dir)                                     # S1631: a line is judged only from when it first stood here
    seen = dict(seen0) if seen0 is not None else {}
    keys_now = []
    for n, raw in enumerate(text.split("\n"), 1):
        sp = split_line(raw)
        if sp is None or not ours(raw):
            continue
        m = MARK_RE.search(raw)
        name, _folder = label_of(sp["cmd"], raw[sp["end"]:])
        if not m:
            if age_h >= 1:
                items.append(dict(key="unmarked " + name[:80], severity="S3", project="parent", last=stamp(t),
                                  what="A scheduled job leaves no run mark — %s" % name,
                                  evidence="crontab line %d (%s) has no '; pulse_mark.sh <key> $?' at its end: the doctor cannot see if it ran"
                                           % (n, " ".join(sp["sched"]))))
            continue
        key = m.group(2)
        keys_now.append(key)
        if key not in seen:                                          # S1631: no file yet, or a line that has left a mark before =
            seen[key] = 0 if (seen0 is None or read_pulse(key, pulse_dir)) else _epoch(t)   # as old as the marks (0)
        start = max(since, ist_of(seen[key])) if seen[key] else since
        sc = Sched(sp["sched"])
        if not sc.ok:
            continue
        sl = SLEEP_RE.match(sp["cmd"])
        sleep_s = int(sl.group(1)) if sl else 0
        gap = sc.min_gap(t)
        g = grace_min(gap, sleep_s)
        due = sc.last_fire(t - dt.timedelta(minutes=g))
        pu = read_pulse(key, pulse_dir)
        busy_line = bool(BUSY_RE.search(sp["cmd"]))
        j = dict(key=key, name=name, line=n, cmd=MARK_RE.sub("", sp["cmd"]), raw_cmd=sp["cmd"], gap=gap, grace=g, due=due, pulse=pu,
                 busy_line=busy_line, s1=is_s1(name, r), state="ok")
        jobs.append(j)
        if due is None or due < start:
            j["state"] = "waiting"                                   # its first slot since the marks began (S1631: since the line came) has not come
            continue
        last_end = pu["end"] if pu else None
        if last_end is None or last_end < due:
            if running(name, procs):
                j["state"] = "running"
                if (t - due).total_seconds() > 6 * 3600:
                    items.append(dict(key="running " + key, severity="S2", project=project_of(name, sp["cmd"]), last=stamp(t),
                                      what="A scheduled job has been running for over 6 hours — %s" % key,
                                      evidence="%s's slot %s; it is still running at %s" % (key, stamp(due)[5:16], stamp(t)[11:16])))
                continue
            missed_n = len(sc.fires(max(last_end or start, start), t - dt.timedelta(minutes=g)))
            sev = "S2"
            if j["s1"] and (gap >= 60 or missed_n >= 3):
                sev = "S1"
            if age_h < MISSED_CALIBRATE_H and sev == "S1":
                sev = "S2"
            j["state"] = "missed"
            j["missed_n"] = missed_n
            items.append(dict(key=key, severity=sev, project=project_of(name, sp["cmd"]), last=stamp(due),
                              what="A scheduled job missed its time — %s" % key,
                              evidence="%s should have run at %s (%s; allowed %d min): %s%s" % (
                                  key, stamp(due)[5:16], " ".join(sp["sched"]), g,
                                  ("last run ended %s" % stamp(last_end)[5:16]) if last_end else
                                  ("no run since the marks began" if start == since else "no run since the line came %s" % stamp(start)[5:16]),
                                  (" · %d slots missed" % missed_n) if missed_n > 1 else "")))
            continue
        rc = pu["rc"]
        if rc == 0 or rc in r["ok_exit"].get(key, []) or (rc == 1 and busy_line):
            continue
        sev = "S1" if j["s1"] else "S2"
        note = ""
        if age_h < FAILED_CALIBRATE_H:
            sev, note = "S3", "first two days of the marks: some jobs end non-zero by design; judged in full from %s" % stamp(
                since + dt.timedelta(hours=FAILED_CALIBRATE_H))[:16]
        j["state"] = "failed"
        items.append(dict(key=key, severity=sev, project=project_of(name, sp["cmd"]), last=stamp(pu["end"]), note=note,
                          what="A scheduled job ended with an error — %s" % key,
                          evidence="%s's last run ended %s with exit %d%s%s" % (
                              key, stamp(pu["end"])[5:16], rc, (" · %d failures in a row" % pu["fails"]) if pu["fails"] > 1 else "",
                              (" · last good run %s" % stamp(pu["ok"])[5:16]) if pu.get("ok") else " · no good run since the marks began") +
                              ((" · " + cause_of(name, log_of(sp["cmd"]))) if log_of(sp["cmd"]) else "")))
    keep = {k: seen[k] for k in keys_now if k in seen}              # S1631: a line taken out and put back later is new again
    if keep != (seen0 or {}):
        write_seen(keep, pulse_dir)
    for unit, res, code in (systemd if systemd is not None else timers()):
        if res and res != "success":
            items.append(dict(key="timer " + unit, severity="S2", project="parent", last=stamp(t),
                              what="A scheduled timer's last run failed — %s" % unit,
                              evidence="systemd: %s.service Result=%s, exit status %s" % (unit, res, code)))
    return items, jobs


def project_of(name, cmd):
    c = cmd.lower()
    if "/marg_ingest/" in c or name.startswith(("marg_", "spine_", "sale_attribution", "export_watch", "salts_", "pharm_", "expiry_",
                                                "stock_", "order_", "amir_", "darpan_")):
        return "sanj"
    if name.startswith("lab_") or "/labdata/" in c:
        return "nk"
    if "/assetapp/" in c or "/shared/" in c:
        return "scan"
    return "parent"


def timers():
    out = []
    for u in TIMERS:
        try:
            p = subprocess.run(["systemctl", "show", "%s.service" % u, "-p", "Result", "-p", "ExecMainStatus"], capture_output=True,
                               text=True, timeout=15)
            d = dict(x.split("=", 1) for x in p.stdout.splitlines() if "=" in x)
            out.append((u, d.get("Result", ""), d.get("ExecMainStatus", "")))
        except (OSError, subprocess.SubprocessError, ValueError):
            continue
    return out


# =============================================================================================== the treatment (allow-list 2 and 4)
RERUN_SCHEMA = ("CREATE TABLE IF NOT EXISTS clinic_job_rerun (key TEXT NOT NULL, slot TEXT NOT NULL, at TEXT NOT NULL, item TEXT NOT NULL, "
                "why TEXT NOT NULL DEFAULT '', PRIMARY KEY (key, slot))")


def clean_night(jobs, t, since):
    judged = [j for j in jobs if j["state"] != "waiting"]
    if (t - since).total_seconds() / 3600.0 < CLEAN_NIGHT_H:
        return False, "the marks began %s; re-runs start after one clean night (%d h)" % (stamp(since)[5:16], CLEAN_NIGHT_H)
    if not judged:
        return False, "no line has reached its slot yet"
    have = sum(1 for j in judged if j["pulse"])
    if have < CLEAN_SHARE * len(judged):
        return False, "only %d of %d lines past their slot carry a mark: re-runs held" % (have, len(judged))
    return True, ""


def _report_window(t, due):
    a, b = REPORT_HOURS
    hm = (t.hour, t.minute)
    return a <= hm <= b and (t - due).total_seconds() <= REPORT_WITHIN_H * 3600


def treat(con, items, jobs, t, text, runner=None, since=None):
    """Allow-list items 2 and 4 on this run's findings. Changes the items it treats (state 'treated', the evidence says what was done)
    and writes clinic_job_rerun. -> words (for the log)."""
    con.execute(RERUN_SCHEMA)
    since = since or read_since()
    if os.path.exists(RERUN_OFF):
        return "re-runs off (%s)" % RERUN_OFF
    ok, why = clean_night(jobs, t, since) if since else (False, "the marks have not begun")
    by = {j["key"]: j for j in jobs}
    r = rules()
    env = cron_env(text)
    said = []
    for it in items:
        j = by.get(it["key"])
        if not j or j["state"] not in ("missed", "failed"):
            continue
        slot = stamp(j["due"]) if j["state"] == "missed" else "failed " + stamp(j["pulse"]["end"])
        prev = con.execute("SELECT at, item FROM clinic_job_rerun WHERE key=? AND slot=?", (j["key"], slot)).fetchone()
        if prev:
            mins = (t - dt.datetime.fromisoformat(prev[0])).total_seconds() / 60.0
            if mins <= TREAT_WAIT_MIN:
                it["state"] = "treated"
                it["evidence"] = (it["evidence"] + " · re-ran once at %s (allow-list %s); waiting for its mark" % (prev[0][11:16], prev[1]))[:300]
            else:
                it["evidence"] = (it["evidence"] + " · re-ran once at %s (allow-list %s): still no good run" % (prev[0][11:16], prev[1]))[:300]
            continue
        name = j["name"]
        kind = ""
        if j["state"] == "missed" and j["gap"] >= ONCE_A_DAY_MIN and (_in(name, r["backups"]) or _in(name, r["readers"])):
            kind = "2"
        elif j["state"] == "failed" and j["gap"] >= ONCE_A_DAY_MIN and _in(name, r["backups"]) and it["severity"] != "S3":
            kind = "2"
        elif j["state"] == "missed" and _in(name, r["reports"]) and _report_window(t, j["due"]):
            kind = "4"
        if not kind:
            continue
        if not ok:
            it["evidence"] = (it["evidence"] + " · not re-run: " + why)[:300]
            continue
        hour = stamp(t - dt.timedelta(hours=1))
        if con.execute("SELECT 1 FROM clinic_job_rerun WHERE key=? AND at>?", (j["key"], hour)).fetchone():
            continue                                                 # once an hour for a job, whatever the slot
        try:
            (runner or _run)(j["raw_cmd"], env)
        except Exception as ex:                                      # noqa: BLE001 -- the finding stays open and says why
            it["evidence"] = (it["evidence"] + " · re-run could not start: %s" % type(ex).__name__)[:300]
            continue
        con.execute("INSERT INTO clinic_job_rerun (key, slot, at, item, why) VALUES (?,?,?,?,?)", (j["key"], slot, stamp(t), kind, j["state"]))
        con.commit()
        it["state"] = "treated"
        it["evidence"] = (it["evidence"] + " · re-ran once at %s (allow-list %s)" % (stamp(t)[11:16], kind))[:300]
        said.append("%s re-run (%s)" % (j["key"], kind))
    return "; ".join(said) or ("re-runs held: " + why if not ok else "nothing to re-run")


def _run(cmd, env):
    """The cron line's own command, detached, as cron would run it (its mark stamps the end)."""
    home = env.get("HOME", "/root")
    subprocess.Popen(["/bin/sh", "-c", cmd.replace("\\%", "%")], cwd=home if os.access(home, os.X_OK) else "/", env=env, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True)


def doctor_items(con, t, text=None, runner=None):
    """For doctor_core.py's check 'jobs': the findings, after the treatment. Raises RuntimeError when it cannot judge."""
    if read_since() is None:
        raise RuntimeError("the marks have not begun (%s is not there)" % SINCE)
    text = crontab_text() if text is None else text
    items, jobs = judge(text, t)
    words = treat(con, items, jobs, t, text, runner=runner)
    print("S1624 jobs: %d marked, %d findings; %s" % (len(jobs), len(items), words), file=sys.stderr)
    return items


# =============================================================================================== by hand
def main(argv):
    if len(argv) == 2 and argv[0] in ("--mark", "--unmark", "--syntax"):
        with open(argv[1], encoding="utf-8") as fh:
            text = fh.read()
        if argv[0] == "--mark":
            new, rep = add_marks(text)
            sys.stdout.write(new)
            for x in rep:
                print(x, file=sys.stderr)
            print("SUMMARY marked %d left %d" % (sum(1 for x in rep if x.startswith("MARKED")), sum(1 for x in rep if x.startswith("LEFT"))),
                  file=sys.stderr)
            return 0
        if argv[0] == "--unmark":
            sys.stdout.write(strip_marks(text))
            return 0
        bad = syntax(text)
        for n, e in bad:
            print("line %d: %s" % (n, e))
        print("SYNTAX %s (%d marked lines)" % ("ok" if not bad else "BAD %d" % len(bad), len(marks_in(text))))
        return 1 if bad else 0
    if argv[:1] == ["--list"]:
        t = now()
        items, jobs = judge(crontab_text(), t)
        for j in jobs:
            p = j["pulse"]
            print("%-34s %-8s due %s  last %s rc %s" % (j["key"][:34], j["state"], stamp(j["due"])[5:16] if j["due"] else "-",
                                                        stamp(p["end"])[5:16] if p else "-", p["rc"] if p else "-"))
        for it in items:
            print("FINDING %s %s | %s" % (it["severity"], it["key"], it["evidence"][:120]))
        return 0
    print(__doc__.split("\n\n")[-1])
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
