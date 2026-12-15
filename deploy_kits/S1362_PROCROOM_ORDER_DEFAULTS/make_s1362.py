#!/usr/bin/env python3
"""make_s1362.py <live procroom.py> <block_s1362.py> <out procroom.py> -- kit S1362: the live file + ONE appended block (before the
__main__ part) + one data-step line in the __main__ part (--s1362-ensure). Refuses unless the live file is 8ea29543."""
import hashlib, sys
LIVE_MD5 = "8ea29543177979913a4ef20fb956fb9b"
src, blk, out = sys.argv[1:4]
live = open(src, encoding="utf-8").read()
if hashlib.md5(live.encode("utf-8")).hexdigest() != LIVE_MD5:
    sys.exit("REFUSED: the live procroom.py is not 8ea29543")
b = open(blk, encoding="utf-8").read()
m = '\nif __name__ == "__main__":'
assert live.count(m) == 1
i = live.index(m)
new = live[:i].rstrip("\n") + "\n" + b.rstrip("\n") + "\n\n" + live[i:]
a = '''    elif len(sys.argv) >= 3 and sys.argv[1] == "--seed":'''
assert new.count(a) == 1
new = new.replace(a, '''    elif len(sys.argv) >= 3 and sys.argv[1] == "--s1362-ensure":           # S1362: the order / defaults tables
        print("procroom %s: tables ready (%s)" % (VERSION, s1362_ensure_path(sys.argv[2])))
''' + a, 1)
open(out, "w", encoding="utf-8").write(new)
print("MADE", hashlib.md5(new.encode("utf-8")).hexdigest())
