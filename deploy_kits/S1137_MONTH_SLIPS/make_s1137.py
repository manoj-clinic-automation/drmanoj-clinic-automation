#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1137.py -- S1137_MONTH_SLIPS: exact, counted edits on procroom.py's FROM bytes -> the TO file.

    python3 -B make_s1137.py <from dir (the live assetapp)> <to dir>

FROM pin: procroom.py df82fa83 (S1133; drift 2 since S831's whole build). His month end only. Four edits:
E1 page_model: a photo read slip by slip and not yet saved by him counts as waiting; E2 init() mounts the Save door and makes the two
tables; E3 the CLI's data step --s1137-reread; E4 the block (block_s1137.py, beside this file) inserted ONCE before the mount.
"""
import hashlib
import os
import sys

FROM, TO = sys.argv[1], sys.argv[2]
PINS = {"procroom.py": "df82fa83"}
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


pr = load("procroom.py")
block = open(os.path.join(HERE, "block_s1137.py"), encoding="utf-8").read()
if block.count("S1137_MONTH_SLIPS") != 1 or not block.endswith("\n\n\n"):
    sys.exit("STOP: block_s1137.py is not the kit's block")
pr = edit(pr, '    wph = [p for p in photo_rows(db, None) if not p["checked_at"]]\n',
          '    wph = [p for p in photo_rows(db, None) if not p["checked_at"] or _s1137_unsaved(db, p)]      # S1137: read slip by slip, not saved\n', "E1")
pr = edit(pr, "    _s1133_mount(app, ar)                                                                          # S1133\n",
          "    _s1133_mount(app, ar)                                                                          # S1133\n"
          "    _s1137_mount(app, ar)                                                                          # S1137\n", "E2")
pr = edit(pr, '        sys.exit(s1133_rolls(sys.argv[2]))\n',
          '        sys.exit(s1133_rolls(sys.argv[2]))\n'
          '    elif len(sys.argv) >= 3 and sys.argv[1] == "--s1137-reread":            # S1137: the month photos read slip by slip\n'
          '        _up = sys.argv[3] if (len(sys.argv) >= 4 and not sys.argv[3].startswith("--")) else os.environ.get(\n'
          '            "ASSETS_UPLOADS", os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads"))\n'
          '        sys.exit(s1137_reread(sys.argv[2], os.path.join(_up, PHOTO_DIR), dry="--dry" in sys.argv))\n', "E3")
mnt = "# ---------------------------------------------------------------------------------------------- the mount\ndef init(ar):\n"
pr = edit(pr, mnt, block + mnt, "E4")
os.makedirs(TO, exist_ok=True)
open(os.path.join(TO, "procroom.py"), "wb").write(pr.encode("utf-8"))
print("procroom.py %s -> %s" % (PINS["procroom.py"], hashlib.md5(pr.encode("utf-8")).hexdigest()[:8]))
