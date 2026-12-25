"""mut_s1604.py <to> <live> <home_frame.py> -- each mutant of the four files (lab_collect, lab_journey, lab_journey_web, lab_card) must turn walk_s1604 red. Last line: MUTANTS red/all"""
import os, shutil, subprocess, sys, tempfile
TO, LIVE, HF = (os.path.abspath(x) for x in sys.argv[1:4])
K = os.path.dirname(os.path.abspath(__file__))
MUT = [
    ("lab_collect.py", '            found = [x for x in found if not _claimed(c, J.bkey(x[0], x[1]), r["id"])]', '            pass'),
    ("lab_collect.py", '        if len(found) > 1:                             # S1604', '        if len(found) > 9:                             # S1604'),
    ("lab_journey.py", 'MISSED_AFTER_MIN = 30', 'MISSED_AFTER_MIN = 0'),
    ("lab_journey.py", 'MISSED_AFTER_MIN = 30', 'MISSED_AFTER_MIN = 300'),
    ("lab_journey.py", '    if not b or is_test_bill(b):\n        return None', '    if not b:\n        return None'),
    ("lab_journey.py", '            w += " · taken by %s · %s (%s)"', '            w += " · by %s · %s (%s)"'),
    ("lab_journey.py", '            if w:\n                r["finding"] = w + r["finding"][len(head):]\n                continue', '            if False:\n                continue'),
    ("lab_journey.py", 'TEST_NAME_RX = re.compile(r"^\\s*TEST\\b", re.I)', 'TEST_NAME_RX = re.compile(r"^\\s*XTEST\\b", re.I)'),
    ("lab_journey_web.py", '        sub.append("<span class=\'inv\'>NOT ENTERED AT RECEPTION</span>%s"', '        sub.append("<span class=\'inv\'>NOT AT RECEPTION</span>%s"'),
    ("lab_journey_web.py", 'r.get("sample") is None else None', 'r.get("sample") is not None else None'),
    ("lab_journey_web.py", '        ("Not entered at reception (%d)" % len(D["missed"])', '        ("Not entered (%d)" % len(D["missed"])'),
    ("lab_card.py", '    if d["bill"] and not d["sid"]:', '    if d["bill"] and d["sid"]:'),
    ("lab_card.py", '                B.tag("Not entered at reception", AMB)', '                B.tag("Not entered", AMB)'),
]
red = 0
for i, (f, a, b) in enumerate(MUT, 1):
    d = tempfile.mkdtemp(prefix="m1604_")
    for x in os.listdir(TO):
        if x.endswith(".py"):
            shutil.copy2(os.path.join(TO, x), d)
    s = open(os.path.join(d, f), encoding="utf-8").read()
    assert s.count(a) == 1, (i, f, a[:60], s.count(a))
    open(os.path.join(d, f), "w", encoding="utf-8").write(s.replace(a, b))
    p = subprocess.run([sys.executable, "-B", os.path.join(K, "walk_s1604.py"), d, LIVE, HF], capture_output=True, text=True, timeout=600)
    reds = [l.split()[1] for l in p.stdout.splitlines() if l.startswith("RED")]
    ok = bool(reds) or p.returncode != 0 and "WALK" not in p.stdout
    red += ok
    print("M%02d %s %-18s %s" % (i, "red  " if ok else "ALIVE", f, ",".join(reds) or p.stdout.strip().splitlines()[-1:]), flush=True)
    shutil.rmtree(d, ignore_errors=True)
print("MUTANTS %d/%d" % (red, len(MUT)))
