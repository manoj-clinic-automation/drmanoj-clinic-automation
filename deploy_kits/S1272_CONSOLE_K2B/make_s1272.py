#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1272.py -- builds kit S1272_CONSOLE_K2B's TO files FROM THE LIVE BYTES (F-472).
    python3 make_s1272.py <live owner_console.py> <live owner_console.html> <out dir>
owner_console.py: the live file with block_s1272.txt placed once, before its __main__ lines.
owner_console.html: the live file must be S1269's (e9bf5ce5); the page is replaced whole by the kit's own to/finance/owner_console.html."""
import hashlib
import os
import shutil
import sys

FROM = {"owner_console.py": "c993e18d", "owner_console.html": "e9bf5ce5"}
ANCHOR = 'if __name__ == "__main__":\n    if "--build" in sys.argv:\n'
KDIR = os.path.dirname(os.path.abspath(__file__))


def m8(p):
    with open(p, "rb") as fh:
        return hashlib.md5(fh.read()).hexdigest()[:8]


def main(live_py, live_html, out):
    for p, k in ((live_py, "owner_console.py"), (live_html, "owner_console.html")):
        if m8(p) != FROM[k]:
            raise SystemExit("REFUSED: %s is %s, not %s" % (k, m8(p), FROM[k]))
    with open(live_py, encoding="utf-8") as fh:
        src = fh.read()
    with open(os.path.join(KDIR, "block_s1272.txt"), encoding="utf-8") as fh:
        blk = fh.read()
    if src.count(ANCHOR) != 1 or "S1272 (kit S1272_CONSOLE_K2B" in src:
        raise SystemExit("REFUSED: the __main__ anchor is not there exactly once, or S1272 is in already")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "owner_console.py"), "w", encoding="utf-8", newline="") as fh:
        fh.write(src.replace(ANCHOR, blk + ANCHOR))
    shutil.copyfile(os.path.join(KDIR, "to", "finance", "owner_console.html"), os.path.join(out, "owner_console.html"))
    print("made: owner_console.py %s . owner_console.html %s" % (m8(os.path.join(out, "owner_console.py")), m8(os.path.join(out, "owner_console.html"))))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
