#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""log_look.py -- S1421: reads the finance service's log (journalctl -o cat) from stdin and says in one line each what went wrong
in it: the page, the last of our own files in the trace, the error (numbers hidden). Exit 1 = an error inside the lab's own files
that is not a passing 'database is locked'; 2 = only that; 0 = none of the lab's. A fault of another page is named, never hidden."""
import re
import sys

lines = sys.stdin.read().splitlines()
out, i, page = [], 0, ""
while i < len(lines):
    x = lines[i]
    m = re.search(r"Exception on (\S+) \[(\w+)\]", x)
    if m:
        page = m.group(1)
    if "Traceback (most recent call last)" in x:
        files, j = [], i + 1
        while j < len(lines) and (lines[j].startswith((" ", "\t")) or not lines[j].strip()):
            f = re.search(r'File "([^"]+)", line (\d+), in (\S+)', lines[j])
            if f:
                files.append((f.group(1), f.group(2), f.group(3)))
            j += 1
        err = re.sub(r"\d{4,}", "#", lines[j].strip())[:140] if j < len(lines) else "(the log ends here)"
        ours = [f for f in files if "site-packages" not in f[0] and "/lib/python" not in f[0] and "/lib64/python" not in f[0]]
        last = (ours or files or [("?", "?", "?")])[-1]
        lab = any(re.search(r"/(lab_\w+|bhawna_home)\.py$", f[0]) for f in ours)
        out.append((lab, "locked" in err, "%s . %s line %s in %s . %s" % (page or "no page named", last[0].split("/")[-1], last[1], last[2], err)))
        page, i = "", j
    i += 1
for lab, _lk, t in out[:6]:
    print("LOG %s %s" % ("the lab's:" if lab else "another page's:", t))
if not out:
    print("LOG no error")
sys.exit(1 if any(a and not b for a, b, _t in out) else 2 if any(a for a, _b, _t in out) else 0)
