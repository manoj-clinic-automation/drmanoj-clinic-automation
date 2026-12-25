"""mut_s1611.py <to> <live> <home_frame.py> -- each mutant of the two files must turn walk_s1605 red. Last line: MUTANTS red/all"""
import os, shutil, subprocess, sys, tempfile
TO, LIVE, HF = (os.path.abspath(x) for x in sys.argv[1:4])
K = os.path.dirname(os.path.abspath(__file__))
MUT = [
    ("lab_day_report.py", '    return bool(u) and W.may_desk(u)                                       # his login (always) and Dr Bhawna\'s', '    return bool(u)'),
    ("lab_day_report.py", '    bp.add_url_rule(SEND, "s1611_send", send_api, methods=["POST"])', '    pass'),
    ("lab_day_report.py", '        if s["key"] == "rec":                                              # reception\'s own message list too (closes once entered)', '        if False:'),
    ("lab_day_report.py", '        if s.get("auto") or not s["body"] or not s["to"] or (key != "all" and key != s["key"]):', '        if s.get("auto") or not s["body"] or not s["to"]:'),
    ("lab_day_report.py", '            btn = "<button type=\'button\' class=\'sb%s\' onclick=\\"rsend(\'%s\',this)\\">%s</button>" % (" done" if w else "", _esc(s["key"]), ("Sent %s" % w) if w else "Send")', '            btn = "<button type=\'button\' class=\'sb\' onclick=\\"rsend(\'%s\',this)\\">Send</button>" % _esc(s["key"])'),
    ("lab_day_report.py", '"<a class=\'hb\' href=\'%s\' aria-label=\'Portal\'>', '"<a class=\'hb\' href=\'%s\' aria-label=\'Home\'>'),
    ("lab_day_report.py", '        _a((LINKS["patient"] + x["bkey"]) if x.get("bkey") else "", x["lab_no"]), _esc(x["kind"]),', '        _a("", x["lab_no"]), _esc(x["kind"]),'),
    ("lab_day_report.py", '    if D is not None and (D.get("v") or 1) < VERSION and day == yesterday():', '    if False:'),
    ("lab_day_report.py", '    if m.get("err") or not m:\n        tiles = "<div class=\'err\'>', '    if True:\n        tiles = "<div class=\'err\'>'),
    ("lab_day_report.py", '            if j > i >= 0 and j - i < 3000 and may_see(LS.user()):              # S1611: Dr Bhawna too', '            if j > i >= 0 and j - i < 3000 and False:'),
    ("lab_staff_push.py", ' + messages(c, now) + day_report(c, now):', ' + messages(c, now):'),
    ("lab_day_report.py", '    return [("dayrep|%d" % i, login,', '    return [("dayrep|0", login,'),
]
red = 0
for i, (f, a, b) in enumerate(MUT, 1):
    d = tempfile.mkdtemp(prefix="m1611_")
    for x in os.listdir(TO):
        if x.endswith(".py"):
            shutil.copy2(os.path.join(TO, x), d)
    s = open(os.path.join(d, f), encoding="utf-8").read()
    assert s.count(a) == 1, (i, f, a[:60], s.count(a))
    open(os.path.join(d, f), "w", encoding="utf-8").write(s.replace(a, b))
    p = subprocess.run([sys.executable, "-B", os.path.join(K, "walk_s1611.py"), d, LIVE, HF], capture_output=True, text=True, timeout=600)
    reds = [l.split()[1] for l in p.stdout.splitlines() if l.startswith("RED")]
    ok = bool(reds) or p.returncode != 0 and "WALK" not in p.stdout
    red += ok
    print("M%02d %s %-18s %s" % (i, "red  " if ok else "ALIVE", f, ",".join(reds) or p.stdout.strip().splitlines()[-1:]), flush=True)
    shutil.rmtree(d, ignore_errors=True)
print("MUTANTS %d/%d" % (red, len(MUT)))
