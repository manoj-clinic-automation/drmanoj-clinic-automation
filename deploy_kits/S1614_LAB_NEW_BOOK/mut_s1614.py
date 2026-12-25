"""mut_s1614.py <to> <live> <home_frame.py> -- each mutant of the two files must turn walk_s1605 red. Last line: MUTANTS red/all"""
import os, shutil, subprocess, sys, tempfile
TO, LIVE, HF = (os.path.abspath(x) for x in sys.argv[1:4])
K = os.path.dirname(os.path.abspath(__file__))
MUT = [
    ("lab_journey_web.py", '            fam, why = new_book_family(n, j.get("fam"))', '            fam, why = new_book_family(n, None)'),
    ("lab_journey_web.py", '    if fam:\n        return (pick or fam[0]), None\n    if pick:\n        return pick, None', '    if fam:\n        return (pick or fam[0]), None'),
    ("lab_journey_web.py", '    if pick and pick not in BOOK_PICK:', '    if False:'),
    ("lab_journey_web.py", '            if any(b["first_no"] == n for b in J.books(c)):\n                return _bad("ये बुक पहले से दर्ज है")', '            if False:\n                return _bad("ये बुक पहले से दर्ज है")'),
    ("lab_journey_web.py", 'BOOK_PICK = tuple(f[2] for f in J.FAMILIES if f[2] not in J.ADMISSION_BOOKS)', 'BOOK_PICK = tuple(f[2] for f in J.FAMILIES)'),
    ("lab_bhawna_more.py", 'W.new_book_family(n, j.get("fam"), english=True)', 'W.new_book_family(n, None, english=True)'),
    ("lab_bhawna_more.py", "<select class='bi' id='nbf' aria-label='Whose book'>%s</select>", "<input class='bi' id='nbf' value='%s'>"),
]
red = 0
for i, (f, a, b) in enumerate(MUT, 1):
    d = tempfile.mkdtemp(prefix="m1614_")
    for x in os.listdir(TO):
        if x.endswith(".py"):
            shutil.copy2(os.path.join(TO, x), d)
    s = open(os.path.join(d, f), encoding="utf-8").read()
    assert s.count(a) == 1, (i, f, a[:60], s.count(a))
    open(os.path.join(d, f), "w", encoding="utf-8").write(s.replace(a, b))
    p = subprocess.run([sys.executable, "-B", os.path.join(K, "walk_s1614.py"), d, LIVE, HF], capture_output=True, text=True, timeout=600)
    reds = [l.split()[1] for l in p.stdout.splitlines() if l.startswith("RED")]
    ok = bool(reds) or p.returncode != 0 and "WALK" not in p.stdout
    red += ok
    print("M%02d %s %-18s %s" % (i, "red  " if ok else "ALIVE", f, ",".join(reds) or p.stdout.strip().splitlines()[-1:]), flush=True)
    shutil.rmtree(d, ignore_errors=True)
print("MUTANTS %d/%d" % (red, len(MUT)))
