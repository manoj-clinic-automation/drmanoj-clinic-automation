#!/usr/bin/env python3
"""make_s1406.py <live procroom.py> <block_s1406.py> <out procroom.py> -- kit S1406: the live file + ONE appended block before the
__main__ part. Refuses unless the live file is 00a87376 (S1362)."""
import hashlib, sys
src, blk, out = sys.argv[1:4]
live = open(src, encoding="utf-8", newline="").read()
if hashlib.md5(live.encode("utf-8")).hexdigest()[:8] != "00a87376":
    sys.exit("REFUSED: the live procroom.py is not 00a87376")
m = '\nif __name__ == "__main__":'
assert live.count(m) == 1
i = live.index(m)
new = live[:i].rstrip("\n") + "\n\n\n" + open(blk, encoding="utf-8").read().rstrip("\n") + "\n\n" + live[i:]
open(out, "w", encoding="utf-8", newline="").write(new)
print("MADE", hashlib.md5(new.encode("utf-8")).hexdigest())
