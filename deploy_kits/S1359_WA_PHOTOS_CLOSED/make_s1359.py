#!/usr/bin/env python3
"""make_s1359.py <the live records.py> <out> -- S1359: the live bytes + block_s1359.py.txt at the end (the pin is in TO_PINS.md5)."""
import os, sys
src = open(sys.argv[1], "rb").read(); blk = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "block_s1359.py.txt"), "rb").read()
if b"S1359" in src or not src.endswith(b"\n"):
    sys.exit("!! not the file this block was made for")
open(sys.argv[2], "wb").write(src + blk)
