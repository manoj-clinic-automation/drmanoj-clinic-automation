"""mut_s1602.py <to> <live> <home_frame.py> -- each mutant of the three files (lab_test_run, lab_report_check, lab_door) must turn walk_s1602 red. Last line: MUTANTS red/all"""
import os, shutil, subprocess, sys, tempfile
TO, LIVE, HF = (os.path.abspath(x) for x in sys.argv[1:4])
K = os.path.dirname(os.path.abspath(__file__))
MUT = [
    ("lab_report_check.py", '"melitus": "mellitus", ', ''),
    ("lab_report_check.py", '(2, 2, r"HBA1C|GLYCO")', '(1, 2, r"HBA1C|GLYCO")'),
    ("lab_report_check.py", 'if best and (best[0] > sec or', 'if best and (best[0] < sec or'),
    ("lab_report_check.py", '                st = "done"', '                st = fix["state"]'),
    ("lab_report_check.py", '        rows = to_type(c)', '        rows = []'),
    ("lab_report_check.py", '    if not LT.may_set(u):\n        return jsonify(ok=False, error="This is not for this login."), 403\n    act,', '    act,'),
    ("lab_report_check.py", '        out += [p[3:] for p in LL.PANELS]', '        pass'),
    ("lab_report_check.py", '    for m in re.finditer(r"\\b(liner)\\b", t, re.I):', '    for m in []:'),
    ("lab_report_check.py", '    if any(_result_line(x) for x in t.split("\\n")):', '    if False:'),
    ("lab_report_check.py", '    if re.search(r"value\\s*[:=]\\s*\\d", t, re.I):', '    if False:'),
    ("lab_door.py", '("S1595", "lab_report_check", "S1470",', '("S1595", "lab_report_chek", "S1470",'),
    ("lab_test_run.py", 'TEST_NAME = re.compile(r"^\\s*TEST\\b", re.I)', 'TEST_NAME = re.compile(r"^\\s*TEST", re.I)'),
    ("lab_test_run.py", '        if r["kind"] != "blank" and r["code"] not in count:', '        if False:'),
    ("lab_test_run.py", '        if code not in want and code[:3] not in ("G99",) and len(code) > 6:', '        if False:'),
    ("lab_test_run.py", '        if n > 1:', '        if n > 2:'),
    ("lab_test_run.py", '                    o = next((o for v, o in others.items() if o["code"] != r["code"] and same(val, v, o.get("dec", 0))), None)', '                    o = None'),
    ("lab_test_run.py", '                x = v["tp"] - v["alb"]', '                x = v["tp"] + v["alb"]'),
    ("lab_test_run.py", '("neut", r"NEUTROPHIL|POLYMORPH", 62)', '("neut", r"NEUTROPHIL|POLYMORPH", 63)'),
    ("lab_test_run.py", '    if r:\n        return json.loads(r[0]), r[1]', '    if False:\n        return json.loads(r[0]), r[1]'),
    ("lab_test_run.py", '        c.execute("UPDATE lab_test_sheet SET state=\'old\' WHERE pack=? AND state=\'current\'", (p,))', '        pass'),
    ("lab_test_run.py", '    bp.add_url_rule(PAGE, "s1602_page", LT.frame(page, "TEST patient run", own))', '    bp.add_url_rule(PAGE, "s1602_page", LT.frame(page, "TEST patient run", ok))'),
    ("lab_test_run.py", '    if not LT.may_set(u):\n        return jsonify(ok=False, error="This is not for this login."), 403\n    if str(', '    if str('),
    ("lab_test_run.py", 'NOT_TEST = " AND refno NOT IN (SELECT refno FROM bills WHERE upper(trim(name)) LIKE \'TEST%\')"', 'NOT_TEST = ""'),
    ("lab_test_run.py", '    if m[:3] == "G00":', '    if False:'),
    ("lab_test_run.py", '    if len(m) < 9:\n        rows', '    if False:\n        rows'),
    ("lab_test_run.py", '        hi_r = next((r for r in rs if r["hi"] is not None and', '        hi_r = None and next((r for r in rs if r["hi"] is not None and'),
    ("lab_test_run.py", '            if not u and r["unit"]:', '            if False:'),
    ("lab_test_run.py", '            if lo is None and hi is None and not RC.norm(x["nfrom"]) and not RC.norm(x["nto"]):', '            if False:'),
    ("lab_test_run.py", '            while (v in taken or', '            while (False or'),
    ("lab_door.py", '("S1602", "lab_test_run", "S1595",', '("S1602", "lab_test_rum", "S1595",'),
    ("lab_report_check.py", "Open the TEST patient run</a>", "Open it</a>"),
    ("lab_test_run.py", '        elif s["lines"] and not s["filled"]:', '        elif False:'),
    ("lab_test_run.py", '            st = "<small>TEST bill \\u2026%s of %s \\u00b7 %d lines</small>" % (esc(b["refno"][-4:])', '            st = "<small>TEST bill \\u2026%s of %s \\u00b7 %d lines</small>" % (esc(b["refno"])'),
    ("lab_test_run.py", '    ok = lambda u: LT.may(u, "labmate") or LS.is_staff(u)', '    ok = lambda u: LT.may(u, "labmate")'),
    ("lab_test_run.py", '    if hi is not None and x > hi:\n        return "H"', '    if hi is not None and x > hi:\n        return ""'),
    ("lab_test_run.py", '    return abs(x - y) < (0.5 * 10 ** -max(d, 0)) + 1e-9', '    return abs(x - y) < 1'),
]
red = 0
for i, (f, a, b) in enumerate(MUT, 1):
    d = tempfile.mkdtemp(prefix="m1602_")
    for x in os.listdir(TO):
        shutil.copy2(os.path.join(TO, x), d)
    s = open(os.path.join(d, f), encoding="utf-8").read()
    assert s.count(a) == 1, (i, f, a[:60], s.count(a))
    open(os.path.join(d, f), "w", encoding="utf-8").write(s.replace(a, b))
    p = subprocess.run([sys.executable, "-B", os.path.join(K, "walk_s1602.py"), d, LIVE, HF], capture_output=True, text=True, timeout=600)
    reds = [l.split()[1] for l in p.stdout.splitlines() if l.startswith("RED")]
    ok = bool(reds) or p.returncode != 0 and "WALK" not in p.stdout
    red += ok
    print("M%02d %s %-18s %s" % (i, "red  " if ok else "ALIVE", f, ",".join(reds) or p.stdout.strip().splitlines()[-1:] ), flush=True)
    shutil.rmtree(d, ignore_errors=True)
print("MUTANTS %d/%d" % (red, len(MUT)))
