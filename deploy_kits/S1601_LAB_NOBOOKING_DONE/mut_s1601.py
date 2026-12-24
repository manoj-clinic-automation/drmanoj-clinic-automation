"""mut_s1601.py <to> <live> <home_frame.py> -- each mutant of the three files must turn walk_s1595 red. Last line: MUTANTS red/all"""
import os, shutil, subprocess, sys, tempfile
TO, LIVE, HF = (os.path.abspath(x) for x in sys.argv[1:4])
K = os.path.dirname(os.path.abspath(__file__))
MUT = [
    ("lab_report_check.py", '"melitus": "mellitus", ', ''),
    ("lab_report_check.py", '(r"\\b(can|cannot|could|should|must|may|will|to) be use\\b", r"\\1 be used"), ', ''),
    ("lab_report_check.py", '(r"\\bmg/dl\\b", "mg/dL", "mg/dl"),', ''),
    ("lab_report_check.py", 's = re.sub(r"\\\\(par|line)\\b ?", "\\n", s)', 'pass'),
    ("lab_report_check.py", '(2, 2, r"HBA1C|GLYCO")', '(1, 2, r"HBA1C|GLYCO")'),
    ("lab_report_check.py", 'if best and (best[0] > sec or', 'if best and (best[0] < sec or'),
    ("lab_report_check.py", '                st = "done"', '                st = fix["state"]'),
    ("lab_report_check.py", '        rows = to_type(c)', '        rows = []'),
    ("lab_report_check.py", '            if norm(text) and md5(text) != md5(cur[1]):', '            if False:'),
    ("lab_report_check.py", '    if not LT.may_set(u):\n        return jsonify(ok=False, error="This is not for this login."), 403\n    act,', '    act,'),
    ("lab_report_check.py", '    ok = lambda u: LT.may(u, "labmate")', '    ok = lambda u: True'),
    ("lab_report_check.py", '    if re.search(r"[ \\t]+[,.;:](?!\\d)", t):', '    if False:'),
    ("lab_report_check.py", '            if md5(text) == md5(n["text"]):', '            if False:'),
    ("lab_report_check.py", '        out += [p[3:] for p in LL.PANELS]', '        pass'),
    ("lab_labmate.py", '        h += RC.labmate_card(c, u)', '        pass'),
    ("lab_door.py", '("S1595", "lab_report_check", "S1470",', '("S1595", "lab_report_chek", "S1470",'),
    ("lab_labmate.py", '        elif off or code in nob:', '        elif code in nob:'),
    ("lab_labmate.py", '        elif off or code in nob:', '        elif off:'),
    ("lab_labmate.py", 'NO_BOOK = ("no", "n", "false", "0")', 'NO_BOOK = ("zz",)'),
    ("lab_labmate.py", "set its 'Booking Allowed' to No instead%s", "tick 'Test not in use' on it instead%s"),
    ("lab_labmate.py", " Never rename it: the name prints on its old reports.</div>", "</div>"),
    ("lab_report_check.py", '    for m in re.finditer(r"\\b(liner)\\b", t, re.I):', '    for m in []:'),
    ("lab_report_check.py", '    if any(_result_line(x) for x in t.split("\\n")):', '    if False:'),
    ("lab_report_check.py", '    if re.search(r"value\\s*[:=]\\s*\\d", t, re.I):', '    if False:'),
    ("lab_report_check.py", '(r"\\bmgm\\s*/\\s*d[lL]\\b", "mg/dL", "mgm/dl"), ', ''),
    ("lab_report_check.py", '(r"\\bHb\\s*Alc\\b", "HbA1c"), ', ''),
    ("lab_report_check.py", '        return True                                                        # both words', '        return False                                                       # both words'),
]
red = 0
for i, (f, a, b) in enumerate(MUT, 1):
    d = tempfile.mkdtemp(prefix="m1601_")
    for x in os.listdir(TO):
        shutil.copy2(os.path.join(TO, x), d)
    s = open(os.path.join(d, f), encoding="utf-8").read()
    assert s.count(a) == 1, (i, f, a[:60], s.count(a))
    open(os.path.join(d, f), "w", encoding="utf-8").write(s.replace(a, b))
    p = subprocess.run([sys.executable, "-B", os.path.join(K, "walk_s1601.py"), d, LIVE, HF], capture_output=True, text=True, timeout=600)
    reds = [l.split()[1] for l in p.stdout.splitlines() if l.startswith("RED")]
    ok = bool(reds) or p.returncode != 0 and "WALK" not in p.stdout
    red += ok
    print("M%02d %s %-18s %s" % (i, "red  " if ok else "ALIVE", f, ",".join(reds) or p.stdout.strip().splitlines()[-1:] ), flush=True)
    shutil.rmtree(d, ignore_errors=True)
print("MUTANTS %d/%d" % (red, len(MUT)))
