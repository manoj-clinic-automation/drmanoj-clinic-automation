#!/usr/bin/env python3
"""make_s1563.py <the box's portal.py> <block_s1563.py> <out portal.py> -- S1563_OT_TILES (the Scan App, S745; the parent's file, PLANNED
line take_S745_kit2): the kit's portal.py made from the box's own bytes: its FROM pin checked, the S1563 block put in once just before
the file's  if __name__ == "__main__":  (so it is wired when gunicorn imports the portal). Prints 'MADE <md5>'."""
import hashlib, sys
FROM = "606bb80d61aaad24ef528d19e950cff4"
MAIN = b'\n\nif __name__ == "__main__":\n'
src, blk, out = sys.argv[1:4]
a = open(src, "rb").read()
if hashlib.md5(a).hexdigest() != FROM:
    print("FROM MISMATCH %s" % hashlib.md5(a).hexdigest()); sys.exit(1)
if b"S1563_TILES" in a:
    print("ALREADY HOLDS S1563"); sys.exit(1)
if a.count(MAIN) != 1:
    print("ANCHOR %d" % a.count(MAIN)); sys.exit(1)
b = open(blk, "rb").read().rstrip(b"\n") + b"\n"
i = a.index(MAIN)
t = a[:i] + b + a[i:]
open(out, "wb").write(t)
print("MADE %s" % hashlib.md5(t).hexdigest())
