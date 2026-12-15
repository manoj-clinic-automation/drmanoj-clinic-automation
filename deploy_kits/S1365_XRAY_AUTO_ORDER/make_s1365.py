#!/usr/bin/env python3
"""make_s1365.py <live xray_film.py> <block_s1365_xray_film.py> <out xray_film.py> -- kit S1365: the live file + ONE appended block at
its end (the guarded mount of xray_order). Refuses unless the live file is bec8b871."""
import hashlib, sys
LIVE_MD5 = "bec8b871f2286629286071570b29db94"
src, blk, out = sys.argv[1:4]
live = open(src, encoding="utf-8").read()
if hashlib.md5(live.encode("utf-8")).hexdigest() != LIVE_MD5:
    sys.exit("REFUSED: the live xray_film.py is not bec8b871")
new = live.rstrip("\n") + "\n" + open(blk, encoding="utf-8").read().lstrip("\n").rstrip("\n") + "\n"
open(out, "w", encoding="utf-8").write(new)
print("MADE", hashlib.md5(new.encode("utf-8")).hexdigest())
