#!/usr/bin/env python3
"""walk_s1624.py -- S1624_JOB_PULSE's walk on a made-up root (never the server's crontab, never a real job: the re-runner is a stand-in
except in the one test that starts a real detached shell inside the walk's own folder). Usage:
    walk_s1624.py <dir holding the finance files to walk: job_marks.py, pulse_mark.sh, doctor_core.py> <a crontab file of the live shape>
Proves: the marks (every clinic line marked, the host's own left, taking them away gives the crontab back byte for byte, a second pass
changes nothing, every marked line parses in sh, an unescaped % / a line ending in & / a '#' inside quotes handled); pulse_mark.sh (writes,
counts failures, a bad key and the off switch write nothing, a missing folder is silent, never prints, always exits 0, $? reaches it
through cron's own sh); the check (waiting before the first slot, missed S2 then S1 after a day for a backup, a 5-minute money job S1 only
after 3 slots, failed S3 for two days then S2/S1, exit 1 of a flock -n line is BUSY, ok_exit, a line without a mark S3, a running job not
judged, a failed timer S2); the treatment (held before one clean night; then a missed backup re-run ONCE, the same slot never again, the
finding 'treated' then open again with 'still no good run' after 90 min; a failed backup re-run only after the two days; a failed report
never; a missed report only 07:00-21:45 and within 3 h; a frequent job never; the off switch; once an hour across slots; a real detached
re-run stamps its own mark); doctor_core's 'jobs' (the rows, 'treated' kept, Blind before the marks begin, the card's name). Prints
PASS/FAIL and RESULT S1624 n/m. The control: the live files go red."""
import datetime as dt
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

D = os.path.abspath(sys.argv[1])
CT = os.path.abspath(sys.argv[2])
W = tempfile.mkdtemp(prefix="walk1624_")
N, OK = [0], [0]


def t(name, cond, why=""):
    N[0] += 1
    OK[0] += 1 if cond else 0
    print("%s %02d %s%s" % ("PASS" if cond else "FAIL", N[0], name, "" if cond else ("  -- " + str(why)[:240])))


def fin():
    print("RESULT S1624 %d/%d" % (OK[0], N[0]))
    shutil.rmtree(W, ignore_errors=True)
    sys.exit(0)


PD = os.path.join(W, "pulse")
os.makedirs(PD)
os.makedirs(os.path.join(W, "_off"))
DB = os.path.join(W, "finance.db")
os.environ.update(PULSE_DIR=PD, PULSE_RERUN_OFF=os.path.join(W, "_off", "RERUN_OFF"), DOCTOR_DB=DB, TZ="Asia/Kolkata",
                  PULSE_CRONTAB="cat " + os.path.join(W, "cron_live.txt"), DOCTOR_RING_OFF=os.path.join(W, "RING_OFF"))
open(os.environ["DOCTOR_RING_OFF"], "w").close()                     # this walk never rings
sys.path.insert(0, D)
for f in ("job_marks.py", "pulse_mark.sh", "doctor_core.py"):
    if not os.path.exists(os.path.join(D, f)):
        t("%s is there" % f, False, "missing")
        fin()
try:
    import job_marks as J
    import doctor_core as dc
except Exception as ex:                                              # noqa: BLE001
    t("job_marks.py and doctor_core.py import", False, ex)
    fin()
t("job_marks.py and doctor_core.py import", True)
MS = os.path.join(W, "pulse_mark.sh")                               # as the installer places it: 0755
shutil.copy(os.path.join(D, "pulse_mark.sh"), MS)
os.chmod(MS, 0o755)
IST = dt.timedelta(hours=5, minutes=30)


def ep(d):
    return int((d - IST - dt.datetime(1970, 1, 1)).total_seconds())


def put(key, end, rc=0, ok=None, n=0):
    with open(os.path.join(PD, key), "w") as fh:
        fh.write("%d %d %d %d\n" % (ep(end), rc, ep(ok if ok else end) if (ok or rc == 0) else 0, n))


def since(d):
    with open(os.path.join(PD, ".since"), "w") as fh:
        fh.write("%d\n" % ep(d))


