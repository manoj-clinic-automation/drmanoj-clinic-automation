#!/usr/bin/env python3
# make_s1296.py -- kit S1296_NN_ENAGARSEWA_RECEIPT: licences.py 64df54b8 + the appended block S1296_BLOCK.txt (nothing above it changes).
#   python3 make_s1296.py <folder with licences.py at FROM> <out folder>
import hashlib, os, sys
FROM = "64df54b8"
src, out = sys.argv[1], sys.argv[2]
here = os.path.dirname(os.path.abspath(__file__))
b = open(os.path.join(src, "licences.py"), "rb").read()
if hashlib.md5(b).hexdigest()[:8] != FROM:
    sys.exit("licences.py is not at its FROM pin %s" % FROM)
blk = open(os.path.join(here, "S1296_BLOCK.txt"), "rb").read()
if b.count(b"S1296_NN_ENAGARSEWA_RECEIPT") or blk.count(b"S1296_NN_ENAGARSEWA_RECEIPT") != 1:
    sys.exit("the block is already there, or the block file is not the one")
os.makedirs(out, exist_ok=True)
t = b.rstrip(b"\n") + b"\n" + blk.lstrip(b"\n").join([b"\n\n", b""])
open(os.path.join(out, "licences.py"), "wb").write(t)
print("licences.py", hashlib.md5(t).hexdigest())
