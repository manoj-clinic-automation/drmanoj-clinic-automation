#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1150.py -- S1150_RECEPTION_FUEL_DOORS: one exact, counted edit on rm.py's FROM bytes -> the TO file.

    python3 -B make_s1150.py <from dir (the live assetapp)> <to dir>

FROM pin: rm.py 35373600 (S1142's TO). E1: the block (block_s1150.py, beside this file) inserted ONCE before the file's run section.
Nothing else of rm.py changes; the six doors and two gates are RE-BOUND by the block (F-2038), never edited in place.
"""
import hashlib
import os
import sys

FROM, TO = sys.argv[1], sys.argv[2]
PINS = {"rm.py": "35373600"}
HERE = os.path.dirname(os.path.abspath(__file__))


def load(n):
    raw = open(os.path.join(FROM, n), "rb").read()
    if hashlib.md5(raw).hexdigest()[:8] != PINS[n]:
        sys.exit("STOP: %s is %s, not its FROM pin %s" % (n, hashlib.md5(raw).hexdigest()[:8], PINS[n]))
    return raw.decode("utf-8")


def edit(s, old, new, name):
    c = s.count(old)
    if c != 1:
        sys.exit("STOP: %s: %r found %d times" % (name, old[:70], c))
    return s.replace(old, new)


rm = load("rm.py")
block = open(os.path.join(HERE, "block_s1150.py"), encoding="utf-8").read()
if block.count("S1150_RECEPTION_FUEL_DOORS") != 1 or not block.endswith("\n\n\n"):
    sys.exit("STOP: block_s1150.py is not the kit's block")
rm = edit(rm, '\n\nif __name__ == "__main__":\n', "\n\n" + block + 'if __name__ == "__main__":\n', "E1")
os.makedirs(TO, exist_ok=True)
open(os.path.join(TO, "rm.py"), "wb").write(rm.encode("utf-8"))
print("rm.py %s -> %s" % (PINS["rm.py"], hashlib.md5(rm.encode("utf-8")).hexdigest()[:8]))
