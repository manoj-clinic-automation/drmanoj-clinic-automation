#!/usr/bin/env python3
"""walk_s1638.py -- S1638_CAUSES_AND_BOOKS's walk, three halves, all on copies (never the live database, a fake Drive, made-up logs):
    walk_s1638.py <dir with slip_lookup.py> <dir with job_marks.py> <dir with code_bundle.py> <a COPY of finance.db> <a code_nightly.tar.gz>
  slips  -- every day of the copy reads as the live file reads it; a recycled number skipped in a new book is named (control: blind)
  jobs   -- a failed job's finding carries its cause from its own log; digits masked; other jobs give the error's kind only
  road   -- the money road's seven files shipped as a third sibling, byte-equal to the bundle; a missing slot is a WARNING only
The live slip_lookup.py is read from the same folder's ../live/ when given as a fourth slip argument by the installer.
Last line: RESULT S1638 n/m."""
import os, re, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__))
S, J, B, DB, TAR = sys.argv[1:6]
OLD = os.environ.get("S1638_OLD_SLIPS") or S
tot = [0, 0]
for name, args in (("slips", ["walk_s1638_slips.py", OLD, S, DB]), ("jobs", ["walk_s1638_jobs.py", J]), ("road", ["walk_s1638_road.py", B, TAR, DB])):
    p = subprocess.run([sys.executable, "-B", os.path.join(H, args[0])] + args[1:], capture_output=True, text=True, timeout=900)
    out = p.stdout + p.stderr
    for l in out.splitlines():
        if l.startswith(("PASS", "FAIL")):
            print("%s %s" % (name, l))
    m = re.findall(r"WALK(?: \w+)? (\d+)/(\d+)", out)
    if m:
        tot[0] += int(m[-1][0]); tot[1] += int(m[-1][1])
    else:
        print("FAIL %s did not finish: %s" % (name, out.strip().splitlines()[-1:] if out.strip() else "no output")); tot[1] += 1
print("RESULT S1638 %d/%d" % tuple(tot))