def clear():
    for f in os.listdir(PD):
        os.remove(os.path.join(PD, f))


# ------------------------------------------------------------------------------------------------ 1. the marks on the live-shape crontab
live = open(CT, encoding="utf-8").read()
new, rep = J.add_marks(live)
ours = [r for r in live.split("\n") if J.split_line(r) and J.ours(r)]
host = [r for r in live.split("\n") if J.split_line(r) and not J.ours(r)]
marked = J.marks_in(new)
t("every clinic line of the live crontab is marked (%d), or left with a reason" % len(ours),
  len(marked) + sum(1 for x in rep if x.startswith("LEFT")) == len(ours) and len(marked) >= 100, (len(marked), len(ours), rep[-3:]))
t("the host's own lines (%d) are left as they were" % len(host), all(h in new.split("\n") for h in host))
t("taking the marks away gives the crontab back byte for byte", J.strip_marks(new) == live)
t("a second pass changes nothing", J.add_marks(new)[0] == new)
keys = [k for _n, k in marked]
t("every key is unique", len(keys) == len(set(keys)), sorted(k for k in keys if keys.count(k) > 1)[:4])
bad = J.syntax(new)
t("every marked line parses in /bin/sh", not bad, bad[:3])
t("a line's trailing comment stays after its mark", all(" # " not in J.MARK_RE.split(r)[0][-1:] for r in new.split("\n")) and
  any(" $? # S" in r or " $?  # S" in r for r in new.split("\n")))
odd = ("0 1 * * * date +%F >> /tmp/x.log 2>&1 # PCT\n"
       "0 2 * * * sleep 5 & # BG\n"
       "0 3 * * * echo 'a # b' >> /tmp/y.log 2>&1 # Q\n"
       "0 4 * * * date +\\%F >> /tmp/z.log 2>&1 # ESC\n"
       "0 5 * * * /root/t.py >> /tmp/t.log 2>&1   \n"
       "MAILTO=\"\"\n# a comment\n@reboot /root/x.sh\n")
n2, r2 = J.add_marks(odd)
L = n2.split("\n")
t("an unescaped % and a line ending in & are left, with the reason", "pulse_mark" not in L[0] and "pulse_mark" not in L[1] and
  sum(1 for x in r2 if x.startswith("LEFT")) == 2, r2)
t("a '#' inside quotes is not a comment; an escaped \\% is fine", L[2].startswith("0 3 * * * echo 'a # b' >> /tmp/y.log 2>&1 ; ") and
  L[2].endswith(" $? # Q") and "pulse_mark" in L[3], L[2:4])
t("NAME=value, comments and @reboot are not touched", L[5:8] == ["MAILTO=\"\"", "# a comment", "@reboot /root/x.sh"], L[5:8])
t("a line with trailing spaces: the mark before them, taken away exactly", L[4].endswith(" $?   ") and J.strip_marks(n2) == odd, repr(L[4]))
t("the key names the script (folder for a shared name, .2 for its second line)",
  "bank_match.py.2" in keys and any(k.endswith("-backup.sh") for k in keys) and "doctor_core.py" in keys and "finance_backup.sh" in keys,
  [k for k in keys if "backup" in k][:6])

# ------------------------------------------------------------------------------------------------ 2. pulse_mark.sh
envm = dict(os.environ, PULSE_DIR=PD, PULSE_OFF=os.path.join(W, "_off", "PULSE_OFF"))


def mark(*a, env=None):
    return subprocess.run(["/bin/sh", MS] + list(a), capture_output=True, text=True, env=env or envm, timeout=20)


clear()
p = mark("demo.py", "0")
v1 = open(os.path.join(PD, "demo.py")).read().split()
p2 = mark("demo.py", "3")
p3 = mark("demo.py", "3")
v2 = open(os.path.join(PD, "demo.py")).read().split()
t("a mark: end, exit, last good end, failures in a row", len(v1) == 4 and v1[1] == "0" and v1[2] == v1[0] and v1[3] == "0" and
  v2[1] == "3" and v2[3] == "2" and v2[2] == v1[2], (v1, v2))
