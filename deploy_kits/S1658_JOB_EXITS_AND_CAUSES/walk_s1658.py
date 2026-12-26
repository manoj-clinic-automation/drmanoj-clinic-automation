"""walk_s1658.py -- S1658_JOB_EXITS_AND_CAUSES on a made-up pulse folder, made-up logs and a made-up crontab.
  python3 walk_s1658.py <folder with job_marks.py> <rules.json to use>     prints PASS/FAIL and 'RESULT walk_s1658 n/m'."""
import datetime as dt, importlib.util, os, shutil, sys, tempfile
def load(p, n):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
J = load(os.path.join(sys.argv[1], "job_marks.py"), "jm1658")
RULES = sys.argv[2]
W = tempfile.mkdtemp(prefix="walk1658_"); P = os.path.join(W, "pulse"); os.makedirs(P)
shutil.copy(RULES, os.path.join(P, "rules.json"))
res = []
def ok(name, cond, why=""):
    res.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  -- " + str(why)[:300]))
t = dt.datetime(2026, 12, 28, 12, 30)                    # past the 48 h calibration: a FAILED reads at its full weight
epoch = lambda d: int((d - dt.timedelta(hours=5, minutes=30) - dt.datetime(1970, 1, 1)).total_seconds())
open(os.path.join(P, ".since"), "w").write("%d\n" % epoch(t - dt.timedelta(days=3)))
def mark(key, end, rc):
    open(os.path.join(P, key), "w").write("%d %d 0 1\n" % (epoch(end), rc))
L = lambda n: os.path.join(W, n)
open(L("mirror.log"), "w").write("Reading patients...\n  row 14: RAMESH KUMAR missing phone 9876543\nSTOP: could not find the patient file at:\n   /root/followup_tracker/data/patients.csv\nFix the LOCAL_CSV path near the top of this script, then rerun.\n")
open(L("mirror2.log"), "w").write("Reading patients...\n  row 3: SITA DEVI failed to parse, missing phone\n")
open(L("bank.log"), "w").write("2026-12-28: waiting for the bank statement (MPR)\n")
cron = "\n".join([
    "0 8 * * * cd /root/followup_tracker && /root/followup_tracker/venv/bin/python3 -B /root/followup_tracker/push_patient_mirror.py >> %s 2>&1 ; /root/finance/pulse_mark.sh push_patient_mirror.py $?" % L("mirror.log"),
    "45 9 * * * cd /root/finance && /usr/bin/python3 bank_match.py >> %s 2>&1 ; /root/finance/pulse_mark.sh bank_match.py $? # S208" % L("bank.log"),
    "0,15,30,45 10-11 * * * cd /root/finance && /usr/bin/python3 bank_match.py >> %s 2>&1 ; /root/finance/pulse_mark.sh bank_match.py.2 $? # S208" % L("bank.log"),
    "0 12 * * * cd /root/finance && /usr/bin/python3 bank_match.py --final >> %s 2>&1 ; /root/finance/pulse_mark.sh bank_match.py.3 $? # S208" % L("bank.log"), ""])
mark("push_patient_mirror.py", dt.datetime(2026, 12, 28, 8, 0, 6), 1)
mark("bank_match.py", dt.datetime(2026, 12, 28, 9, 45, 2), 3)
mark("bank_match.py.2", dt.datetime(2026, 12, 28, 11, 45, 3), 3)
mark("bank_match.py.3", dt.datetime(2026, 12, 28, 12, 0, 4), 0)
items, jobs = J.judge(cron, t, pulse_dir=P, procs=[], systemd=[])
ev = {i["key"]: i for i in items}
for k, v in sorted(ev.items()): print("   ", k, "|", v["severity"], "|", v["evidence"][:160])
m = ev.get("push_patient_mirror.py", {}).get("evidence", "")
ok("K01 the patient job's finding quotes its STOP line and the path", "STOP: could not find the patient file at:" in m and "/root/followup_tracker/data/patients.csv" in m, m)
ok("K02 ... and never another line of its log (no name, no number)", "RAMESH" not in m and "9876543" not in m and "Fix the LOCAL_CSV" not in m, m)
ok("K03 bank_match's 09:45 'waiting' (exit 3) is no finding", "bank_match.py" not in ev, ev.get("bank_match.py"))
ok("K04 bank_match's 10-11 tries waiting (exit 3) are no finding", "bank_match.py.2" not in ev, ev.get("bank_match.py.2"))
mark("bank_match.py.3", dt.datetime(2026, 12, 28, 12, 0, 4), 1)
mark("bank_match.py", dt.datetime(2026, 12, 28, 9, 45, 2), 1)
items, jobs = J.judge(cron, t, pulse_dir=P, procs=[], systemd=[])
ev = {i["key"]: i for i in items}
ok("K05 the noon run's FEEDS INCOMPLETE (exit 1) is still a finding", "bank_match.py.3" in ev, sorted(ev))
ok("K06 a real error at 09:45 (exit 1) is still a finding, S1 (a money-road job)", ev.get("bank_match.py", {}).get("severity") == "S1", ev.get("bank_match.py"))
os.remove(L("mirror.log")); shutil.copy(L("mirror2.log"), L("mirror.log"))
items, jobs = J.judge(cron, t, pulse_dir=P, procs=[], systemd=[])
m = {i["key"]: i for i in items}.get("push_patient_mirror.py", {}).get("evidence", "")
ok("K07 a patient-job log with no STOP line: only that it has none", "no STOP line" in m and "SITA" not in m and "missing phone" not in m, m)
shutil.rmtree(W, ignore_errors=True)
print("RESULT walk_s1658 %d/%d" % (sum(res), len(res)))
