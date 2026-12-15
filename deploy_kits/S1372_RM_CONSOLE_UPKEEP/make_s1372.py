#!/usr/bin/env python3
"""make_s1372.py <live rm.py> <block_s1372.py> <out rm.py> -- kit S1372: the live file + ONE appended block before the
__main__ part. Refuses unless the live file is 2387c634 (S1228)."""
import hashlib, sys
LIVE_MD5 = "2387c6340c1312dda99f551e519ba5f9"
src, blk, out = sys.argv[1:4]
live = open(src, encoding="utf-8").read()
if hashlib.md5(live.encode("utf-8")).hexdigest() != LIVE_MD5:
    sys.exit("REFUSED: the live rm.py is not 2387c634")
m = '\nif __name__ == "__main__":'
assert live.count(m) == 1
i = live.index(m)
new = live[:i].rstrip("\n") + "\n\n\n" + open(blk, encoding="utf-8").read().rstrip("\n") + "\n\n" + live[i:]
open(out, "w", encoding="utf-8").write(new)
print("MADE", hashlib.md5(new.encode("utf-8")).hexdigest())