p4 = mark("../evil", "0")
p5 = mark(".hidden", "0")
t("a bad key writes nothing", not os.path.exists(os.path.join(W, "evil")) and not os.path.exists(os.path.join(PD, ".hidden")))
open(envm["PULSE_OFF"], "w").close()
mark("offkey", "0")
os.remove(envm["PULSE_OFF"])
t("the off switch writes no mark", not os.path.exists(os.path.join(PD, "offkey")))
p6 = mark("x.py", "0", env=dict(envm, PULSE_DIR=os.path.join(W, "nowhere")))
t("never prints, always exits 0 (a missing folder too)", all(q.returncode == 0 and not q.stdout and not q.stderr for q in (p, p2, p3, p4, p5, p6)))
q = subprocess.run(["/bin/sh", "-c", "sh -c 'exit 7' >> %s/j.log 2>&1 ; %s cronkey $?" % (W, MS)], env=envm, timeout=20)
t("$? reaches the mark through cron's own sh (exit 7)", open(os.path.join(PD, "cronkey")).read().split()[1] == "7" and q.returncode == 0)
rc = mark("demo.py", "abc")
t("a non-number exit is written as 255", open(os.path.join(PD, "demo.py")).read().split()[1] == "255")
leftovers = [f for f in os.listdir(PD) if f.startswith(".") and f != ".since"]
t("no temporary file is left behind", not leftovers, leftovers)

# ------------------------------------------------------------------------------------------------ 3. the check
CRON = ("5 1 * * * /root/finance/finance_backup.sh >> /root/finance/backup.log 2>&1 ; /root/finance/pulse_mark.sh finance_backup.sh $?\n"
        "*/5 * * * * sleep 69; flock -n /tmp/m.lock /root/wa/venv/bin/python3 -B /root/marg_ingest/marg_ingest.py >> /root/marg_ingest/logs/ingest.log 2>&1 ; /root/finance/pulse_mark.sh marg_ingest.py $? # S240\n"
        "30 21 * * * /root/wa/venv/bin/python3 /root/wa/recordings-archive/daily_digest.py --digest >> /root/wa/d.log 2>&1 ; /root/finance/pulse_mark.sh daily_digest.py $?\n"
        "*/30 9-19 * * * /root/wa/venv/bin/python3 /root/wa/portal_gist.py >> /root/wa/g.log 2>&1 ; /root/finance/pulse_mark.sh portal_gist.py $?\n"
        "0 3 * * 0 /root/state_backup/weekly.py >> /root/w.log 2>&1 ; /root/finance/pulse_mark.sh weekly.py $?\n"
        "17 * * * * /root/wa/venv/bin/python3 -B /root/finance/job_pulse.py >> /root/finance/job_pulse.log 2>&1\n"
        "0 * * * * /usr/local/CyberCP/bin/python /usr/local/CyberCP/plogical/findBWUsage.py >/dev/null 2>&1\n")
T0 = dt.datetime(2026, 12, 27, 10, 0, 0)                               # a Sunday
clear()
since(T0 - dt.timedelta(hours=6))                                      # the marks began at 04:00 today
it, jb = J.judge(CRON, T0, procs=[], systemd=[])
st = {j["key"]: j["state"] for j in jb}
t("before its first slot since the marks began a job is waiting, not judged", st.get("finance_backup.sh") == "waiting" and
  st.get("daily_digest.py") == "waiting" and st.get("weekly.py") == "waiting" and st.get("marg_ingest.py") == "missed", st)
mi = {i["key"]: i for i in it}
t("in the first day a missed money job reads S2 (not S1)", mi.get("marg_ingest.py", {}).get("severity") == "S2", mi.get("marg_ingest.py"))
t("a line without a mark: S3 'leaves no run mark' (the host's own line never)", mi.get("unmarked job_pulse.py", {}).get("severity") == "S3" and
  not any("findBW" in k for k in mi), sorted(mi))
