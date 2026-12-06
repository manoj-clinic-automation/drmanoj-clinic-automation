#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1143.py -- S1143_RENEWALS_VEHICLES_LINK: one counted edit on renewals_one.py's FROM bytes (f4ef5c61, S1142 TO) -> the TO file.

    python3 -B make_s1143.py <from dir (the live assetapp)> <to dir>

N1 the block (block_s1143_renewals.py) inserted ONCE before the CLI: section_top drawn as before, with one "Vehicles ›" link above it for
the owner. init() registers section_top after the block has run, so no other line changes.
"""
import hashlib, os, sys

FROM, TO = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
PIN = "f4ef5c614f5d21c1bb99e4a581b499ec"
raw = open(os.path.join(FROM, "renewals_one.py"), "rb").read()
if hashlib.md5(raw).hexdigest() != PIN:
    sys.exit("STOP: renewals_one.py is %s, not its FROM pin %s" % (hashlib.md5(raw).hexdigest()[:8], PIN[:8]))
s = raw.decode("utf-8")
blk = open(os.path.join(HERE, "block_s1143_renewals.py"), encoding="utf-8").read()
if blk.count("S1143_RENEWALS_VEHICLES_LINK") != 1:
    sys.exit("STOP: block_s1143_renewals.py is not the kit's block")
EDITS = [("\n\n# ------------------------------------------------------------------------------------------------------------- CLI\n", None)]
for old, new in EDITS:
    n = s.count(old)
    if n != 1:
        sys.exit("STOP: anchor found %d times: %r" % (n, old[:70]))
    s = s.replace(old, blk.rstrip("\n") + "\n" + old, 1)
os.makedirs(TO, exist_ok=True)
open(os.path.join(TO, "renewals_one.py"), "wb").write(s.encode("utf-8"))
print("renewals_one.py %s -> %s (%d edits)" % (PIN[:8], hashlib.md5(s.encode("utf-8")).hexdigest()[:8], len(EDITS)))
