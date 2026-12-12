#!/usr/bin/env python3
"""make_s1236.py -- builds the new procroom.py from the LIVE one (md5-pinned) by ONE exact, counted edit: the S1236 block (block_s1236.py,
beside this file) inserted just before the file's `if __name__ == "__main__":` foot. Refuses if the live bytes are not the pinned ones or
the anchor is not found exactly once.
    python3 -B make_s1236.py <from: procroom.py or its folder> <out: a file or a folder>"""
import hashlib, os, sys
PIN = "4a45254d"
ANCHOR = '\n\nif __name__ == "__main__":\n    # the installer\'s data steps:'
src, dst = sys.argv[1], sys.argv[2]
if os.path.isdir(src):
    src = os.path.join(src, "procroom.py")
if os.path.isdir(dst):
    dst = os.path.join(dst, "procroom.py")
b = open(src, "rb").read()
if hashlib.md5(b).hexdigest()[:8] != PIN:
    sys.exit("REFUSED: %s is %s, not the pinned %s" % (src, hashlib.md5(b).hexdigest()[:8], PIN))
t = b.decode("utf-8")
if t.count(ANCHOR) != 1:
    sys.exit("REFUSED: the anchor is found %d times (expected 1)" % t.count(ANCHOR))
blk = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "block_s1236.py"), encoding="utf-8").read().rstrip("\n") + "\n"
t = t.replace(ANCHOR, "\n" + blk + ANCHOR, 1)
open(dst, "w", encoding="utf-8", newline="").write(t)
print("made %s: %s -> %s (1 edit)" % (dst, PIN, hashlib.md5(t.encode("utf-8")).hexdigest()[:8]))