since(T0 - dt.timedelta(hours=30))
put("marg_ingest.py", T0 - dt.timedelta(minutes=9))
put("portal_gist.py", T0 - dt.timedelta(minutes=1))
put("daily_digest.py", T0 - dt.timedelta(hours=12))
it, jb = J.judge(CRON, T0, procs=[], systemd=[])
mi = {i["key"]: i for i in it}
t("a backup that missed its 01:05 slot (no mark since): S1 after the first day", mi.get("finance_backup.sh", {}).get("severity") == "S1" and
  "12-27 01:05" in mi.get("finance_backup.sh", {}).get("evidence", ""), mi.get("finance_backup.sh"))
t("a job that ran on time is not a finding", "marg_ingest.py" not in mi and "portal_gist.py" not in mi and "daily_digest.py" not in mi, sorted(mi))
put("marg_ingest.py", T0 - dt.timedelta(minutes=24))
it, _ = J.judge(CRON, T0, procs=[], systemd=[])
m1 = {i["key"]: i for i in it}.get("marg_ingest.py", {})
put("marg_ingest.py", T0 - dt.timedelta(minutes=45))
it, _ = J.judge(CRON, T0, procs=[], systemd=[])
m3 = {i["key"]: i for i in it}.get("marg_ingest.py", {})
t("a 5-minute money job: one or two slots missed S2, three or more S1", m1.get("severity") == "S2" and m3.get("severity") == "S1", (m1, m3))
put("marg_ingest.py", T0 - dt.timedelta(minutes=2), rc=1, ok=T0 - dt.timedelta(minutes=7), n=1)
put("portal_gist.py", T0 - dt.timedelta(minutes=1), rc=1, ok=T0 - dt.timedelta(hours=1), n=1)
it, _ = J.judge(CRON, T0, procs=[], systemd=[])
mi = {i["key"]: i for i in it}
t("exit 1 of a flock -n line is BUSY, not failed; exit 1 of another line is", "marg_ingest.py" not in mi and "portal_gist.py" in mi, sorted(mi))
t("in the first two days a failed run reads S3, with the date it is judged in full", mi.get("portal_gist.py", {}).get("severity") == "S3" and
  "judged in full from" in mi.get("portal_gist.py", {}).get("note", ""), mi.get("portal_gist.py"))
since(T0 - dt.timedelta(hours=50))
put("finance_backup.sh", T0 - dt.timedelta(hours=8), rc=2, ok=T0 - dt.timedelta(days=1, hours=8), n=1)
it, _ = J.judge(CRON, T0, procs=[], systemd=[])
mi = {i["key"]: i for i in it}
t("after two days: a failed backup S1, a failed other job S2, with the last good run", mi.get("finance_backup.sh", {}).get("severity") == "S1" and
  mi.get("portal_gist.py", {}).get("severity") == "S2" and "last good run" in mi["finance_backup.sh"]["evidence"], (mi.get("finance_backup.sh"), mi.get("portal_gist.py")))
with open(os.path.join(PD, "rules.json"), "w") as fh:
    fh.write('{"ok_exit": {"portal_gist.py": [1]}}')
it, _ = J.judge(CRON, T0, procs=[], systemd=[])
t("rules.json's ok_exit makes a designed exit no finding", "portal_gist.py" not in {i["key"] for i in it})
os.remove(os.path.join(PD, "rules.json"))
os.remove(os.path.join(PD, "finance_backup.sh"))
it, jb = J.judge(CRON, T0, procs=["/bin/sh /root/finance/finance_backup.sh"], systemd=[])
t("a job still running past its slot is not called missed", "finance_backup.sh" not in {i["key"] for i in it} and
  {j["key"]: j["state"] for j in jb}["finance_backup.sh"] == "running")
it, _ = J.judge(CRON, T0, procs=[], systemd=[("clinic-watchdog", "exit-code", "1"), ("clinic-certwatch", "success", "0")])
mi = {i["key"]: i for i in it}
t("a timer whose last run failed: S2; a good one nothing", mi.get("timer clinic-watchdog", {}).get("severity") == "S2" and
  "timer clinic-certwatch" not in mi)
os.remove(os.path.join(PD, ".since"))
try:
    J.judge(CRON, T0, procs=[], systemd=[])
    t("before the marks begin the check says it cannot judge", False, "no error")
except RuntimeError as ex:
    t("before the marks begin the check says it cannot judge", "not begun" in str(ex), ex)

