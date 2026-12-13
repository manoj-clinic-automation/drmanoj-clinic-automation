#!/usr/bin/env python3
"""make_s1265.py -- S1265_LICENCES_UPLOAD_BOX (Scan App S686, 13-Dec-2026; his 'okay to build now' 15:59 IST on mock-up
QqcpfkUppgWynD382EeBPr). Two counted edits on the LIVE licences.py (md5-pinned); refuses on a wrong pin or an anchor not found exactly once.
  1. init(): one line before 'return VERSION' -- _s1265_mount(ar, gate), the Papers to upload box (mounted last, after everything S1229 does).
  2. the S1265 block appended at the end of the file (S1265_BLOCK.txt, beside this file).
    python3 -B make_s1265.py <from folder> <out folder>"""
import hashlib, os, sys
SRC, DST = sys.argv[1], sys.argv[2]
NAME, PIN = "licences.py", "afb59173"
A1 = '    MOUNTED = all(k in OLD for k in ("renew_item", "section_top", "parts"))\n    return VERSION\n'
B1 = ('    MOUNTED = all(k in OLD for k in ("renew_item", "section_top", "parts"))\n'
      '    _s1265_mount(ar, gate)                                           # S1265: the Papers to upload box (his word 15:59 13-Dec)\n'
      '    return VERSION\n')
raw = open(os.path.join(SRC, NAME), "rb").read()
h = hashlib.md5(raw).hexdigest()[:8]
if h != PIN:
    sys.exit("REFUSED: %s is %s, not the pinned %s" % (NAME, h, PIN))
t = raw.decode("utf-8")
if t.count(A1) != 1:
    sys.exit("REFUSED: %s anchor 1 found %d times" % (NAME, t.count(A1)))
if not t.endswith(A1):
    sys.exit("REFUSED: %s does not end with init's return (the block goes after it)" % NAME)
if "S1265" in t:
    sys.exit("REFUSED: %s already carries S1265" % NAME)
t = t.replace(A1, B1, 1)
block = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "S1265_BLOCK.txt"), encoding="utf-8").read()
t = t + block
os.makedirs(DST, exist_ok=True)
open(os.path.join(DST, NAME), "w", encoding="utf-8", newline="").write(t)
print("made %s: %s -> %s (1 edit + the S1265 block)" % (NAME, PIN, hashlib.md5(t.encode("utf-8")).hexdigest()[:8]))
