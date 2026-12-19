"""walk_s1481.py -- made-up report folders; the old guard is the control. python walk_s1481.py <new guard> <old guard>"""
import datetime as dt, importlib.util, os, shutil, subprocess, sys, tempfile
new, old = sys.argv[1], sys.argv[2]
s = importlib.util.spec_from_file_location("g", new); g = importlib.util.module_from_spec(s); s.loader.exec_module(g)
D = dt.datetime(2026, 12, 19)
at = lambda h, m=0, d=0: D + dt.timedelta(days=d, hours=h, minutes=m)
def folder(times):
    t = tempfile.mkdtemp(); os.makedirs(os.path.join(t, "reports"))
    for r, w in zip(g.REPORTS, times):
        if w: open(os.path.join(t, r), "w").write("X\nwhen       : %s (local clock)\n" % w.strftime("%Y-%m-%d %H:%M:%S"))
    return t
Y = [at(3, 21, -1), at(3, 25, -1), at(3, 37, -1), at(3, 38, -1), at(3, 40, -1)]
T = [at(3, 21), at(3, 25), at(3, 37), at(3, 38), at(3, 40)]
bad = 0
def ck(name, got, want):
    global bad; ok = got == want; bad += not ok; print(("PASS " if ok else "FAIL ") + name, got)
long_ago = at(0, 0, -3)
ck("W1 whole night -> skip", g.decide(folder(T), at(7, 30), long_ago)[0], 3)
ck("W2 no run today -> run", g.decide(folder(Y), at(7, 30), long_ago)[0], 0)
cut = [T[0]] + Y[1:]
ck("W3 19-Dec: restart 03:35, log-on 03:36 -> run", g.decide(folder(cut), at(3, 36), at(3, 35))[0], 0)
ck("W4 19-Dec as it stands at 07:30 -> run", g.decide(folder(cut), at(7, 30), at(3, 35))[0], 0)
ck("W5 night still going, log-on 03:30 -> skip", g.decide(folder(cut), at(3, 30), long_ago)[0], 3)
ck("W6 boot unknown, 4 h later -> run", g.decide(folder(cut), at(7, 30), None)[0], 0)
ck("W7 cut after maintenance -> run", g.decide(folder(T[:2] + Y[2:]), at(7, 30), at(3, 30))[0], 0)
f = folder(cut); ck("W8 only two re-runs a day", [g.decide(f, at(h), at(3, 35))[0] for h in (7, 9, 11, 13)], [0, 0, 3, 3])
ck("W9 the count is the day's own", g.decide(f, at(7, 30, 1), at(3, 35))[0], 0)
ck("W10 no reports at all -> run", g.decide(folder([]), at(7, 30), None)[0], 0)
# the two files as NIGHTLY.bat starts them, on today's real date
now = dt.datetime.now(); td = now.replace(hour=0, minute=0, second=1, microsecond=0); yd = td - dt.timedelta(days=1)
def run(p, times):
    t = folder(times); shutil.copy(p, os.path.join(t, "nightly_guard.py"))
    return subprocess.run([sys.executable, "-B", os.path.join(t, "nightly_guard.py")], capture_output=True).returncode, len(os.listdir(os.path.join(t, "reports"))) > 0
ck("W11 new, whole night", run(new, [td] * 5), (3, True))
ck("W12 new, cut short", run(new, [td] + [yd] * 4)[0], 0 if (now - td).total_seconds() > 3600 else 3)
ck("CONTROL old guard, cut short: skips (the fault)", run(old, [td] + [yd] * 4)[0], 3)
print("ALL PASS" if not bad else "%d FAILED" % bad); sys.exit(bool(bad))