# ------------------------------------------------------------------------------------------------ 4. the treatment (allow-list 2 and 4)
con = sqlite3.connect(DB)
RAN = []


def runner(cmd, env):
    RAN.append(cmd)


def go(tt, text=CRON, procs=None):
    it, jb = J.judge(text, tt, procs=procs or [], systemd=[])
    w = J.treat(con, it, jb, tt, text, runner=runner)
    return {i["key"]: i for i in it}, w


clear()
since(T0 - dt.timedelta(hours=10))
mi, w = go(T0)
t("before one clean night nothing is re-run, and the finding says why", not RAN and "clean night" in mi.get("finance_backup.sh", {}).get("evidence", ""),
  (RAN, w))
since(T0 - dt.timedelta(hours=30))
put("marg_ingest.py", T0 - dt.timedelta(minutes=2))
put("portal_gist.py", T0 - dt.timedelta(minutes=2))
put("daily_digest.py", T0 - dt.timedelta(hours=12))
put("weekly.py", T0 - dt.timedelta(hours=7))
mi, w = go(T0)
t("after one clean night a backup that missed its slot is re-run ONCE, the finding 'treated'",
  len(RAN) == 1 and "finance_backup.sh" in RAN[0] and mi["finance_backup.sh"].get("state") == "treated" and
  "re-ran once at 10:00 (allow-list 2)" in mi["finance_backup.sh"]["evidence"], (RAN, mi.get("finance_backup.sh"), w))
t("the re-run is the cron line's own command, its mark included", RAN and RAN[0].endswith("pulse_mark.sh finance_backup.sh $?"), RAN[:1])
mi, w = go(T0 + dt.timedelta(minutes=15))
t("15 minutes on: not run again; still 'treated', waiting for its mark", len(RAN) == 1 and mi["finance_backup.sh"].get("state") == "treated" and
  "waiting for its mark" in mi["finance_backup.sh"]["evidence"])
mi, w = go(T0 + dt.timedelta(minutes=100))
t("after 90 minutes without a mark: open again, 'still no good run', never a second re-run of that slot",
  len(RAN) == 1 and mi["finance_backup.sh"].get("state", "open") == "open" and "still no good run" in mi["finance_backup.sh"]["evidence"], mi.get("finance_backup.sh"))
put("finance_backup.sh", T0 + dt.timedelta(minutes=30))
mi, w = go(T0 + dt.timedelta(minutes=110))
t("its mark arrives: no finding", "finance_backup.sh" not in mi)
# a failed backup: not in the first two days; then once
con.execute("DELETE FROM clinic_job_rerun")
RAN.clear()
T1 = T0 + dt.timedelta(hours=2)
put("finance_backup.sh", T0 - dt.timedelta(hours=8), rc=2, n=1)
mi, w = go(T1)
t("a FAILED backup in the first two days is not re-run (S3, being learnt)", not RAN and mi["finance_backup.sh"]["severity"] == "S3", (RAN, mi.get("finance_backup.sh")))
since(T0 - dt.timedelta(hours=50))
mi, w = go(T1)
t("after two days a FAILED backup is re-run once (allow-list 2)", len(RAN) == 1 and mi["finance_backup.sh"].get("state") == "treated", (RAN, w))
mi, w = go(T1 + dt.timedelta(minutes=15))
t("the same failed run is never re-run twice", len(RAN) == 1)
# a failed report: never (even inside its window)
RAN.clear()
G19 = CRON.replace("30 21 * * * ", "0 19 * * * ")
TF = dt.datetime(2026, 12, 27, 20, 40, 0)
put("finance_backup.sh", TF - dt.timedelta(hours=7))
put("weekly.py", TF - dt.timedelta(hours=7))
put("marg_ingest.py", TF - dt.timedelta(minutes=2))
put("portal_gist.py", TF - dt.timedelta(minutes=2))
put("daily_digest.py", TF - dt.timedelta(minutes=90), rc=1, n=1)
mi, w = go(TF, G19)
t("a report that FAILED is never re-run, even in its window (a sender half-way is not sent twice)", not any("daily_digest" in c for c in RAN) and
  "daily_digest.py" in mi, (RAN, w))
