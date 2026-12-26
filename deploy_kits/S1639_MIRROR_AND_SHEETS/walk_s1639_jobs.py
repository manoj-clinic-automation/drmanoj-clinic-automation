"""walk_s1639 (jobs half; S1638's with the held line first): a failed job's finding carries its cause -- on a made-up pulse folder and made-up logs."""
import datetime as dt, importlib.util, os, shutil, sys, tempfile
def load(p, n):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
J = load(os.path.join(sys.argv[1], "job_marks.py"), "jm")
W = tempfile.mkdtemp(prefix="walk1638j_"); P = os.path.join(W, "pulse"); os.makedirs(P)
res = []
def ok(name, cond, why=""):
    res.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  -- " + str(why)[:300]))
t = dt.datetime(2026, 12, 26, 6, 30)
epoch = lambda d: int((d - dt.timedelta(hours=5, minutes=30) - dt.datetime(1970, 1, 1)).total_seconds())
open(os.path.join(P, ".since"), "w").write("%d\n" % epoch(t - dt.timedelta(hours=11)))
def mark(key, end, rc):
    open(os.path.join(P, key), "w").write("%d %d 0 1\n" % (epoch(end), rc))
L = lambda n: os.path.join(W, n)
open(L("sheets_pull.log"), "w").write("2026-12-26 01:45:27 IST | REFUSED to swap in tracker \u2014 the previous export stands.\n2026-12-26 01:45:48 IST | OK   audit : 4 tab(s), 13580 row(s)\n2026-12-26 01:45:48 IST | HOLD tracker / Calls : 4210 rows last run, 3 now \u2014 a fall of more than 20%\n2026-12-26 01:45:48 IST | 3 of 4 book(s) exported into /root/state_backup/sheets\n2026-12-26 01:45:48 IST | FATAL: 1 tab(s) shrank past the guard. The previous export stands and nothing was overwritten.\n")
open(L("health_mirror.log"), "w").write("health mirror: started\n  upload          rclone exited 1: Failed to copy: couldn't find root directory ID 12345678\nNOT marking success: the mirror on Drive is not current.\n")
open(L("other.log"), "w").write("Traceback (most recent call last):\n  File x\nsqlite3.OperationalError: no such patient RAMESH 98765432\n")
cron = "\n".join([
    "45 1 * * * /root/wa/venv/bin/python3 /root/state_backup/sheets_pull.py run >> %s 2>&1 ; /root/finance/pulse_mark.sh sheets_pull.py $?" % L("sheets_pull.log"),
    "30 2 * * * /usr/bin/python3 -B /root/ops/health_mirror.py --out /root/health_mirror --upload >> %s 2>&1 ; /root/finance/pulse_mark.sh health_mirror.py $? # HEALTH_MIRROR" % L("health_mirror.log"),
    "10 3 * * * /usr/bin/python3 /root/finance/other_job.py >> %s 2>&1 ; /root/finance/pulse_mark.sh other_job.py $?" % L("other.log"),
    "20 3 * * * /usr/bin/python3 /root/finance/quiet_job.py >> %s 2>&1 ; /root/finance/pulse_mark.sh quiet_job.py $?" % L("gone.log"),
    "25 3 * * * /usr/bin/python3 /root/finance/nolog_job.py ; /root/finance/pulse_mark.sh nolog_job.py $?", ""])
mark("sheets_pull.py", dt.datetime(2026, 12, 26, 1, 45, 48), 42); mark("health_mirror.py", dt.datetime(2026, 12, 26, 2, 30, 5), 1)
mark("other_job.py", dt.datetime(2026, 12, 26, 3, 10, 9), 1); mark("quiet_job.py", dt.datetime(2026, 12, 26, 3, 20, 9), 2)
mark("nolog_job.py", dt.datetime(2026, 12, 26, 3, 25, 9), 1)
items, jobs = J.judge(cron, t, pulse_dir=P, procs=[], systemd=[])
ev = {i["key"]: i["evidence"] for i in items}
for k, v in sorted(ev.items()): print("   ", k, "|", v)
ok("J01 sheets_pull's finding names the held tab and its counts FIRST (S1639)", ev.get("sheets_pull.py", "").split(" · log: ")[-1].startswith("HOLD tracker / Calls : 4210 rows last run, 3 now"), ev)
ok("J02 ... and the refusal is quoted after it", "FATAL" in ev.get("sheets_pull.py", "") or "REFUSED" in ev.get("sheets_pull.py", ""), ev)
ok("J03 health_mirror names rclone and the not-marked line", "rclone exited 1" in ev.get("health_mirror.py", "") and "NOT marking" in ev.get("health_mirror.py", ""), ev)
ok("J04 no run of 5+ digits survives in any evidence", not any(__import__("re").search(r"\d{5,}", v) for v in ev.values()), ev)
ok("J05 a job not on SAY_CAUSE gives the error's kind only", "sqlite3.OperationalError" in ev.get("other_job.py", "") and "RAMESH" not in ev.get("other_job.py", ""), ev)
ok("J06 an unreadable log says so", "could not be read" in ev.get("quiet_job.py", ""), ev)
ok("J07 a line with no log carries no cause", " · log" not in ev.get("nolog_job.py", "x · log") and "its log" not in ev.get("nolog_job.py", ""), ev)
ok("J08 evidence stays within 300 characters", all(len(v) <= 300 for v in ev.values()), [len(v) for v in ev.values()])
ok("J09 the severity is unchanged (S3 in the first two days)", all(i["severity"] == "S3" for i in items if i["key"] in ev), [(i["key"], i["severity"]) for i in items])
shutil.rmtree(W, ignore_errors=True)
print("WALK jobs %d/%d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)
