"""mut_s1608.py <to> <live> <home_frame.py> -- each mutant of the two files must turn walk_s1605 red. Last line: MUTANTS red/all"""
import os, shutil, subprocess, sys, tempfile
TO, LIVE, HF = (os.path.abspath(x) for x in sys.argv[1:4])
K = os.path.dirname(os.path.abspath(__file__))
MUT = [
    ("lab_critical.py", "SUGAR_HIGH = 300.0", "SUGAR_HIGH = 400.0"),
    ("lab_critical.py", "SUGAR_HIGH = 300.0", "SUGAR_HIGH = 350.0"),
    ("lab_critical.py", "            if new and rx == SUGAR_RX and rules is CRIT_DEFAULT:", "            if rx == SUGAR_RX and rules is CRIT_DEFAULT:"),
    ("lab_critical.py", '        new = (day or "") >= sfrom', '        new = True'),
    ("lab_critical.py", 'r[0], r[2], r[3], (b[2] or "") >= sfrom) else None', 'r[0], r[2], r[3], False) else None'),
    ("lab_day_report.py", '        if s["kind"] not in ("lab", "dth_opd"):', '        if s["kind"] not in ("dth_opd",):'),
    ("lab_day_report.py", '        if s["id"] in by_sid or (bk and bk in by_bk) or s["id"] in staff_sid:', '        if (bk and bk in by_bk) or s["id"] in staff_sid:'),
    ("lab_day_report.py", '            if rid not in by_cid:', '            if True:'),
    ("lab_day_report.py", '    if D is not None and (D.get("v") or 1) < VERSION and day == yesterday():', '    if False:'),
    ("lab_day_report.py", '    sl = D.get("slips")                                                    # S1608: at the top', '    sl = None'),
    ("lab_day_report.py", '    D["slips"] = _part(lambda: slips(c, day))                              # S1608', '    pass'),
]
red = 0
for i, (f, a, b) in enumerate(MUT, 1):
    d = tempfile.mkdtemp(prefix="m1608_")
    for x in os.listdir(TO):
        if x.endswith(".py"):
            shutil.copy2(os.path.join(TO, x), d)
    s = open(os.path.join(d, f), encoding="utf-8").read()
    assert s.count(a) == 1, (i, f, a[:60], s.count(a))
    open(os.path.join(d, f), "w", encoding="utf-8").write(s.replace(a, b))
    p = subprocess.run([sys.executable, "-B", os.path.join(K, "walk_s1608.py"), d, LIVE, HF], capture_output=True, text=True, timeout=600)
    reds = [l.split()[1] for l in p.stdout.splitlines() if l.startswith("RED")]
    ok = bool(reds) or p.returncode != 0 and "WALK" not in p.stdout
    red += ok
    print("M%02d %s %-18s %s" % (i, "red  " if ok else "ALIVE", f, ",".join(reds) or p.stdout.strip().splitlines()[-1:]), flush=True)
    shutil.rmtree(d, ignore_errors=True)
print("MUTANTS %d/%d" % (red, len(MUT)))
