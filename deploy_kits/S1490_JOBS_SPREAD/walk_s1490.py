#!/usr/bin/env python3
"""walk_s1490.py KIT_DIR CRONTAB_COPY JOB_PULSE.py [--control] -- S1490_JOBS_SPREAD on a copy of the crontab. Reads; starts no job, writes no crontab.
--control: the same questions asked of the crontab as it was (must go red)."""
import datetime as dt
import importlib.util
import re
import subprocess
import sys

kit, cron, pulse = sys.argv[1:4]
control = "--control" in sys.argv


def load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


S, P = load("spread_cron", kit + "/spread_cron.py"), load("job_pulse", pulse)
text = open(cron, encoding="utf-8").read()
new, changed, missing = S.plan(text)
if control:
    new = text
ok = n = 0


def ck(name, good, why=""):
    global ok, n
    n += 1
    ok += bool(good)
    print("%s %d %s%s" % ("ok  " if good else "FAIL", n, name, "" if good else " -- " + str(why)[:200]))


def jobs(t):
    return [S.parts(x) for x in t.split("\n") if S.parts(x)[0]]


def bare(c):
    return re.sub(r"^sleep \d+; ", "", c)


def wait(c):
    m = re.match(r"^sleep (\d+); ", c)
    return int(m.group(1)) if m else 0


old_j, new_j = jobs(text), jobs(new)
ck("the rules are found", len(missing) <= S.MAY_MISS and len(changed) + len(missing) == len(S.RULES), missing)
ck("no command is lost, none is new", set(c for _, c in old_j) == set(bare(c) for _, c in new_j) and len(new_j) == len(old_j) + 2, (len(old_j), len(new_j)))
night = ("order_rules.py tick", "order_flow_due.py write", "order_book.py build")
was, now_ = sorted(x for x in old_j if not any(k in x[1] for k in night)), sorted((s, bare(c)) for s, c in new_j if not any(k in c for k in night))
ck("every other job keeps its times", was == now_, [x for x in now_ if x not in was][:2])


def at(h, m, key, day=dt.date(2026, 12, 21)):
    """Does a line of this job start at h:m on that Monday?"""
    for sch, c in new_j:
        f = sch.split()
        if key in c and m in P._field(f[0], 0, 59) and h in P._field(f[1], 0, 23) and 1 in P._field(f[4], 0, 7) and f[2] == f[3] == "*":
            return True
    return False


ck("the order jobs rest from 9 pm to 9 am", not any(at(h, m, k) for k in night for h in list(range(21, 24)) + list(range(0, 9)) for m in range(60)
                                               if (k, h, m) not in ((night[0], 5, 30), (night[1], 7, 0), (night[2], 0, 12))), "one starts at night")
ck("05:30, 07:00 and every ten minutes of the day stay", at(5, 30, night[0]) and at(7, 0, night[1]) and all(at(h, m, night[0]) and at(h, m, night[1]) for h in range(9, 21) for m in range(0, 60, 10)), "a tick is missing")
ck("order_rules waits nothing; a job that reads the clock waits under a minute", all(wait(c) == 0 for _, c in new_j if night[0] in c) and all(
    wait(c) < 60 for _, c in new_j for k in ("morning_push.py", "register_push.py", "escalate.py", "order_today.py tick", "batch_swap.py", "owner_notice.py", "callback_clock.py", "phone_check.py",
                                             "pharm_alert.py", "lab_activity.py", "patient_sync_on_arrival.sh", "att_silence_watch.py") if k in c), "a clock job waits too long")


def starts(t):
    """How many of the repeating jobs (every 30 minutes or oftener) start in the busiest three seconds of 12:00 to 12:30."""
    s = []
    for sch, c in jobs(t):
        f = sch.split()
        if not re.match(r"^(\d+-59|\*)/(\d+)$|^\*$", f[0]) or 12 not in P._field(f[1], 0, 23) or "CyberCP" in c or "lswsgi" in c:
            continue
        s += [m * 60 + wait(c) for m in P._field(f[0], 0, 59) if m < 30]
    return max(sum(1 for x in s if a <= x < a + 3) for a in range(1800))


ck("no more than 8 start within three seconds (was %d)" % starts(text), starts(new) <= 8, starts(new))
ck("a wait is over before the job's next turn", all(wait(c) < 60 * P.widest_gap_minutes(s.split()[0:1] + ["*", "*", "*", "*"]) for s, c in new_j if wait(c)), "a wait is longer than the turn")
bad = [c[:60] for _, c in new_j if wait(c) and subprocess.run(["sh", "-n", "-c", c.replace("\\%", "%")], capture_output=True).returncode]
ck("every changed command still reads as a command", not bad and any(wait(c) for _, c in new_j), bad)
a, b = P.read_crontab(text)[0], P.read_crontab(new)[0]
def named(j):
    return {(x[2], x[3] if re.search(r"\.(py|sh)$", x[3]) else "") for x in j}      # a line without a program's name is known by its log


ck("the job watch still knows each job and its log", named(a) == named(b) and any(x[1].startswith("sleep ") for x in b), named(a) ^ named(b))
back, left = S.undo(S.plan(text)[0], changed)
ck("undo gives the same crontab back", back == text and not left, left)
again = S.plan(S.plan(text)[0])
ck("a second run changes nothing and stops", not again[1] and len(again[2]) > S.MAY_MISS, (len(again[1]), len(again[2])))


def first(k, t=new_j):
    return next((wait(c) for _, c in t if k in c), -1)


ck("the calls' ten-minute reading stays in the minute its helper leaves to it; what feeds another goes first", 0 < first("portal_console.py --build") < 30 and first("lab_reader.py") < first("lab_journey.py") < first(
    "lab_alerts.py") < first("lab_staff_push.py") and first("docterz_pickup.py") < first("docterz_ingest.py") and first("marg_ingest.py") < first("spine_evidence.py") < first(
    "order_book.py build") < first("stock_record.py") < first("order_flow_due.py write") and first("wa_ladder.py --stop-scan") < 45, "the order is not kept")
print("RESULT S1490 %d/%d" % (ok, n))
