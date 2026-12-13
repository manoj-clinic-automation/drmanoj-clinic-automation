#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1273.py <from root> <out root> -- kit S1273_REVENUE_TILE_LINE (the parent S690, 13-Dec-2026). Builds the two TO files FROM THE LIVE
BYTES (F-472): each file must be at its pin; its block goes in once, before the file's own __main__ lines. A root holds portal/ and finance/.
  portal/portal.py          3cc83689 + block_portal_s1273.txt   (the tile's line, S1224/S1245's shape)
  finance/owner_console.py  1cd41b85 + block_oc_s1273.txt       (the door /finance/console/api/revenue-tile)"""
import hashlib
import os
import sys

KDIR = os.path.dirname(os.path.abspath(__file__))
JOBS = (("portal/portal.py", "3cc83689", "block_portal_s1273.txt", 'if __name__ == "__main__":\n    # Dev only.', "/* S1273 */"),
        ("finance/owner_console.py", "1cd41b85", "block_oc_s1273.txt", 'if __name__ == "__main__":\n    if "--build" in sys.argv:\n',
         "S1273 (kit S1273_REVENUE_TILE_LINE"))


def main(src, dst):
    for name, pin, blk, anchor, mark in JOBS:
        with open(os.path.join(src, name), "rb") as fh:
            b = fh.read()
        if hashlib.md5(b).hexdigest()[:8] != pin:
            raise SystemExit("REFUSED: %s is %s, not the pinned %s" % (name, hashlib.md5(b).hexdigest()[:8], pin))
        t = b.decode("utf-8")
        if t.count(anchor) != 1 or mark in t:
            raise SystemExit("REFUSED: %s -- its __main__ anchor is not there exactly once, or S1273 is in already" % name)
        with open(os.path.join(KDIR, blk), encoding="utf-8") as fh:
            add = fh.read()
        os.makedirs(os.path.dirname(os.path.join(dst, name)), exist_ok=True)
        with open(os.path.join(dst, name), "w", encoding="utf-8", newline="") as fh:
            fh.write(t.replace(anchor, add + anchor))
        print("made: %s %s" % (name, hashlib.md5(open(os.path.join(dst, name), "rb").read()).hexdigest()[:8]))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
