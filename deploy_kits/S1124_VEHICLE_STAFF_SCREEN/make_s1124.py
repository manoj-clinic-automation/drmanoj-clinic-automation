#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1124.py -- S1124_VEHICLE_STAFF_SCREEN: exact, counted edits on rm.py's FROM bytes -> the TO file.

    python3 -B make_s1124.py <from dir (the live assetapp)> <to dir>

FROM pin: rm.py 5ef7de8b (S1120). V2 of S624_VEHICLES_RENEWALS_PLAN (mock-up v2 FINAL, board "Bike reading aur petrol").
Two edits: E1 the Vehicles page gains one line for the staff screen ({{ staff_box }}, filled by the block); E2 the block
(block_s1124.py, beside this file) inserted ONCE before the file's run section. scanner_widget.js is USED, never changed.
"""
import hashlib
import os
import sys

FROM, TO = sys.argv[1], sys.argv[2]
PINS = {"rm.py": "5ef7de8b"}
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
block = open(os.path.join(HERE, "block_s1124.py"), encoding="utf-8").read()
if block.count("S1124_VEHICLE_STAFF_SCREEN") != 1 or not block.endswith("\n\n\n"):
    sys.exit("STOP: block_s1124.py is not the kit's block")
rm = edit(rm, '</div>\n<section style="margin-top:16px"><div class=gh><h3>{{ymw(ym)}} — side by side</h3>',
          '</div>\n{{ staff_box }}\n<section style="margin-top:16px"><div class=gh><h3>{{ymw(ym)}} — side by side</h3>', "E1")
rm = edit(rm, '\n\nif __name__ == "__main__":\n', "\n\n" + block + 'if __name__ == "__main__":\n', "E2")
os.makedirs(TO, exist_ok=True)
open(os.path.join(TO, "rm.py"), "wb").write(rm.encode("utf-8"))
print("rm.py %s -> %s" % (PINS["rm.py"], hashlib.md5(rm.encode("utf-8")).hexdigest()[:8]))
