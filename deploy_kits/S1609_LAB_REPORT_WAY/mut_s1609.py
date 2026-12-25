"""mut_s1609.py <to> <live> <home_frame.py> -- each mutant of the one file must turn walk_s1605 red. Last line: MUTANTS red/all"""
import os, shutil, subprocess, sys, tempfile
TO, LIVE, HF = (os.path.abspath(x) for x in sys.argv[1:4])
K = os.path.dirname(os.path.abspath(__file__))
MUT = [
    ("lab_day_report.py", """ME_BTN = '<a class=bt href="/finance/lab/b/check">Day check</a>'""", """ME_BTN = '<a class=bt href="/finance/lab/b/chek">Day check</a>'"""),
    ("lab_day_report.py", ', "s1458_me": _w_me, "s1446_check": _w_bcheck}.get(tail)', ', "s1446_check": _w_bcheck}.get(tail)'),
    ("lab_day_report.py", ', "s1458_me": _w_me, "s1446_check": _w_bcheck}.get(tail)', ', "s1458_me": _w_me}.get(tail)'),
    ("lab_day_report.py", '                day = d if (LS.ISO_RE.match(d) and d < J.today()) else yesterday()', '                day = yesterday()'),
    ("lab_day_report.py", """                t = "Yesterday's working" if day == yesterday() else "The day's working\"""", """                t = "Yesterday's working\""""),
    ("lab_day_report.py", """        out.append(("a", "Reception", "could not be read (%s)" % r["err"]))\n    elif r:""", """        out.append(("a", "Reception", "could not be read (%s)" % r["err"]))\n    else:"""),
    ("lab_day_report.py", '                r.set_data(h[:j + 6] + card(D, at, day, t) + h[j + 6:])', '                r.set_data(h[:i] + card(D, at, day, t) + h[i:])'),
]
red = 0
for i, (f, a, b) in enumerate(MUT, 1):
    d = tempfile.mkdtemp(prefix="m1609_")
    for x in os.listdir(TO):
        if x.endswith(".py"):
            shutil.copy2(os.path.join(TO, x), d)
    s = open(os.path.join(d, f), encoding="utf-8").read()
    assert s.count(a) == 1, (i, f, a[:60], s.count(a))
    open(os.path.join(d, f), "w", encoding="utf-8").write(s.replace(a, b))
    p = subprocess.run([sys.executable, "-B", os.path.join(K, "walk_s1609.py"), d, LIVE, HF], capture_output=True, text=True, timeout=600)
    reds = [l.split()[1] for l in p.stdout.splitlines() if l.startswith("RED")]
    ok = bool(reds) or p.returncode != 0 and "WALK" not in p.stdout
    red += ok
    print("M%02d %s %-18s %s" % (i, "red  " if ok else "ALIVE", f, ",".join(reds) or p.stdout.strip().splitlines()[-1:]), flush=True)
    shutil.rmtree(d, ignore_errors=True)
print("MUTANTS %d/%d" % (red, len(MUT)))
