#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1278.py <live owner_console.py> <out dir> -- kit S1278_CONSOLE_GST_DUE: the live file (S1277's 051b94fc) with block_s1278.txt
placed once, before its own __main__ lines (F-472: built from the live bytes)."""
import hashlib
import os
import sys

PIN = "051b94fc"
ANCHOR = 'if __name__ == "__main__":\n    if "--build" in sys.argv:\n'
KDIR = os.path.dirname(os.path.abspath(__file__))


def main(live, out):
    b = open(live, "rb").read()
    if hashlib.md5(b).hexdigest()[:8] != PIN:
        raise SystemExit("REFUSED: owner_console.py is %s, not %s" % (hashlib.md5(b).hexdigest()[:8], PIN))
    t = b.decode("utf-8")
    if t.count(ANCHOR) != 1 or "S1278 (kit S1278_CONSOLE_GST_DUE" in t:
        raise SystemExit("REFUSED: the __main__ anchor is not there exactly once, or S1278 is in already")
    blk = open(os.path.join(KDIR, "block_s1278.txt"), encoding="utf-8").read()
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "owner_console.py"), "w", encoding="utf-8", newline="") as fh:
        fh.write(t.replace(ANCHOR, blk + ANCHOR))
    print("made: owner_console.py %s" % hashlib.md5(open(os.path.join(out, "owner_console.py"), "rb").read()).hexdigest()[:8])


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