put("finance_backup.sh", T0 - dt.timedelta(hours=8), rc=2, n=1)
# a missed report: only 07:00-21:45 and within 3 h of its slot
put("daily_digest.py", T0 - dt.timedelta(hours=40))
TL = dt.datetime(2026, 12, 27, 23, 0, 0)
mi, w = go(TL)
t("a missed report at 23:00 is not re-run (after 21:45)", not any("daily_digest" in c for c in RAN), RAN)
TM = dt.datetime(2026, 12, 28, 9, 0, 0)
put("finance_backup.sh", TM - dt.timedelta(hours=7))
put("weekly.py", TM - dt.timedelta(hours=7))
mi, w = go(TM)
t("a report missed last night at 21:30 is not re-run next morning (more than 3 h)", not any("daily_digest" in c for c in RAN), RAN)
TR = dt.datetime(2026, 12, 28, 21, 40, 0)
put("finance_backup.sh", TR - dt.timedelta(hours=7))
mi, w = go(TR)
t("a report missed tonight is not yet due at 21:40 (its grace)", not any("daily_digest" in c for c in RAN))
TR2 = dt.datetime(2026, 12, 28, 21, 44, 0)
GIST = CRON.replace("30 21 * * * ", "0 19 * * * ")
mi, w = go(TR2, GIST)
t("a day report that missed its 19:00 slot is re-run once at 21:44 (allow-list 4)", sum(1 for c in RAN if "daily_digest" in c) == 1 and
  mi["daily_digest.py"].get("state") == "treated" and "allow-list 4" in mi["daily_digest.py"]["evidence"], (RAN, mi.get("daily_digest.py")))
# a frequent job is never re-run; the off switch; once an hour across slots
RAN.clear()
put("marg_ingest.py", TR2 - dt.timedelta(hours=2))
mi, w = go(TR2, GIST)
t("a job that runs every few minutes is never re-run (it runs again by itself)", not any("marg_ingest" in c for c in RAN) and "marg_ingest.py" in mi)
with open(os.path.join(PD, "rules.json"), "w") as fh:
    fh.write('{"backups": ["quick_backup.py"]}')
QUICK = GIST + "*/30 * * * * /root/quick_backup.py >> /root/q.log 2>&1 ; /root/finance/pulse_mark.sh quick_backup.py $?\n"
put("quick_backup.py", TR2 - dt.timedelta(hours=3))
mi, w = go(TR2, QUICK)
os.remove(os.path.join(PD, "rules.json"))
t("a backup that runs every 30 minutes is never re-run (it runs again by itself)", not any("quick_backup" in c for c in RAN) and "quick_backup.py" in mi, RAN)
open(os.environ["PULSE_RERUN_OFF"], "w").close()
con.execute("DELETE FROM clinic_job_rerun")
mi, w = go(TR2, GIST)
os.remove(os.environ["PULSE_RERUN_OFF"])
t("the off switch: nothing is re-run", not RAN and "off" in w, w)
con.execute("DELETE FROM clinic_job_rerun")
HOURLY = ("0 */6 * * * /root/state_backup/clinic_state_backup.py run >> /root/s.log 2>&1 ; /root/finance/pulse_mark.sh clinic_state_backup.py $?\n"
          + "".join("*/10 * * * * /root/x%d.py >> /root/x.log 2>&1 ; /root/finance/pulse_mark.sh x%d.py $?\n" % (i, i) for i in range(6)))
clear()
since(TR2 - dt.timedelta(hours=60))
for i in range(6):
    put("x%d.py" % i, dt.datetime(2026, 12, 28, 13, 58, 0))
mi, w = go(dt.datetime(2026, 12, 28, 14, 0, 0), HOURLY)
for i in range(6):
    put("x%d.py" % i, dt.datetime(2026, 12, 28, 14, 28, 0))
mi, w = go(dt.datetime(2026, 12, 28, 14, 30, 0), HOURLY)
t("a six-hourly backup missed: re-run once at its first look", len(RAN) == 1, RAN)
con.execute("INSERT INTO clinic_job_rerun (key, slot, at, item) VALUES ('clinic_state_backup.py', 'x', '2026-12-28 20:00:00', '2')")
con.commit()
for i in range(6):
    put("x%d.py" % i, dt.datetime(2026, 12, 28, 20, 38, 0))
