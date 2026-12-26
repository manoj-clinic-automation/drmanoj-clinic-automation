#!/usr/bin/env python3
"""walk_s1639.py -- S1639_MIRROR_AND_SHEETS's walk, two halves on made-up folders (fake Google, made-up logs):
    walk_s1639.py <dir with job_marks.py> <dir with sheets_pull.py>
  jobs   -- a failed job's cause: what was held (the tab, its counts) first, the log's own time stamps dropped, digits masked
  sheets -- 'run --accept <label>' takes one book's shrink once, the old export kept under _held/, every other book guarded
Last line: RESULT S1639 n/m. (The mirror step is rehearsed by its own stand-ins, not here.)"""
import os, re, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__))
J, S = sys.argv[1:3]
tot = [0, 0]
for name, args in (("jobs", ["walk_s1639_jobs.py", J]), ("sheets", ["walk_s1639_sheets.py", S])):
    p = subprocess.run([sys.executable, "-B", os.path.join(H, args[0])] + args[1:], capture_output=True, text=True, timeout=600)
    out = p.stdout + p.stderr
    for l in out.splitlines():
        if l.startswith(("PASS", "FAIL")):
            print("%s %s" % (name, l))
    m = re.findall(r"WALK(?: \w+)? (\d+)/(\d+)", out)
    if m:
        tot[0] += int(m[-1][0]); tot[1] += int(m[-1][1])
    else:
        print("FAIL %s did not finish: %s" % (name, out.strip().splitlines()[-1:] if out.strip() else "no output")); tot[1] += 1
print("RESULT S1639 %d/%d" % tuple(tot))
