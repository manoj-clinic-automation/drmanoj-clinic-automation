"""mut_s1617.py <to> <live> <home_frame.py> -- each mutant of the two files must turn walk_s1617 red. Last line: MUTANTS red/all"""
import os, shutil, subprocess, sys, tempfile
TO, LIVE, HF = (os.path.abspath(x) for x in sys.argv[1:4])
K = os.path.dirname(os.path.abspath(__file__))
MUT = [
    ("lab_day_report.py", '"miss": ("%d patient%s not entered"', '"miss": ("%d bill%s not entered"'),
    ("lab_day_report.py", '        return ("%s" % u).strip().lower() in _logins("lab.report.logins", "shavez")', '        return False'),
    ("lab_critical.py", '    if a is None and b is None and usual:', '    if False:'),
    ("lab_critical.py", 'usual_range(c, code, names.get(code) or code) if num(r[2]) is None and num(r[3]) is None else None),', 'None),'),
    ("lab_critical.py", '                if x is not None and y is not None and 0 <= x < y:', '                if x is not None and y is not None and x > y:'),
]
red = 0
for i, (f, a, b) in enumerate(MUT, 1):
    d = tempfile.mkdtemp(prefix="m1617_")
    for x in os.listdir(TO):
        if x.endswith(".py"):
            shutil.copy2(os.path.join(TO, x), d)
    s = open(os.path.join(d, f), encoding="utf-8").read()
    assert s.count(a) == 1, (i, f, a[:60], s.count(a))
    open(os.path.join(d, f), "w", encoding="utf-8").write(s.replace(a, b))
    p = subprocess.run([sys.executable, "-B", os.path.join(K, "walk_s1617.py"), d, LIVE, HF], capture_output=True, text=True, timeout=600)
    reds = [l.split()[1] for l in p.stdout.splitlines() if l.startswith("RED")]
    ok = bool(reds) or p.returncode != 0 and "WALK" not in p.stdout
    red += ok
    print("M%02d %s %-18s %s" % (i, "red  " if ok else "ALIVE", f, ",".join(reds) or p.stdout.strip().splitlines()[-1:]), flush=True)
    shutil.rmtree(d, ignore_errors=True)
print("MUTANTS %d/%d" % (red, len(MUT)))
