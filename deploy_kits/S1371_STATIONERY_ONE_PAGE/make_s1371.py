#!/usr/bin/env python3
"""make_s1371.py <live stationery.py> <block_s1371.py> <out stationery.py> -- kit S1371: the live file + ONE appended block before the
__main__ part. Refuses unless the live file is 826eb68b (S1364)."""
import hashlib, sys
LIVE_MD5 = "826eb68b9f3f05aac4e6658f5399b495"
src, blk, out = sys.argv[1:4]
live = open(src, encoding="utf-8").read()
if hashlib.md5(live.encode("utf-8")).hexdigest() != LIVE_MD5:
    sys.exit("REFUSED: the live stationery.py is not 826eb68b")
m = '\nif __name__ == "__main__":'
assert live.count(m) == 1
i = live.index(m)
new = live[:i].rstrip("\n") + "\n" + open(blk, encoding="utf-8").read().rstrip("\n") + "\n\n" + live[i:]
open(out, "w", encoding="utf-8").write(new)
print("MADE", hashlib.md5(new.encode("utf-8")).hexdigest())
