#!/usr/bin/env python3
"""make_s1260.py <folder holding the box's stationery.py> <out folder> <block_s1260.py> -- the kit's ONE counted edit, rebuilt from the
box's own bytes: block_s1260.py inserted once, before the file's '__main__' line. The installer compares the result to the shipped file."""
import os, sys
src, out, blk = sys.argv[1:4]
s = open(os.path.join(src, "stationery.py"), encoding="utf-8").read()
anchor = '\n\nif __name__ == "__main__":'
if s.count(anchor) != 1 or "S1260_STATIONERY_NUMBERS_LAB_SET_MONTHS" in s:
    print("ANCHOR"); sys.exit(1)
b = open(blk, encoding="utf-8").read()
open(os.path.join(out, "stationery.py"), "w", encoding="utf-8").write(s.replace(anchor, b.rstrip("\n") + "\n" + anchor, 1))
print("REBUILT")
