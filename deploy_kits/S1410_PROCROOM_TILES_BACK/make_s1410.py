#!/usr/bin/env python3
"""make_s1410.py <live procroom.py> <block_s1410.py> <out procroom.py> -- kit S1410: the live file + ONE appended block before the
__main__ part. Refuses unless the live file is 72fc8041 (S1406)."""
import hashlib, sys
src, blk, out = sys.argv[1:4]
live = open(src, encoding="utf-8", newline="").read()
if hashlib.md5(live.encode("utf-8")).hexdigest()[:8] != "72fc8041":
    sys.exit("REFUSED: the live procroom.py is not 72fc8041")
m = '\nif __name__ == "__main__":'
assert live.count(m) == 1
i = live.index(m)
new = live[:i].rstrip("\n") + "\n\n\n" + open(blk, encoding="utf-8").read().rstrip("\n") + "\n\n" + live[i:]
open(out, "w", encoding="utf-8", newline="").write(new)
print("MADE", hashlib.md5(new.encode("utf-8")).hexdigest())
