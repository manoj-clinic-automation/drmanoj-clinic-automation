#!/usr/bin/env python3
"""make_s1262.py <folder holding the box's renewals_one.py> <out folder> <block_s1262.py> -- ONE counted edit from the box's own bytes:
the block inserted once, before the file's '__main__' line."""
import os, sys
src, out, blk = sys.argv[1:4]
s = open(os.path.join(src, "renewals_one.py"), encoding="utf-8").read()
anchor = '\n\nif __name__ == "__main__":\n    a = sys.argv[1:]'
if s.count(anchor) != 1 or "S1262_NAMIT_INSURANCE_WA" in s:
    print("ANCHOR"); sys.exit(1)
b = open(blk, encoding="utf-8").read()
open(os.path.join(out, "renewals_one.py"), "w", encoding="utf-8").write(s.replace(anchor, b.rstrip("\n") + "\n" + anchor, 1))
print("REBUILT")
