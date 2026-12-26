"""S1664 walk -- pull_watchdog.py on made-up copies (argv[1] = the file to test). Exit 0 only all green."""
import sys, os, io, tempfile, datetime as dt, importlib.util
spec = importlib.util.spec_from_file_location("wd", sys.argv[1]); WD = importlib.util.module_from_spec(spec); spec.loader.exec_module(WD)
IST = dt.timezone(dt.timedelta(hours=5, minutes=30)); R = []
def ok(n, c, note=""):
    R.append(bool(c)); print("%-4s %s %s" % ("OK" if c else "RED", n, note))
def case(pull, facts, now, stamp_age_min=15):
    d = tempfile.mkdtemp(); pf = os.path.join(d, "_last_pull.txt"); st = os.path.join(d, "_wd.txt")
    io.open(pf, "w", encoding="utf-8", newline="").write(pull)
    if facts is not None:
        io.open(os.path.join(d, "_pull_facts.txt"), "w", encoding="utf-8", newline="").write(facts)
    io.open(st, "w").write((now - dt.timedelta(minutes=stamp_age_min)).isoformat())
    return WD.check(pf, st, now), d, pf, st
N = lambda h, m: dt.datetime(2026, 12, 26, h, m, tzinfo=IST)
FACTS = "share_seen=1\r\ntransport=smb\r\nfallback=0\r\nat=26-12-2026 13:51:35.09\r\n"
c, *_ = case("START 26-12-2026 13:50:02.03\r\n", FACTS.replace("13:51:35", "13:41:37"), N(13, 52))
ok("T1 the live shape (START only, the 13:50 pull running) judged by the 13:41 end -> ok, 10 min", c["state"] == "ok" and c["age_min"] == 10, "%s age=%s" % (c["state"], c["age_min"]))
c, *_ = case("START 26-12-2026 14:20:02.03\r\n", "at=26-12-2026 14:11:00.00\r\n", N(14, 32))
ok("T1b age from the previous end, 21 min", c["state"] == "ok" and c["age_min"] == 21, "%s age=%s" % (c["state"], c["age_min"]))
c, *_ = case("START 26-12-2026 13:55:02.03\r\n", "at=26-12-2026 13:51:35.09\r\n", N(14, 32))
ok("T2 a pull hung 37 min, the last end 40 min ago -> asleep", c["state"] == "asleep" and c["age_min"] == 40, "%s age=%s" % (c["state"], c["age_min"]))
c, *_ = case(" START 26-12-2026 14:20:02.03\r\n", None, N(14, 32))
ok("T3 no facts file: the START is the sign of life -> ok, 11 min", c["state"] == "ok" and c["age_min"] == 11, "%s age=%s" % (c["state"], c["age_min"]))
c, *_ = case("START 26-12-2026 14:20:02.03\r\n", "at=26-12-2026 14:25:00.00\r\n", N(14, 32))
ok("T4 facts newer than the START (not the previous pull) -> the START", c["state"] == "ok" and c["age_min"] == 11, "%s age=%s" % (c["state"], c["age_min"]))
c, *_ = case("START 26-12-2026 13:50:02.03\r\nEND 26-12-2026 13:51:35.04 -- ok\r\n", "at=26-12-2026 10:00:00.00\r\n", N(14, 2))
ok("T5 a finished pull: judged by its END as before (facts ignored)", c["state"] == "ok" and c["age_min"] == 10 and c["running"] is None, "%s age=%s" % (c["state"], c["age_min"]))
c, *_ = case("", None, N(14, 2))
ok("T6 an empty file stays unknown", c["state"] == "unknown")
c, *_ = case("START 26-12-2026 13:55:02.03\r\n", "at=26-12-2026 13:51:35.09\r\n", N(16, 32), stamp_age_min=150)
ok("T7 the PC slept (own stamp old) -> woke, not blamed", c["state"] == "woke")
c, d, pf, st = case("START 26-12-2026 14:20:02.03\r\n", "at=26-12-2026 14:11:00.00\r\n", N(14, 32))
pic = os.path.join(d, "MARG_PICTURE.txt"); io.open(pic, "w").write("PICTURE\n")
WD.main(["--pull-file", pf, "--picture", pic, "--stamp-file", st, "--alarm-file", os.path.join(d, "al.txt"), "--logdir", d,
         "--off-dir", os.path.join(d, "off"), "--now", N(14, 32).isoformat(), "--no-feed"])
logt = io.open(os.path.join(d, "watchdog_2026-12.log")).read()
ok("T8 the log line: state=ok age=21 last_end=14:11 (a pull running since 14:20)", "state=ok age=21 min last_end=14:11 (a pull running since 14:20)" in logt, logt.strip()[:90])
ok("T8 picture untouched, no alarm", io.open(pic).read() == "PICTURE\n" and not os.path.exists(os.path.join(d, "al.txt")))
# R1 LIVE-SHAPE REPLAY (argv[2] = the pull log of END times, argv[3] = the watchdog's month log): every reading that said 'unknown',
# judged the new way -- the previous pull's end is the last END before the reading; the running pull's START is the reading's 10-minute slot
import re
if len(sys.argv) > 3:
    ends = []
    for l in io.open(sys.argv[2], encoding="utf-8", errors="replace"):
        m = re.match(r"(\d{2})-(\d{2})-(\d{4})\s+(\d{1,2}):(\d{2}):(\d{2})", l.strip())
        if m and l.rstrip().endswith("ok"):
            d_, mo, y, hh, mm, ss = (int(x) for x in m.groups()); ends.append(dt.datetime(y, mo, d_, hh, mm, ss, tzinfo=IST))
    for l in io.open(sys.argv[3], encoding="utf-8", errors="replace"):          # the pull log misses runs: the watchdog's own ok readings name their END too
        m = re.match(r"(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2}) state=ok .*last_end=(\d{2}):(\d{2})", l)
        if m:
            y, mo, d_, hh, mm, eh, em = (int(x) for x in m.groups())
            e = dt.datetime(y, mo, d_, eh, em, tzinfo=IST)
            if e > dt.datetime(y, mo, d_, hh, mm, tzinfo=IST): e -= dt.timedelta(days=1)
            ends.append(e)
    ends.sort(); import bisect; tally = {}
    n = 0
    for l in io.open(sys.argv[3], encoding="utf-8", errors="replace"):
        if "state=unknown" not in l: continue
        m = re.match(r"(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2})", l)
        if not m: continue
        now = dt.datetime(*(int(x) for x in m.groups()), tzinfo=IST); n += 1
        i = bisect.bisect_left(ends, now) - 1
        start = now.replace(minute=now.minute - now.minute % 10, second=2)
        pull = "START %s\r\n" % start.strftime("%d-%m-%Y %H:%M:%S.00")
        facts = ("at=%s\r\n" % ends[i].strftime("%d-%m-%Y %H:%M:%S.00")) if i >= 0 else None
        c, *_ = case(pull, facts, now, stamp_age_min=999 if "(watchdog just woke)" in l else 15)
        tally[c["state"]] = tally.get(c["state"], 0) + 1
    ok("R1 the month's 'unknown' readings judged the new way: none unknown, every one ok (or 'woke' after the PC slept)", n > 0 and "unknown" not in tally and tally.get("ok", 0) + tally.get("woke", 0) == n, "%d readings -> %s" % (n, tally))
print("\n%d of %d green" % (sum(R), len(R))); sys.exit(0 if all(R) else 1)
