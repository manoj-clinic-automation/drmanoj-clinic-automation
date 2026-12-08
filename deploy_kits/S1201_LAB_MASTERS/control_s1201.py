#!/usr/bin/env python3
"""control_s1201.py -- S1201's control: copies the kit's to/ folder, breaks ONE rule in each copy, runs the walk on it.
Every mutant must go red. Prints one line per mutant and last 'CONTROL red/total'.   python3 control_s1201.py <to/>"""
import os
import shutil
import subprocess
import sys
import tempfile

TO = os.path.abspath(sys.argv[1])
WALK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "walk_s1201.py")
MUTANTS = [
    ("gate", "lab_masters_page.py", "    return u in owners() or u in extra", "    return True"),
    ("webtypo", "lab_masters_page.py", '        if src == "web" and val <= 1:', "        if False:"),
    ("undo", "lab_masters_page.py", '            if not r or r[0] not in KINDS or r[1] == "undone":', '            if not r or r[1] == "undone":'),
    ("patient", "lab_masters.py", "        if bad:", "        if False:"),
    ("vendor", "lab_masters_page.py", '        if t.get("web") is not None and t["web"] <= 1:\n            vendor', '        if False:\n            vendor'),
    ("escape", "lab_masters_page.py", '        "ok" if x["state"] == "agreed" else "", esc(x["name"]), esc(x.get("lm") or DASH), esc(x["list"]), esc(x["by"]), right)',
     '        "ok" if x["state"] == "agreed" else "", esc(x["name"]), esc(x.get("lm") or DASH), esc(x["list"]), esc(x["by"]), right).replace("&lt;b&gt;", "<b>").replace("&lt;/b&gt;", "</b>")'),
    ("labmatelist", "lab_masters_page.py", '            t["to_labmate"] = True', '            t["to_labmate"] = False'),
    ("active", "lab_masters_page.py", '        if r["code"] in taken or r.get("off") or (act is not None and r["code"] not in act):',
     '        if r["code"] in taken or r.get("off"):'),
    ("booked", "lab_masters_page.py", "            r = r or lm_by_booked.get(code.strip())", "            r = r"),
    ("noblock", "lab_door.py", "    import lab_masters_page as _s1201", "    raise ImportError('mutant')"),
]
red = 0
for name, fname, old, new in MUTANTS:
    d = tempfile.mkdtemp(prefix="c1201_")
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