mi, w = go(dt.datetime(2026, 12, 28, 20, 40, 0), HOURLY)
t("once an hour for a job, whatever the slot", len(RAN) == 1, RAN)
# a real detached re-run stamps its own mark
REAL = "0 1 * * * echo ran >> %s/real.log 2>&1 ; %s realjob.backup.sh $?\n" % (W, MS)
envr = J.cron_env(REAL)
envr.update(PULSE_DIR=PD, PULSE_OFF=os.path.join(W, "_off", "PULSE_OFF"), HOME=W)
sp = J.split_line(REAL.strip())
J._run(sp["cmd"], envr)
for _ in range(50):
    if os.path.exists(os.path.join(PD, "realjob.backup.sh")):
        break
    time.sleep(0.1)
t("a real re-run (detached sh -c of the line's command) runs the job and stamps its mark", os.path.exists(os.path.join(PD, "realjob.backup.sh")) and
  open(os.path.join(W, "real.log")).read().strip() == "ran")
t("the cron environment carries the crontab's NAME=value lines", J.cron_env('PATH=/x:/y\nMAILTO=""\n0 1 * * * a\n').get("PATH") == "/x:/y" and
  J.cron_env("0 1 * * * a\n")["HOME"] == "/root")

# ------------------------------------------------------------------------------------------------ 5. doctor_core's check 'jobs'
con.close()
clear()
os.remove(DB)
with open(os.path.join(W, "cron_live.txt"), "w") as fh:
    fh.write(CRON)
os.environ["DOCTOR_NOW"] = "2026-12-27T10:00:00"
con = sqlite3.connect(DB)
dc.ensure(con)
said = dc.run_all(con, only=["jobs"])
t("before the marks begin the doctor says it cannot read 'jobs' (no finding opened, no crash)", "jobs BLIND" in said and
  con.execute("SELECT COUNT(*) FROM clinic_finding WHERE \"check\"='jobs'").fetchone()[0] == 0, said)
since(dc.now() - dt.timedelta(hours=30))
put("marg_ingest.py", dc.now() - dt.timedelta(minutes=2))
put("portal_gist.py", dc.now() - dt.timedelta(minutes=2))
put("daily_digest.py", dc.now() - dt.timedelta(hours=12))
put("weekly.py", dc.now() - dt.timedelta(hours=7))
J_run = J._run
J._run = lambda cmd, env: RAN.append(cmd)
RAN.clear()
said = dc.run_all(con, only=["jobs"])
rows = {r["key"]: r for r in dc.rows(con, "\"check\"='jobs'")}
t("the doctor's run opens the 'jobs' rows: the missed backup S1, 'treated' by its re-run", rows.get("finance_backup.sh", {}).get("severity") == "S1" and
  rows["finance_backup.sh"]["state"] == "treated" and len(RAN) == 1 and rows.get("unmarked job_pulse.py", {}).get("severity") == "S3", (said, sorted(rows)))
os.environ["DOCTOR_NOW"] = "2026-12-27T10:15:00"
put("finance_backup.sh", dc.now() - dt.timedelta(minutes=5))
said = dc.run_all(con, only=["jobs"])
r = con.execute("SELECT state FROM clinic_finding WHERE \"check\"='jobs' AND key='finance_backup.sh'").fetchone()
t("its mark arrives: the row closes (cleared by itself), the re-run in the log", r and r[0] == "fixed" and
  con.execute("SELECT COUNT(*) FROM clinic_finding_log WHERE act='treated'").fetchone()[0] >= 1, (r, said))
J._run = J_run
names = [n for n, _f in dc.CHECKS]
t("'jobs' is one of the doctor's checks; the card names it 'Scheduled jobs'", "jobs" in names and "jobs:'Scheduled jobs'" in dc.JS)
c = dc.card(con)
t("the card reads (its counts, the check's line)", c["ok"] and any(k["check"] == "jobs" for k in c["checks"]))
con.close()
fin()
