"""mut_s1605.py <to> <live> <home_frame.py> -- each mutant of the five files must turn walk_s1605 red. Last line: MUTANTS red/all"""
import os, shutil, subprocess, sys, tempfile
TO, LIVE, HF = (os.path.abspath(x) for x in sys.argv[1:4])
K = os.path.dirname(os.path.abspath(__file__))
MUT = [
    ("lab_day_report.py", "MAKE_HOUR = 6", "MAKE_HOUR = 17"),
    ("lab_day_report.py", "REMIND_HOUR = 20", "REMIND_HOUR = 21"),
    ("lab_day_report.py", '    if h >= REMIND_HOUR and _meta(c, "remind|" + t) is None:', '    if h >= REMIND_HOUR:'),
    ("lab_day_report.py", "            if b[\"key\"] in have:\n                continue", "            if False:\n                continue"),
    ("lab_day_report.py", '        w = {"s1284_check": _w_check, "s1282_samples": _w_rec}.get(tail)', '        w = {"s1284_check": _w_check}.get(tail)'),
    ("lab_day_report.py", '        w = {"s1284_check": _w_check, "s1282_samples": _w_rec}.get(tail)', '        w = {"s1282_samples": _w_rec}.get(tail)'),
    ("lab_day_report.py", '    if not LS.is_owner(LS.user()):\n        return Response("Not for this login."', '    if False:\n        return Response("Not for this login."'),
    ("lab_day_report.py", ' and (request.args.get("d") or J.today()) == J.today():', ':'),
    ("lab_day_report.py", 'if h is not None and request.args.get("din") != "kal" and', 'if h is not None and'),
    ("lab_day_report.py", '                if (r.get("finding") or "").startswith("Not entered at reception")]', '                if False]'),
    ("lab_day_report.py", '    if h >= MAKE_HOUR and kept(c, y)[0] is None:', '    if h >= MAKE_HOUR:'),
    ("lab_journey.py", '            import lab_day_report\n            fix += " · " + lab_day_report.tick(c)', '            pass'),
    ("lab_journey.py", '    if k.startswith("miss|"):', '    if k.startswith("misss|"):'),
    ("lab_critical.py", "FAR = 8.0", "FAR = 80.0"),
    ("lab_critical.py", '(a is not None and a > 0 and x < a / FAR)', '(a is not None and a > 0 and x < a / FAR / 100)'),
    ("lab_critical.py", '        bits.append("Labmate में एंट्री जाँचें" if hi else "check the entry in Labmate")', '        pass'),
    ("lab_bhawna_pages.py", '"<div class=\'sm3\'><b>Check the entry in Labmate</b>', '"<div class=\'sm3\'><b>Check</b>'),
    ("lab_door.py", '("S1605", "lab_day_report", "S1602",', '("S1605", "lab_day_reprt", "S1602",'),
]
red = 0
for i, (f, a, b) in enumerate(MUT, 1):
    d = tempfile.mkdtemp(prefix="m1605_")
    for x in os.listdir(TO):
        if x.endswith(".py"):
            shutil.copy2(os.path.join(TO, x), d)
    s = open(os.path.join(d, f), encoding="utf-8").read()
    assert s.count(a) == 1, (i, f, a[:60], s.count(a))
    open(os.path.join(d, f), "w", encoding="utf-8").write(s.replace(a, b))
    p = subprocess.run([sys.executable, "-B", os.path.join(K, "walk_s1605.py"), d, LIVE, HF], capture_output=True, text=True, timeout=600)
    reds = [l.split()[1] for l in p.stdout.splitlines() if l.startswith("RED")]
    ok = bool(reds) or p.returncode != 0 and "WALK" not in p.stdout
    red += ok
    print("M%02d %s %-18s %s" % (i, "red  " if ok else "ALIVE", f, ",".join(reds) or p.stdout.strip().splitlines()[-1:]), flush=True)
    shutil.rmtree(d, ignore_errors=True)
print("MUTANTS %d/%d" % (red, len(MUT)))
