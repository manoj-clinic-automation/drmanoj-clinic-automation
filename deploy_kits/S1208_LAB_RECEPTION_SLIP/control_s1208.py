#!/usr/bin/env python3
"""control_s1208.py -- S1208_LAB_RECEPTION_SLIP: the walk on copies of the kit with ONE rule broken in each.
Every mutant must go red. Prints one line per mutant and last 'CONTROL red/total'.   python3 control_s1208.py <to/>"""
import os
import shutil
import subprocess
import sys
import tempfile

TO = os.path.abspath(sys.argv[1])
WALK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "walk_s1208.py")
MUTANTS = [
    ("nogate", "lab_reception.py", '    return bool(u) and str(LS.setting("lab.reception.on", "0")).strip() == "1" and u in logins()',
     "    return True"),
    ("noslipdup", "lab_reception.py", '    if r:\n        raise ValueError("स्लिप %s पहले से', '    if False:\n        raise ValueError("स्लिप %s पहले से'),
    ("nolabdup", "lab_reception.py", '    if r:\n        raise ValueError("लैब नं. %s पहले से', '    if False:\n        raise ValueError("लैब नं. %s पहले से'),
    ("nomatch", "lab_reception.py", '    if b["req"] == e["slip_no"]:\n        return ("ok"', '    if True:\n        return ("ok"'),
    ("nomissing", "lab_reception.py", 'if v[0]["req"] is None and k not in have and v[0]["source"] == "labpc"]', "if False]"),
    ("noowner", "lab_reception.py", "    if not LS.is_owner(u):\n        return Response(\"Not for", "    if False:\n        return Response(\"Not for"),
    ("no24h", "lab_reception.py", "        if LS.now() - t > dt.timedelta(hours=24):", "        if False:"),
    ("noblock", "lab_door.py", "    import lab_reception as _s1208", "    raise ImportError('mutant')"),
    ("nolink", "lab_staff.py", "href='/finance/lab/aaya'", "href='/finance/lab/subah'"),
]
red = 0
for name, fname, old, new in MUTANTS:
    d = tempfile.mkdtemp(prefix="c1208_")
    try:
        dst = os.path.join(d, "to")
        shutil.copytree(TO, dst)
        p = os.path.join(dst, fname)
        src = open(p, encoding="utf-8").read()
        if src.count(old) != 1:
            print("MUTANT %-12s NOT APPLIED (anchor found %d times)" % (name, src.count(old)))
            continue
        open(p, "w", encoding="utf-8").write(src.replace(old, new))
        out = subprocess.run([sys.executable, "-B", "-W", "ignore", WALK, dst], capture_output=True, text=True, timeout=300,
                             cwd=d).stdout.strip().splitlines()
        last = out[-1] if out else "(no output)"
        ok = last.startswith("WALK ") and last[5:].split("/")[0] == last[5:].split("/")[1]
        red += 0 if ok else 1
        print("MUTANT %-12s %s %s" % (name, "survived" if ok else "red", last))
    finally:
        shutil.rmtree(d, ignore_errors=True)
print("CONTROL %d/%d" % (red, len(MUTANTS)))
