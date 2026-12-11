#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1214.py -- S1214_STATIONERY_STOCK: one exact, counted edit on stationery.py's FROM bytes -> the TO file.

    python3 -B make_s1214.py <from dir (the live assetapp)> <to dir>

FROM pin: stationery.py cfb3d8b5 (S746, CONFIRMED by the bundles since 08-Nov). E1: the block (block_s1214.py, beside this file)
inserted ONCE before the file's run section. Nothing else changes: ensure, stock_book, stock_page, item_post and init are RE-BOUND
by the block at load (the S1213 shape), never edited in place.
"""
import hashlib
import os
import sys

FROM, TO = sys.argv[1], sys.argv[2]
PINS = {"stationery.py": "cfb3d8b5"}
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


st = load("stationery.py")
block = open(os.path.join(HERE, "block_s1214.py"), encoding="utf-8").read()
if block.count("S1214_STATIONERY_STOCK (K1)") != 1 or not block.endswith("\n\n\n"):
    sys.exit("STOP: block_s1214.py is not the kit's block")
st = edit(st, '\n\nif __name__ == "__main__":\n', "\n\n" + block + 'if __name__ == "__main__":\n', "E1")
os.makedirs(TO, exist_ok=True)
open(os.path.join(TO, "stationery.py"), "wb").write(st.encode("utf-8"))
print("stationery.py %s -> %s" % (PINS["stationery.py"], hashlib.md5(st.encode("utf-8")).hexdigest()[:8]))
