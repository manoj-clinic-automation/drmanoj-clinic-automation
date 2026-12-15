#!/usr/bin/env python3
"""make_s1389.py <dir with the live owner_console.py> <out dir> -- one block before the one __main__ line, from the live bytes (pinned)."""
import hashlib, os, sys
SRC, OUT = sys.argv[1], sys.argv[2]
b = open(os.path.join(SRC, "owner_console.py"), "rb").read()
if hashlib.md5(b).hexdigest() != "172605d707875e497cf14fd2d478fa4a":
    sys.exit("!! owner_console.py is %s, not 172605d7" % hashlib.md5(b).hexdigest()[:8])
s = b.decode("utf-8"); A = '\nif __name__ == "__main__":\n'
if s.count(A) != 1 or "S1389" in s:
    sys.exit("!! anchor")
blk = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "block_s1389.txt"), encoding="utf-8").read().rstrip("\n")
W = 'why="not yet: " + ", ".join(list(down) + list(S1277_LATER))'
if s.count(W) != 1:
    sys.exit("!! anchor W")
s = s.replace(W, 'why=("not yet: " + ", ".join(list(down) + list(S1277_LATER))) if (list(down) + list(S1277_LATER)) else ""')
o = s.replace(A, "\n" + blk + A)
compile(o, "owner_console.py", "exec")
open(os.path.join(OUT, "owner_console.py"), "wb").write(o.encode("utf-8"))
print("%s  owner_console.py" % hashlib.md5(o.encode("utf-8")).hexdigest())
